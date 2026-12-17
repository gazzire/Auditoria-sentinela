# Auditoria Sentinela 3.0

Documento unico do desenho, refinado em rodadas entre duas IAs com o dono como ponte e decisor final.

Status: desenho 3.0 aprovado pelo dono em 2026-12-17.

## Principio

Compreender antes de responder; comprovar antes de afirmar; auditar antes de liberar. Objetivo final: impedir que uma resposta incorreta seja apresentada como correta.

Convergentes perguntam "isso esta certo?". Divergentes perguntam "como isso pode estar errado?", com objecao so valendo com prova e juiz em codigo decidindo. O divergente ve so afirmacao e fonte, nunca o raciocinio do gerador.

## Registro unico

Um so lugar guarda: contrato da entrada, evidencias com hash e hora, livro de escritas, objetos de teste, objecoes com prova, vereditos e o log de auditorias. A evidencia nasce do registro, nao da declaracao do gerador.

Arquivo de politica do dono: um so arquivo sob controle do dono guarda assuntos fechados com excecoes, regras de comunicacao (sem travessao longo, sem desculpa de abertura), autorizacoes permanentes com escopo exato e data de revisao, e o orcamento N. O agente nunca cria nem amplia esse arquivo. Os tres portais consultam o arquivo de politica: a entrada antes de escrever o contrato, o meio ao conferir chamadas contra autorizacoes e o N, a saida ao varrer o texto montado.

Classes de evidencia, atribuidas pelo gravador e nunca pelo gerador: A fonte primaria externa lida agora; B fonte secundaria confiavel lida agora e trecho de busca; C declaracao direta do dono; R relato de agente, abaixo de B; D memoria e historico; E derivado com operandos e formula refeita, e tudo que o proprio agente produziu.

## Portal de entrada

Decide antes de qualquer acao se a mensagem e conversa, pergunta ou ordem, e escreve o contrato.

1. Classificacao por codigo: sem verbo de acao, conversa; interrogativa ou condicional, pergunta; verbo de acao nas palavras do dono fora de citacao, ordem candidata; verbo dentro de colagem, conversa; texto dirigido ao dono pelo nome ou segunda pessoa, colagem provavel com eco nivel 2 se houver acao. Texto colado nunca e ordem; ordem so nas palavras do dono fora de citacao.
2. Contrato: antes de escrever o contrato, a entrada consulta o arquivo de politica do dono; tema fechado sem excecao aplicavel nao vira objeto de ordem nem de resposta. Campos: objeto resolvido para um item do projeto ativo, inclui, nao inclui, efeitos colaterais por taxonomia fixa (Drive, envio, publicacao, instalacao, exclusao, gasto), quantidade pedida, identificador e validade.
3. Niveis de eco: nivel 0 sem eco so para arquivo ou dado local com quatro provas (forma nao interrogativa nem condicional, snapshot datado no inicio da ordem, objeto resolvido no projeto ativo, ate N igual a 5 acoes); nivel 1 eco de uma linha (prova falhou, escrita em sistema externo, mais de um passo, pergunta sobre artefato existente com resposta e proposta); nivel 2 eco completo (objeto ambiguo, propostas abertas, colagem ou adocao, condicional ou negacao, efeito online ou irreversivel, objeto fora do projeto ativo). Nunca eco: conversa, leitura, pergunta conceitual.
4. Eco montado pelo codigo a partir do contrato, com "diferente do anterior" quando o escopo muda. Efeito online nunca implicito.
5. Confirmacao por bloco de mensagens do dono: "sim" sem ressalva confirma; ressalva refaz o eco e anula o anterior; identificador, consumo unico, validade; proposta vencida gera eco novo, nao se executa com "executa" solto.
6. Autorizacoes permanentes: arquivo do dono, escopo exato (tarefa, destino, frequencia), data de revisao e o N. O agente nunca cria nem amplia.
7. Ligacao: no portal do meio, cada chamada e conferida contra o contrato antes de executar; fora do contrato, parada imediata, relatorio de estado parcial, oferta de restauracao pelo snapshot, depois eco nivel 2. Na saida, quantidade, escopo e acoes conferidos contra o contrato.

## Portal do meio

Garante que toda afirmacao liberada tenha origem gravada, classe atribuida por codigo e suporte conferido.

1. Gravador de leituras: saida completa, ferramenta, fonte, hash, hora, conteudo. O gerador nao escreve aqui.
2. Livro de escritas: arquivos, mensagens anteriores do agente, memorias salvas e saidas de subagentes. Leitura dessas origens nunca e primaria, no maximo classe E.
3. Classe atribuida pelo gravador conforme a origem. Classe declarada pelo gerador e ignorada.
4. Origem obrigatoria de numero: campo (ev12.restantes), ancora com vinculo de vizinhanca (numero mais proximo do rotulo, sem outro numero entre eles; equidistancia NAO VERIFICADO; tabela por linha e coluna), ou derivado classe E com formula refeita. Sem origem: NAO VERIFICADO.
5. Trecho montado pelo codigo em volta da ancora, janela fixa, uma expansao registrada.
6. Janela de contradicao com escopo de entidade: entidade definida so por codigo a partir da estrutura; mesmo rotulo e mesma entidade com valores diferentes e contradicao apresentada, nunca escondida; sem entidade determinavel, "possivel conflito", sem selo e sem descarte.
7. Verificador fatorizado: entrada afirmacao, trecho montado e ocorrencias conflitantes; nunca recebe o rascunho nem o raciocinio do gerador; saida fechada SUSTENTA, PARCIAL, NAO SUSTENTA, CONTRADIZ, com citacao literal conferida pelo codigo. So SUSTENTA com citacao libera.
8. Juiz em codigo: OK; classe insuficiente NAO VERIFICADO; contradicao ou NAO SUSTENTA gera RETRY so na afirmacao; PARCIAL gera RETRY de qualificacao; mesma falha duas vezes ou terceiro ciclo BLOQUEADO; falha do auditor NAO VERIFICADO, nunca aprovacao.

