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
CREATE TABLE IF NOT EXISTS usuarios (
    id {id},
    login TEXT NOT NULL UNIQUE,
    nome TEXT NOT NULL,
    senha_hash TEXT NOT NULL,
    papel TEXT NOT NULL DEFAULT 'analista',
    ativo INTEGER NOT NULL DEFAULT 1,
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS revogacoes (
    id {id},
    tipo TEXT NOT NULL,
    valor TEXT NOT NULL,
    motivo TEXT NOT NULL,
    responsavel TEXT NOT NULL,
    criada_em TEXT NOT NULL,
    ativa INTEGER NOT NULL DEFAULT 1,
    desfeita_em TEXT,
    desfeita_por TEXT
);
CREATE INDEX IF NOT EXISTS idx_revogacoes_ativa ON revogacoes (ativa);
CREATE TABLE IF NOT EXISTS avisos (
    id {id},
    titulo TEXT NOT NULL,
    corpo TEXT NOT NULL,
    autor TEXT NOT NULL,
    publicado INTEGER NOT NULL DEFAULT 1,
    criado_em TEXT NOT NULL,
    atualizado_em TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_avisos_criado ON avisos (criado_em);
"""

# Colunas acrescentadas depois da primeira versão. CREATE TABLE IF NOT EXISTS não mexe em
# tabela que já existe (como a do Neon em produção), então elas entram por ALTER TABLE.
COLUNAS_NOVAS = (
    ("denuncias", "evidencias", "TEXT"),
    ("denuncias", "historico", "TEXT"),
)

TABELAS = ("denuncias", "eventos", "usuarios", "revogacoes", "avisos")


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
                self._migrar(conn)
            self._pronto = True

    def _migrar(self, conn) -> None:
        for tabela, coluna, tipo in COLUNAS_NOVAS:
            if self.tipo == "postgres":
                conn.execute(f"ALTER TABLE {tabela} ADD COLUMN IF NOT EXISTS {coluna} {tipo}")
            else:
                existentes = {linha[1] for linha in conn.execute(f"PRAGMA table_info({tabela})").fetchall()}
                if coluna not in existentes:
                    conn.execute(f"ALTER TABLE {tabela} ADD COLUMN {coluna} {tipo}")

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
            for tabela in TABELAS:
                conn.execute(f"DROP TABLE IF EXISTS {tabela}")
        self._pronto = False
