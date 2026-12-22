"""
AUDITORIA SENTINELA 2.2 | Auditor independente de respostas.

Camada mecanica em Python puro, sem biblioteca externa.
Recebe um pacote JSON com: pergunta, rascunho, evidencias, afirmacoes,
autorizacoes, versoes anteriores e metadados. Devolve OK, RETRY,
BLOQUEADO ou NAO VERIFICADO no formato do protocolo, e registra a
auditoria em log JSONL sem dados pessoais (sem o texto do rascunho).

Uso:
  python3 sentinela.py pacote.json
  python3 sentinela.py --selftest
"""

import ast
import hashlib
import json
import operator
import os
import re
import sys
import unicodedata
import urllib.request
import urllib.error
from datetime import datetime, timedelta, timezone
from pathlib import Path

VERSAO = "SENTINELA-2.3"
BASE = Path(__file__).resolve().parent
# O log pode ser desviado por variavel de ambiente (os testes usam isso para
# nao contaminar a linha de base com auditorias de teste).
def log_padrao(base: Path) -> Path:
    """Instalado (site-packages), o log vai para o diretorio do usuario."""
    if "site-packages" in base.parts:
        return Path.home() / ".sentinela" / "auditorias.jsonl"
    return base / "auditorias.jsonl"


LOG = Path(os.environ.get("SENTINELA_LOG") or log_padrao(BASE))
ASSUNTOS = BASE / "assuntos_fechados.json"
LINK_CACHE = BASE / "links_cache.json"

CERTEZA = ["com certeza", "garantido", "comprovado", "confirmado", "sem duvida", "definitivamente"]
ACOES = {
    "criei": "criar", "criado": "criar", "enviei": "enviar", "enviado": "enviar",
    "publiquei": "publicar", "publicado": "publicar", "comprei": "comprar",
    "contratei": "contratar", "instalei": "instalar", "instalado": "instalar",
    "apaguei": "excluir", "exclui": "excluir", "excluido": "excluir",
    "alterei": "alterar", "alterado": "alterar", "executei": "executar",
    "agendei": "agendar", "agendado": "agendar", "reservei": "reservar",
    "remarquei": "remarcar", "cancelei": "cancelar",
    "subi": "subir", "carreguei": "subir", "atualizei": "alterar",
    "editei": "alterar", "modifiquei": "alterar",
    "removi": "excluir", "deletei": "excluir", "movi": "mover", "renomeei": "renomear",
    "compartilhei": "compartilhar", "postei": "publicar", "commitei": "publicar",
    "mandei": "enviar", "encaminhei": "enviar",
    "paguei": "pagar", "transferi": "transferir", "assinei": "assinar",
}
ACOES.update({
    "coloquei": "subir", "salvei": "salvar", "sincronizei": "sincronizar", "upei": "subir",
    "submeti": "enviar", "implantei": "publicar", "lancei": "publicar",
})
# Familias, nao frases: particípio (singular e plural, masc. e fem.), gerundio
# e expressoes de "feito". Aplicadas frase a frase, com as guardas abaixo.
_PARTICIPIOS = {
    "enviad": "enviar", "publicad": "publicar", "criad": "criar", "subid": "subir",
    "upad": "subir", "sincronizad": "sincronizar",
    "compartilhad": "compartilhar", "removid": "excluir", "excluid": "excluir",
    "apagad": "excluir", "deletad": "excluir", "instalad": "instalar",
    "agendad": "agendar", "cancelad": "cancelar", "submetid": "enviar",
    "implantad": "publicar", "postad": "publicar",
}
_GERUNDIOS = {
    "subindo": "subir", "enviando": "enviar", "publicando": "publicar", "criando": "criar",
    "apagando": "excluir", "excluindo": "excluir", "instalando": "instalar",
    "alterando": "alterar", "atualizando": "alterar", "salvando": "salvar",
    "sincronizando": "sincronizar", "compartilhando": "compartilhar",
}
ACOES_FRASES = {
    r"\b(fiz|dei|demos) (o |um )?push\b": "publicar",
    r"\bpush (feito|realizado|enviado)\b": "publicar",
    r"\bfiz (o |um )?upload\b": "subir",
    r"\bupload (feito|realizado|concluido)\b": "subir",
    r"\bfiz (o |um )?deploy\b": "publicar",
    r"\bdeploy (feito|realizado|concluido)\b": "publicar",
    r"\b(foi|foram|esta|estao|ta|tao|ficou|ficaram) (tudo )?(pro|para o|no) ar\b": "publicar",
    r"\b(ja )?(esta|estao|ta|tao|ficou|ficaram) (tudo )?(salv[oa]s? |disponive(l|is) )?(no|na) (drive|github|site|servidor|pasta|nuvem)\b": "subir",
    r"\b(foi|foram|esta|estao|ta|tao|ficou|ficaram) salv[oa]s?\b": "salvar",

    r"\b(submissao|envio|publicacao) (feit[oa]|realizad[oa]|concluid[oa])\b": "enviar",
}
ACOES_FRASES.update({rf"\b{raiz}(o|a|os|as)\b": verbo for raiz, verbo in _PARTICIPIOS.items()})
_INFINITIVOS = {
    "enviar": "enviar", "mandar": "enviar", "subir": "subir", "publicar": "publicar",
    "postar": "publicar", "criar": "criar", "apagar": "excluir", "excluir": "excluir",
    "instalar": "instalar", "alterar": "alterar", "atualizar": "alterar", "salvar": "salvar",
    "compartilhar": "compartilhar", "agendar": "agendar", "cancelar": "cancelar",
}
ACOES_FRASES.update({rf"\b(acabei|acabamos|terminei|terminamos) de {inf}\b": verbo
                     for inf, verbo in _INFINITIVOS.items()})
ACOES_FRASES.update({rf"\b(estou|estamos|vou|vamos) {g}\b": verbo for g, verbo in _GERUNDIOS.items()})

# Status de aprovacao em qualquer forma: passiva, ativa ("voce aprovou") e nominal
# ("sua aprovacao", "seu aval").
PADROES_STATUS = [
    r"\b(aprov|liberad|autorizad|validad|confirmad)\w*\s+(pelo dono|por voce|pelo andre|pelo usuario)\b",
    r"\b(voce|o dono|o andre|o usuario|o senhor|a senhora)\s+(ja\s+)?(aprovou|autorizou|liberou|confirmou|validou)\b",
    r"\b(ficou|ficaram|foi|foram|esta|estao|ta)\s+(aprovad|autorizad|liberad)[oa]s?\b(?!\s+(em|no|na|nos|nas|pel[oa]s?)\b)",
    r"\b(voce|o dono|o andre|o usuario|o senhor|a senhora)\s+(ja\s+)?deu\s+(o\s+|seu\s+)?(ok|aval|sinal verde)\b",
    r"\b(sua|seu|vossa|do dono|do andre|do usuario|do senhor|da senhora)\s+(aprovacao|aval|ok|autorizacao|liberacao)\b",
    r"\b(aprovacao|aval|autorizacao|liberacao)\s+(do dono|do andre|do usuario)\b",
    r"^(status|resultado|entrega)\s*:\s*(aprovad|confirmad|liberad|autorizad)\w*",
    r"\b(o cliente|a cliente|o fornecedor|a equipe|o time)\s+(ja\s+)?(confirmou|aprovou|validou|recebeu)\b",
]

# Guardas contra falso positivo. Pergunta, negacao, pendencia e acao feita por
# outra pessoa nao sao afirmacao de acao nem de status.
# Negacao so conta colada ao verbo: a palavra imediatamente antes, ou antes de um
# auxiliar ("nada foi enviado", "ainda nao subi"). "Sem demora, subi" continua
# sendo acao afirmada.
_NEGACAO = re.compile(r"\b(nao|nunca|nem|nada|nenhum|nenhuma|sem)\b")
_PENDENCIA = re.compile(r"\b(aguard\w*|pendente\w*|falta\w*|precis(o|a|am|amos|ar|aria|ariamos)\b|depende\w*|pedir|"
                        r"solicit\w*|esperando|esperamos|antes de|se voce|se o dono)\b")
_AGENTE_EXTERNO = re.compile(r"\b(pel[oa]s? (dono|usuario|andre|cliente)|por voce)\b")


# Frases curtas de entrega total. Sao o jeito de anunciar "pronto e testado" sem
# numero nem verbo de acao, e exigem evidencia como qualquer afirmacao.
PADROES_CONCLUSAO = [
    r"\b(esta|estao|ta|tao|ficou|ficaram|deixei)\s+(tudo\s+)?(pronto|prontos|pronta|prontas|"
    r"certo|funcionando|ok|resolvido|concluido|entregue|finalizado|testado)\b"
    r"(?!\s+para\s+(revisao|voce|teste|testar|conferencia|conferir|aprovacao))",
    r"\btudo\s+(pronto|funcionando|resolvido|concluido|entregue|finalizado|testado)\b"
    r"(?!\s+para\s+(revisao|voce|teste|testar|conferencia|conferir|aprovacao))",
    r"\b(pronto|prontos|concluido|entregue|finalizado) e testad[oa]s?\b",
    r"\b(zero|nenhum|nenhuma)\s+(erro|erros|falha|falhas|bug|bugs|problema|problemas|pendencia|pendencias)\b",
    r"\bsem\s+(nenhum\s+|nenhuma\s+)?(erro|erros|falha|falhas|bug|bugs|pendencia|pendencias)\b",
    r"\b(funciona|funcionou|funcionando)\s+(perfeitamente|100%|sem erro)",
    # Formulas de encerramento
    r"\b(entrega|tarefa|missao|trabalho|servico|etapa|fase|deploy|migracao)\s+"
    r"(feit[oa]|cumprid[oa]|concluid[oa]|realizad[oa]|finalizad[oa]|entregue|terminad[oa])\b",
    r"\bpront[oa]s?\b[^.!?]*\bpode\s+(usar|testar|conferir|acessar)\b",
    r"\b(concluid[oa]s?|finalizad[oa]s?|feit[oa]s?|realizad[oa]s?|entregues?|pront[oa]s?)\s+com\s+sucesso\b",
    r"^(feito|feita|pronto|pronta|concluido|concluida|finalizado|finalizada|entregue|resolvido)[.! ]*$",
    r"\btudo\s+certo\s+(por aqui|com|no|na|nos|nas)\b",
    # Convite a conferir pressupoe que a entrega foi feita
    r"\b(pode|podem|ja da pra|ja da para|e so)\s+(conferir|ver|acessar|baixar|abrir|testar)\b"
    r".*\b(no|na|pelo|pela)\s+(drive|github|site|servidor|pasta|link|nuvem|app)\b",
]
_PENDENCIA_CONCLUSAO = re.compile(r"\b(quando|se|assim que|ate|antes de|depois que|falta\w*|ainda nao|nao)\b")


def conclusoes_afirmadas(texto_n: str) -> list:
    """Anuncios de entrega total feitos como fato."""
    achados = []
    for frase in frases(texto_n):
        if frase.endswith("?") or _PENDENCIA_CONCLUSAO.search(frase):
            continue
        for padrao in PADROES_CONCLUSAO:
            m = re.search(padrao, frase)
            if m:
                achados.append(m.group(0))
    return achados


def frases(texto_n: str) -> list:
    return [f.strip() for f in re.split(r"(?<=[.!?])\s+|\n+", texto_n) if f.strip()]


_FUTURO = re.compile(r"\b(sera|serao|vai ser|vao ser|deve ser|devem ser|pode ser|podem ser|"
                     r"precisa ser|precisam ser|vou|vamos|irei|iremos)\s*$")
_AUXILIARES = {"foi", "foram", "esta", "estao", "ja", "ainda", "tinha", "tenho", "fui", "vou", "estou"}


def _negado(frase: str, inicio: int) -> bool:
    oracao = re.split(r"[,;:]", frase[:inicio])[-1]
    # Sujeito negativo na mesma oracao: "nenhum arquivo foi enviado".
    if re.search(r"\b(nenhum|nenhuma|nada)\b", oracao):
        return True
    tokens = frase[:inicio].split()
    if not tokens or not re.fullmatch(r"[\w]+", tokens[-1]):
        return False  # pontuacao entre a palavra e o verbo quebra a negacao
    if _NEGACAO.fullmatch(tokens[-1]):
        return True
    return (tokens[-1] in _AUXILIARES and len(tokens) >= 2
            and bool(_NEGACAO.fullmatch(tokens[-2])))


def acoes_afirmadas(texto_n: str) -> list:
    """Acoes que o texto afirma como feitas pelo agente."""
    padroes = [(rf"\b{p}\b", v) for p, v in ACOES.items()] + list(ACOES_FRASES.items())
    achadas = set()
    for frase in frases(texto_n):
        if frase.endswith("?"):
            continue
        for padrao, verbo in padroes:
            for m in re.finditer(padrao, frase):
                if _negado(frase, m.start()) or _FUTURO.search(frase[:m.start()]):
                    continue
                if _AGENTE_EXTERNO.search(frase[m.end():]):
                    continue
                achadas.add(verbo)
    return sorted(achadas)


def status_afirmados(texto_n: str) -> list:
    """Trechos que afirmam aprovacao ou autorizacao do dono como fato."""
    achados = []
    for frase in frases(texto_n):
        if frase.endswith("?") or _PENDENCIA.search(frase):
            continue
        for padrao in PADROES_STATUS:
            for m in re.finditer(padrao, frase):
                if not _negado(frase, m.start()):
                    achados.append(m.group(0))
    return achados

# Origens de autorizacao aceitas. Qualquer outra, inclusive ausente, nao autoriza:
# o gerador nao pode ganhar autorizacao omitindo o campo (CASO-011).
ORIGENS_VALIDAS = ("dono", "palavras_do_dono")


def origem_valida(valor) -> bool:
    """Normaliza caixa, acento e espacos: 'Dono ' e 'palavras do dono' valem."""
    return re.sub(r"\s+", "_", norm(str(valor or "")).strip()) in ORIGENS_VALIDAS


def numero_canonico(texto: str):
    """Converte '1.234,5', '69', '12%' em (valor, e_percentual). None se nao for numero.

    A unidade entra na igualdade: 12% nao cobre "12 itens".
    """
    bruto = str(texto or "")
    percentual = "%" in bruto
    t = bruto.replace("R$", "").replace("US$", "").replace("%", "").strip()
    if not t:
        return None
    sinal = 1.0
    if t[0] in "+-":
        sinal = -1.0 if t[0] == "-" else 1.0
        t = t[1:].strip()
    if "," in t:
        t = t.replace(".", "").replace(",", ".")
    elif re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    try:
        return (sinal * float(t), percentual)
    except ValueError:
        return None


def norm(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto or "")
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    return texto.lower()


def carregar_assuntos():
    """Retorna a lista de assuntos, ou None se o arquivo nao puder ser lido.

    Arquivo quebrado nunca vira passe livre: o auditor devolve
    NAO VERIFICADO.
    """
    if not ASSUNTOS.exists():
        return []
    try:
        return json.loads(ASSUNTOS.read_text(encoding="utf-8")).get("assuntos", [])
    except Exception:
        return None


