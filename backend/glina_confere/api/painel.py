"""Painel da equipe: login por usuário, fila de denúncias com evidências e histórico,
golpes agrupados, revogação de emergência de canais, avisos aos investidores e usuários.

Autenticação: cada pessoa tem login e senha (hash scrypt no banco). No primeiro acesso, sem
nenhum usuário cadastrado, entra-se com o login "admin" e a senha GLINA_PAINEL_SENHA; esse
acesso cria o primeiro administrador. O token é assinado com HMAC (GLINA_PAINEL_SEGREDO) e vale
8 horas; a cada requisição o usuário é relido do banco, então desativar alguém vale na hora.
Sem as duas variáveis, o painel fica desligado (503).
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import time
from collections import Counter
from datetime import timedelta
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from ..armazenamento import senhas
from ..armazenamento.repositorio import PAPEIS, STATUS, janela
from ..registro.normalizacao import TIPOS, normalizar
from ..registro.verificador import RegistroIndisponivel
from .denuncias import repositorio_ou_503
from .seguranca import registrar

router = APIRouter(prefix="/api/painel")

VALIDADE_TOKEN = 8 * 3600
SENHA_MINIMA = 12
LOGIN_INICIAL = "admin"

# Gatilhos de alerta (ver docs/roteiro_30_minutos.md)
MESMO_CONTATO_LIMIAR, MESMO_CONTATO_JANELA_MIN = 3, 60
LIMITE_EXCEDIDO_LIMIAR, LOGIN_FALHOU_LIMIAR, EVENTOS_JANELA_MIN = 20, 5, 10

StatusDenuncia = Literal[STATUS]  # type: ignore[valid-type]
Papel = Literal[PAPEIS]  # type: ignore[valid-type]
TipoContato = Literal[TIPOS]  # type: ignore[valid-type]


def _b64(dados: bytes) -> str:
    return base64.urlsafe_b64encode(dados).rstrip(b"=").decode("ascii")


def _de_b64(texto: str) -> bytes:
    return base64.urlsafe_b64decode(texto + "=" * (-len(texto) % 4))


def emitir_token(segredo: str, agora: float, uid: int) -> str:
    corpo = _b64(json.dumps({"exp": int(agora + VALIDADE_TOKEN), "uid": uid}).encode())
    assinatura = _b64(hmac.new(segredo.encode(), corpo.encode(), hashlib.sha256).digest())
    return f"{corpo}.{assinatura}"


def ler_token(token: str, segredo: str, agora: float) -> int | None:
    """Devolve o id do usuário se o token for autêntico e estiver no prazo."""
    try:
        corpo, assinatura = token.split(".", 1)
        esperado = _b64(hmac.new(segredo.encode(), corpo.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(assinatura, esperado):
            return None
        dados = json.loads(_de_b64(corpo))
        return int(dados["uid"]) if dados["exp"] > agora else None
    except (ValueError, KeyError, TypeError, json.JSONDecodeError):
        return None


def token_valido(token: str, segredo: str, agora: float) -> bool:
    return ler_token(token, segredo, agora) is not None


def config_painel(request: Request) -> tuple[str, str]:
    config = request.app.state.config
    if not config.painel_senha or not config.painel_segredo or len(config.painel_senha) < SENHA_MINIMA:
        raise HTTPException(503, "Painel não configurado. Defina GLINA_PAINEL_SENHA (12+ caracteres) e GLINA_PAINEL_SEGREDO.")
    return config.painel_senha, config.painel_segredo


def publico(usuario: dict[str, Any]) -> dict[str, Any]:
    return {k: usuario[k] for k in ("id", "login", "nome", "papel", "ativo", "criado_em")}


def exigir_sessao(request: Request) -> dict[str, Any]:
    _, segredo = config_painel(request)
    token = request.headers.get("authorization", "").removeprefix("Bearer ").strip()
    uid = ler_token(token, segredo, time.time()) if token else None
    usuario = repositorio_ou_503(request).usuario(uid) if uid is not None else None
    if usuario is None or not usuario["ativo"]:
        raise HTTPException(401, "Sessão inválida ou expirada. Entre de novo.")
    return usuario


def exigir_admin(usuario: dict[str, Any] = Depends(exigir_sessao)) -> dict[str, Any]:
    if usuario["papel"] != "admin":
        raise HTTPException(403, "Só administradores podem fazer isso.")
    return usuario


class EntradaLogin(BaseModel):
    login: str = Field(default=LOGIN_INICIAL, min_length=1, max_length=60)
    senha: str = Field(min_length=1, max_length=200)


class EntradaAtualizacao(BaseModel):
    status: StatusDenuncia | None = None
    responsavel: str | None = Field(default=None, max_length=80)
    nota: str | None = Field(default=None, max_length=1_000)


def _falha_login(request: Request) -> HTTPException:
    request.app.state.eventos.registrar("login_falhou")
    registrar("login_falhou")
    return HTTPException(401, "Usuário ou senha incorretos.")


@router.post("/entrar")
def entrar(entrada: EntradaLogin, request: Request):
    senha_inicial, segredo = config_painel(request)
    repositorio = repositorio_ou_503(request)
    login = entrada.login.strip().lower()

    if repositorio.contar_usuarios() == 0:
        # Primeiro acesso: "admin" + GLINA_PAINEL_SENHA cria o primeiro administrador.
        if login != LOGIN_INICIAL or not hmac.compare_digest(entrada.senha.encode(), senha_inicial.encode()):
            raise _falha_login(request)
        try:
            usuario = repositorio.criar_usuario(LOGIN_INICIAL, "Administrador", senhas.gerar_hash(entrada.senha), "admin")
        except Exception:  # noqa: BLE001 - dois primeiros acessos ao mesmo tempo: o outro já criou
            usuario = repositorio.usuario_por_login(LOGIN_INICIAL)
        registrar("usuario_inicial_criado")
    else:
        usuario = repositorio.usuario_por_login(login)
        valido = senhas.conferir(entrada.senha, usuario["senha_hash"] if usuario else senhas.HASH_FALSO)
        if not usuario or not usuario["ativo"] or not valido:
            raise _falha_login(request)

    registrar("login_ok", usuario=usuario["id"])
    return {
        "token": emitir_token(segredo, time.time(), usuario["id"]),
        "expira_em_segundos": VALIDADE_TOKEN,
        "usuario": publico(usuario),
    }


@router.get("/eu")
def eu(usuario: dict[str, Any] = Depends(exigir_sessao)):
    return publico(usuario)


# ---------- Denúncias ----------
@router.get("/denuncias", dependencies=[Depends(exigir_sessao)])
def listar(request: Request, status: StatusDenuncia | None = None):
    return {"denuncias": repositorio_ou_503(request).listar_denuncias(status=status)}


@router.get("/denuncias/{id_}", dependencies=[Depends(exigir_sessao)])
def detalhar(id_: int, request: Request):
    denuncia = repositorio_ou_503(request).denuncia(id_)
    if denuncia is None:
        raise HTTPException(404, "Denúncia não encontrada.")
    return denuncia


@router.patch("/denuncias/{id_}")
def atualizar(id_: int, entrada: EntradaAtualizacao, request: Request, usuario: dict = Depends(exigir_sessao)):
    denuncia = repositorio_ou_503(request).atualizar_denuncia(
        id_, status=entrada.status, responsavel=entrada.responsavel, nota=entrada.nota, usuario=usuario["nome"]
    )
    if denuncia is None:
        raise HTTPException(404, "Denúncia não encontrada.")
    registrar("denuncia_atualizada", status=denuncia["status"], usuario=usuario["id"])
    return denuncia


@router.get("/golpes", dependencies=[Depends(exigir_sessao)])
def golpes(request: Request):
    """Agrupa as denúncias pelo contato denunciado. O agrupamento é lógico, calculado aqui:
    uma denúncia com dois contatos falsos aparece nos dois grupos, sem relação fixa no banco."""
    repositorio = repositorio_ou_503(request)
    agora = repositorio.agora()
    corte_hora = janela(MESMO_CONTATO_JANELA_MIN, agora).strftime("%Y-%m-%dT%H:%M:%SZ")
    grupos: dict[tuple[str, str], dict[str, Any]] = {}
    for denuncia in repositorio.listar_denuncias(limite=500):
        chaves = [(c["tipo"], c["valor"]) for c in denuncia["contatos"]]
        for contato in denuncia["contatos"]:
            chave = (contato["tipo"], contato["valor"])
            grupo = grupos.setdefault(chave, {
                "tipo": contato["tipo"], "valor": contato["valor"], "estado": contato.get("estado"),
                "parecido_com": contato.get("parecido_com", []), "total": 0, "ultima_hora": 0,
                "primeira": denuncia["criada_em"], "ultima": denuncia["criada_em"],
                "abertas": 0, "canais_recebido": Counter(), "junto_com": Counter(), "denuncias": [],
            })
            grupo["total"] += 1
            grupo["ultima_hora"] += denuncia["criada_em"] >= corte_hora
            grupo["primeira"] = min(grupo["primeira"], denuncia["criada_em"])
            grupo["ultima"] = max(grupo["ultima"], denuncia["criada_em"])
            grupo["abertas"] += denuncia["status"] in ("nova", "em_analise")
            grupo["canais_recebido"][denuncia["canal_recebido"]] += 1
            grupo["junto_com"].update(f"{t}:{v}" for t, v in chaves if (t, v) != chave)
            grupo["denuncias"].append({k: denuncia[k] for k in ("id", "protocolo", "criada_em", "status", "canal_recebido", "nivel")})
    lista = sorted(grupos.values(), key=lambda g: (g["ultima_hora"], g["total"], g["ultima"]), reverse=True)
    for grupo in lista:
        grupo["canais_recebido"] = dict(grupo["canais_recebido"].most_common())
        grupo["junto_com"] = [chave.split(":", 1)[1] for chave, _ in grupo["junto_com"].most_common(5)]
    return {"golpes": lista, "gerado_em": agora.strftime("%Y-%m-%dT%H:%M:%SZ")}


# ---------- Canais oficiais: revogação de emergência ----------
class EntradaRevogar(BaseModel):
    tipo: TipoContato
    valor: str = Field(min_length=1, max_length=500)
    motivo: str = Field(min_length=3, max_length=500)


@router.get("/canais", dependencies=[Depends(exigir_sessao)])
def canais(request: Request):
    repositorio = repositorio_ou_503(request)
    try:
        registro = request.app.state.verificador.registro_vigente()
    except RegistroIndisponivel as erro:
        raise HTTPException(503, f"A lista oficial não pode ser usada agora (motivo: {erro.motivo}).") from erro
    ativas = {(r["tipo"], r["valor"]): r for r in reversed(repositorio.revogacoes())}
    return {
        "registro": registro.resumo(),
        "canais": [
            {"tipo": c.tipo, "valor": c.valor, "rotulo": c.rotulo, "status": c.status,
             "revogado_em": c.revogado_em, "revogacao_painel": ativas.get((c.tipo, c.valor))}
            for c in registro.canais
        ],
        "historico": repositorio.revogacoes(so_ativas=False),
    }


@router.post("/canais/revogar", status_code=201)
def revogar(entrada: EntradaRevogar, request: Request, usuario: dict = Depends(exigir_sessao)):
    repositorio = repositorio_ou_503(request)
    try:
        ident = normalizar(entrada.valor, entrada.tipo)
        registro = request.app.state.verificador.registro_vigente()
    except ValueError as erro:
        raise HTTPException(422, "Contato inválido.") from erro
    except RegistroIndisponivel as erro:
        raise HTTPException(503, "A lista oficial não pode ser usada agora.") from erro
    canal = next((c for c in registro.canais if (c.tipo, c.valor) == (ident.tipo, ident.valor)), None)
    if canal is None or canal.status != "ativo":
        raise HTTPException(422, "Só dá para revogar um canal ativo da lista oficial.")
    if any((r["tipo"], r["valor"]) == (ident.tipo, ident.valor) for r in repositorio.revogacoes()):
        raise HTTPException(409, "Este canal já está revogado.")
    revogacao = repositorio.criar_revogacao(ident.tipo, ident.valor, entrada.motivo.strip(), usuario["nome"])
    _invalidar_cache(request)
    registrar("canal_revogado_painel", tipo=ident.tipo, usuario=usuario["id"])
    return revogacao


@router.post("/revogacoes/{id_}/desfazer")
def desfazer(id_: int, request: Request, usuario: dict = Depends(exigir_admin)):
    revogacao = repositorio_ou_503(request).desfazer_revogacao(id_, usuario["nome"])
    if revogacao is None:
        raise HTTPException(404, "Revogação não encontrada.")
    _invalidar_cache(request)
    registrar("revogacao_desfeita", usuario=usuario["id"])
    return revogacao


def _invalidar_cache(request: Request) -> None:
    cache = getattr(request.app.state, "cache_revogacoes", None)
    if cache is not None:
        cache.invalidar()


# ---------- Avisos aos investidores ----------
class EntradaAviso(BaseModel):
    titulo: str = Field(min_length=3, max_length=120)
    corpo: str = Field(min_length=3, max_length=5_000)
    publicado: bool = True


class EntradaEdicaoAviso(BaseModel):
    titulo: str | None = Field(default=None, min_length=3, max_length=120)
    corpo: str | None = Field(default=None, min_length=3, max_length=5_000)
    publicado: bool | None = None


@router.get("/avisos", dependencies=[Depends(exigir_sessao)])
def listar_avisos(request: Request):
    return {"avisos": repositorio_ou_503(request).listar_avisos(so_publicados=False, limite=200)}


@router.post("/avisos", status_code=201)
def criar_aviso(entrada: EntradaAviso, request: Request, usuario: dict = Depends(exigir_sessao)):
    aviso = repositorio_ou_503(request).criar_aviso(entrada.titulo.strip(), entrada.corpo.strip(), usuario["nome"], entrada.publicado)
    registrar("aviso_criado", usuario=usuario["id"], publicado=entrada.publicado)
    return aviso


@router.patch("/avisos/{id_}")
def editar_aviso(id_: int, entrada: EntradaEdicaoAviso, request: Request, usuario: dict = Depends(exigir_sessao)):
    aviso = repositorio_ou_503(request).atualizar_aviso(
        id_,
        titulo=entrada.titulo.strip() if entrada.titulo else None,
        corpo=entrada.corpo.strip() if entrada.corpo else None,
        publicado=entrada.publicado,
    )
    if aviso is None:
        raise HTTPException(404, "Aviso não encontrado.")
    registrar("aviso_editado", usuario=usuario["id"])
    return aviso


# ---------- Usuários (só administradores) ----------
LOGIN_VALIDO = re.compile(r"^[a-z0-9._-]{3,40}$")


class EntradaUsuario(BaseModel):
    login: str = Field(min_length=3, max_length=40)
    nome: str = Field(min_length=2, max_length=80)
    senha: str = Field(min_length=SENHA_MINIMA, max_length=200)
    papel: Papel = "analista"


class EntradaEdicaoUsuario(BaseModel):
    nome: str | None = Field(default=None, min_length=2, max_length=80)
    papel: Papel | None = None
    ativo: bool | None = None
    senha: str | None = Field(default=None, min_length=SENHA_MINIMA, max_length=200)


@router.get("/usuarios", dependencies=[Depends(exigir_admin)])
def listar_usuarios(request: Request):
    return {"usuarios": [publico(u) for u in repositorio_ou_503(request).listar_usuarios()]}


@router.post("/usuarios", status_code=201)
def criar_usuario(entrada: EntradaUsuario, request: Request, admin: dict = Depends(exigir_admin)):
    repositorio = repositorio_ou_503(request)
    login = entrada.login.strip().lower()
    if not LOGIN_VALIDO.match(login):
        raise HTTPException(422, "Login: 3 a 40 letras minúsculas, números, ponto, hífen ou sublinhado.")
    if repositorio.usuario_por_login(login):
        raise HTTPException(409, "Já existe um usuário com esse login.")
    usuario = repositorio.criar_usuario(login, entrada.nome.strip(), senhas.gerar_hash(entrada.senha), entrada.papel)
    registrar("usuario_criado", por=admin["id"], papel=entrada.papel)
    return publico(usuario)


@router.patch("/usuarios/{id_}")
def editar_usuario(id_: int, entrada: EntradaEdicaoUsuario, request: Request, admin: dict = Depends(exigir_admin)):
    repositorio = repositorio_ou_503(request)
    alvo = repositorio.usuario(id_)
    if alvo is None:
        raise HTTPException(404, "Usuário não encontrado.")
    perde_admin = alvo["papel"] == "admin" and alvo["ativo"] and (entrada.papel == "analista" or entrada.ativo is False)
    if perde_admin and repositorio.contar_admins_ativos() <= 1:
        raise HTTPException(409, "Não dá para remover o último administrador ativo.")
    usuario = repositorio.atualizar_usuario(
        id_, nome=entrada.nome.strip() if entrada.nome else None, papel=entrada.papel, ativo=entrada.ativo,
        senha_hash=senhas.gerar_hash(entrada.senha) if entrada.senha else None,
    )
    registrar("usuario_editado", por=admin["id"], alvo=id_, senha_trocada=bool(entrada.senha))
    return publico(usuario)  # type: ignore[arg-type]


# ---------- Resumo e alertas ----------
@router.get("/resumo", dependencies=[Depends(exigir_sessao)])
def resumo(request: Request):
    repositorio = repositorio_ou_503(request)
    agora = repositorio.agora()
    ultimas_24h = repositorio.denuncias_desde(agora - timedelta(hours=24))
    corte_hora = janela(MESMO_CONTATO_JANELA_MIN, agora).strftime("%Y-%m-%dT%H:%M:%SZ")

    contagem_24h: Counter = Counter()
    contagem_hora: Counter = Counter()
    estado_por_contato: dict[tuple[str, str], str] = {}
    for denuncia in ultimas_24h:
        for contato in denuncia["contatos"]:
            chave = (contato["tipo"], contato["valor"])
            contagem_24h[chave] += 1
            estado_por_contato[chave] = contato.get("estado", "")
            if denuncia["criada_em"] >= corte_hora:
                contagem_hora[chave] += 1

    alertas = []
    for (tipo, valor), total in contagem_hora.most_common():
        if total < MESMO_CONTATO_LIMIAR:
            break
        if estado_por_contato.get((tipo, valor)) == "RECONHECIDO":
            alertas.append({
                "nivel": "critico",
                "titulo": "Canal oficial possivelmente comprometido",
                "mensagem": f"{valor} consta na lista oficial e recebeu {total} denúncias na última hora.",
                "acao": "Iniciar o roteiro de 30 minutos. Se confirmar a invasão, revogar o canal na aba Canais.",
            })
        else:
            alertas.append({
                "nivel": "alto",
                "titulo": "Golpe em circulação",
                "mensagem": f"{valor} recebeu {total} denúncias na última hora.",
                "acao": "Iniciar o roteiro de 30 minutos: preservar evidências, pedir derrubada e publicar um aviso.",
            })

    registro = request.app.state.verificador.estado()
    if not registro["valido"]:
        alertas.insert(0, {
            "nivel": "critico",
            "titulo": "Lista oficial indisponível",
            "mensagem": f"O verificador não consegue confirmar canais (motivo: {registro['motivo']}).",
            "acao": "Reassinar e publicar a lista oficial.",
        })

    desde_eventos = janela(EVENTOS_JANELA_MIN, agora)
    excedidos = repositorio.contar_eventos("limite_excedido", desde_eventos)
    if excedidos >= LIMITE_EXCEDIDO_LIMIAR:
        alertas.append({
            "nivel": "alto",
            "titulo": "Volume anormal de consultas",
            "mensagem": f"{excedidos} bloqueios por excesso de consultas nos últimos {EVENTOS_JANELA_MIN} minutos.",
            "acao": "Conferir o Firewall da Vercel e endurecer a regra de limite se continuar.",
        })
    falhas_login = repositorio.contar_eventos("login_falhou", desde_eventos)
    if falhas_login >= LOGIN_FALHOU_LIMIAR:
        alertas.append({
            "nivel": "alto",
            "titulo": "Tentativas de acesso ao painel",
            "mensagem": f"{falhas_login} senhas erradas nos últimos {EVENTOS_JANELA_MIN} minutos.",
            "acao": "Trocar GLINA_PAINEL_SENHA e GLINA_PAINEL_SEGREDO se não reconhecer as tentativas.",
        })

    return {
        "gerado_em": agora.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "por_status": repositorio.contar_por_status(),
        "denuncias_24h": len(ultimas_24h),
        "mais_denunciados_24h": [
            {"tipo": tipo, "valor": valor, "total": total, "estado": estado_por_contato.get((tipo, valor))}
            for (tipo, valor), total in contagem_24h.most_common(5)
        ],
        "alertas": alertas,
        "eventos_recentes": repositorio.eventos_recentes(agora - timedelta(hours=24), limite=20),
        "registro": registro,
    }
