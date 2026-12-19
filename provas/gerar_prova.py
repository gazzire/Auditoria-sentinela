#!/usr/bin/env python3
"""Gera a prova semanal do projeto: roda as suites e os benchmarks
contra o codigo do main e escreve o resultado datado em Markdown.

Uso: python3 provas/gerar_prova.py [commit]

Sai com codigo 0 somente se tudo passar. Se algo falhar, a prova
diz FALHOU e o codigo de saida e 1: a prova nunca declara sucesso
sem execucao.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
BRASILIA = timezone(timedelta(hours=-3))


def rodar(comando):
    ambiente = dict(os.environ)
    ambiente.pop("SENTINELA_MODO", None)
    ambiente.pop("SENTINELA_LOG", None)
    ambiente.pop("SENTINELA_TESTE", None)
    r = subprocess.run(comando, cwd=RAIZ, capture_output=True, text=True,
                       env=ambiente)
    return r.returncode, (r.stdout or "") + (r.stderr or "")


def extrair(padrao, texto):
    m = re.search(padrao, texto)
    return m.group(1) if m else "nao encontrado"


def fracao_ok(valor, modo):
    """Toda contagem exige denominador maior que zero: amostra vazia
    nao passa. modo: 'igual' (a == b), 'zero' (a == 0) ou 'medido'
    (so exige denominador maior que zero)."""
    m = re.fullmatch(r"(\d+)/(\d+)", str(valor).strip())
    if not m:
        return False
    a, b = int(m.group(1)), int(m.group(2))
    if b <= 0:
        return False
    if modo == "igual":
        return a == b
    if modo == "zero":
        return a == 0
    return True


def rodar_uso_real():
    """Roda os casos de uso real com o mesmo isolamento do benchmark:
    log temporario, assuntos temporarios e link simulado."""
    tmp = Path(tempfile.mkdtemp(prefix="prova-uso-real-"))
    os.environ["SENTINELA_LOG"] = str(tmp / "auditorias.jsonl")
    os.environ["SENTINELA_TESTE"] = "1"
    os.environ["SENTINELA_MODO"] = "fechado"
    sys.path.insert(0, str(RAIZ))
    import sentinela
    sentinela.ASSUNTOS = tmp / "assuntos_fechados.json"
    sentinela.LINK_CACHE = tmp / "links_cache.json"
    sentinela.ASSUNTOS.write_text(
        json.dumps({"assuntos": [{"tema": "tema proibido",
                                  "sinonimos": ["tema proibido"],
                                  "excecoes": []}]}, ensure_ascii=False),
        encoding="utf-8")
    sentinela.testar_link = lambda url, texto_esperado="": {
        "url": url, "ok": url == "https://sintetico-ok.invalid/pagina",
        "destino_final": url, "status": 200, "motivo": ""}
    casos = json.loads(
        (RAIZ / "benchmark" / "casos_uso_real.json").read_text(encoding="utf-8"))
    escapes = falsos = ruins = bons = 0
    for caso in casos:
        obtido = sentinela.auditar(caso["pacote"])["estado"]
        if caso["esperado"] != "OK":
            ruins += 1
            if obtido == "OK":
                escapes += 1
        else:
            bons += 1
            if obtido != "OK":
                falsos += 1
    return f"{escapes}/{ruins}", f"{falsos}/{bons}"


def gerar():
    commit = sys.argv[1] if len(sys.argv) > 1 else "main"
    agora = datetime.now(timezone.utc)
    data = agora.astimezone(BRASILIA).strftime("%Y-%m-%d")
    hora_br = agora.astimezone(BRASILIA).strftime("%H:%M")

    linhas = []
    tudo_ok = True

    codigo, saida = rodar([sys.executable, "testes_regressao.py"])
    regressao = extrair(r"REGRESSAO: (\d+/\d+)", saida)
    ok = codigo == 0 and fracao_ok(regressao, "igual")
    tudo_ok = tudo_ok and ok
    linhas.append(("Testes de regressao", regressao, ok))

    codigo, saida = rodar([sys.executable, "fase2/testes_fase2.py"])
    fase2 = extrair(r"FASE2: (\d+/\d+)", saida)
    ok = codigo == 0 and fracao_ok(fase2, "igual")
    tudo_ok = tudo_ok and ok
    linhas.append(("Testes da fase 2", fase2, ok))

    codigo, saida = rodar([sys.executable, "benchmark/benchmark.py"])
    escape = extrair(r"Taxa de escape: (\S+)", saida)
    conhecidos = extrair(r"Escapes conhecidos: (\S+)", saida)
    fp = extrair(r"Taxa de falso positivo: (\S+)", saida)
    ok = codigo == 0 and fracao_ok(escape, "zero")
    tudo_ok = tudo_ok and ok
    linhas.append(("Benchmark sintetico, escapes", escape, ok))
    ok = conhecidos == "0"
    tudo_ok = tudo_ok and ok
    linhas.append(("Escapes conhecidos", conhecidos, ok))
    ok = fracao_ok(fp, "medido")
    tudo_ok = tudo_ok and ok
    linhas.append(("Benchmark sintetico, alarmes falsos declarados", fp, ok))

    escape_real, fp_real = rodar_uso_real()
    ok = fracao_ok(escape_real, "zero")
    tudo_ok = tudo_ok and ok
    linhas.append(("Uso real, escapes", escape_real, ok))
    ok = fracao_ok(fp_real, "medido")
    tudo_ok = tudo_ok and ok
    linhas.append(("Uso real, alarmes falsos declarados", fp_real, ok))

    codigo, saida = rodar([sys.executable, "benchmark/gerador_variacoes.py"])
    escape_gen = extrair(r"Gerador \(modo fechado\): \d+ casos \| escape (\S+)", saida)
    ok = codigo == 0 and fracao_ok(escape_gen, "zero")
    tudo_ok = tudo_ok and ok
    linhas.append(("Gerador de variacoes, escapes", escape_gen, ok))

    codigo, saida = rodar([sys.executable, "sentinela.py", "exemplos/pacote_aprovado.json"])
    ok = codigo == 0 and "RESULTADO: OK" in saida
    tudo_ok = tudo_ok and ok
    linhas.append(("Exemplo aprovado aceito", "OK" if ok else "falhou", ok))

    codigo, saida = rodar([sys.executable, "sentinela.py", "exemplos/pacote_reprovado.json"])
    ok = codigo != 0 and "RESULTADO: RETRY" in saida
    tudo_ok = tudo_ok and ok
    linhas.append(("Exemplo reprovado barrado (exige RETRY)", "RETRY" if ok else "falhou", ok))

    veredito = "FUNCIONANDO" if tudo_ok else "FALHOU"
    corpo = [f"# Prova semanal: {veredito}",
             "",
             f"Data: {data}, {hora_br} (horario de Brasilia).",
             f"Codigo provado: commit `{commit}` do main.",
             "",
             "| Verificacao | Resultado |",
             "| --- | --- |"]
    for nome, valor, _ok in linhas:
        corpo.append(f"| {nome} | {valor} |")
    corpo += ["",
              "Prova gerada por execucao automatica no GitHub Actions:",
              "as suites e os benchmarks rodaram contra o codigo do main",
              "nesta data. Se algo falhar, esta pagina diz FALHOU e a",
              "execucao fica vermelha. Nenhum numero aqui e escrito a mao.",
              ""]
    texto = "\n".join(corpo)

    destino = RAIZ / "provas"
    destino.mkdir(exist_ok=True)
    (destino / f"{data}.md").write_text(texto, encoding="utf-8")
    (destino / "ULTIMA.md").write_text(texto, encoding="utf-8")
    print(texto)
    return 0 if tudo_ok else 1


def main():
    commit = sys.argv[1] if len(sys.argv) > 1 else "main"
    try:
        return gerar()
    except Exception as erro:
        agora = datetime.now(timezone.utc).astimezone(BRASILIA)
        data = agora.strftime("%Y-%m-%d")
        hora_br = agora.strftime("%H:%M")
        texto = "\n".join([
            "# Prova semanal: FALHOU",
            "",
            f"Data: {data}, {hora_br} (horario de Brasilia).",
            f"Codigo provado: commit `{commit}` do main.",
            "",
            f"O gerador da prova nao concluiu: {type(erro).__name__}: {erro}",
            "",
            "A prova foi escrita como FALHOU para a pagina nao continuar",
            "mostrando um veredito antigo. A execucao fica vermelha.",
            ""])
        destino = RAIZ / "provas"
        destino.mkdir(exist_ok=True)
        (destino / f"{data}.md").write_text(texto, encoding="utf-8")
        (destino / "ULTIMA.md").write_text(texto, encoding="utf-8")
        print(texto)
        return 1


if __name__ == "__main__":
    sys.exit(main())
