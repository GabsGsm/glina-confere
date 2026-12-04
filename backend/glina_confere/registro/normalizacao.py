"""Transforma o que a pessoa colou em identificadores comparáveis com o registro.

Tipos suportados: dominio (vindo de um link), telefone, email e carteira.
Nenhuma URL é aberta: tudo é analisado só como texto.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urlsplit

import phonenumbers

TIPOS = ("dominio", "telefone", "email", "carteira")

RE_CARTEIRA = re.compile(r"^0x[0-9a-fA-F]{40}$")
RE_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
RE_SO_TELEFONE = re.compile(r"^[\d\s()+.\-]{8,25}$")

ENCURTADORES = {
    "bit.ly", "tinyurl.com", "cutt.ly", "t.co", "is.gd", "rebrand.ly", "ow.ly",
    "encurtador.com.br", "shorturl.at", "s.id", "rb.gy", "tiny.cc",
}


@dataclass
class Identificador:
    tipo: str
    valor: str  # forma normalizada usada na comparação
    original: str  # como apareceu na entrada
    avisos: list[str] = field(default_factory=list)


def detectar_tipo(entrada: str) -> str:
    texto = entrada.strip()
    if RE_CARTEIRA.match(texto):
        return "carteira"
    if "@" in texto and RE_EMAIL.match(texto.removeprefix("mailto:")):
        return "email"
    if RE_SO_TELEFONE.match(texto) and sum(c.isdigit() for c in texto) >= 10:
        return "telefone"
    return "dominio"


def normalizar(entrada: str, tipo: str | None = None) -> Identificador:
    tipo = tipo or detectar_tipo(entrada)
    funcoes = {
        "dominio": normalizar_dominio,
        "telefone": normalizar_telefone,
        "email": normalizar_email,
        "carteira": normalizar_carteira,
    }
    if tipo not in funcoes:
        raise ValueError(f"Tipo desconhecido: {tipo}")
    return funcoes[tipo](entrada)


def _host_idna(host: str) -> tuple[str, list[str]]:
    """Converte o host para a forma ASCII (punycode) e avisa sobre letras estrangeiras."""
    avisos: list[str] = []
    host = host.strip().lower().rstrip(".")
    if not host or " " in host:
        raise ValueError("Endereço inválido")
    if not host.isascii():
        avisos.append("caracteres_estrangeiros")
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError as erro:
            raise ValueError("Endereço com caracteres inválidos") from erro
    elif any(parte.startswith("xn--") for parte in host.split(".")):
        avisos.append("caracteres_estrangeiros")
    if "." not in host:
        raise ValueError("Endereço sem domínio")
    return host, avisos


def normalizar_dominio(entrada: str) -> Identificador:
    original = entrada.strip()
    bruto = original if "://" in original else "https://" + original
    try:
        partes = urlsplit(bruto)
        host = partes.hostname or ""
    except ValueError as erro:
        raise ValueError("Link inválido") from erro
    host, avisos = _host_idna(host)
    if "@" in partes.netloc:
        avisos.append("usa_arroba_para_disfarcar")
    if partes.scheme == "http":
        avisos.append("sem_https")
    if host in ENCURTADORES:
        avisos.append("link_encurtado")
    if re.fullmatch(r"[\d.]+", host):
        avisos.append("endereco_numerico")
    return Identificador("dominio", host, original, avisos)


def normalizar_telefone(entrada: str) -> Identificador:
    original = entrada.strip()
    try:
        numero = phonenumbers.parse(original, "BR")
    except phonenumbers.NumberParseException as erro:
        raise ValueError("Telefone inválido") from erro
    if not phonenumbers.is_possible_number(numero):
        raise ValueError("Telefone inválido")
    valor = phonenumbers.format_number(numero, phonenumbers.PhoneNumberFormat.E164)
    avisos = [] if numero.country_code == 55 else ["telefone_estrangeiro"]
    return Identificador("telefone", valor, original, avisos)


def normalizar_email(entrada: str) -> Identificador:
    original = entrada.strip()
    texto = original.removeprefix("mailto:").strip("<>").lower()
    if not RE_EMAIL.match(texto):
        raise ValueError("E-mail inválido")
    usuario, _, dominio = texto.rpartition("@")
    dominio, avisos = _host_idna(dominio)
    return Identificador("email", f"{usuario}@{dominio}", original, avisos)


def normalizar_carteira(entrada: str) -> Identificador:
    original = entrada.strip()
    if not RE_CARTEIRA.match(original):
        raise ValueError("Carteira inválida")
    # Comparação sem diferenciar maiúsculas. O checksum EIP-55 fica para uma próxima versão.
    return Identificador("carteira", original.lower(), original, [])
