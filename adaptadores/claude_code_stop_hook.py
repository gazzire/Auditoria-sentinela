#!/usr/bin/env python3
"""Adaptador de exemplo (desligado por padrao): hook Stop do Claude Code.

Quando o Claude Code vai encerrar o turno, este hook audita a ultima
resposta pela Sentinela (mesmo caminho do MCP: modo fechado, relogio e
contador do servidor). Se o resultado nao for OK, devolve
{"decision": "block", "reason": ...} e o Claude Code continua o turno
para corrigir. No BLOQUEADO (terceira tentativa reprovada), encerra o turno com o
aviso, em vez de girar sem fim.

Para afirmar fatos, o agente grava o pacote em .sentinela/pacote.json
(no diretorio de trabalho) com o mesmo rascunho da resposta final. Sem
pacote, ou com rascunho diferente da resposta, so o texto e auditado.

Depois de registrar, confira com: python3 claude_code_stop_hook.py --autoteste

Limites declarados: (1) no Claude Code a resposta ja aparece na tela quando o
hook roda. (2) Sem o livro da fase 2 em .sentinela/escritas.jsonl, o trecho
da evidencia no pacote e declarado pelo agente (limite da 2.x); com o livro,
o frescor e o trecho sao conferidos na leitura gravada.
Limite (1): O hook obriga a correcao no mesmo turno; ele nao esconde o
texto. Para impedir a entrega de fato, use o portao antes de exibir
(`python3 mcp/servidor.py gate`, ou adaptadores/portao_api.py).

Registro (settings.json do Claude Code):
{"hooks": {"Stop": [{"hooks": [{"type": "command",
  "command": "python3 /caminho/auditoria-sentinela/adaptadores/claude_code_stop_hook.py"}]}]}}
"""
import json
import os
import re
import sys
from pathlib import Path

# Hook quebrado nunca e passe livre: se a Sentinela nao carregar, o turno
# continua bloqueado com aviso (no Claude Code, erro de hook nao bloqueia
# sozinho; por isso o erro vira decisao explicita).
try:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mcp"))
    import servidor  # noqa: E402
    _ERRO_CARGA = ""
except Exception as _exc:  # pragma: no cover - caminho de falha
    servidor = None
    _ERRO_CARGA = type(_exc).__name__


def _igual(a: str, b: str) -> bool:
    limpa = lambda t: re.sub(r"\s+", " ", t or "").strip()
    return limpa(a) == limpa(b)


def _bloqueio_por_erro(evento: dict, motivo: str) -> dict:
    """Falha fechada sem girar sem fim: na primeira vez pede ao Claude para
    verificar; se o hook ja estiver em continuacao, encerra com aviso."""
    if evento.get("stop_hook_active"):
        return {"continue": False, "stopReason": f"Sentinela nao conseguiu auditar ({motivo})."}
    return {"decision": "block",
            "reason": f"Sentinela nao conseguiu auditar a resposta ({motivo}). Nao trate como verificada."}


def decidir(evento: dict) -> dict:
    """Devolve o JSON de saida do hook ({} deixa encerrar)."""
    if servidor is None:
        return _bloqueio_por_erro(evento, f"falha ao carregar: {_ERRO_CARGA}")
    if "last_assistant_message" not in evento:
        return _bloqueio_por_erro(evento, "evento sem last_assistant_message")
    resposta = evento.get("last_assistant_message") or ""
    if not resposta.strip():
        return {}
    # Livro por padrao: se o projeto tem o livro da fase 2 em .sentinela/,
    # ele vale (frescor e trecho conferidos na saida gravada), em vez do
    # pacote declarado sem prova de origem.
    livro = Path(evento.get("cwd") or ".") / ".sentinela" / "escritas.jsonl"
    if not os.environ.get("SENTINELA_LIVRO") and livro.is_file():
        os.environ["SENTINELA_LIVRO"] = str(livro)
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
    try:
        codigo, texto = servidor.gate(entrada, pergunta_padrao=pergunta)
    except Exception as exc:
        return _bloqueio_por_erro(evento, f"erro interno: {type(exc).__name__}")
    if codigo == 0:
        return {}
    if codigo == 2:
        return {"continue": False,
                "stopReason": "Sentinela: resposta bloqueada apos 3 tentativas sem prova."}
    return {"decision": "block",
            "reason": "Sentinela reprovou a resposta. Corrija antes de encerrar:\n" + texto}


def autoteste() -> int:
    """Confere a instalacao: uma acao sem prova tem que ser bloqueada e
    uma pergunta tem que passar. Use depois de registrar o hook."""
    import tempfile
    import uuid
    # Sessao nova a cada execucao: o contador de tentativas e por pedido, e
    # uma sessao fixa chegaria ao BLOQUEADO depois de 3 autotestes.
    sessao = "autoteste-" + uuid.uuid4().hex
    barrou = decidir({"last_assistant_message": "Fundi o PR.", "session_id": sessao,
                      "prompt_id": "1", "cwd": tempfile.mkdtemp()}).get("decision") == "block"
    passou = decidir({"last_assistant_message": "Quer que eu continue?", "session_id": sessao,
                      "prompt_id": "2", "cwd": tempfile.mkdtemp()}) == {}
    print("AUTOTESTE:", "OK" if barrou and passou else "FALHOU")
    return 0 if barrou and passou else 1


if __name__ == "__main__":
    if "--autoteste" in sys.argv:
        sys.exit(autoteste())
    try:
        evento = json.loads(sys.stdin.read() or "{}")
    except Exception:
        evento = {"_ilegivel": True}
    saida = decidir(evento)
    if saida:
        print(json.dumps(saida, ensure_ascii=False))
    sys.exit(0)
