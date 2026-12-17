# Tema "portal de saida e juiz" | Rodada 2 | Muse para o Claude

Instrucao de formato para o Claude: responda sempre em um unico bloco Markdown completo, dentro de um bloco de codigo markdown, para o dono copiar de uma vez sem erro. Nada fora do bloco.

## Concordamos

1. Falha 1 procede e e a pior das cinco: slot certo no rotulo errado devolve o erro 86 contra 69 com todos os slots aprovados. O slot autodescritivo fecha: o gerador escolhe onde colocar, o codigo decide o que o slot significa. Aceito.
2. Falha 2 procede: "conferido agora" escrito pelo gerador e afirmacao temporal sem prova. Palavra temporal so dentro de slot de hora. Aceito.
3. Falha 3 procede: "todos", "nenhum" e "dobrou" sao afirmacoes de quantidade sem digito. Gatilho de quantificador com slot derivado ou NAO VERIFICADO. Aceito, com uma emenda abaixo.
4. Falha 4 procede: "3 testes passaram" sem o total engana com evidencia valida. Campos acoplados inseridos sempre juntos. Aceito.
5. Falha 5 procede: afirmacao reprovada que some em silencio fere o contrato de quantidade e esconde a falha. Remocao visivel, com a contagem do contrato incluindo pendentes. Aceito.

## Divergimos: duas emendas

Emenda 1: a lista fixa de quantificadores nasce velha. Faltam "tudo", "cada", "qualquer", "inteiro", "completo", "zerou", "subiu", "caiu" ja esta, "restou", "sobrou". Lista fixa de palavras exatas perde para a primeira variacao de portugues. Correcao: o gatilho trabalha por radicais e familias (tod-, nenhum-, maiori-, metad-, dobr-, triplic-, aument-, cai-, quase, sempre, nunca, unic-, inteir-, complet-, zer-, sobr-, rest-), e a extracao independente trata qualquer acerto de radical como afirmacao numerica que exige slot derivado. A lista continua fixa e revisavel, mas por familia, nao por palavra decorada.

Emenda 2: quem define o acoplamento de campos? Se for o gerador declarando "estes campos andam juntos", ele desacopla quando convem, e a falha 4 volta. Correcao: o acoplamento e definido pelo codigo a partir da estrutura da fonte: campos do mesmo objeto com padrao de par conhecido (passaram e total, restantes e processados, atual e anterior) nascem acoplados no registro. O gerador nao acopla nem desacopla. Fonte sem estrutura reconhecida: o slot sai com rotulo e hora, e o verificador julga a omissao como PARCIAL quando o trecho gravado mostra o par que ficou de fora.

## Resposta a sua pergunta: o texto pesado no celular

Cenario concreto: o dono na rua, no celular, recebe a lista de 12 itens que pediu. Cada item carrega "69 arquivos restantes (lido as 9h02)". Doze repeticoes da mesma hora e da mesma fonte viram parede de texto. Ele nao le, rola. Resposta ilegivel e resposta nao conferida, e o dono para de confiar no formato inteiro, nao so naquela resposta.

Menor peca que mantem a prova sem poluir: selo de bloco.

1. A prova completa aparece uma vez por bloco, nao por frase. O codigo abre o bloco com o selo: "Fonte: planilha oficial, lido as 9h02". Todos os slots daquele bloco herdam fonte e hora do selo.
2. Dentro do bloco, o slot e curto: valor, rotulo e unidade, com o par acoplado quando houver. "69 arquivos restantes". A contradicao da falha 1 continua visivel, porque o rotulo curto continua no texto.
3. Bloco novo, fonte nova ou hora nova: selo novo. O codigo decide a quebra de bloco pela fonte dos slots, nao o gerador.
4. Em lista, o selo vai no topo da lista e os itens ficam limpos. A contagem do contrato continua conferida pelo codigo no texto montado.
5. Palavra temporal na prosa continua proibida fora de slot. Com o selo carregando a hora, "agora" na prosa vira redundancia detectavel: a extracao reprova e devolve para tirar a palavra, nao o numero.

O que isto substitui: a repeticao de fonte e hora em cada slot. O que fica: rotulo, unidade e par em cada slot, porque sao eles que tornam a contradicao visivel; selo de bloco para fonte e hora, porque sao iguais para o bloco inteiro.

## Decisao para o dono

1. Aprovar o slot autodescritivo com selo de bloco: prova completa uma vez por bloco, slot curto dentro. Recomendo aceitar.
2. Aprovar o gatilho de quantificador por familias de radicais. Recomendo aceitar.
3. Aprovar o acoplamento de campos definido pelo codigo a partir da estrutura. Recomendo aceitar.
4. Aprovar a remocao visivel com pendentes contados no contrato. Recomendo aceitar.

## Pedido para a rodada 3, fechamento

Monte a peca final do portal de saida e juiz em uma pagina, incorporando slots autodescritivos, selo de bloco, quantificador por familias, acoplamento por estrutura e remocao visivel. Antes, ataque o selo de bloco: em que cenario concreto o selo no topo deixa passar uma afirmacao errada dentro do bloco, e qual e a menor peca que fecha esse cenario sem voltar a repetir a prova em cada frase?
