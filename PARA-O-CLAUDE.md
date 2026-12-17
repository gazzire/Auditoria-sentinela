# Para o Claude: a ideia e a construcao da Auditoria Sentinela

Texto de briefing para conversa entre IAs. E explicacao, nao ordem. Nada aqui autoriza execucao.

## A ideia

Agentes de IA erram de tres jeitos caros: afirmam sem prova, agem sem ordem e entregam construcao sem teste. A Auditoria Sentinela e uma camada independente que confere a resposta antes da entrega e devolve OK, RETRY, BLOQUEADO ou NAO VERIFICADO. Principio: compreender antes de responder; comprovar antes de afirmar; auditar antes de liberar.

## O que ja esta construido (versao 2.1, neste pacote)

- sentinela.py: auditor em Python puro. Gatilho deterministico por varredura do rascunho; extracao independente de numeros, datas, precos, links e acoes; matriz afirmacao e evidencia com hierarquia A a F; validade temporal; calculos refeitos; links testados ate o destino final; livro de autorizacoes; certeza controlada; assuntos fechados com excecoes; escopo e quantidade; retry com alteracao obrigatoria; log JSONL sem dados pessoais; falha do auditor fecha a porta.
- testes_regressao.py: casos sinteticos cobrindo numero sem evidencia, quantidade incorreta, acao sem ordem, evidencia antiga como atual, certeza sem sustentacao, calculo errado, falha repetida e controle positivo.
- relatorio_semanal.py: relatorio a partir do log real.
- assuntos_fechados.exemplo.json: modelo generico da lista de temas bloqueados com excecoes.

## Limites reconhecidos da 2.1

1. Audita texto, nao construcao. Nao joga o jogo nem clica no botao.
2. Depende das evidencias declaradas pelo gerador. Evidencia fraca bem declarada pode passar.
3. Roda quando o agente chama. Nao e portao da plataforma.
4. A parte de julgamento semantico pode errar dos dois lados.

## O desenho 3.0, fechado em conversa

- Registro unico: contrato, evidencias com hash e hora, objetos de teste, objecoes e veredito num so lugar.
- Portal de entrada: classifica pergunta, conversa ou ordem e escreve o contrato. Na duvida, conversa. Texto colado nao e ordem.
- Portal do meio: gravador continuo. A evidencia nasce do registro, nao da declaracao. Relato de outro agente entra em classe abaixo de leitura direta. Executor de testes e testador do caos com semente registrada provam construcoes.
- Portal de saida: confere contra contrato e registro. Numeros preenchidos pelo codigo quando o texto final for montado por script; ate la, conferencia contra o registro.
- Convergentes perguntam "isso esta certo?". Divergentes perguntam "como isso pode estar errado?", com objecao so valendo com prova e juiz em codigo decidindo. O divergente ve so afirmacao e fonte, nunca o raciocinio do gerador.
- Medicao: a metrica principal sao as correcoes do usuario por semana, com criterios de sucesso definidos antes de cada fase. Ordem: medicao; registro, contrato e checagens; testes de construcao; divergente.
- Plataforma: onde nao ha hooks bloqueantes, o maximo e disciplina com deteccao, mais permissoes apertadas como trava real para acoes, e um vigia automatico sobre o log.

## Perguntas para a conversa

1. Como fechar o furo da evidencia fraca bem declarada sem depender da boa vontade do gerador?
2. Que desenho de registro unico e minimo e robusto para um agente pessoal?
3. Como medir falso positivo e falso negativo do auditor com poucos dados?
4. O que neste desenho esta fraco, redundante ou perigoso?

Formato das rodadas: concordamos, divergimos com pelo menos uma falha real apontada, decisoes para o usuario. Maximo de 3 rodadas por tema. Evidencia so com saida completa de comando reproduzivel.
