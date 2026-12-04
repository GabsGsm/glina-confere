"""Painel da equipe: usuários, evidências, histórico, golpes agrupados, revogação e avisos."""
from __future__ import annotations

from fastapi.testclient import TestClient

from .conftest import SENHA_PAINEL
from .test_denuncias_painel import GOLPE, app_banco, denunciar, entrar  # noqa: F401 (fixture)

PHISHING = (
    "URGENTE: sua conta Glina será bloqueada hoje. Para evitar, acesse glina-suporte.example/login "
    "e confirme sua senha. Atenciosamente, equipe."
)


def criar_usuario(cliente: TestClient, admin: dict, login="nath", papel="analista", senha="senha-do-nath-123"):
    resposta = cliente.post(
        "/api/painel/usuarios", headers=admin,
        json={"login": login, "nome": login.title(), "senha": senha, "papel": papel},
    )
    assert resposta.status_code == 201, resposta.text
    return resposta.json()


def logar(cliente: TestClient, login: str, senha: str) -> dict:
    resposta = cliente.post("/api/painel/entrar", json={"login": login, "senha": senha})
    assert resposta.status_code == 200, resposta.text
    return {"Authorization": f"Bearer {resposta.json()['token']}"}


# ---------- Usuários ----------
def test_primeiro_acesso_cria_admin_e_depois_so_com_usuario(app_banco):
    cliente = app_banco()
    assert cliente.post("/api/painel/entrar", json={"login": "outro", "senha": SENHA_PAINEL}).status_code == 401
    admin = entrar(cliente)
    assert cliente.get("/api/painel/eu", headers=admin).json()["papel"] == "admin"
    criar_usuario(cliente, admin)
    nath = logar(cliente, "NATH", "senha-do-nath-123")  # login sem diferenciar maiúsculas
    assert cliente.get("/api/painel/eu", headers=nath).json()["nome"] == "Nath"
    assert cliente.post("/api/painel/entrar", json={"login": "nath", "senha": "errada-errada"}).status_code == 401


def test_analista_nao_gerencia_usuarios_e_desativado_perde_acesso_na_hora(app_banco):
    cliente = app_banco()
    admin = entrar(cliente)
    usuario = criar_usuario(cliente, admin)
    nath = logar(cliente, "nath", "senha-do-nath-123")
    assert cliente.get("/api/painel/usuarios", headers=nath).status_code == 403
    assert cliente.patch(f"/api/painel/usuarios/{usuario['id']}", headers=admin, json={"ativo": False}).status_code == 200
    assert cliente.get("/api/painel/denuncias", headers=nath).status_code == 401
    assert cliente.post("/api/painel/entrar", json={"login": "nath", "senha": "senha-do-nath-123"}).status_code == 401


def test_nao_remove_o_ultimo_admin_e_nao_repete_login(app_banco):
    cliente = app_banco()
    admin = entrar(cliente)
    eu = cliente.get("/api/painel/eu", headers=admin).json()
    assert cliente.patch(f"/api/painel/usuarios/{eu['id']}", headers=admin, json={"papel": "analista"}).status_code == 409
    criar_usuario(cliente, admin)
    repetido = {"login": "nath", "nome": "Outra", "senha": "outra-senha-longa", "papel": "analista"}
    assert cliente.post("/api/painel/usuarios", headers=admin, json=repetido).status_code == 409
    curta = {"login": "vit", "nome": "Vitoria", "senha": "curta", "papel": "analista"}
    assert cliente.post("/api/painel/usuarios", headers=admin, json=curta).status_code == 422


def test_senha_fica_so_como_hash(app_banco, destino_banco):
    from backend.glina_confere.armazenamento.banco import Banco

    cliente = app_banco()
    criar_usuario(cliente, entrar(cliente))
    banco = Banco(**destino_banco)
    hashes = [linha["senha_hash"] for linha in banco.executar("SELECT senha_hash FROM usuarios")]
    assert all(h.startswith("scrypt$") for h in hashes)
    assert not any("senha-do-nath-123" in h or SENHA_PAINEL in h for h in hashes)


