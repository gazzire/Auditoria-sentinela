#!/usr/bin/env python3
"""Testes da fase 2, entrega 1: contrato, senha e livro de escritas."""
import os
import sys
import tempfile

os.environ["SENTINELA_REGISTRO_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import registro

resultados = []


def caso(nome, condicao):
    resultados.append(condicao)
    print(f"{'PASSOU' if condicao else 'FALHOU'} | {nome}")


c = registro.criar_contrato("PR fase 2", ["github push branch fase2", "drive upload pasta sentinela"],
                            ["main", "exclusao"], ["git", "drive"], quantidade=2)
caso("contrato criado com id", c["id"].startswith("CTR-"))
caso("efeito fora da taxonomia descartado", registro.criar_contrato("x", ["a"], [], ["invalido"])["efeitos"] == [])

s, m = registro.autorizar(c["id"], "github", "push", "branch fase2-entrega1")
caso("senha emitida no escopo", s is not None)
caso("ferramenta nova entra relatada", s["modo"] == "relatada")
caso("ancora pendente sem URL externa", s["ancora"]["ancorada"] is False)

s2, m2 = registro.autorizar(c["id"], "github", "push", "main")
caso("nao_inclui recusa", s2 is None and "nao_inclui" in m2)
s3, m3 = registro.autorizar(c["id"], "gmail", "envio", "cliente@exemplo.com")
caso("fora do inclui recusa", s3 is None)
s4, m4 = registro.autorizar("CTR-inexistente", "github", "push", "branch fase2")
caso("contrato inexistente recusa", s4 is None)

caso("escrita registrada uma vez", registro.registrar_escrita(s["id"], "commit abc") is True)
caso("senha reutilizada recusada", registro.registrar_escrita(s["id"], "commit def") is False)
caso("senha inexistente recusada", registro.registrar_escrita("SNH-x", "commit") is False)

s5, _ = registro.autorizar(c["id"], "drive", "upload", "pasta sentinela arquivo.md")
caso("segunda senha dentro da quantidade", s5 is not None)
s6, m6 = registro.autorizar(c["id"], "drive", "upload", "pasta sentinela outro.md")
caso("quantidade esgotada recusa", s6 is None and "quantidade" in m6)

cv = registro.criar_contrato("vencido", ["github push"], [], ["git"], validade_horas=-1)
sv, mv = registro.autorizar(cv["id"], "github", "push", "branch x")
caso("contrato vencido recusa", sv is None)

print(f"\nFASE2: {sum(resultados)}/{len(resultados)} testes passaram")
sys.exit(0 if all(resultados) else 1)
