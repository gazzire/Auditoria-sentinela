# Pecas aprovadas pelo dono em 2026-12-17

## Portal do meio (tema "evidencia", fechado)

Funcao: garantir que toda afirmacao liberada tenha origem gravada, classe atribuida por codigo e suporte conferido, sem depender da declaracao do gerador.

1. Gravador de leituras: saida completa, ferramenta, fonte, hash, hora, conteudo. O gerador nao escreve aqui.
2. Livro de escritas: arquivos, mensagens anteriores do agente, memorias salvas e saidas de subagentes. Leitura dessas origens nunca e primaria, no maximo classe E.
3. Classe atribuida pelo gravador: fonte primaria externa lida agora A; secundaria confiavel B; trecho de busca B; declaracao do dono C; relato de agente R, abaixo de B; memoria e historico D; produzido pelo agente E. Classe declarada pelo gerador e ignorada.
4. Origem obrigatoria de numero: campo (ev12.restantes), ancora com vinculo de vizinhanca (numero mais proximo do rotulo, sem outro numero entre eles; equidistancia NAO VERIFICADO; tabela por linha e coluna), ou derivado classe E com formula refeita. Sem origem: NAO VERIFICADO.
5. Trecho montado pelo codigo em volta da ancora, janela fixa, uma expansao registrada.
6. Janela de contradicao com escopo de entidade: a entidade e definida so por codigo, a partir da estrutura (mesma chave de objeto, mesma linha de tabela, mesma secao do documento); mesmo rotulo e mesma entidade com valores diferentes e contradicao apresentada, nunca escondida; sem entidade determinavel, as ocorrencias vao ao verificador marcadas "possivel conflito", sem selo de contradicao e sem descarte.
7. Verificador fatorizado: entrada afirmacao, trecho montado e ocorrencias conflitantes; nunca recebe o rascunho nem o raciocinio do gerador; saida fechada SUSTENTA, PARCIAL, NAO SUSTENTA, CONTRADIZ, com citacao literal conferida pelo codigo. So SUSTENTA com citacao libera.
8. Juiz em codigo: OK; classe insuficiente NAO VERIFICADO; contradicao ou NAO SUSTENTA gera RETRY so na afirmacao; PARCIAL gera RETRY de qualificacao; mesma falha duas vezes ou terceiro ciclo BLOQUEADO; falha do auditor NAO VERIFICADO.

Limites: inferencia semantica errada que atravessa as camadas existe e e declarada; verificador do mesmo modelo reduz, nao elimina; a Sentinela confere fidelidade a fonte, nao a verdade do mundo; sem hook de bloqueio, disciplina com deteccao.

## Portal de entrada (fechado)

Funcao: decidir antes de qualquer acao se a mensagem e conversa, pergunta ou ordem, e escrever o contrato.

1. Classificacao por codigo: sem verbo de acao, conversa; interrogativa ou condicional, pergunta; verbo de acao nas palavras do dono fora de citacao, ordem candidata; verbo dentro de colagem, conversa; texto dirigido ao dono pelo nome ou segunda pessoa, colagem provavel com eco nivel 2 se houver acao. Texto colado nunca e ordem; ordem so nas palavras do dono.
2. Contrato: objeto resolvido para um item do projeto ativo, inclui, nao inclui, efeitos colaterais por taxonomia fixa (Drive, envio, publicacao, instalacao, exclusao, gasto), quantidade pedida, identificador e validade.
3. Niveis de eco: nivel 0 sem eco so para arquivo ou dado local com quatro provas (forma nao interrogativa, snapshot datado no inicio da ordem, objeto resolvido no projeto ativo, ate N igual a 5 acoes); nivel 1 eco de uma linha (prova falhou, escrita em sistema externo, mais de um passo, pergunta sobre artefato existente com resposta e proposta); nivel 2 eco completo (objeto ambiguo, propostas abertas, colagem ou adocao, condicional ou negacao, efeito online ou irreversivel, objeto fora do projeto ativo). Nunca eco: conversa, leitura, pergunta conceitual.
4. Eco montado pelo codigo a partir do contrato, com "diferente do anterior" quando o escopo muda. Efeito online nunca implicito.
5. Confirmacao por bloco de mensagens do dono: "sim" sem ressalva confirma; ressalva refaz o eco e anula o anterior; identificador, consumo unico, validade; proposta vencida gera eco novo, nao se executa com "executa" solto.
6. Autorizacoes permanentes: arquivo do dono, escopo exato (tarefa, destino, frequencia), data de revisao e o N. O agente nunca cria nem amplia.
7. Ligacao: no portal do meio, cada chamada e conferida contra o contrato antes de executar; fora do contrato, parada imediata, relatorio de estado parcial, oferta de restauracao pelo snapshot, depois eco nivel 2. Na saida, quantidade, escopo e acoes conferidos contra o contrato.

Limites: classificacao por texto erra com voz transcrita, o nivel 1 e a rede; confirmacao reflexa reduz, nao zera; na Muse, a trava final online e o cartao de permissao.

Medicao dos dois portais: correcoes do dono por tipo e por semana (acao sem ordem, objeto errado, efeito nao pedido, ordem travada sem necessidade, proposta nao pedida); taxa de eco; correcoes em ordens nivel 0 fazem o N descer; todo numero de teste em textos e gerado pela execucao.
