"""Ponto de entrada do backend (local e Vercel).

Local:  uvicorn backend.glina_confere.main:app --reload   (rodar na raiz do repositório)
Vercel: pyproject.toml -> [tool.vercel] entrypoint = "backend.glina_confere.main:app"
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from . import __version__
from .api import denuncias, painel, rotas, seguranca, transacao
from .armazenamento.banco import Banco, BancoIndisponivel
from .armazenamento.repositorio import CacheRevogacoes, RegistradorEventos, Repositorio
from .config import NA_VERCEL, Config, carregar
from .ml.servico import ServicoML
from .registro.verificador import FonteRegistro, Verificador

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
log = logging.getLogger("glina")


def criar_repositorio(config: Config) -> Repositorio | None:
    """Postgres se houver DATABASE_URL; senão SQLite local; na Vercel sem banco, None (denúncias desligadas)."""
    try:
        banco = Banco(database_url=config.database_url, sqlite=config.sqlite)
    except BancoIndisponivel:
        log.warning("Sem banco configurado: denúncias e painel desligados.")
        return None
    log.info("Banco de denúncias: %s", banco.tipo)
    return Repositorio(banco)


def criar_app(
    config: Config | None = None,
    servico_ml: ServicoML | None = None,
    verificador: Verificador | None = None,
    repositorio: Repositorio | None = None,
) -> FastAPI:
    config = config or carregar()
    app = FastAPI(
        title="Glina Confere",
        version=__version__,
        description="Antes de confiar, confere. Protótipo com dados sintéticos.",
        # Swagger só fora da Vercel: em produção não há por que expor a documentação interna.
        docs_url=None if NA_VERCEL else "/docs",
        redoc_url=None,
        openapi_url=None if NA_VERCEL else "/openapi.json",
    )
    app.state.config = config
    app.state.verificador = verificador or Verificador(
        FonteRegistro(config.registro_assinado, config.chave_publica),
        versao_minima=config.versao_minima,
    )
    app.state.ml = servico_ml or ServicoML(config.ml_dir)
    app.state.repositorio = repositorio if repositorio is not None else criar_repositorio(config)
    app.state.eventos = RegistradorEventos(app.state.repositorio)
    app.state.cache_revogacoes = None
    if app.state.repositorio is not None:
        # Revogações de emergência do painel entram na conferência (só desativam, nunca acrescentam).
        app.state.cache_revogacoes = CacheRevogacoes(app.state.repositorio)
        app.state.verificador.revogacoes_extras = app.state.cache_revogacoes

    seguranca.instalar(app, seguranca.LimiteRequisicoes(config.limite_por_minuto))
    app.include_router(rotas.router)
    app.include_router(denuncias.router)
    app.include_router(painel.router)
    app.include_router(transacao.router)

    if config.expor_ml:
        app.mount("/ml", app.state.ml.app)  # API original do Nathannael, intacta

    # O frontend compilado é montado por último para que /api tenha prioridade.
    if config.frontend_dist.is_dir():
        app.mount("/", StaticFiles(directory=config.frontend_dist, html=True), name="frontend")
    return app


app = criar_app()
