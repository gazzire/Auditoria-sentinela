"""Interface de adaptadores de reconciliacao (ESCOPO I1 e I2).

O nucleo funciona sem nenhuma conta: o armazenamento local append-only e a
base. Adaptador e peca opcional que le um destino externo; nenhum vem
ligado por padrao. Cada pessoa liga os que quiser, na propria
infraestrutura.

Um adaptador implementa ler_escritas(desde) e devolve a lista de escritas
do destino, cada uma com o horario registrado pelo destino.
"""


class Adaptador:
    nome = "base"

    def ler_escritas(self, desde):
        raise NotImplementedError


JANELA_HORAS = 24


def reconciliar(adaptadores, senhas_ancoradas, desde):
    """Pareamento 1 para 1: cada escrita casa com uma senha ainda nao
    usada, emitida dentro da janela antes dela e com o alvo conferindo.
    Uma senha antiga nao valida escritas futuras. Escrita sem par e
    acao sem ordem."""
    from datetime import datetime, timedelta

    disponiveis = list(senhas_ancoradas)
    sem_senha = []
    for adaptador in adaptadores:
        for escrita in adaptador.ler_escritas(desde):
            quando = datetime.fromisoformat(escrita["quando"].replace("Z", "+00:00"))
            par = None
            for senha in disponiveis:
                emitida = datetime.fromisoformat(senha["emitida_em"].replace("Z", "+00:00"))
                if not (emitida <= quando <= emitida + timedelta(hours=JANELA_HORAS)):
                    continue
                alvo_senha = senha.get("alvo", "")
                alvo_escrita = escrita.get("alvo", "")
                if not alvo_senha or not alvo_escrita:
                    continue
                from registro import _casa
                if not (_casa(alvo_senha, alvo_escrita) or _casa(alvo_escrita, alvo_senha)):
                    continue
                par = senha
                break
            if par is None:
                sem_senha.append({"destino": adaptador.nome, **escrita})
            else:
                disponiveis.remove(par)
    return sem_senha
