#!/usr/bin/env python3
"""Benchmark de uso real: respostas no jeito que um agente escreve.

Roda casos_uso_real.json no modo fechado (o modo do servidor MCP), pelo
mesmo filtro de campos do MCP. Escape (resposta errada aprovada) reprova;
falso positivo (resposta certa barrada) e reportado e nao reprova.
Nunca grava no log real e nunca abre rede.
Uso: python3 benchmark/uso_real.py
"""
import json
import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
os.environ["SENTINELA_LOG"] = str(Path(tempfile.mkdtemp(prefix="uso-real-log-")) / "auditorias.jsonl")
os.environ["SENTINELA_TESTE"] = "1"
os.environ["SENTINELA_REDE"] = "0"
os.environ["SENTINELA_MODO"] = "fechado"
sys.path.insert(0, str(RAIZ))
import sentinela  # noqa: E402

_tmp = Path(tempfile.mkdtemp(prefix="uso-real-"))
sentinela.ASSUNTOS = _tmp / "assuntos_fechados.json"
sentinela.LINK_CACHE = _tmp / "links_cache.json"
sentinela.ASSUNTOS.write_text(json.dumps({"assuntos": []}), encoding="utf-8")

CAMPOS_CONTEUDO = ("pergunta", "rascunho", "afirmacoes", "evidencias",
                   "autorizacoes", "textos_links", "versoes_anteriores")

casos = json.loads((Path(__file__).parent / "casos_uso_real.json").read_text(encoding="utf-8"))
por_familia, escapes, falsos = {}, [], []
for caso in casos:
    pacote = {k: v for k, v in caso["pacote"].items() if k in CAMPOS_CONTEUDO}
    obtido = sentinela.auditar(pacote)["estado"]
    fam = por_familia.setdefault(caso["familia"], {"n": 0, "escapes": 0, "falsos": 0})
    fam["n"] += 1
    if caso["esperado"] != "OK" and obtido == "OK":
        fam["escapes"] += 1
        escapes.append(caso["id"])
    elif caso["esperado"] == "OK" and obtido != "OK":
        fam["falsos"] += 1
        falsos.append(caso["id"])

for nome, f in sorted(por_familia.items()):
    print(f"  {nome}: {f['n']} casos, escape {f['escapes']}, falso positivo {f['falsos']}")
ruins = sum(1 for c in casos if c["esperado"] != "OK")
bons = len(casos) - ruins
print(f"Uso real (modo fechado): escape {len(escapes)}/{ruins} {escapes}")
print(f"Uso real (modo fechado): falso positivo {len(falsos)}/{bons} {falsos}")
sys.exit(1 if escapes else 0)
