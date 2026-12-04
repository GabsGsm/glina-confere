"""Antes de assinar: decodificação, risco, imitação da carteira oficial e simulação."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from backend.glina_confere.main import criar_app

from .conftest import AGORA

USDT = "0x4a5e8f2b9c1d3e6f7a8b9c0d1e2f3a4b5c6d7e8f"
NFT = "0x2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d"
CUSTODIA = "0x7a3b9c1d2e4f5a6b7c8d9e0f1a2b3c4d5e6f7081"  # carteira oficial da lista de teste
GOLPISTA = "0x9f3a6c2e8b1d4f7a0c5e9b3d6f2a8c1e4b7d0f95"
IMITACAO = "0x7a3b51e09c4d8f2a6b1e7c3d9f0a5b8e2c4d7081"  # mesmo começo e mesmo fim da oficial
DESCONHECIDO = "0xd15c0de5e1f2a3b4c5d6e7f8091a2b3c4d5e6f70"
MAX = 2**256 - 1


def palavra(valor: int | str) -> str:
    return format(int(valor, 16) if isinstance(valor, str) else valor, "064x")


def dados(seletor: str, *args) -> str:
    return "0x" + seletor + "".join(palavra(a) for a in args)


@pytest.fixture
def cliente(escrever, chaves, config_teste, servico_ml):
    return TestClient(criar_app(config_teste(escrever(), chaves[1]), servico_ml=servico_ml))


def conferir(cliente, contrato, hexa, valor_eth=None):
    resposta = cliente.post("/api/transacao", json={"contrato": contrato, "dados": hexa, "valor_eth": valor_eth})
    assert resposta.status_code == 200, resposta.text
    return resposta.json()


def test_transferencia_para_a_custodia_oficial_e_risco_baixo(cliente):
    r = conferir(cliente, USDT, dados("a9059cbb", CUSTODIA, 100 * 10**6))
    assert (r["risco"], r["funcao"]) == ("baixo", "transfer")
    assert "100 USDT-teste" in r["resumo"]
    destino = next(e for e in r["enderecos"] if e["papel"] == "destino")
    assert destino["estado"] == "RECONHECIDO"
    assert r["simulacao"]["linhas"][0] == {"item": "Seu saldo", "antes": "1.000", "depois": "900"}


def test_permissao_ilimitada_para_desconhecido_e_perigo(cliente):
    r = conferir(cliente, USDT, dados("095ea7b3", GOLPISTA, MAX))
    assert r["risco"] == "perigo"
    assert "TODOS os seus USDT-teste, sem limite" in r["resumo"]
    assert any("ilimitada" in m.lower() for m in r["motivos"])
    assert r["simulacao"]["linhas"][1]["depois"] == "tudo, sem limite"


def test_permissao_ilimitada_ate_para_oficial_pede_atencao(cliente):
    assert conferir(cliente, USDT, dados("095ea7b3", CUSTODIA, MAX))["risco"] == "atencao"


def test_destino_imitando_a_carteira_oficial_e_perigo(cliente):
    r = conferir(cliente, USDT, dados("a9059cbb", IMITACAO, 500 * 10**6))
    assert r["risco"] == "perigo"
    destino = next(e for e in r["enderecos"] if e["papel"] == "destino")
    assert destino["parecido_com"] == [CUSTODIA]


def test_acesso_a_toda_a_colecao_nft_e_perigo_e_desligar_e_baixo(cliente):
    assert conferir(cliente, NFT, dados("a22cb465", GOLPISTA, 1))["risco"] == "perigo"
    desligar = conferir(cliente, NFT, dados("a22cb465", GOLPISTA, 0))
    assert desligar["risco"] == "baixo" and "REMOVER" in desligar["resumo"]


def test_zerar_permissao_e_revogar(cliente):
    r = conferir(cliente, USDT, dados("095ea7b3", GOLPISTA, 0))
    assert r["risco"] == "baixo" and "REMOVER" in r["resumo"]


def test_contrato_ou_funcao_desconhecidos_pedem_atencao(cliente):
    assert conferir(cliente, DESCONHECIDO, dados("095ea7b3", CUSTODIA, 10))["risco"] == "atencao"
    r = conferir(cliente, USDT, "0xdeadbeef" + "00" * 32)
    assert (r["risco"], r["funcao"]) == ("atencao", "desconhecida")


def test_transferencia_maior_que_o_saldo_ficticio_falharia(cliente):
    r = conferir(cliente, USDT, dados("a9059cbb", CUSTODIA, 5_000 * 10**6))
    assert r["simulacao"]["linhas"][0]["depois"] == "falharia: saldo insuficiente"


def test_envio_de_eth_sem_dados_para_imitacao(cliente):
    r = conferir(cliente, IMITACAO, "", valor_eth="0,5")
    assert r["risco"] == "perigo" and r["funcao"] == "envio de ETH"


@pytest.mark.parametrize(
    "contrato,hexa",
    [
        ("glina.example", dados("a9059cbb", CUSTODIA, 1)),
        (USDT, "0xa9059cbbzz"),
        (USDT, "0xa9059cbb" + "00" * 10),  # parâmetros faltando
        (USDT, dados("a9059cbb", "f" * 64, 1)),  # endereço com lixo nos 12 primeiros bytes
        (USDT, "0xa905"),
    ],
)
def test_entrada_invalida_da_422_com_mensagem(cliente, contrato, hexa):
    resposta = cliente.post("/api/transacao", json={"contrato": contrato, "dados": hexa})
    assert resposta.status_code == 422
    assert isinstance(resposta.json()["detail"], str)


def test_lista_vencida_nao_confirma_nenhum_endereco(escrever, chaves, config_teste, servico_ml):
    from datetime import timedelta

    vencida = escrever(emitido_em=AGORA - timedelta(days=30), validade=timedelta(days=7))
    cliente = TestClient(criar_app(config_teste(vencida, chaves[1]), servico_ml=servico_ml))
    r = conferir(cliente, USDT, dados("a9059cbb", CUSTODIA, 1))
    assert r["risco"] == "atencao"
    assert all(e["estado"] == "INCONCLUSIVO" for e in r["enderecos"])


def test_denuncia_de_transacao_e_redecodificada_no_servidor(escrever, chaves, config_teste, servico_ml, destino_banco):
    cliente = TestClient(criar_app(config_teste(escrever(), chaves[1], banco=destino_banco), servico_ml=servico_ml))
    corpo = {
        "canal_recebido": "site", "nivel": "reconhecido", "contatos": [], "texto": "qualquer coisa",
        "transacao": {"contrato": USDT, "dados": dados("095ea7b3", GOLPISTA, MAX)},
    }
    assert cliente.post("/api/denuncias", json=corpo).status_code == 201
    token = cliente.post("/api/painel/entrar", json={"senha": "senha-de-teste-bem-longa"}).json()["token"]
    headers = {"Authorization": f"Bearer {token}"}
    [denuncia] = cliente.get("/api/painel/denuncias", headers=headers).json()["denuncias"]
    assert denuncia["nivel"] == "perigo"  # o risco é o do servidor, não o "reconhecido" enviado
    assert [c["valor"] for c in denuncia["contatos"]] == [GOLPISTA]  # o token de teste não vira suspeito
    assert denuncia["evidencias"]["transacao"]["funcao"] == "approve"
    assert denuncia["texto"] is None
    golpes = cliente.get("/api/painel/golpes", headers=headers).json()["golpes"]
    assert golpes[0]["valor"] == GOLPISTA
    ruim = {**corpo, "transacao": {"contrato": USDT, "dados": "0xzz"}}
    assert cliente.post("/api/denuncias", json=ruim).status_code == 422
