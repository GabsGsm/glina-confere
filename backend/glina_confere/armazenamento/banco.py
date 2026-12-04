"""Conexão com o banco: SQLite no computador e nos testes, Postgres (Neon) em produção.

O mesmo SQL roda nos dois. As consultas são escritas com "?" e, no Postgres, viram "%s".
Datas são guardadas como texto ISO em UTC ("2026-12-04T21:15:00Z"), que ordena certo
nos dois bancos sem depender de tipos específicos.
"""
from __future__ import annotations

import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

ID_SQLITE = "INTEGER PRIMARY KEY AUTOINCREMENT"
ID_POSTGRES = "BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY"

ESQUEMA = """
CREATE TABLE IF NOT EXISTS denuncias (
    id {id},
    protocolo TEXT NOT NULL UNIQUE,
    criada_em TEXT NOT NULL,
    atualizada_em TEXT NOT NULL,
    canal_recebido TEXT NOT NULL,
    nivel TEXT NOT NULL,
    contatos TEXT NOT NULL,
    texto TEXT,
    status TEXT NOT NULL DEFAULT 'nova',
    responsavel TEXT,
    nota TEXT
);
CREATE INDEX IF NOT EXISTS idx_denuncias_criada ON denuncias (criada_em);
CREATE INDEX IF NOT EXISTS idx_denuncias_status ON denuncias (status);
CREATE TABLE IF NOT EXISTS eventos (
    id {id},
    criado_em TEXT NOT NULL,
    tipo TEXT NOT NULL,
    detalhe TEXT
);
CREATE INDEX IF NOT EXISTS idx_eventos_tipo_data ON eventos (tipo, criado_em);
"""


class BancoIndisponivel(RuntimeError):
    pass


class Banco:
    def __init__(self, database_url: str | None = None, sqlite: Path | None = None):
        if database_url:
            self.tipo = "postgres"
        elif sqlite:
            self.tipo = "sqlite"
            Path(sqlite).parent.mkdir(parents=True, exist_ok=True)
        else:
            raise BancoIndisponivel("Nenhum banco configurado (defina DATABASE_URL)")
        self._url = database_url
        self._sqlite = Path(sqlite) if sqlite else None
        self._pronto = False
        self._trava = threading.Lock()

    @contextmanager
    def conexao(self) -> Iterator[Any]:
        if self.tipo == "postgres":
            import psycopg
            from psycopg.rows import dict_row

            # prepare_threshold=None: o pooler do Neon (PgBouncer, modo transação) não guarda
            # comandos preparados entre conexões; desligar evita erros intermitentes.
            conn = psycopg.connect(self._url, row_factory=dict_row, prepare_threshold=None, connect_timeout=5)
        else:
            conn = sqlite3.connect(self._sqlite, timeout=5)
            conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def _sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if self.tipo == "postgres" else sql

    def preparar(self) -> None:
        """Cria as tabelas na primeira vez que a instância usa o banco."""
        if self._pronto:
            return
        with self._trava:
            if self._pronto:
                return
            ddl = ESQUEMA.format(id=ID_POSTGRES if self.tipo == "postgres" else ID_SQLITE)
            with self.conexao() as conn:
                for comando in filter(None, (c.strip() for c in ddl.split(";"))):
                    conn.execute(comando)
            self._pronto = True

    def executar(self, sql: str, parametros: tuple = ()) -> list[dict[str, Any]]:
        """Executa e devolve as linhas (vazio se a consulta não retornar nada)."""
        self.preparar()
        with self.conexao() as conn:
            cursor = conn.execute(self._sql(sql), parametros)
            if cursor.description is None:
                return []
            return [dict(linha) for linha in cursor.fetchall()]

    def apagar_tudo(self) -> None:
        """Só para testes: remove as tabelas."""
        with self.conexao() as conn:
            conn.execute("DROP TABLE IF EXISTS denuncias")
            conn.execute("DROP TABLE IF EXISTS eventos")
        self._pronto = False
