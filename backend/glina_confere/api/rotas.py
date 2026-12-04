"""Rotas públicas do Glina Confere.

- GET  /api/saude      : o serviço está de pé?
- GET  /api/registro   : estado da lista oficial e canais ativos (página "Isto é oficial?")
- POST /api/verificar  : confere um único link, telefone, e-mail ou carteira
- POST /api/conferir   : texto e/ou link: extrai identificadores, confere no registro e roda os modelos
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
    return {
        "valido": True,
        **atual.resumo(),
        "canais": [
            {"tipo": c.tipo, "valor": c.valor, "rotulo": c.rotulo, "status": c.status, "revogado_em": c.revogado_em}
            for c in atual.canais
        ],
    }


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


@router.post("/conferir")
def conferir(entrada: EntradaConferir, request: Request):
    texto = (entrada.texto or "").strip() or None
    link = (entrada.link or "").strip() or None
    if texto is None and link is None:
        raise HTTPException(422, "Cole a mensagem ou o link que você recebeu.")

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

    final = resumo.montar(canais, ml, tem_texto=bool(texto))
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
        "registro": verificador.estado(),
        "experimental": True,
    }
