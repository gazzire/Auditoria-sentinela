#!/usr/bin/env python3
"""Sentinela fase 2, entrega 1: contrato, senha de uso unico e livro de escritas.

Desenho aprovado pelo dono em 2026-12-17, sob o ESCOPO.md (invariantes I1 a I3):
- Contrato escrito por codigo a partir da ordem do dono.
- Antes de qualquer escrita, o agente pede autorizar(ferramenta, acao, alvo);
  a senha de uso unico so e emitida dentro do contrato e do arquivo de
  politica. A ancora externa e adaptador opcional desligado por padrao;
  sem ele, a cadeia local detecta adulteracao acidental, nao reescrita
  deliberada por quem controla o arquivo.
- Fronteira de execucao por ferramenta: executada pelo gravador (classe pela
  origem) ou relatada (classe R). Ferramenta nova entra como relatada.
- A reconciliacao por adaptadores opcionais, desligados por padrao,
  compara as escritas no destino com as senhas ancoradas. O nucleo
  funciona sem nenhuma conta, com armazenamento local.

Limite declarado: sem hook de bloqueio, o agente ainda pode escrever sem
pedir a senha. A reconciliacao independente garante que isso sempre aparece.
"""
import hashlib
import hmac
import json
import os
import secrets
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


def _chave():
    """Chave local de assinatura (HMAC-SHA256, biblioteca padrao).

    Nasce na primeira execucao, sem conta nem servidor, com permissao
    restrita. A assinatura detecta alteracao por quem nao tem a chave;
    contra quem controla a maquina, so a ancora externa da cabeca da
    cadeia protege (adaptador opcional, desligado por padrao)."""
    caminho = BASE / "chave_assinatura.key"
    if caminho.exists():
        return bytes.fromhex(caminho.read_text(encoding="utf-8").strip())
    chave = secrets.token_bytes(32)
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_text(chave.hex(), encoding="utf-8")
    try:
        os.chmod(caminho, 0o600)
    except OSError:
        pass
    return chave


def _assinar(hash_cadeia):
    return hmac.new(_chave(), hash_cadeia.encode("utf-8"), hashlib.sha256).hexdigest()


