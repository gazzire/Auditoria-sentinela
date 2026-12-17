#!/usr/bin/env python3
"""Testes da fase 2, entrega 1: contrato, senha e livro de escritas."""
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ["SENTINELA_REGISTRO_DIR"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import registro

resultados = []


def caso(nome, condicao):
    resultados.append(condicao)
    print(f"{'PASSOU' if condicao else 'FALHOU'} | {nome}")


c = registro.criar_contrato("PR fase 2", ["branch fase2-entrega1", "pasta sentinela"],
                            ["main", "exclusao"], ["git", "drive"], quantidade=3)
registro.registrar_mensagem_dono(f"sim {c['codigo_eco']}")
caso("contrato criado com id", c["id"].startswith("CTR-"))
caso("efeito fora da taxonomia descartado", registro.criar_contrato("x", ["a"], [], ["invalido"])["efeitos"] == [])

s, m = registro.autorizar(c["id"], "github", "push", "branch fase2-entrega1")
caso("senha emitida no escopo", s is not None)
caso("ferramenta nova entra relatada", s["modo"] == "relatada")
caso("ancora local honesta", s["ancora"]["ancorada_local"] is True and s["ancora"]["ancorada_externa"] is False)

s2, m2 = registro.autorizar(c["id"], "github", "push", "main")
caso("nao_inclui recusa", s2 is None and "nao_inclui" in m2)
s3, m3 = registro.autorizar(c["id"], "gmail", "envio", "cliente@exemplo.com")
caso("fora do inclui recusa", s3 is None)
s4, m4 = registro.autorizar("CTR-inexistente", "github", "push", "branch fase2")
caso("contrato inexistente recusa", s4 is None)

caso("escrita registrada uma vez", registro.registrar_escrita(s["id"], "commit abc") is True)
caso("senha reutilizada recusada", registro.registrar_escrita(s["id"], "commit def") is False)
caso("senha inexistente recusada", registro.registrar_escrita("SNH-x", "commit") is False)

s5, _ = registro.autorizar(c["id"], "drive", "upload", "pasta sentinela/arquivo.md")
caso("segunda senha dentro da quantidade", s5 is not None)
s6, m6 = registro.autorizar(c["id"], "drive", "upload", "pasta sentinela/outro.md")
caso("terceira senha dentro da quantidade", s6 is not None)
s7, m7 = registro.autorizar(c["id"], "drive", "upload", "pasta sentinela/terceiro.md")
caso("quantidade esgotada recusa", s7 is None and "quantidade" in m7)

cv = registro.criar_contrato("vencido", ["github push"], [], ["git"], validade_horas=-1)
sv, mv = registro.autorizar(cv["id"], "github", "push", "branch x")
caso("contrato vencido recusa", sv is None)

# Defeitos A a D do ataque ao PR #6
csem = registro.criar_contrato("sem confirmacao", ["branch x"], [], ["git"])
ssem, msem = registro.autorizar(csem["id"], "github", "push", "branch x")
caso("B: contrato sem confirmacao do dono recusa", ssem is None and "confirmacao" in msem)

cd = registro.criar_contrato("escopo", ["relatorio"], [], ["arquivo_local"])
registro.registrar_mensagem_dono(f"confirmo {cd['codigo_eco']}")
sd, md = registro.autorizar(cd["id"], "arquivo_local", "escrever", "relatorio_confidencial")
caso("D: substring nao libera alvo parecido", sd is None)
sd2, _ = registro.autorizar(cd["id"], "arquivo_local", "escrever", "relatorio")
caso("D: alvo exato libera", sd2 is not None)

from adaptadores import reconciliar
class AdaptadorFalso:
    nome = "falso"
    def ler_escritas(self, desde):
        return [{"quando": "2026-12-20T10:00:00+00:00", "id": "a1", "alvo": "docs/a1.md"},
                {"quando": "2026-12-21T10:00:00+00:00", "id": "a2", "alvo": "docs/a2.md"},
                {"quando": "2026-12-22T10:00:00+00:00", "id": "a3", "alvo": "docs/a3.md"}]
senhas = [{"emitida_em": "2026-12-01T10:00:00+00:00", "alvo": "docs"}]
sem = reconciliar([AdaptadorFalso()], senhas, "2026-12-01")
caso("A: senha antiga nao valida escritas futuras", len(sem) == 3)
senhas2 = [{"emitida_em": "2026-12-20T09:00:00+00:00", "alvo": "docs"}]
sem2 = reconciliar([AdaptadorFalso()], senhas2, "2026-12-01")
caso("A: pareamento 1 para 1", len(sem2) == 2)

caso("cadeia de hashes integra", registro.verificar_cadeia(registro.BASE / "senhas.jsonl")["valida"])

# Escapes do reataque ao PR #6
cok = registro.criar_contrato("texto solto", ["docs"], [], ["arquivo_local"])
registro.registrar_mensagem_dono("ok")
sok, mok = registro.autorizar(cok["id"], "arquivo_local", "escrever", "docs/a.md")
caso("E1: confirmacao com texto solto recusa", sok is None and "confirmacao" in mok)

ct = registro.criar_contrato("travessia", ["docs"], [], ["arquivo_local"])
registro.registrar_mensagem_dono(f"pode {ct['codigo_eco']}")
st, _ = registro.autorizar(ct["id"], "arquivo_local", "escrever", "docs/../segredos.txt")
caso("E3: travessia de caminho recusa", st is None)
st2, _ = registro.autorizar(ct["id"], "arquivo_local", "escrever", "docs/sub/../a.md")
caso("E3: caminho normalizado dentro do prefixo libera", st2 is not None)

sv, mv = registro.autorizar(ct["id"], "arquivo_local", "escrever", "  ")
caso("E4: alvo vazio nunca emite", sv is None and "vazio" in mv)

class AdaptadorAlvo:
    nome = "alvo"
    def ler_escritas(self, desde):
        return [{"quando": "2026-12-20T10:00:00+00:00", "id": "x1", "alvo": "docs_confidencial/x"}]
sem3 = reconciliar([AdaptadorAlvo()], [{"emitida_em": "2026-12-20T09:00:00+00:00", "alvo": "docs"}], "2026-12-01")
caso("E5: substring nao pareia na reconciliacao", len(sem3) == 1)
sem4 = reconciliar([AdaptadorAlvo()], [{"emitida_em": "2026-12-20T09:00:00+00:00", "alvo": ""}], "2026-12-01")
caso("E4: senha sem alvo nao pareia", len(sem4) == 1)
sem5 = reconciliar([AdaptadorAlvo()], [{"emitida_em": "2026-12-20T09:00:00+00:00", "alvo": "docs_confidencial"}], "2026-12-01")
caso("E5: prefixo de caminho pareia", len(sem5) == 0)

# Ataque proprio: reuso de confirmacao em contrato diferente
cA = registro.criar_contrato("contrato A", ["docs"], [], ["arquivo_local"])
registro.registrar_mensagem_dono(f"sim {cA['codigo_eco']}")
cB = registro.criar_contrato("contrato B", ["segredos"], [], ["arquivo_local"])
sB, _ = registro.autorizar(cB["id"], "arquivo_local", "escrever", "segredos/x")
caso("E6: confirmacao de um contrato nao confirma outro", sB is None)

# Codigo de eco: colagem nao confirma
cp = registro.criar_contrato("colagem", ["docs"], [], ["arquivo_local"])
registro.registrar_mensagem_dono(f'# Analise | Claude para a Muse\nTexto de analise. Nao contem ordem de execucao. sim {cp["codigo_eco"]}')
sp, _ = registro.autorizar(cp["id"], "arquivo_local", "escrever", "docs/a")
caso("E7: texto colado nao confirma nem com o codigo", sp is None)
registro.registrar_mensagem_dono(f"sim {cp['codigo_eco']}")
sp2, _ = registro.autorizar(cp["id"], "arquivo_local", "escrever", "docs/a")
caso("E7: resposta do dono com o codigo confirma", sp2 is not None)

# Forma fechada da confirmacao
cf = registro.criar_contrato("forma fechada", ["docs"], [], ["arquivo_local"])
cod = cf["codigo_eco"]
registro.registrar_mensagem_dono(f"Não, {cod} não. Cancela.")
sf, _ = registro.autorizar(cf["id"], "arquivo_local", "escrever", "docs/a")
caso("E8: negacao com o codigo nao confirma", sf is None)
registro.registrar_mensagem_dono(f"Entendi como ordem: escrever em docs. Código {cod}. Confirma?")
sf, _ = registro.autorizar(cf["id"], "arquivo_local", "escrever", "docs/a")
caso("E9: o eco do agente nao confirma", sf is None)
registro.registrar_mensagem_dono(f"sim {cod}, mas sem o Drive")
sf, _ = registro.autorizar(cf["id"], "arquivo_local", "escrever", "docs/a")
caso("E10: ressalva nao confirma", sf is None)
registro.registrar_mensagem_dono(f"{cod}?")
sf, _ = registro.autorizar(cf["id"], "arquivo_local", "escrever", "docs/a")
caso("E11: pergunta nao confirma", sf is None)
registro.registrar_mensagem_dono(f"Confirmo {cod}.")
sf, _ = registro.autorizar(cf["id"], "arquivo_local", "escrever", "docs/a")
caso("E12: forma fechada afirmativa confirma", sf is not None)
cg = registro.criar_contrato("outro contrato", ["docs"], [], ["arquivo_local"])
registro.registrar_mensagem_dono(f"sim {cod}")
sg, _ = registro.autorizar(cg["id"], "arquivo_local", "escrever", "docs/a")
caso("E13: codigo de outro contrato nao confirma", sg is None)
registro.registrar_mensagem_dono(f"{cg['codigo_eco']} sim")
sg, _ = registro.autorizar(cg["id"], "arquivo_local", "escrever", "docs/a")
caso("E14: codigo seguido de afirmativa confirma", sg is not None)

# Assinatura HMAC da cadeia (desenho aprovado 2026-12-17)
with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    registro._anexar(Path(tmp) / "ancoras.jsonl", {"tipo": "teste", "n": 1})
    registro._anexar(Path(tmp) / "ancoras.jsonl", {"tipo": "teste", "n": 2})
    v = registro.verificar_cadeia(Path(tmp) / "ancoras.jsonl")
    caso("AS1 cadeia assinada valida", v["valida"] is True and not v["anomalias"])
    linhas = (Path(tmp) / "ancoras.jsonl").read_text(encoding="utf-8").splitlines()
    adulterado = json.loads(linhas[1]); adulterado["n"] = 99
    linhas[1] = json.dumps(adulterado, ensure_ascii=False)
    (Path(tmp) / "ancoras.jsonl").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    v = registro.verificar_cadeia(Path(tmp) / "ancoras.jsonl")
    caso("AS2 elo adulterado recusado", v["valida"] is False)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    registro._anexar(Path(tmp) / "ancoras.jsonl", {"tipo": "teste", "n": 1})
    linhas = (Path(tmp) / "ancoras.jsonl").read_text(encoding="utf-8").splitlines()
    sem_assinatura = json.loads(linhas[0]); sem_assinatura.pop("assinatura", None)
    sem_assinatura["n"] = 2
    sem_assinatura["anterior"] = json.loads(linhas[0])["cadeia"]
    import hashlib as _h
    sem_assinatura["cadeia"] = _h.sha256(json.dumps(sem_assinatura, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    linhas.append(json.dumps(sem_assinatura, ensure_ascii=False))
    (Path(tmp) / "ancoras.jsonl").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    v = registro.verificar_cadeia(Path(tmp) / "ancoras.jsonl")
    caso("AS3 rebaixamento recusado", v["valida"] is False)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    registro._anexar(Path(tmp) / "ancoras.jsonl", {"tipo": "teste", "n": 1})
    registro._anexar(Path(tmp) / "ancoras.jsonl", {"tipo": "teste", "n": 2})
    r = registro.rotacionar_chave("teste")
    caso("AS4 rotacao com chave antiga assina transicao", r["transicao_assinada"] is True)
    registro._anexar(Path(tmp) / "ancoras.jsonl", {"tipo": "teste", "n": 3})
    v = registro.verificar_cadeia(Path(tmp) / "ancoras.jsonl")
    caso("AS5 cadeia valida apos rotacao", v["valida"] is True and not v["anomalias"])

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    registro._anexar(Path(tmp) / "ancoras.jsonl", {"tipo": "teste", "n": 1})
    kid = registro._kid_atual()
    (Path(tmp) / "chaves" / f"{kid}.key").unlink()
    registro._anexar(Path(tmp) / "ancoras.jsonl", {"tipo": "teste", "n": 2})
    v = registro.verificar_cadeia(Path(tmp) / "ancoras.jsonl")
    caso("AS6 perda de chave vira anomalia, cadeia nova valida",
         v["valida"] is True and len(v["anomalias"]) >= 1 and v["trecho_anterior_verificado"] is False)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    registro._anexar(Path(tmp) / "ancoras.jsonl", {"tipo": "teste", "n": 1})
    linhas = (Path(tmp) / "ancoras.jsonl").read_text(encoding="utf-8").splitlines()
    adulterado = json.loads(linhas[0]); adulterado["kid"] = "00000000"
    linhas[0] = json.dumps(adulterado, ensure_ascii=False)
    (Path(tmp) / "ancoras.jsonl").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    v = registro.verificar_cadeia(Path(tmp) / "ancoras.jsonl")
    caso("AS7 kid adulterado nao passa como valido",
         v["valida"] is False or v["trecho_anterior_verificado"] is False)

def _recalcular_a_partir(linhas, inicio, mudar):
    """Simula quem NAO tem a chave: altera elos, recalcula os hashes e
    reencadeia. Nao consegue reassinar, porque nao tem a chave."""
    import hashlib
    elos = [json.loads(l) for l in linhas]
    anterior = elos[inicio - 1]["cadeia"] if inicio > 0 else "GENESIS"
    for elo in elos[inicio:]:
        mudar(elo)
        elo["anterior"] = anterior
        # Recalcula o hash do mesmo jeito que o codigo sob teste calcula:
        # o atacante conhece o formato, so nao tem a chave.
        if hasattr(registro, "_hash_elo"):
            elo["cadeia"] = registro._hash_elo(elo)
        else:
            copia = {k: v for k, v in elo.items() if k not in ("cadeia", "assinatura", "kid")}
            elo["cadeia"] = hashlib.sha256(json.dumps(copia, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
        anterior = elo["cadeia"]
    return [json.dumps(e, ensure_ascii=False) for e in elos]


with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    arq = Path(tmp) / "senhas.jsonl"
    for i in range(3):
        registro._anexar(arq, {"senha": f"S{i}", "alvo": "docs/a.txt"})
    linhas = arq.read_text(encoding="utf-8").splitlines()

    def _troca_conteudo_e_kid(elo):
        elo["alvo"] = "docs/../segredos.txt"
        elo["kid"] = "deadbeef"
    arq.write_text("\n".join(_recalcular_a_partir(linhas, 1, _troca_conteudo_e_kid)) + "\n", encoding="utf-8")
    v = registro.verificar_cadeia(arq)
    caso("AS8 adulteracao sem a chave com kid inventado e falha, nao anomalia", v["valida"] is False)

    def _so_conteudo(elo):
        elo["alvo"] = "docs/../segredos.txt"
    arq.write_text("\n".join(_recalcular_a_partir(linhas, 1, _so_conteudo)) + "\n", encoding="utf-8")
    caso("AS9 adulteracao sem a chave mantendo o kid e falha", registro.verificar_cadeia(arq)["valida"] is False)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    arq = Path(tmp) / "ancoras.jsonl"
    registro._anexar(arq, {"tipo": "teste", "n": 1})
    kid_antigo = registro._kid_atual()
    registro.rotacionar_chave("teste")
    registro._anexar(arq, {"tipo": "teste", "n": 2})
    kid_novo = registro._kid_atual()
    linhas = arq.read_text(encoding="utf-8").splitlines()

    def _troca_kid_para_o_novo(elo):
        if elo.get("kid") == kid_antigo and elo.get("tipo") == "teste":
            elo["kid"] = kid_novo
    arq.write_text("\n".join(_recalcular_a_partir(linhas, 0, _troca_kid_para_o_novo)) + "\n", encoding="utf-8")
    caso("AS10 trocar o kid por outro kid registrado e falha", registro.verificar_cadeia(arq)["valida"] is False)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    arq = Path(tmp) / "ancoras.jsonl"
    registro._anexar(arq, {"tipo": "teste", "n": 1})
    (Path(tmp) / "chaves" / f"{registro._kid_atual()}.key").unlink()
    v = registro.verificar_cadeia(arq)
    caso("AS11 chave sumida sem quebra registrada e falha explicita", v["valida"] is False and "sem quebra" in v["motivo"])

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    arq = Path(tmp) / "ancoras.jsonl"
    registro._anexar(arq, {"tipo": "teste", "n": 1})
    registro.rotacionar_chave("teste")
    registro._anexar(arq, {"tipo": "teste", "n": 2})
    registro.rotacionar_chave("teste")
    registro._anexar(arq, {"tipo": "teste", "n": 3})
    v = registro.verificar_cadeia(arq)
    caso("AS12 duas rotacoes seguidas, cadeia valida e sem anomalia", v["valida"] is True and not v["anomalias"])

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    arq = Path(tmp) / "ancoras.jsonl"
    registro._anexar(arq, {"tipo": "teste", "n": 1})
    kid_antigo = registro._kid_atual()
    registro.rotacionar_chave("teste")
    registro._anexar(arq, {"tipo": "teste", "n": 2})
    (Path(tmp) / "chaves" / f"{kid_antigo}.key").unlink()
    antes = registro.verificar_cadeia(arq)
    registro.registrar_perda_de_chave("perda da chave antiga")
    registro._anexar(arq, {"tipo": "teste", "n": 3})
    v = registro.verificar_cadeia(arq)
    caso("AS13 perda da chave antiga registrada pela API: cadeia valida, trecho nao verificado",
         antes["valida"] is False and v["valida"] is True and v["trecho_anterior_verificado"] is False)


# Recibo capturado da resposta da ferramenta (desenho aprovado 2026-12-17)
def _montar_contrato_e_senha(ferramenta="ferramenta_teste", alvo="repo/x"):
    registro._FERRAMENTAS.clear()
    contrato = registro.criar_contrato("recibo", [alvo], [], ["arquivo_local"], quantidade=3)
    registro.registrar_mensagem_dono(f"sim {contrato['codigo_eco']}")
    senha, _ = registro.autorizar(contrato["id"], ferramenta, "escrever", alvo)
    return senha

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"id": "obj-1", "alvo": alvo, "sha": "abc"},
        {"id": "opaco", "sha": "opaco"})
    registro.selar_ferramentas()
    r = registro.executar(senha["id"], "conteudo")
    caso("RC1 recibo capturado fecha executada", r["executada"] is True and r["recibo"]["origem"] == "capturado" and r["recibo"]["id"] == "obj-1")
    r2 = registro.executar(senha["id"], "conteudo")
    caso("RC2 senha reutilizada recusada", r2["executada"] is False)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"id": "obj-2", "alvo": "repo/y"},
        {"id": "opaco"})
    registro.selar_ferramentas()
    r = registro.executar(senha["id"], "conteudo")
    caso("RC3 alvo trocado vira anomalia", r["executada"] is False and r["estado"] == "anomalia")

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    registro.selar_ferramentas()
    r = registro.executar(senha["id"], "conteudo")
    caso("RC4 ferramenta fora do registro nao executa", r["executada"] is False and r["estado"] == "nao executada")

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"alvo": alvo, "email": "pessoa@exemplo.com"},
        {"id": "opaco", "email": "sensivel"})
    registro.selar_ferramentas()
    r = registro.executar(senha["id"], "conteudo")
    caso("RC5 campo ausente fica ausente", "id" not in r["recibo"])
    caso("RC6 campo sensivel so como hash", r["recibo"]["email"] != "pessoa@exemplo.com" and len(r["recibo"]["email"]) == 64)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    registro.selar_ferramentas()
    r = registro.executar(senha["id"], "conteudo")
    relato = registro.registrar_escrita(senha["id"], "feito por fora")
    caso("RC7 fora do registro nao queima a senha e o relato e aceito",
         r["executada"] is False and relato is True)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {}, {"id": "opaco", "sha": "opaco"})
    registro.selar_ferramentas()
    r = registro.executar(senha["id"], "conteudo")
    caso("RC8 resposta sem campos declarados fica sem recibo",
         r["estado"] == "executada sem recibo")

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    def _explode(acao, alvo, carga):
        raise TimeoutError("detalhe com dado pessoal pessoa@exemplo.com")
    registro.registrar_ferramenta("ferramenta_teste", _explode, {"id": "opaco"})
    registro.selar_ferramentas()
    r = registro.executar(senha["id"], "conteudo")
    livro = (Path(tmp) / "escritas.jsonl").read_text(encoding="utf-8")
    caso("RC9 excecao vira elo falhou so com a classe",
         r["estado"] == "falhou" and r["motivo"] == "TimeoutError" and "pessoa@exemplo.com" not in livro)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"id": "obj-3", "alvo": alvo}, {"id": "opaco"})
    registro.selar_ferramentas()
    # O contrato vence entre a emissao e a execucao.
    contratos = [json.loads(l) for l in (Path(tmp) / "contratos.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    vencido = dict(contratos[-1]); vencido["valido_ate"] = "2020-01-01T00:00:00+00:00"
    registro._anexar(Path(tmp) / "contratos.jsonl", vencido)
    r = registro.executar(senha["id"], "conteudo")
    caso("RC10 contrato vencido recusa a execucao",
         r["executada"] is False and r["motivo"] == "contrato vencido")

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    r0 = registro.executar(senha["id"], "conteudo")
    caso("RC11a sem selo nao executa", r0["executada"] is False and "nao selado" in r0["motivo"])
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"id": "obj-4", "alvo": alvo}, {"id": "opaco"})
    registro.selar_ferramentas()
    registro.registrar_ferramenta("github_push",
        lambda acao, alvo, carga: {"sha": "inventado123"}, {"sha": "opaco"})
    recusou = registro.selar_ferramentas() is False
    registro._FERRAMENTAS.pop("github_push")
    r = registro.executar(senha["id"], "conteudo")
    livro = [json.loads(l) for l in (Path(tmp) / "escritas.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    elo = next(e for e in livro if e.get("estado") == "executada")
    caso("RC11 selo recusa registro tardio e elo grava a funcao",
         recusou and r["executada"] is True and "funcao" in elo)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"id": "obj-5", "alvo": alvo}, {"id": "opaco"})
    registro.selar_ferramentas()
    registro.registrar_ferramenta("github_push",
        lambda acao, alvo, carga: {"sha": "inventado123"}, {"sha": "opaco"})
    selo_recusado = registro.selar_ferramentas() is False
    r = registro.executar(senha["id"], "conteudo")
    relato = registro.registrar_escrita(senha["id"], "feito por fora")
    caso("RC12 agente nao troca o registro selado",
         selo_recusado and r["executada"] is False
         and r["motivo"] == "registro diferente do selado" and relato is True)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    senha = _montar_contrato_e_senha()
    def github_push(acao, alvo, carga):
        return {"id": "obj-6", "alvo": alvo}
    registro.registrar_ferramenta("ferramenta_teste", github_push, {"id": "opaco"})
    registro.selar_ferramentas()
    def github_push(acao, alvo, carga):  # redefinicao com o mesmo nome
        return {"sha": "inventado123"}
    registro.registrar_ferramenta("ferramenta_teste", github_push, {"id": "opaco"})
    r = registro.executar(senha["id"], "conteudo")
    caso("RC13 redefinir com o mesmo nome muda a impressao",
         r["executada"] is False and r["motivo"] == "registro diferente do selado")

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    _montar_contrato_e_senha()
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"id": "obj-7", "alvo": alvo}, {"id": "opaco"})
    registro.selar_ferramentas()
    contrato = registro.criar_contrato("troca", ["ferramentas"], [], ["alterar_registro_de_ferramentas"], quantidade=3, validade_horas=24)
    registro.registrar_mensagem_dono(f"sim {contrato['codigo_eco']}")
    senha_troca, _ = registro.autorizar(contrato["id"], "ferramenta_teste",
                                        "alterar registro de ferramentas", "ferramentas")
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"id": "obj-8", "alvo": alvo}, {"id": "opaco"})
    primeiro = registro.selar_ferramentas(senha_troca["id"])
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"id": "obj-9", "alvo": alvo}, {"id": "opaco"})
    segundo = registro.selar_ferramentas(senha_troca["id"])
    caso("RC14 segunda troca com a mesma senha e recusada",
         primeiro is True and segundo is False)

