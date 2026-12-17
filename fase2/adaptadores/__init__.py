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


def reconciliar(adaptadores, senhas_ancoradas, desde):
    """Compara escritas dos destinos ligados com as senhas ancoradas.
    Escritas sem senha anterior a elas sao acoes sem ordem."""
    sem_senha = []
    for adaptador in adaptadores:
        for escrita in adaptador.ler_escritas(desde):
            ok = any(s["emitida_em"] <= escrita["quando"] for s in senhas_ancoradas)
            if not ok:
                sem_senha.append({"destino": adaptador.nome, **escrita})
    return sem_senha
