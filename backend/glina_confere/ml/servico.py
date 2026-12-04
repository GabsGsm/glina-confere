"""Adaptador para o pacote de ML do Nathannael (ml/glina_v3), usado sem alterações.

Arquivos joblib executam código ao serem carregados. Por isso, antes de importar o
app.py original, conferimos o SHA-256 de cada modelo contra hashes_modelos.json.
Se alguém trocar um modelo, o servidor não sobe. Depois de um retreino legítimo,
atualize os hashes com: python -m backend.scripts.atualizar_hashes
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from typing import Any

HASHES = Path(__file__).with_name("hashes_modelos.json")


class ModeloAlterado(RuntimeError):
    pass


class EntradaInvalidaML(ValueError):
    pass


def conferir_modelos(ml_dir: Path) -> None:
    esperados: dict[str, str] = json.loads(HASHES.read_text(encoding="utf-8"))
    for nome, hash_esperado in esperados.items():
        caminho = ml_dir / "models" / nome
        if not caminho.exists():
            raise ModeloAlterado(f"Modelo ausente: {caminho}")
        hash_atual = hashlib.sha256(caminho.read_bytes()).hexdigest()
        if hash_atual != hash_esperado:
            raise ModeloAlterado(f"Hash diferente do esperado para {nome}")


class ServicoML:
    def __init__(self, ml_dir: Path):
        ml_dir = Path(ml_dir)
        conferir_modelos(ml_dir)
        spec = importlib.util.spec_from_file_location("glina_ml_app", ml_dir / "app.py")
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Não encontrei {ml_dir / 'app.py'}")
        modulo = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(modulo)  # carrega os três modelos uma única vez
        self.app = modulo.app  # API original, montada em /ml quando habilitada
        self._analyze = modulo.analyze
        self._Input = modulo.Input

    def analisar(self, texto: str | None, link: str | None) -> dict[str, Any]:
        """Chama a mesma função da rota POST /analyze do pacote original."""
        from fastapi import HTTPException

        try:
            return self._analyze(self._Input(text=texto, url=link))
        except HTTPException as erro:
            raise EntradaInvalidaML(str(erro.detail)) from erro