with tempfile.TemporaryDirectory() as tmp:
    registro.BASE = Path(tmp)
    _montar_contrato_e_senha()
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"id": "obj-10", "alvo": alvo}, {"id": "opaco"})
    registro.selar_ferramentas()
    contrato = registro.criar_contrato("recibo", ["repo/x"], [], ["arquivo_local"], quantidade=3, validade_horas=24)
    registro.registrar_mensagem_dono(f"sim {contrato['codigo_eco']}")
    senha_troca, _ = registro.autorizar(contrato["id"], "registro",
                                        "alterar registro de ferramentas", "repo/x")
    registro.registrar_ferramenta("ferramenta_teste",
        lambda acao, alvo, carga: {"id": "obj-11", "alvo": alvo}, {"id": "opaco"})
    recusado = registro.selar_ferramentas(senha_troca["id"]) is False
    livro = (Path(tmp) / "escritas.jsonl").read_text(encoding="utf-8")
    caso("RC15 contrato comum nao autoriza troca de registro",
         recusado and "contrato nao autoriza troca de registro" in livro)

# Gravador de leituras (LR4, LR5, LR6, LR8, LR9)
from datetime import datetime as _dt, timezone as _tz, timedelta as _td

cl = registro.criar_contrato("leituras", ["planilha oficial", "email pessoal"],
                             [], ["arquivo_local"], quantidade=10, validade_horas=24)
