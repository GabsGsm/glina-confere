"""Assinatura Ed25519 do registro de canais oficiais.

O arquivo assinado é um envelope JSON:

    {
      "formato": "glina-registro/1",
      "chave_id": "<16 primeiros hex do SHA-256 da chave pública>",
      "payload": "<base64 dos bytes exatos do JSON do registro>",
      "assinatura": "<base64 da assinatura Ed25519 sobre esses bytes>"
    }

A assinatura cobre os bytes exatos do payload. Assim, reformatar o JSON do registro
não quebra a verificação: o verificador decodifica o base64, confere a assinatura
e só depois interpreta o conteúdo.
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import json
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

FORMATO = "glina-registro/1"


class EnvelopeInvalido(Exception):
    """O arquivo não tem o formato esperado."""


class AssinaturaInvalida(Exception):
    """A assinatura não confere com a chave pública confiável."""


def gerar_par() -> tuple[bytes, bytes]:
    """Gera um par de chaves e devolve (privada_pem, publica_pem)."""
    privada = Ed25519PrivateKey.generate()
    privada_pem = privada.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    )
    return privada_pem, publica_pem_de(privada)


def publica_pem_de(privada: Ed25519PrivateKey) -> bytes:
    return privada.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
    )


def carregar_privada(pem: bytes) -> Ed25519PrivateKey:
    chave = serialization.load_pem_private_key(pem, password=None)
    if not isinstance(chave, Ed25519PrivateKey):
        raise ValueError("A chave privada não é Ed25519")
    return chave


def carregar_publica(pem: bytes) -> Ed25519PublicKey:
    chave = serialization.load_pem_public_key(pem)
    if not isinstance(chave, Ed25519PublicKey):
        raise ValueError("A chave pública não é Ed25519")
    return chave


def chave_id(publica: Ed25519PublicKey) -> str:
    bruto = publica.public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return hashlib.sha256(bruto).hexdigest()[:16]


def assinar(registro: dict[str, Any], privada: Ed25519PrivateKey) -> dict[str, str]:
    payload = json.dumps(registro, ensure_ascii=False, indent=2, sort_keys=True).encode("utf-8")
    return {
        "formato": FORMATO,
        "chave_id": chave_id(privada.public_key()),
        "payload": base64.b64encode(payload).decode("ascii"),
        "assinatura": base64.b64encode(privada.sign(payload)).decode("ascii"),
    }


def abrir(envelope: Any, publica: Ed25519PublicKey) -> dict[str, Any]:
    """Confere a assinatura e devolve o registro. Nada do payload é lido antes disso."""
    if not isinstance(envelope, dict) or envelope.get("formato") != FORMATO:
        raise EnvelopeInvalido("Formato de envelope desconhecido")
    try:
        payload = base64.b64decode(envelope["payload"], validate=True)
        assinatura = base64.b64decode(envelope["assinatura"], validate=True)
    except (KeyError, TypeError, binascii.Error) as erro:
        raise EnvelopeInvalido("Envelope incompleto ou mal codificado") from erro
    if envelope.get("chave_id") != chave_id(publica):
        raise AssinaturaInvalida("Registro assinado por outra chave")
    try:
        publica.verify(assinatura, payload)
    except InvalidSignature as erro:
        raise AssinaturaInvalida("Assinatura não confere") from erro
    try:
        registro = json.loads(payload)
    except json.JSONDecodeError as erro:
        raise EnvelopeInvalido("Payload assinado não é JSON") from erro
    if not isinstance(registro, dict):
        raise EnvelopeInvalido("Payload assinado não é um objeto")
    return registro
