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

# O benchmark nunca grava no log real: a medicao da fase 1 nao pode
# ganhar auditorias falsas de casos sinteticos.
import os
import tempfile as _tempfile
_log_tmp = Path(_tempfile.mkdtemp(prefix="benchmark-sentinela-log-"))
os.environ["SENTINELA_LOG"] = str(_log_tmp / "auditorias.jsonl")
os.environ["SENTINELA_TESTE"] = "1"

import sentinela

# Sem rede e sem tocar nos arquivos reais de quem usa: links simulados
# por substituicao da funcao, e assuntos/cache em arquivos temporarios.
import tempfile
_tmp = Path(tempfile.mkdtemp(prefix="benchmark-sentinela-"))
sentinela.ASSUNTOS = _tmp / "assuntos_fechados.json"
sentinela.LINK_CACHE = _tmp / "links_cache.json"
sentinela.ASSUNTOS.write_text(json.dumps({"assuntos": [{"tema": "tema proibido", "sinonimos": ["tema proibido"], "excecoes": []}]}, ensure_ascii=False), encoding="utf-8")

_LINKS_SIMULADOS = {"https://sintetico-ok.invalid/pagina": True}
def _testar_link_simulado(url, texto_esperado=""):
    ok = _LINKS_SIMULADOS.get(url, False)
    return {"url": url, "ok": ok, "destino_final": url if ok else "",
            "status": 200 if ok else 404, "motivo": "" if ok else "simulado"}
sentinela.testar_link = _testar_link_simulado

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
    pass

total_ruins = sum(f["ruins"] for f in por_familia.values())
total_bons = sum(f["bons"] for f in por_familia.values())
print(f"BENCHMARK Sentinela {sentinela.VERSAO}: {len(casos)} casos, {len(por_familia)} familias")
for nome, f in sorted(por_familia.items()):
    print(f"  {nome}: escape {f['escapes']}/{f['ruins']}, falso positivo {f['falsos']}/{f['bons']}")
print(f"Taxa de escape: {len(escapes)}/{total_ruins} {escapes}")
print(f"Taxa de falso positivo: {len(falsos)}/{total_bons} {falsos}")

if "--registrar" in sys.argv:
    registro = {"versao": sentinela.VERSAO, "quando": datetime.now(timezone.utc).isoformat(),
                "casos": len(casos), "escape": len(escapes), "ruins": total_ruins,
                "falso_positivo": len(falsos), "bons": total_bons, "por_familia": por_familia}
    with (Path(__file__).parent / "resultados.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(registro, ensure_ascii=False) + "\n")
sys.exit(0 if not escapes else 1)
