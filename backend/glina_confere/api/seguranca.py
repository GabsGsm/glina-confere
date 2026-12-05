"""Defesas de base do próprio verificador: limite de requisições, cabeçalhos e log sem dados pessoais.

O limite de requisições fica em memória, por instância. Na Vercel cada instância
tem o seu contador, então isto é uma camada de proteção, não uma barreira global.
Para um limite global, use as regras de rate limit do Firewall da Vercel.
"""
from __future__ import annotations

import json
import logging
import math
import threading
import time
import uuid
from typing import Callable

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from ..config import NA_VERCEL

log_auditoria = logging.getLogger("glina.auditoria")

CSP = (
    "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
    "font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
)
SEM_CSP = ("/docs", "/redoc", "/openapi.json", "/ml/docs", "/ml/openapi.json")


class LimiteRequisicoes:
    """Balde de fichas por chave (IP): enche `por_minuto` fichas a cada minuto."""

    def __init__(self, por_minuto: int, relogio: Callable[[], float] = time.monotonic):
        self.capacidade = max(1, por_minuto)
        self.taxa = self.capacidade / 60.0
        self.relogio = relogio
        self._baldes: dict[str, tuple[float, float]] = {}
        self._trava = threading.Lock()

    def permitir(self, chave: str) -> tuple[bool, float]:
        agora = self.relogio()
        with self._trava:
            if len(self._baldes) > 10_000:  # evita crescer sem limite
                self._baldes.clear()
            fichas, ultimo = self._baldes.get(chave, (float(self.capacidade), agora))
            fichas = min(self.capacidade, fichas + (agora - ultimo) * self.taxa)
            if fichas < 1:
                self._baldes[chave] = (fichas, agora)
                return False, (1 - fichas) / self.taxa
            self._baldes[chave] = (fichas - 1, agora)
            return True, 0.0


def ip_do_cliente(request: Request) -> str:
    # Atrás do proxy da Vercel o IP do visitante chega em X-Forwarded-For.
    # Fora dela o cabeçalho pode ser forjado pelo próprio cliente, então é ignorado.
    if NA_VERCEL:
        encaminhado = request.headers.get("x-forwarded-for", "")
        if encaminhado:
            return encaminhado.split(",")[0].strip()
    return request.client.host if request.client else "desconhecido"


def registrar(evento: str, **campos) -> None:
    """Log de auditoria: só metadados. Nunca o texto da mensagem, links, e-mails ou telefones."""
    log_auditoria.info(json.dumps({"evento": evento, "id": uuid.uuid4().hex[:12], **campos}, ensure_ascii=False))


def instalar(app, limite: LimiteRequisicoes) -> None:
    @app.middleware("http")
    async def proteger(request: Request, call_next):
        # Caminho usado pelo roteamento (scope["path"]), não request.url.path: este é remontado a
        # partir do cabeçalho Host, e um Host malformado ("site/x") mudaria o caminho e escaparia do limite.
        caminho = request.scope.get("path", "")
        if request.method not in ("GET", "HEAD", "OPTIONS") and caminho.startswith(("/api/", "/ml/")):
            ip = ip_do_cliente(request)
            permitido, espera = limite.permitir(ip)
            if not permitido:
                registrar("limite_excedido", rota=caminho)
                eventos = getattr(request.app.state, "eventos", None)
                if eventos is not None:
                    # No máximo um evento por IP a cada 30 s: o IP não é gravado, só usado como chave em memória.
                    await run_in_threadpool(eventos.registrar, "limite_excedido", caminho, ip, 30)
                return JSONResponse(
                    {"detail": "Muitas consultas seguidas. Aguarde um pouco e tente de novo."},
                    status_code=429,
                    headers={"Retry-After": str(math.ceil(espera))},
                )
        resposta = await call_next(request)
        resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
        resposta.headers.setdefault("Referrer-Policy", "no-referrer")
        resposta.headers.setdefault("X-Frame-Options", "DENY")
        if caminho.startswith("/api/"):
            resposta.headers.setdefault("Cache-Control", "no-store")
        if not caminho.startswith(SEM_CSP):
            resposta.headers.setdefault("Content-Security-Policy", CSP)
        return resposta
