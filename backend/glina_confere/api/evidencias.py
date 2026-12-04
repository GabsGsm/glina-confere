"""Evidências da denúncia: os trechos da mensagem que levantaram suspeita e por quê.

A equipe precisa saber o que acionou o alerta sem depender do texto completo (que só é
guardado com autorização). Por isso a denúncia leva sempre:
- os trechos (frases) que têm um contato ou um sinal típico de golpe, cada um com os sinais achados;
- o resultado que o investidor viu (nível, título, mensagem) e as pontuações das análises.
"""
from __future__ import annotations

import re
from typing import Any

MAX_TRECHOS = 6
MAX_TRECHO = 300

# Sinais simples e explicáveis. Não decidem nada: só mostram à equipe onde olhar.
SINAIS: dict[str, re.Pattern[str]] = {
    "pressa": re.compile(
        r"urgente|imediat|hoje|agora|\b24 ?h|horas?\b|prazo|expira|até (as )?\d|bloquead|bloqueio|suspens|cancelad|encerrad",
        re.I,
    ),
    "pede dados": re.compile(
        r"senha|c[óo]digo|token|confirm\w* (seus|os) dados|seus dados|cpf|cart[ãa]o|credenc|n[úu]mero secreto|"
        r"frase de recupera|seed|chave privada|titular",
        re.I,
    ),
    "dinheiro": re.compile(
        r"\bpix\b|transfer|dep[óo]sit|taxa|tarifa|pagamento|pague|boleto|quantia|valor|saque|retorno|rendimento|lucro|"
        r"garantid|b[ôo]nus|pr[êe]mio|sorteio|dobr",
        re.I,
    ),
    "pede clique ou instalação": re.compile(
        r"clique|clicando|bot[ãa]o|acesse|link|instal|baix[ea]|aplicativo|ferramenta|acesso remoto",
        re.I,
    ),
}

_FRASES = re.compile(r"(?<=[.!?])\s+|\n+")


def _cortar(texto: str) -> str:
    texto = " ".join(texto.split())
    return texto if len(texto) <= MAX_TRECHO else texto[: MAX_TRECHO - 1].rstrip() + "…"


def trechos(texto: str, contatos_originais: list[str]) -> list[dict[str, Any]]:
    """Frases com contato ou sinal de golpe. Sem nenhuma, a primeira parte da mensagem."""
    achados = []
    originais = [c.lower() for c in contatos_originais if c]
    for frase in filter(None, (f.strip() for f in _FRASES.split(texto or ""))):
        sinais = [nome for nome, padrao in SINAIS.items() if padrao.search(frase)]
        if any(c in frase.lower() for c in originais):
            sinais.insert(0, "contato")
        if sinais:
            achados.append({"texto": _cortar(frase), "sinais": sinais})
        if len(achados) == MAX_TRECHOS:
            break
    if not achados and (texto or "").strip():
        achados.append({"texto": _cortar(texto), "sinais": []})
    return achados


def montar(texto: str | None, canais: list, final: dict[str, Any] | None, indicios: dict[str, Any] | None) -> dict[str, Any]:
    lista = trechos(texto or "", [c.original for c in canais])
    sinais = sorted({s for t in lista for s in t["sinais"]})
    return {
        "trechos": lista,
        "sinais": sinais,
        "resultado": {k: final[k] for k in ("nivel", "titulo", "mensagem")} if final else None,
        "analises": {
            k: indicios.get(k) for k in ("analise_principal", "segunda_opiniao", "analise_link", "discordancia")
        } if indicios else None,
    }
