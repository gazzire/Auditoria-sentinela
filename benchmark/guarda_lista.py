#!/usr/bin/env python3
"""Guarda da lista de escapes conhecidos.

Se o PR muda benchmark/escapes_conhecidos.json, ele so pode tocar:
1. benchmark/escapes_conhecidos.json
2. benchmark/casos_sinteticos.json acrescentando ids novos, sem
   alterar nem remover id existente
3. README.md

Qualquer outro arquivo no mesmo diff reprova. Uso:
  python3 guarda_lista.py <arquivos_alterados> <casos_base> <casos_pr>
"""
import json
import sys
from pathlib import Path

LISTA = "benchmark/escapes_conhecidos.json"
CASOS = "benchmark/casos_sinteticos.json"
PERMITIDOS = {LISTA, CASOS, "README.md"}


def conferir(arquivos, casos_base, casos_pr):
    """Devolve a lista de violacoes (vazia quando o diff e valido)."""
    violacoes = []
    if LISTA not in arquivos:
        return violacoes
    for arquivo in arquivos:
        if arquivo not in PERMITIDOS:
            violacoes.append(f"arquivo nao permitido junto com a lista: {arquivo}")
    if CASOS in arquivos:
        base = {c["id"]: c for c in casos_base}
        pr = {c["id"]: c for c in casos_pr}
        for cid, caso in base.items():
            if cid not in pr:
                violacoes.append(f"caso existente removido: {cid}")
            elif pr[cid] != caso:
                violacoes.append(f"caso existente alterado: {cid}")
    return violacoes


def main(argv):
    arquivos = [linha.strip() for linha in Path(argv[1]).read_text(encoding="utf-8").splitlines() if linha.strip()]
    casos_base = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
    casos_pr = json.loads(Path(argv[3]).read_text(encoding="utf-8"))
    violacoes = conferir(arquivos, casos_base, casos_pr)
    for violacao in violacoes:
        print(f"REPROVADO: {violacao}")
    if violacoes:
        return 1
    print("Guarda da lista: diff valido")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
