from __future__ import annotations

import base64
import json
import os
from datetime import datetime, timedelta, timezone

import pytest

from backend.glina_confere.config import RAIZ, Config
from backend.glina_confere.registro.assinatura import assinar, carregar_privada, gerar_par
from backend.glina_confere.registro.verificador import FonteRegistro, Verificador

AGORA = datetime(2026, 12, 4, 18, 0, tzinfo=timezone.utc)
ML_DIR = RAIZ / "ml" / "glina_v3"

CANAIS = [
    {"tipo": "dominio", "valor": "glina.example", "rotulo": "Site oficial", "status": "ativo"},
    {"tipo": "dominio", "valor": "suporte.glina.example", "rotulo": "Suporte", "status": "ativo"},
    {"tipo": "dominio", "valor": "promo.glina.example", "rotulo": "Campanha", "status": "revogado", "revogado_em": "2026-11-20"},
    {"tipo": "telefone", "valor": "+55 11 99000-1000", "rotulo": "WhatsApp", "status": "ativo"},
    {"tipo": "email", "valor": "atendimento@glina.example", "rotulo": "Atendimento", "status": "ativo"},
    {"tipo": "carteira", "valor": "0x7a3b9c1d2e4f5a6b7c8d9e0f1a2b3c4d5e6f7081", "rotulo": "Custódia", "status": "ativo"},
]


@pytest.fixture
def chaves(tmp_path):
    privada_pem, publica_pem = gerar_par()
    caminho_publica = tmp_path / "chave_publica.pem"
    caminho_publica.write_bytes(publica_pem)
    return carregar_privada(privada_pem), caminho_publica


@pytest.fixture
def escrever(tmp_path, chaves):
    """Grava um registro assinado com as variações que cada teste precisar."""

    def _escrever(
        versao=2,
        emitido_em=AGORA - timedelta(hours=1),
        validade=timedelta(days=7),
        canais=None,
        privada=None,
        adulterar=False,
        nome="registro.json",
    ):
        registro = {
            "emissor": "Teste",
            "versao": versao,
            "emitido_em": emitido_em.isoformat().replace("+00:00", "Z"),
            "valido_ate": (emitido_em + validade).isoformat().replace("+00:00", "Z"),
            "canais": canais if canais is not None else CANAIS,
        }
        envelope = assinar(registro, privada or chaves[0])
        if adulterar:
            dados = json.loads(base64.b64decode(envelope["payload"]))
            dados["canais"].append({"tipo": "dominio", "valor": "glina-premios.example", "rotulo": "x", "status": "ativo"})
            envelope["payload"] = base64.b64encode(json.dumps(dados).encode()).decode()
        caminho = tmp_path / nome
        caminho.write_text(json.dumps(envelope), encoding="utf-8")
        return caminho

    return _escrever


class Relogio:
    def __init__(self, agora=AGORA):
        self.agora = agora

    def __call__(self):
        return self.agora


@pytest.fixture
def verificador_para(chaves):
    def _verificador(caminho, versao_minima=0, relogio=None):
        return Verificador(FonteRegistro(caminho, chaves[1]), versao_minima, relogio=relogio or Relogio())

    return _verificador


@pytest.fixture(scope="session")
def servico_ml():
    from backend.glina_confere.ml.servico import ServicoML

    return ServicoML(ML_DIR)


POSTGRES_TESTE = os.environ.get("GLINA_TESTE_POSTGRES_URL")
SENHA_PAINEL = "senha-de-teste-bem-longa"
SEGREDO_PAINEL = "segredo-de-teste"


@pytest.fixture(
    params=[
        "sqlite",
        pytest.param(
            "postgres",
            marks=pytest.mark.skipif(not POSTGRES_TESTE, reason="defina GLINA_TESTE_POSTGRES_URL para testar no Postgres"),
        ),
    ]
)
def destino_banco(request, tmp_path):
    """Cada teste que usa banco roda no SQLite e, se configurado, num Postgres real (como o Neon)."""
    from backend.glina_confere.armazenamento.banco import Banco

    if request.param == "sqlite":
        yield {"database_url": None, "sqlite": tmp_path / "teste.db"}
        return
    Banco(database_url=POSTGRES_TESTE).apagar_tudo()
    yield {"database_url": POSTGRES_TESTE, "sqlite": None}
    Banco(database_url=POSTGRES_TESTE).apagar_tudo()


@pytest.fixture
def config_teste(tmp_path):
    def _config(registro, chave_publica, limite=100, versao_minima=0, banco=None, painel=True):
        banco = banco if banco is not None else {"database_url": None, "sqlite": tmp_path / "padrao.db"}
        return Config(
            registro_assinado=registro,
            chave_publica=chave_publica,
            versao_minima=versao_minima,
            ml_dir=ML_DIR,
            frontend_dist=tmp_path / "sem_frontend",
            limite_por_minuto=limite,
            expor_ml=True,
            painel_senha=SENHA_PAINEL if painel else None,
            painel_segredo=SEGREDO_PAINEL if painel else None,
            **banco,
        )

    return _config
