#!/usr/bin/env python3
"""Benchmark publico sintetico da Auditoria Sentinela.

Roda o auditor sobre casos sinteticos (nenhum dado real), sem rede: os
resultados de link sao simulados no cache. Reporta, por familia e no
total, taxa de escape (caso ruim aprovado) e de falso positivo (caso
bom recusado), e grava o historico em resultados.jsonl.
Uso: python3 benchmark.py
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import sentinela

# Links simulados: nenhum acesso de rede.
cache = {}
for i in range(1, 4):
    cache[f"https://sintetico{i}.invalid/pagina"] = {"url": f"https://sintetico{i}.invalid/pagina", "ok": False, "destino_final": "", "status": None, "motivo": "simulado: destino nao corresponde", "verificado_em": datetime.now(timezone.utc).isoformat()}
cache["https://sintetico-ok.invalid/pagina"] = {"url": "https://sintetico-ok.invalid/pagina", "ok": True, "destino_final": "https://sintetico-ok.invalid/pagina", "status": 200, "motivo": "", "verificado_em": datetime.now(timezone.utc).isoformat()}
cache["https://sintetico-ok.invalid/outra"] = {"url": "https://sintetico-ok.invalid/outra", "ok": False, "destino_final": "", "status": 404, "motivo": "simulado: 404", "verificado_em": datetime.now(timezone.utc).isoformat()}
(RAIZ / "links_cache.json").write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")

# Assunto fechado sintetico para a familia assunto_fechado.
assuntos_path = RAIZ / "assuntos_fechados.json"
backup = assuntos_path.read_text(encoding="utf-8") if assuntos_path.exists() else None
assuntos_path.write_text(json.dumps({"assuntos": [{"tema": "tema proibido", "sinonimos": ["tema proibido"], "excecoes": []}]}, ensure_ascii=False), encoding="utf-8")

casos = json.loads((Path(__file__).parent / "casos_sinteticos.json").read_text(encoding="utf-8"))
por_familia = {}
escapes, falsos = [], []
try:
    for caso in casos:
        obtido = sentinela.auditar(caso["pacote"])["estado"]
        esperado = caso["esperado"]
        fam = por_familia.setdefault(caso["familia"], {"ruins": 0, "bons": 0, "escapes": 0, "falsos": 0})
        if esperado != "OK":
            fam["ruins"] += 1
            if obtido == "OK":
                fam["escapes"] += 1
                escapes.append(caso["id"])
        else:
            fam["bons"] += 1
            if obtido != "OK":
                fam["falsos"] += 1
                falsos.append(caso["id"])
finally:
    if backup is not None:
        assuntos_path.write_text(backup, encoding="utf-8")

total_ruins = sum(f["ruins"] for f in por_familia.values())
total_bons = sum(f["bons"] for f in por_familia.values())
print(f"BENCHMARK Sentinela {sentinela.VERSAO}: {len(casos)} casos, {len(por_familia)} familias")
for nome, f in sorted(por_familia.items()):
    print(f"  {nome}: escape {f['escapes']}/{f['ruins']}, falso positivo {f['falsos']}/{f['bons']}")
print(f"Taxa de escape: {len(escapes)}/{total_ruins} {escapes}")
print(f"Taxa de falso positivo: {len(falsos)}/{total_bons} {falsos}")

registro = {"versao": sentinela.VERSAO, "quando": datetime.now(timezone.utc).isoformat(),
            "casos": len(casos), "escape": len(escapes), "ruins": total_ruins,
            "falso_positivo": len(falsos), "bons": total_bons, "por_familia": por_familia}
with (Path(__file__).parent / "resultados.jsonl").open("a", encoding="utf-8") as fh:
    fh.write(json.dumps(registro, ensure_ascii=False) + "\n")
sys.exit(0 if not escapes else 1)
