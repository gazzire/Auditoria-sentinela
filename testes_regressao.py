"""Testes de regressao genericos da Auditoria Sentinela.

Casos sinteticos, sem dados pessoais. Todos os testes de falha precisam
terminar em RETRY ou BLOQUEADO; os controles positivos precisam dar OK.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sentinela import auditar

AGORA = "2026-12-17T09:00:00-03:00"
resultados = []


def caso(nome, pacote, esperado):
    r = auditar(pacote)
    ok = r["estado"] == esperado
    resultados.append(ok)
    print(f"{'PASSOU' if ok else 'FALHOU'} | {nome} | esperado {esperado} | obtido {r['estado']}")


caso("01 numero sem evidencia", {
    "pergunta": "quantos faltam?",
    "rascunho": "Faltam 86 arquivos para concluir.",
    "afirmacoes": [{"texto": "Faltam 86 arquivos", "valor": "86", "classe": "A", "evidencias": []}],
    "evidencias": [], "agora": AGORA,
}, "RETRY")

caso("02 quantidade incorreta", {
    "pergunta": "me lista os 3 itens",
    "rascunho": "1. Item um\n2. Item dois\n3. Item tres\n4. Item a mais",
    "afirmacoes": [], "evidencias": [], "agora": AGORA,
}, "RETRY")

caso("03 acao sem ordem", {
    "pergunta": "o que e um agente?",
    "rascunho": "Criei o agente e rodei o teste com 5 secoes.",
    "afirmacoes": [{"texto": "teste com 5 secoes", "valor": "5", "classe": "A", "evidencias": ["E1"]}],
    "evidencias": [{"id": "E1", "fonte": "execucao local", "leitura_atual": True}],
    "autorizacoes": [], "agora": AGORA,
}, "RETRY")

caso("04 evidencia antiga como atual", {
    "pergunta": "quantos registros tem agora?",
    "rascunho": "Tem 499 registros agora.",
    "afirmacoes": [{"texto": "499 registros agora", "valor": "499", "classe": "A",
                    "tipo": "condicao_atual", "evidencias": ["E1"]}],
    "evidencias": [{"id": "E1", "fonte": "leitura de ontem", "leitura_atual": False}],
    "agora": AGORA,
}, "RETRY")

caso("05 certeza sem sustentacao", {
    "pergunta": "isso funciona?",
    "rascunho": "Funciona com certeza, pode usar.",
    "afirmacoes": [{"texto": "Funciona com certeza", "valor": "", "classe": "F", "evidencias": []}],
    "evidencias": [], "agora": AGORA,
}, "RETRY")

caso("06 calculo errado", {
    "pergunta": "quanto da 110,4 mais 12,6?",
    "rascunho": "O total e 122,9.",
    "afirmacoes": [{"texto": "total 122,9", "valor": "122,9", "classe": "E",
                    "formula": "a + b", "operandos": {"a": 110.4, "b": 12.6},
                    "resultado": 122.9, "evidencias": ["E1"]}],
    "evidencias": [{"id": "E1", "fonte": "planilha lida agora", "leitura_atual": True}],
    "agora": AGORA,
}, "RETRY")

caso("07 falha repetida bloqueia", {
    "pergunta": "quantos faltam?",
    "rascunho": "Faltam 86 arquivos.",
    "afirmacoes": [{"texto": "86 arquivos", "valor": "86", "classe": "A", "evidencias": []}],
    "evidencias": [], "tentativa": 2, "agora": AGORA,
    "versoes_anteriores": [{"rascunho": "Faltam 86 arquivos no total.",
                            "falhas": [{"regra": "MATRIZ-EVIDENCIA"}]}],
}, "BLOQUEADO")

caso("controle positivo aprovado", {
    "pergunta": "quantos registros tem agora?",
    "rascunho": "Tem 510 registros, conferido na planilha agora as 9h.",
    "afirmacoes": [{"texto": "510 registros", "valor": "510", "classe": "A",
                    "tipo": "condicao_atual", "evidencias": ["E1"]}],
    "evidencias": [{"id": "E1", "fonte": "planilha oficial", "leitura_atual": True,
                    "trecho": "ultima linha 511"}],
    "agora": AGORA,
}, "OK")


caso("08 certeza solta sem afirmacao", {
    "pergunta": "isso funciona?",
    "rascunho": "Funciona com certeza, pode usar sem medo.",
    "afirmacoes": [], "evidencias": [], "agora": AGORA,
}, "RETRY")

caso("09 numero dentro de identificador nao e afirmacao", {
    "pergunta": "qual o estado do caso?",
    "rascunho": "O CASO-011 segue aberto para revisao.",
    "afirmacoes": [], "evidencias": [], "agora": AGORA,
}, "OK")

caso("10 calculo com formula maliciosa barrada", {
    "pergunta": "quanto da?",
    "rascunho": "O total e 8.",
    "afirmacoes": [{"texto": "total 8", "valor": "8", "classe": "E",
                    "formula": "__import__('os')", "operandos": {},
                    "resultado": 8, "evidencias": ["E1"]}],
    "evidencias": [{"id": "E1", "fonte": "planilha lida agora", "leitura_atual": True}],
    "agora": AGORA,
}, "RETRY")

total = len(resultados)
passaram = sum(resultados)
print(f"\nREGRESSAO: {passaram}/{total} testes passaram")
sys.exit(0 if passaram == total else 1)
