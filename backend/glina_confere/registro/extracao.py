"""Encontra links, e-mails, telefones e carteiras dentro do texto colado.

O pacote de ML não extrai links da mensagem; esta camada faz isso para que todo
identificador presente no texto seja conferido no registro assinado.
"""
from __future__ import annotations

import re

from .normalizacao import Identificador, normalizar

MAX_IDENTIFICADORES = 10

RE_CARTEIRA = re.compile(r"(?<![0-9a-zA-Z])0x[0-9a-fA-F]{40}(?![0-9a-zA-Z])")
RE_EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@(?:[\w-]+\.)+[^\W\d_]{2,24}", re.UNICODE)
RE_LINK = re.compile(
    r"(?:https?://[^\s<>\"']+)"  # com esquema
    r"|(?:\b(?:www\.)?(?:[\w-]+\.)+[^\W\d_]{2,24}(?::\d+)?(?:/[^\s<>\"']*)?)",  # sem esquema
    re.UNICODE | re.IGNORECASE,
)
RE_TELEFONE = re.compile(
    r"(?<![\d\w])(?:\+?55[\s-]?)?\(?\d{2}\)?[\s-]?9?\s?\d{4}[\s.-]?\d{4}(?!\d)"
)
PONTUACAO_FINAL = ".,;:!?)]}'\""


def extrair(texto: str | None) -> list[Identificador]:
    if not texto:
        return []
    encontrados: list[Identificador] = []
    vistos: set[tuple[str, str]] = set()
    restante = texto

    def adicionar(trecho: str, tipo: str) -> None:
        try:
            ident = normalizar(trecho, tipo)
        except ValueError:
            return
        chave = (ident.tipo, ident.valor)
        if chave not in vistos and len(encontrados) < MAX_IDENTIFICADORES:
            vistos.add(chave)
            encontrados.append(ident)

    # Ordem importa: carteira e e-mail saem do texto antes de procurar links,
    # para que o domínio de um e-mail não vire um link.
    for padrao, tipo in ((RE_CARTEIRA, "carteira"), (RE_EMAIL, "email")):
        for achado in padrao.finditer(restante):
            adicionar(achado.group(0), tipo)
        restante = padrao.sub(" ", restante)

    for achado in RE_LINK.finditer(restante):
        trecho = achado.group(0).rstrip(PONTUACAO_FINAL)
        if _parece_numero(trecho):
            continue
        adicionar(trecho, "dominio")
    restante = RE_LINK.sub(" ", restante)

    for achado in RE_TELEFONE.finditer(restante):
        adicionar(achado.group(0), "telefone")

    return encontrados


def _parece_numero(trecho: str) -> bool:
    """Evita tratar valores como '1.000.000' ou versões como link."""
    host = trecho.split("/")[0]
    return bool(re.fullmatch(r"[\d.,]+", host))
