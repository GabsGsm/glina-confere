"""Operações sobre denúncias, eventos de segurança, usuários do painel, revogações e avisos.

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


PAPEIS = ("admin", "analista")
MAX_AVISO_TITULO, MAX_AVISO_CORPO = 120, 5_000


def _denuncia(linha: dict[str, Any]) -> dict[str, Any]:
    linha = dict(linha)
    linha["contatos"] = json.loads(linha["contatos"])
    linha["evidencias"] = json.loads(linha["evidencias"]) if linha.get("evidencias") else None
    linha["historico"] = json.loads(linha["historico"]) if linha.get("historico") else []
    return linha


def _usuario(linha: dict[str, Any]) -> dict[str, Any]:
    linha = dict(linha)
    linha["ativo"] = bool(linha["ativo"])
    return linha


def _aviso(linha: dict[str, Any]) -> dict[str, Any]:
    linha = dict(linha)
    linha["publicado"] = bool(linha["publicado"])
    return linha


class Repositorio:
    def __init__(self, banco: Banco, relogio: Callable[[], datetime] = lambda: datetime.now(timezone.utc)):
        self.banco = banco
        self.relogio = relogio

    def agora(self) -> datetime:
        return self.relogio()

    # ---------- Denúncias ----------
    def criar_denuncia(
        self,
        canal_recebido: str,
        nivel: str,
        contatos: list[dict[str, Any]],
        texto: str | None,
        evidencias: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if canal_recebido not in CANAIS_RECEBIDO or nivel not in NIVEIS:
            raise ValueError("Canal ou nível inválido")
        momento = iso(self.agora())
        texto = texto[:MAX_TEXTO] if texto else None
        historico = json.dumps([{"quando": momento, "usuario": None, "acao": "criada", "status": "nova"}], ensure_ascii=False)
        evid = json.dumps(evidencias, ensure_ascii=False) if evidencias else None
        for _ in range(3):  # colisão de protocolo é improvável, mas tratada
            protocolo = gerar_protocolo()
            try:
                linhas = self.banco.executar(
                    "INSERT INTO denuncias (protocolo, criada_em, atualizada_em, canal_recebido, nivel, contatos, texto, "
                    "status, evidencias, historico) VALUES (?, ?, ?, ?, ?, ?, ?, 'nova', ?, ?) RETURNING id, protocolo, criada_em",
                    (protocolo, momento, momento, canal_recebido, nivel, json.dumps(contatos, ensure_ascii=False), texto,
                     evid, historico),
                )
                return linhas[0]
            except Exception as erro:  # sqlite3.IntegrityError ou psycopg.errors.UniqueViolation
                if "unique" not in str(erro).lower():
                    raise
        raise RuntimeError("Não foi possível gerar um protocolo único")

    def denuncia(self, id_: int) -> dict[str, Any] | None:
        linhas = self.banco.executar("SELECT * FROM denuncias WHERE id = ?", (id_,))
        return _denuncia(linhas[0]) if linhas else None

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
        self,
        id_: int,
        status: str | None = None,
        responsavel: str | None = None,
        nota: str | None = None,
        usuario: str | None = None,
    ) -> dict[str, Any] | None:
        """Atualiza e registra no histórico quem mudou o quê e quando.

        Ao abrir o incidente (status "em_analise") sem responsável, quem abriu vira o responsável.
        """
        if status is not None and status not in STATUS:
            raise ValueError("Status inválido")
        atual = self.denuncia(id_)
        if atual is None:
            return None
        if status == "em_analise" and not (responsavel or atual["responsavel"]) and usuario:
            responsavel = usuario
        mudancas: dict[str, Any] = {}
        for nome, valor in (("status", status), ("responsavel", responsavel), ("nota", nota)):
            if valor is not None and valor != (atual[nome] or ""):
                mudancas[nome] = valor
        if mudancas:
            momento = iso(self.agora())
            entrada = {"quando": momento, "usuario": usuario, "acao": "atualizada"}
            entrada.update({k: v for k, v in mudancas.items() if k != "nota"})
            if "nota" in mudancas:
                entrada["nota"] = True
            historico = atual["historico"] + [entrada]
            campos = [f"{nome} = ?" for nome in mudancas] + ["atualizada_em = ?", "historico = ?"]
            valores = [*mudancas.values(), momento, json.dumps(historico[-100:], ensure_ascii=False)]
            self.banco.executar(f"UPDATE denuncias SET {', '.join(campos)} WHERE id = ?", (*valores, id_))
        return self.denuncia(id_)

    def contar_por_status(self) -> dict[str, int]:
        linhas = self.banco.executar("SELECT status, COUNT(*) AS total FROM denuncias GROUP BY status")
        contagem = {status: 0 for status in STATUS}
        contagem.update({linha["status"]: int(linha["total"]) for linha in linhas})
        return contagem

    # ---------- Usuários do painel ----------
    def contar_usuarios(self) -> int:
        return int(self.banco.executar("SELECT COUNT(*) AS total FROM usuarios")[0]["total"])

    def contar_admins_ativos(self) -> int:
        linhas = self.banco.executar("SELECT COUNT(*) AS total FROM usuarios WHERE papel = 'admin' AND ativo = 1")
        return int(linhas[0]["total"])

    def criar_usuario(self, login: str, nome: str, senha_hash: str, papel: str) -> dict[str, Any]:
        if papel not in PAPEIS:
            raise ValueError("Papel inválido")
        momento = iso(self.agora())
        linhas = self.banco.executar(
            "INSERT INTO usuarios (login, nome, senha_hash, papel, ativo, criado_em, atualizado_em) "
            "VALUES (?, ?, ?, ?, 1, ?, ?) RETURNING id",
            (login, nome, senha_hash, papel, momento, momento),
        )
        return self.usuario(linhas[0]["id"])  # type: ignore[return-value]

    def usuario(self, id_: int) -> dict[str, Any] | None:
        linhas = self.banco.executar("SELECT * FROM usuarios WHERE id = ?", (id_,))
        return _usuario(linhas[0]) if linhas else None

    def usuario_por_login(self, login: str) -> dict[str, Any] | None:
        linhas = self.banco.executar("SELECT * FROM usuarios WHERE login = ?", (login,))
        return _usuario(linhas[0]) if linhas else None

    def listar_usuarios(self) -> list[dict[str, Any]]:
        return [_usuario(l) for l in self.banco.executar("SELECT * FROM usuarios ORDER BY nome, id")]

    def atualizar_usuario(
        self, id_: int, nome: str | None = None, papel: str | None = None,
        ativo: bool | None = None, senha_hash: str | None = None,
    ) -> dict[str, Any] | None:
        if papel is not None and papel not in PAPEIS:
            raise ValueError("Papel inválido")
        campos, valores = [], []
        for coluna, valor in (("nome", nome), ("papel", papel), ("senha_hash", senha_hash)):
            if valor is not None:
                campos.append(f"{coluna} = ?")
                valores.append(valor)
        if ativo is not None:
            campos.append("ativo = ?")
            valores.append(1 if ativo else 0)
        if campos:
            campos.append("atualizado_em = ?")
            valores.append(iso(self.agora()))
            self.banco.executar(f"UPDATE usuarios SET {', '.join(campos)} WHERE id = ?", (*valores, id_))
        return self.usuario(id_)

    # ---------- Revogações feitas pelo painel ----------
    def revogacoes(self, so_ativas: bool = True) -> list[dict[str, Any]]:
        if so_ativas:
            return self.banco.executar("SELECT * FROM revogacoes WHERE ativa = 1 ORDER BY criada_em DESC, id DESC")
        return self.banco.executar("SELECT * FROM revogacoes ORDER BY criada_em DESC, id DESC LIMIT 200")

    def criar_revogacao(self, tipo: str, valor: str, motivo: str, responsavel: str) -> dict[str, Any]:
        linhas = self.banco.executar(
            "INSERT INTO revogacoes (tipo, valor, motivo, responsavel, criada_em, ativa) "
            "VALUES (?, ?, ?, ?, ?, 1) RETURNING *",
            (tipo, valor, motivo, responsavel, iso(self.agora())),
        )
        return linhas[0]

    def desfazer_revogacao(self, id_: int, por: str) -> dict[str, Any] | None:
        self.banco.executar(
            "UPDATE revogacoes SET ativa = 0, desfeita_em = ?, desfeita_por = ? WHERE id = ? AND ativa = 1",
            (iso(self.agora()), por, id_),
        )
        linhas = self.banco.executar("SELECT * FROM revogacoes WHERE id = ?", (id_,))
        return linhas[0] if linhas else None

    # ---------- Avisos aos investidores ----------
    def listar_avisos(self, so_publicados: bool = True, limite: int = 50) -> list[dict[str, Any]]:
        filtro = "WHERE publicado = 1 " if so_publicados else ""
        linhas = self.banco.executar(f"SELECT * FROM avisos {filtro}ORDER BY criado_em DESC, id DESC LIMIT ?", (limite,))
        return [_aviso(l) for l in linhas]

    def aviso(self, id_: int) -> dict[str, Any] | None:
        linhas = self.banco.executar("SELECT * FROM avisos WHERE id = ?", (id_,))
        return _aviso(linhas[0]) if linhas else None

    def criar_aviso(self, titulo: str, corpo: str, autor: str, publicado: bool) -> dict[str, Any]:
        momento = iso(self.agora())
        linhas = self.banco.executar(
            "INSERT INTO avisos (titulo, corpo, autor, publicado, criado_em, atualizado_em) "
            "VALUES (?, ?, ?, ?, ?, ?) RETURNING id",
            (titulo[:MAX_AVISO_TITULO], corpo[:MAX_AVISO_CORPO], autor, 1 if publicado else 0, momento, momento),
        )
        return self.aviso(linhas[0]["id"])  # type: ignore[return-value]

    def atualizar_aviso(
        self, id_: int, titulo: str | None = None, corpo: str | None = None, publicado: bool | None = None
    ) -> dict[str, Any] | None:
        campos, valores = [], []
        if titulo is not None:
            campos.append("titulo = ?")
            valores.append(titulo[:MAX_AVISO_TITULO])
        if corpo is not None:
            campos.append("corpo = ?")
            valores.append(corpo[:MAX_AVISO_CORPO])
        if publicado is not None:
            campos.append("publicado = ?")
            valores.append(1 if publicado else 0)
        if campos:
            campos.append("atualizado_em = ?")
            valores.append(iso(self.agora()))
            self.banco.executar(f"UPDATE avisos SET {', '.join(campos)} WHERE id = ?", (*valores, id_))
        return self.aviso(id_)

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


class CacheRevogacoes:
    """Revogações ativas feitas pelo painel, relidas do banco no máximo a cada `validade` segundos.

    Se o banco falhar, fica valendo a última lista conhecida: a conferência do investidor não cai
    por causa do banco. A revogação "para valer" continua sendo a da lista assinada.
    """

    def __init__(self, repositorio: Repositorio, validade: float = 5.0, relogio: Callable[[], float] = time.monotonic):
        self.repositorio = repositorio
        self.validade = validade
        self.relogio = relogio
        self._dados: dict[tuple[str, str], dict[str, Any]] | None = None
        self._quando = 0.0
        self._trava = threading.Lock()

    def __call__(self) -> dict[tuple[str, str], dict[str, Any]]:
        agora = self.relogio()
        with self._trava:
            if self._dados is not None and agora - self._quando < self.validade:
                return self._dados
            try:
                dados: dict[tuple[str, str], dict[str, Any]] = {}
                for linha in self.repositorio.revogacoes():
                    dados.setdefault((linha["tipo"], linha["valor"]), linha)
            except Exception:  # noqa: BLE001 - banco fora do ar: mantém o que já sabia
                dados = self._dados or {}
            self._dados, self._quando = dados, agora
            return dados

    def invalidar(self) -> None:
        with self._trava:
            self._dados = None
