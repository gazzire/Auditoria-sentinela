"""Adaptador de exemplo (desligado por padrao): portao antes da entrega.

Para quem monta o proprio agente por API: chame entregar() com o pacote
antes de mostrar a resposta ao usuario. So devolve o texto com OK; em
qualquer outro caso levanta RespostaBloqueada, e a resposta nao sai.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp"))
import servidor  # noqa: E402


class RespostaBloqueada(Exception):
    def __init__(self, codigo: int, auditoria: str):
        super().__init__(auditoria)
        self.codigo = codigo
        self.auditoria = auditoria


def entregar(pacote: dict) -> str:
    codigo, texto = servidor.gate(json.dumps(pacote, ensure_ascii=False))
    if codigo != 0:
        raise RespostaBloqueada(codigo, texto)
    return pacote["rascunho"]
