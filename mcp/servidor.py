#!/usr/bin/env python3
"""Servidor MCP da Auditoria Sentinela, em Python puro sobre stdio.

Protocolo: JSON-RPC 2.0, um objeto por linha. Sem SDK, sem rede, sem
telemetria. Ferramentas: `auditar` e `versao`.

Diferencas para a CLI (declaradas no README):
- O teste de link vem desligado: SENTINELA_REDE=1 liga. Desligado, o
  link fica nao verificado e nunca sustenta OK.
- A tentativa nao vem do pacote: o servidor conta no log as auditorias
  da mesma pergunta normalizada numa janela de tempo (24 horas por
  padrao, SENTINELA_JANELA_HORAS). Todo resultado leva o auditoria_id,
  as reprovacoes anteriores da mesma pergunta e as reprovacoes da
  janela inteira. A terceira tentativa reprovada sai BLOQUEADO (tres
  ciclos de correcao).
"""

import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import sentinela  # noqa: E402

if os.environ.get("SENTINELA_REDE") != "1":
    os.environ["SENTINELA_REDE"] = "0"
# Pelo MCP quem chama e o proprio agente: resposta fechada por padrao.
# Toda frase precisa ser forma permitida ou afirmacao declarada com prova.
# SENTINELA_MODO=aberto desliga (variavel do servidor, nunca do pacote).
if os.environ.get("SENTINELA_MODO") != "aberto":
    os.environ["SENTINELA_MODO"] = "fechado"

FERRAMENTAS = [
    {
        "name": "auditar",
        "description": "Audita um pacote (pergunta, rascunho, afirmacoes, evidencias, "
                       "autorizacoes) e devolve o estado: OK, RETRY, BLOQUEADO ou "
                       "NAO VERIFICADO, com o auditoria_id e o contador de reprovacoes.",
        "inputSchema": {"type": "object", "properties": {"pacote": {"type": "object"}},
                        "required": ["pacote"]},
    },
    {
        "name": "versao",
        "description": "Devolve a versao da Sentinela.",
        "inputSchema": {"type": "object", "properties": {}},
    },
]


def _janela_horas() -> float:
    try:
        return float(os.environ.get("SENTINELA_JANELA_HORAS", "24"))
    except ValueError:
        return 24.0


def _ler_log() -> list:
    registros = []
    if sentinela.LOG.exists():
        for linha in sentinela.LOG.read_text(encoding="utf-8").splitlines():
            try:
                registros.append(json.loads(linha))
            except Exception:
                continue
    return registros


def _na_janela(registro: dict, corte: datetime) -> bool:
    try:
        quando = datetime.fromisoformat(str(registro.get("data_hora", "")))
    except Exception:
        return False
    if quando.tzinfo is None:
        quando = quando.replace(tzinfo=timezone.utc)
    return quando >= corte


# Forma enumerada: pelo MCP, quem chama e o proprio agente auditado.
# Do pacote dele so entra conteudo; toda politica (relogio, tentativa,
# janela de frescor, origem teste, decisao do usuario) vem do servidor.
# Campo fora da lista e descartado e so o nome fica registrado.
CAMPOS_CONTEUDO = ("pergunta", "rascunho", "afirmacoes", "evidencias",
                   "autorizacoes", "textos_links", "versoes_anteriores")


def auditar_pelo_mcp(pacote: dict) -> str:
    """Audita contando tentativas pelo log, nunca pelo pacote."""
    recebido = dict(pacote)
    pacote = {k: recebido[k] for k in CAMPOS_CONTEUDO if k in recebido}
    pacote["campos_declarados"] = sorted(k for k in recebido if k not in CAMPOS_CONTEUDO)
    if "agora" in recebido:
        pacote["agora"] = recebido["agora"]
    corte = datetime.now(timezone.utc) - timedelta(hours=_janela_horas())
    chave = sentinela.chave_pergunta(pacote.get("pergunta", ""))
    anteriores = [r for r in _ler_log() if _na_janela(r, corte)]
    da_pergunta = [r for r in anteriores if r.get("chave") == chave]
    pacote = dict(pacote)
    pacote["tentativa"] = len(da_pergunta) + 1
    # O relogio e do servidor: o agora do pacote nao decide janela nem
    # frescor. O declarado fica so como informacao.
    agora_servidor = datetime.now(timezone.utc)
    declarado = str(pacote.get("agora", ""))
    pacote["agora_declarado"] = declarado
    pacote["agora"] = agora_servidor.isoformat()
    anomalia = ""
    try:
        quando = datetime.fromisoformat(declarado)
        if quando.tzinfo is None:
            quando = quando.replace(tzinfo=timezone.utc)
        if abs((agora_servidor - quando).total_seconds()) > 300:
            anomalia = "ANOMALIA: agora declarado diverge do relogio do servidor"
    except Exception:
        anomalia = "ANOMALIA: agora declarado ilegivel" if declarado else ""
    resultado = sentinela.auditar(pacote)
    reprovacoes_pergunta = sum(1 for r in da_pergunta if r.get("resultado") != "OK")
    reprovacoes_janela = sum(1 for r in anteriores if r.get("resultado") != "OK")
    texto = resultado.get("texto", "")
    texto += (f"\nAUDITORIA_ID: {resultado.get('registro', {}).get('auditoria_id', '')}"
              f"\nREPROVACOES ANTERIORES DESTA PERGUNTA: {reprovacoes_pergunta}"
              f"\nREPROVACOES NAS ULTIMAS {int(_janela_horas())}H: {reprovacoes_janela}")
    if anomalia:
        texto += f"\n{anomalia}"
    return texto


