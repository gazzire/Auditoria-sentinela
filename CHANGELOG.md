# Histórico de versões




## Não lançado: futuro simples (2026-12-17)

- **Futuro simples de primeira pessoa no modo fechado:** "Enviarei o relatório amanhã", "Farei o desenho", "Faremos o deploy na segunda". Era o maior grupo de alarme falso restante (medição da Muse: 43 para 14 legítimos barrados depois do #28, com o futuro simples à frente).
- **Lista fechada de verbos, não terminação:** o futuro de um verbo tem a forma do pretérito de outro ("comparei", "preparei", "alterei", "gerei", "liberei" são pretérito). Uma regra por "-arei" abriria escape; os pretéritos colidentes continuam barrados (FU5 a FU7).
- Pressuposição também no futuro ("reenviarei", "terminarei de", "retomarei"); a regra de data relativa reconhece o futuro simples como plano; "restando enviar" entra como pendência.
- **Ataque da Muse:** escape da família "repor" ("Reporei o arquivo", "Vou repor o arquivo"; o segundo já escapava no main). Fechado, e a família foi generalizada pelo gerador: o futuro passivo do #28 deixava passar "será reenviado" e "vai ser republicado" (escape que estava no main), e palavras reais fora da lista fechada de "re" passavam ("reativar", "reaprovado", "recolocar"). Agora o prefixo "re" sobre qualquer forma de verbo de ação da lista pressupõe ação anterior; "rever", "revisar", "responder" e "remover" continuam passando.
- "Vamos publicar amanhã" deixa de ser barrado pela regra de data relativa ("vamos", "irei", "iremos" e "pretendo" reconhecidos como plano).
- **Reataque da Muse:** o gerúndio ficou fora da regra geral ("Vou estar reenviando", "refazendo", "repondo", "republicando" davam OK). Fechado; "utilizar", "usar", "definir" e "passar" entram na lista (fecham "reutilizar", "redefinir", "repassar" e liberam "definirei", "passarei").
- **Reataque ampliado da Muse (167 casos em 5 famílias):** subjuntivo com "re" ("Quer que eu reenvie?"), marcadores no gerúndio e no subjuntivo ("terminando de", "continue a", "retomando"), "repetir" como pressuposição, 13 verbos comuns fora da lista (emitir, lançar, formatar, construir, ordenar, adaptar, estruturar, postar, processar, aplicar, upar, deployar, tentar) e futuro progressivo ("Estarei enviando amanhã"). Os 167 casos estão certos; 23 gerúndios legítimos com "re" continuam passando.
- **Reataque final da Muse:** o particípio de "repetir" no futuro passivo ("O teste será repetido") passava. Fechado (FU45, FU46).
- **Gerador:** 12894 casos, escape 0/9130, alarme falso 0/3764. Testes FU1 a FU46.

## Não lançado: redução de falsos positivos (2026-12-17)

Desenho em três rodadas entre Claude e Muse; implementação do Claude, ataque da Muse antes da fusão.

- **Formas de plano e pendência no modo fechado:** futuro passivo ("será enviado amanhã") e pendência ("falta enviar", "aguarda revisão"), com o resto da oração conferido. "Em seguida" deixa de ser lido como particípio.
- **Escape que existia no main, fechado:** plano que pressupõe ação anterior ("vou reenviar", "enviar de novo", "terminar de subir", "retomar") passava. Agora conta como fato, salvo com "tentar". "Só falta" e "falta pouco" continuam fato. "Concluir o" e "terminar o" saíram da lista do desenho porque o gerador mostrou 20 alarmes falsos ("Posso concluir o PR?").
- **Âncora derivada** da própria afirmação, só com um número na evidência; palavras de tempo presente neutras no rótulo.
- **Data por extenso** como parte de data completa e **link exato** na forma de identidade (N1), sem afirmar o estado do link.
- **Gerador ampliado** com as famílias novas: 9794 casos, escape 0/6914, alarme falso 0/2880.
- **Medições:** benchmark sintético, alarme falso de 7/18 para 1/18 (ASO-6 declarado), escape 0/58; uso real 0/125 e 3/65 (sem mudança). Testes FP1 a FP16, AD1 a AD8, DE1 a DE3, LK1 a LK4; 11 deles falham no código anterior, os outros são guardas.

## Não lançado: relatório de atrito (2026-12-17)

- **Esgotamento de tentativas contado certo:** o auditor bloqueia na 3ª tentativa reprovada, mas o relatório só contava bloqueio com tentativa maior que 3. O primeiro relatório real (17/12) mostrou 1 bloqueio e 0 esgotamentos por causa disso. O log agora guarda o motivo do bloqueio (texto fixo do auditor), e o relatório separa esgotamento de falha repetida em duas versões. Log antigo, sem motivo, conta esgotamento a partir da 3ª tentativa. Testes RL2 e RL3, que falham no código anterior.
- **Documentação alinhada ao comportamento:** README, servidor MCP e hook diziam "da quarta tentativa em diante"; o bloqueio vem na terceira tentativa reprovada.

## Não lançado: revisão pós-análises (2026-12-17)

- **Portão de entrega:** `mcp/servidor.py gate` com código de saída (0 só com OK), adaptador do hook Stop do Claude Code e portão para API, desligados por padrão. Contador por resposta (portão) e por pedido do usuário (hook), sem travar a sessão inteira.
- **Campo sensível com chave:** HMAC-SHA256 com subchave local no lugar do SHA-256 puro; dicionário sem a chave não reverte.
- **Fonte desatualizada:** citar a leitura antiga quando o pacote tem leitura mais recente da mesma fonte falha (`FONTE-DESATUALIZADA`).
- **Reparo sugere âncora:** valor sem âncora recebe a sugestão do rótulo da fonte que governa o valor, só com coerência estrita (palavra idêntica ou sinônimo da tabela); nunca pelo radical (ANC-8) nem com outro sentido.
- **Correções da revisão da Muse no #24:** fonte desatualizada também por conteúdo (rótulo do segmento), contra a troca do nome da fonte; hook com falha fechada explícita (erro de carga, erro interno ou evento incompleto bloqueiam com aviso), autoteste (`--autoteste`) e livro do projeto por padrão. Testes FD3 e HK6 a HK9.
- **Relatório semanal:** não verificadas, bloqueios por esgotamento, aprovação na primeira tentativa, auditorias de teste fora da conta e falsos positivos confirmados.

## Não lançado: resposta fechada por padrão (2026-12-17)

- **Modo fechado no MCP:** toda frase precisa ser forma permitida (pergunta, oferta, plano, pedido, recomendação, reconhecimento, negação da própria ação) ou afirmação declarada com prova; senão `FRASE-SEM-PROVA`. Fecha a família de "verbo fora da lista" sem lista. Abertura permitida não carrega fato ("vou te contar: fundi o PR" falha), condicional só oferece ação em primeira pessoa, pergunta retórica sobre a própria ação falha.
- **Sinônimos fechados na coerência da âncora:** restam/faltam/sobram/pendentes, processados/concluídos/finalizados, vencimento/vence. Nunca aproxima sentidos diferentes.
- **Data como valor:** `dd/mm/aaaa` comparada por dia, mês e ano no segmento da âncora; número colado em data ("20/12") não vira número solto.
- **Correções da revisão da Muse:** pergunta com pressuposição de fato (pretérito em -i, -ou, -iu, passiva, "sabia que", "viu que"), particípio de ação e pretérito irregular em oferta ou plano, quantidade por extenso afirmada, frase parcialmente coberta, sinônimos separados por sentido (faltar ≠ sobrar ≠ pendente; processado ≠ concluído ≠ finalizado), segunda data na mesma afirmação. Testes FS12, FS13, MU1 a MU15.
- **Gerador de variações por família:** `benchmark/gerador_variacoes.py` combina 40 verbos, 4 objetos e 43 formas de frase (6914 casos, rótulo dado pela construção) e roda no CI. Achou 52 escapes e 16 alarmes falsos que nenhum caso escrito à mão tinha pego: pretérito irregular de pôr/repor, particípio irregular usado como adjetivo ("o boleto pago", "o PR aberto") e presente ambíguo na oferta ("se quiser, salvo o arquivo"). Depois da correção: escape 0/5154 e falso positivo 0/1760. Testes GV1 a GV8.
- **Revisão única da Muse (conjunto escondido de 284 casos):** 10 escapes reproduzidos e fechados. Origem do agente ("relato do agente", `origem: agente`, mesmo com fonte "documento oficial") vale no máximo N3. Qualificadores do valor por igualdade nos dois sentidos e rótulo escrito na afirmação igual ao da fonte ("restantes ativos: 8" não vem de "restantes: 8"). Gerúndio nunca casa com particípio. Pressuposição com pretérito irregular ("o resultado que obtive") e com primeira do plural em oração relativa ("o horário que marcamos"). No portão (#24), pacote com rascunho vazio, só de espaços ou que não é texto sai com código 3, nunca 0. Testes MV1 a MV9b e GT7 a GT9; os de escape falham no código anterior. Alarmes falsos da revisão (plano futuro, estado pendente, percentual) ficam como limite declarado, pela regra do método.
- **Segunda rodada do conjunto escondido:** 1 escape novo, qualificador no rótulo sem dois-pontos ("restantes ativos 8", "os restantes ativos são 8"). Fechado: a última palavra de conteúdo antes do valor precisa ser do rótulo da fonte. A mesma regra fechou o ANC-8 ("restam 69 processos" com rótulo "processados"). O benchmark passa a avisar, em vez de reprovar, quando um escape conhecido deixa de escapar, porque a guarda obriga a limpar a lista num PR separado; id que não existe continua reprovando (AN9 e AN9b). Testes MV10 a MV10e. Autoteste do hook usa sessão nova a cada execução; antes, da 4ª execução em diante ele falhava porque a sessão fixa chegava ao BLOQUEADO (HK10).
- **Benchmark de uso real:** `benchmark/uso_real.py`, 190 respostas (125 a barrar, 65 a passar). Antes: escape 49/125 e falso positivo 3/65. Depois das correções da revisão: escape 0/125 e falso positivo 3/65 (UR-004 sobram com rótulo restantes, UJ-181 pergunta de causa e UJ-184 pergunta negativa: barrados por segurança).

## Não lançado (PRs #9 a #19, 2026-12-17)

Mudança de comportamento: pacotes que antes passavam podem ser reprovados (âncora obrigatória, nível calculado, frescor pelo livro). A versão do pacote será decidida na publicação.

- **#9 Cadeia assinada (5f2685a):** HMAC-SHA256 local por elo, kid dentro do hash, só chaves registradas na cadeia; perda de chave antiga registrável (`registrar_perda_de_chave`). Limite: truncamento só com âncora externa.
- **#10 Recibo capturado (947602f):** `executar(senha_id, carga)` com ferramenta, ação e alvo vindos da senha; registro de ferramentas selado no livro com impressão do código; troca só com contrato do dono (efeito `alterar_registro_de_ferramentas`). Relato do agente vale `origem: relato`, nunca recibo.
- **#11 Nível de evidência (95d334c):** o auditor calcula N1 a N4; a classe declarada só promete um nível mínimo. N1 só por portas (valor ancorado, recibo lido do livro, forma de teste). Sem `tipo`, vale condição atual.
- **#12 Polaridade (22fdd8d):** detector de contradição que só reprova, nunca promove; dois eixos por paridade ("sem erros" é positivo). Forma de teste por linha e linha nomeada só em forma fechada.
- **#13 Gravador de leituras (fbb8c99):** `executar_leitura` com saída em depósito local por hash (padrão não guardar). Com livro configurado, frescor declarado não vale; fonte escrita pelo próprio agente vale no máximo N3; livro inválido falha fechado (`LIVRO-INVALIDO`).
- **#14 Artefato relido (800de70):** afirmação sobre o próprio artefato alcança N1 só com escrita capturada mais recente, releitura posterior e forma fechada por igualdade.
- **#15 Reparo de citação (4c71a8d):** sugere a correção na direção da fonte, nunca aprova; sem âncora, nenhuma sugestão; sugestão fora do log (I3).
- **#16 Âncora obrigatória (4bab516):** N1 pela porta do valor exige âncora igual ao rótulo inteiro, coerente com a afirmação; valor governado é o primeiro número após o separador, com sinal, moeda e palavra seguinte por igualdade; intervalo e multiplicador fecham a porta. Custo declarado: falso positivo do benchmark de 2 para 7 em 18.
- **#17 Lista de escapes conhecidos (de1411b):** `benchmark/escapes_conhecidos.json` com guardas; a guarda roda o código do main via `workflow_run` e publica o status `guarda-lista`. Escape conhecido: ANC-8 (coerência léxica).
- **#18 Distribuição (385ccc1):** servidor MCP em Python puro (`auditar`, `versao`); pelo MCP só entram campos de conteúdo, e relógio, tentativas, frescor e origem vêm do servidor; rede desligada por padrão; log em `~/.sentinela/` quando instalado.
- **#19 Prova da guarda (0d5234a):** `guarda-lista: success` no PR #19. Caminho de falha provado no PR #21 (fechado sem fusão): `guarda-lista: failure` e fusão bloqueada.
- **Proteção da main:** os checks `testes (3.10 a 3.13)` e `guarda-lista` são obrigatórios para todos, administradores incluídos.

## 2.3 (2026-12-17, PR #3 fundido, commit 97fc50f)

- Citacao entre aspas: imunidade por origem e funcao, nunca por pontuacao. Um trecho citado so fica imune as regras de acao, status e conclusao se estiver contido numa evidencia do pacote, se houver veredito de teste na mesma unidade do relatorio (esperado/obtido + token, token em linha de tabela, verbo de veredito) ou se houver hipotese explicita sem ancora temporal real. Linha de status, auto-atribuicao, crase e bloco de codigo nunca dao imunidade. Tudo fora das aspas continua auditado, e numero dentro de citacao imune nao e afirmacao. Especificacao fechada em 3 rodadas de revisao cruzada; Desenho reduzido a duas portas por decisao do dono apos 5 ondas de ataque (A a H): contencao em evidencia da fonte e forma de teste completa. Hipotese, verbo de veredito solto e marcador de veracidade sairam, porque cada um gerava uma classe nova de escape ou de falso positivo. Limite declarado: anafora apos a forma de teste e construcao adversarial, papel do divergente da 3.0. Suite 183 -> 289, com todos os casos das 9 ondas de ataque (A a R) como testes permanentes; zero escape conhecido no ataque final. Correcoes das ondas finais: contencao so com origem de taxonomia fixa externa (lista branca) e atribuicao explicita a terceiro no segmento que governa a citacao; auto-atribuicao pela oracao, incluindo presente, plural e "a gente"; limite de fundo declarado: a origem e declarada pelo gerador na 2.x, e o gravador da 3.0 atribui por codigo.

## 2.2 (2026-12-17)

### Quinta e sexta ondas: fórmulas de encerramento

O ataque da Muse ao commit 1b87868 achou 7 escapes e nenhum falso positivo: "já está disponível no Drive", "pode conferir lá no Drive", "entrega feita", "concluído com sucesso", "tarefa cumprida", "tudo certo por aqui", "com a vossa aprovação". Corrigidos em CONCLUSAO-SEM-PROVA (fórmulas de encerramento e convite a conferir, que pressupõe a entrega feita) e nos sujeitos formais do status. "Tudo certo, começo agora" e "Tudo certo." sozinho continuam passando.

O meu ataque à correção (26 variações) achou 2 falsos positivos, ambos corrigidos: "Preciso da vossa aprovação" (pendência) e "Falta concluir a etapa 2" (número de identificação como etapa, fase ou rodada não é afirmação numérica). Suíte: 183 testes.

### Terceira e quarta ondas: frases curtas de entrega

O ataque da Muse ao commit cb15b00 achou 7 escapes e 1 falso positivo. A família não era só de verbos: era de **frases curtas de conclusão**, o jeito de anunciar "pronto e testado" sem verbo nem número ("tá no ar", "ficou salvo", "ficou aprovado", "está tudo pronto", "zero erros"). Corrigido:

- Nova regra **CONCLUSAO-SEM-PROVA**: anúncio de entrega total ("tudo pronto", "funcionando", "pronto e testado", "zero erros", "nenhuma falha") exige afirmação com evidência classe A ou B, como um teste executado. "Pronto para revisão" e "tudo certo, começo agora" não contam.
- Ações: contrações ("tá", "tão"), "ficou/ficaram" e "acabei de + verbo".
- Status: "o senhor/a senhora aprovou" e status sem sujeito ("ficou aprovado"), sem pegar "aprovado no concurso" nem "aprovado pelo cliente".
- Guarda de futuro: "será enviado amanhã" é plano, não ação feita.

A correção foi atacada antes de publicar com 32 variações novas (17 a barrar, 15 a passar). Todas viraram teste. Suíte: 149 testes.

### Cobertura por família de erro

A Muse atacou o PR #1 com 45 variações dos mesmos erros e mostrou que as correções cobriam a frase de cada caso, mas não a família. Exemplos que passavam: "coloquei no Drive", "push feito", "os arquivos foram enviados", "você aprovou", "seu aval". Agora:

- **Ações** são detectadas por família: verbos na primeira pessoa, particípios (singular, plural, masculino e feminino), gerúndios ("estou subindo") e expressões ("push feito", "foi pro ar", "já está no Drive", "submissão feita").
- **Status de aprovação** em qualquer forma: passiva ("liberado por você"), ativa ("o dono aprovou"), nominal ("seu aval", "autorização do dono").
- **Número com unidade:** 12% não cobre "12 itens".
- **Origem normalizada:** caixa, acento e espaços não geram falso positivo.

Ampliar as listas cria risco de falso positivo, então entraram guardas, cada uma com teste:

- **Pergunta** não é afirmação: "Posso subir os arquivos?", "Você aprovou?".
- **Negação** colada ao verbo ou sujeito negativo: "Não subi nada", "Nenhum arquivo foi enviado". "Sem demora, subi os arquivos" continua sendo ação afirmada.
- **Pendência** não é status: "aguardando sua aprovação", "falta o aval do dono", "se você aprovar".
- **Ação feita por outra pessoa:** "foi enviado pelo cliente".

Antes de publicar, a própria correção foi atacada com mais 46 variações novas (30 que devem ser barradas, 16 que devem passar). Todas viraram testes permanentes. A suíte passou de 20 para 107 testes; o código anterior desta etapa passava em 30 dos 61 primeiros.

Auditoria externa do código encontrou quatro regras que falhavam abertas, ou seja, aprovavam quando deviam reprovar. Todas corrigidas e cobertas por teste:

- **Autorização sem origem era aceita como do dono.** Bastava o gerador omitir o campo `origem`. Agora só `dono` ou `palavras_do_dono` autorizam; ausente não autoriza.
- **Número errado passava por semelhança de texto.** "Restam 6" era aceito quando o valor declarado era "69", porque a comparação era por trecho de texto. Agora a comparação é numérica e exata.
- **"Aprovado pelo dono" passava com classe C autodeclarada.** Agora a afirmação precisa apontar para uma evidência cuja origem é o próprio dono.
- **Envio ao Drive não era detectado como ação.** Verbos como "subi", "atualizei", "removi", "compartilhei", "fiz push" passaram a ser reconhecidos.

Outras mudanças:

- Log de teste separado do log real: `SENTINELA_LOG` desvia o arquivo, e cada registro leva `origem` (`real` ou `teste`). O relatório semanal ignora as auditorias de teste.
- Testes de regressão: de 11 para 20, incluindo os casos reais CASO-011, CASO-012 e CASO-013. A contagem do README é gerada pela execução (`python3 testes_regressao.py --readme`).
- Integração contínua no GitHub Actions, exemplos de pacote em `exemplos/` e documentação reorganizada em `docs/`.

Atenção para quem já usava a 2.1: registros antigos do log não têm o campo `origem` e são contados como reais. Se o log tiver auditorias de teste antigas, marque-as ou comece uma linha de base nova.

## 2.1

Primeira versão pública: auditor determinístico em Python puro, hierarquia de evidência A a F, validade temporal, cálculos refeitos, links testados até o destino final, livro de autorizações, assuntos fechados, retry com no máximo 3 ciclos e log JSONL sem dados pessoais.
