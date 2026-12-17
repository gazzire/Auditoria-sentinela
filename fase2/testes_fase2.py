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


c = registro.criar_contrato("PR fase 2", ["branch fase2-entrega1", "pasta sentinela"],
                            ["main", "exclusao"], ["git", "drive"], quantidade=3,
                            confirmacao_dono="msg-confirmacao-001")
caso("contrato criado com id", c["id"].startswith("CTR-"))
caso("efeito fora da taxonomia descartado", registro.criar_contrato("x", ["a"], [], ["invalido"])["efeitos"] == [])

s, m = registro.autorizar(c["id"], "github", "push", "branch fase2-entrega1")
caso("senha emitida no escopo", s is not None)
caso("ferramenta nova entra relatada", s["modo"] == "relatada")
caso("ancora encadeada local", s["ancora"]["ancorada"] is True)

s2, m2 = registro.autorizar(c["id"], "github", "push", "main")
caso("nao_inclui recusa", s2 is None and "nao_inclui" in m2)
s3, m3 = registro.autorizar(c["id"], "gmail", "envio", "cliente@exemplo.com")
caso("fora do inclui recusa", s3 is None)
s4, m4 = registro.autorizar("CTR-inexistente", "github", "push", "branch fase2")
caso("contrato inexistente recusa", s4 is None)

caso("escrita registrada uma vez", registro.registrar_escrita(s["id"], "commit abc") is True)
caso("senha reutilizada recusada", registro.registrar_escrita(s["id"], "commit def") is False)
caso("senha inexistente recusada", registro.registrar_escrita("SNH-x", "commit") is False)

s5, _ = registro.autorizar(c["id"], "drive", "upload", "pasta sentinela/arquivo.md")
caso("segunda senha dentro da quantidade", s5 is not None)
s6, m6 = registro.autorizar(c["id"], "drive", "upload", "pasta sentinela/outro.md")
caso("terceira senha dentro da quantidade", s6 is not None)
s7, m7 = registro.autorizar(c["id"], "drive", "upload", "pasta sentinela/terceiro.md")
caso("quantidade esgotada recusa", s7 is None and "quantidade" in m7)

cv = registro.criar_contrato("vencido", ["github push"], [], ["git"], validade_horas=-1)
sv, mv = registro.autorizar(cv["id"], "github", "push", "branch x")
caso("contrato vencido recusa", sv is None)

# Defeitos A a D do ataque ao PR #6
csem = registro.criar_contrato("sem confirmacao", ["branch x"], [], ["git"])
ssem, msem = registro.autorizar(csem["id"], "github", "push", "branch x")
caso("B: contrato sem confirmacao do dono recusa", ssem is None and "confirmacao" in msem)

cd = registro.criar_contrato("escopo", ["relatorio"], [], ["arquivo_local"], confirmacao_dono="msg-2")
sd, md = registro.autorizar(cd["id"], "arquivo_local", "escrever", "relatorio_confidencial")
caso("D: substring nao libera alvo parecido", sd is None)
sd2, _ = registro.autorizar(cd["id"], "arquivo_local", "escrever", "relatorio")
caso("D: alvo exato libera", sd2 is not None)

from adaptadores import reconciliar
class AdaptadorFalso:
    nome = "falso"
    def ler_escritas(self, desde):
        return [{"quando": "2026-12-20T10:00:00+00:00", "id": "a1"},
                {"quando": "2026-12-21T10:00:00+00:00", "id": "a2"},
                {"quando": "2026-12-22T10:00:00+00:00", "id": "a3"}]
senhas = [{"emitida_em": "2026-12-01T10:00:00+00:00", "alvo": ""}]
sem = reconciliar([AdaptadorFalso()], senhas, "2026-12-01")
caso("A: senha antiga nao valida escritas futuras", len(sem) == 3)
senhas2 = [{"emitida_em": "2026-12-20T09:00:00+00:00", "alvo": ""}]
sem2 = reconciliar([AdaptadorFalso()], senhas2, "2026-12-01")
caso("A: pareamento 1 para 1", len(sem2) == 2)

caso("cadeia de hashes integra", registro.verificar_cadeia(registro.BASE / "senhas.jsonl"))

print(f"\nFASE2: {sum(resultados)}/{len(resultados)} testes passaram")
sys.exit(0 if all(resultados) else 1)

