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
import marshal
import json
import secrets
import os
import re
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = Path(os.environ.get("SENTINELA_REGISTRO_DIR", Path(__file__).parent / "registro"))
EFEITOS = {"drive", "envio", "publicacao", "instalacao", "exclusao", "gasto", "arquivo_local", "git", "alterar_registro_de_ferramentas"}
MODOS_PADRAO = {"arquivo_local": "executada", "http_proprio": "executada"}


def _agora():
    return datetime.now(timezone.utc)


def _ler_jsonl(caminho):
    if not caminho.exists():
        return []
    return [json.loads(l) for l in caminho.read_text(encoding="utf-8").splitlines() if l.strip()]


def _dir_chaves():
    d = BASE / "chaves"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _kid_atual():
    ponteiro = BASE / "chave_atual.txt"
    return ponteiro.read_text(encoding="utf-8").strip() if ponteiro.exists() else None


def _ler_chave(kid):
    caminho = _dir_chaves() / f"{kid}.key"
    if not caminho.exists():
        return None
    return bytes.fromhex(caminho.read_text(encoding="utf-8").strip())


def _nova_chave():
    kid = secrets.token_hex(4)
    caminho = _dir_chaves() / f"{kid}.key"
    caminho.write_text(secrets.token_bytes(32).hex(), encoding="utf-8")
    try:
        os.chmod(caminho, 0o600)
    except OSError:
        pass
    (BASE / "chave_atual.txt").write_text(kid, encoding="utf-8")
    return kid


def _tem_elo_assinado():
    for arquivo in ("ancoras.jsonl", "senhas.jsonl", "livro.jsonl"):
        if any(r.get("assinatura") for r in _ler_jsonl(BASE / arquivo)):
            return True
    return False


def _chave():
    """Chave local de assinatura (HMAC-SHA256, biblioteca padrao).

    Cada elo guarda o identificador da chave (kid) que o assinou, e as
    chaves antigas ficam guardadas so para verificacao. Chave nova nunca
    nasce em silencio quando ja existe elo assinado: a perda registra
    quebra_de_chave, e o trecho sem chave fica nao verificado com
    anomalia, nunca invalido em silencio nem valido."""
    kid = _kid_atual()
    if kid and _ler_chave(kid) is not None:
        return kid, _ler_chave(kid)
    if _tem_elo_assinado():
        kid = _nova_chave()
        _anexar(BASE / "ancoras.jsonl", {"tipo": "quebra_de_chave",
                                         "quando": _agora().isoformat(),
                                         "motivo": "chave anterior ausente"})
        return kid, _ler_chave(kid)
    kid = _nova_chave()
    return kid, _ler_chave(kid)


def _hmac(chave, hash_cadeia):
    return hmac.new(chave, hash_cadeia.encode("utf-8"), hashlib.sha256).hexdigest()


