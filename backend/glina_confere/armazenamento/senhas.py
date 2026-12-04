"""Hash de senha dos usuários do painel com scrypt (biblioteca padrão do Python, sem dependência nova)."""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

N, R, P = 2**14, 8, 1


def _b64(dados: bytes) -> str:
    return base64.b64encode(dados).decode("ascii")


def gerar_hash(senha: str) -> str:
    sal = secrets.token_bytes(16)
    chave = hashlib.scrypt(senha.encode(), salt=sal, n=N, r=R, p=P, dklen=32)
    return f"scrypt${N}${R}${P}${_b64(sal)}${_b64(chave)}"


def conferir(senha: str, guardado: str) -> bool:
    try:
        nome, n, r, p, sal, chave = guardado.split("$")
        if nome != "scrypt":
            return False
        calculada = hashlib.scrypt(
            senha.encode(), salt=base64.b64decode(sal), n=int(n), r=int(r), p=int(p), dklen=len(base64.b64decode(chave))
        )
        return hmac.compare_digest(calculada, base64.b64decode(chave))
    except (ValueError, TypeError):
        return False


# Usado quando o login não existe, para a resposta levar o mesmo tempo (não revela quem existe).
HASH_FALSO = gerar_hash(secrets.token_hex(8))
