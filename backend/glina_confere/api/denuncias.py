"""Denúncia feita pelo investidor a partir do resultado de uma conferência.

POST /api/denuncias -> {"protocolo": "GC-XXXX-XXXX", ...}

Os contatos enviados pelo navegador são normalizados e conferidos de novo no servidor:
o estado guardado (RECONHECIDO, REVOGADO...) é o do registro assinado, não o que o cliente disse.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..armazenamento.repositorio import CANAIS_RECEBIDO, NIVEIS
from ..registro.normalizacao import TIPOS, normalizar
from .seguranca import registrar

router = APIRouter(prefix="/api")

CanalRecebido = Literal[CANAIS_RECEBIDO]  # type: ignore[valid-type]
Nivel = Literal[NIVEIS]  # type: ignore[valid-type]
TipoContato = Literal[TIPOS]  # type: ignore[valid-type]


class ContatoDenunciado(BaseModel):
    tipo: TipoContato
    valor: str = Field(min_length=1, max_length=500)


class EntradaDenuncia(BaseModel):
    canal_recebido: CanalRecebido
    nivel: Nivel
    contatos: list[ContatoDenunciado] = Field(default_factory=list, max_length=10)
    autoriza_texto: bool = False
    texto: str | None = Field(default=None, max_length=10_000)


def repositorio_ou_503(request: Request):
    repositorio = request.app.state.repositorio
    if repositorio is None:
        raise HTTPException(503, "Denúncias indisponíveis no momento: o banco de dados não está configurado.")
    return repositorio


@router.post("/denuncias", status_code=201)
def criar_denuncia(entrada: EntradaDenuncia, request: Request):
    repositorio = repositorio_ou_503(request)
    verificador = request.app.state.verificador

    contatos = []
    vistos = set()
    for contato in entrada.contatos:
        try:
            ident = normalizar(contato.valor, contato.tipo)
        except ValueError:
            continue  # contato ilegível é ignorado; o resto da denúncia segue
        if (ident.tipo, ident.valor) in vistos:
            continue
        vistos.add((ident.tipo, ident.valor))
        resultado = verificador.verificar(ident)
        contatos.append({
            "tipo": ident.tipo,
            "valor": ident.valor,
            "estado": resultado.estado.value,
            "parecido_com": resultado.parecido_com,
        })

    texto = (entrada.texto or "").strip() if entrada.autoriza_texto else ""
    if not contatos and not texto:
        raise HTTPException(422, "Inclua um contato da mensagem ou autorize o envio do texto para a análise.")

    try:
        criada = repositorio.criar_denuncia(entrada.canal_recebido, entrada.nivel, contatos, texto or None)
    except Exception as erro:  # banco fora do ar: resposta clara, sem detalhes internos
        registrar("denuncia_falhou", erro=type(erro).__name__)
        raise HTTPException(503, "Não conseguimos registrar a denúncia agora. Tente de novo em instantes.") from erro

    registrar("denuncia_criada", tipos=[c["tipo"] for c in contatos], estados=[c["estado"] for c in contatos],
              com_texto=bool(texto))
    return {
        "protocolo": criada["protocolo"],
        "criada_em": criada["criada_em"],
        "mensagem": "Recebemos sua denúncia. A equipe da Glina vai analisar e, se for golpe, avisar os investidores.",
    }
