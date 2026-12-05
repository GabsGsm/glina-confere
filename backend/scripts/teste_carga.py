"""Teste de carga da própria cópia do Glina Confere (nunca de sistemas de terceiros).

Dois cenários:
- abuso: uma única origem dispara muitas consultas ao mesmo tempo. Espera-se que o limite de
  requisições responda 429 e que o serviço continue de pé (o "monitor" consulta /api/saude durante o ataque).
- capacidade: uso pesado legítimo (rode o servidor com GLINA_LIMITE_POR_MINUTO alto) para medir
  quantas conferências por segundo uma instância aguenta e com que latência.

Uso (na raiz do repositório, com o servidor rodando):
    uvicorn backend.glina_confere.main:app --port 8000
    python -m backend.scripts.teste_carga --cenario abuso
    GLINA_LIMITE_POR_MINUTO=1000000 uvicorn backend.glina_confere.main:app --port 8000
    python -m backend.scripts.teste_carga --cenario capacidade

Por segurança o script só aceita endereços locais, a não ser com --permitir-remoto
(e mesmo assim, só contra uma cópia que seja do próprio time).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time
from collections import Counter
from urllib.parse import urlparse

import httpx

GOLPE = (
    "URGENTE: sua conta Glina será bloqueada hoje. Para evitar, acesse glina-suporte.example/login "
    "e confirme sua senha e o código que chegou por SMS."
)
LOCAIS = {"127.0.0.1", "localhost", "::1"}


def percentil(valores: list[float], p: float) -> float:
    if not valores:
        return 0.0
    ordenados = sorted(valores)
    indice = min(len(ordenados) - 1, max(0, round(p / 100 * (len(ordenados) - 1))))
    return ordenados[indice]


def resumo_latencias(valores: list[float]) -> dict:
    ms = [v * 1000 for v in valores]
    return {
        "p50_ms": round(percentil(ms, 50), 1),
        "p95_ms": round(percentil(ms, 95), 1),
        "p99_ms": round(percentil(ms, 99), 1),
        "max_ms": round(max(ms), 1) if ms else 0.0,
        "media_ms": round(statistics.fmean(ms), 1) if ms else 0.0,
    }


async def disparar(cliente: httpx.AsyncClient, pedidos: list[tuple[str, dict]], concorrencia: int):
    fila: asyncio.Queue = asyncio.Queue()
    for pedido in pedidos:
        fila.put_nowait(pedido)
    codigos: Counter = Counter()
    latencias_ok: list[float] = []

    async def trabalhador():
        while True:
            try:
                rota, corpo = fila.get_nowait()
            except asyncio.QueueEmpty:
                return
            inicio = time.perf_counter()
            try:
                resposta = await cliente.post(rota, json=corpo)
                codigos[resposta.status_code] += 1
                if resposta.status_code == 200:
                    latencias_ok.append(time.perf_counter() - inicio)
            except httpx.HTTPError as erro:
                codigos[f"erro:{type(erro).__name__}"] += 1

    await asyncio.gather(*(trabalhador() for _ in range(concorrencia)))
    return codigos, latencias_ok


async def monitorar(cliente: httpx.AsyncClient, parar: asyncio.Event):
    """Consulta /api/saude a cada 100 ms enquanto a carga roda: o serviço continua respondendo?"""
    latencias, falhas = [], 0
    while not parar.is_set():
        inicio = time.perf_counter()
        try:
            resposta = await cliente.get("/api/saude")
            if resposta.status_code == 200:
                latencias.append(time.perf_counter() - inicio)
            else:
                falhas += 1
        except httpx.HTTPError:
            falhas += 1
        await asyncio.sleep(0.1)
    return latencias, falhas


async def cenario(url: str, nome: str, total: int, concorrencia: int) -> dict:
    if nome == "abuso":
        pedidos = [("/api/conferir", {"texto": GOLPE})] * total
    else:  # capacidade: 70% conferência de contato, 30% conferência de mensagem com IA
        pedidos = [
            ("/api/conferir", {"texto": GOLPE}) if i % 10 < 3 else ("/api/verificar", {"valor": "(11) 99000-1000"})
            for i in range(total)
        ]
    limites = httpx.Limits(max_connections=concorrencia + 5, max_keepalive_connections=concorrencia + 5)
    async with httpx.AsyncClient(base_url=url, timeout=30, limits=limites) as cliente, \
            httpx.AsyncClient(base_url=url, timeout=30) as monitor:
        parar = asyncio.Event()
        tarefa_monitor = asyncio.create_task(monitorar(monitor, parar))
        inicio = time.perf_counter()
        codigos, latencias = await disparar(cliente, pedidos, concorrencia)
        duracao = time.perf_counter() - inicio
        parar.set()
        latencias_saude, falhas_saude = await tarefa_monitor
        saude_final = (await monitor.get("/api/saude")).status_code

    erros_servidor = sum(n for c, n in codigos.items() if isinstance(c, int) and c >= 500)
    erros_rede = sum(n for c, n in codigos.items() if isinstance(c, str))
    return {
        "cenario": nome,
        "pedidos": total,
        "concorrencia": concorrencia,
        "duracao_s": round(duracao, 2),
        "pedidos_por_s": round(total / duracao, 1),
        "respostas": {str(c): n for c, n in sorted(codigos.items(), key=lambda kv: str(kv[0]))},
        "erros_5xx": erros_servidor,
        "erros_de_conexao": erros_rede,
        "latencia_respostas_200": resumo_latencias(latencias),
        "saude_durante_a_carga": {"consultas": len(latencias_saude) + falhas_saude, "falhas": falhas_saude,
                                  **resumo_latencias(latencias_saude)},
        "saude_ao_final": saude_final,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--cenario", choices=["abuso", "capacidade"], required=True)
    parser.add_argument("--total", type=int, default=None)
    parser.add_argument("--concorrencia", type=int, default=None)
    parser.add_argument("--permitir-remoto", action="store_true", help="só para uma cópia do próprio time")
    args = parser.parse_args()

    if urlparse(args.url).hostname not in LOCAIS and not args.permitir_remoto:
        print("Recusado: só testo a cópia local. Use --permitir-remoto apenas na cópia do próprio time.", file=sys.stderr)
        return 2
    total = args.total or (2000 if args.cenario == "abuso" else 1000)
    concorrencia = args.concorrencia or (100 if args.cenario == "abuso" else 20)
    print(json.dumps(asyncio.run(cenario(args.url, args.cenario, total, concorrencia)), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
