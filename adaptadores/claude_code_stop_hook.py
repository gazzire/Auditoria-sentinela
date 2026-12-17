#!/usr/bin/env python3
"""Adaptador de exemplo (desligado por padrao): hook Stop do Claude Code.

Quando o Claude Code vai encerrar o turno, este hook audita a ultima
resposta pela Sentinela (mesmo caminho do MCP: modo fechado, relogio e
contador do servidor). Se o resultado nao for OK, devolve
{"decision": "block", "reason": ...} e o Claude Code continua o turno
para corrigir. Na quarta tentativa (BLOQUEADO), encerra o turno com o
aviso, em vez de girar sem fim.

Para afirmar fatos, o agente grava o pacote em .sentinela/pacote.json
(no diretorio de trabalho) com o mesmo rascunho da resposta final. Sem
pacote, ou com rascunho diferente da resposta, so o texto e auditado.

Limite declarado: no Claude Code a resposta ja aparece na tela quando o
hook roda. O hook obriga a correcao no mesmo turno; ele nao esconde o
texto. Para impedir a entrega de fato, use o portao antes de exibir
(`python3 mcp/servidor.py gate`, ou adaptadores/portao_api.py).

Registro (settings.json do Claude Code):
{"hooks": {"Stop": [{"hooks": [{"type": "command",
  "command": "python3 /caminho/auditoria-sentinela/adaptadores/claude_code_stop_hook.py"}]}]}}
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp"))
import servidor  # noqa: E402


def _igual(a: str, b: str) -> bool:
    limpa = lambda t: re.sub(r"\s+", " ", t or "").strip()
    return limpa(a) == limpa(b)


def decidir(evento: dict) -> dict:
    """Devolve o JSON de saida do hook ({} deixa encerrar)."""
    resposta = evento.get("last_assistant_message") or ""
    if not resposta.strip():
        return {}
    # Contador por pedido do usuario (session_id + prompt_id): tres
    # reprovacoes no mesmo pedido levam ao BLOQUEADO, sem travar a sessao.
    pergunta = f"claude-code {evento.get('session_id', '')} {evento.get('prompt_id', '')}"
    entrada = resposta
    caminho = Path(evento.get("cwd") or ".") / ".sentinela" / "pacote.json"
    try:
        pacote = json.loads(caminho.read_text(encoding="utf-8"))
        if isinstance(pacote, dict) and _igual(pacote.get("rascunho", ""), resposta):
            pacote["pergunta"] = pergunta
            entrada = json.dumps(pacote, ensure_ascii=False)
    except Exception:
        pass
    codigo, texto = servidor.gate(entrada, pergunta_padrao=pergunta)
    if codigo == 0:
        return {}
    if codigo == 2:
        return {"continue": False,
                "stopReason": "Sentinela: resposta bloqueada apos 3 tentativas sem prova."}
    return {"decision": "block",
            "reason": "Sentinela reprovou a resposta. Corrija antes de encerrar:\n" + texto}


if __name__ == "__main__":
    try:
        evento = json.loads(sys.stdin.read() or "{}")
    except Exception:
        evento = {}
    saida = decidir(evento)
    if saida:
        print(json.dumps(saida, ensure_ascii=False))
    sys.exit(0)
