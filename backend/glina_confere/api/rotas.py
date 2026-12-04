"""Rotas públicas do Glina Confere.

- GET  /api/saude      : o serviço está de pé?
- GET  /api/registro   : estado da lista oficial e canais ativos (página "Isto é oficial?")
- POST /api/verificar  : confere um único link, telefone, e-mail ou carteira
- POST /api/conferir   : texto e/ou link: extrai identificadores, confere no registro e roda os modelos
- GET  /api/avisos     : avisos publicados pela equipe (página Avisos)
"""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..registro.extracao import extrair
from ..registro.normalizacao import normalizar
from ..registro.verificador import RegistroIndisponivel
from ..ml.servico import EntradaInvalidaML
from . import resumo
from .seguranca import registrar

router = APIRouter(prefix="/api")

# Motivos que indicam problema na lista oficial (viram evento e alerta no painel).
MOTIVOS_LISTA = {
    "assinatura_invalida", "registro_vencido", "registro_futuro", "versao_antiga",
    "registro_indisponivel", "registro_malformado", "chave_publica_indisponivel",
}


def anotar_lista_invalida(request: Request, motivos: list[str]) -> None:
    for motivo in set(motivos) & MOTIVOS_LISTA:
        request.app.state.eventos.registrar("lista_invalida", detalhe=motivo, chave=motivo, intervalo=300)


class EntradaVerificar(BaseModel):
    valor: str = Field(min_length=1, max_length=500)


class EntradaConferir(BaseModel):
    texto: str | None = Field(default=None, max_length=10_000)
    link: str | None = Field(default=None, max_length=2_000)


@router.get("/saude")
def saude(request: Request):
    return {"ok": True, "registro": request.app.state.verificador.estado()}


@router.get("/registro")
def registro(request: Request):
    verificador = request.app.state.verificador
    try:
        atual = verificador.registro_vigente()
    except RegistroIndisponivel as erro:
        return {"valido": False, "motivo": erro.motivo, "explicacao": resumo.MOTIVOS.get(erro.motivo, ""), "canais": []}
    extras = verificador.revogacoes_extras() if verificador.revogacoes_extras else {}
    canais = []
    for c in atual.canais:
        extra = extras.get((c.tipo, c.valor)) if c.status == "ativo" else None
        canais.append({
            "tipo": c.tipo, "valor": c.valor, "rotulo": c.rotulo,
            "status": "revogado" if extra else c.status,
            "revogado_em": extra["criada_em"] if extra else c.revogado_em,
        })
    return {"valido": True, **atual.resumo(), "canais": canais}


@router.post("/verificar")
def verificar(entrada: EntradaVerificar, request: Request):
    try:
        ident = normalizar(entrada.valor)
    except ValueError as erro:
        raise HTTPException(422, f"Não entendi esse valor: {erro}") from erro
    resultado = request.app.state.verificador.verificar(ident)
    anotar_lista_invalida(request, [resultado.motivo])
    registrar("verificar", tipo=resultado.tipo, estado=resultado.estado.value, motivo=resultado.motivo)
    return resumo.explicar_canal(resultado)


def analisar(request: Request, texto: str | None, link: str | None):
    """Extrai os contatos, confere no registro e roda os modelos. Usado por /conferir e pela denúncia."""
    identificadores = extrair(texto)
    link_valido = None
    if link:
        try:
            ident_link = normalizar(link, "dominio")
            link_valido = link
            if all((i.tipo, i.valor) != (ident_link.tipo, ident_link.valor) for i in identificadores):
                identificadores.insert(0, ident_link)
        except ValueError:
            pass  # link ilegível: segue só com o texto

    verificador = request.app.state.verificador
    canais = [verificador.verificar(i) for i in identificadores]
    anotar_lista_invalida(request, [c.motivo for c in canais])

    ml = None
    if texto or link_valido:
        try:
            ml = request.app.state.ml.analisar(texto, link_valido)
        except EntradaInvalidaML:
            ml = request.app.state.ml.analisar(texto, None) if texto else None

    return canais, ml, resumo.montar(canais, ml, tem_texto=bool(texto))


@router.post("/conferir")
def conferir(entrada: EntradaConferir, request: Request):
    texto = (entrada.texto or "").strip() or None
    link = (entrada.link or "").strip() or None
    if texto is None and link is None:
        raise HTTPException(422, "Cole a mensagem ou o link que você recebeu.")

    canais, ml, final = analisar(request, texto, link)
    registrar(
        "conferir",
        nivel=final["nivel"],
        estados=[c.estado.value for c in canais],
        tipos=[c.tipo for c in canais],
        alerta_principal=bool(ml and ml.get("analises", {}).get("mensagens", {}).get("alerta")),
    )
    return {
        "resumo": final,
        "canais": [resumo.explicar_canal(c) for c in canais],
        "indicios": resumo.indicios(ml),
        "registro": request.app.state.verificador.estado(),
        "experimental": True,
    }


@router.get("/avisos")
def avisos(request: Request):
    repositorio = request.app.state.repositorio
    if repositorio is None:
        return {"avisos": []}
    try:
        lista = repositorio.listar_avisos(so_publicados=True)
    except Exception:  # noqa: BLE001 - banco fora do ar: a página mostra que não há avisos agora
        raise HTTPException(503, "Não conseguimos carregar os avisos agora.")
    return {"avisos": [{**{k: a[k] for k in ("id", "titulo", "autor", "criado_em", "atualizado_em")},
                        "resumo": a["corpo"][:220]} for a in lista]}


@router.get("/avisos/{id_}")
def aviso(id_: int, request: Request):
    repositorio = request.app.state.repositorio
    item = repositorio.aviso(id_) if repositorio is not None else None
    if item is None or not item["publicado"]:
        raise HTTPException(404, "Aviso não encontrado.")
    return {k: item[k] for k in ("id", "titulo", "corpo", "autor", "criado_em", "atualizado_em")}