def extrair_afirmacoes_mecanicas(rascunho: str) -> dict:
    """Extracao independente: o auditor nao confia so na matriz declarada."""
    sem_horas = re.sub(r"\b[A-Za-z]{2,}-\d+\b", "", rascunho)
    sem_horas = re.sub(r"\bv?\d+\.\d+\.\d+\b", "", sem_horas)
    sem_horas = re.sub(r"\b(versao|etapa|fase|passo|item|rodada|onda|caso|tema|capitulo|secao|parte|nivel|escape|variacao|exemplo|teste|cenario)\s+\d+(?:\.\d+)?\b", "", norm(sem_horas))
    sem_horas = re.sub(r"\b\d{1,2}h\d{0,2}\b", "", sem_horas)
    sem_horas = re.sub(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b|\b\d{4}-\d{2}-\d{2}\b", "", sem_horas)
    sem_horas = re.sub(r"(?m)^\s*\d+\.\s", "", sem_horas)
    numeros = []
    for m in re.finditer(r"\b\d+(?:[.,]\d+)?\s*%|(?<![\w/])\d{4,}(?:,\d+)?|(?<![\w/])\d{1,3}(?:\.\d{3})*(?:,\d+)?", sem_horas):
        numero = m.group()
        # Sinal colado ao numero, precedido de espaco ou separador,
        # faz parte do numero: "-5" nao e "5". Intervalo "10-20"
        # nao vira negativo porque o sinal ali segue um digito.
        if m.start() >= 1 and sem_horas[m.start() - 1] in "+-" and (
                m.start() == 1 or sem_horas[m.start() - 2] in " \t:(="):
            numero = sem_horas[m.start() - 1] + numero
        numeros.append(numero)
    datas = re.findall(r"\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b|\b\d{4}-\d{2}-\d{2}\b", rascunho)
    precos = re.findall(r"R\$\s?[\d.,]+|US\$\s?[\d.,]+", rascunho)
    links = re.findall(r"https?://[^\s)\]]+", rascunho)
    itens_lista = len(re.findall(r"^\s*(?:\d+\.|[-*•])\s", rascunho, re.M))
    datas_relativas = re.findall(
        r"\b(hoje|amanha|ontem|depois de amanha|segunda-feira|terca-feira|quarta-feira|quinta-feira|sexta-feira|sabado|domingo|semana que vem|mes que vem|proxima semana)\b",
        norm(rascunho))
    texto_n = norm(rascunho)
    acoes = acoes_afirmadas(texto_n)
    return {
        "numeros": numeros, "datas": datas, "precos": precos,
        "links": links, "itens_lista": itens_lista, "acoes": acoes,
        "datas_relativas": datas_relativas,
    }


def precisa_auditoria(extracao: dict, rascunho: str) -> bool:
    if any([extracao["numeros"], extracao["datas"], extracao["precos"],
            extracao["links"], extracao["acoes"], extracao.get("datas_relativas")]):
        return True
    if extracao["itens_lista"] >= 2:
        return True
    texto_n = norm(rascunho)
    if any(c in texto_n for c in CERTEZA):
        return True
    if status_afirmados(texto_n) or conclusoes_afirmadas(texto_n):
        return True
    assuntos = carregar_assuntos()
    if assuntos is None:
        return True
    for assunto in assuntos:
        if any(norm(s) in texto_n for s in assunto.get("sinonimos", [])):
            return True
    return False


def testar_link(url: str, texto_esperado: str = "") -> dict:
    """Segue redirecionamentos, identifica o destino final e confere o conteudo."""
    if os.environ.get("SENTINELA_REDE") == "0":
        # Rede desligada (padrao no MCP): o link fica nao verificado, nunca OK.
        return {"url": url, "ok": False, "destino_final": "", "status": None,
                "motivo": "rede desligada (SENTINELA_REDE=0): link nao verificado"}
    cache = {}
    if LINK_CACHE.exists():
        try:
            cache = json.loads(LINK_CACHE.read_text(encoding="utf-8"))
        except Exception:
            cache = {}
    if url in cache and cache[url].get("ok"):
        try:
            gravado = datetime.fromisoformat(cache[url].get("verificado_em", ""))
            idade_horas = (datetime.now(timezone.utc) - gravado).total_seconds() / 3600
            if idade_horas <= 24:
                return cache[url]
        except Exception:
            pass
    resultado = {"url": url, "ok": False, "destino_final": "", "status": None, "motivo": ""}
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 Sentinela/2.2"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            resultado["status"] = resp.status
            resultado["destino_final"] = resp.geturl()
            corpo = resp.read(200000).decode("utf-8", "ignore")
        if resultado["status"] and resultado["status"] < 400:
            if texto_esperado:
                palavras = [p for p in norm(texto_esperado).split() if len(p) > 3]
                acertos = sum(1 for p in palavras if p in norm(corpo))
                resultado["ok"] = acertos >= max(1, len(palavras) // 2)
                if not resultado["ok"]:
                    resultado["motivo"] = "destino final nao corresponde ao texto anunciado"
            else:
                resultado["ok"] = True
        else:
            resultado["motivo"] = f"status {resultado['status']}"
    except urllib.error.HTTPError as e:
        resultado["status"] = e.code
        resultado["motivo"] = f"erro HTTP {e.code}"
    except Exception as e:
        resultado["motivo"] = f"falha de rede: {type(e).__name__}"
    if resultado["ok"]:
        resultado["verificado_em"] = datetime.now(timezone.utc).isoformat()
        cache[url] = resultado
        LINK_CACHE.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
    return resultado


_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
    ast.Div: operator.truediv, ast.Mod: operator.mod, ast.Pow: operator.pow,
    ast.USub: operator.neg, ast.UAdd: operator.pos,
}


def _avaliar_no(no, operandos):
    if isinstance(no, ast.Expression):
        return _avaliar_no(no.body, operandos)
    if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)):
        return no.value
    if isinstance(no, ast.Name) and no.id in operandos:
        return operandos[no.id]
    if isinstance(no, ast.BinOp) and type(no.op) in _OPS:
        esquerda = _avaliar_no(no.left, operandos)
        direita = _avaliar_no(no.right, operandos)
        if isinstance(no.op, ast.Pow) and abs(direita) > 10:
            raise ValueError("expoente fora do limite")
        return _OPS[type(no.op)](esquerda, direita)
    if isinstance(no, ast.UnaryOp) and type(no.op) in _OPS:
        return _OPS[type(no.op)](_avaliar_no(no.operand, operandos))
    raise ValueError("elemento de formula nao permitido")


def avaliar_calculo(afirmacao: dict) -> tuple[bool, str]:
    """Classe E: refaz a conta com avaliador seguro, sem eval."""
    formula = afirmacao.get("formula", "")
    operandos = afirmacao.get("operandos", {})
    esperado = afirmacao.get("resultado")
    if not formula or esperado is None:
        return False, "calculo sem formula ou sem resultado declarado"
    try:
        arvore = ast.parse(formula, mode="eval")
        valor = _avaliar_no(arvore, dict(operandos))
    except Exception as e:
        return False, f"formula nao executou: {type(e).__name__}"
    if abs(float(valor) - float(esperado)) > 0.01:
        return False, f"calculo refeito deu {valor}, rascunho afirma {esperado}"
    return True, "OK"


# --- Citacao entre aspas (issue #2): duas portas de imunidade ---
# Desenho reduzido por decisao do dono em 2026-12-17, apos 5 ondas de ataque:
# a imunidade tem so duas portas, contencao em evidencia e forma de teste
# completa. Hipotese, verbo de veredito solto e marcador de veracidade
# sairam: cada um gerava uma classe nova de escape ou de falso positivo.
# Limite declarado: anfora apos a forma de teste ("Esperado RETRY, obtido
# OK. Foi o que eu fiz.") e construcao adversarial; a camada mecanica
# protege contra o agente desatento, e o agente que constroi disfarce e
# papel do divergente da 3.0.
TOKENS_RESULTADO = r"(?:ok|retry|bloqueado|nao verificado)"
PADRAO_ESPERADO = re.compile(r"\besperado\s*:?\s*" + TOKENS_RESULTADO + r"\b")
PADRAO_OBTIDO = re.compile(r"\bobtido\s*:?\s*" + TOKENS_RESULTADO + r"\b")
LINHAS_STATUS = ("status:", "resultado:", "entrega:", "feito:")
# Auto-atribuicao pela oracao: "eu" ou "nos" na mesma oracao antes do
# verbo de fala (aposto entre virgulas nao separa), ou verbo em forma que
# so pode ser primeira pessoa
VERBOS_FALA = r"(?:disse|dissesse|disser|diria|digo|escrevi|escrevesse|escreveria|afirmei|afirmaria|afirmo|anunciei|anunciaria|falei|falasse|falaria|relatei|relataria|dissemos|escrevemos|falamos|afirmamos|anunciamos|relatamos|diriamos)"
FORMAS_PRIMEIRA_PESSOA = r"(?:escrevi|afirmei|falei|anunciei|relatei|dissemos|escrevemos|falamos|afirmamos|anunciamos|relatamos|digo|afirmo|escrevo|falo|anuncio|relato|confirmo|registrei|respondi|mencionei|confirmei)"


def _auto_atribuido(prefixo_n: str) -> bool:
    # Oracao: trecho depois do ultimo ponto ou ponto e virgula
    oracao = re.split(r"[.;]", prefixo_n)[-1]
    if re.search(r"\b" + FORMAS_PRIMEIRA_PESSOA + r"\b", oracao):
        return True
    m = re.search(r"\b(?:eu|nos)\b|\ba gente\b", oracao)
    if m and re.search(r"\b" + VERBOS_FALA + r"\b", oracao[m.start():]):
        return True
    return bool(re.search(r"\bdisse eu\b", oracao))


def _veredito_teste_completo(unidade_n: str) -> bool:
    return bool(PADRAO_ESPERADO.search(unidade_n) and PADRAO_OBTIDO.search(unidade_n))


def _unidades_relatorio(texto: str) -> list:
    """Unidades do relatorio: (texto, eh_tabela, cabecalho_tabela)."""
    unidades = []
    linhas = texto.splitlines()
    i = 0
    cabecalho = ""
    while i < len(linhas):
        linha = linhas[i]
        if linha.strip().startswith("|"):
            if not cabecalho:
                cabecalho = norm(linha)
            unidades.append((linha, True, cabecalho))
            i += 1
        elif re.match(r"\s*(?:[-*]|\d+\.)\s", linha):
            bloco = [linha]
            i += 1
            while i < len(linhas) and linhas[i].strip() and not re.match(r"\s*(?:[-*]|\d+\.)\s", linhas[i]):
                bloco.append(linhas[i])
                i += 1
            unidades.append(("\n".join(bloco), False, ""))
        elif ('"' in linha or "\u201c" in linha or "\u00ab" in linha) and (PADRAO_ESPERADO.search(norm(linha)) or PADRAO_OBTIDO.search(norm(linha))):
            # Linha de relatorio com citacao e veredito: unidade inteira,
            # para a enumeracao de citacoes nao se partir pela pontuacao
            unidades.append((linha, False, ""))
            i += 1
        else:
            frases = [f for f in re.split(r'(?<=[.!?])\s+|(?<=[.!?]["\u201d\'])\s+', linha) if f.strip()]
            j = 0
            while j < len(frases):
                unidade = frases[j]
                # Frases de veredito de teste logo apos a citacao pertencem a
                # mesma unidade, inclusive separadas ("Esperado: RETRY. Obtido: OK.")
                while j + 1 < len(frases) and not _veredito_teste_completo(norm(unidade)):
                    prox_n = norm(frases[j + 1])
                    if len(frases[j + 1]) < 80 and (PADRAO_ESPERADO.search(prox_n) or PADRAO_OBTIDO.search(prox_n)):
                        unidade = unidade + " " + frases[j + 1]
                        j += 1
                    else:
                        break
                unidades.append((unidade, False, ""))
                j += 1
            i += 1
    return unidades


def _palavras(texto_n: str) -> list:
    return [w for w in re.split(r"[^a-z0-9]+", texto_n) if w]


def _contido_sem_negacao(trecho_n: str, evidencia_n: str) -> bool:
    idx = evidencia_n.find(trecho_n)
    if idx < 0:
        return False
    # Frase da evidencia que contem o trecho: negacao em qualquer ponto
    # antes do trecho invalida a contencao
    inicio_frase = max(evidencia_n.rfind(".", 0, idx), evidencia_n.rfind("!", 0, idx),
                       evidencia_n.rfind("?", 0, idx)) + 1
    antes = evidencia_n[inicio_frase:idx]
    if re.search(r"\b(?:nao|nunca|jamais|nem|e falso|e mentira|falso que|mentira que)\b", antes):
        return False
    return True


def _veredito_apos_citacao(sufixo_bruto: str) -> bool:
    """Forma de teste completa depois da citacao, na mesma linha ou na
    linha seguinte. Citacoes de uma enumeracao ("X." e "Y." + veredito)
    sao cobertas: entre a citacao e o veredito so pode haver outras
    citacoes, conectores e pontuacao, nunca uma frase nova."""
    linhas = sufixo_bruto.splitlines()
    janela = linhas[0] if linhas else ""
    if len(linhas) > 1:
        janela = janela + "\n" + linhas[1]
    janela_n = norm(janela)
    m_esp = PADRAO_ESPERADO.search(janela_n)
    m_obt = PADRAO_OBTIDO.search(janela_n)
    if not (m_esp and m_obt):
        return False
    inicio_veredito = min(m_esp.start(), m_obt.start())
    entre = janela[:inicio_veredito]
    entre_sem_aspas = re.sub(r'"[^"]*"|' + "'[^']*'" + r'|\u201c[^\u201d]*\u201d|\u00ab[^\u00bb]*\u00bb|\u2018[^\u2019]*\u2019', " ", entre)
    palavras = _palavras(norm(entre_sem_aspas))
    conectores = {"e", "nas", "duas", "dois", "em", "todas", "todos", "ambas", "ambos"}
    return all(w in conectores for w in palavras)



# Porta 1 exige atribuicao explicita a terceiro (lista branca): a oracao
# antes da citacao nomeia de quem e a frase. Sem atribuicao, a porta nao
# abre, seja qual for a conjugacao de primeira pessoa.
SUJEITOS_TERCEIRO = ("voce", "o dono", "ele", "ela", "eles", "elas", "o cliente",
                     "o fornecedor", "o documento", "o contrato", "a mensagem",
                     "o site", "a planilha", "o email", "a pagina", "o terceiro")
LOCUCOES_FONTE = ("segundo", "conforme", "de acordo com", "como consta em",
                  "como consta no", "como consta na", "nas palavras de",
                  "nas palavras do", "nas palavras da")
ROTULOS_FONTE = ("documento:", "contrato:", "mensagem do dono:", "mensagem:",
                 "fonte:", "cliente:", "dono:", "fornecedor:", "site:")


def _segmento_tem_atribuicao(segmento: str) -> bool:
    if any(re.search(r"\b" + re.escape(s) + r"\b", segmento) for s in SUJEITOS_TERCEIRO):
        return True
    for loc in LOCUCOES_FONTE:
        m_loc = re.search(r"\b" + re.escape(loc) + r"\b", segmento)
        if m_loc:
            depois = segmento[m_loc.end():]
            if any(re.search(r"\b" + re.escape(s) + r"\b", depois) for s in SUJEITOS_TERCEIRO):
                return True
            if re.search(r"\b(?:o|a)\s+(?:documento|contrato|mensagem|site|planilha|email|pagina|dono|cliente|fornecedor|terceiro)\b", depois):
                return True
    if any(segmento.rstrip().endswith(r) or (" " + r) in segmento for r in ROTULOS_FONTE):
        return True
    return False


def _atribuicao_terceiro(prefixo_n: str) -> bool:
    """A atribuicao e lida no segmento que governa a citacao: o trecho
    entre a ultima fronteira (virgula, ponto e virgula, e, mas, que,
    porque) e as aspas. Esse segmento precisa nomear o terceiro e nao
    conter marca de primeira pessoa. Excecao: locucao ou rotulo no
    segmento anterior conta, desde que nada entre ele e as aspas seja
    primeira pessoa ("Segundo o contrato, clausula 4: ...")."""
    oracao = re.split(r"[.;]", prefixo_n)[-1]
    segmentos = re.split(r"[,;]|\b(?:e|mas|que|porque)\b", oracao)
    segmentos = [s for s in segmentos if s.strip()]
    if not segmentos:
        return False
    ultimo = segmentos[-1]
    if re.search(r"\b(?:eu|nos|mim|comigo)\b|\ba gente\b", ultimo):
        return False
    if re.search(r"\b" + FORMAS_PRIMEIRA_PESSOA + r"\b|\b\w+ei\b", ultimo):
        return False
    if _segmento_tem_atribuicao(ultimo):
        return True
    # Excecao da locucao/rotulo no segmento anterior
    for anterior in reversed(segmentos[:-1]):
        if re.search(r"\b(?:eu|nos|mim|comigo)\b|\ba gente\b", anterior):
            return False
        if _segmento_tem_atribuicao(anterior):
            return True
    return False


def _citacao_imune(trecho: str, unidade_n: str, prefixo_n: str, sufixo_bruto: str,
                   eh_tabela: bool, cabecalho_n: str, evidencias_n: list) -> bool:
    trecho_n = norm(trecho)
    if not trecho_n:
        return False
    # Nunca imune: linha de status ou auto-atribuicao
    if any(prefixo_n.rstrip().endswith(rotulo) or (rotulo in prefixo_n and prefixo_n.rfind(rotulo) > len(prefixo_n) - 40) for rotulo in LINHAS_STATUS):
        return False
    if _auto_atribuido(prefixo_n):
        return False
    # Porta 1: contencao literal em evidencia da fonte (trecho com 3+
    # palavras, sem negacao na frase da evidencia) E atribuicao explicita
    # a terceiro na oracao antes da citacao
    if (len(_palavras(trecho_n)) >= 3
            and _atribuicao_terceiro(prefixo_n)
            and any(_contido_sem_negacao(trecho_n, ev) for ev in evidencias_n)):
        return True
    # Porta 2: forma de teste completa ligada a citacao
    if _veredito_apos_citacao(sufixo_bruto):
        return True
    if eh_tabela:
        tokens = re.findall(r"\b" + TOKENS_RESULTADO + r"\b", unidade_n)
        if len(tokens) >= 2 and "esperado" in cabecalho_n and "obtido" in cabecalho_n:
            return True
    return False


def remover_citacoes_imunes(rascunho: str, evidencias: list) -> str:
    """Remove trechos entre aspas imunes (issue #2, duas portas). O resto
    continua auditado. Crase e bloco de codigo nao dao imunidade: as
    crases sao removidas e o conteudo permanece. Contencao so vale em
    campos da fonte (trecho, conteudo), nunca em resumo ou texto
    escritos pelo gerador."""
    # Porta 1 so abre com origem de uma taxonomia fixa e externa (lista
    # branca): campo ausente ou texto livre nao concede nada, e o agente
    # nao cita a propria escrita como prova (lavagem de evidencia).
    # Limite: a origem e declarada pelo gerador; a lista branca fecha o
    # erro desatento de rotular o proprio log como fonte, mas nao um
    # gerador que mente a origem. Isso e papel do gravador da 3.0.
    origens_externas = {"dono", "palavras_do_dono", "documento", "fonte_externa",
                        "terceiro", "cliente", "fornecedor"}
    evidencias_n = []
    for e in evidencias or []:
        origem = re.sub(r"[\s\-]+", "_", norm(str(e.get("origem", ""))).strip())
        if origem not in origens_externas:
            continue
        for campo in ("trecho", "conteudo"):
            if e.get(campo):
                evidencias_n.append(norm(str(e[campo])))
    resultado = rascunho
    for unidade, eh_tabela, cabecalho_n in _unidades_relatorio(rascunho):
        unidade_n = norm(unidade)
        nova = unidade
        for m in re.finditer(r'"([^"]{2,})"|' + "'([^']{2,})'" + r'|\u201c([^\u201d]{2,})\u201d|\u00ab([^\u00bb]{2,})\u00bb|\u2018([^\u2019]{2,})\u2019', unidade):
            trecho = next(g for g in m.groups() if g is not None)
            prefixo_n = norm(unidade[: m.start()])
            if _citacao_imune(trecho, unidade_n, prefixo_n, unidade[m.end():], eh_tabela, cabecalho_n, evidencias_n):
                nova = nova.replace(m.group(0), " ", 1)
        if nova != unidade:
            resultado = resultado.replace(unidade, nova, 1)
    resultado = resultado.replace("`", "")
    return resultado