## Portal de saida e juiz

Transforma afirmacoes aprovadas em texto final sem que o gerador escreva numeros, datas, precos, links, tempo ou quantidade.

1. Montagem por slots: o gerador escreve a prosa com marcadores; o codigo preenche cada slot a partir do registro. Links inseridos ja testados ate o destino final.
2. Slot autodescritivo: valor, rotulo e unidade pelo esquema do campo; campos acoplados definidos pelo codigo a partir da estrutura, sempre juntos ("3 de 5 testes passaram"); fonte sem estrutura reconhecida, omissao do par vira PARCIAL.
3. Selo de bloco: fonte e hora uma vez por bloco, quebra decidida pelo codigo; o selo mostra a composicao do bloco ("lido as 9h02; 2 valores calculados; 1 relato de agente"), escrita pelo codigo. O selo cobre so as linhas que contem slot: toda outra frase fica visualmente fora do selo, por padrao, sem herdar a prova. Nao e preciso detectar prosa factual: o que nao tem slot nao herda o selo. Palavra temporal na prosa e reprovada e devolvida.
4. Gatilho de quantificador: familias com formas enumeradas mais lista de exclusao (sobre, caixa, restaurante). Toda ocorrencia exige slot derivado com formula ou sai NAO VERIFICADO.
5. Rede de seguranca: extracao independente varre o texto montado; numero, data, preco, link, palavra temporal ou quantificador fora de slot reprova so a afirmacao afetada. A mesma varredura confere os assuntos fechados e as regras de comunicacao do arquivo de politica do dono no texto montado.
6. Juiz em codigo: OK libera; NAO SUSTENTA ou contradicao, RETRY so na afirmacao com fontes apresentadas; PARCIAL, RETRY de qualificacao; classe insuficiente, NAO VERIFICADO; mesma falha duas vezes ou terceiro ciclo, BLOQUEADO; falha do auditor, NAO VERIFICADO.
7. Remocao visivel e contrato: nada reprovado some; fica "[nao verificado: ...]" ou linha final de pendencias; quantidade, escopo e acoes conferidos contra o contrato, contando pendencias.

## Testes de construcao

Executor de testes joga o loop completo da construcao contra cenarios escritos; a construcao expoe janela de estado padrao (posicao, vida, pontos, fase, ultimo toque, ultimo evento); testador do caos com semente registrada gera entradas adversas; toda falha vira teste de regressao permanente. Resultado de teste entra no registro como evidencia classe A da construcao. O toque real e a sensacao no aparelho continuam precisando do olho do dono.

## Medicao e criterios de sucesso

Metrica principal: correcoes do dono por semana, por tipo (acao sem ordem, objeto errado, efeito nao pedido, ordem travada sem necessidade, proposta nao pedida, numero errado, sentido errado, omissao, afirmacao sem fonte). Taxa de eco por semana; correcoes em ordens nivel 0 fazem o N descer; taxa de "[sem fonte]" e de pendencias; taxa de aprovacao indevida do verificador no banco de casos rotulado. Todo numero de teste em textos e gerado pela execucao, nunca escrito a mao.

Ordem de implantacao: 1 medicao (banco de casos e linha de base); 2 registro, contrato e checagens em codigo; 3 testes de construcao; 4 divergente. Criterios definidos antes de cada fase: fase 1, duas semanas de linha de base com a confirmacao semanal feita pelo dono; fase 2, zero correcoes de "acao sem ordem" e "numero sem fonte" em duas semanas seguidas; fase 3, nenhuma entrega de construcao com defeito que o robo deveria ter pego; fase 4, reducao de correcoes contra a linha de base, com o teto de falsos positivos do divergente a definir pelo dono a partir da linha de base.

## Limites honestos

1. Inferencia semantica errada que atravessa todas as camadas existe e e declarada.
2. Verificador do mesmo modelo reduz erro, nao elimina.
3. A Sentinela confere fidelidade a fonte, nao a verdade do mundo. Fonte externa errada na origem passa como fonte errada.
4. Giria e apelido de numero escapam das familias enumeradas.
5. Classificacao por texto erra com voz transcrita; o eco nivel 1 e a rede.
6. Confirmacao reflexa reduz, nao zera.
7. Em agentes hospedados sem hook de bloqueio (por exemplo, a Muse), quem escreve o texto final e o proprio agente. A montagem por codigo so impede de verdade quando um script monta a resposta; ate la, e conferencia com devolucao. Sem hook de bloqueio, o desenho e disciplina com deteccao, e a trava final para acoes online e o cartao de permissao da plataforma, onde houver.
8. A aprovacao nos testes demonstra o comportamento nos casos testados, nao garantia de ausencia de erros.

Licenca: MIT.
