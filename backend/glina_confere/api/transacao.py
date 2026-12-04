"""Antes de assinar: decodifica uma transação fictícia e explica, em português, o que ela faz.

POST /api/transacao {"contrato": "0x…", "dados": "0x…", "valor_eth": "0"}

- Lê a função chamada (transfer, approve, setApprovalForAll…) e os parâmetros dos dados da transação.
- Confere cada endereço envolvido na mesma lista oficial assinada dos canais (e aponta imitações).
- Classifica o risco (baixo, atenção, perigo) com os motivos e simula saldo e permissões antes e depois,
  com um saldo fictício. Nada é enviado a nenhuma rede: tudo é cenário de teste.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from ..registro.normalizacao import normalizar
from .seguranca import registrar

router = APIRouter(prefix="/api")

ILIMITADO = 2**255  # approve com valor perto de 2^256-1 é a "autorização infinita" usada em golpes
SALDO_FICTICIO = 1_000  # em unidades do token, só para a simulação
COTAS_FICTICIAS = 3  # itens de uma coleção NFT, só para a simulação

# Catálogo de tokens de TESTE (fictícios). Serve só para mostrar nome e casas decimais;
# estar aqui não torna nada oficial. Oficial é só o que está na lista assinada.
TOKENS: dict[str, dict[str, Any]] = {
    "0x4a5e8f2b9c1d3e6f7a8b9c0d1e2f3a4b5c6d7e8f": {"simbolo": "USDT-teste", "decimais": 6, "padrao": "erc20"},
    "0x9b8c7d6e5f4a3b2c1d0e9f8a7b6c5d4e3f2a1b0c": {"simbolo": "GLN-teste", "decimais": 18, "padrao": "erc20"},
    "0x2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d": {"simbolo": "Cotas-teste (NFT)", "decimais": 0, "padrao": "erc721"},
}

# seletor (4 primeiros bytes do keccak da assinatura) -> nome, parâmetros (tipo, papel)
FUNCOES: dict[str, tuple[str, list[tuple[str, str]]]] = {
    "a9059cbb": ("transfer", [("address", "destino"), ("uint256", "quantia")]),
    "095ea7b3": ("approve", [("address", "autorizado"), ("uint256", "quantia")]),
    "39509351": ("increaseAllowance", [("address", "autorizado"), ("uint256", "quantia")]),
    "23b872dd": ("transferFrom", [("address", "origem"), ("address", "destino"), ("uint256", "quantia")]),
    "a22cb465": ("setApprovalForAll", [("address", "autorizado"), ("bool", "aprovado")]),
    "42842e0e": ("safeTransferFrom", [("address", "origem"), ("address", "destino"), ("uint256", "item")]),
}

PAPEIS = {
    "destino": "Quem recebe",
    "autorizado": "Quem ganha a permissão",
    "origem": "De onde sai",
    "contrato": "Contrato chamado",
}

FALAS = {
    "perigo": "Pare! Essa eu não assinaria de jeito nenhum.",
    "atencao": "Calma: confira com a Glina antes de assinar.",
    "baixo": "Parece tranquila, mas confira a quantia antes.",
}

PASSOS = {
    "perigo": [
        "Não assine. Feche a página ou o app que pediu a assinatura.",
        "Se já assinou uma permissão, revogue: faça um approve com valor 0 para o mesmo endereço e avise a Glina.",
        "Denuncie aqui embaixo para a equipe avisar outros investidores.",
    ],
    "atencao": [
        "Confirme pelo app ou pelos Canais oficiais se a Glina pediu mesmo essa operação.",
        "Se for dar uma permissão, autorize só a quantia exata, nunca ilimitada.",
        "Na dúvida, não assine: uma transação assinada não tem como ser desfeita.",
    ],
    "baixo": [
        "Confira se a quantia e o destino são os que você esperava.",
        "A Glina nunca pede assinatura por mensagem: comece a operação sempre pelo app.",
    ],
}

RE_HEX = re.compile(r"^(0x)?[0-9a-fA-F]*$")


class TransacaoInvalida(ValueError):
    pass


class EntradaTransacao(BaseModel):
    contrato: str = Field(min_length=1, max_length=100)
    dados: str = Field(default="", max_length=20_000)
    valor_eth: str | None = Field(default=None, max_length=40)


@dataclass
class Envolvido:
    papel: str
    valor: str
    estado: str
    rotulo: str | None
    parecido_com: list[str]

    def json(self) -> dict[str, Any]:
        return {"papel": self.papel, "papel_texto": PAPEIS.get(self.papel, self.papel), "valor": self.valor,
                "estado": self.estado, "rotulo": self.rotulo, "parecido_com": self.parecido_com}


def _limpar_hex(texto: str) -> str:
    texto = re.sub(r"\s+", "", texto or "")
    if not RE_HEX.match(texto):
        raise TransacaoInvalida("Os dados da transação devem estar em hexadecimal (0-9 e a-f), começando com 0x.")
    texto = texto[2:] if texto.lower().startswith("0x") else texto
    if len(texto) % 2:
        raise TransacaoInvalida("Os dados da transação estão incompletos (número ímpar de caracteres).")
    return texto.lower()


def _endereco(palavra: str) -> str:
    if palavra[:24].strip("0"):
        raise TransacaoInvalida("Um dos endereços nos dados não é válido.")
    return "0x" + palavra[24:]


def _uint(palavra: str) -> int:
    return int(palavra, 16)


def _bool(palavra: str) -> bool:
    valor = int(palavra, 16)
    if valor not in (0, 1):
        raise TransacaoInvalida("Um parâmetro sim/não da transação tem valor inválido.")
    return bool(valor)


def quantia_legivel(valor: int, decimais: int, simbolo: str | None) -> str:
    if valor >= ILIMITADO:
        return f"ilimitada (todos os seus {simbolo or 'tokens'}, agora e no futuro)"
    numero = Decimal(valor) / (Decimal(10) ** decimais)
    texto = f"{numero:,.6f}".rstrip("0").rstrip(".").replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{texto} {simbolo}" if simbolo else f"{texto} (unidades de um token desconhecido)"


def _curto(endereco: str) -> str:
    return f"{endereco[:6]}…{endereco[-4:]}"


def _conferir(verificador, papel: str, endereco: str) -> Envolvido:
    resultado = verificador.verificar(normalizar(endereco, "carteira"))
    return Envolvido(papel, resultado.valor, resultado.estado.value, resultado.rotulo, list(resultado.parecido_com))


def decodificar(contrato: str, dados: str, valor_eth: str | None, verificador) -> dict[str, Any]:
    try:
        contrato_norm = normalizar(contrato.strip(), "carteira").valor
    except ValueError as erro:
        raise TransacaoInvalida("O contrato precisa ser um endereço 0x com 40 caracteres hexadecimais.") from erro
    hexa = _limpar_hex(dados)
    try:
        eth = Decimal((valor_eth or "0").replace(",", ".").strip() or "0")
    except InvalidOperation as erro:
        raise TransacaoInvalida("O valor em ETH não é um número.") from erro
    if eth < 0:
        raise TransacaoInvalida("O valor em ETH não pode ser negativo.")

    token = TOKENS.get(contrato_norm)
    simbolo = token["simbolo"] if token else None
    decimais = token["decimais"] if token else 0
    motivos: list[str] = []
    risco = "baixo"

    def subir(nivel: str, motivo: str) -> None:
        nonlocal risco
        ordem = ["baixo", "atencao", "perigo"]
        if ordem.index(nivel) > ordem.index(risco):
            risco = nivel
        motivos.append(motivo)

    contrato_env = _conferir(verificador, "contrato", contrato_norm)
    envolvidos: list[Envolvido] = [contrato_env]
    parametros: list[dict[str, Any]] = []
    simulacao: dict[str, Any] | None = None

    if contrato_env.estado == "INCONCLUSIVO":
        subir("atencao", "A lista oficial não pode ser conferida agora, então nenhum endereço pôde ser confirmado.")

    # ----- Só envio de ETH (sem dados) -----
    if not hexa:
        funcao, assinatura = "envio de ETH", "(sem dados)"
        if eth == 0:
            subir("atencao", "A transação não tem dados nem valor: não faz nada visível. Desconfie de quem pediu.")
        destino = contrato_env
        destino.papel = "destino"
        resumo = f"Você vai enviar {eth} ETH de teste para {_curto(destino.valor)}."
        if destino.estado != "RECONHECIDO":
            subir("atencao", "O destino não está na lista oficial da Glina.")
        if destino.parecido_com:
            subir("perigo", f"O destino imita a carteira oficial {_curto(destino.parecido_com[0])}: mesmo começo e mesmo fim.")
        return _montar(funcao, assinatura, contrato_norm, token, parametros, envolvidos, risco, motivos, resumo, None, eth)

    if len(hexa) < 8:
        raise TransacaoInvalida("Os dados são curtos demais para indicar uma função.")
    seletor, corpo = hexa[:8], hexa[8:]
    if seletor not in FUNCOES:
        subir("atencao", f"Função desconhecida (código 0x{seletor}): não dá para explicar o que ela faz.")
        resumo = "Não conseguimos ler o que esta transação faz. Se você não sabe o que está assinando, não assine."
        return _montar("desconhecida", f"0x{seletor}", contrato_norm, token, parametros, envolvidos, risco, motivos, resumo, None, eth)

    funcao, especificacao = FUNCOES[seletor]
    if len(corpo) < 64 * len(especificacao):
        raise TransacaoInvalida(f"Os dados de {funcao} estão incompletos.")
    palavras = [corpo[i * 64:(i + 1) * 64] for i in range(len(especificacao))]
    valores: dict[str, Any] = {}
    for (tipo, papel), palavra in zip(especificacao, palavras):
        if tipo == "address":
            valores[papel] = _endereco(palavra)
        elif tipo == "uint256":
            valores[papel] = _uint(palavra)
        else:
            valores[papel] = _bool(palavra)
    assinatura = f"{funcao}({', '.join(t for t, _ in especificacao)})"

    if not token:
        subir("atencao", f"O contrato {_curto(contrato_norm)} não é um token conhecido: não dá para saber o que ele representa.")

    for papel in ("origem", "destino", "autorizado"):
        if papel in valores:
            envolvido = _conferir(verificador, papel, valores[papel])
            envolvidos.append(envolvido)
            if envolvido.parecido_com:
                subir("perigo", f"{PAPEIS[papel]} imita a carteira oficial {_curto(envolvido.parecido_com[0])}: mesmo começo e mesmo fim, meio diferente.")
            elif envolvido.estado == "REVOGADO":
                subir("perigo", f"{PAPEIS[papel]} é uma carteira oficial que foi desativada.")

    def oficial(papel: str) -> bool:
        return any(e.papel == papel and e.estado == "RECONHECIDO" for e in envolvidos)

    quantia = valores.get("quantia")
    legivel = quantia_legivel(quantia, decimais, simbolo) if quantia is not None else None
    for tipo, papel in especificacao:
        valor = valores[papel]
        if tipo == "address":
            texto = valor
        elif papel == "quantia":
            texto = legivel
        elif papel == "item":
            texto = f"item nº {valor}"
        else:
            texto = "sim" if valor else "não"
        parametros.append({"nome": papel, "tipo": tipo, "valor": str(valor), "legivel": texto})

    nome_token = simbolo or "tokens deste contrato"
    if funcao in ("approve", "increaseAllowance"):
        autorizado = valores["autorizado"]
        if quantia == 0 and funcao == "approve":
            resumo = f"Você vai REMOVER a permissão de {_curto(autorizado)} de mexer nos seus {nome_token}."
            motivos.append("Zerar uma permissão é o jeito de revogar um acesso dado antes.")
        else:
            quanto = f"TODOS os seus {nome_token}, sem limite" if quantia >= ILIMITADO else f"até {legivel}"
            resumo = f"Você vai permitir que {_curto(autorizado)} tire {quanto} da sua carteira, sem pedir de novo."
            if quantia >= ILIMITADO:
                subir("perigo" if not oficial("autorizado") else "atencao",
                      "Autorização ilimitada: quem recebe pode esvaziar seu saldo deste token a qualquer momento.")
            if not oficial("autorizado"):
                subir("perigo" if quantia >= ILIMITADO else "atencao", "Quem ganha a permissão não está na lista oficial da Glina.")
        antes_perm, depois_perm = 0, quantia
        simulacao = {
            "unidade": simbolo or "unidades",
            "linhas": [
                {"item": "Seu saldo", "antes": f"{SALDO_FICTICIO:,}".replace(",", "."), "depois": f"{SALDO_FICTICIO:,}".replace(",", ".") + " (por enquanto)"},
                {"item": f"Quanto {_curto(autorizado)} pode tirar", "antes": str(antes_perm),
                 "depois": "tudo, sem limite" if depois_perm >= ILIMITADO else quantia_legivel(depois_perm, decimais, None).split(" (")[0]},
            ],
            "observacao": "Assinar uma permissão não move nada na hora: o risco é o que o autorizado pode fazer depois.",
        }
    elif funcao == "setApprovalForAll":
        autorizado = valores["autorizado"]
        if valores["aprovado"]:
            resumo = f"Você vai dar a {_curto(autorizado)} acesso a TODOS os seus itens de {nome_token}, inclusive os que chegarem depois."
            subir("perigo" if not oficial("autorizado") else "atencao",
                  "Permissão total sobre a coleção: é o pedido mais comum em golpes com NFT.")
        else:
            resumo = f"Você vai REMOVER o acesso de {_curto(autorizado)} aos seus itens de {nome_token}."
            motivos.append("Desligar essa permissão é o jeito de revogar um acesso dado antes.")
        simulacao = {
            "unidade": "itens",
            "linhas": [
                {"item": "Seus itens", "antes": str(COTAS_FICTICIAS), "depois": f"{COTAS_FICTICIAS} (por enquanto)"},
                {"item": f"Quantos {_curto(autorizado)} pode mover", "antes": "0",
                 "depois": "todos" if valores["aprovado"] else "0"},
            ],
            "observacao": "Com essa permissão, o autorizado pode levar os itens quando quiser, sem nova assinatura.",
        }
    else:  # transfer, transferFrom, safeTransferFrom
        destino = valores["destino"]
        if funcao == "safeTransferFrom":
            resumo = f"Você vai enviar o item nº {valores['item']} de {nome_token} para {_curto(destino)}."
            quantia_sim = 1
        else:
            resumo = f"Você vai enviar {legivel} para {_curto(destino)}."
            quantia_sim = quantia
        if "origem" in valores:
            resumo += f" Os itens saem de {_curto(valores['origem'])}."
            if funcao == "transferFrom":
                subir("atencao", "transferFrom move tokens de outra carteira usando uma permissão dada antes. Confirme que você entende de onde saem.")
        if not oficial("destino"):
            subir("atencao", "O destino não está na lista oficial da Glina. Dinheiro enviado não volta.")
        else:
            motivos.append("O destino é uma carteira oficial da lista assinada.")
        if quantia_sim is not None and quantia_sim >= ILIMITADO:
            subir("perigo", "A quantia é absurda (praticamente infinita): a transação vai falhar ou é uma armadilha.")
        if funcao == "safeTransferFrom":
            linhas = [{"item": "Seus itens", "antes": str(COTAS_FICTICIAS), "depois": str(COTAS_FICTICIAS - 1)}]
        else:
            enviado = Decimal(quantia_sim) / (Decimal(10) ** decimais) if quantia_sim < ILIMITADO else Decimal(SALDO_FICTICIO + 1)
            depois = Decimal(SALDO_FICTICIO) - enviado
            linhas = [{
                "item": "Seu saldo",
                "antes": f"{SALDO_FICTICIO:,}".replace(",", "."),
                "depois": "falharia: saldo insuficiente" if depois < 0 else quantia_legivel(int(depois * 10**decimais), decimais, None).split(" (")[0],
            }]
        simulacao = {"unidade": simbolo or "unidades", "linhas": linhas,
                     "observacao": "Uma transferência não tem volta: confira o destino caractere por caractere."}

    if eth > 0:
        subir("atencao", f"Além disso, a transação envia {eth} ETH de teste para o contrato.")

    return _montar(funcao, assinatura, contrato_norm, token, parametros, envolvidos, risco, motivos, resumo, simulacao, eth)


def _montar(funcao, assinatura, contrato, token, parametros, envolvidos, risco, motivos, resumo, simulacao, eth) -> dict[str, Any]:
    titulos = {
        "perigo": "Não assine: esta transação é perigosa",
        "atencao": "Atenção antes de assinar",
        "baixo": "Risco baixo",
    }
    return {
        "risco": risco,
        "titulo": titulos[risco],
        "resumo": resumo,
        "motivos": motivos,
        "fala_mascote": FALAS[risco],
        "proximos_passos": PASSOS[risco],
        "funcao": funcao,
        "assinatura": assinatura,
        "contrato": {"endereco": contrato, "token": token},
        "parametros": parametros,
        "enderecos": [e.json() for e in envolvidos],
        "valor_eth": str(eth),
        "simulacao": {**simulacao, "saldo_ficticio": True} if simulacao else None,
        "aviso": "Cenário de teste: endereços e tokens fictícios. Nada é enviado a nenhuma rede.",
    }


@router.post("/transacao")
def transacao(entrada: EntradaTransacao, request: Request):
    try:
        resultado = decodificar(entrada.contrato, entrada.dados, entrada.valor_eth, request.app.state.verificador)
    except TransacaoInvalida as erro:
        raise HTTPException(422, str(erro)) from erro
    registrar("transacao", funcao=resultado["funcao"], risco=resultado["risco"])
    return resultado
