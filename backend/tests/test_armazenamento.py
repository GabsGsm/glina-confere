"""Camada de banco: o mesmo comportamento no SQLite e no Postgres."""
from __future__ import annotations

import re
from datetime import timedelta

import pytest

from backend.glina_confere.armazenamento.banco import Banco, BancoIndisponivel
from backend.glina_confere.armazenamento.repositorio import MAX_TEXTO, RegistradorEventos, Repositorio

from .conftest import AGORA, Relogio

CONTATO = [{"tipo": "dominio", "valor": "glina-suporte.example", "estado": "NAO_RECONHECIDO", "parecido_com": ["glina.example"]}]


@pytest.fixture
def repo(destino_banco):
    return Repositorio(Banco(**destino_banco), relogio=Relogio())


def test_sem_banco_configurado_avisa():
    with pytest.raises(BancoIndisponivel):
        Banco(database_url=None, sqlite=None)


def test_cria_e_lista_denuncia(repo):
    criada = repo.criar_denuncia("whatsapp", "perigo", CONTATO, "Sua conta será bloqueada, ação já!")
    assert re.fullmatch(r"GC-[A-Z2-9]{4}-[A-Z2-9]{4}", criada["protocolo"])
    [denuncia] = repo.listar_denuncias()
    assert denuncia["status"] == "nova"
    assert denuncia["contatos"] == CONTATO  # JSON com acentos volta igual
    assert denuncia["texto"] == "Sua conta será bloqueada, ação já!"


def test_texto_e_cortado_no_limite(repo):
    repo.criar_denuncia("sms", "atencao", CONTATO, "x" * (MAX_TEXTO + 500))
    assert len(repo.listar_denuncias()[0]["texto"]) == MAX_TEXTO


def test_canal_ou_nivel_invalido_e_recusado(repo):
    with pytest.raises(ValueError):
        repo.criar_denuncia("pombo-correio", "perigo", CONTATO, None)


def test_lista_mais_recentes_primeiro_e_filtra_por_status(repo):
    relogio = repo.relogio
    primeira = repo.criar_denuncia("email", "perigo", CONTATO, None)
    relogio.agora = AGORA + timedelta(minutes=5)
    segunda = repo.criar_denuncia("sms", "atencao", CONTATO, None)
    assert [d["protocolo"] for d in repo.listar_denuncias()] == [segunda["protocolo"], primeira["protocolo"]]
    repo.atualizar_denuncia(primeira["id"], status="resolvida")
    assert [d["protocolo"] for d in repo.listar_denuncias(status="resolvida")] == [primeira["protocolo"]]


def test_atualiza_status_responsavel_e_nota(repo):
    criada = repo.criar_denuncia("whatsapp", "perigo", CONTATO, None)
    repo.relogio.agora = AGORA + timedelta(minutes=3)
    atualizada = repo.atualizar_denuncia(criada["id"], status="em_analise", responsavel="Gabriel", nota="Pedido de derrubada enviado")
    assert (atualizada["status"], atualizada["responsavel"], atualizada["nota"]) == ("em_analise", "Gabriel", "Pedido de derrubada enviado")
    assert atualizada["atualizada_em"] > atualizada["criada_em"]
    assert repo.contar_por_status() == {"nova": 0, "em_analise": 1, "resolvida": 0, "descartada": 0}


def test_atualizacao_invalida(repo):
    criada = repo.criar_denuncia("whatsapp", "perigo", CONTATO, None)
    with pytest.raises(ValueError):
        repo.atualizar_denuncia(criada["id"], status="arquivada")
    assert repo.atualizar_denuncia(99_999, status="resolvida") is None


def test_denuncias_desde_respeita_a_janela(repo):
    repo.criar_denuncia("whatsapp", "perigo", CONTATO, None)
    repo.relogio.agora = AGORA + timedelta(hours=2)
    repo.criar_denuncia("whatsapp", "perigo", CONTATO, None)
    assert len(repo.denuncias_desde(AGORA + timedelta(hours=1))) == 1


def test_eventos_sao_contados_na_janela(repo):
    repo.registrar_evento("login_falhou")
    repo.relogio.agora = AGORA + timedelta(minutes=20)
    repo.registrar_evento("login_falhou")
    repo.registrar_evento("limite_excedido", "/api/conferir")
    assert repo.contar_eventos("login_falhou", AGORA + timedelta(minutes=10)) == 1
    assert repo.contar_eventos("login_falhou", AGORA - timedelta(minutes=1)) == 2


def test_registrador_grava_no_maximo_um_evento_por_intervalo(repo):
    tempo = [0.0]
    registrador = RegistradorEventos(repo, relogio=lambda: tempo[0])
    gravados = [registrador.registrar("limite_excedido", chave="1.2.3.4", intervalo=30) for _ in range(5)]
    tempo[0] = 31
    gravados.append(registrador.registrar("limite_excedido", chave="1.2.3.4", intervalo=30))
    assert gravados == [True, False, False, False, False, True]
    assert repo.contar_eventos("limite_excedido", AGORA - timedelta(minutes=1)) == 2


def test_registrador_nao_derruba_nada_se_o_banco_falhar(tmp_path):
    quebrado = Repositorio(Banco(sqlite=tmp_path / "x" / "banco.db"))
    quebrado.banco._sqlite = tmp_path / "pasta_que_nao_existe" / "banco.db"
    assert RegistradorEventos(quebrado).registrar("login_falhou") is False
    assert RegistradorEventos(None).registrar("login_falhou") is False
