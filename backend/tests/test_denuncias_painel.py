"""Denúncia do investidor e painel da equipe, ponta a ponta pela API."""
from __future__ import annotations

import logging
import re
import time
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from backend.glina_confere.api.painel import emitir_token, token_valido
from backend.glina_confere.main import criar_app

from .conftest import AGORA, SEGREDO_PAINEL, SENHA_PAINEL

GOLPE = {"tipo": "dominio", "valor": "https://glina-suporte.example/login"}


@pytest.fixture
def app_banco(escrever, chaves, config_teste, servico_ml, destino_banco):
    def _app(limite=100, painel=True, banco=None, **registro):
        config = config_teste(escrever(**registro), chaves[1], limite=limite, painel=painel,
                              banco=destino_banco if banco is None else banco)
        return TestClient(criar_app(config, servico_ml=servico_ml))

    return _app


def entrar(cliente: TestClient) -> dict[str, str]:
    resposta = cliente.post("/api/painel/entrar", json={"senha": SENHA_PAINEL})
    assert resposta.status_code == 200
    return {"Authorization": f"Bearer {resposta.json()['token']}"}


def denunciar(cliente: TestClient, **extra) -> dict:
    corpo = {"canal_recebido": "whatsapp", "nivel": "perigo", "contatos": [GOLPE], **extra}
    resposta = cliente.post("/api/denuncias", json=corpo)
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


# ---------- Denúncia ----------
def test_denuncia_devolve_protocolo(app_banco):
    dados = denunciar(app_banco())
    assert re.fullmatch(r"GC-[A-Z2-9]{4}-[A-Z2-9]{4}", dados["protocolo"])
    assert "Recebemos" in dados["mensagem"]


def test_servidor_reconfere_os_contatos(app_banco):
    cliente = app_banco()
    denunciar(cliente, contatos=[GOLPE, {"tipo": "dominio", "valor": "GLINA.example"}, {"tipo": "telefone", "valor": "abc"}])
    [denuncia] = cliente.get("/api/painel/denuncias", headers=entrar(cliente)).json()["denuncias"]
    assert denuncia["contatos"] == [
        {"tipo": "dominio", "valor": "glina-suporte.example", "estado": "NAO_RECONHECIDO", "parecido_com": ["glina.example"]},
        {"tipo": "dominio", "valor": "glina.example", "estado": "RECONHECIDO", "parecido_com": []},
    ]  # telefone ilegível ficou de fora; estados vêm do registro assinado


def test_texto_so_e_guardado_com_autorizacao(app_banco):
    cliente = app_banco()
    denunciar(cliente, texto="mensagem do golpista", autoriza_texto=False)
    denunciar(cliente, texto="mensagem autorizada", autoriza_texto=True)
    textos = [d["texto"] for d in cliente.get("/api/painel/denuncias", headers=entrar(cliente)).json()["denuncias"]]
    assert textos == ["mensagem autorizada", None]


@pytest.mark.parametrize(
    "corpo",
    [
        {"canal_recebido": "whatsapp", "nivel": "perigo", "contatos": []},
        {"canal_recebido": "whatsapp", "nivel": "perigo", "contatos": [], "texto": "sem autorizar"},
        {"canal_recebido": "whatsapp", "nivel": "perigo", "contatos": [{"tipo": "dominio", "valor": "???"}]},
        {"canal_recebido": "fax", "nivel": "perigo", "contatos": [GOLPE]},
        {"canal_recebido": "sms", "nivel": "golpe", "contatos": [GOLPE]},
    ],
)
def test_denuncia_invalida_da_422(app_banco, corpo):
    assert app_banco().post("/api/denuncias", json=corpo).status_code == 422


def test_sem_banco_denuncia_e_painel_ficam_desligados_mas_a_conferencia_segue(app_banco):
    cliente = app_banco(banco={"database_url": None, "sqlite": None})
    assert cliente.post("/api/denuncias", json={"canal_recebido": "sms", "nivel": "perigo", "contatos": [GOLPE]}).status_code == 503
    assert cliente.post("/api/conferir", json={"link": "https://glina.example"}).status_code == 200


def test_log_da_denuncia_nao_guarda_conteudo(app_banco, caplog):
    with caplog.at_level(logging.INFO, logger="glina.auditoria"):
        denunciar(app_banco(), texto="minha senha é 998877", autoriza_texto=True)
    registros = " ".join(r.getMessage() for r in caplog.records if r.name == "glina.auditoria")
    assert "denuncia_criada" in registros
    assert "998877" not in registros and "glina-suporte" not in registros


# ---------- Acesso ao painel ----------
def test_painel_sem_configuracao_fica_desligado(app_banco):
    assert app_banco(painel=False).post("/api/painel/entrar", json={"senha": "qualquer"}).status_code == 503


