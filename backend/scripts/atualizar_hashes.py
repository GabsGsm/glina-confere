"""Recalcula os hashes SHA-256 dos modelos depois de um retreino legítimo.

Uso (na raiz do repositório):
    python -m backend.scripts.atualizar_hashes

O servidor recusa subir se um modelo em ml/glina_v3/models não bater com estes hashes.
Só rode este script com modelos que vieram do Nathannael.
"""
from __future__ import annotations

import hashlib
import json
import sys

from ..glina_confere.config import carregar
from ..glina_confere.ml.servico import HASHES


def main() -> int:
    modelos = sorted((carregar().ml_dir / "models").glob("*.joblib"))
    hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in modelos}
    HASHES.write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf-8")
    for nome, valor in hashes.items():
        print(f"{nome}: {valor}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
