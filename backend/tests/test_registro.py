"""Registro assinado: os 6 casos do Nathannael mais os casos de borda do guia do desafio."""
from __future__ import annotations

import json
import os
from datetime import timedelta

import pytest

from backend.glina_confere.registro.assinatura import carregar_privada, gerar_par
from backend.glina_confere.registro.normalizacao import normalizar
from backend.glina_confere.registro.verificador import Estado

from .conftest import AGORA, ML_DIR, Relogio

CASOS = json.loads((ML_DIR / "datasets" / "casos_verificacao.json").read_text(encoding="utf-8"))


def montar_caso(numero, escrever, verificador_para):
    """Traduz cada condição de casos_verificacao.json em um registro concreto."""
    if numero == 1:  # assinatura válida, canal consta, vigente
        return verificador_para(escrever()), "https://glina.example/extrato"
    if numero == 2:  # canal ausente
        return verificador_para(escrever()), "https://meubanco.example"
    if numero == 3:  # assinatura inválida
        return verificador_para(escrever(adulterar=True)), "https://glina.example"
    if numero == 4:  # registro vencido
        caminho = escrever(emitido_em=AGORA - timedelta(days=10), validade=timedelta(days=7))
        return verificador_para(caminho), "https://glina.example"
    if numero == 5:  # canal revogado
        return verificador_para(escrever()), "https://promo.glina.example/oferta"
    if numero == 6:  # versão antiga
        return verificador_para(escrever(versao=1), versao_minima=2), "https://glina.example"
    raise AssertionError(f"Caso {numero} sem cenário de teste")


@pytest.mark.parametrize("caso", CASOS, ids=lambda c: f"caso{c['caso']}")
def test_casos_de_verificacao_do_pacote(caso, escrever, verificador_para):
    verificador, valor = montar_caso(caso["caso"], escrever, verificador_para)
    resultado = verificador.verificar(normalizar(valor))
    assert resultado.estado.value == caso["esperado"], caso["condicao"]


def test_assinado_por_outra_chave_e_inconclusivo(escrever, verificador_para):
    outra = carregar_privada(gerar_par()[0])
    resultado = verificador_para(escrever(privada=outra)).verificar(normalizar("glina.example"))
    assert resultado.estado is Estado.INCONCLUSIVO
    assert resultado.motivo == "assinatura_invalida"


def test_registro_ausente_e_inconclusivo(tmp_path, verificador_para):
    resultado = verificador_para(tmp_path / "nao_existe.json").verificar(normalizar("glina.example"))
    assert resultado.estado is Estado.INCONCLUSIVO
    assert resultado.motivo == "registro_indisponivel"


def test_registro_com_conteudo_invalido_e_inconclusivo(escrever, verificador_para):
    caminho = escrever(canais=[{"tipo": "fax", "valor": "123", "status": "ativo"}])
    resultado = verificador_para(caminho).verificar(normalizar("glina.example"))
    assert resultado.motivo == "registro_malformado"


def test_vencimento_e_conferido_a_cada_consulta(escrever, verificador_para):
    relogio = Relogio()
    verificador = verificador_para(escrever(validade=timedelta(days=1)), relogio=relogio)
    assert verificador.verificar(normalizar("glina.example")).estado is Estado.RECONHECIDO
    relogio.agora = AGORA + timedelta(days=2)  # o mesmo registro em cache venceu
    resultado = verificador.verificar(normalizar("glina.example"))
    assert resultado.estado is Estado.INCONCLUSIVO
    assert resultado.motivo == "registro_vencido"


def test_volta_para_versao_antiga_na_mesma_instancia_e_recusada(escrever, verificador_para):
    caminho = escrever(versao=3)
    verificador = verificador_para(caminho)
    assert verificador.verificar(normalizar("glina.example")).estado is Estado.RECONHECIDO
    escrever(versao=2)
    os.utime(caminho, (1, 1))  # garante que o cache perceba a troca do arquivo
    resultado = verificador.verificar(normalizar("glina.example"))
    assert resultado.motivo == "versao_antiga"


def test_cache_nao_mantem_lista_desatualizada(escrever, verificador_para):
    caminho = escrever(canais=[{"tipo": "dominio", "valor": "glina.example", "rotulo": "x", "status": "ativo"}])
    verificador = verificador_para(caminho)
    assert verificador.verificar(normalizar("glina.example")).estado is Estado.RECONHECIDO
    escrever(versao=3, canais=[{"tipo": "dominio", "valor": "glina.example", "rotulo": "x", "status": "revogado"}])
    os.utime(caminho, (1, 1))
    assert verificador.verificar(normalizar("glina.example")).estado is Estado.REVOGADO


def test_resultado_reconhecido_traz_versao_e_validade(escrever, verificador_para):
    resultado = verificador_para(escrever()).verificar(normalizar("glina.example"))
    assert resultado.registro["versao"] == 2
    assert resultado.registro["valido_ate"].startswith("2026-12-11")


@pytest.mark.parametrize(
    "entrada, esperado",
    [
        ("https://g1ina.example/login", "glina.example"),  # número no lugar de letra
        ("glina-suporte.example/login", "glina.example"),  # marca com hífen
        ("https://glina.example.premios.example/", "glina.example"),  # subdomínio enganoso
        ("https://glinа.example", "glina.example"),  # "а" cirílico
        ("suporte.glina@gmail.com", "glina.example"),  # marca no nome do remetente
        ("0x7a3b9c00000000000000000000000000000f7081", "0x7a3b9c1d2e4f5a6b7c8d9e0f1a2b3c4d5e6f7081"),
    ],
)
def test_imitacoes_apontam_o_canal_oficial_parecido(entrada, esperado, escrever, verificador_para):
    resultado = verificador_para(escrever()).verificar(normalizar(entrada))
    assert resultado.estado is Estado.NAO_RECONHECIDO
    assert resultado.motivo == "parecido_com_oficial"
    assert resultado.parecido_com == [esperado]


@pytest.mark.parametrize("entrada", ["https://meubanco.example", "contato@outraempresa.example", "+55 21 98888-7777"])
def test_canal_sem_relacao_nao_e_chamado_de_imitacao(entrada, escrever, verificador_para):
    resultado = verificador_para(escrever()).verificar(normalizar(entrada))
    assert resultado.estado is Estado.NAO_RECONHECIDO
    assert resultado.parecido_com == []


def test_email_nao_listado_em_dominio_oficial(escrever, verificador_para):
    resultado = verificador_para(escrever()).verificar(normalizar("financeiro@glina.example"))
    assert resultado.estado is Estado.NAO_RECONHECIDO
    assert resultado.motivo == "email_nao_listado"
