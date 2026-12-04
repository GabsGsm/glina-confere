"""Normalização e extração: o que a pessoa cola vira algo comparável com o registro."""
from __future__ import annotations

import pytest

from backend.glina_confere.registro.extracao import extrair
from backend.glina_confere.registro.normalizacao import detectar_tipo, normalizar


@pytest.mark.parametrize(
    "entrada, host, aviso",
    [
        ("HTTPS://Glina.Example./Extrato?x=1", "glina.example", None),
        ("glina.example", "glina.example", None),
        ("https://glina.example@golpe.example/login", "golpe.example", "usa_arroba_para_disfarcar"),
        ("https://glinа.example", "xn--glin-83d.example", "caracteres_estrangeiros"),
        ("bit.ly/3xYz", "bit.ly", "link_encurtado"),
        ("http://glina.example", "glina.example", "sem_https"),
    ],
)
def test_dominio(entrada, host, aviso):
    ident = normalizar(entrada, "dominio")
    assert ident.valor == host
    if aviso:
        assert aviso in ident.avisos


@pytest.mark.parametrize("entrada", ["(11) 99000-1000", "+55 11 99000-1000", "11990001000", "+55 (11) 9 9000-1000"])
def test_telefone_vira_e164(entrada):
    assert normalizar(entrada, "telefone").valor == "+5511990001000"


def test_email_e_carteira():
    assert normalizar("mailto:Atendimento@Glina.Example").valor == "atendimento@glina.example"
    carteira = "0x7A3B9C1D2E4F5A6B7C8D9E0F1A2B3C4D5E6F7081"
    assert normalizar(carteira).valor == carteira.lower()


@pytest.mark.parametrize(
    "entrada, tipo",
    [
        ("0x7a3b9c1d2e4f5a6b7c8d9e0f1a2b3c4d5e6f7081", "carteira"),
        ("atendimento@glina.example", "email"),
        ("(11) 99000-1000", "telefone"),
        ("glina.example/extrato", "dominio"),
    ],
)
def test_detecta_tipo(entrada, tipo):
    assert detectar_tipo(entrada) == tipo


@pytest.mark.parametrize("entrada", ["", "???", "isto não é um link", "0x123"])
def test_entradas_invalidas_sao_recusadas(entrada):
    with pytest.raises(ValueError):
        normalizar(entrada)


def test_extrai_todos_os_identificadores_da_mensagem():
    texto = (
        "Olá! Sua conta foi bloqueada. Acesse https://glina-suporte.example/login, "
        "ligue (11) 99000-2000 ou escreva para suporte.glina@gmail.com. "
        "Pague R$ 1.000,00 para a carteira 0x7a3b9c00000000000000000000000000000f7081. Protocolo 2026."
    )
    achados = {(i.tipo, i.valor) for i in extrair(texto)}
    assert achados == {
        ("dominio", "glina-suporte.example"),
        ("telefone", "+5511990002000"),
        ("email", "suporte.glina@gmail.com"),
        ("carteira", "0x7a3b9c00000000000000000000000000000f7081"),
    }


def test_dominio_do_email_nao_vira_link():
    assert [i.tipo for i in extrair("Escreva para atendimento@glina.example.")] == ["email"]


def test_link_sem_esquema_e_pontuacao_final():
    assert [i.valor for i in extrair("Veja em glina.example/extrato.")] == ["glina.example"]


def test_valores_e_numeros_soltos_nao_viram_identificador():
    assert extrair("Rendimento de 1.250,30 em 12/2026, versão 2.1, protocolo 20261204.") == []