# ---------- Evidências e histórico ----------
def test_denuncia_guarda_trechos_e_motivo_mesmo_sem_autorizar_o_texto(app_banco):
    cliente = app_banco()
    denunciar(cliente, contatos=[], texto=PHISHING, autoriza_texto=False)
    [denuncia] = cliente.get("/api/painel/denuncias", headers=entrar(cliente)).json()["denuncias"]
    assert denuncia["texto"] is None
    assert denuncia["nivel"] == "perigo"  # calculado no servidor
    assert denuncia["contatos"][0]["valor"] == "glina-suporte.example"  # extraído do texto
    evid = denuncia["evidencias"]
    assert evid["resultado"]["titulo"] == "Endereço imitando um canal oficial"
    assert {"contato", "pressa", "pede dados"} <= set(evid["sinais"])
    assert any("glina-suporte.example" in t["texto"] for t in evid["trechos"])
    assert all("Atenciosamente" not in t["texto"] for t in evid["trechos"])  # frase sem sinal fica de fora
    assert evid["analises"]["analise_principal"]["alerta"] is True


def test_nivel_enviado_pelo_navegador_nao_vale(app_banco):
    cliente = app_banco()
    denunciar(cliente, nivel="reconhecido")  # contato imitando o oficial
    [denuncia] = cliente.get("/api/painel/denuncias", headers=entrar(cliente)).json()["denuncias"]
    assert denuncia["nivel"] == "perigo"


def test_historico_registra_quem_e_quando_e_assume_responsavel(app_banco):
    cliente = app_banco()
    admin = entrar(cliente)
    criar_usuario(cliente, admin)
    nath = logar(cliente, "nath", "senha-do-nath-123")
    denunciar(cliente)
    [denuncia] = cliente.get("/api/painel/denuncias", headers=nath).json()["denuncias"]
    atualizada = cliente.patch(f"/api/painel/denuncias/{denuncia['id']}", headers=nath, json={"status": "em_analise"}).json()
    assert atualizada["responsavel"] == "Nath"
    cliente.patch(f"/api/painel/denuncias/{denuncia['id']}", headers=admin, json={"status": "resolvida", "nota": "Derrubada pedida"})
    detalhe = cliente.get(f"/api/painel/denuncias/{denuncia['id']}", headers=admin).json()
    assert [(h["acao"], h.get("status"), h["usuario"]) for h in detalhe["historico"]] == [
        ("criada", "nova", None), ("atualizada", "em_analise", "Nath"), ("atualizada", "resolvida", "Administrador"),
    ]
    assert detalhe["historico"][2]["nota"] is True and "Derrubada" not in str(detalhe["historico"])


# ---------- Golpes agrupados ----------
def test_golpes_agrupados_por_contato_sem_vinculo_fixo(app_banco):
    cliente = app_banco()
    outro = {"tipo": "telefone", "valor": "(11) 98888-7777"}
    denunciar(cliente)
    denunciar(cliente, contatos=[GOLPE, outro])  # uma denúncia, dois golpes
    golpes = cliente.get("/api/painel/golpes", headers=entrar(cliente)).json()["golpes"]
    por_valor = {g["valor"]: g for g in golpes}
    assert por_valor["glina-suporte.example"]["total"] == 2
    assert por_valor["+5511988887777"]["total"] == 1
    assert por_valor["+5511988887777"]["junto_com"] == ["glina-suporte.example"]
    mesma = por_valor["+5511988887777"]["denuncias"][0]["protocolo"]
    assert mesma in [d["protocolo"] for d in por_valor["glina-suporte.example"]["denuncias"]]


