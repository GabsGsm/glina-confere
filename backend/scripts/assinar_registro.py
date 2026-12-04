"""Assina a lista de canais oficiais e grava o envelope que o servidor lê.

Uso normal (na raiz do repositório):
    python -m backend.scripts.assinar_registro              # válido por 14 dias
    python -m backend.scripts.assinar_registro --dias 30

Depois faça commit de backend/dados/registro_assinado.json e publique na Vercel.

Cenários de demonstração (gravam em backend/var/, nunca no registro oficial):
    python -m backend.scripts.assinar_registro --cenario vencido
    python -m backend.scripts.assinar_registro --cenario adulterado
    python -m backend.scripts.assinar_registro --cenario versao_antiga
Para usar um cenário, aponte o servidor para o arquivo gerado:
    GLINA_REGISTRO=backend/var/cenario_vencido.json uvicorn backend.glina_confere.main:app
"""
from __future__ import annotations

import argparse
import base64
import json
import sys
from datetime import datetime, timedelta, timezone

from ..glina_confere.config import BACKEND_DIR
from ..glina_confere.registro.assinatura import assinar, carregar_privada
from ..glina_confere.registro.verificador import interpretar
from .gerar_chaves import PRIVADA

FONTE = BACKEND_DIR / "dados" / "canais.json"
SAIDA = BACKEND_DIR / "dados" / "registro_assinado.json"
CENARIOS = ("vencido", "adulterado", "versao_antiga")


def _iso(momento: datetime) -> str:
    return momento.replace(microsecond=0).isoformat().replace("+00:00", "Z")


def montar(dias: float, versao: int | None = None, agora: datetime | None = None) -> dict:
    fonte = json.loads(FONTE.read_text(encoding="utf-8"))
    agora = agora or datetime.now(timezone.utc)
    registro = {
        "emissor": fonte["emissor"],
        "versao": versao if versao is not None else fonte["versao"],
        "emitido_em": _iso(agora),
        "valido_ate": _iso(agora + timedelta(days=dias)),
        "canais": fonte["canais"],
    }
    interpretar(registro)  # falha cedo se a lista tiver erro de digitação
    return registro


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dias", type=float, default=14, help="validade em dias (padrão: 14)")
    parser.add_argument("--cenario", choices=CENARIOS, help="gera um registro de demonstração com problema")
    args = parser.parse_args()

    if not PRIVADA.exists():
        print("Chave privada não encontrada. Rode antes: python -m backend.scripts.gerar_chaves")
        return 1
    privada = carregar_privada(PRIVADA.read_bytes())
    agora = datetime.now(timezone.utc)

    if args.cenario == "vencido":
        envelope = assinar(montar(dias=1, agora=agora - timedelta(days=3)), privada)
    elif args.cenario == "versao_antiga":
        # Lista válida e bem assinada, mas o servidor já exige uma versão mais nova.
        fonte_versao = json.loads(FONTE.read_text(encoding="utf-8"))["versao"]
        envelope = assinar(montar(args.dias, versao=fonte_versao), privada)
        print(f"Suba o servidor com GLINA_VERSAO_MINIMA={fonte_versao + 1} para ver a lista ser recusada.")
    else:
        envelope = assinar(montar(args.dias), privada)
        if args.cenario == "adulterado":
            # Simula alguém incluindo um domínio falso na lista sem ter a chave privada.
            dados = json.loads(base64.b64decode(envelope["payload"]))
            dados["canais"].append({"tipo": "dominio", "valor": "glina-premios.example", "rotulo": "Falso", "status": "ativo"})
            envelope["payload"] = base64.b64encode(json.dumps(dados).encode()).decode()

    destino = SAIDA
    if args.cenario:
        destino = BACKEND_DIR / "var" / f"cenario_{args.cenario}.json"
        destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(envelope, indent=2) + "\n", encoding="utf-8")
    print(f"Gravado: {destino}")
    if not args.cenario:
        registro = json.loads(base64.b64decode(envelope["payload"]))
        print(f"Versão {registro['versao']}, válido até {registro['valido_ate']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
