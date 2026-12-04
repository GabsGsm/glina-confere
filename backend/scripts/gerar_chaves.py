"""Gera o par de chaves Ed25519 do registro.

Uso (na raiz do repositório):
    python -m backend.scripts.gerar_chaves            # recusa sobrescrever chaves existentes
    python -m backend.scripts.gerar_chaves --forcar   # troca as chaves (exige reassinar o registro)

- segredos/chave_privada.pem    -> NUNCA vai para o git nem para a Vercel
- backend/dados/chave_publica.pem -> vai para o git; é a chave que o servidor confia
"""
from __future__ import annotations

import argparse
import os
import sys

from ..glina_confere.config import BACKEND_DIR, RAIZ
from ..glina_confere.registro.assinatura import gerar_par

PRIVADA = RAIZ / "segredos" / "chave_privada.pem"
PUBLICA = BACKEND_DIR / "dados" / "chave_publica.pem"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--forcar", action="store_true", help="sobrescreve chaves existentes")
    args = parser.parse_args()

    if PRIVADA.exists() and not args.forcar:
        print(f"Já existe {PRIVADA}. Use --forcar para trocar as chaves.")
        return 1
    privada_pem, publica_pem = gerar_par()
    PRIVADA.parent.mkdir(parents=True, exist_ok=True)
    PRIVADA.write_bytes(privada_pem)
    try:
        os.chmod(PRIVADA, 0o600)
    except OSError:
        pass  # Windows não usa permissões POSIX
    PUBLICA.write_bytes(publica_pem)
    print(f"Chave privada: {PRIVADA} (não compartilhe, não faça commit)")
    print(f"Chave pública: {PUBLICA}")
    print("Agora assine o registro: python -m backend.scripts.assinar_registro")
    return 0


if __name__ == "__main__":
    sys.exit(main())