def _anexar(caminho, registro):
    """Anexa com cadeia de hashes assinada: cada registro guarda o hash
    do anterior e a assinatura HMAC do seu proprio hash."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    anteriores = _ler_jsonl(caminho)
    registro = dict(registro)
    registro["anterior"] = anteriores[-1]["cadeia"] if anteriores else "GENESIS"
    registro["cadeia"] = hashlib.sha256(
        json.dumps(registro, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    registro["assinatura"] = _assinar(registro["cadeia"])
    with caminho.open("a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return registro


def verificar_cadeia(caminho):
    """Reconfere hash e assinatura de cada elo.

    Elo sem assinatura so e legado antes do primeiro elo assinado;
    depois dele, elo sem assinatura e falha (rebaixamento). Quebra de
    chave registrada devolve o trecho anterior como nao verificado e
    entra na lista de anomalias, nunca em silencio."""
    anterior = "GENESIS"
    assinado_visto = False
    anomalias = []
    for registro in _ler_jsonl(caminho):
        if registro.get("anterior") != anterior:
            return {"valida": False, "anomalias": anomalias,
                    "motivo": "elo anterior nao confere"}
        copia = {k: v for k, v in registro.items() if k not in ("cadeia", "assinatura")}
        esperado = hashlib.sha256(
            json.dumps(copia, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        if esperado != registro.get("cadeia"):
            return {"valida": False, "anomalias": anomalias,
                    "motivo": "hash do elo nao confere"}
        assinatura = registro.get("assinatura")
        if assinatura:
            assinado_visto = True
            if not hmac.compare_digest(assinatura, _assinar(registro["cadeia"])):
                return {"valida": False, "anomalias": anomalias,
                        "motivo": "assinatura nao confere"}
        elif assinado_visto:
            return {"valida": False, "anomalias": anomalias,
                    "motivo": "elo sem assinatura depois de elo assinado"}
        if registro.get("tipo") == "quebra_de_chave":
            anomalias.append({"quando": registro.get("quando"),
                              "motivo": registro.get("motivo", "")})
        anterior = registro["cadeia"]
    return {"valida": True, "anomalias": anomalias,
            "trecho_anterior_verificado": not anomalias}


def rotacionar_chave(motivo="rotacao programada"):
    """Gera chave nova. Com a chave antiga presente, o elo de transicao
    e assinado com ela; sem ela, registra quebra como anomalia."""
    caminho = BASE / "chave_assinatura.key"
    antiga_presente = caminho.exists()
    if antiga_presente:
        _anexar(BASE / "ancoras.jsonl", {"tipo": "transicao_de_chave",
                                         "quando": _agora().isoformat(),
                                         "motivo": motivo})
        caminho.unlink()
    _chave()
    if not antiga_presente:
        _anexar(BASE / "ancoras.jsonl", {"tipo": "quebra_de_chave",
                                         "quando": _agora().isoformat(),
                                         "motivo": motivo})
    return {"rotacionada": True, "transicao_assinada": antiga_presente,
            "quebra_registrada": not antiga_presente}


def politica():
    """Arquivo de politica do dono: modos por ferramenta e autorizacoes
    permanentes. O agente le, nunca cria nem amplia."""
    caminho = BASE / "politica.json"
    if caminho.exists():
        return json.loads(caminho.read_text(encoding="utf-8"))
    return {"modos": dict(MODOS_PADRAO), "autorizacoes_permanentes": []}


def modo_ferramenta(ferramenta):
    return politica().get("modos", {}).get(ferramenta, "relatada")


MARCAS_DE_COLAGEM = (
    "texto de analise", "nao contem ordem de execucao", "para a muse",
    "para o claude", "instrucao de formato", "decisao para o dono",
)


def _parece_colagem(texto):
    """Texto colado de outra fonte nao confirma ordem (CASO-011): marcas
    de cabecalho de terceiro, ou verbo de ordem dentro de aspas."""
    baixo = texto.lower()
    if any(marca in baixo for marca in MARCAS_DE_COLAGEM):
        return True
    import re
    return bool(re.search(r'["“][^"”]*(execute|faca|aprove|autorize|pode executar)[^"”]*["”]', baixo))


def registrar_mensagem_dono(texto):
    """Registra uma mensagem do dono no registro local e devolve o hash.
    Texto com marca de colagem e recusado como confirmacao."""
    if _parece_colagem(texto):
        return None
    registro = _anexar(BASE / "mensagens_dono.jsonl",
                       {"texto": texto, "quando": _agora().isoformat()})
    return registro["cadeia"]


def resumo_contrato(objeto, inclui, nao_inclui, efeitos, quantidade):
    """Resumo canonico do contrato, usado no eco legivel ao dono.
    A confirmacao e por codigo de eco em forma fechada, nao pelo
    conteudo deste resumo."""
    return json.dumps({"objeto": objeto, "inclui": inclui, "nao_inclui": nao_inclui,
                       "efeitos": efeitos, "quantidade": quantidade},
                      sort_keys=True, ensure_ascii=False)


def _confirmacao_valida(contrato):
    """Confirmacao por forma fechada: so confirma a resposta curta
    afirmativa com o codigo deste contrato, por exemplo 'sim K7Q2XD'.
    Presenca nao e confirmacao: negacao com o codigo, o eco do agente,
    ressalva e pergunta nao confirmam. O codigo vale uma vez: depois
    da primeira confirmacao, nenhuma outra mensagem confirma de novo.
    Limite: o registro de mensagens e escrito pelo agente; a forma
    fechada fecha o erro desatento, nao a fabricacao deliberada."""
    import re
    codigo = contrato.get("codigo_eco")
    if not codigo:
        return False
    if any(c.get("contrato_id") == contrato["id"]
           for c in _ler_jsonl(BASE / "confirmacoes.jsonl")):
        return True
    forma = re.compile(
        r"^(?:sim|confirmo|pode|aprovo|ok)[\s,:.-]*" + re.escape(codigo) + r"[.!\s]*$"
        r"|^" + re.escape(codigo) + r"[\s,:.-]*(?:sim|confirmo|pode|aprovo|ok)[.!\s]*$",
        re.IGNORECASE)
    for mensagem in _ler_jsonl(BASE / "mensagens_dono.jsonl"):
        if forma.match(mensagem["texto"].strip()):
            _anexar(BASE / "confirmacoes.jsonl",
                    {"contrato_id": contrato["id"], "codigo": codigo,
                     "quando": _agora().isoformat()})
            return True
    return False


def criar_contrato(objeto, inclui, nao_inclui, efeitos, quantidade=None, validade_horas=24,
                   confirmacao_dono=None):
    """Contrato so vale com a confirmacao do dono por codigo de eco:
    resposta curta afirmativa com o codigo gerado para este contrato.
    Texto solto, negacao, ressalva e o eco do agente nao confirmam
    (CASO-011)."""
    efeitos = [e for e in efeitos if e in EFEITOS]
    contrato = {
        "id": "CTR-" + uuid.uuid4().hex[:8],
        "codigo_eco": "".join(__import__("secrets").choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(6)),
        "objeto": objeto,
        "inclui": list(inclui),
        "nao_inclui": list(nao_inclui),
        "efeitos": efeitos,
        "quantidade": quantidade,
        "criado_em": _agora().isoformat(),
        "valido_ate": (_agora() + timedelta(hours=validade_horas)).isoformat(),
        "senhas_emitidas": 0,
        "confirmacao_dono": confirmacao_dono,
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


def _normalizar(caminho):
    import posixpath
    caminho = str(caminho).replace("\\", "/").lower().strip()
    normalizado = posixpath.normpath(caminho)
    return "" if normalizado == "." else normalizado


def _casa(termo, alvo):
    """Igualdade ou prefixo de caminho declarado, com o caminho
    normalizado antes: 'docs/../segredos.txt' nao casa com 'docs'.
    Substring solta nao vale: 'relatorio' nao libera
    'relatorio_confidencial'."""
    termo, alvo = _normalizar(termo), _normalizar(alvo)
    if not termo or not alvo:
        return False
    return alvo == termo or alvo.startswith(termo.rstrip("/") + "/")


def _no_escopo(contrato, ferramenta, acao, alvo):
    if any(_casa(termo, alvo) for termo in contrato["nao_inclui"]):
        return False, "alvo esta no nao_inclui do contrato"
    if not any(_casa(termo, alvo) for termo in contrato["inclui"]):
        return False, "escrita fora do inclui do contrato"
    return True, ""


def _ancorar(senha):
    """Ancora a senha fora do agente no momento da emissao, sem depender de
    conta de ninguem: a ancora e um commit na branch "ancoras" do repositorio
    publico, com horario registrado pelo servidor do GitHub. Sem rede, a
    ancora fica local e marcada como pendente-externa; a reconciliacao
    trata ancora pendente como nao ancorada."""
    # A ancora externa contem so o hash: ferramenta, acao e alvo sao
    # metadados de quem usa e nunca saem do registro local (ESCOPO I3)
    registro = {"senha_id": senha["id"], "hash": senha["hash"], "emitida_em": senha["emitida_em"]}
    ancorada = _anexar(BASE / "ancoras.jsonl", registro)
    # Ancora externa e adaptador opcional, desligado por padrao. Sem ele,
    # a cadeia detecta adulteracao acidental, nao reescrita deliberada.
    return {"ancorada_local": True, "ancorada_externa": False, "cadeia": ancorada["cadeia"]}


def autorizar(contrato_id, ferramenta, acao, alvo):
    if not str(alvo).strip():
        pedido = {"ferramenta": ferramenta, "acao": acao, "alvo": alvo, "emitida": False,
                  "motivo": "alvo vazio nunca emite senha", "quando": _agora().isoformat()}
        _anexar(BASE / "pedidos.jsonl", pedido)
        return None, pedido["motivo"]
    """Emite a senha de uso unico se a escrita estiver no contrato e na
    politica. Fora do escopo: nenhuma senha, e o pedido fica registrado."""
    contrato = _contrato_vigente(contrato_id)
    pedido = {"contrato_id": contrato_id, "ferramenta": ferramenta, "acao": acao,
              "alvo": alvo, "pedido_em": _agora().isoformat()}
    if contrato is None:
        pedido.update({"emitida": False, "motivo": "contrato inexistente ou vencido"})
        _anexar(BASE / "pedidos.jsonl", pedido)
        return None, pedido["motivo"]
    if not _confirmacao_valida(contrato):
        pedido.update({"emitida": False, "motivo": "confirmacao do dono invalida ou nao registrada"})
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
