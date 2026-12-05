"""Rotas HTTP: contrato, mensagens ao usuário, limites e cabeçalhos de segurança."""
from __future__ import annotations

import logging
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from backend.glina_confere.main import criar_app
from backend.glina_confere.ml.servico import ModeloAlterado, conferir_modelos

from .conftest import ML_DIR


@pytest.fixture
def cliente(escrever, chaves, config_teste, servico_ml):
    def _cliente(limite=100, **registro):
        config = config_teste(escrever(**registro), chaves[1], limite=limite)
        return TestClient(criar_app(config, servico_ml=servico_ml))

    return _cliente


def test_saude_e_registro_publico(cliente):
    c = cliente()
    assert c.get("/api/saude").json()["registro"]["valido"] is True
    registro = c.get("/api/registro").json()
    assert registro["valido"] is True
    assert {"tipo": "dominio", "valor": "glina.example"}.items() <= registro["canais"][0].items()


def test_verificar_link_oficial(cliente):
    resposta = cliente().post("/api/verificar", json={"valor": "https://glina.example/extrato"})
    assert resposta.status_code == 200
    assert resposta.json()["estado"] == "RECONHECIDO"
    assert resposta.json()["explicacao"]


def test_verificar_valor_ilegivel_da_422(cliente):
    assert cliente().post("/api/verificar", json={"valor": "???"}).status_code == 422


@pytest.mark.parametrize("corpo", [{}, {"texto": "   "}, {"texto": "", "link": ""}])
def test_conferir_sem_conteudo_da_422(cliente, corpo):
    assert cliente().post("/api/conferir", json=corpo).status_code == 422


def test_conferir_texto_grande_demais_da_422(cliente):
    assert cliente().post("/api/conferir", json={"texto": "a" * 10_001}).status_code == 422


def test_golpe_com_link_imitando_e_perigo(cliente):
    texto = "URGENTE! Sua conta será bloqueada hoje. Acesse glina-suporte.example e confirme sua senha."
    dados = cliente().post("/api/conferir", json={"texto": texto}).json()
    assert dados["resumo"]["nivel"] == "perigo"
    assert dados["canais"][0]["parecido_com"] == ["glina.example"]
    assert dados["indicios"]["analise_principal"]["alerta"] is True


def test_link_oficial_sozinho_e_reconhecido(cliente):
    dados = cliente().post("/api/conferir", json={"link": "https://glina.example/extrato"}).json()
    assert dados["resumo"]["nivel"] == "reconhecido"
    assert dados["canais"][0]["estado"] == "RECONHECIDO"


def test_canal_revogado_e_perigo(cliente):
    dados = cliente().post("/api/conferir", json={"link": "https://promo.glina.example"}).json()
    assert dados["resumo"]["nivel"] == "perigo"
    assert "desativado" in dados["resumo"]["mensagem"]


def test_registro_vencido_nunca_vira_reconhecido(cliente, escrever):
    from .conftest import AGORA

    c = cliente(emitido_em=AGORA - timedelta(days=30), validade=timedelta(days=7))
    dados = c.post("/api/conferir", json={"link": "https://glina.example"}).json()
    assert dados["canais"][0]["estado"] == "INCONCLUSIVO"
    assert dados["resumo"]["nivel"] != "reconhecido"


def test_contrato_original_do_nathannael_continua_em_ml(cliente):
    resposta = cliente().post("/ml/analyze", json={"text": "Seu extrato está disponível no aplicativo oficial."})
    assert resposta.status_code == 200
    assert resposta.json()["autenticidade"] == "NAO_VERIFICADA"


def test_limite_de_requisicoes_devolve_429(cliente):
    c = cliente(limite=3)
    codigos = [c.post("/api/verificar", json={"valor": "glina.example"}).status_code for _ in range(4)]
    assert codigos == [200, 200, 200, 429]
    resposta = c.post("/api/verificar", json={"valor": "glina.example"})
    assert int(resposta.headers["Retry-After"]) >= 1


def test_host_malformado_nao_escapa_do_limite(cliente):
    """Regressão: com Host "site/x", request.url.path vira "/x/api/..." e o limite não era aplicado."""
    c = cliente(limite=3)
    codigos = [
        c.post("/api/verificar", json={"valor": "glina.example"}, headers={"host": "glina.example/x"}).status_code
        for _ in range(5)
    ]
    assert codigos == [200, 200, 200, 429, 429]


def test_cabecalhos_de_seguranca(cliente):
    resposta = cliente().get("/api/saude")
    assert resposta.headers["X-Content-Type-Options"] == "nosniff"
    assert resposta.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'self'" in resposta.headers["Content-Security-Policy"]
    assert resposta.headers["Cache-Control"] == "no-store"


def test_log_de_auditoria_nao_guarda_a_mensagem(cliente, caplog):
    segredo = "minha senha é 123456 e meu email pessoal é fulano@exemplo.example"
    with caplog.at_level(logging.INFO, logger="glina.auditoria"):
        cliente().post("/api/conferir", json={"texto": segredo})
    registros = " ".join(r.getMessage() for r in caplog.records if r.name == "glina.auditoria")
    assert "conferir" in registros
    assert "123456" not in registros and "fulano" not in registros


def test_modelo_trocado_impede_o_servidor_de_subir(tmp_path):
    modelos = tmp_path / "models"
    modelos.mkdir()
    for arquivo in (ML_DIR / "models").glob("*.joblib"):
        (modelos / arquivo.name).write_bytes(arquivo.read_bytes())
    (modelos / "urls.joblib").write_bytes(b"modelo adulterado")
    with pytest.raises(ModeloAlterado):
        conferir_modelos(tmp_path)
