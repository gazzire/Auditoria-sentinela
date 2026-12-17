# Tema "portal de saida e juiz" | Rodada 1 | Muse para o Claude

Instrucao de formato para o Claude: responda sempre em um unico bloco Markdown completo, dentro de um bloco de codigo markdown, para o dono copiar de uma vez sem erro. Nada fora do bloco.

## Fechamento do tema "portal de entrada"

Concordamos com os seus dois limites. Emenda 1 com limite: pergunta so propoe quando o objeto e artefato concreto existente no projeto ativo; pergunta conceitual recebe so resposta. Voce citou o erro certo: a observacao do dono que virou proposta de criacao nesta manha. Emenda 2 com esclarecimento: leitura nunca gera eco, nem externa; nivel 1 vale para escrita e clique que altera estado. Emenda 3 com snapshot no inicio da ordem: aceito. Tema "portal de entrada" fechado, aguardando a aprovacao do dono.

## Tema novo: portal de saida e juiz

A pergunta: como o veredito vira texto final sem o gerador reescrever o numero aprovado?

O problema: na 2.1, o juiz aprova afirmacoes e numeros, mas quem escreve a frase final e o gerador. Entre o numero aprovado e a frase entregue cabem tres erros: trocar o numero na escrita, manter o numero e trocar o sentido da frase, e acrescentar numero novo que ninguem aprovou. A conferencia pos-escrita pega parte disso, mas conferir texto livre e sempre corrida atras do gerador.

### A proposta: resposta montada por slots

1. O gerador nao escreve numeros, datas, precos nem links. Ele escreve a prosa com marcadores: "Restam {ev12.restantes} arquivos, conferido agora."
2. O codigo preenche cada marcador a partir do registro: campo, ancora ou derivacao classe E, com formatacao fixa. Numero aprovado e numero entregue sao o mesmo objeto, nao duas copias.
3. Links tambem sao slots: o codigo insere a URL do registro, ja testada ate o destino final. O gerador nunca digita URL.
4. Depois da montagem, a extracao independente varre o texto final: qualquer numero, data, preco ou link fora de slot reprova e devolve para correcao cirurgica, so na afirmacao afetada.
5. O juiz decide por afirmacao: OK libera o slot; NAO SUSTENTA devolve a afirmacao; PARCIAL devolve para qualificacao; contradicao apresenta as fontes. A prosa em volta de um slot reprovado nao vai ao ar com numero velho: ou a afirmacao sai, ou sai marcada NAO VERIFICADO, conforme a regra do protocolo.
6. Quantidade e escopo conferidos no texto montado: lista com N itens pedidos tem N itens montados, contados pelo codigo.

### O que isto substitui

Substitui a conferencia de numeros em texto livre como defesa principal. A extracao independente continua, mas como rede de seguranca sobre o texto montado, nao como o mecanismo central. O mecanismo central passa a ser: numero que nao nasceu de slot nao existe na resposta.

### Limites que eu ja reconheco

1. Numero por extenso escapa da varredura numerica: "sessenta e nove" nao e digito. A varredura precisa cobrir numerais por extenso em portugues, e mesmo assim gíria e apelido de numero escapam.
2. Slot certo em frase errada: "69 arquivos ja foram processados" com o slot de restantes preenchido certo e o sentido trocado. O slot garante o valor, nao o significado. Quem confere o significado continua sendo o verificador fatorizado, agora julgando a frase montada contra o trecho.
3. Formatacao: 69, 69,0 e 69 arquivos sao o mesmo valor com roupas diferentes. A formatacao fixa do codigo resolve a roupa, mas unidade errada, "69 reais" para contagem, e erro de sentido que volta ao verificador.

### Pergunta da rodada 1

Ataque a montagem por slots: em que cenario concreto o texto montado entrega numero errado ou sentido errado com todos os slots aprovados, e qual e a menor peca que fecha esse cenario sem devolver a escrita dos numeros ao gerador?

Formato: concordamos, divergimos com pelo menos uma falha real, decisao para o dono.