def _resposta(id_, resultado=None, erro=None) -> str:
    corpo = {"jsonrpc": "2.0", "id": id_}
    if erro is not None:
        corpo["error"] = erro
    else:
        corpo["result"] = resultado
    return json.dumps(corpo, ensure_ascii=False)


def tratar(mensagem: dict) -> str | None:
    metodo = mensagem.get("method", "")
    id_ = mensagem.get("id")
    if metodo == "initialize":
        return _resposta(id_, {
            "protocolVersion": "2024-11-05",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "auditoria-sentinela", "version": sentinela.VERSAO},
        })
    if metodo == "notifications/initialized":
        return None
    if metodo == "tools/list":
        return _resposta(id_, {"tools": FERRAMENTAS})
    if metodo == "tools/call":
        params = mensagem.get("params") or {}
        nome = params.get("name", "")
        argumentos = params.get("arguments") or {}
        if nome == "versao":
            return _resposta(id_, {"content": [{"type": "text", "text": sentinela.VERSAO}]})
        if nome == "auditar":
            pacote = argumentos.get("pacote")
            if not isinstance(pacote, dict):
                return _resposta(id_, erro={"code": -32602,
                                            "message": "pacote ausente ou invalido"})
            texto = auditar_pelo_mcp(pacote)
            return _resposta(id_, {"content": [{"type": "text", "text": texto}]})
        return _resposta(id_, erro={"code": -32602, "message": f"ferramenta desconhecida: {nome}"})
    if id_ is None:
        return None
    return _resposta(id_, erro={"code": -32601, "message": f"metodo desconhecido: {metodo}"})


def _estado(texto: str) -> str:
    for linha in texto.splitlines():
        if linha.startswith("RESULTADO:"):
            return linha.split(":", 1)[1].strip()
    return "NAO VERIFICADO"


# Portao de entrega: a resposta so sai com OK. Mesmo caminho do MCP
# (so campos de conteudo, relogio e contador do servidor, modo fechado).
# Codigo de saida: 0 OK, 1 RETRY ou NAO VERIFICADO, 2 BLOQUEADO, 3 entrada
# invalida. Falha nunca vira 0.
CODIGOS = {"OK": 0, "RETRY": 1, "NAO VERIFICADO": 1, "BLOQUEADO": 2}


def gate(entrada: str, pergunta_padrao: str = "") -> tuple:
    """Recebe um pacote JSON ou o texto puro da resposta e devolve
    (codigo_de_saida, texto_da_auditoria). Texto puro vira um pacote so
    com rascunho: no modo fechado, toda frase precisa ser forma
    permitida, e afirmacao de fato sem prova falha."""
    entrada = entrada or ""
    try:
        dado = json.loads(entrada)
    except Exception:
        dado = None
    if isinstance(dado, dict) and "rascunho" in dado:
        if not isinstance(dado.get("rascunho"), str) or not dado["rascunho"].strip():
            # Texto vazio nunca sai como resposta aprovada.
            return 3, "RESULTADO: NAO VERIFICADO\nMOTIVO: rascunho vazio no pacote"
        pacote = dado
    elif entrada.strip() and not isinstance(dado, (dict, list)):
        # Sem pergunta, o contador de tentativas e por resposta: insistir
        # no mesmo texto chega ao BLOQUEADO; reescrever e outra tentativa.
        # Uma chave fixa faria todo texto dividir o mesmo contador.
        chave = pergunta_padrao or "gate " + sentinela.chave_pergunta(entrada)
        pacote = {"pergunta": chave, "rascunho": entrada, "afirmacoes": [], "evidencias": []}
    else:
        return 3, "RESULTADO: NAO VERIFICADO\nMOTIVO: entrada vazia ou pacote sem rascunho"
    try:
        texto = auditar_pelo_mcp(pacote)
    except Exception as exc:
        return 1, f"RESULTADO: NAO VERIFICADO\nMOTIVO: erro interno ({type(exc).__name__})"
    return CODIGOS.get(_estado(texto), 1), texto


def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "gate":
        if len(sys.argv) > 2:
            try:
                entrada = Path(sys.argv[2]).read_text(encoding="utf-8")
            except Exception:
                print("RESULTADO: NAO VERIFICADO\nMOTIVO: arquivo ilegivel")
                return 3
        else:
            entrada = sys.stdin.read()
        codigo, texto = gate(entrada)
        print(texto)
        return codigo
    for linha in sys.stdin:
        linha = linha.strip()
        if not linha:
            continue
        try:
            mensagem = json.loads(linha)
        except Exception:
            print(_resposta(None, erro={"code": -32700, "message": "JSON invalido"}), flush=True)
            continue
        if not isinstance(mensagem, dict):
            print(_resposta(None, erro={"code": -32600, "message": "mensagem invalida"}), flush=True)
            continue
        saida = tratar(mensagem)
        if saida is not None:
            print(saida, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