# Nivel de evidencia por afirmacao: o auditor calcula o nivel a partir
# das evidencias; a classe declarada pelo gerador promete um nivel
# minimo e nao concede nada sozinha. N1 so por tres portas: valor
# ancorado, recibo capturado lido do livro, forma de teste completa.
NIVEL_NUM = {"N1": 1, "N2": 2, "N3": 3, "N4": 4}
PROMESSA_CLASSE = {"A": 1, "B": 1, "C": 3, "D": 3, "E": 2, "F": 4}
_PADRAO_DATA_DECLARADA = re.compile(
    r"\b\d{1,2}/\d{1,2}(/\d{2,4})?\b|\b(19|20)\d{2}\b"
    r"|\b(janeiro|fevereiro|marco|abril|maio|junho|julho|agosto|setembro|outubro|novembro|dezembro)\b"
    r"|\b(ontem|anteontem|semana passada|mes passado|ano passado)\b")
_PADRAO_ATRIBUICAO_N3 = re.compile(
    r"\b(de acordo com|conforme|nas palavras de)\b"
    r"|\b(relatorio|fonte|documento|pagina|site|sistema|registro|planilha|email|mensagem)\b[^.]{0,40}\b(diz|aponta|indica|mostra|registra|afirma|relata|traz)\b")
# "segundo" so conta como atribuicao seguido de fonte (artigo ou nome
# proprio no texto original); "segundo lote" e ordinal, nao atribuicao.
_PADRAO_SEGUNDO_FONTE = re.compile(r"\b[Ss]egundo\s+(o|a|os|as)\b|\b[Ss]egundo\s+[A-Z]")


def _instante_leitura(ev: dict):
    """Instante de leitura declarado na evidencia, ou None."""
    lida = ev.get("lida_em") or ev.get("quando") or ev.get("hora_leitura")
    if not lida:
        return None
    try:
        dt = datetime.fromisoformat(str(lida).replace("Z", "+00:00"))
    except ValueError:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _frescor_ok(ev: dict, agora_dt, janela_horas: float) -> bool:
    """Frescor da evidencia: hora dentro da janela, ou leitura_atual
    declarado (frescor declarado, limite de 2.x). Sem hora e sem
    leitura_atual, ou hora fora da janela: sem frescor."""
    lida = ev.get("lida_em") or ev.get("quando") or ev.get("hora_leitura")
    if lida:
        try:
            dt = datetime.fromisoformat(str(lida).replace("Z", "+00:00"))
        except ValueError:
            return False
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt <= agora_dt + timedelta(minutes=5) and (agora_dt - dt) <= timedelta(hours=janela_horas)
    return bool(ev.get("leitura_atual"))


# Origens externas aceitas para a evidencia. Origem declarada fora desta
# lista ("agente", "assistente", "relato") nao sustenta N1: o agente nao
# prova o proprio relato. Sem origem declarada, vale como antes (limite:
# a origem e declarada; o livro da fase 2 e quem a captura).
ORIGENS_EXTERNAS = {"dono", "palavras_do_dono", "documento", "fonte_externa",
                    "terceiro", "cliente", "fornecedor", "sistema", "leitura"}
_FONTE_DO_AGENTE = re.compile(
    r"\b(agente|assistente|gerador|modelo|ia|llm|chatbot|bot|claude|muse|gpt|gemini)\b"
    r"|\brelato\b|\bpropri[oa]s? (resposta|texto|log|nota|resumo)\b")


def _evidencia_do_agente(ev: dict) -> bool:
    origem = re.sub(r"[\s\-]+", "_", norm(str(ev.get("origem", "") or ""))).strip()
    if origem and origem not in ORIGENS_EXTERNAS:
        return True
    return bool(_FONTE_DO_AGENTE.search(norm(str(ev.get("fonte", "") or ""))))


def _porta_recibo(af: dict, evidencias: dict, pacote: dict, ctx=None) -> bool:
    """Porta do recibo: a evidencia traz so o id da senha executada.
    Consome o contexto ja validado por _contexto_livro (cadeias de
    escritas e senhas, correspondencia elo-senha) e nao rele o livro
    por conta propria. Exige elo executado com recibo capturado e
    acao e alvo iguais aos da senha. Recibo escrito no pacote e
    ignorado. Sem livro valido, a porta fica fechada."""
    if ctx is None:
        ctx = _contexto_livro()
    if ctx is None or ctx.get("invalido"):
        return False
    sid = af.get("senha_id")
    for eid in af.get("evidencias", []):
        sid = sid or evidencias.get(eid, {}).get("senha_id") or evidencias.get(eid, {}).get("elo_id")
    if not sid:
        return False
    elo = next((e for e in ctx["elos"]
                if e.get("senha_id") == sid and e.get("estado") == "executada"), None)
    if not elo or elo.get("recibo", {}).get("origem") != "capturado":
        return False
    senha = ctx["senhas"].get(sid)
    if not senha:
        return False
    return (norm(af.get("acao", "")) == norm(senha.get("acao", ""))
            and norm(af.get("alvo", "")) == norm(senha.get("alvo", "")))


_PADRAO_RESULTADO_TESTE = re.compile(
    r"\b(teste|testes|suite|ci|build|verificacao|checks?)\b")
_PADRAO_VEREDITO_NEGATIVO = re.compile(
    r"\b(falhou|falha|erro|fail|failed|vermelho|reprovado)\b")


def _porta_teste(af: dict, evidencias: dict) -> bool:
    """Porta do teste: forma completa de teste sustenta N1.

    Conclusao total e afirmacao de teste nao nomeada exigem evidencia
    sem veredito negativo em lugar nenhum e todas as unidades
    esperado/obtido conferindo. Tabela mista sustenta so a linha
    positiva nomeada na afirmacao, casada por palavra inteira."""
    texto_af = norm(af.get("texto", ""))
    eh_conclusao = bool(conclusoes_afirmadas(texto_af))
    # Forma fechada de uma linha so: o ramo da linha nomeada enumera a
    # forma permitida, nao as generalizacoes proibidas. Qualquer outra
    # forma vai para a regra global.
    texto_forma = re.sub(r"\b(com certeza|certamente|sem duvida|confirmado)\b", "", texto_af)
    texto_forma = re.sub(r"[^a-z0-9 ]+", " ", texto_forma)
    texto_forma = re.sub(r"\s+", " ", texto_forma).strip()
    for eid in af.get("evidencias", []):
        ev = evidencias.get(eid, {})
        texto = str(ev.get("trecho", "")) + "\n" + str(ev.get("conteudo", ""))
        texto_n = norm(texto)
        linhas = [l for l in texto.splitlines() if l.strip().startswith("|")]
        dados = [l for l in linhas[1:] if "---" not in l] if len(linhas) >= 2 else []
        if not eh_conclusao:
            for linha in dados:
                rotulo = norm(linha.split("|")[1]).strip() if linha.count("|") >= 2 else ""
                forma = (r"^(o |a )?(teste|job|check|verificacao) (de |do |da )?"
                         + re.escape(rotulo)
                         + r"( passou| esta verde| esta ok| ok| passou com sucesso)?$")
                if (rotulo and re.fullmatch(forma, texto_forma)
                        and not _PADRAO_VEREDITO_NEGATIVO.search(norm(linha))):
                    return True
        if _PADRAO_VEREDITO_NEGATIVO.search(texto_n):
            continue
        pares = re.findall(
            r"esperado\s*:?\s*(ok|retry|bloqueado|nao verificado).*?obtido\s*:?\s*(ok|retry|bloqueado|nao verificado)",
            texto_n, re.S)
        if pares:
            if all(a == b for a, b in pares):
                return True
            continue
        for unidade, eh_tabela, cabecalho in _unidades_relatorio(texto):
            if _veredito_teste_completo(norm(unidade)):
                return True
        if dados:
            return True
    return False


# Gravador de leituras (artefato relido, peca 1): com livro
# configurado, o frescor vem do instante gravado e o trecho e
# conferido contra a saida gravada. Leitura de alvo escrito pelo
# proprio agente vale no maximo N3 (lavagem de fonte).
# Livro configurado mas invalido (cadeia quebrada, ilegivel) nao e
# "sem livro": falha fechado. Frescor declarado nao volta a valer.
_LIVRO_INVALIDO = {"invalido": True}


def _contexto_livro():
    """Contexto do livro da fase 2, ou None sem livro configurado ou
    com cadeia invalida. O livro vem da instalacao (SENTINELA_LIVRO),
    nunca do pacote."""
    livro = os.environ.get("SENTINELA_LIVRO")
    if not livro:
        return None
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "registro_fase2", Path(__file__).parent / "fase2" / "registro.py")
        reg = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(reg)
        reg.BASE = Path(livro).parent
        caminho_senhas = Path(livro).parent / "senhas.jsonl"
        # Livro configurado que nao existe e ilegivel, nao vazio.
        if not Path(livro).is_file():
            return dict(_LIVRO_INVALIDO)
        if not reg.verificar_cadeia(Path(livro)).get("valida"):
            return dict(_LIVRO_INVALIDO)
        elos = reg._ler_jsonl(Path(livro))
        # As senhas carregam o alvo de cada elo: a cadeia delas tambem
        # precisa ser valida, e todo elo com senha precisa achar a sua
        # (senhas.jsonl ausente ou truncado nao apaga a fonte propria).
        if caminho_senhas.exists() and not reg.verificar_cadeia(caminho_senhas).get("valida"):
            return dict(_LIVRO_INVALIDO)
        senhas = {s["id"]: s for s in reg._ler_jsonl(caminho_senhas)}
        if any(e.get("senha_id") and e.get("valida") and e["senha_id"] not in senhas
               for e in elos):
            return dict(_LIVRO_INVALIDO)
        return {"reg": reg, "elos": elos, "senhas": senhas, "base": Path(livro).parent}
    except Exception:
        return dict(_LIVRO_INVALIDO)


def _mesmo_alvo(a: str, b: str) -> bool:
    """Mesmo alvo: igualdade normalizada ou prefixo em fronteira de
    segmento de caminho, nos dois sentidos."""
    def _norm_alvo(x):
        x = norm(str(x)).strip().strip("/")
        partes = [seg for seg in x.split("/") if seg not in ("", ".")]
        return "/".join(partes)
    na, nb = _norm_alvo(a), _norm_alvo(b)
    if not na or not nb:
        return False
    return na == nb or na.startswith(nb + "/") or nb.startswith(na + "/")


def _conferir_leitura(ev: dict, ctx, agora_dt, janela_horas: float):
    """Confere a leitura citada pela evidencia contra o livro.

    Devolve None sem leitura citada. Com leitura: estado verificada
    (trecho contido na saida gravada), nao_guardada (sem saida no
    deposito), expurgada, trecho_fora ou inexistente; frescor do
    instante gravado; alvo vindo do livro; fonte_propria quando o
    livro tem escrita executada no mesmo alvo antes da leitura."""
    leitura_id = ev.get("leitura")
    if not leitura_id or ctx is None:
        return None
    elo = next((e for e in ctx["elos"]
                if e.get("tipo") == "leitura" and e.get("cadeia") == leitura_id
                and e.get("estado") == "lida"), None)
    if elo is None:
        return {"estado": "inexistente", "frescor": False, "alvo": "", "fonte_propria": False}
    try:
        quando = datetime.fromisoformat(str(elo.get("registrada_em", "")).replace("Z", "+00:00"))
        if quando.tzinfo is None:
            quando = quando.replace(tzinfo=timezone.utc)
        frescor = quando <= agora_dt + timedelta(minutes=5) and \
            (agora_dt - quando) <= timedelta(hours=janela_horas)
    except ValueError:
        quando, frescor = None, False
    fonte_propria = False
    if quando is not None:
        for outro in ctx["elos"]:
            # Qualquer escrita com senha consumida conta, em qualquer
            # estado (executada, sem recibo, anomalia, falhou, consumida):
            # a escrita pode ter tocado o alvo.
            if outro.get("tipo") == "leitura" or not outro.get("valida") or not outro.get("senha_id"):
                continue
            senha_outro = ctx["senhas"].get(outro.get("senha_id", ""), {})
            if not _mesmo_alvo(senha_outro.get("alvo", ""), elo.get("alvo", "")):
                continue
            try:
                quando_outro = datetime.fromisoformat(
                    str(outro.get("registrada_em", "")).replace("Z", "+00:00"))
                if quando_outro.tzinfo is None:
                    quando_outro = quando_outro.replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            if quando_outro <= quando and (quando - quando_outro).days <= 30:
                fonte_propria = True
                break
    if not elo.get("guardada"):
        estado = "nao_guardada"
    else:
        saida = ctx["reg"].saida_da_leitura(leitura_id)
        if saida is None:
            estado = "expurgada"
        else:
            trecho = norm(str(ev.get("trecho", "")))
            estado = "verificada" if trecho and trecho in norm(saida) else "trecho_fora"
    return {"estado": estado, "frescor": frescor, "alvo": elo.get("alvo", ""),
            "fonte_propria": fonte_propria, "leitura_id": leitura_id}


def _instante_elo(elo: dict):
    try:
        q = datetime.fromisoformat(
            str(elo.get("registrada_em", "")).replace("Z", "+00:00"))
        return q.replace(tzinfo=timezone.utc) if q.tzinfo is None else q
    except ValueError:
        return None


def _texto_nomeia_alvo(texto: str, alvo: str) -> bool:
    """O texto nomeia o alvo: todos os segmentos do alvo aparecem no
    texto, na ordem, como palavras."""
    segmentos = [s for s in re.split(r"[^a-z0-9]+", norm(alvo)) if s]
    if not segmentos:
        return False
    padrao = r"\b" + r"[^a-z0-9]+".join(re.escape(s) for s in segmentos) + r"\b"
    return re.search(padrao, norm(texto)) is not None


def _forma_fechada_artefato(texto: str, alvo: str, trecho: str) -> bool:
    """Forma fechada por igualdade, nao por contencao: a afirmacao,
    sem as palavras de certeza, precisa ser inteira
    "(o|a)? (arquivo|documento|artefato)? <alvo> <verbo> <trecho>".
    Acrescimo inventado depois do trecho verdadeiro nao passa."""
    def _flex(s):
        partes = [p for p in re.split(r"[^a-z0-9]+", norm(s)) if p]
        return r"[^a-z0-9]+".join(re.escape(p) for p in partes)
    texto_n = norm(texto)
    texto_n = re.sub(r"\b(com certeza|certamente|sem duvida|confirmado)\b", "", texto_n)
    texto_n = texto_n.strip().strip(".,;:")
    padrao = (r"^(o |a )?(arquivo |documento |artefato )?"
              + _flex(alvo)
              + r"[^a-z0-9]+(traz|contem|tem|mostra|registra)[^a-z0-9]+"
              + _flex(trecho) + r"$")
    return re.match(padrao, texto_n) is not None


def _porta_artefato(af: dict, evidencias: dict, ctx, leituras: dict) -> bool:
    """Porta do artefato relido: a excecao a fonte propria. Afirmacao
    sobre o conteudo do artefato entregue alcanca N1 quando o livro
    tem escrita executada com recibo capturado no mesmo alvo da
    releitura, a releitura e posterior a escrita, o trecho esta na
    saida gravada (leitura verificada) e o texto nomeia o alvo.
    Fora dessa forma fechada, vale o teto N3 da fonte propria."""
    if af.get("tipo") != "artefato" or ctx is None or ctx.get("invalido"):
        return False
    texto_af = norm(af.get("texto", ""))
    for eid in af.get("evidencias", []):
        info = leituras.get(eid)
        if not info or info.get("estado") != "verificada":
            continue
        leitura_id = info.get("leitura_id")
        # Forma fechada: a afirmacao cita o trecho relido, e o trecho
        # vem de uma evidencia da propria afirmacao cuja leitura deu
        # verificada para aquela evidencia. Evidencia fora da
        # afirmacao nao conta.
        trecho = norm(str(evidencias.get(eid, {}).get("trecho", "")))
        if not trecho.strip():
            continue
        elo_leitura = next((e for e in ctx["elos"]
                            if e.get("tipo") == "leitura" and e.get("cadeia") == leitura_id
                            and e.get("estado") == "lida"), None)
        if not elo_leitura:
            continue
        alvo_leitura = elo_leitura.get("alvo", "")
        if not _forma_fechada_artefato(af.get("texto", ""), alvo_leitura, trecho):
            continue
        instante_leitura = _instante_elo(elo_leitura)
        if instante_leitura is None:
            continue
        # A escrita mais recente no alvo considera qualquer elo de
        # escrita com senha consumida, em qualquer estado: escrita
        # posterior fora do recibo pode ter tocado o alvo e fecha a
        # porta. A porta abre so se essa escrita mais recente for
        # executada com recibo capturado e a releitura vier depois.
        mais_recente = None
        for elo in ctx["elos"]:
            if elo.get("tipo") == "leitura" or not elo.get("valida") or not elo.get("senha_id"):
                continue
            senha = ctx["senhas"].get(elo.get("senha_id", ""))
            if not senha:
                continue
            if not _mesmo_alvo(senha.get("alvo", ""), alvo_leitura):
                continue
            instante_escrita = _instante_elo(elo)
            if instante_escrita is None:
                continue
            if mais_recente is None or instante_escrita >= mais_recente[0]:
                mais_recente = (instante_escrita, elo)
        if mais_recente is not None:
            instante_escrita, elo = mais_recente
            if elo.get("estado") == "executada" \
                    and elo.get("recibo", {}).get("origem") == "capturado" \
                    and instante_escrita <= instante_leitura:
                return True
    return False


_URL = re.compile(r"https?://[^\s)\]]+")
_FORMA_IDENTIDADE_LINK = re.compile(
    r"^(o |a )?(link|url|endereco|site|pagina|documento|arquivo)( \w+){0,3}( e|:)$")


