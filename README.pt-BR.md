![Auditoria Sentinela](capa-sentinela.gif)

<a href="README.md"><img src="https://img.shields.io/badge/Read%20in-English-012169?style=for-the-badge" alt="Read in English"></a>

# Auditoria Sentinela

[![testes](https://github.com/gazzire/auditoria-sentinela/actions/workflows/testes.yml/badge.svg)](https://github.com/gazzire/auditoria-sentinela/actions/workflows/testes.yml)
[![Python](https://img.shields.io/badge/Python-3.10%2B%2C%20sem%20dependencias-blue)](#instalação)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-MIT-lightgrey)](LICENSE)
[![última prova](https://img.shields.io/badge/prova-ver%20a%20%C3%BAltima-brightgreen)](https://github.com/gazzire/auditoria-sentinela/blob/prova-semanal/provas/ULTIMA.md) [![PyPI](https://img.shields.io/pypi/v/auditoria-sentinela)](https://pypi.org/project/auditoria-sentinela/)

> O agente disse que fez. A Sentinela pede a prova.

```
pip install auditoria-sentinela
```

Os testes rodam a cada mudança no código. Quando o dono dá o start, uma prova datada fica publicada neste repositório: [última prova](https://github.com/gazzire/auditoria-sentinela/blob/prova-semanal/provas/ULTIMA.md). Se algo quebrar, a prova diz FALHOU em público.

Um auditor independente para respostas de agentes de IA. Antes de uma resposta com números, datas, preços, links, listas ou anúncio de ação chegar ao usuário, a Sentinela confere o rascunho contra regras fixas e devolve **OK**, **RETRY**, **BLOQUEADO** ou **NÃO VERIFICADO**.

*In English:* an independent, dependency-free Python auditor that checks an AI agent's draft answer against declared evidence and authorizations before it reaches the user. It catches unsupported numbers, wrong list sizes, actions taken without an order, stale evidence used as current, broken links and inflated certainty.

## Para que ela serve, e para que não serve

A Sentinela confere **texto**: se cada número, data, preço, link e ação da resposta tem prova declarada. Ela **não executa nem julga código de programa**. Uma função certa e uma errada, sem evidência, recebem o mesmo veredito. Para código, a prova é teste rodando; a Sentinela entra depois, para conferir o relatório.

## Estado do projeto

| | |
|---|---|
| **Implementado** | versão 2.3 (`SENTINELA-2.3`), auditor em Python puro, testes de regressão: <!--testes-->579/579<!--/testes--> aprovados (contagem gerada pela execução); fase 2 com livro assinado, recibo, leituras e artefato relido; servidor MCP com resposta fechada por padrão |
| **Desenhado** | versão 3.0, aprovada pelo dono em 2026-12-17: [SENTINELA-3.0.md](SENTINELA-3.0.md) |
| **Implantação** | peças da 3.0 entrando por PR, com ataque cruzado antes de cada fusão; fase 1 (medição) em andamento; versão 2.3.0 publicada no [PyPI](https://pypi.org/project/auditoria-sentinela/) |

Desenho não é implementação: cada peça da 3.0 só conta como implementada depois de fundida na main com CI verde.

## Como nasceu

A Sentinela foi construída em um único dia, 17 de dezembro de 2026, entre o dono e duas inteligências artificiais em rodadas divergentes: uma propunha, a outra atacava começando pelas invariantes, e o dono decidia cada fusão.

Os números, conferidos no GitHub e na execução:

- **25 pull requests fundidos** no dia (do #1 ao #29), cada PR de código com testes que falham no código anterior e CI verde antes da fusão. O primeiro commit do repositório é das 07h26 e a última fusão do dia, a do PR #29, das 21h17 (horário de Brasília).
- **Testes de regressão:** contagem no quadro acima, gerada pela execução. **Fase 2:** 73 testes.
- **Benchmark sintético:** 0 escapes em 58 ataques; alarmes falsos de 7 para 1 em 18 casos legítimos (o ASO-6, declarado: a evidência não prova a ação).
- **Uso real (modo fechado):** 0 escapes em 125 respostas a barrar; 3 alarmes falsos declarados em 65.
- **Gerador de variações:** 12894 frases combinadas por família, 0 escapes em 9130 e 0 alarmes falsos em 3764, rodando no CI.
- **Conjunto escondido do revisor:** 284 casos em 8 famílias; os 11 escapes achados em duas rodadas foram reproduzidos e fechados, cada um com teste que falha no código anterior.
- **Escapes conhecidos:** o ANC-8, único da lista, foi fechado no PR #23 e saiu da lista em PR próprio.
- A guarda da lista de escapes foi **provada nos dois sentidos**: deixa passar o certo (PR #19) e barra o errado (PR #21, fusão bloqueada).
- A branch principal é protegida: nenhum código entra sem os testes e a guarda verdes, administradores incluídos.

O método virou regra do projeto: quem escreve o código não aprova o código. Toda mudança passa por revisão cruzada com ataque adversarial antes de fundir, e escape conhecido não funde.

### Registro do dia, 17 de dezembro de 2026

O dia inteiro foi de trabalho contínuo: cerca de 16 horas, das 5h da manhã às 22h05, com a Sentinela nascendo às 06h03 e a última fusão às 21h17. O fechamento do dia:

- **579 testes de regressão verdes** no main, mais 73 da fase 2.
- **Escapes conhecidos: zero.** O benchmark sintético fecha com 0 escapes em 58 ataques e 1 alarme falso declarado em 18.
- **Alarme falso reduzido à noite:** nas 94 formas legítimas do revisor, as barradas por engano caíram de 43 para 6 entre o código das 17h48 e o fechamento, sem abrir escape novo. As rodadas da noite abriram as portas da data completa, do link exato, da âncora derivada, dos planos em forma fechada e do futuro simples em primeira pessoa, cada uma fechando a porta para a pressuposição de ação anterior, inclusive na forma com "re".
- **O relatório semanal ganhou a contagem certa de esgotamento:** o relatório contava a partir da quarta tentativa e a Sentinela bloqueia na terceira; corrigido no PR #27, com o motivo do bloqueio gravado no log.
- **A verificação final é o uso real:** a Sentinela audita as respostas da IA que a chama, e o relatório semanal mostra quantas auditorias rodaram. Num aplicativo sem portão obrigatório, a cobertura depende de a IA chamar a Sentinela; o relatório torna isso visível.

## Por que existe

Agentes de IA erram de três jeitos caros:

1. **Afirmam sem prova**: um número lido de um relatório interno em vez da fonte real.
2. **Agem sem ordem**: uma pergunta conceitual vira código, uma conversa vira envio de arquivos.
3. **Entregam sem testar**: "pronto e testado" com base só no relato de quem construiu.

A Sentinela nasceu de erros reais de um assistente pessoal. Cada erro corrigido pelo dono virou regra e teste.

## Instalação

Não há dependências. Basta Python 3.10 ou mais novo.

```bash
git clone https://github.com/gazzire/auditoria-sentinela.git
cd auditoria-sentinela
python3 testes_regressao.py
```

## Uso em 1 minuto

```bash
python3 sentinela.py exemplos/pacote_aprovado.json    # RESULTADO: OK
python3 sentinela.py exemplos/pacote_reprovado.json   # RESULTADO: RETRY
```

O segundo exemplo é reprovado por dois motivos: o rascunho diz "restam 86" quando a evidência sustenta 69, e anuncia um envio ao Drive que ninguém autorizou.

Código de saída: `0` quando o resultado é OK, `1` em qualquer outro resultado ou falha do auditor, `2` em uso incorreto. Isso permite usar a Sentinela como portão num script.

### Uso como biblioteca

```python
from sentinela import auditar

resultado = auditar(pacote)        # pacote é um dict, mesmo formato do JSON
if resultado["estado"] != "OK":
    print(resultado["texto"])      # motivo, trecho e correção necessária
```

## O pacote de auditoria

O agente monta um JSON com o rascunho e tudo o que declara como prova:

| Campo | O que é |
|---|---|
| `pergunta` | A pergunta do usuário. Se ela pede uma quantidade (por exemplo, "me lista 3") e o rascunho é uma lista numerada, a quantidade é conferida. |
| `rascunho` | O texto que o agente pretende entregar. |
| `afirmacoes` | Lista de afirmações verificáveis: `texto`, `valor` (o numero afirmado, em digitos), `classe` (A a F), `tipo` (`condicao_atual` ou `historico`), `evidencias` (ids) e `ancora` (o rotulo do numero na evidencia, obrigatorio quando a evidencia citada tem varios numeros: o valor precisa estar no segmento do rotulo). Para cálculos (classe E): `formula`, `operandos`, `resultado`. |
| `evidencias` | Lista de leituras: `id`, `fonte`, `leitura_atual` (true se lida nesta execução), `trecho`, `origem` (`dono` quando é uma mensagem do próprio usuário). |
| `autorizacoes` | Livro de autorizações: `acao`, `confirmado` (o sistema confirmou o resultado), `origem` (`dono` ou `palavras_do_dono`; qualquer outra, ou ausente, não autoriza). |
| `textos_links` | Opcional: `{url: texto esperado na página}` para conferir o destino final. |
| `tentativa`, `versoes_anteriores` | Controle de retry: no máximo 3 ciclos, e a mesma falha duas vezes bloqueia. |

## O que a Sentinela confere

| Regra | Reprova quando |
|---|---|
| Extração independente | Um número ou preço aparece no rascunho sem afirmação declarada com valor exatamente igual. |
| Matriz de evidência | Uma afirmação classe A ou B não aponta evidência, ou aponta uma que não existe. |
| Validade temporal | Uma condição atual é sustentada por leitura antiga. |
| Cálculo | A conta refeita com avaliador seguro (sem `eval`) não bate com o resultado declarado. |
| Escopo e quantidade | A lista entregue tem mais ou menos itens do que o pedido. |
| Autorização | Uma ação anunciada ("criei", "subi", "publiquei", "fiz push"...) não tem autorização do dono, ou não foi confirmada pelo sistema. Texto colado de outra fonte nunca autoriza. |
| Status inflado | "Aprovado pelo dono", "você aprovou", "seu aval", "ficou aprovado" sem uma evidência cuja origem é o dono. |
| Certeza | "Com certeza", "comprovado" e afins sem evidência classe A ou B. |
| Conclusão sem prova | "Está tudo pronto", "pronto e testado", "zero erros" sem evidência classe A ou B (por exemplo, um teste executado). |
| Assuntos fechados | Um tema que o usuário mandou esquecer aparece sem exceção autorizada. |
| Links | O link não chega a um destino final válido, ou o destino não corresponde ao texto anunciado. |
| Comunicação | Travessão longo, ou resposta que começa com desculpa. |

Falha do próprio auditor nunca vira aprovação: arquivo ilegível ou erro técnico resultam em BLOQUEADO ou NÃO VERIFICADO.

## Classes de evidência (2.2)

- **A**: fonte primária consultada nesta execução.
- **B**: fonte secundária confiável consultada nesta execução.
- **C**: declaração direta do usuário.
- **D**: informação histórica ou memória. Sustenta fato histórico com data, nunca condição atual sozinha.
- **E**: resultado derivado, com operandos e fórmula refeita.
- **F**: hipótese. Nunca apresentada como fato.

A 3.0 muda quem atribui a classe: o gravador, nunca o gerador. Veja o desenho.

## Assuntos fechados

Copie o modelo e adapte:

```bash
cp assuntos_fechados.exemplo.json assuntos_fechados.json
```

O arquivo real fica fora do Git (`.gitignore`), porque costuma conter temas pessoais.

## Log e relatório semanal

Cada auditoria grava uma linha em `auditorias.jsonl`, sem o texto do rascunho e sem dados pessoais. Cada registro leva `origem`: `real` ou `teste`.

```bash
python3 relatorio_semanal.py
```

O relatório conta só auditorias reais. A métrica principal são as correções do usuário por semana (`correcoes_usuario.jsonl`): quantas vezes ele precisou segurar a linha.

Variáveis de ambiente:

- `SENTINELA_LOG`: caminho alternativo para o log. Os testes usam isso para nunca contaminar a linha de base.
- `SENTINELA_TESTE=1`: marca as auditorias como teste.

## Limites

Escapes conhecidos: 0. O ANC-8 foi fechado pela regra do rotulo antes do valor (PR #23) e saiu da lista em PR proprio, como a guarda exige. A lista guardada fica em `benchmark/escapes_conhecidos.json`: escape fora da lista reprova o benchmark, id da lista que nao existe reprova, escape da lista que deixou de escapar gera aviso para a limpeza, e a lista so muda em PR proprio sem tocar `sentinela.py`.

A coerencia da ancora e lexica: ela pega o desvio de rotulo, nao o de sentido. A ultima palavra de conteudo antes do valor (com ou sem ":", pulando verbo de ligacao) precisa ser do rotulo da fonte. Limite: qualificador escrito antes do rotulo ("os ativos restantes sao 8" contra "restantes: 8") ainda passa, porque a regra nao separa adjetivo de substantivo.

Qualificadores do valor por igualdade: as palavras logo depois do numero precisam ser as mesmas na afirmacao e na fonte, nos dois sentidos ("2 boletos vencidos" nao sustenta "2 boletos"; "8 arquivos" nao sustenta "8 arquivos ativos"), e as ultimas palavras antes do ":" na afirmacao precisam ser o rotulo da fonte. Gerundio ("processando") nunca casa com participio ("processados"). Limite: quando a fonte nao traz palavra nenhuma depois do numero ("restam: 69"), a afirmacao pode trazer uma unidade ("restam 69 arquivos"); por isso "restam 69 ativos" passa contra "restam: 69". Declarar a unidade na fonte fecha esse caso.

Formas permitidas no modo fechado, alem de pergunta, oferta e negacao: plano em primeira pessoa ("vou enviar em seguida"), futuro passivo ("o relatorio sera enviado amanha") e pendencia ("falta enviar", "aguarda revisao"). O resto da oracao continua conferido. Continuam como fato: plano que pressupoe acao anterior ("reenviar", "de novo", "terminar de", "continuar a", "voltar a", "retomar"), salvo com "tentar" ("posso tentar de novo?"), e pendencia que afirma o resto feito ("so falta", "falta pouco") ou quantidade ("faltam tres arquivos"). Prefixo "re": uma palavra que comeca com "re" e cujo resto e forma (infinitivo, futuro de primeira pessoa, participio, gerundio ou subjuntivo, com as trocas ortograficas: "republique", "recorrija", "remergeie") de um verbo de acao da lista `_VERBOS_FUTURO` pressupoe acao anterior ("reativar", "sera reaprovado", "reenviarei"), em qualquer forma permitida. Raiz de menos de 4 letras fica de fora ("rever", "reler"), e verbo cuja raiz nao esta na lista nao pressupoe nada ("responder", "remover", "registrar"). Os marcadores "terminar de", "continuar a", "voltar a", "acabar de" e "retomar" valem tambem no gerundio e no subjuntivo, e "repetir" pressupoe acao anterior em qualquer forma. Limites: verbo de acao fora da lista com "re" ("refatorar") passa; "Posso repetir a pergunta?" e barrado (alarme falso declarado).

Futuro simples de primeira pessoa ("enviarei amanha", "faremos o deploy") passa so para os verbos de uma lista fechada (`_VERBOS_FUTURO`). O motivo: pela terminacao, o futuro de um verbo tem a forma do preterito de outro ("comparei", "preparei", "alterei" sao preterito), e uma regra por terminacao deixaria o passado passar como plano. Verbo fora da lista no futuro continua barrado (alarme falso declarado). Futuro de terceira pessoa ("o site funcionara") nao e plano e continua barrado.

Ancora derivada: sem ancora declarada e com um numero so na evidencia citada, o rotulo vem das palavras logo antes do valor e precisa casar palavra a palavra com o rotulo inteiro de um segmento (igualdade ou sinonimo da tabela, nunca radical). Com varios numeros, a ancora continua obrigatoria. Palavras de tempo presente ("atual", "vigente", "hoje", "agora") sao neutras no rotulo; qualquer outro qualificador ("anterior", "minimo") fecha a porta.

Data por extenso: um valor que e parte de uma data completa na afirmacao ("20 de dezembro de 2026", "20/12/2026") e conferido pela data inteira do segmento da ancora. Link exato: so a forma de identidade ("o link e <url>", "<rotulo>: <url>") com a URL inteira igual a uma URL do trecho sustenta N1; palavra de estado ("no ar", "funciona", "correto") fecha a porta, e o destino continua com o teste de link.

Evidencia com origem declarada fora da lista externa (agente, assistente, relato) ou com fonte que nomeia o proprio agente vale no maximo N3: o agente nao prova o proprio relato. Sem origem declarada, vale como antes; quem captura a origem de verdade e o livro da fase 2.

Ferramenta registrada sem campos de recibo fecha como executada com recibo vazio: sem identificador declarado, nao ha o que conferir no destino, e a conferencia fica so no livro.


Campo sensivel do recibo e guardado como HMAC-SHA256 com uma subchave derivada da chave local (nao mais SHA-256 puro): sem a chave, um dicionario de e-mails ou telefones nao reverte o valor. Limite: quem tem acesso a chave local (quem controla a maquina) consegue conferir um palpite.


A assinatura local (HMAC-SHA256, chave gerada na maquina) detecta alteracao por quem nao tem a chave. Contra quem controla a maquina, so a ancora externa da cabeca da cadeia protege, como adaptador opcional desligado por padrao.
 honestos

- A 2.3 audita texto e evidências declaradas. Não executa a construção nem testa o produto entregue.
- Depende das evidências que o gerador declara. A extração independente reduz, mas não elimina, evidência fraca bem declarada. A 3.0 foi desenhada para fechar esse furo.
- Roda quando o agente a chama. Não é um portão da plataforma.
- A detecção de ações e de status é por famílias de padrões em português, com guardas para pergunta, negação e pendência. Paráfrases fora das famílias escapam; isso é papel do divergente da 3.0.
- Citação entre aspas tem só duas portas de imunidade: contenção literal numa evidência da fonte e forma de teste completa (esperado + token e obtido + token, ou tabela com esse cabeçalho). Todo o resto é lido como afirmação, como no comportamento original. Na 2.x, até o trecho de evidência e a sua origem são declarados pelo gerador. A contenção só abre com origem de uma taxonomia fixa e externa (dono, palavras_do_dono, documento, fonte_externa, terceiro, cliente, fornecedor), o que fecha o erro desatento de rotular o próprio log como fonte, mas não impede um gerador que mente a origem. Na 3.0, quem fecha isso é o gravador, que atribui a origem por código.
- A camada mecânica protege contra o agente desatento, que escreve a afirmação direto. O agente que constrói um disfarce de propósito, por exemplo anáfora depois da forma de teste ("Esperado RETRY, obtido OK. Foi o que eu fiz."), é papel do divergente da 3.0, não de mais padrões.
- Passar nos testes demonstra o comportamento nos casos testados, não ausência de erros.

## Desenho 3.0

O desenho completo está em [SENTINELA-3.0.md](SENTINELA-3.0.md): três portais (entrada com contrato e eco de ordem, meio com gravador e livro de escritas, saída com resposta montada por slots), registro único, arquivo de política do dono, testes de construção, medição pelas correções do usuário e critérios de sucesso por fase.

Ele foi refinado em rodadas entre duas IAs com papéis convergente e divergente, com o dono como decisor. O registro está em [docs/rodadas](docs/rodadas/).

## Estrutura

```
sentinela.py                    auditor (2.3)
testes_regressao.py             testes; --readme atualiza a contagem acima
relatorio_semanal.py            relatório a partir do log real
assuntos_fechados.exemplo.json  modelo da lista de temas bloqueados
exemplos/                       pacotes de exemplo
SENTINELA-3.0.md                desenho da próxima versão
docs/rodadas/                   histórico do desenho
CHANGELOG.md                    histórico de versões
```

## Contribuindo

Encontrou um caso em que a Sentinela aprova algo errado? Abra uma issue com o pacote JSON mínimo que reproduz o erro. Toda correção entra junto com um teste de regressão.

## Autor e licença

Projeto de portfólio de André Luiz Gazire Maia ([GAZIRE.inc](https://github.com/gazzire)). Licença [MIT](LICENSE).

## Lista de "pronto"

Um PR só é apresentado para fusão quando tudo isto foi conferido na execução, nunca de memória:

- [ ] Invariantes I1, I2 e I3 conferidas (`python3 fase2/testes_invariantes.py --repo`).
- [ ] Cada teste novo falha no código anterior (prova de que testa algo).
- [ ] Regressão e fase 2 passando (`testes_regressao.py`, `fase2/testes_fase2.py`).
- [ ] Benchmark sintético sem escape novo (`benchmark/benchmark.py`).
- [ ] Uso real sem escape (`benchmark/uso_real.py`).
- [ ] Gerador de variações sem escape (`benchmark/gerador_variacoes.py`).
- [ ] Conjunto escondido do revisor sem escape (roda só no fim, contra o código já corrigido).
- [ ] README e números batendo com a execução.
- [ ] CI completo verde e `guarda-lista: success`.
- [ ] Quem escreveu não aprova: a fusão é do dono.

Alarme falso não abre nova rodada de revisão: vira limite declarado. Nova rodada só por escape.

## Guarda da lista de escapes conhecidos

O workflow `guarda-lista.yml` roda depois do workflow de testes
(`workflow_run`, definicao do main) e publica o status `guarda-lista`
no commit do PR. Se a lista de escapes conhecidos muda, o PR so pode
tocar a lista, casos novos e este README. Nenhum codigo do PR e
executado pela guarda.

## Distribuicao

Tres canais, o mesmo auditor:

- **MCP (principal):** `python3 mcp/servidor.py` sobe um servidor MCP em
  Python puro sobre stdio, sem SDK. Ferramentas: `auditar` e `versao`.
  Diferencas para a CLI: o teste de link vem **desligado**
  (`SENTINELA_REDE=1` liga; desligado, o link fica nao verificado e
  nunca sustenta OK) e a tentativa nao vem do pacote, o servidor conta
  no log as auditorias da mesma pergunta normalizada numa janela de 24
  horas (`SENTINELA_JANELA_HORAS`). Todo resultado leva o
  `auditoria_id`, as reprovacoes anteriores da pergunta e as
  reprovacoes da janela. A terceira tentativa reprovada sai BLOQUEADO (tres ciclos de correcao), e a mesma falha repetida em duas versoes seguidas tambem bloqueia. O
  relogio e do servidor: o `agora` do pacote e sobrescrito e fica
  registrado so como `agora_declarado`; divergencia maior que 5
  minutos sai como anomalia no resultado. Uma
  reformulacao de verdade escapa do bloqueio por pergunta, mas aparece
  no contador da janela: limite declarado.
- **Resposta fechada por padrao (so no MCP):** pelo MCP quem chama e
  o proprio agente, entao toda frase do rascunho precisa ser uma forma
  sem afirmacao de fato (pergunta, oferta, plano, pedido, recomendacao,
  reconhecimento curto ou negacao da propria acao) ou estar coberta
  por uma afirmacao declarada, que passa pelo nivel de evidencia. Caso
  contrario, falha `FRASE-SEM-PROVA`. Em vez de listar verbos proibidos
  (lista sempre incompleta), a regra enumera as formas permitidas.
  `SENTINELA_MODO=aberto` no servidor desliga; o pacote nao decide.
  Gerador de variacoes: `python3 benchmark/gerador_variacoes.py` (12894 frases
  combinadas por familia; escape 0/9130, falso positivo 0/3764).
  Benchmark proprio: `python3 benchmark/uso_real.py` (190 respostas no
  jeito que um agente escreve; reprova com qualquer escape).
  Pergunta que pressupoe fato ("sabia que o cliente pagou?", "o
  arquivo enviado ontem?") e conferida como afirmacao; pergunta direta
  ao usuario sobre a acao dele ("voce ja enviou?") passa. Frase
  parcialmente coberta por afirmacao declarada so passa se o resto
  tambem for forma permitida.
  Limites declarados: e uma regra por forma de frase, nao por sentido;
  afirmacao de conhecimento geral sem fonte tambem e barrada; perguntas
  sobre causa ("por que o deploy falhou?") e negacoes indiretas ("nao e
  verdade que publiquei") sao barradas (falso positivo, nunca escape).
- **Portao de entrega:** `python3 mcp/servidor.py gate [arquivo]` (ou
  pela entrada padrao) recebe o pacote JSON ou o texto puro da resposta,
  audita pelo mesmo caminho do MCP e sai com codigo 0 so com OK (1
  RETRY ou nao verificado, 2 BLOQUEADO, 3 entrada invalida). Use antes
  de mostrar a resposta: ela so sai com 0. Exemplos desligados por
  padrao: `adaptadores/portao_api.py` (para quem monta o agente por API)
  e `adaptadores/claude_code_stop_hook.py` (hook Stop do Claude Code:
  resposta reprovada faz o Claude continuar e corrigir; no BLOQUEADO o
  turno encerra com aviso). Para afirmar fatos no hook, o agente grava o
  pacote em `.sentinela/pacote.json` com o mesmo rascunho da resposta.
  Hook quebrado nunca e passe livre: erro de carga, erro interno ou
  evento sem a resposta viram bloqueio com aviso. Depois de registrar o
  hook, confira com `python3 adaptadores/claude_code_stop_hook.py
  --autoteste`. Se o projeto tiver o livro da fase 2 em
  `.sentinela/escritas.jsonl`, o hook o usa por padrao.
  Limites declarados: no Claude Code o texto ja esta na tela quando o
  hook roda (o hook obriga a correcao, nao esconde); em aplicativo de
  conversa sem hook, o agente ainda pode responder sem passar pelo
  portao; sem o livro, o trecho e o horario da evidencia sao declarados
  pelo agente (limite da 2.x), inclusive na regra de fonte
  desatualizada, que compara a fonte pelo nome e pelo rotulo do
  segmento.
- **CLI:** `python3 sentinela.py pacote.json`. No repositorio, o teste
  de link vem ligado; `SENTINELA_REDE=0` desliga. A CLI aceita o
  `agora` do pacote (caminho do dono e dos testes); o MCP nao.
- **Adaptadores:** exemplos em `adaptadores/`, desligados por padrao.
  Nada e instalado automaticamente.

Instalacao opcional pelo `pyproject.toml` (`pip install .`), sem
dependencias: comandos `sentinela` e `sentinela-mcp`. Instalado, o log
padrao vai para `~/.sentinela/auditorias.jsonl`; no repositorio, fica
ao lado do codigo. `SENTINELA_LOG` manda nos dois casos.
