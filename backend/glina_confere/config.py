"""Configurações do backend, lidas de variáveis de ambiente com padrões para uso local.

Na Vercel o sistema de arquivos é somente leitura e cada instância começa do zero.
Por isso o registro assinado e a chave pública são arquivos versionados no repositório,
a versão mínima aceita do registro vem de variável de ambiente e as denúncias ficam
num Postgres externo (Neon), apontado por DATABASE_URL.

Localmente, um arquivo .env na raiz do projeto é lido automaticamente (veja .env.exemplo).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
RAIZ = BACKEND_DIR.parent
NA_VERCEL = os.environ.get("VERCEL") == "1"


@dataclass(frozen=True)
class Config:
    registro_assinado: Path
    chave_publica: Path
    versao_minima: int
    ml_dir: Path
    frontend_dist: Path
    limite_por_minuto: int
    expor_ml: bool
    # Banco: DATABASE_URL (Postgres/Neon) tem prioridade; sem ele, SQLite local.
    database_url: str | None = None
    sqlite: Path | None = None
    # Painel da equipe: desligado enquanto senha e segredo não forem definidos.
    painel_senha: str | None = None
    painel_segredo: str | None = None


def _bool(valor: str | None, padrao: bool) -> bool:
    if valor is None:
        return padrao
    return valor.strip().lower() in {"1", "true", "sim", "yes"}


def ler_dotenv(caminho: Path) -> None:
    """Lê KEY=VALOR de um .env sem sobrescrever o que já está no ambiente."""
    if not caminho.is_file():
        return
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, _, valor = linha.partition("=")
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


def carregar() -> Config:
    if not NA_VERCEL:
        ler_dotenv(RAIZ / ".env")
    env = os.environ.get
    dados = BACKEND_DIR / "dados"
    sqlite_padrao = None if NA_VERCEL else BACKEND_DIR / "var" / "glina.db"
    return Config(
        # Envelope assinado gerado por scripts/assinar_registro.py. É público: pode ir para o git.
        registro_assinado=Path(env("GLINA_REGISTRO", dados / "registro_assinado.json")),
        # Chave pública confiável. A chave privada fica em segredos/ e nunca vai para o deploy.
        chave_publica=Path(env("GLINA_CHAVE_PUBLICA", dados / "chave_publica.pem")),
        # Registro com versão menor que esta é recusado (proteção contra voltar a uma lista antiga).
        versao_minima=int(env("GLINA_VERSAO_MINIMA", "0")),
        # Pacote do Nathannael, usado sem alterações.
        ml_dir=Path(env("GLINA_ML_DIR", RAIZ / "ml" / "glina_v3")),
        frontend_dist=Path(env("GLINA_FRONTEND_DIST", RAIZ / "frontend" / "dist")),
        limite_por_minuto=int(env("GLINA_LIMITE_POR_MINUTO", "30")),
        # Expõe a API original do Nathannael em /ml (Swagger em /ml/docs). Desligado na Vercel.
        expor_ml=_bool(env("GLINA_EXPOR_ML"), padrao=not NA_VERCEL),
        database_url=env("DATABASE_URL") or None,
        sqlite=Path(env("GLINA_SQLITE")) if env("GLINA_SQLITE") else sqlite_padrao,
        painel_senha=env("GLINA_PAINEL_SENHA") or None,
        painel_segredo=env("GLINA_PAINEL_SEGREDO") or None,
    )
