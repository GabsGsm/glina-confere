"""Configurações do backend, lidas de variáveis de ambiente com padrões para uso local.

Na Vercel o sistema de arquivos é somente leitura e cada instância começa do zero.
Por isso o registro assinado e a chave pública são arquivos versionados no repositório,
e a versão mínima aceita do registro vem de variável de ambiente.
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


def _bool(valor: str | None, padrao: bool) -> bool:
    if valor is None:
        return padrao
    return valor.strip().lower() in {"1", "true", "sim", "yes"}


def carregar() -> Config:
    env = os.environ.get
    dados = BACKEND_DIR / "dados"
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
    )