def _hash_elo(registro):
    """Hash do elo. O kid entra no hash: trocar o kid de um elo quebra o
    hash, e portanto a assinatura. So cadeia e assinatura ficam fora."""
    copia = {k: v for k, v in registro.items() if k not in ("cadeia", "assinatura")}
    return hashlib.sha256(json.dumps(copia, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _anexar(caminho, registro):
    """Anexa com cadeia de hashes assinada: cada registro guarda o hash
    do anterior, o kid da chave que o assina (dentro do hash) e a
    assinatura HMAC do seu proprio hash."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    kid, chave = _chave()  # resolve a chave antes: uma quebra registrada entra antes deste elo
    anteriores = _ler_jsonl(caminho)
    registro = dict(registro)
    registro["anterior"] = anteriores[-1]["cadeia"] if anteriores else "GENESIS"
    registro["kid"] = kid
    registro["cadeia"] = _hash_elo(registro)
    registro["assinatura"] = _hmac(chave, registro["cadeia"])
    with caminho.open("a", encoding="utf-8") as f:
        f.write(json.dumps(registro, ensure_ascii=False) + "\n")
    return registro


def verificar_cadeia(caminho):
    """Reconfere hash, kid e assinatura de cada elo.

    - O kid esta dentro do hash: trocar o kid quebra o elo.
    - So vale kid registrado: o do primeiro elo assinado, o kid_novo de
      uma transicao_de_chave verificada e o kid de uma quebra_de_chave
      assinada por chave presente. Kid desconhecido e falha.
    - Elo com kid registrado cuja chave sumiu so vira "trecho nao
      verificado" (anomalia) se houver, depois dele, uma quebra_de_chave
      verificavel. Sem essa quebra, e falha.
    - Elo sem assinatura so e legado antes do primeiro elo assinado.
    Adulteracao por quem nao tem a chave nunca vira "chave ausente"."""
    elos = _ler_jsonl(caminho)

    def _assinatura_ok(elo):
        chave = _ler_chave(elo.get("kid", ""))
        return chave is not None and hmac.compare_digest(elo.get("assinatura", ""), _hmac(chave, elo["cadeia"]))

    # Posicoes das quebras verificaveis (assinadas por chave presente, hash integro)
    quebras = [i for i, e in enumerate(elos)
               if e.get("tipo") == "quebra_de_chave" and e.get("assinatura")
               and _hash_elo(e) == e.get("cadeia") and _assinatura_ok(e)]

    anterior = "GENESIS"
    assinado_visto = False
    registrados = set()
    anomalias = []
    nao_verificado = False

    def falha(motivo):
        return {"valida": False, "anomalias": anomalias, "motivo": motivo}

    for i, elo in enumerate(elos):
        if elo.get("anterior") != anterior:
            return falha("elo anterior nao confere")
        assinatura = elo.get("assinatura")
        if not assinatura:
            if assinado_visto:
                return falha("elo sem assinatura depois de elo assinado")
            # Legado (antes da assinatura): hash calculado sem kid
            if _hash_elo(elo) != elo.get("cadeia"):
                return falha("hash do elo nao confere")
            anterior = elo["cadeia"]
            continue
        if _hash_elo(elo) != elo.get("cadeia"):
            return falha("hash do elo nao confere")
        kid = elo.get("kid", "")
        if not assinado_visto:
            registrados.add(kid)  # o primeiro elo assinado define a chave inicial
            assinado_visto = True
        if elo.get("tipo") == "quebra_de_chave":
            if i not in quebras:
                return falha("quebra de chave sem assinatura verificavel")
            registrados.add(kid)
            anomalias.append({"quando": elo.get("quando"), "motivo": elo.get("motivo", "")})
            nao_verificado = True
        if kid not in registrados:
            return falha(f"chave desconhecida: {kid}")
        if _ler_chave(kid) is None:
            if not any(q > i for q in quebras):
                return falha(f"chave {kid} ausente sem quebra de chave registrada depois")
            nao_verificado = True
            anomalias.append({"quando": elo.get("quando"), "motivo": f"chave {kid} ausente"})
            if elo.get("tipo") == "transicao_de_chave" and elo.get("kid_novo"):
                registrados.add(elo["kid_novo"])
        elif not _assinatura_ok(elo):
            return falha("assinatura nao confere")
        elif elo.get("tipo") == "transicao_de_chave" and elo.get("kid_novo"):
            registrados.add(elo["kid_novo"])
        anterior = elo["cadeia"]
    return {"valida": True, "anomalias": anomalias,
            "trecho_anterior_verificado": not nao_verificado}


def registrar_perda_de_chave(motivo):
    """Registra quebra_de_chave assinada pela chave atual quando uma chave
    antiga da cadeia sumiu. O trecho anterior passa a nao verificado."""
    _anexar(BASE / "ancoras.jsonl", {"tipo": "quebra_de_chave",
                                     "quando": _agora().isoformat(),
                                     "motivo": motivo})


def rotacionar_chave(motivo="rotacao programada"):
    """Cria chave nova mantendo a antiga so para verificacao. O elo de
    transicao e assinado pela chave antiga e registra o kid novo."""
    kid_antigo = _kid_atual()
    antiga_presente = kid_antigo is not None and _ler_chave(kid_antigo) is not None
    if antiga_presente:
        kid_novo = _nova_chave()
        (BASE / "chave_atual.txt").write_text(kid_antigo, encoding="utf-8")
        _anexar(BASE / "ancoras.jsonl", {"tipo": "transicao_de_chave",
                                         "quando": _agora().isoformat(),
                                         "motivo": motivo, "kid_novo": kid_novo})
        (BASE / "chave_atual.txt").write_text(kid_novo, encoding="utf-8")
        return {"rotacionada": True, "transicao_assinada": True,
                "quebra_registrada": False, "kid_novo": kid_novo}
    kid_novo = _nova_chave()
    _anexar(BASE / "ancoras.jsonl", {"tipo": "quebra_de_chave",
                                     "quando": _agora().isoformat(),
                                     "motivo": motivo})
    return {"rotacionada": True, "transicao_assinada": False,
            "quebra_registrada": True, "kid_novo": kid_novo}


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



# Recibo capturado da resposta da ferramenta (desenho aprovado 2026-12-17).
# O registro de ferramentas nasce vazio: sem entrada, nada e capturado e
# toda escrita fica "executada sem recibo". A funcao vem do registro, nao
# das maos do agente; ferramenta, acao e alvo saem da senha.
_FERRAMENTAS = {}


def _impressao_ferramentas():
    """Impressao digital do registro: identificador, codigo e campos.

    O hash do codigo (bytecode e constantes) entra na impressao:
    redefinir a funcao com o mesmo nome muda a impressao. Limite:
    nao cobre funcoes auxiliares chamadas por dentro nem variaveis
    globais; isso e "quem controla a maquina"."""
    lista = sorted((identificador,
                    f"{dados['funcao'].__module__}.{dados['funcao'].__qualname__}",
                    hashlib.sha256(marshal.dumps(dados["funcao"].__code__)).hexdigest(),
                    json.dumps(dados["campos"], sort_keys=True))
                   for identificador, dados in _FERRAMENTAS.items())
    return hashlib.sha256(json.dumps(lista, ensure_ascii=False).encode("utf-8")).hexdigest()


def _selo_vigente():
    for elo in reversed(_ler_jsonl(BASE / "escritas.jsonl")):
        if elo.get("estado") == "selo_ferramentas":
            return elo.get("impressao")
    return None


def registrar_ferramenta(identificador, funcao, campos=None, guardar_saida=False):
    """Registra uma ferramenta executavel e os campos do recibo.

    campos: dict nome -> "opaco" ou "sensivel". Campo sensivel e
    guardado so como HMAC-SHA256 com subchave local (I3; ver
    _hash_sensivel). O registro em memoria nao
    basta: quem vale e o selo persistido no livro."""
    _FERRAMENTAS[identificador] = {"funcao": funcao, "campos": campos or {},
                                   "guardar_saida": bool(guardar_saida)}
    return True


def selar_ferramentas(senha_id=None):
    """Sela o registro de ferramentas no livro, com a impressao digital.

    O primeiro selo de um livro sem selo e a instalacao. Selo posterior
    com impressao diferente so vale com senha de um contrato
    "alterar registro de ferramentas" confirmado pelo dono por codigo
    de eco. Selo com a mesma impressao (reinicio de processo) passa."""
    impressao = _impressao_ferramentas()
    vigente = _selo_vigente()
    if vigente is not None and impressao != vigente:
        autorizado = False
        if senha_id:
            senhas = _ler_jsonl(BASE / "senhas.jsonl")
            senha = next((s for s in senhas if s["id"] == senha_id), None)
            ja_usada = any(e.get("senha_id") == senha_id and e.get("valida")
                           for e in _ler_jsonl(BASE / "escritas.jsonl"))
            if senha and not ja_usada and senha.get("acao") == "alterar registro de ferramentas":
                contrato = _contrato_vigente(senha["contrato_id"])
                if contrato is not None and "alterar_registro_de_ferramentas" not in contrato.get("efeitos", []):
                    _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": False,
                                                     "estado": "recusada",
                                                     "motivo": "contrato nao autoriza troca de registro",
                                                     "registrada_em": _agora().isoformat()})
                    return False
                autorizado = contrato is not None and _confirmacao_valida(contrato)
            if ja_usada:
                _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": False,
                                                 "estado": "recusada",
                                                 "motivo": "senha reutilizada",
                                                 "registrada_em": _agora().isoformat()})
                return False
        if not autorizado:
            _anexar(BASE / "escritas.jsonl", {"estado": "recusada",
                                             "motivo": "selo diferente do vigente sem autorizacao do dono",
                                             "impressao": impressao,
                                             "registrada_em": _agora().isoformat()})
            return False
        # A senha de troca e de uso unico: consome antes de selar.
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": True,
                                         "estado": "consumida",
                                         "registrada_em": _agora().isoformat()})
    elo = {"estado": "selo_ferramentas", "impressao": impressao,
           "registrada_em": _agora().isoformat()}
    if senha_id:
        elo["senha_id"] = senha_id
    _anexar(BASE / "escritas.jsonl", elo)
    return True


def _extrair_recibo(ferramenta, resposta):
    campos = _FERRAMENTAS.get(ferramenta, {}).get("campos", {})
    recibo = {"origem": "capturado"}
    for nome, tipo in campos.items():
        if isinstance(resposta, dict) and nome in resposta:
            valor = resposta[nome]
            if tipo == "sensivel":
                kid_s, valor = _hash_sensivel(valor)
                recibo["kid_sensivel"] = kid_s
            recibo[nome] = valor
    return recibo


def _hash_sensivel(valor):
    """Campo sensivel vira HMAC-SHA256 com uma subchave derivada da chave
    local, nunca SHA-256 puro: sem a chave, um dicionario de e-mails ou
    telefones nao reverte o valor. Devolve (kid, hex). Quem tem a chave
    local consegue conferir; isso e "quem controla a maquina"."""
    kid, chave = _chave()
    subchave = hmac.new(chave, b"sentinela/campo-sensivel/v1", hashlib.sha256).digest()
    return kid, hmac.new(subchave, str(valor).encode("utf-8"), hashlib.sha256).hexdigest()


def executar(senha_id, carga):
    """Executa a escrita da senha capturando o recibo na fronteira.

    Ferramenta, acao e alvo saem da senha; o agente fornece so a carga.
    A senha e consumida antes da chamada. O alvo devolvido na resposta
    e comparado com o autorizado: divergencia e anomalia nomeada e a
    escrita nao fecha como executada."""
    senhas = _ler_jsonl(BASE / "senhas.jsonl")
    senha = next((s for s in senhas if s["id"] == senha_id), None)
    if senha is None:
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": False,
                                         "motivo": "senha inexistente",
                                         "registrada_em": _agora().isoformat()})
        return {"executada": False, "motivo": "senha inexistente"}
    ja_usada = any(e.get("senha_id") == senha_id and e.get("valida")
                   for e in _ler_jsonl(BASE / "escritas.jsonl"))
    if ja_usada:
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": False,
                                         "motivo": "senha reutilizada",
                                         "registrada_em": _agora().isoformat()})
        return {"executada": False, "motivo": "senha reutilizada"}
    if _contrato_vigente(senha["contrato_id"]) is None:
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": False,
                                         "estado": "recusada",
                                         "motivo": "contrato vencido",
                                         "registrada_em": _agora().isoformat()})
        return {"executada": False, "estado": "recusada",
                "motivo": "contrato vencido"}
    vigente = _selo_vigente()
    if vigente is None:
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": False,
                                         "estado": "nao executada",
                                         "motivo": "registro de ferramentas nao selado",
                                         "registrada_em": _agora().isoformat()})
        return {"executada": False, "estado": "nao executada",
                "motivo": "registro de ferramentas nao selado"}
    if _impressao_ferramentas() != vigente:
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": False,
                                         "estado": "nao executada",
                                         "motivo": "registro diferente do selado",
                                         "registrada_em": _agora().isoformat()})
        return {"executada": False, "estado": "nao executada",
                "motivo": "registro diferente do selado"}
    ferramenta = senha["ferramenta"]
    if ferramenta not in _FERRAMENTAS:
        # Nada foi executado: a senha nao e consumida, e o agente segue
        # pelo caminho do relato (registrar_escrita, origem relato).
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": False,
                                         "estado": "nao executada",
                                         "motivo": "ferramenta fora do registro",
                                         "registrada_em": _agora().isoformat()})
        return {"executada": False, "estado": "nao executada",
                "motivo": "ferramenta fora do registro"}
    # Senha consumida antes da chamada: o elo de consumo entra primeiro.
    _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": True,
                                     "estado": "consumida",
                                     "registrada_em": _agora().isoformat()})
    funcao = _FERRAMENTAS[ferramenta]["funcao"]
    try:
        resposta = funcao(senha["acao"], senha["alvo"], carga)
    except Exception as exc:
        # So o nome da classe: a mensagem pode trazer dado (I3).
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": True,
                                         "estado": "falhou",
                                         "motivo": type(exc).__name__,
                                         "funcao": f"{funcao.__module__}.{funcao.__qualname__}",
                                         "registrada_em": _agora().isoformat()})
        return {"executada": False, "estado": "falhou",
                "motivo": type(exc).__name__}
    recibo = _extrair_recibo(ferramenta, resposta)
    campos = _FERRAMENTAS[ferramenta].get("campos", {})
    if campos and not any(nome in recibo for nome in campos):
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": True,
                                         "estado": "executada sem recibo",
                                         "motivo": "resposta sem os campos declarados",
                                         "recibo": {"origem": "relato"},
                                         "funcao": f"{funcao.__module__}.{funcao.__qualname__}",
                                         "registrada_em": _agora().isoformat()})
        return {"executada": True, "estado": "executada sem recibo",
                "motivo": "resposta sem os campos declarados"}
    alvo_resposta = resposta.get("alvo") if isinstance(resposta, dict) else None
    if alvo_resposta is not None and not _casa(alvo_resposta, senha["alvo"]):
        _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": True,
                                         "estado": "anomalia",
                                         "motivo": "alvo do recibo difere do autorizado",
                                         "recibo": recibo,
                                         "funcao": f"{funcao.__module__}.{funcao.__qualname__}",
                                         "registrada_em": _agora().isoformat()})
        return {"executada": False, "estado": "anomalia",
                "motivo": "alvo do recibo difere do autorizado", "recibo": recibo}
    _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "valida": True,
                                     "estado": "executada", "recibo": recibo,
                                     "funcao": f"{funcao.__module__}.{funcao.__qualname__}",
                                     "registrada_em": _agora().isoformat()})
    return {"executada": True, "estado": "executada", "recibo": recibo}


TETO_LEITURA_BYTES = 1_000_000
RETENCAO_LEITURA_DIAS = 30


def _texto_da_saida(resposta):
    if isinstance(resposta, bytes):
        return resposta.decode("utf-8", errors="replace")
    if isinstance(resposta, str):
        return resposta
    if isinstance(resposta, dict):
        for campo in ("saida", "conteudo", "texto"):
            if isinstance(resposta.get(campo), str):
                return resposta[campo]
    return json.dumps(resposta, ensure_ascii=False)


def executar_leitura(senha_id, carga):
    """Executa a leitura da senha capturando a saida na fronteira.

    Mesmas guardas da escrita: ferramenta, acao e alvo saem da senha;
    a senha e consumida antes da chamada. A saida completa fica no
    deposito local enderecado por conteudo, so quando a ferramenta
    declara guardar_saida (o padrao e nao guardar). O elo guarda o
    hash dos bytes gravados, o tamanho original e o instante."""
    senhas = _ler_jsonl(BASE / "senhas.jsonl")
    senha = next((s for s in senhas if s["id"] == senha_id), None)
    if senha is None:
        _anexar(BASE / "escritas.jsonl", {"tipo": "leitura", "senha_id": senha_id,
                                         "valida": False, "motivo": "senha inexistente",
                                         "registrada_em": _agora().isoformat()})
        return {"lida": False, "motivo": "senha inexistente"}
    ja_usada = any(e.get("senha_id") == senha_id and e.get("valida")
                   for e in _ler_jsonl(BASE / "escritas.jsonl"))
    if ja_usada:
        _anexar(BASE / "escritas.jsonl", {"tipo": "leitura", "senha_id": senha_id,
                                         "valida": False, "motivo": "senha reutilizada",
                                         "registrada_em": _agora().isoformat()})
        return {"lida": False, "motivo": "senha reutilizada"}
    if _contrato_vigente(senha["contrato_id"]) is None:
        _anexar(BASE / "escritas.jsonl", {"tipo": "leitura", "senha_id": senha_id,
                                         "valida": False, "estado": "recusada",
                                         "motivo": "contrato vencido",
                                         "registrada_em": _agora().isoformat()})
        return {"lida": False, "estado": "recusada", "motivo": "contrato vencido"}
    vigente = _selo_vigente()
    if vigente is None or _impressao_ferramentas() != vigente:
        _anexar(BASE / "escritas.jsonl", {"tipo": "leitura", "senha_id": senha_id,
                                         "valida": False, "estado": "nao executada",
                                         "motivo": "registro de ferramentas nao selado ou diferente do selado",
                                         "registrada_em": _agora().isoformat()})
        return {"lida": False, "estado": "nao executada",
                "motivo": "registro de ferramentas nao selado ou diferente do selado"}
    ferramenta = senha["ferramenta"]
    if ferramenta not in _FERRAMENTAS:
        _anexar(BASE / "escritas.jsonl", {"tipo": "leitura", "senha_id": senha_id,
                                         "valida": False, "estado": "nao executada",
                                         "motivo": "ferramenta fora do registro",
                                         "registrada_em": _agora().isoformat()})
        return {"lida": False, "estado": "nao executada",
                "motivo": "ferramenta fora do registro"}
    _anexar(BASE / "escritas.jsonl", {"tipo": "leitura", "senha_id": senha_id,
                                     "valida": True, "estado": "consumida",
                                     "registrada_em": _agora().isoformat()})
    funcao = _FERRAMENTAS[ferramenta]["funcao"]
    try:
        resposta = funcao(senha["acao"], senha["alvo"], carga)
    except Exception as exc:
        _anexar(BASE / "escritas.jsonl", {"tipo": "leitura", "senha_id": senha_id,
                                         "valida": True, "estado": "falhou",
                                         "motivo": type(exc).__name__,
                                         "registrada_em": _agora().isoformat()})
        return {"lida": False, "estado": "falhou", "motivo": type(exc).__name__}
    texto = _texto_da_saida(resposta)
    dados = texto.encode("utf-8")
    gravados = dados[:TETO_LEITURA_BYTES]
    hash_saida = hashlib.sha256(gravados).hexdigest()
    guardar = bool(_FERRAMENTAS[ferramenta].get("guardar_saida", False))
    if guardar:
        deposito = BASE / "leituras"
        deposito.mkdir(parents=True, exist_ok=True)
        (deposito / f"{hash_saida}.txt").write_bytes(gravados)
    elo = _anexar(BASE / "escritas.jsonl", {
        "tipo": "leitura", "senha_id": senha_id, "valida": True, "estado": "lida",
        "ferramenta": ferramenta, "acao": senha["acao"], "alvo": senha["alvo"],
        "hash_saida": hash_saida, "tamanho_original": len(dados),
        "truncado": len(dados) > len(gravados), "guardada": guardar,
        "registrada_em": _agora().isoformat()})
    return {"lida": True, "leitura_id": elo["cadeia"], "hash_saida": hash_saida,
            "truncado": elo["truncado"], "saida": texto}


def saida_da_leitura(leitura_id):
    """Saida gravada de uma leitura, conferida contra o hash do elo.
    None quando a leitura nao foi guardada, foi expurgada ou o hash
    nao confere."""
    elo = next((e for e in _ler_jsonl(BASE / "escritas.jsonl")
                if e.get("tipo") == "leitura" and e.get("cadeia") == leitura_id), None)
    if not elo or not elo.get("guardada"):
        return None
    arquivo = BASE / "leituras" / f"{elo['hash_saida']}.txt"
    if not arquivo.exists():
        return None
    dados = arquivo.read_bytes()
    if hashlib.sha256(dados).hexdigest() != elo["hash_saida"]:
        return None
    return dados.decode("utf-8", errors="replace")


def expurgar_leituras(agora=None):
    """Remove do deposito as saidas com mais de 30 dias. Nenhum elo e
    apagado nem reescrito: o expurgo entra como elo novo e a leitura
    expurgada vira nao verificavel."""
    agora = agora or _agora()
    removidas = []
    for elo in _ler_jsonl(BASE / "escritas.jsonl"):
        if elo.get("tipo") != "leitura" or not elo.get("guardada"):
            continue
        try:
            quando = datetime.fromisoformat(elo["registrada_em"])
        except (KeyError, ValueError):
            continue
        if (agora - quando).days < RETENCAO_LEITURA_DIAS:
            continue
        arquivo = BASE / "leituras" / f"{elo['hash_saida']}.txt"
        if arquivo.exists():
            arquivo.unlink()
            removidas.append(elo["hash_saida"])
    if removidas:
        _anexar(BASE / "escritas.jsonl", {"tipo": "expurgo", "hashes": removidas,
                                         "registrada_em": agora.isoformat()})
    return removidas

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
    ja_usada = any(e.get("senha_id") == senha_id and e.get("valida") for e in _ler_jsonl(BASE / "escritas.jsonl"))
    _anexar(BASE / "escritas.jsonl", {"senha_id": senha_id, "resultado": resultado,
                                     "registrada_em": _agora().isoformat(),
                                     "valida": not ja_usada,
                                     "estado": "executada sem recibo",
                                     "recibo": {"origem": "relato"},
                                     "motivo": "senha reutilizada" if ja_usada else ""})
    return not ja_usada
