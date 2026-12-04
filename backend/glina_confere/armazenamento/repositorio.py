"""Operações sobre denúncias e eventos de segurança.

Dados pessoais: o texto da mensagem só é guardado com autorização explícita e cortado
em 2.000 caracteres. Eventos de segurança nunca guardam IP, texto ou contato.
"""
from __future__ import annotations

import json
import secrets
import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Callable

from .banco import Banco

STATUS = ("nova", "em_analise", "resolvida", "descartada")
CANAIS_RECEBIDO = ("whatsapp", "sms", "email", "ligacao", "rede_social", "site", "outro")
NIVEIS = ("perigo", "atencao", "inconclusivo", "reconhecido")
MAX_TEXTO = 2_000
ALFABETO_PROTOCOLO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem 0/O e 1/I, fáceis de confundir


def iso(momento: datetime) -> str:
    return momento.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def gerar_protocolo() -> str:
    letras = "".join(secrets.choice(ALFABETO_PROTOCOLO) for _ in range(8))
    return f"GC-{letras[:4]}-{letras[4:]}"


def _denuncia(linha: dict[str, Any]) -> dict[str, Any]:
    linha = dict(linha)
    linha["contatos"] = json.loads(linha["contatos"])
    return linha


class Repositorio:
    def __init__(self, banco: Banco, relogio: Callable[[], datetime] = lambda: datetime.now(timezone.utc)):
        self.banco = banco
        self.relogio = relogio

    def agora(self) -> datetime:
        return self.relogio()

    # ---------- Denúncias ----------
    def criar_denuncia(
        self, canal_recebido: str, nivel: str, contatos: list[dict[str, Any]], texto: str | None
    ) -> dict[str, Any]:
        if canal_recebido not in CANAIS_RECEBIDO or nivel not in NIVEIS:
            raise ValueError("Canal ou nível inválido")
        momento = iso(self.agora())
        texto = texto[:MAX_TEXTO] if texto else None
        for _ in range(3):  # colisão de protocolo é improvável, mas tratada
            protocolo = gerar_protocolo()
            try:
                linhas = self.banco.executar(
                    "INSERT INTO denuncias (protocolo, criada_em, atualizada_em, canal_recebido, nivel, contatos, texto, status) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, 'nova') RETURNING id, protocolo, criada_em",
                    (protocolo, momento, momento, canal_recebido, nivel, json.dumps(contatos, ensure_ascii=False), texto),
                )
                return linhas[0]
            except Exception as erro:  # sqlite3.IntegrityError ou psycopg.errors.UniqueViolation
                if "unique" not in str(erro).lower():
                    raise
        raise RuntimeError("Não foi possível gerar um protocolo único")

    def listar_denuncias(self, status: str | None = None, limite: int = 100) -> list[dict[str, Any]]:
        if status:
            linhas = self.banco.executar(
                "SELECT * FROM denuncias WHERE status = ? ORDER BY criada_em DESC, id DESC LIMIT ?", (status, limite)
            )
        else:
            linhas = self.banco.executar("SELECT * FROM denuncias ORDER BY criada_em DESC, id DESC LIMIT ?", (limite,))
        return [_denuncia(linha) for linha in linhas]

    def denuncias_desde(self, momento: datetime) -> list[dict[str, Any]]:
        linhas = self.banco.executar(
            "SELECT * FROM denuncias WHERE criada_em >= ? ORDER BY criada_em DESC", (iso(momento),)
        )
        return [_denuncia(linha) for linha in linhas]

    def atualizar_denuncia(
        self, id_: int, status: str | None = None, responsavel: str | None = None, nota: str | None = None
    ) -> dict[str, Any] | None:
        if status is not None and status not in STATUS:
            raise ValueError("Status inválido")
        campos, valores = [], []
        for nome, valor in (("status", status), ("responsavel", responsavel), ("nota", nota)):
            if valor is not None:
                campos.append(f"{nome} = ?")
                valores.append(valor)
        if campos:
            campos.append("atualizada_em = ?")
            valores.append(iso(self.agora()))
            self.banco.executar(f"UPDATE denuncias SET {', '.join(campos)} WHERE id = ?", (*valores, id_))
        linhas = self.banco.executar("SELECT * FROM denuncias WHERE id = ?", (id_,))
        return _denuncia(linhas[0]) if linhas else None

    def contar_por_status(self) -> dict[str, int]:
        linhas = self.banco.executar("SELECT status, COUNT(*) AS total FROM denuncias GROUP BY status")
        contagem = {status: 0 for status in STATUS}
        contagem.update({linha["status"]: int(linha["total"]) for linha in linhas})
        return contagem

    # ---------- Eventos de segurança ----------
    def registrar_evento(self, tipo: str, detalhe: str | None = None) -> None:
        self.banco.executar(
            "INSERT INTO eventos (criado_em, tipo, detalhe) VALUES (?, ?, ?)", (iso(self.agora()), tipo, detalhe)
        )

    def contar_eventos(self, tipo: str, desde: datetime) -> int:
        linhas = self.banco.executar(
            "SELECT COUNT(*) AS total FROM eventos WHERE tipo = ? AND criado_em >= ?", (tipo, iso(desde))
        )
        return int(linhas[0]["total"])

    def eventos_recentes(self, desde: datetime, limite: int = 50) -> list[dict[str, Any]]:
        return self.banco.executar(
            "SELECT criado_em, tipo, detalhe FROM eventos WHERE criado_em >= ? ORDER BY criado_em DESC LIMIT ?",
            (iso(desde), limite),
        )


class RegistradorEventos:
    """Grava eventos sem deixar o banco virar ponto de falha ou alvo de sobrecarga.

    - Um mesmo evento (tipo + chave) é gravado no máximo uma vez por intervalo.
      Assim, uma enxurrada de 429 não vira uma enxurrada de escritas no banco.
    - Se o banco falhar, o erro é engolido: a verificação para o investidor não pode cair por isso.
    """

    def __init__(self, repositorio: Repositorio | None, relogio: Callable[[], float] = time.monotonic):
        self.repositorio = repositorio
        self.relogio = relogio
        self._ultimo: dict[tuple[str, str], float] = {}
        self._trava = threading.Lock()

    def registrar(self, tipo: str, detalhe: str | None = None, chave: str = "", intervalo: float = 0) -> bool:
        if self.repositorio is None:
            return False
        agora = self.relogio()
        with self._trava:
            if len(self._ultimo) > 10_000:
                self._ultimo.clear()
            anterior = self._ultimo.get((tipo, chave))
            if intervalo and anterior is not None and agora - anterior < intervalo:
                return False
            self._ultimo[(tipo, chave)] = agora
        try:
            self.repositorio.registrar_evento(tipo, detalhe)
            return True
        except Exception:  # noqa: BLE001 - banco fora do ar não derruba a verificação
            return False


def janela(minutos: int, agora: datetime) -> datetime:
    return agora - timedelta(minutes=minutos)