def test_senha_errada_da_401_e_vira_evento(app_banco):
    cliente = app_banco()
    assert cliente.post("/api/painel/entrar", json={"senha": "errada"}).status_code == 401
    eventos = cliente.get("/api/painel/resumo", headers=entrar(cliente)).json()["eventos_recentes"]
    assert [e["tipo"] for e in eventos] == ["login_falhou"]


@pytest.mark.parametrize("cabecalho", [None, "Bearer abc", "Bearer abc.def"])
def test_rotas_do_painel_exigem_sessao(app_banco, cabecalho):
    cliente = app_banco()
    headers = {"Authorization": cabecalho} if cabecalho else {}
    assert cliente.get("/api/painel/denuncias", headers=headers).status_code == 401
    assert cliente.get("/api/painel/resumo", headers=headers).status_code == 401
    assert cliente.patch("/api/painel/denuncias/1", json={"status": "resolvida"}, headers=headers).status_code == 401


def test_token_expira_e_nao_aceita_outro_segredo():
    token = emitir_token(SEGREDO_PAINEL, agora=1_000)
    assert token_valido(token, SEGREDO_PAINEL, agora=1_001)
    assert not token_valido(token, SEGREDO_PAINEL, agora=1_000 + 8 * 3600 + 1)
    assert not token_valido(token, "outro-segredo", agora=1_001)
    assert token_valido(emitir_token(SEGREDO_PAINEL, time.time()), SEGREDO_PAINEL, time.time())


# ---------- Fila de denúncias ----------
def test_equipe_atualiza_a_denuncia(app_banco):
    cliente = app_banco()
    headers = entrar(cliente)
    denunciar(cliente)
    [denuncia] = cliente.get("/api/painel/denuncias", headers=headers).json()["denuncias"]
    resposta = cliente.patch(
        f"/api/painel/denuncias/{denuncia['id']}",
        json={"status": "em_analise", "responsavel": "Gabriel", "nota": "Evidências preservadas"},
        headers=headers,
    )
    assert resposta.json()["status"] == "em_analise"
    assert cliente.get("/api/painel/denuncias?status=em_analise", headers=headers).json()["denuncias"][0]["nota"] == "Evidências preservadas"
    assert cliente.patch("/api/painel/denuncias/99999", json={"status": "resolvida"}, headers=headers).status_code == 404
    assert cliente.patch(f"/api/painel/denuncias/{denuncia['id']}", json={"status": "sumiu"}, headers=headers).status_code == 422


# ---------- Alertas de incidente ----------
def test_tres_denuncias_do_mesmo_golpe_geram_alerta(app_banco):
    cliente = app_banco()
    for _ in range(3):
        denunciar(cliente)
    resumo = cliente.get("/api/painel/resumo", headers=entrar(cliente)).json()
    assert resumo["denuncias_24h"] == 3
    assert resumo["mais_denunciados_24h"][0] == {"tipo": "dominio", "valor": "glina-suporte.example", "total": 3, "estado": "NAO_RECONHECIDO"}
    assert [a["titulo"] for a in resumo["alertas"]] == ["Golpe em circulação"]


def test_canal_oficial_denunciado_vira_alerta_critico(app_banco):
    cliente = app_banco()
    for _ in range(3):
        denunciar(cliente, contatos=[{"tipo": "telefone", "valor": "(11) 99000-1000"}])
    alerta = cliente.get("/api/painel/resumo", headers=entrar(cliente)).json()["alertas"][0]
    assert (alerta["nivel"], alerta["titulo"]) == ("critico", "Canal oficial possivelmente comprometido")


def test_lista_oficial_vencida_vira_alerta_e_evento(app_banco):
    cliente = app_banco(emitido_em=AGORA - timedelta(days=30), validade=timedelta(days=7))
    cliente.post("/api/conferir", json={"link": "https://glina.example"})
    resumo = cliente.get("/api/painel/resumo", headers=entrar(cliente)).json()
    assert resumo["alertas"][0]["titulo"] == "Lista oficial indisponível"
    assert {"tipo": "lista_invalida", "detalhe": "registro_vencido"}.items() <= resumo["eventos_recentes"][0].items()


def test_excesso_de_consultas_vira_um_evento_sem_inundar_o_banco(app_banco):
    cliente = app_banco(limite=2)
    codigos = [cliente.post("/api/verificar", json={"valor": "glina.example"}).status_code for _ in range(8)]
    assert codigos.count(429) == 6
    headers = {"Authorization": f"Bearer {emitir_token(SEGREDO_PAINEL, time.time())}"}
    eventos = cliente.get("/api/painel/resumo", headers=headers).json()["eventos_recentes"]
    assert [e["tipo"] for e in eventos].count("limite_excedido") == 1