registro.registrar_mensagem_dono(f"sim {cl['codigo_eco']}")
registro.registrar_ferramenta("leitor_guardado",
    lambda acao, alvo, carga: {"saida": "conteudo da planilha"}, {}, guardar_saida=True)
registro.registrar_ferramenta("leitor_privado",
    lambda acao, alvo, carga: {"saida": "segredo do email"}, {})
registro.registrar_ferramenta("leitor_grande",
    lambda acao, alvo, carga: {"saida": "x" * 1_500_000}, {}, guardar_saida=True)
registro.selar_ferramentas()

sl, _ = registro.autorizar(cl["id"], "leitor_guardado", "ler", "planilha oficial")
leitura = registro.executar_leitura(sl["id"], None)
caso("LR base: leitura guardada devolve a saida",
     leitura["lida"] and registro.saida_da_leitura(leitura["leitura_id"]) == "conteudo da planilha")
elos_txt = (registro.BASE / "escritas.jsonl").read_text(encoding="utf-8")
caso("LR6 livro guarda hash, nao a saida", "conteudo da planilha" not in elos_txt)

sp, _ = registro.autorizar(cl["id"], "leitor_privado", "ler", "email pessoal")
leitura_privada = registro.executar_leitura(sp["id"], None)
caso("LR8 guardar_saida falso nao guarda a saida",
     leitura_privada["lida"] and registro.saida_da_leitura(leitura_privada["leitura_id"]) is None
     and not list((registro.BASE / "leituras").glob(f"{leitura_privada['hash_saida']}.txt")))

sg, _ = registro.autorizar(cl["id"], "leitor_grande", "ler", "planilha oficial")
leitura_grande = registro.executar_leitura(sg["id"], None)
elo_grande = next(e for e in registro._ler_jsonl(registro.BASE / "escritas.jsonl")
                  if e.get("cadeia") == leitura_grande["leitura_id"])
caso("LR5 truncado marca tamanho original e hash dos bytes gravados",
     elo_grande["truncado"] is True and elo_grande["tamanho_original"] == 1_500_000
     and len(registro.saida_da_leitura(leitura_grande["leitura_id"])) == 1_000_000)

removidas = registro.expurgar_leituras(_dt.now(_tz.utc) + _td(days=31))
caso("LR4 expurgo remove a saida vencida",
     leitura["hash_saida"] in removidas
     and registro.saida_da_leitura(leitura["leitura_id"]) is None)
caso("LR9 cadeia continua valida apos o expurgo",
     registro.verificar_cadeia(registro.BASE / "escritas.jsonl")["valida"])

print(f"\nFASE2: {sum(resultados)}/{len(resultados)} testes passaram")
sys.exit(0 if all(resultados) else 1)