# ---------- Revogação de emergência ----------
def test_revogar_pelo_painel_desativa_o_canal_na_hora_e_admin_desfaz(app_banco):
    cliente = app_banco()
    admin = entrar(cliente)
    criar_usuario(cliente, admin)
    nath = logar(cliente, "nath", "senha-do-nath-123")
    zap = {"valor": "(11) 99000-1000"}
    assert cliente.post("/api/verificar", json=zap).json()["estado"] == "RECONHECIDO"

    resposta = cliente.post("/api/painel/canais/revogar", headers=nath,
                            json={"tipo": "telefone", "valor": "(11) 99000-1000", "motivo": "WhatsApp invadido"})
    assert resposta.status_code == 201 and resposta.json()["responsavel"] == "Nath"
    assert cliente.post("/api/verificar", json=zap).json()["estado"] == "REVOGADO"
    publico = {c["valor"]: c["status"] for c in cliente.get("/api/registro").json()["canais"]}
    assert publico["+5511990001000"] == "revogado"
    assert cliente.post("/api/conferir", json={"texto": "Fale no (11) 99000-1000"}).json()["resumo"]["titulo"] == "Este canal foi desativado"

    revogacao_id = resposta.json()["id"]
    assert cliente.post(f"/api/painel/revogacoes/{revogacao_id}/desfazer", headers=nath).status_code == 403
    assert cliente.post(f"/api/painel/revogacoes/{revogacao_id}/desfazer", headers=admin).status_code == 200
    assert cliente.post("/api/verificar", json=zap).json()["estado"] == "RECONHECIDO"


def test_painel_nao_acrescenta_canal_oficial(app_banco):
    cliente = app_banco()
    admin = entrar(cliente)
    falso = {"tipo": "dominio", "valor": "glina-suporte.example", "motivo": "tentativa"}
    assert cliente.post("/api/painel/canais/revogar", headers=admin, json=falso).status_code == 422
    assert cliente.post("/api/verificar", json={"valor": "glina-suporte.example"}).json()["estado"] == "NAO_RECONHECIDO"


# ---------- Avisos ----------
def test_aviso_publicado_aparece_no_site_e_rascunho_nao(app_banco):
    cliente = app_banco()
    admin = entrar(cliente)
    corpo = "Golpistas estão usando glina-suporte.example.\n\nNão clique e use só os canais oficiais."
    publicado = cliente.post("/api/painel/avisos", headers=admin, json={"titulo": "Golpe com link falso", "corpo": corpo}).json()
    rascunho = cliente.post("/api/painel/avisos", headers=admin,
                            json={"titulo": "Rascunho", "corpo": "ainda não", "publicado": False}).json()
    assert [a["titulo"] for a in cliente.get("/api/avisos").json()["avisos"]] == ["Golpe com link falso"]
    assert cliente.get(f"/api/avisos/{publicado['id']}").json()["corpo"] == corpo
    assert cliente.get(f"/api/avisos/{rascunho['id']}").status_code == 404
    cliente.patch(f"/api/painel/avisos/{publicado['id']}", headers=admin, json={"publicado": False})
    assert cliente.get("/api/avisos").json()["avisos"] == []
    assert cliente.post("/api/painel/avisos", json={"titulo": "Sem login", "corpo": "nada"}).status_code == 401


def test_banco_antigo_ganha_as_colunas_novas(destino_banco):
    """Simula o banco do Neon criado pela versão anterior, sem as colunas evidencias e historico."""
    from backend.glina_confere.armazenamento.banco import Banco

    banco = Banco(**destino_banco)
    with banco.conexao() as conn:
        conn.execute("CREATE TABLE denuncias (id INTEGER PRIMARY KEY, protocolo TEXT NOT NULL UNIQUE, criada_em TEXT NOT NULL, "
                     "atualizada_em TEXT NOT NULL, canal_recebido TEXT NOT NULL, nivel TEXT NOT NULL, contatos TEXT NOT NULL, "
                     "texto TEXT, status TEXT NOT NULL DEFAULT 'nova', responsavel TEXT, nota TEXT)")
        conn.execute("INSERT INTO denuncias (id, protocolo, criada_em, atualizada_em, canal_recebido, nivel, contatos) "
                     "VALUES (1, 'GC-AAAA-AAAA', '2026-12-04T19:00:00Z', '2026-12-04T19:00:00Z', 'sms', 'perigo', '[]')")
    from backend.glina_confere.armazenamento.repositorio import Repositorio

    [antiga] = Repositorio(banco).listar_denuncias()
    assert antiga["protocolo"] == "GC-AAAA-AAAA" and antiga["evidencias"] is None and antiga["historico"] == []