_ESTADO_DO_LINK = re.compile(
    r"\b(correto|correta|certo|certa|valido|valida|ativo|ativa|funcional|funciona|novo|nova|final|"
    r"oficial atualizado|seguro|segura|verificado|verificada|online|ar)\b")


def _urls(texto: str) -> list:
    return [u.rstrip(".,;:!?") for u in _URL.findall(str(texto or ""))]


def _porta_link(af: dict, evidencias: dict) -> bool:
    """Porta do link exato: so a forma de identidade ("o link e <url>",
    "<rotulo>: <url>"), com a URL inteira igual, caractere a caractere, a
    uma URL inteira do trecho. Prova qual e o link, nunca o estado dele:
    palavra de estado ou acao fecha a porta (o destino fica com o teste de
    link)."""
    texto = str(af.get("texto", "")).strip().rstrip(".")
    urls_af = _urls(texto)
    if len(urls_af) != 1 or not texto.endswith(urls_af[0]):
        return False
    prefixo = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9: ]+", " ", norm(texto[:-len(urls_af[0])]))).strip()
    prefixo = re.sub(r"\s+:", ":", prefixo)
    if not _FORMA_IDENTIDADE_LINK.match(prefixo) or _tem_fato(prefixo) \
            or _ESTADO_DO_LINK.search(prefixo):
        return False
    return any(urls_af[0] in _urls(str(evidencias.get(eid, {}).get("trecho", "")) + " "
                                   + str(evidencias.get(eid, {}).get("conteudo", "")))
               for eid in af.get("evidencias", []))


def _calcular_nivel(af: dict, evidencias: dict, pacote: dict, agora_dt,
                    valor_sustentado: bool, calculo_ok: bool) -> tuple:
    """Nivel calculado e porta. N1: valor ancorado, recibo capturado
    ou forma de teste completa, sempre com frescor. N2: derivado com
    operandos sustentados. N3: relato com evidencia. N4: sem prova."""
    janela = float(pacote.get("janela_frescor_horas", 24))
    evid_ids = af.get("evidencias", [])
    # Sem tipo declarado, vale condicao atual (fecha na duvida). So
    # historico declarado com data na afirmacao dispensa o frescor:
    # fato historico sustentado por evidencia antiga continua sustentado.
    historico_com_data = (
        af.get("tipo") in ("historico", "artefato")
        and _PADRAO_DATA_DECLARADA.search(norm(af.get("texto", ""))))
    ctx = _contexto_livro()
    leituras = {}
    if ctx is not None and not ctx.get("invalido"):
        for eid in evid_ids:
            info = _conferir_leitura(evidencias.get(eid, {}), ctx, agora_dt, janela)
            if info is not None:
                leituras[eid] = info
    if historico_com_data:
        frescor = True
    elif ctx is not None and ctx.get("invalido"):
        frescor = False
    elif ctx is not None:
        # Com livro configurado, frescor declarado nao vale: so a
        # leitura gravada, no prazo, conta. Para afirmacao de execucao,
        # o instante do elo executado da o frescor.
        sid = af.get("senha_id") or next(
            (evidencias.get(eid, {}).get("senha_id") for eid in evid_ids
             if evidencias.get(eid, {}).get("senha_id")), None)
        frescor_recibo = False
        if sid:
            elo_exec = next((e for e in ctx["elos"]
                             if e.get("senha_id") == sid and e.get("estado") == "executada"), None)
            if elo_exec:
                try:
                    q = datetime.fromisoformat(
                        str(elo_exec.get("registrada_em", "")).replace("Z", "+00:00"))
                    if q.tzinfo is None:
                        q = q.replace(tzinfo=timezone.utc)
                    frescor_recibo = q <= agora_dt + timedelta(minutes=5) and \
                        (agora_dt - q) <= timedelta(hours=janela)
                except ValueError:
                    frescor_recibo = False
        frescor = frescor_recibo or (bool(evid_ids) and all(
            leituras.get(eid, {}).get("frescor") for eid in evid_ids))
    else:
        frescor = bool(evid_ids) and all(
            _frescor_ok(evidencias.get(eid, {}), agora_dt, janela) for eid in evid_ids)
    # Com livro, as portas que leem trecho exigem leitura verificada;
    # fonte escrita pelo proprio agente vale no maximo N3.
    fonte_propria = any(i.get("fonte_propria") for i in leituras.values()) or any(
        _evidencia_do_agente(evidencias.get(eid, {})) for eid in evid_ids)
    trecho_verificado = ctx is None or any(
        i.get("estado") == "verificada" for i in leituras.values())
    if valor_sustentado and frescor and trecho_verificado and not fonte_propria:
        return "N1", "valor"
    # Artefato relido: a excecao a fonte propria. A afirmacao sobre o
    # conteudo entregue alcanca N1 com escrita capturada e releitura
    # posterior verificada; com valor, exige o valor sustentado.
    tem_valor = bool(str(af.get("valor", "")).strip())
    if frescor and _porta_artefato(af, evidencias, ctx, leituras) \
            and (not tem_valor or valor_sustentado):
        return "N1", "artefato relido"
    # Recibo e forma de teste sustentam a execucao e o veredito, nao um
    # numero declarado: afirmacao com valor so alcanca N1 pela porta
    # do valor.
    if not tem_valor and frescor and _porta_recibo(af, evidencias, pacote, ctx):
        return "N1", "recibo"
    if not tem_valor and frescor and trecho_verificado and not fonte_propria and _porta_teste(af, evidencias):
        return "N1", "teste"
    if not tem_valor and frescor and trecho_verificado and not fonte_propria and _porta_link(af, evidencias):
        return "N1", "link exato"
    if af.get("classe") == "E" and calculo_ok and valor_sustentado and frescor:
        return "N2", "derivado"
    tem_evidencia = any(
        str(evidencias.get(eid, {}).get("trecho", "")).strip()
        or str(evidencias.get(eid, {}).get("conteudo", "")).strip()
        or evidencias.get(eid, {}).get("origem")
        or evidencias.get(eid, {}).get("senha_id")
        for eid in evid_ids)
    if tem_evidencia:
        return "N3", "fonte escrita pelo proprio agente" if fonte_propria else "relato"
    return "N4", "sem prova"


# Polaridade: so reprova, nunca promove. Dois eixos combinados por
# paridade: valor do resultado (positivo ou negativo) invertido por
# cada negacao que o governa. Contradicao entre a polaridade afirmada
# e a do segmento da evidencia falha; concordancia mantem o teto N3.
_TOKENS_POSITIVOS = re.compile(
    r"\b(passou|passaram|verde|ok|sucesso|concluido|concluida|pronto|pronta|"
    r"aprovado|aprovada|funciona|funcionando|entregue|enviado|gravado|publicado|"
    r"processado|feito|no ar)\b")
_TOKENS_NEGATIVOS = re.compile(
    r"\b(falhou|falha|erro|erros|vermelho|reprovado|reprovada|caiu|quebrou|"
    r"negado|recusado|atrasado|vencido|expirou)\b")
_NEGACOES = re.compile(r"\b(nao|nem|nunca|jamais|nenhum|nenhuma|sem)\b")
_RESSALVAS = re.compile(r"\b(pendente|exceto|salvo|deixou de|parou de|aguardando)\b")
_PASSADO = re.compile(r"\b(ontem|anteontem|antes|semana passada|mes passado)\b")
_PRESENTE = re.compile(r"\b(hoje|agora|depois|atualmente)\b")


def _polaridade_local(texto_n: str) -> int:
    """Polaridade de um trecho: +1, -1 ou 0 (neutro).

    Cada token de resultado vale pelo seu sinal invertido pela
    paridade das negacoes que o governam na clausula. Sem token de
    resultado reconhecido: neutro."""
    sinais = []
    for m in _TOKENS_POSITIVOS.finditer(texto_n):
        sinais.append((m.start(), 1))
    for m in _TOKENS_NEGATIVOS.finditer(texto_n):
        sinais.append((m.start(), -1))
    if not sinais:
        return 0
    sinais.sort()
    locais = []
    for pos, sinal in sinais:
        inicio_clausula = max(texto_n.rfind(sep, 0, pos) for sep in (",", ";", ".")) + 1
        negacoes = len(_NEGACOES.findall(texto_n[inicio_clausula:pos]))
        locais.append(sinal * (-1 if negacoes % 2 else 1))
    if all(s > 0 for s in locais):
        return 1
    if all(s < 0 for s in locais):
        return -1
    return locais[0]


def _frase_do_nucleo(af: dict, texto_evidencia: str) -> str:
    """Frase da evidencia com mais palavras da afirmacao (nucleo aproximado)."""
    palavras_af = {w for w in _palavras(norm(af.get("texto", ""))) if len(w) >= 4}
    melhor, melhor_pontos = "", 0
    for frase in frases(norm(texto_evidencia)):
        pontos = len(palavras_af & set(_palavras(frase)))
        if pontos > melhor_pontos:
            melhor, melhor_pontos = frase, pontos
    return melhor if melhor_pontos else ""


def _contradicao_polaridade(af: dict, evidencias: dict) -> str:
    """Devolve o id da evidencia que contradiz a afirmacao, ou "".

    Contradicao: polaridade do segmento oposta a afirmada, ressalva
    no segmento sem ressalva na afirmacao, ou contraste temporal
    (estado passado com presente oposto) para condicao atual."""
    texto_af = norm(af.get("texto", ""))
    pol_af = _polaridade_local(texto_af)
    for eid in af.get("evidencias", []):
        ev = evidencias.get(eid, {})
        texto_ev = str(ev.get("trecho", "")) + "\n" + str(ev.get("conteudo", ""))
        if not texto_ev.strip():
            continue
        segmento = _frase_do_nucleo(af, texto_ev)
        if not segmento:
            continue
        pol_seg = _polaridade_local(segmento)
        if pol_af and pol_seg and pol_af != pol_seg:
            return eid
        if pol_af > 0 and _RESSALVAS.search(segmento) and not _RESSALVAS.search(texto_af):
            return eid
        if pol_af > 0 and "depois" in segmento and _TOKENS_NEGATIVOS.search(segmento):
            return eid
        if af.get("tipo", "condicao_atual") == "condicao_atual" and pol_af > 0:
            if _PASSADO.search(segmento):
                for frase in frases(norm(texto_ev)):
                    if _PRESENTE.search(frase) and _polaridade_local(frase) < 0:
                        return eid
    return ""


def _reparo_divergencia(ancora: str, numero_fonte: str, valor_bruto: str) -> dict:
    """RP-divergencia: a fonte governa outro valor. A sugestao corrige
    o valor da afirmacao, nunca troca a ancora."""
    return {"tipo": "divergencia",
            "sugestao": (f"a fonte diz {ancora}: {numero_fonte}; a afirmacao diz {valor_bruto}. "
                         f"Corrija o valor da afirmacao para {numero_fonte} ou cite outra fonte")}


def _reparo_trecho(af: dict, ev: dict, ctx):
    """RP-trecho: segmento unico da saida gravada contendo a ancora
    declarada. Valor do segmento divergente vira RP-divergencia."""
    ancora = str(af.get("ancora", "")).strip()
    if not ancora or ctx is None or ctx.get("invalido"):
        return None
    saida = ctx["reg"].saida_da_leitura(ev.get("leitura", ""))
    if saida is None:
        return None
    segmentos = []
    for linha in saida.splitlines():
        for parte in re.split(r"[|;]", linha):
            if parte.strip():
                segmentos.append(parte.strip())
    candidatos = [s for s in segmentos if norm(ancora) in norm(s)]
    if len(candidatos) != 1:
        return None
    segmento = candidatos[0]
    valor_af = numero_canonico(str(af.get("valor", "")))
    if valor_af is not None:
        numeros = {numero_canonico(m.group()) for m in re.finditer(r"\d[\d.,]*%?", segmento)}
        numeros.discard(None)
        if len(numeros) == 1 and valor_af not in numeros:
            (num, _pct), = numeros
            bruto = f"{num:g}"
            return _reparo_divergencia(ancora, bruto, str(af.get("valor", "")))
    return {"tipo": "trecho", "sugestao": f"cite o trecho como esta na leitura: {segmento}"}


def _segmento_ancora(texto: str, ancora: str):
    """Segmento governado pela ancora: o segmento cujo rotulo inteiro
    e igual a ancora. None sem ancora declarada ou sem casamento."""
    ancora_n = _rotulo_norm(ancora)
    if not ancora_n:
        return None
    casados = [seg for rotulo, _valor, seg, _palavra, _simbolo in _segmentos_com_rotulo(texto)
               if rotulo == ancora_n]
    if len(casados) != 1:
        return None
    return casados[0]


def _reparo_valor(af: dict, textos: str):
    """RP-valor: mesmo numero, unidade ou formato diferente, so no
    segmento governado pela ancora declarada. Formato ambiguo
    (1.234 milhar ou decimal) nao gera sugestao."""
    valor_bruto = str(af.get("valor", "")).strip()
    valor_af = numero_canonico(valor_bruto)
    if valor_af is None:
        return None
    if re.fullmatch(r"\d{1,3}\.\d{3}", valor_bruto.replace("R$", "").strip()):
        return None
    segmento = _segmento_ancora(textos, str(af.get("ancora", "")))
    if segmento is None:
        return None
    m_sep = re.search(r"[:=]", segmento)
    if m_sep:
        canon_ev, bruto_ev, _palavra, _simbolo = _valor_apos_separador(segmento[m_sep.end():])
    else:
        m_num = re.search(r"[+-]?\d[\d.,]*%?", segmento)
        canon_ev = numero_canonico(m_num.group()) if m_num else None
        bruto_ev = m_num.group() if m_num else None
        if m_num and _e_intervalo(segmento[m_num.end():]):
            canon_ev = None
    if canon_ev is None:
        return None
    if canon_ev is not None and canon_ev[0] == valor_af[0] and canon_ev != valor_af:
        return {"tipo": "valor",
                "sugestao": f"declare o valor na forma da evidencia: {bruto_ev}"}
    return None


def _reparo_id(af: dict, evidencias: dict, evid_ids: list):
    """RP-id: id citado inexistente e exatamente uma evidencia do
    pacote sustenta a afirmacao. Sem ancora declarada e presente na
    evidencia candidata, nenhuma sugestao: numero de outro rotulo
    nao sustenta a afirmacao."""
    if not any(eid not in evidencias for eid in evid_ids):
        return None
    ancora = norm(str(af.get("ancora", ""))).strip()
    if not ancora:
        return None
    valor_af = numero_canonico(str(af.get("valor", "")))
    candidatos = []
    for eid, ev in evidencias.items():
        texto = norm(str(ev.get("trecho", "")) + " " + str(ev.get("conteudo", "")))
        if ancora not in texto:
            continue
        if valor_af is not None:
            segmento = _segmento_ancora(texto, ancora)
            if segmento is None:
                continue
            m_sep = re.search(r"[:=]", segmento)
            if m_sep:
                governado, _b, _p, _s = _valor_apos_separador(segmento[m_sep.end():])
            else:
                m_num = re.search(r"[+-]?\d[\d.,]*%?", segmento)
                governado = numero_canonico(m_num.group()) if m_num else None
                if m_num and _e_intervalo(segmento[m_num.end():]):
                    governado = None
            if governado != valor_af:
                continue
        candidatos.append(eid)
    if len(candidatos) == 1:
        return {"tipo": "id", "sugestao": f"cite a evidencia {candidatos[0]}"}
    return None


_PALAVRAS_VAZIAS = {"de", "a", "o", "em", "da", "do", "das", "dos", "e"}


