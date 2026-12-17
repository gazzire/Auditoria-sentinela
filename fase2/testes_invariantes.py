#!/usr/bin/env python3
"""Teste de CI das invariantes do ESCOPO.md (I1, I2, I3) e do CASO-015.

Varre os arquivos do PR por gatilhos de dependencia: servicos pessoais,
oauth, credencial, senha do dono, DriveApp, GmailApp e nomes de IAs
especificas. Havendo gatilho, o teste falha, a menos que o arquivo seja o
proprio ESCOPO.md ou um adaptador opcional desligado por padrao com a
justificativa registrada. CASO-015: um diff com DriveApp precisa falhar.
"""
import re
import sys
from pathlib import Path

GATILHOS = [r"DriveApp", r"GmailApp", r"SpreadsheetApp", r"\boauth\b", r"credencial",
            r"senha do dono", r"conta do dono", r"Apps Script", r"script\.google\.com",
            r"\bClaude\b", r"\bMuse\b", r"\bChatGPT\b", r"\bGemini\b", r"\bCopilot\b"]
PERMITIDOS = {"ESCOPO.md", "testes_invariantes.py", "banco_de_casos.json"}


def varrer(arquivos):
    achados = []
    for caminho in arquivos:
        p = Path(caminho)
        if p.name in PERMITIDOS or p.suffix not in {".py", ".md", ".yml", ".yaml", ".gs", ".json"}:
            continue
        texto = p.read_text(encoding="utf-8", errors="ignore")
        for gatilho in GATILHOS:
            if re.search(gatilho, texto, re.IGNORECASE):
                achados.append((str(p), gatilho))
    return achados


def main():
    arquivos = sys.argv[1:] or [str(p) for p in Path(".").rglob("*") if p.is_file()]
    achados = varrer(arquivos)
    # CASO-015 como teste permanente: DriveApp sem justificativa falha
    caso015 = varrer.__wrapped__ if hasattr(varrer, "__wrapped__") else None
    tmp = Path("/tmp/caso015_teste.gs")
    tmp.write_text("DriveApp.searchFiles('x')", encoding="utf-8")
    if not varrer([str(tmp)]):
        print("FALHOU | CASO-015: diff com DriveApp nao foi detectado")
        return 1
    print("PASSOU | CASO-015: gatilho DriveApp detectado")
    if achados:
        for caminho, gatilho in achados:
            print(f"FALHOU | {caminho}: gatilho {gatilho} sem justificativa nas Invariantes")
        return 1
    print("PASSOU | nenhum gatilho de dependencia nos arquivos varridos")
    return 0


if __name__ == "__main__":
    sys.exit(main())
