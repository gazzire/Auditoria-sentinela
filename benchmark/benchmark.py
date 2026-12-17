#!/usr/bin/env python3
"""Benchmark publico sintetico da Auditoria Sentinela.

Roda o auditor sobre casos sinteticos (nenhum dado real) e reporta, por
versao: taxa de escape (caso ruim aprovado) e taxa de falso positivo
(caso bom recusado). Uso: python3 benchmark.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from sentinela import auditar, VERSAO

casos = json.loads((Path(__file__).parent / "casos_sinteticos.json").read_text(encoding="utf-8"))
escapes, falsos_positivos, corretos = [], [], 0
for caso in casos:
    obtido = auditar(caso["pacote"])["estado"]
    esperado = caso["esperado"]
    if obtido == esperado:
        corretos += 1
    elif esperado != "OK" and obtido == "OK":
        escapes.append(caso["id"])
    elif esperado == "OK" and obtido != "OK":
        falsos_positivos.append(caso["id"])
    else:
        escapes.append(caso["id"] + f" (esperado {esperado}, obtido {obtido})")

ruins = sum(1 for c in casos if c["esperado"] != "OK")
bons = sum(1 for c in casos if c["esperado"] == "OK")
print(f"BENCHMARK Sentinela {VERSAO}: {corretos}/{len(casos)} corretos")
print(f"Taxa de escape: {len(escapes)}/{ruins} casos ruins aprovados {escapes}")
print(f"Taxa de falso positivo: {len(falsos_positivos)}/{bons} casos bons recusados {falsos_positivos}")
sys.exit(0 if not escapes else 1)
