"""Relatorio semanal da Auditoria Sentinela, somente a partir do log real."""

import json
import os
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

LOG = Path(os.environ.get("SENTINELA_LOG") or (Path(__file__).resolve().parent / "auditorias.jsonl"))
CORRECOES = Path(__file__).resolve().parent / "correcoes_usuario.jsonl"


def main() -> None:
    if not LOG.exists():
        print("RELATORIO SEMANAL SENTINELA: sem dados registrados ainda.")
        return
    limite = datetime.now(timezone.utc) - timedelta(days=7)
    registros = []
    testes = 0
    for linha in LOG.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(linha)
            quando = datetime.fromisoformat(r["data_hora"].replace("Z", "+00:00"))
            if quando.tzinfo is None:
                quando = quando.replace(tzinfo=timezone.utc)
            # Auditorias de teste nao entram na linha de base.
            if quando >= limite and r.get("origem", "real") != "teste":
                registros.append(r)
            elif quando >= limite:
                testes += 1
        except Exception:
            continue
    if not registros:
        print("RELATORIO SEMANAL SENTINELA: nenhuma auditoria real nos ultimos 7 dias.")
        return
    resultados = Counter(r["resultado"] for r in registros)
    regras = Counter(regra for r in registros for regra in r.get("regras_violadas", []))
    print("RELATORIO SEMANAL AUDITORIA SENTINELA")
    print(f"Auditorias: {len(registros)}")
    print(f"Aprovadas: {resultados.get('OK', 0)}")
    print(f"RETRY: {resultados.get('RETRY', 0)}")
    print(f"Bloqueadas: {resultados.get('BLOQUEADO', 0)}")
    print(f"Nao verificadas: {resultados.get('NAO VERIFICADO', 0)}")
    # Atrito: bloqueio por esgotamento de tentativas (a regra travou uma
    # tarefa ate o fim) e taxa de aprovacao na primeira tentativa.
    # O auditor bloqueia na 3a tentativa reprovada ("tres ciclos de correcao
    # esgotados") ou quando a mesma falha se repete em duas versoes seguidas.
    # Log antigo, sem o motivo: conta como esgotamento a partir da 3a.
    def _motivo(r):
        if "motivo_bloqueio" in r:
            return r.get("motivo_bloqueio") or ""
        return "tres ciclos de correcao esgotados" if int(r.get("tentativa", 0) or 0) >= 3 else ""
    bloqueados = [r for r in registros if r.get("resultado") == "BLOQUEADO"]
    esgotadas = sum(1 for r in bloqueados if "esgotad" in _motivo(r))
    repetidas = sum(1 for r in bloqueados if "mesma falha" in _motivo(r))
    outros_bloqueios = len(bloqueados) - esgotadas - repetidas
    primeiras = [r for r in registros if int(r.get("tentativa", 1) or 1) == 1]
    ok_primeira = sum(1 for r in primeiras if r.get("resultado") == "OK")
    print(f"Bloqueios por esgotamento de tentativas: {esgotadas}")
    print(f"Bloqueios por falha repetida em duas versoes: {repetidas}")
    if outros_bloqueios:
        print(f"Bloqueios por outro motivo: {outros_bloqueios}")
    if primeiras:
        print(f"Aprovadas na primeira tentativa: {ok_primeira}/{len(primeiras)}")
    print(f"Auditorias de teste fora da conta: {testes}")
    if regras:
        print("Regra que mais reprovou: " + regras.most_common(1)[0][0])
        for regra, total in regras.most_common():
            print(f"  {regra}: {total}")
    # Metrica principal: correcoes do usuario (quantas vezes ele segurou a linha)
    if CORRECOES.exists():
        semana = []
        for linha in CORRECOES.read_text(encoding="utf-8").splitlines():
            try:
                c = json.loads(linha)
                quando = datetime.fromisoformat(c["data_hora"].replace("Z", "+00:00"))
                if quando.tzinfo is None:
                    quando = quando.replace(tzinfo=timezone.utc)
                if quando >= limite:
                    semana.append(c)
            except Exception:
                continue
        print(f"Correcoes do usuario na semana (vezes que ele segurou a linha): {len(semana)}")
        tipos = Counter(c.get("tipo", "sem tipo") for c in semana)
        for tipo, total in tipos.most_common():
            print(f"  {tipo}: {total}")
        com_sentinela = sum(1 for c in semana if c.get("sentinela_rodou"))
        print(f"  Dessas, com a Sentinela tendo rodado: {com_sentinela}")
        falsos = sum(1 for c in semana if "falso" in str(c.get("tipo", "")).lower())
        print(f"  Falsos positivos confirmados pelo usuario: {falsos}")


if __name__ == "__main__":
    main()
