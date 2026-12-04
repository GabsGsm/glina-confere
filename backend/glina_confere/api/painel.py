"""Painel da equipe: login, fila de denúncias e alertas de incidente.

Autenticação simples para o protótipo: uma senha da equipe (GLINA_PAINEL_SENHA) troca
por um token assinado com HMAC (GLINA_PAINEL_SEGREDO), válido por 8 horas.
Sem as duas variáveis, o painel fica desligado (503).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from collections import Counter
from datetime import timedelta
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from ..armazenamento.repositorio import STATUS, janela
from .denuncias import repositorio_ou_503
from .seguranca import registrar

router = APIRouter(prefix="/api/painel")

VALIDADE_TOKEN = 8 * 3600
SENHA_MINIMA = 12

# Gatilhos de alerta (ver docs/roteiro_30_minutos.md)
MESMO_CONTATO_LIMIAR, MESMO_CONTATO_JANELA_MIN = 3, 60
LIMITE_EXCEDIDO_LIMIAR, LOGIN_FALHOU_LIMIAR, EVENTOS_JANELA_MIN = 20, 5, 10

StatusDenuncia = Literal[STATUS]  # type: ignore[valid-type]


def _b64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode("ascii")


def _de_b64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def emitir_token(segredo: str, agora: float) -> str:
    corpo = _b64(json.dumps({"exp": int(agora + VALIDADE_TOKEN)}).encode())
    assinatura = _b64(hmac.new(segredo.encode(), corpo.encode(), hashlib.sha256).digest())
    return f"{corpo}.{assinatura}"


def token_valido(token: str, segredo: str, agora: float) -> bool:
    try:
        corpo, assinatura = token.split(".", 1)
        esperado = _b64(hmac.new(segredo.encode(), corpo.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(assinatura, esperado):
            return False
        return json.loads(_de_b64(corpo))["exp"] > agora
    except (ValueError, KeyError, json.JSONDecodeError):
        return False


def config_painel(request: Request) -> tuple[str, str]:
    config = request.app.state.config
    if not config.painel_senha or not config.painel_segredo or len(config.painel_senha) < SENHA_MINIMA:
        raise HTTPException(503, "Painel não configurado. Defina GLINA_PAINEL_SENHA (12+ caracteres) e GLINA_PAINEL_SEGREDO.")
    return config.painel_senha, config.painel_segredo


def exigir_sessao(request: Request) -> None:
    _, segredo = config_painel(request)
    cabecalho = request.headers.get("authorization", "")
    token = cabecalho.removeprefix("Bearer ").strip()
    if not token or not token_valido(token, segredo, time.time()):
        raise HTTPException(401, "Sessão inválida ou expirada. Entre de novo.")


class EntradaLogin(BaseModel):
    senha: str = Field(min_length=1, max_length=200)


class EntradaAtualizacao(BaseModel):
    status: StatusDenuncia | None = None
    responsavel: str | None = Field(default=None, max_length=80)
    nota: str | None = Field(default=None, max_length=1_000)


@router.post("/entrar")
def entrar(entrada: EntradaLogin, request: Request):
    senha, segredo = config_painel(request)
    if not hmac.compare_digest(entrada.senha.encode(), senha.encode()):
        request.app.state.eventos.registrar("login_falhou")
        registrar("login_falhou")
        raise HTTPException(401, "Senha incorreta.")
    registrar("login_ok")
    return {"token": emitir_token(segredo, time.time()), "expira_em_segundos": VALIDADE_TOKEN}


@router.get("/denuncias", dependencies=[Depends(exigir_sessao)])
def listar(request: Request, status: StatusDenuncia | None = None):
    return {"denuncias": repositorio_ou_503(request).listar_denuncias(status=status)}


@router.patch("/denuncias/{id_}", dependencies=[Depends(exigir_sessao)])
def atualizar(id_: int, entrada: EntradaAtualizacao, request: Request):
    denuncia = repositorio_ou_503(request).atualizar_denuncia(
        id_, status=entrada.status, responsavel=entrada.responsavel, nota=entrada.nota
    )
    if denuncia is None:
        raise HTTPException(404, "Denúncia não encontrada.")
    registrar("denuncia_atualizada", status=denuncia["status"])
    return denuncia


@router.get("/resumo", dependencies=[Depends(exigir_sessao)])
def resumo(request: Request):
    repositorio = repositorio_ou_503(request)
    agora = repositorio.agora()
    ultimas_24h = repositorio.denuncias_desde(agora - timedelta(hours=24))
    corte_hora = janela(MESMO_CONTATO_JANELA_MIN, agora).strftime("%Y-%m-%dT%H:%M:%SZ")

    contagem_24h: Counter = Counter()
    contagem_hora: Counter = Counter()
    estado_por_contato: dict[tuple[str, str], str] = {}
    for denuncia in ultimas_24h:
        for contato in denuncia["contatos"]:
            chave = (contato["tipo"], contato["valor"])
            contagem_24h[chave] += 1
            estado_por_contato[chave] = contato.get("estado", "")
            if denuncia["criada_em"] >= corte_hora:
                contagem_hora[chave] += 1

    alertas = []
    for (tipo, valor), total in contagem_hora.most_common():
        if total < MESMO_CONTATO_LIMIAR:
            break
        if estado_por_contato.get((tipo, valor)) == "RECONHECIDO":
            alertas.append({
                "nivel": "critico",
                "titulo": "Canal oficial possivelmente comprometido",
                "mensagem": f"{valor} consta na lista oficial e recebeu {total} denúncias na última hora.",
                "acao": "Iniciar o roteiro de 30 minutos e avaliar revogar o canal na lista assinada.",
            })
        else:
            alertas.append({
                "nivel": "alto",
                "titulo": "Golpe em circulação",
                "mensagem": f"{valor} recebeu {total} denúncias na última hora.",
                "acao": "Iniciar o roteiro de 30 minutos: preservar evidências, pedir derrubada e avisar investidores.",
            })

    registro = request.app.state.verificador.estado()
    if not registro["valido"]:
        alertas.insert(0, {
            "nivel": "critico",
            "titulo": "Lista oficial indisponível",
            "mensagem": f"O verificador não consegue confirmar canais (motivo: {registro['motivo']}).",
            "acao": "Reassinar e publicar a lista oficial.",
        })

    desde_eventos = janela(EVENTOS_JANELA_MIN, agora)
    excedidos = repositorio.contar_eventos("limite_excedido", desde_eventos)
    if excedidos >= LIMITE_EXCEDIDO_LIMIAR:
        alertas.append({
            "nivel": "alto",
            "titulo": "Volume anormal de consultas",
            "mensagem": f"{excedidos} bloqueios por excesso de consultas nos últimos {EVENTOS_JANELA_MIN} minutos.",
            "acao": "Conferir o Firewall da Vercel e endurecer a regra de limite se continuar.",
        })
    falhas_login = repositorio.contar_eventos("login_falhou", desde_eventos)
    if falhas_login >= LOGIN_FALHOU_LIMIAR:
        alertas.append({
            "nivel": "alto",
            "titulo": "Tentativas de acesso ao painel",
            "mensagem": f"{falhas_login} senhas erradas nos últimos {EVENTOS_JANELA_MIN} minutos.",
            "acao": "Trocar GLINA_PAINEL_SENHA e GLINA_PAINEL_SEGREDO se não reconhecer as tentativas.",
        })

    return {
        "gerado_em": agora.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "por_status": repositorio.contar_por_status(),
        "denuncias_24h": len(ultimas_24h),
        "mais_denunciados_24h": [
            {"tipo": tipo, "valor": valor, "total": total, "estado": estado_por_contato.get((tipo, valor))}
            for (tipo, valor), total in contagem_24h.most_common(5)
        ],
        "alertas": alertas,
        "eventos_recentes": repositorio.eventos_recentes(agora - timedelta(hours=24), limite=20),
        "registro": registro,
    }
