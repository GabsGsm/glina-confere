"""Denúncia feita pelo investidor a partir do resultado de uma conferência.

POST /api/denuncias -> {"protocolo": "GC-XXXX-XXXX", ...}

O servidor refaz a análise: os contatos são extraídos do texto e conferidos de novo, e o nível
guardado é o calculado aqui (o estado de cada contato vem do registro assinado, não do navegador).
Os trechos suspeitos vão sempre como evidência; o texto completo só com autorização.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..armazenamento.repositorio import CANAIS_RECEBIDO, NIVEIS
from ..registro.normalizacao import TIPOS, normalizar
from . import evidencias, resumo, rotas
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
    texto = (entrada.texto or "").strip()[:10_000]

    # O servidor refaz a análise do texto: nível, contatos e evidências são dele, não do navegador.
    canais_texto, ml, final = rotas.analisar(request, texto or None, None) if texto else ([], None, None)

    contatos, vistos, canais = [], set(), []
    candidatos = [(c.tipo, c.valor, c) for c in canais_texto]
    for contato in entrada.contatos:
        try:
            ident = normalizar(contato.valor, contato.tipo)
        except ValueError:
            continue  # contato ilegível é ignorado; o resto da denúncia segue
        candidatos.append((ident.tipo, ident.valor, ident))
    for tipo, valor, origem in candidatos:
        if (tipo, valor) in vistos:
            continue
        vistos.add((tipo, valor))
        resultado = origem if hasattr(origem, "estado") else verificador.verificar(origem)
        canais.append(resultado)
        contatos.append({
            "tipo": resultado.tipo,
            "valor": resultado.valor,
            "estado": resultado.estado.value,
            "parecido_com": resultado.parecido_com,
        })

    if not contatos and not texto:
        raise HTTPException(422, "Inclua um contato ou o texto da mensagem para denunciar.")

    if final is None or len(canais) > len(canais_texto):
        final = resumo.montar(canais, ml, tem_texto=bool(texto))
    evid = evidencias.montar(texto, canais, final, resumo.indicios(ml))
    texto_guardado = texto if entrada.autoriza_texto else None

    try:
        criada = repositorio.criar_denuncia(entrada.canal_recebido, final["nivel"], contatos, texto_guardado, evid)
    except Exception as erro:  # banco fora do ar: resposta clara, sem detalhes internos
        registrar("denuncia_falhou", erro=type(erro).__name__)
        raise HTTPException(503, "Não conseguimos registrar a denúncia agora. Tente de novo em instantes.") from erro

    registrar("denuncia_criada", tipos=[c["tipo"] for c in contatos], estados=[c["estado"] for c in contatos],
              com_texto=bool(texto_guardado), trechos=len(evid["trechos"]))
    return {
        "protocolo": criada["protocolo"],
        "criada_em": criada["criada_em"],
        "mensagem": "Recebemos sua denúncia. A equipe da Glina vai analisar e, se for golpe, avisar os investidores.",
    }
