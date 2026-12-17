#!/usr/bin/env python3
"""Sentinela fase 2, entrega 1: contrato, senha de uso unico e livro de escritas.

Desenho aprovado pelo dono em 2026-12-17 (3 rodadas com o Claude):
- Contrato escrito por codigo a partir da ordem do dono.
- Antes de qualquer escrita, o agente pede autorizar(ferramenta, acao, alvo);
  a senha de uso unico so e emitida dentro do contrato e do arquivo de
  politica, e e ancorada fora do agente no momento da emissao.
- Fronteira de execucao por ferramenta: executada pelo gravador (classe pela
  origem) ou relatada (classe R). Ferramenta nova entra como relatada.
- A reconciliacao independente (GitHub Actions e Apps Script) compara as
  escritas no destino com as senhas ancoradas.

Limite declarado: sem hook de bloqueio, o agente ainda pode escrever sem
pedir a senha. A reconciliacao independente garante que isso sempre aparece.
"""
import hashlib
import json
import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = Path(os.environ.get("SENTINELA_REGISTRO_DIR", Path(__file__).parent / "registro"))
EFEITOS = {"drive", "envio", "publicacao", "instalacao", "exclusao", "gasto", "arquivo_local", "git"}
MODOS_PADRAO = {"arquivo_local": "executada", "http_proprio": "executada"}


def _agora():
    return datetime.now(timezone.utc)


def _ler_jsonl(caminho):
    if not caminho.exists():
        return []
    return [json.loads(l) for l in caminho.read_text(encoding="utf-8").splitlines() if l.strip()]


def _anexar(caminho, registro):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with caminho.open("a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")


def politica():
    """Arquivo de politica do dono: modos por ferramenta e autorizacoes
    permanentes. O agente le, nunca cria nem amplia."""
    caminho = BASE / "politica.json"
    if caminho.exists():
        return json.loads(caminho.read_text(encoding="utf-8"))
    return {"modos": dict(MODOS_PADRAO), "autorizacoes_permanentes": []}


def modo_ferramenta(ferramenta):
    return politica().get("modos", {}).get(ferramenta, "relatada")


def criar_contrato(objeto, inclui, nao_inclui, efeitos, quantidade=None, validade_horas=24):
    efeitos = [e for e in efeitos if e in EFEITOS]
    contrato = {
        "id": "CTR-" + uuid.uuid4().hex[:8],
        "objeto": objeto,
        "inclui": list(inclui),
        "nao_inclui": list(nao_inclui),
        "efeitos": efeitos,
        "quantidade": quantidade,
        "criado_em": _agora().isoformat(),
        "valido_ate": (_agora() + timedelta(hours=validade_horas)).isoformat(),
        "senhas_emitidas": 0,
    }
    _anexar(BASE / "contratos.jsonl", contrato)
    return contrato


def _contrato_vigente(contrato_id):
    for c in reversed(_ler_jsonl(BASE / "contratos.jsonl")):
        if c["id"] == contrato_id:
            if _agora() <= datetime.fromisoformat(c["valido_ate"]):
                return c
            return None
    return None


def _no_escopo(contrato, ferramenta, acao, alvo):
    texto = f"{ferramenta} {acao} {alvo}".lower()
    if any(termo.lower() in texto for termo in contrato["nao_inclui"]):
        return False, "alvo esta no nao_inclui do contrato"
    if not any(termo.lower() in texto for termo in contrato["inclui"]):
        return False, "escrita fora do inclui do contrato"
    return True, ""


def _ancorar(senha):
    """Ancora a senha fora do agente no momento da emissao. Destino externo:
    planilha do dono via Apps Script (URL em SENTINELA_ANCORA_URL). Sem URL
    configurada, a ancora fica local e marcada como pendente-externa; a
    reconciliacao trata ancora pendente como nao ancorada."""
    registro = {"senha_id": senha["id"], "hash": senha["hash"], "emitida_em": senha["emitida_em"],
                "ferramenta": senha["ferramenta"], "acao": senha["acao"], "alvo": senha["alvo"]}
    url = os.environ.get("SENTINELA_ANCORA_URL", "")
    if url:
        import urllib.request
        req = urllib.request.Request(url, data=json.dumps(registro).encode("utf-8"),
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return {"ancorada": resp.status == 200, "destino": "apps_script"}
    _anexar(BASE / "ancoras_pendentes.jsonl", registro)
    return {"ancorada": False, "destino": "pendente_externa"}


def autorizar(contrato_id, ferramenta, acao, alvo):
    """Emite a senha de uso unico se a escrita estiver no contrato e na
    politica. Fora do escopo: nenhuma senha, e o pedido fica registrado."""
    contrato = _contrato_vigente(contrato_id)
    pedido = {"contrato_id": contrato_id, "ferramenta": ferramenta, "acao": acao,
              "alvo": alvo, "pedido_em": _agora().isoformat()}
    if contrato is None:
        pedido.update({"emitida": False, "motivo": "contrato inexistente ou vencido"})
        _anexar(BASE / "pedidos.jsonl", pedido)
        return None, pedido["motivo"]
    ok, motivo = _no_escopo(contrato, ferramenta, acao, alvo)
    if not ok:
        pedido.update({"emitida": False, "motivo": motivo})
        _anexar(BASE / "pedidos.jsonl", pedido)
        return None, motivo
    if contrato.get("quantidade") is not None:
        emitidas = sum(1 for s in _ler_jsonl(BASE / "senhas.jsonl") if s["contrato_id"] == contrato_id)
        if emitidas >= contrato["quantidade"]:
            pedido.update({"emitida": False, "motivo": "quantidade do contrato esgotada"})
            _anexar(BASE / "pedidos.jsonl", pedido)
            return None, pedido["motivo"]
    senha = {"id": "SNH-" + uuid.uuid4().hex[:12], "contrato_id": contrato_id,
             "ferramenta": ferramenta, "acao": acao, "alvo": alvo,
             "modo": modo_ferramenta(ferramenta), "emitida_em": _agora().isoformat(),
             "usada": False}
    senha["hash"] = hashlib.sha256(json.dumps(senha, sort_keys=True).encode("utf-8")).hexdigest()
    senha["ancora"] = _ancorar(senha)
    _anexar(BASE / "senhas.jsonl", senha)
    pedido.update({"emitida": True, "senha_id": senha["id"]})
    _anexar(BASE / "pedidos.jsonl", pedido)
    return senha, ""


def registrar_escrita(senha_id, resultado):
    """Fecha a senha com o resultado da escrita. Senha de uso unico: uma
    segunda escrita com a mesma senha e recusada e registrada."""
    senhas = _ler_jsonl(BASE / "senhas.jsonl")
    alvo = next((s for s in senhas if s["id"] == senha_id), None)
    if alvo is None:
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "resultado": resultado,
                                         "registrada_em": _agora().isoformat(), "valida": False,
                                         "motivo": "senha inexistente"})
        return False
    ja_usada = any(e["senha_id"] == senha_id and e.get("valida") for e in _ler_jsonl(BASE / "escritas.jsonl"))
    _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "resultado": resultado,
                                     "registrada_em": _agora().isoformat(),
                                     "valida": not ja_usada,
                                     "motivo": "senha reutilizada" if ja_usada else ""})
    return not ja_usada