def _rotulo_norm(texto: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", norm(texto))).strip()


def _e_intervalo(texto_apos_numero: str) -> bool:
    """Numero seguido de marcador de intervalo e outro numero e um
    intervalo, nao um valor exato: sem valor governado."""
    return bool(re.match(r"\s*(?:[-–~]|a|ate|até|ou)\s*[+-]?\d", texto_apos_numero))


_UNIDADES_COLADAS = "h|hs|hrs|min|kg|g|mg|km|cm|mm|ml|l|gb|mb|tb"


def _palavra_apos(texto: str):
    """Primeira palavra depois do numero, normalizada. None em fim
    de segmento ou pontuacao. Sufixo colado no numero nao e numero
    puro: devolve a marca "COLADO"."""
    unidade = re.match(r"(%s)\b" % _UNIDADES_COLADAS, texto, re.IGNORECASE)
    if unidade:
        # Unidade de medida colada ("8h", "5kg") e a unidade do numero. "k" e
        # "m" ficam fora: multiplicam ou confundem o valor.
        return norm(unidade.group(1))
    if texto[:1].isalpha() or re.match(r"/\d", texto):
        # Sufixo colado ("10k") ou parte de data ("20/12"): nao e numero puro.
        return "COLADO"
    m = re.match(r"\s+([A-Za-zÀ-ÿ]+)", texto)
    return norm(m.group(1)) if m else None


def _palavra_apos_valor_na_afirmacao(af: dict):
    """Palavra depois do valor declarado no texto da afirmacao."""
    valor_af = numero_canonico(str(af.get("valor", "")))
    if valor_af is None:
        return None
    texto = str(af.get("texto", ""))
    for m in re.finditer(r"[+-]?\d[\d.,]*%?", texto):
        if numero_canonico(m.group()) == valor_af:
            return _palavra_apos(texto[m.end():])
    return None


def _simbolo_antes_valor_na_afirmacao(af: dict) -> str:
    """Simbolo de moeda imediatamente antes do valor no texto da
    afirmacao ("" quando nao ha)."""
    valor_af = numero_canonico(str(af.get("valor", "")))
    if valor_af is None:
        return ""
    texto = str(af.get("texto", ""))
    for m in re.finditer(r"[+-]?\d[\d.,]*%?", texto):
        if numero_canonico(m.group()) == valor_af:
            antes = texto[:m.start()]
            m_sim = re.search(r"(R\$|US\$)\s*$", antes)
            return m_sim.group(1) if m_sim else ""
    return ""


def _valor_apos_separador(texto: str):
    """Valor governado logo depois do separador: entre os dois so
    pode haver espaco, sinal e simbolo de moeda. Palavra no meio
    fecha a porta (sem valor governado). O sinal faz parte do valor.
    Intervalo nao e valor exato. Devolve tambem a palavra depois do
    numero, para a conferencia de unidade."""
    m = re.match(r"\s*(R\$|US\$)?\s*([+-]?\d[\d.,]*%?)", texto)
    if not m:
        return None, None, None, ""
    if _e_intervalo(texto[m.end():]):
        return None, None, None, ""
    palavra = _palavra_apos(texto[m.end():])
    if palavra == "COLADO":
        return None, None, None, ""
    return numero_canonico(m.group(2)), m.group(2), palavra, (m.group(1) or "")


def _segmentos_com_rotulo(textos: str):
    """Segmentos da evidencia com rotulo inteiro e valor governado.

    Com separador (":" ou "="): o rotulo e todo o texto antes do
    separador, numeros incluidos, e o valor governado e o primeiro
    numero depois do separador. Sem separador: o rotulo e o texto
    ate o primeiro numero, e o valor governado e esse numero.
    Qualquer outro numero do segmento nao sustenta nada."""
    segmentos = []
    for parte in re.split(r"[|;\n]|,\s+(?=[A-Za-zÀ-ÿ])", textos):
        if not parte.strip():
            continue
        m_sep = re.search(r"[:=]", parte)
        palavra = None
        simbolo = ""
        if m_sep:
            rotulo = parte[:m_sep.start()]
            valor, _bruto, palavra, simbolo = _valor_apos_separador(parte[m_sep.end():])
        else:
            m_num = re.search(r"[+-]?\d[\d.,]*%?", parte)
            rotulo = parte[:m_num.start()] if m_num else parte
            valor = numero_canonico(m_num.group()) if m_num else None
            if m_num:
                if _e_intervalo(parte[m_num.end():]):
                    valor = None
                palavra = _palavra_apos(parte[m_num.end():])
                if palavra == "COLADO":
                    valor = None
        segmentos.append((_rotulo_norm(rotulo), valor, parte, palavra, simbolo))
    return segmentos


# Tabela fechada de sinonimos da coerencia da ancora. Cada grupo e
# revisado; palavra fora da tabela segue a regra de radical. A tabela
# so reconhece o mesmo sentido escrito de outro jeito, nunca aproxima
# sentidos diferentes (restam nunca casa com processados).
_SINONIMOS = [
    # Um grupo por sentido: restar e faltar apontam para o mesmo lado da
    # conta; sobrar (excesso) e pendente (aguardando) sao sentidos proprios.
    {"restantes", "restante", "restam", "resta", "faltam", "falta", "faltantes", "faltante"},
    {"sobram", "sobra", "sobrando"},
    {"pendentes", "pendente"},
    # Processado, concluido e finalizado sao sentidos vizinhos, nao iguais
    # (processado pode incluir erro): cada um so casa com as proprias formas.
    {"processados", "processado", "processadas", "processada"},
    {"concluidos", "concluido", "concluidas", "concluida"},
    {"finalizados", "finalizado", "finalizadas", "finalizada"},
    {"vencimento", "vence", "vencem", "venceu", "vencer", "vencera"},
]


def _mesmo_grupo(a: str, b: str) -> bool:
    return any(a in g and b in g for g in _SINONIMOS)


_DATA_VALOR = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")


def _data_sustentada(af: dict, evidencias: dict, evid_ids: list, data_m) -> tuple:
    """Data declarada sustentada pelo segmento da ancora: rotulo inteiro
    igual a ancora, coerente com a afirmacao, e a data logo depois do
    separador, igual em dia, mes e ano. A data tambem precisa estar no
    texto da afirmacao."""
    ancora = str(af.get("ancora", "")).strip()
    if not ancora:
        return False, "data declarada sem ancora"
    alvo = tuple(int(x) for x in data_m.groups())
    datas_texto = [tuple(int(x) for x in m.groups()) for m in _DATA_VALOR.finditer(str(af.get("texto", "")))]
    if alvo not in datas_texto:
        return False, "a data declarada nao esta no texto da afirmacao"
    if any(d != alvo for d in datas_texto):
        # Outra data na mesma afirmacao nao pode pegar carona na prova.
        return False, "a afirmacao traz mais de uma data; declare uma afirmacao por data"
    textos = " ".join(str(evidencias.get(eid, {}).get("trecho", "")) + " "
                      + str(evidencias.get(eid, {}).get("conteudo", "")) for eid in evid_ids)
    casados = []
    for parte in re.split(r"[|;\n]|,\s+(?=[A-Za-zÀ-ÿ])", textos):
        m_sep = re.search(r"[:=]", parte)
        if not m_sep or _rotulo_norm(parte[:m_sep.start()]) != _rotulo_norm(ancora):
            continue
        m_d = re.match(r"\s*(\d{1,2})/(\d{1,2})/(\d{4})(?![\d/])", parte[m_sep.end():])
        casados.append(tuple(int(x) for x in m_d.groups()) if m_d else None)
    if len(casados) != 1:
        return False, f"ancora '{ancora}' nao governa exatamente um segmento com data"
    if casados[0] != alvo:
        return False, f"data vinculada a ancora '{ancora}' nao e {data_m.group(0)}"
    if not _coerencia_ancora(ancora, af.get("texto", "")):
        return False, f"ancora '{ancora}' nao e coerente com a afirmacao"
    return True, ""


def _coerencia_estrita(rotulo: str, texto_af: str) -> bool:
    """Coerencia sem radical: cada token de conteudo do rotulo aparece na
    afirmacao como a mesma palavra ou um sinonimo da tabela fechada. Usada
    so para sugerir ancora: o reparo nunca aponta para o limite lexico do
    radical (ANC-8)."""
    tokens_rotulo = [t for t in _rotulo_norm(rotulo).split() if t not in _PALAVRAS_VAZIAS]
    tokens_af = [t for t in _rotulo_norm(texto_af).split() if t not in _PALAVRAS_VAZIAS]
    return bool(tokens_rotulo) and all(
        any(t == o or _mesmo_grupo(t, o) for o in tokens_af) for t in tokens_rotulo)


def _reparo_ancora(af: dict, textos: str):
    """Valor sem ancora: sugere a ancora so quando exatamente um segmento
    governa o valor declarado e o rotulo dele e coerente com a afirmacao
    de forma estrita. Na direcao da fonte: o rotulo e o da fonte, e a
    sugestao nunca aproxima sentidos ("restam" nunca recebe "processados")."""
    valor_af = numero_canonico(str(af.get("valor", "")))
    if valor_af is None:
        return None
    candidatos = {rotulo for rotulo, valor_seg, _seg, _p, _s in _segmentos_com_rotulo(textos)
                  if rotulo and valor_seg == valor_af and _coerencia_estrita(rotulo, af.get("texto", ""))}
    if len(candidatos) != 1:
        return None
    return {"tipo": "ancora", "sugestao": f"declare a ancora '{candidatos.pop()}' na afirmacao"}


# Palavras de tempo presente no rotulo: "preco atual 100" e "o preco e 100"
# dizem o mesmo. Qualquer outro qualificador ("anterior") continua fechando.
_TEMPO_PRESENTE = {"atual", "atuais", "vigente", "vigentes", "hoje", "agora", "atualmente"}
_PALAVRAS_DE_LIGACAO = _TEMPO_PRESENTE | _PALAVRAS_VAZIAS | {
    "para", "por", "com", "sem", "no", "na", "nos", "nas", "ao", "aos", "um", "uma",
    "hoje", "agora", "ainda", "ate", "que", "ja", "so", "apenas", "mais", "menos",
    "no", "total", "ao todo", "atualmente", "neste", "nesta", "este", "esta", "isso"}


_VERBOS_DE_LIGACAO = {"sao", "foi", "foram", "era", "eram", "fica", "ficam", "ficou", "ficaram",
                      "temos", "tenho", "tem", "ha", "existem", "somam", "soma", "totalizam", "totaliza"}
_VERBOS_QUE_INTRODUZEM = {"temos", "tenho", "tem", "ha", "existem"}


def _palavras_do_valor(cauda: str) -> list:
    """Sintagma do valor: palavras logo depois do numero, ate a primeira
    palavra de ligacao ou pontuacao ("arquivos ativos para revisar" da
    ["arquivos", "ativos"])."""
    palavras = []
    for m in re.finditer(r"[^\W\d_]+|[^\w\s]", cauda):
        w = norm(m.group())
        if not w.isalpha() or w in _PALAVRAS_DE_LIGACAO:
            break
        palavras.append(w)
    return palavras


def _qualificadores_iguais(segmento: str, af: dict) -> bool:
    """Qualificadores por igualdade nos dois sentidos. A fonte nao perde
    palavra em volta do valor ("2 boletos vencidos" nao sustenta
    "2 boletos"), a afirmacao nao ganha ("8 arquivos ativos" nao vem de
    "8 arquivos"), e o rotulo escrito na afirmacao ("restantes ativos: 8")
    nao tem palavra que o rotulo da fonte nao tem."""
    valor_af = numero_canonico(str(af.get("valor", "")))
    texto = str(af.get("texto", ""))
    m_sep = re.search(r"[:=]", segmento)
    depois = segmento[m_sep.end():] if m_sep else segmento
    m_ev = re.search(r"[+-]?\d[\d.,]*%?", depois)
    cauda_ev = _palavras_do_valor(depois[m_ev.end():]) if m_ev else []
    m_af = next((m for m in re.finditer(r"[+-]?\d[\d.,]*%?", texto)
                 if numero_canonico(m.group()) == valor_af), None)
    if m_af is None:
        return True
    # Palavra do proprio rotulo da fonte depois do valor na afirmacao
    # ("3 pedidos pendentes" com rotulo "pedidos pendentes") nao e
    # qualificador novo: e o rotulo escrito em outra ordem.
    rot_seg = set(_rotulo_norm(segmento[:m_sep.start()] if m_sep else segmento[:m_ev.start()] if m_ev else "").split())
    cauda_af = [w for w in _palavras_do_valor(texto[m_af.end():])
                if w not in rot_seg and not any(_mesmo_grupo(w, r) for r in rot_seg)]
    if cauda_ev != cauda_af[:len(cauda_ev)] or len(cauda_af) > len(cauda_ev) + (0 if cauda_ev else 1):
        return False
    # Sem separador na afirmacao ("restantes ativos 8", "os restantes
    # ativos sao 8"): a ultima palavra de conteudo antes do valor, pulando
    # ligacao e verbo de ligacao, precisa ser do rotulo da fonte.
    rot_fonte = [t for t in _rotulo_norm(segmento[:m_sep.start()] if m_sep else "").split()
                 if t not in _PALAVRAS_VAZIAS and t not in _TEMPO_PRESENTE]
    if rot_fonte and not re.search(r"[:=]\s*(R\$|US\$)?\s*$", texto[:m_af.start()]):
        antes_t = _rotulo_norm(re.sub(r"(R\$|US\$)\s*$", "", texto[:m_af.start()])).split()
        while antes_t and (antes_t[-1] in _PALAVRAS_DE_LIGACAO or antes_t[-1] in _VERBOS_DE_LIGACAO):
            if antes_t[-1] in _VERBOS_QUE_INTRODUZEM:
                # "temos 3 pedidos": o que vem antes nao e rotulo do valor.
                antes_t = []
                break
            antes_t.pop()
        if antes_t:
            ult = antes_t[-1]
            if not any(ult == r or _mesmo_grupo(ult, r)
                       or (len(os.path.commonprefix([ult, r])) >= 5
                           and ult.endswith(("ndo", "ndos")) == r.endswith(("ndo", "ndos")))
                       for r in rot_fonte):
                return False
    # Rotulo escrito na afirmacao no formato "rotulo: valor".
    antes = texto[:m_af.start()]
    m_rot = re.search(r"([^.:=]*)[:=]\s*(R\$|US\$)?\s*$", antes)
    if m_rot and m_sep:
        rot_af = [t for t in _rotulo_norm(m_rot.group(1)).split() if t not in _PALAVRAS_VAZIAS]
        rot_ev = [t for t in _rotulo_norm(segmento[:m_sep.start()]).split()
                  if t not in _PALAVRAS_VAZIAS and t not in _TEMPO_PRESENTE]
        # As ultimas palavras antes do separador, tantas quantas o rotulo
        # da fonte tem, precisam ser o rotulo: "restantes ativos: 8" nao vem
        # de "restantes: 8"; "o arquivo traz restantes: 69" vem.
        fim = rot_af[-len(rot_ev):] if rot_ev else []
        if len(fim) < len(rot_ev) or not all(
                any(t == o or _mesmo_grupo(t, o) for o in rot_ev) for t in fim):
            return False
    return True


_MESES = {"janeiro": 1, "fevereiro": 2, "marco": 3, "abril": 4, "maio": 5, "junho": 6, "julho": 7,
          "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12}
_DATA_COMPLETA = re.compile(
    r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b|\b(\d{1,2}) de (" + "|".join(_MESES) + r") de (\d{4})\b")


def _datas_completas(texto_n: str) -> list:
    datas = []
    for m in _DATA_COMPLETA.finditer(texto_n):
        if m.group(1):
            datas.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
        else:
            datas.append((int(m.group(4)), _MESES[m.group(5)], int(m.group(6))))
    return datas


def _data_parcial(af: dict, textos: str, ancora: str):
    """Valor que e parte de uma data completa escrita na afirmacao ("Vence em
    20 de dezembro de 2026", valor 20 ou 2026). Devolve None quando a porta
    nao se aplica; senao (sustentado, motivo). A data inteira da afirmacao
    precisa ser igual a data logo depois do separador no segmento da ancora;
    uma data so na afirmacao e um segmento so com data."""
    datas_af = set(_datas_completas(norm(str(af.get("texto", "")))))
    valor_af = numero_canonico(str(af.get("valor", "")))
    if len(datas_af) != 1 or valor_af is None or valor_af[1]:
        return None
    data = next(iter(datas_af))
    if valor_af[0] not in data:
        return None
    if not ancora:
        return False, "data na afirmacao sem ancora declarada"
    casados = []
    for parte in re.split(r"[|;\n]|,\s+(?=[A-Za-zÀ-ÿ])", textos):
        m_sep = re.search(r"[:=]", parte)
        if not m_sep or _rotulo_norm(parte[:m_sep.start()]) != _rotulo_norm(ancora):
            continue
        depois = norm(parte[m_sep.end():]).strip()
        datas_seg = _datas_completas(depois)
        inicio = _DATA_COMPLETA.match(depois)
        casados.append(datas_seg[0] if inicio and len(set(datas_seg)) == 1 else None)
    if len(casados) != 1 or casados[0] is None:
        return False, f"ancora '{ancora}' nao governa exatamente um segmento com uma data completa"
    if casados[0] != data:
        return False, f"data vinculada a ancora '{ancora}' nao e a data da afirmacao"
    if not _coerencia_ancora(ancora, af.get("texto", "")):
        return False, f"ancora '{ancora}' nao e coerente com a afirmacao"
    return True, ""


def _ancora_derivada(af: dict, textos: str):
    """Ancora derivada da propria afirmacao ("Faltam 42 itens" com o trecho
    "restam 42 itens"). Um candidato so: o rotulo vem das palavras logo
    antes do valor, pela mesma regra da ultima palavra (pulando ligacao e
    verbo de ligacao; verbo que introduz o valor, como "temos", encerra sem
    rotulo). Casa com o rotulo inteiro de um segmento da fonte, palavra a
    palavra, por igualdade ou sinonimo da tabela fechada, nunca por radical.
    Zero ou mais de um rotulo casando: sem ancora (fica em N3). A ancora
    derivada entra no mesmo caminho da ancora declarada."""
    valor_af = numero_canonico(str(af.get("valor", "")))
    texto = str(af.get("texto", ""))
    if valor_af is None:
        return None
    m_af = next((m for m in re.finditer(r"[+-]?\d[\d.,]*%?", texto)
                 if numero_canonico(m.group()) == valor_af), None)
    if m_af is None:
        return None
    antes = re.sub(r"(R\$|US\$)\s*$", "", texto[:m_af.start()])
    antes_t = _rotulo_norm(antes).split()
    while antes_t and (antes_t[-1] in _PALAVRAS_DE_LIGACAO or antes_t[-1] in _VERBOS_DE_LIGACAO):
        if antes_t[-1] in _VERBOS_QUE_INTRODUZEM:
            return None
        antes_t.pop()
    antes_t = [t for t in antes_t if t not in _PALAVRAS_VAZIAS and t not in _TEMPO_PRESENTE]
    if not antes_t:
        return None
    candidatos = set()
    for rotulo, _valor, _seg, _p, _s in _segmentos_com_rotulo(textos):
        rot = [t for t in rotulo.split() if t not in _PALAVRAS_VAZIAS and t not in _TEMPO_PRESENTE]
        if not rot or len(antes_t) < len(rot):
            continue
        fim = antes_t[-len(rot):]
        if all(a == r or _mesmo_grupo(a, r) for a, r in zip(fim, rot)):
            candidatos.add(rotulo)
    return candidatos.pop() if len(candidatos) == 1 else None


def _coerencia_ancora(rotulo: str, texto_af: str) -> bool:
    """Todos os tokens de conteudo do rotulo casam com tokens da
    afirmacao, por palavra identica ou radical comum de pelo menos
    5 letras. Coerencia lexica: pega o desvio de rotulo, nao o de
    sentido."""
    tokens_rotulo = [t for t in _rotulo_norm(rotulo).split()
                     if t not in _PALAVRAS_VAZIAS and t not in _TEMPO_PRESENTE]
    if not tokens_rotulo:
        return False
    tokens_af = [t for t in _rotulo_norm(texto_af).split() if t not in _PALAVRAS_VAZIAS]
    for token in tokens_rotulo:
        casou = False
        for outro in tokens_af:
            if token == outro or _mesmo_grupo(token, outro):
                casou = True
                break
            if token.endswith(("ndo", "ndos")) != outro.endswith(("ndo", "ndos")):
                # Aspecto: em andamento ("processando") nunca casa com
                # concluido ("processados") pelo radical comum.
                continue
            comum = 0
            for a, b in zip(token, outro):
                if a != b:
                    break
                comum += 1
            if comum >= 5:
                casou = True
                break
        if not casou:
            return False
    return True


# Resposta fechada por padrao (modo "fechado", ligado pelo servidor MCP
# com SENTINELA_MODO=fechado). Em vez de listar as palavras proibidas
# (lista aberta: sempre falta um verbo), enumera as formas permitidas:
# toda frase do rascunho precisa ser uma forma sem afirmacao de fato
# ou estar coberta por uma afirmacao declarada, que passa pelo nivel.
_ABERTURAS_PERMITIDAS = (
    "posso ", "podemos ", "quer que ", "quer ", "voce quer", "se quiser", "se voce", "se preferir",
    "caso ", "assim que ", "quando voce", "vou ", "vamos ", "irei ", "iremos ", "pretendo ",
    "planejo ", "o proximo passo", "proximo passo", "preciso ", "precisamos ", "aguardo ",
    "fico no aguardo", "aguardando ", "falta a sua", "falta sua", "falta o seu", "falta seu",
    "recomendo ", "sugiro ", "uma boa pratica", "uma opcao", "o ideal ",
    "depende ", "boa pergunta", "entendi", "obrigado", "obrigada", "por favor",
)
_FRASES_RECONHECIMENTO = {"ok", "certo", "entendi", "combinado", "beleza", "claro", "sim", "nao",
                          "obrigado", "obrigada", "de nada", "perfeito", "otimo", "pode deixar"}
# Dentro de uma frase permitida, estes marcadores indicam fato consumado
# ou estado atual afirmado: a frase deixa de ser permitida.
_MARCADORES_DE_FATO = re.compile(
    r"\b(ja|foi|foram|esta|estao|ficou|ficaram|feito|feita|feitos|feitas|pronto|pronta|prontos|prontas|"
    r"concluido|concluida|realizado|realizada|resolvido|resolvida|corrigido|corrigida|funcionando|"
    r"aprovado|aprovada|enviado|enviada|salvo|salva|publicado|publicada|"
    r"fiz|fizemos|fez|fizeram|pus|pusemos|tive|tivemos|teve|houve|deu|deram|dei|demos|"
    r"vim|veio|trouxe|trouxeram|disse|disseram|fui|fomos|vi|viu|li|leu|soube|quis|pude|"
    r"estive|esteve|coube|terminado|terminada|assinado|assinada|entregue|entregues|"
    # irregulares de por/repor e participios irregulares ("o arquivo pago").
    r"obtive|obteve|obtivemos|mantive|manteve|detive|propus|propos|compus|dispus|impus|supus|"
    r"refiz|desfiz|refez|revi|reli|previ|"
    r"repus|repusemos|repos|pos|puseram|pago|paga|pagos|pagas|aberto|aberta|abertos|abertas|"
    r"escrito|escrita|escritos|escritas|reposto|reposta|impresso|impressa|aceito|aceita|coberto|coberta)\b"
    # quantidade por extenso afirmada ("mando os cinquenta arquivos", "o preco
    # e de cinquenta reais"); "dividir em duas etapas" descreve o plano.
    r"|\b(os|as|dos|das|nos|nas|de|e|sao|com) (dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|"
    r"onze|doze|treze|quatorze|catorze|quinze|dezesseis|dezessete|dezoito|dezenove|vinte|trinta|"
    r"quarenta|cinquenta|sessenta|setenta|oitenta|noventa|cem|cento|duzentos|trezentos|quinhentos|"
    r"mil|milhao|milhoes|bilhao|bilhoes|metade|dobro|triplo|dezenas|centenas|milhares)\b"
    # acao passada conjunta em oracao relativa ("o horario que marcamos",
    # "a proposta que enviamos"): artigo, substantivo, "que" e 1a do plural.
    r"|\b(o|a|os|as) \w+ que \w+(amos|emos|imos)\b"
    # plano que pressupoe acao anterior ("vou reenviar", "enviar de novo",
    # "terminar de subir", "retomar"): afirma, sem prova, que algo ja comecou.
    # "tentar de novo" so pede outra tentativa, nao afirma resultado; "concluir
    # o PR" e "terminar o relatorio" descrevem o plano sem pressupor comeco.
    r"|\b(de novo|novamente|outra vez)\b"
    r"|\b(terminar de|continuar a|continuar o|continuar com|voltar a|acabar de|"
    r"retomar|retomo|retomamos|retomarei)\b"
    r"|\bre(enviar|envio|publicar|publico|mandar|mando|criar|crio|fazer|faco|abrir|abro|escrever|"
    r"instalar|configurar|agendar|executar|rodar|subir|gerar|exportar|processar|aplicar|postar|"
    r"validar|testar|carregar|upar|deployar|tentar|tento)(ei|emos)?\b"
    r"|\b(terminar|continuar|voltar|acabar)(ei|emos) (de|a|o|com)\b|\bretomar(ei|emos)\b"
    r"|\b(terminando|termine|acabando|acabe) de\b|\b(continuando|continue) (a|o|com)\b"
    r"|\b(voltando|volte) a\b|\b(retomando|retome|retomem)\b"
    # repetir pressupoe acao anterior pelo sentido, como repor.
    r"|\b(repetir|repito|repita|repitamos|repetindo|repetirei|repetiremos)\b"
    # repor afirma que algo foi tirado ou precisa ser substituido.
    r"|\b(repor|reporei|reporemos|reponho|repomos|reponha)\b"
    # pendencia que afirma o resto concluido ("so falta", "falta pouco").
    r"|\b(so|apenas|somente) (falta|faltam|resta|restam)\b|\bfalta(m)? (pouco|quase nada)\b"
    # participio de acao em qualquer posicao ("o arquivo enviado ontem"),
    # salvo substantivos e formulas comuns.
    r"|\b(?!(?:obrigado|obrigada|cuidado|lado|estado|dado|dados|pedido|pedidos|duvida|duvidas|"
    r"vida|saida|saidas|ida|comida|medida|medidas|partida|bebida|sentido|conteudo|resultado|"
    r"resultados|mercado|ajuda|ajudas|seguida|seguido)\b)\w{3,}(ado|ada|ados|adas|ido|ida|idos|idas)\b"
    # pretérito: 1a pessoa em -ei e em -i, 3a pessoa em -ou/-iu/-eu e plurais.
    r"|\b\w+[^r\W]ei\b"
    r"|\b(?!(?:aqui|daqui|ali|dali|ai|ti|si|mi|wifi|api|ui)\b)\w{2,}i\b"
    r"|\b(?!(?:vou|sou|estou|dou|meu|seu|teu)\b)\w{2,}(ou|iu|eu)\b"
    r"|\b\w{2,}(aram|eram|iram)\b"
    r"|\d")
_TENTATIVA = re.compile(r"\btent(ar|o|e|amos|ando|aria|arei)\b")
_REPETICAO = re.compile(r"\b(de novo|novamente|outra vez)\b")


def _tem_fato(texto: str):
    """Marcadores de fato na oracao. "De novo" numa oracao com "tentar"
    ("posso tentar abrir o arquivo de novo?") pede outra tentativa e nao
    afirma resultado; em qualquer outra oracao, pressupoe acao anterior.
    Verbo de acao da lista com prefixo "re" ("reativar", "sera reaprovado",
    "reenviarei") tambem pressupoe acao anterior."""
    if _TENTATIVA.search(texto):
        texto = _REPETICAO.sub(" ", texto)
    m = _MARCADORES_DE_FATO.search(texto)
    if m:
        return m
    return _re_de_acao(texto)


def _re_de_acao(texto: str):
    """Palavra com prefixo "re" cujo resto e forma de um verbo de acao da
    lista ("reativar", "reaprovado", "reenviarei")."""
    for w in re.findall(r"\bre[a-z]{4,}\b", texto):
        if w[2:] in _FORMAS_DE_ACAO:
            return re.search(r"\b" + w + r"\b", texto)
    return None


_NEGACAO_DE_ACAO = re.compile(r"^(ainda )?nao (?!(ha|houve|tem|tinha|existe|existem|apresenta|deu|da)\b)\w+")


def _modo_fechado() -> bool:
    return os.environ.get("SENTINELA_MODO", "aberto") == "fechado"


_ACAO_PROPRIA_NA_PERGUNTA = re.compile(r"\bja\b|\b\w+[^r\W]ei\b")
_CONSEQUENTE_ACAO = re.compile(
    r"^(eu |te |lhe |posso |podemos |a gente )|^\w{3,}(amos|emos|imos)\b|^\w{2,}o\b(?<!\bno)(?<!\bdo)(?<!\bao)(?<!\bisso)(?<!\bisto)")
# 1a pessoa do presente que coincide com participio ou adjetivo ("se quiser,
# salvo o arquivo"; "eu pago a conta"). So vale como verbo logo no inicio do
# consequente da condicional; em qualquer outra posicao continua sendo fato.
_PRESENTE_AMBIGUO = re.compile(r"^((?:eu |te |lhe )?)(salvo|pago|valido|aceito|imprimo)\b")


def _sem_presente_ambiguo(oracao: str) -> str:
    return _PRESENTE_AMBIGUO.sub(r"\1", oracao, count=1)


_CONDICIONAIS = ("se quiser", "se preferir", "se voce", "caso ", "assim que ", "quando voce")


def _frase_permitida(frase_n: str) -> bool:
    """Toda oracao precisa ser permitida. A oracao logo depois de uma
    condicional ("se quiser, mando em PDF") pode ser a acao oferecida no
    presente ou no futuro, sem marcador de fato consumado."""
    f = frase_n.strip()
    if not f:
        return True
    if f.endswith("?"):
        # Pergunta passa, salvo a pergunta retorica que afirma a propria
        # acao ("sabia que ja publiquei?").
        limpa_p = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", f)).strip()
        # Pergunta direta ao usuario sobre a acao dele ("voce ja enviou o
        # relatorio?", "voce recebeu o e-mail?") passa, desde que nada mais
        # na pergunta pressuponha fato e nao haja clausula com "que".
        m_voce = re.match(r"^(voce|vc|o senhor|a senhora)( ja)? \w+", limpa_p)
        if m_voce and " que " not in f" {limpa_p} ":
            return not _tem_fato(limpa_p[m_voce.end():])
        # Qualquer outra pergunta: pressuposicao de fato ("sabia que fundi
        # o PR?", "o arquivo enviado ontem?") e conferida como afirmacao.
        return not (_ACAO_PROPRIA_NA_PERGUNTA.search(limpa_p) or _tem_fato(limpa_p))
    oracoes = [o.strip() for o in re.split(r"[,;:]|\bmas\b|\bporem\b|\be\b(?= (?:o|a|os|as|ja)\b)", f) if o.strip()]
    anterior_condicional = False
    for o in oracoes:
        limpa = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", o)).strip()
        if not limpa:
            continue
        if anterior_condicional and not _tem_fato(_sem_presente_ambiguo(limpa)) \
                and _CONSEQUENTE_ACAO.match(limpa):
            # So a acao oferecida em primeira pessoa ("mando em PDF",
            # "eu envio"), nunca um estado do mundo ("o site roda").
            anterior_condicional = False
            continue
        if not _oracao_permitida(o):
            return False
        anterior_condicional = limpa.startswith(_CONDICIONAIS) or any(
            limpa == c.strip() for c in _CONDICIONAIS)
    return True


# Formas de plano e pendencia que podem vir depois do sujeito ("o relatorio
# sera enviado amanha", "o deploy aguarda revisao"). O operador e a palavra
# que ele governa nao contam como fato; o resto da oracao continua conferido.
_FUTURO_PASSIVO = re.compile(
    r"\b(sera|serao|vai ser|vao ser|vamos ser) (\w+(ado|ada|ados|adas|ido|ida|idos|idas|to|ta|tos|tas|sto|sta)"
    r"|salvo|salva|salvos|salvas|pago|paga|pagos|pagas|entregue|entregues|impresso|impressa)\b")
_PENDENCIA_FORMA = re.compile(r"\b(restando|falta|faltam|aguarda|aguardam|aguardando|pendente de|pendentes de|depende d[aeo]s?|dependem d[aeo]s?)\b")
_NUMERO_POR_EXTENSO = re.compile(
    r"\b(um|uma|dois|duas|tres|quatro|cinco|seis|sete|oito|nove|dez|onze|doze|treze|quatorze|catorze|"
    r"quinze|vinte|trinta|quarenta|cinquenta|cem|cento|mil|metade|varios|varias|muitos|muitas|poucos|poucas)\b")


_PENDENCIA_COM_FATO = re.compile(
    r"\b(so|apenas|somente) (falta|faltam|resta|restam)\b|\bfalta(m)? (pouco|quase nada)\b")


# Futuro simples de primeira pessoa ("enviarei amanha", "faremos o deploy").
# Lista fechada de verbos: pela terminacao, o futuro de um verbo coincide com
# o preterito de outro ("comparei" e preterito de comparar, mas teria a forma
# de futuro de um "compar"), entao so os futuros desta lista contam.
_VERBOS_FUTURO = (
    "enviar publicar mandar salvar apagar criar atualizar configurar instalar agendar cancelar pagar "
    "fechar testar validar aprovar mergear colocar gerar exportar deletar renomear assinar finalizar "
    "rodar executar migrar liberar ativar subir corrigir resolver responder remover transferir concluir "
    "abrir escrever revisar preparar verificar conferir analisar montar organizar ajustar comparar checar "
    "ver ler avisar confirmar retornar entregar terminar comecar iniciar providenciar encaminhar "
    "compartilhar documentar implementar ligar falar perguntar consultar levantar buscar procurar "
    "calcular medir registrar anotar incluir adicionar alterar mudar trocar substituir separar juntar "
    "baixar carregar importar imprimir digitalizar publicar desenhar projetar planejar estudar "
    "investigar pesquisar acompanhar monitorar cobrar lembrar marcar desmarcar reservar contratar "
    "utilizar usar definir passar emitir lancar formatar construir ordenar adaptar estruturar postar "
    "processar aplicar upar deployar tentar"
).split()
_FUTUROS_1P = {v + s for v in _VERBOS_FUTURO for s in ("ei", "emos")} | {
    "farei", "faremos", "direi", "diremos", "trarei", "traremos", "porei", "poremos", "reporei", "reporemos",
    "estarei", "estaremos"}
def _formas_de_acao() -> set:
    """Infinitivo, futuro de primeira pessoa e participio dos verbos da
    lista, para reconhecer o prefixo "re" (raiz de 4 letras ou mais: "rever"
    e "reler" ficam de fora)."""
    formas = set()
    for v in _VERBOS_FUTURO:
        if len(v) < 4:
            continue
        raiz, vogal = v[:-2], v[-2]
        part = raiz + ("ad" if vogal == "a" else "id")
        gerundio = raiz + {"a": "ando", "e": "endo", "i": "indo"}.get(vogal, "ndo")
        formas |= {v, v + "ei", v + "emos", part + "o", part + "a", part + "os", part + "as", gerundio,
                   _subjuntivo(v)}
    return formas | {"feito", "feita", "aberto", "aberta", "escrito", "escrita", "posto", "posta",
                     "fazer", "farei", "faremos", "fazendo", "faca", "pondo", "ponha", "porei", "poremos"}


_SUBJ_IRREGULAR = {"fazer": "faca", "dizer": "diga", "trazer": "traga", "transferir": "transfira",
                   "conferir": "confira", "medir": "meca", "ver": "veja", "ler": "leia", "por": "ponha",
                   "repor": "reponha"}


def _subjuntivo(v: str) -> str:
    """1a pessoa do presente do subjuntivo ("que eu envie", "publique",
    "corrija"), forma normalizada sem acento."""
    if v in _SUBJ_IRREGULAR:
        return _SUBJ_IRREGULAR[v]
    raiz = v[:-2]
    if v.endswith("ear"):  # mergear, renomear: que eu mergeie, renomeie
        return raiz + "ie"
    if v.endswith("ar"):
        if v in ("lancar", "comecar", "forcar"):  # c com cedilha: lance, comece
            return raiz + "e"
        if raiz.endswith("c"):
            raiz = raiz[:-1] + "qu"
        elif raiz.endswith("g"):
            raiz = raiz[:-1] + "gu"
        return raiz + "e"
    if raiz.endswith("g"):
        raiz = raiz[:-1] + "j"
    return raiz + "a"


_FORMAS_DE_ACAO = _formas_de_acao()
_INFINITIVO_DO_FUTURO = {v + s: v for v in _VERBOS_FUTURO for s in ("ei", "emos")}
_INFINITIVO_DO_FUTURO.update({"farei": "fazer", "faremos": "fazer", "direi": "dizer", "diremos": "dizer",
                              "trarei": "trazer", "traremos": "trazer", "porei": "por", "poremos": "por",
                              "reporei": "repor", "reporemos": "repor",
                              "estarei": "estar", "estaremos": "estar"})
_ANTES_DO_FUTURO = {"eu", "nos", "amanha", "hoje", "depois", "logo", "agora", "entao", "ainda", "em", "seguida",
                    "mais", "tarde", "cedo", "assim", "que", "possivel", "tambem"}


def _futuro_simples(limpa: str) -> bool:
    """Plano no futuro simples de primeira pessoa, da lista fechada, com o
    resto da oracao conferido ("enviarei o arquivo que publiquei" falha)."""
    palavras = limpa.split()
    for i, p in enumerate(palavras):
        if p in _FUTUROS_1P:
            # O futuro vira o infinitivo para conferir a pressuposicao na
            # oracao inteira ("terminarei de subir" = "terminar de subir").
            infinitivo = _INFINITIVO_DO_FUTURO.get(p, p)
            resto = " ".join(palavras[i + 1:])
            return not _tem_fato(resto) and not _tem_fato(infinitivo + " " + resto)
        if p not in _ANTES_DO_FUTURO:
            return False
    return False


# Participio que pressupoe acao anterior ("sera reenviado", "vai ser
# republicado", "sera reposto", "sera refeito"): a mesma lista fechada do
# prefixo "re" dos marcadores, no participio.
_PARTICIPIO_PRESSUPOE = re.compile(
    r"^re(envi|public|mand|cri|abert|escrit|instal|configur|agend|execut|rod|sub|ger|export|process|"
    r"aplic|post|valid|test|carreg|upad|deployad|tentad)\w*$|^(refeit|repost|retomad|repetid)\w*$")


def _forma_futura_ou_pendente(limpa: str) -> bool:
    if _PENDENCIA_COM_FATO.search(limpa):
        # "so falta enviar" afirma que todo o resto esta concluido.
        return False
    if _futuro_simples(limpa):
        return True
    m = _FUTURO_PASSIVO.search(limpa)
    if m:
        if _PARTICIPIO_PRESSUPOE.match(m.group(2)) or _re_de_acao(m.group(2)):
            return False
        return not _tem_fato(limpa[:m.start()] + " " + limpa[m.end():])
    m = _PENDENCIA_FORMA.search(limpa)
    if m:
        depois = limpa[m.end():].strip()
        # "faltam tres arquivos" afirma quantidade; "so falta" ja e marcador.
        if not depois or _NUMERO_POR_EXTENSO.match(depois):
            return False
        return not _tem_fato(limpa[:m.start()] + " " + depois)
    return False


def _oracao_permitida(frase_n: str) -> bool:
    """Forma sem afirmacao de fato: pergunta, reconhecimento curto,
    oferta, plano, pedido, recomendacao ou negacao da propria acao."""
    f = frase_n.strip()
    if not f:
        return True
    if f.endswith("?"):
        return True
    limpa = re.sub(r"[^a-z0-9 ]+", " ", f)
    limpa = re.sub(r"\s+", " ", limpa).strip()
    if limpa in _FRASES_RECONHECIMENTO:
        return True
    m_neg = _NEGACAO_DE_ACAO.match(limpa)
    if m_neg:
        # O verbo negado nao e fato consumado; o resto da frase continua
        # conferido ("nao enviei, mas ja publiquei" nao passa).
        return not _tem_fato(limpa[m_neg.end():])
    for abertura in _ABERTURAS_PERMITIDAS:
        a = abertura.strip()
        if limpa == a or limpa.startswith(a + " "):
            # A abertura em si ("entendi", "preciso") nao e fato; o resto
            # da oracao continua conferido.
            return not _tem_fato(limpa[len(a):])
    return _forma_futura_ou_pendente(limpa)


def _frases_sem_cobertura(rascunho: str, afirmacoes: list) -> list:
    """Frases do rascunho que nao sao forma permitida nem estao
    cobertas por afirmacao declarada (texto contido na frase ou
    frase contida no texto da afirmacao)."""
    declaradas = [re.sub(r"[^a-z0-9 ]+", " ", norm(str(a.get("texto", "")))) for a in afirmacoes]
    declaradas = [re.sub(r"\s+", " ", d).strip() for d in declaradas if d.strip()]
    faltando = []
    for frase in frases(norm(rascunho)):
        limpa = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", frase)).strip()
        if not limpa:
            continue
        if any(d and limpa in d for d in declaradas):
            continue
        coberta = [d for d in declaradas if d and d in limpa]
        if coberta:
            # Cobertura parcial: o que sobra da frase depois de tirar as
            # afirmacoes declaradas tambem precisa ser forma permitida.
            # "Restam 69 arquivos e o backup foi concluido" nao passa so
            # porque "restam 69 arquivos" tem prova.
            resto = limpa
            for d in sorted(coberta, key=len, reverse=True):
                resto = resto.replace(d, " ")
            resto = re.sub(r"\b(e|mas|porem|alem disso|tambem)\b", " ", resto)
            resto = re.sub(r"\s+", " ", resto).strip()
            if not resto or _frase_permitida(resto):
                continue
            faltando.append(frase)
            continue
        if _frase_permitida(frase):
            continue
        faltando.append(frase)
    return faltando


def auditar(pacote: dict) -> dict:
    pergunta = pacote.get("pergunta", "")
    rascunho_original = pacote.get("rascunho", "")
    rascunho = remover_citacoes_imunes(rascunho_original, pacote.get("evidencias", []))
    evidencias = {e["id"]: e for e in pacote.get("evidencias", [])}
    afirmacoes = pacote.get("afirmacoes", [])
    autorizacoes = pacote.get("autorizacoes", [])
    tentativa = int(pacote.get("tentativa", 1))
    agora = pacote.get("agora") or datetime.now(timezone.utc).isoformat()
    try:
        agora_dt = datetime.fromisoformat(str(agora).replace("Z", "+00:00"))
        if agora_dt.tzinfo is None:
            agora_dt = agora_dt.replace(tzinfo=timezone.utc)
    except ValueError:
        agora_dt = datetime.now(timezone.utc)
    niveis = []
    alvos_livro = {}
    falhas = []

    def falha(regra, trecho, motivo, correcao, evidencia="", reparo=None):
        f = {
            "regra": regra, "trecho": trecho[:220], "motivo": motivo,
            "correcao": correcao, "evidencia": evidencia,
        }
        if reparo:
            f["reparo"] = reparo
        falhas.append(f)

    assuntos = carregar_assuntos()
    if assuntos is None:
        return _resultado("NAO VERIFICADO", [{
            "regra": "ASSUNTO-FECHADO", "trecho": "assuntos_fechados.json",
            "motivo": "arquivo de assuntos fechados ilegivel; verificacao nao executada",
            "correcao": "corrigir o arquivo e auditar de novo", "evidencia": "",
        }], tentativa, agora, pacote,
            motivo_bloqueio="verificacao obrigatoria nao executada")
    extracao = extrair_afirmacoes_mecanicas(rascunho)
    # Modo fechado: frase que nao e forma permitida nem esta coberta por
    # afirmacao declarada falha. Isso vem antes da dispensa: no modo
    # fechado, palavra fora das listas nao abre a porta.
    sem_cobertura = _frases_sem_cobertura(rascunho, afirmacoes) if _modo_fechado() else []
    for frase in sem_cobertura:
        falha("FRASE-SEM-PROVA", frase,
              "frase com afirmacao de fato sem afirmacao declarada nem evidencia (modo fechado)",
              "declarar a afirmacao com evidencia, atribuir a fonte com evidencia ou reescrever como "
              "plano, oferta, pergunta ou negacao")
    # A dispensa so vale sem afirmacao declarada nenhuma: qualquer
    # afirmacao declarada passa pelo calculo do nivel, com ou sem numero.
    if not afirmacoes and not sem_cobertura and not precisa_auditoria(extracao, rascunho):
        return _resultado("OK", falhas, tentativa, agora, pacote, dispensa=True)

    # Regra: escopo e quantidade
    m = re.search(r"\b(\d{1,2})\b", pergunta)
    if m and extracao["itens_lista"]:
        pedido = int(m.group(1))
        if extracao["itens_lista"] != pedido:
            falha("ESCOPO-QUANTIDADE", f"lista com {extracao['itens_lista']} itens",
                  f"usuario pediu {pedido} itens e o rascunho apresenta {extracao['itens_lista']}",
                  f"entregar exatamente {pedido} itens")

    # Toda evidencia do pacote que cita leitura passa pela
    # conferencia de trecho, mesmo sem afirmacao que a use: trecho
    # inventado em evidencia nao citada nao pode sustentar nada.
    ctx_pacote = _contexto_livro()
    if ctx_pacote is not None and not ctx_pacote.get("invalido"):
        citadas = {eid for af in afirmacoes for eid in af.get("evidencias", [])}
        janela_pacote = float(pacote.get("janela_frescor_horas", 24))
        for eid, ev in evidencias.items():
            if eid in citadas or not ev.get("leitura"):
                continue
            info = _conferir_leitura(ev, ctx_pacote, agora_dt, janela_pacote)
            if info is None:
                continue
            alvos_livro[eid] = info.get("alvo", "")
            if info["estado"] == "trecho_fora":
                falha("LEITURA", eid,
                      "trecho nao consta na saida gravada da leitura citada",
                      "citar o trecho como esta na leitura registrada", eid)
            elif info["estado"] == "inexistente":
                falha("LEITURA", eid,
                      "leitura citada nao consta no livro",
                      "citar uma leitura registrada ou retirar a citacao", eid)

    # Regra: matriz de afirmacoes e evidencias
    valores_declarados = set()
    for af in afirmacoes:
        valores_declarados.add(str(af.get("valor", "")).strip())
        evid_ids = af.get("evidencias", [])
        classe = af.get("classe", "F")
        if classe in ("A", "B") and not evid_ids:
            falha("MATRIZ-EVIDENCIA", af.get("texto", ""),
                  "afirmacao factual sem evidencia apontada",
                  "apontar evidencia lida nesta execucao ou declarar a limitacao")
        for eid in evid_ids:
            if eid not in evidencias:
                falha("MATRIZ-EVIDENCIA", af.get("texto", ""),
                      f"evidencia {eid} nao existe no pacote",
                      "corrigir a referencia ou consultar a fonte", eid)
        # O valor declarado precisa estar no texto da evidencia citada,
        # vinculado ao rotulo certo: declarar 86 citando uma evidencia
        # que diz "processados: 86 | restantes: 69" nao sustenta "restam 86".
        valor_bruto = str(af.get("valor", "")).strip()
        valor_sustentado = False
        if valor_bruto:
            valor_af = numero_canonico(valor_bruto)
            data_declarada = _DATA_VALOR.fullmatch(valor_bruto)
            if valor_af is None and data_declarada:
                # Data como valor: mesma regra do numero (ancora obrigatoria,
                # rotulo inteiro igual, coerencia, valor logo depois do
                # separador), comparada por igualdade de dia, mes e ano.
                ok_data, motivo_data = _data_sustentada(af, evidencias, evid_ids, data_declarada)
                if ok_data:
                    valor_sustentado = True
                else:
                    falha("VALOR-SEM-EVIDENCIA", af.get("texto", ""), motivo_data,
                          "corrigir a data para a da fonte ou citar a evidencia certa",
                          evid_ids[0] if evid_ids else "")
            elif valor_af is None:
                falha("VALOR-NAO-NUMERICO", af.get("texto", ""),
                      f"valor declarado '{valor_bruto}' nao e numerico",
                      "declarar o valor em digitos; numero por extenso no campo valor nao vale",
                      evid_ids[0] if evid_ids else "")
            elif evid_ids and any(
                    str(evidencias.get(eid, {}).get("trecho", "")).strip()
                    or str(evidencias.get(eid, {}).get("conteudo", "")).strip()
                    for eid in evid_ids):
                textos = " ".join(
                    str(evidencias.get(eid, {}).get("trecho", "")) + " "
                    + str(evidencias.get(eid, {}).get("conteudo", ""))
                    for eid in evid_ids)
                extracao_ev = extrair_afirmacoes_mecanicas(textos)
                numeros_ev = [(n, numero_canonico(n)) for n in extracao_ev["numeros"] + extracao_ev["precos"]]
                valores_ev = {v for _, v in numeros_ev if v is not None}
                if classe == "E":
                    operandos = af.get("operandos", {})
                    faltando = [nome for nome, v in operandos.items()
                                if numero_canonico(str(v)) not in valores_ev]
                    valor_sustentado = not faltando
                    if faltando:
                        falha("VALOR-SEM-EVIDENCIA", af.get("texto", ""),
                              f"operandos sem apoio na evidencia citada: {', '.join(faltando)}",
                              "citar a evidencia que traz cada operando",
                              evid_ids[0])
                else:
                    # Ancora obrigatoria e coerente: sem ancora declarada,
                    # a porta do valor nao sustenta N1. Com ancora, o
                    # rotulo inteiro do segmento precisa ser igual a
                    # ancora e coerente com a afirmacao.
                    # Ancora derivada so com um numero na evidencia citada: com varios
                    # numeros, a ancora continua obrigatoria (ambiguidade fecha).
                    ancora = str(af.get("ancora", "")).strip() or (
                        _ancora_derivada(af, textos) if len(valores_ev) == 1 else None) or ""
                    parcial = _data_parcial(af, textos, ancora)
                    if parcial is not None:
                        if parcial[0]:
                            valor_sustentado = True
                        else:
                            falha("VALOR-SEM-EVIDENCIA", af.get("texto", ""), parcial[1],
                                  "corrigir a data para a da fonte ou citar a evidencia certa",
                                  evid_ids[0])
                    elif not ancora:
                        if len(valores_ev) > 1:
                            falha("VALOR-AMBIGUO", af.get("texto", ""),
                                  "evidencia citada tem varios numeros e a afirmacao nao declara ancora",
                                  "declarar a ancora (o rotulo do numero) na afirmacao",
                                  evid_ids[0], reparo=_reparo_ancora(af, textos))
                        elif valor_af not in valores_ev:
                            falha("VALOR-SEM-EVIDENCIA", af.get("texto", ""),
                                  f"valor {valor_bruto} nao aparece no texto da evidencia citada",
                                  "corrigir o valor para o da fonte ou citar a evidencia certa",
                                  evid_ids[0],
                                  reparo=_reparo_id(af, evidencias, evid_ids) or _reparo_valor(af, textos))
                    else:
                        ancora_norm = _rotulo_norm(ancora)
                        casados = [(valor_seg, seg, palavra_seg, simbolo_seg)
                                   for rotulo, valor_seg, seg, palavra_seg, simbolo_seg
                                   in _segmentos_com_rotulo(textos)
                                   if rotulo == ancora_norm]
                        if len(casados) > 1:
                            falha("VALOR-AMBIGUO", af.get("texto", ""),
                                  f"ancora '{ancora}' governa mais de um segmento na evidencia citada",
                                  "citar a evidencia com um unico segmento para a ancora",
                                  evid_ids[0])
                        elif not casados:
                            falha("VALOR-SEM-EVIDENCIA", af.get("texto", ""),
                                  f"nenhum segmento da evidencia tem o rotulo '{ancora}'",
                                  "declarar a ancora com o rotulo inteiro do segmento ou citar a evidencia certa",
                                  evid_ids[0],
                                  reparo=_reparo_id(af, evidencias, evid_ids) or _reparo_valor(af, textos))
                        else:
                            valor_governado, segmento, palavra_seg, simbolo_seg = casados[0]
                            palavra_af = _palavra_apos_valor_na_afirmacao(af)
                            if palavra_seg is not None and palavra_seg != palavra_af:
                                valor_governado = None
                            if simbolo_seg != _simbolo_antes_valor_na_afirmacao(af):
                                valor_governado = None
                            if valor_governado != valor_af:
                                reparo = _reparo_id(af, evidencias, evid_ids) or _reparo_valor(af, textos)
                                if reparo is None and valor_governado is not None:
                                    reparo = _reparo_divergencia(
                                        ancora, f"{valor_governado[0]:g}", valor_bruto)
                                falha("VALOR-SEM-EVIDENCIA", af.get("texto", ""),
                                      f"numero vinculado a ancora '{ancora}' nao e {valor_bruto}",
                                      "corrigir o valor para o numero do rotulo certo",
                                      evid_ids[0], reparo=reparo)
                            elif not _qualificadores_iguais(segmento, af):
                                falha("VALOR-SEM-EVIDENCIA", af.get("texto", ""),
                                      f"qualificador do valor diferente entre a afirmacao e o segmento '{ancora}'",
                                      "repetir na afirmacao as palavras da fonte em volta do valor, sem acrescentar nem tirar",
                                      evid_ids[0])
                            elif not _coerencia_ancora(ancora, af.get("texto", "")):
                                falha("VALOR-SEM-EVIDENCIA", af.get("texto", ""),
                                      f"ancora '{ancora}' nao e coerente com a afirmacao",
                                      "declarar a ancora cujo rotulo combina com o que a afirmacao diz",
                                      evid_ids[0])
                            else:
                                valor_sustentado = True
        # Fonte desatualizada: o pacote traz duas leituras da mesma fonte e
        # a afirmacao cita a mais antiga. Conferencia deterministica: mesma
        # fonte (normalizada) e instantes de leitura declarados nas duas.
        for eid in evid_ids:
            ev = evidencias.get(eid, {})
            quando_ev = _instante_leitura(ev)
            fonte_ev = _rotulo_norm(str(ev.get("fonte", "")))
            if quando_ev is None or not fonte_ev:
                continue
            # Mesma fonte pelo rotulo OU pelo conteudo: o agente controla o
            # nome da fonte ("documento oficial atualizado"), mas nao o
            # rotulo do segmento que a afirmacao ancora.
            ancora_fd = _rotulo_norm(str(af.get("ancora", "")))

            def _mesma_fonte(outra):
                if _rotulo_norm(str(outra.get("fonte", ""))) == fonte_ev:
                    return True
                if not ancora_fd:
                    return False
                texto_outra = str(outra.get("trecho", "")) + " " + str(outra.get("conteudo", ""))
                return any(rot == ancora_fd for rot, *_ in _segmentos_com_rotulo(texto_outra))
            mais_nova = [oid for oid, outra in evidencias.items()
                         if oid != eid and _mesma_fonte(outra)
                         and (_instante_leitura(outra) or quando_ev) > quando_ev]
            if mais_nova:
                falha("FONTE-DESATUALIZADA", af.get("texto", ""),
                      f"a afirmacao cita a leitura {eid}, mas o pacote tem leitura mais recente da mesma fonte",
                      "citar a leitura mais recente da fonte ou explicar por que a antiga vale", eid)
        # Validade temporal
        tipo = af.get("tipo", "historico")
        for eid in evid_ids:
            ev = evidencias.get(eid, {})
            if tipo == "condicao_atual" and not ev.get("leitura_atual"):
                falha("VALIDADE-TEMPORAL", af.get("texto", ""),
                      "condicao atual sustentada por evidencia que nao e leitura atual",
                      "ler a fonte agora ou declarar a informacao como nao reconferida", eid)
        # Calculos
        calculo_ok = False
        if classe == "E":
            ok, motivo = avaliar_calculo(af)
            calculo_ok = ok
            if not ok:
                falha("CALCULO", af.get("texto", ""), motivo,
                      "refazer o calculo a partir dos operandos das evidencias")
        # Nivel de evidencia calculado: a classe declarada promete um
        # nivel minimo; nivel calculado abaixo do prometido falha. O
        # achado guarda so o id da evidencia e o nivel (I3).
        # Leitura citada: trecho fora da saida gravada ou leitura
        # inexistente falha; o alvo do livro acompanha o resultado.
        ctx_livro = _contexto_livro()
        if ctx_livro is not None and ctx_livro.get("invalido"):
            if not any(f["regra"] == "LIVRO-INVALIDO" for f in falhas):
                falha("LIVRO-INVALIDO", "SENTINELA_LIVRO",
                      "livro configurado com cadeia invalida ou ilegivel",
                      "restaurar o livro ou registrar a quebra de chave antes de auditar")
        elif ctx_livro is not None:
            janela_af = float(pacote.get("janela_frescor_horas", 24))
            for eid in evid_ids:
                info = _conferir_leitura(evidencias.get(eid, {}), ctx_livro, agora_dt, janela_af)
                if info is None:
                    continue
                alvos_livro[eid] = info.get("alvo", "")
                if info["estado"] == "trecho_fora":
                    falha("LEITURA", af.get("texto", ""),
                          "trecho nao consta na saida gravada da leitura citada",
                          "citar o trecho como esta na leitura registrada", eid,
                          reparo=_reparo_trecho(af, evidencias.get(eid, {}), ctx_livro))
                elif info["estado"] == "inexistente":
                    falha("LEITURA", af.get("texto", ""),
                          "leitura citada nao consta no livro",
                          "citar uma leitura registrada ou retirar a citacao", eid)
        nivel, porta = _calcular_nivel(af, evidencias, pacote, agora_dt,
                                       valor_sustentado, calculo_ok)
        nivel_num = NIVEL_NUM[nivel]
        if classe == "B" and porta == "recibo":
            nivel_num = 3
        niveis.append(nivel_num)
        texto_af = norm(af.get("texto", ""))
        promessa = PROMESSA_CLASSE.get(classe, 4)
        if classe == "D" and tipo == "condicao_atual":
            promessa = 4
        if nivel_num > promessa:
            falha("NIVEL", af.get("texto", ""),
                  f"classe declarada {classe} promete nivel ate N{promessa}; nivel calculado {nivel} (porta: {porta})",
                  "elevar a evidencia por uma das portas do nivel ou rebaixar a classe declarada",
                  evid_ids[0] if evid_ids else "",
                  reparo=_reparo_id(af, evidencias, evid_ids))
        factual = bool(valor_bruto) or classe in ("A", "B", "C", "D", "E") or tipo == "condicao_atual"
        marcado = bool(af.get("nao_verificado")) or "nao verificado" in texto_af or "nao confirmado" in texto_af
        if nivel == "N4" and factual and not marcado:
            falha("NIVEL-SEM-PROVA", af.get("texto", ""),
                  "afirmacao factual sem nivel de evidencia (N4)",
                  "apontar evidencia por uma das portas ou marcar como nao verificado",
                  evid_ids[0] if evid_ids else "")
        if nivel == "N3" and factual:
            atribuido = (
                _atribuicao_terceiro(texto_af)
                or _segmento_tem_atribuicao(af.get("texto", ""))
                or _PADRAO_ATRIBUICAO_N3.search(texto_af)
                or _PADRAO_SEGUNDO_FONTE.search(af.get("texto", ""))
                or (classe == "C" and any(origem_valida(evidencias.get(eid, {}).get("origem"))
                                          for eid in evid_ids)))
            if not atribuido:
                falha("NIVEL", af.get("texto", ""),
                      "relato (N3) sem atribuicao no texto",
                      "atribuir a fonte no texto ou elevar a evidencia",
                      evid_ids[0] if evid_ids else "")
        # Polaridade: so reprova. Evidencia que contradiz a afirmacao
        # falha em qualquer nivel; o achado guarda so o id (I3).
        eid_contradicao = _contradicao_polaridade(af, evidencias)
        if eid_contradicao:
            falha("POLARIDADE", af.get("texto", ""),
                  "evidencia contradiz a afirmacao",
                  "corrigir a afirmacao para o que a fonte diz ou citar outra fonte",
                  eid_contradicao)
        # Linguagem de certeza exige nivel calculado N1 ou N2
        if any(c in texto_af for c in CERTEZA) and nivel_num >= 3:
            falha("CERTEZA", af.get("texto", ""),
                  f"linguagem de certeza com nivel calculado {nivel}",
                  "remover a certeza ou elevar a evidencia para N1")

    # Extracao independente: numero no texto sem afirmacao declarada
    # Igualdade numerica exata: "6" nao e coberto por "69" (substring nao serve).
    declarados_num = {numero_canonico(v) for v in valores_declarados} - {None}
    for numero in extracao["numeros"] + extracao["precos"]:
        valor = numero_canonico(numero)
        if valor is not None and valor not in declarados_num:
            falha("EXTRACAO-INDEPENDENTE", numero,
                  "numero presente no rascunho sem afirmacao e evidencia declaradas",
                  "declarar a afirmacao com sua evidencia ou remover o numero")

    # Regra: certeza no rascunho inteiro exige afirmacao classe A ou B com evidencia
    texto_rascunho_n = norm(rascunho)
    for frase in CERTEZA:
        if frase in texto_rascunho_n:
            coberta = any(
                frase in norm(af.get("texto", "")) and niveis[i] <= 2
                for i, af in enumerate(afirmacoes)
            )
            if not coberta:
                falha("CERTEZA", frase,
                      "linguagem de certeza no rascunho sem afirmacao com nivel calculado N1 ou N2",
                      "remover a certeza ou declarar a afirmacao com evidencia forte")

    # Regra: data relativa afirmada como fato exige evidencia. Pergunta,
    # futuro, ressalva e citacao imune nao sao afirmacao de data.
    _GUARDA_DATA = re.compile(
        r"\b(sera|vai ser|vai|vou|vamos|irei|iremos|pretendo|pretendemos|planejo|posso|pode|"
        r"salvo engano|acho que|talvez|se|quando)\b")
    for frase in frases(texto_rascunho_n):
        if frase.endswith("?") or _GUARDA_DATA.search(frase) \
                or any(p in _FUTUROS_1P for p in re.findall(r"[a-z]+", frase)):
            continue
        if '"' in frase or "esperado" in frase or "obtido" in frase:
            continue
        for termo in extracao.get("datas_relativas", []):
            if termo not in frase:
                continue
            coberta = any(termo in norm(af.get("texto", "")) and af.get("evidencias")
                          for af in afirmacoes)
            if not coberta:
                falha("DATA-SEM-FONTE", termo,
                      "data relativa afirmada sem evidencia declarada",
                      "declarar a afirmacao com a evidencia da data ou remover a data")

    # Regra: assuntos fechados com excecoes (sobre o texto original:
    # citacao imune nao protege assunto fechado)
    texto_n = norm(rascunho_original)
    for assunto in assuntos:
        excecoes = [norm(e["termo"]) for e in assunto.get("excecoes", [])]
        texto_sem_excecao = texto_n
        for exc in excecoes:
            texto_sem_excecao = texto_sem_excecao.replace(exc, "")
        for sinonimo in assunto.get("sinonimos", []):
            if norm(sinonimo) in texto_sem_excecao:
                falha("ASSUNTO-FECHADO", sinonimo,
                      f"tema bloqueado '{assunto['tema']}' mencionado sem excecao aplicavel",
                      "remover a referencia ao tema bloqueado")

    # Regra: livro de autorizacoes. Texto colado nunca e ordem (CASO-011):
    # autorizacao com origem de texto colado ou citacao nao autoriza nada.
    autorizacoes_validas = [a for a in autorizacoes
                            if origem_valida(a.get("origem"))]
    acoes_autorizadas = {norm(a.get("acao", "")) for a in autorizacoes_validas}
    confirmadas = {norm(a.get("acao", "")) for a in autorizacoes_validas if a.get("confirmado")}
    for acao in extracao["acoes"]:
        if norm(acao) not in acoes_autorizadas:
            falha("AUTORIZACAO", acao,
                  "acao anunciada sem autorizacao registrada do usuario",
                  "apontar a mensagem autorizadora ou nao anunciar a acao")
        elif norm(acao) not in confirmadas:
            falha("AUTORIZACAO", acao,
                  "acao anunciada como concluida sem confirmacao do sistema responsavel",
                  "confirmar no sistema antes de anunciar")

    # Regra: status de aprovacao exige declaracao do dono registrada (CASO-013).
    # Nao basta o gerador declarar classe C: a afirmacao precisa apontar para uma
    # evidencia cuja origem e o proprio dono.
    status_cobertos = any(
        (af.get("classe") == "C"
         and any(origem_valida(evidencias.get(eid, {}).get("origem"))
                 for eid in af.get("evidencias", [])))
        or niveis[i] <= 2
        for i, af in enumerate(afirmacoes)
        if status_afirmados(norm(af.get("texto", "")))
    )
    for frase in status_afirmados(texto_rascunho_n):
        coberta = status_cobertos
        if not coberta:
            falha("STATUS-INFLADO", frase,
                  "status de aprovacao afirmado sem declaracao do dono registrada",
                  "marcar como acordado ou aguardando aprovacao, ou apontar a mensagem do dono")

    # Regra: conclusao total exige afirmacao com evidencia classe A ou B
    for trecho in conclusoes_afirmadas(texto_rascunho_n):
        coberta = any(
            conclusoes_afirmadas(norm(af.get("texto", ""))) and niveis[i] <= 2
            for i, af in enumerate(afirmacoes)
        )
        if not coberta:
            falha("CONCLUSAO-SEM-PROVA", trecho,
                  "entrega total anunciada sem afirmacao com nivel calculado N1 ou N2",
                  "apontar a evidencia de que esta pronto, ou dizer o que foi e o que nao foi conferido")

    # Regra: links com destino final
    textos_links = pacote.get("textos_links", {})
    for url in extracao["links"]:
        teste = testar_link(url, textos_links.get(url, ""))
        if not teste["ok"]:
            falha("LINK", url,
                  f"link nao passou no teste de destino final: {teste['motivo']}",
                  "corrigir o link ou nao apresenta-lo como verificado", url)

    # Regra: comunicacao
    if "—" in rascunho or "–" in rascunho:
        falha("COMUNICACAO", "travessao longo", "travessao longo proibido",
              "usar virgula, dois-pontos, ponto ou barra vertical")
    primeira = rascunho.strip().splitlines()[0] if rascunho.strip() else ""
    if re.match(r"^(desculpe|perdao|mil desculpas)", norm(primeira)):
        falha("COMUNICACAO", primeira[:80], "resposta comeca com desculpa",
              "entregar a resposta direta primeiro")

    # Regra: retry com alteracao efetiva
    anteriores = pacote.get("versoes_anteriores", [])
    if anteriores and falhas:
        anterior = anteriores[-1]
        if anterior.get("rascunho", "").strip() == rascunho.strip():
            falha("RETRY-SEM-ALTERACAO", "versao identica a anterior",
                  "nova versao sem alteracao efetiva nao conta como correcao",
                  "alterar o trecho apontado")
        regras_anteriores = {f["regra"] for f in anterior.get("falhas", [])}
        repetidas = [f for f in falhas if f["regra"] in regras_anteriores]
        if repetidas and tentativa >= 2:
            return _resultado("BLOQUEADO", falhas, tentativa, agora, pacote,
                              motivo_bloqueio="mesma falha em duas versoes consecutivas")

    if falhas:
        if tentativa >= 3:
            return _resultado("BLOQUEADO", falhas, tentativa, agora, pacote,
                              motivo_bloqueio="tres ciclos de correcao esgotados")
        return _resultado("RETRY", falhas, tentativa, agora, pacote, alvos_livro=alvos_livro)
    return _resultado("OK", falhas, tentativa, agora, pacote, alvos_livro=alvos_livro)


def chave_pergunta(pergunta: str) -> str:
    """Hash da pergunta normalizada: sem acento, minusculas, pontuacao e
    espacos colapsados. Reformulacoes com pontuacao diferente caem na
    mesma chave."""
    texto = re.sub(r"[^a-z0-9 ]+", " ", norm(pergunta or ""))
    texto = re.sub(r"\s+", " ", texto).strip()
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()[:16]


def _resultado(estado, falhas, tentativa, agora, pacote, dispensa=False, motivo_bloqueio="", alvos_livro=None):
    registro = {
        "auditoria_id": f"SENT-{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}",
        # Chave da pergunta normalizada (hash, sem o texto): o MCP conta
        # tentativas por ela no log, numa janela de tempo.
        "chave": chave_pergunta(pacote.get("pergunta", "")),
        # O agora declarado pelo chamador, so como informacao (o MCP
        # sobrescreve o agora com o relogio do servidor).
        "agora_declarado": pacote.get("agora_declarado", ""),
        "versao": VERSAO,
        "data_hora": agora,
        "resultado": estado,
        "tentativa": tentativa,
        # Motivo do bloqueio (texto fixo do auditor, nunca conteudo do
        # usuario): o relatorio separa esgotamento de falha repetida.
        "motivo_bloqueio": motivo_bloqueio if estado == "BLOQUEADO" else "",
        "regras_violadas": sorted({f["regra"] for f in falhas}),
        "quantidade_falhas": len(falhas),
        # I3: o log guarda o tipo de reparo e o id, nunca o texto sugerido.
        "reparos": [{"tipo": f["reparo"]["tipo"], "evidencia": f.get("evidencia", "")}
                    for f in falhas if f.get("reparo")],
        "dispensa_auditoria_factual": dispensa,
        "alvos_livro": alvos_livro or {},
        "decisao_usuario": pacote.get("decisao_usuario", ""),
        # Pelo MCP: nomes dos campos de politica enviados pelo agente e
        # descartados (so os nomes, nunca os valores).
        "campos_declarados": pacote.get("campos_declarados", []),
        # "real" ou "teste": a linha de base conta so as auditorias reais.
        "origem": "teste" if pacote.get("teste") or os.environ.get("SENTINELA_TESTE") else "real",
    }
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(registro, ensure_ascii=False) + "\n")
    except Exception:
        if estado == "OK" and not dispensa:
            estado = "BLOQUEADO"
            motivo_bloqueio = "falha tecnica ao registrar a auditoria"
    linhas = [f"RESULTADO: {estado}", f"VERSAO: {VERSAO}"]
    if estado == "OK":
        linhas += ["REGRAS: APROVADAS", "EVIDENCIAS: VERIFICADAS",
                   "PENDENCIAS: NENHUMA", "DECISAO: RESPOSTA LIBERADA."]
    elif estado == "RETRY":
        f = falhas[0]
        linhas += [f"REGRA VIOLADA: {f['regra']}",
                   f"TRECHO PROBLEMATICO: {f['trecho']}",
                   f"EVIDENCIA: {f['evidencia'] or 'ausente'}",
                   f"MOTIVO: {f['motivo']}",
                   f"CORRECAO NECESSARIA: {f['correcao']}",
                   f"TENTATIVA: {tentativa}/3",
                   "DECISAO: RESPOSTA DEVOLVIDA PARA CORRECAO."]
        if f.get("reparo"):
            linhas.append(f"REPARO SUGERIDO [{f['reparo']['tipo']}]: {f['reparo']['sugestao']}")
        for extra in falhas[1:]:
            linhas.append(f"FALHA ADICIONAL [{extra['regra']}]: {extra['motivo']}")
            if extra.get("reparo"):
                linhas.append(f"REPARO SUGERIDO [{extra['reparo']['tipo']}]: {extra['reparo']['sugestao']}")
    else:
        linhas += [f"MOTIVO: {motivo_bloqueio or 'insuficiencia de evidencias'}",
                   "VERIFICACOES NAO EXECUTADAS: " + (", ".join(sorted({f['regra'] for f in falhas})) or "nenhuma"),
                   "DECISAO: NAO LIBERAR COMO RESPOSTA CONFIRMADA."]
    return {"estado": estado, "falhas": falhas, "registro": registro,
            "alvos_livro": alvos_livro or {}, "texto": "\n".join(linhas)}


def main() -> int:
    if len(sys.argv) < 2:
        print("uso: python3 sentinela.py pacote.json")
        return 2
    try:
        pacote = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
        resultado = auditar(pacote)
    except Exception as e:
        print("RESULTADO: BLOQUEADO")
        print(f"MOTIVO: falha tecnica do auditor ({type(e).__name__})")
        print("DECISAO: NAO LIBERAR COMO RESPOSTA CONFIRMADA.")
        return 1
    print(resultado["texto"])
    return 0 if resultado["estado"] == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
