# Auditoria Sentinela

[![Python](https://img.shields.io/badge/Python-puro%2C%20sem%20dependencias-blue)]()
[![Testes](https://img.shields.io/badge/testes-211%2F211%20aprovados-brightgreen)]()
[![Licenca](https://img.shields.io/badge/licenca-MIT-lightgrey)]()

> O agente disse que fez. A Sentinela pede a prova.

**Estado do projeto:** implementado: 2.2 (auditor em Python, familias de erro cobertas por ataque adversarial, contagem de testes gerada pela execucao) | desenhado e aprovado pelo dono: 3.0 | implantacao: fase 1, medicao, em andamento. Desenho nao e implementacao: o que roda hoje e a 2.2.

Projeto de portfolio de Andre Luiz Gazire Maia (GAZIRE.inc): um auditor independente de respostas para agentes de IA, nascido de erros reais de um assistente pessoal e refinado em conversa entre IAs com papeis divergentes.

Auditor independente de respostas para agentes de IA. Antes de uma resposta com fatos, numeros, datas, precos, links, listas ou anuncios de acao ser entregue, a Sentinela confere o rascunho contra regras fixas e devolve OK, RETRY, BLOQUEADO ou NAO VERIFICADO.

Principio central: compreender antes de responder; comprovar antes de afirmar; auditar antes de liberar. Objetivo final: impedir que uma resposta incorreta seja apresentada como correta.

## Como funciona

1. O agente monta um pacote JSON com a pergunta, o rascunho, as afirmacoes verificaveis, as evidencias (fonte, hora de leitura, trecho, classe) e o livro de autorizacoes.
2. A Sentinela extrai numeros, datas, precos, links e verbos de acao do rascunho por conta propria e cruza com o pacote declarado. Afirmacao presente no texto e ausente do pacote gera RETRY.
3. Regras aplicadas: escopo e quantidade exatos; matriz afirmacao e evidencia com hierarquia fixa A a F; validade temporal (condicao atual exige leitura atual); calculos refeitos; links testados ate o destino final; autorizacao com escopo e consumo unico; certeza controlada por classe; assuntos fechados com excecoes; comunicacao sem travessao longo e sem desculpa de abertura; retry com alteracao obrigatoria, no maximo 3 ciclos.
4. Falha do auditor gera BLOQUEADO ou NAO VERIFICADO, nunca aprovacao. Cada auditoria gera um registro em log JSONL sem dados pessoais e sem o texto do rascunho.

## Classes de evidencia

- A: fonte primaria consultada nesta execucao.
- B: fonte secundaria confiavel consultada nesta execucao.
- C: declaracao direta do usuario.
- D: informacao historica ou memoria. Sustenta fato historico com data declarada, nunca condicao atual sozinha.
- E: resultado derivado, com operandos, formula e validacao.
- F: hipotese ou nao confirmado. Nunca apresentado como fato.

## Uso

```
python3 sentinela.py pacote.json
python3 testes_regressao.py
python3 relatorio_semanal.py
```

Sem dependencias externas: Python puro, biblioteca padrao apenas.

## Limites honestos

- A Sentinela audita texto e evidencias declaradas. Nao executa a construcao nem testa o produto entregue.
- Depende das evidencias que o gerador entrega; a extracao independente reduz, mas nao elimina, evidencia fraca bem declarada.
- Roda quando o agente a chama. Nao e um portao da plataforma.
- A aprovacao nos testes demonstra o comportamento nos casos testados, nao garantia de ausencia de erros.

## Desenho 3.0 (aprovado pelo dono em 2026-12-17)

O desenho completo esta em [SENTINELA-3.0.md](SENTINELA-3.0.md), refinado em rodadas entre duas IAs com papeis convergente e divergente: tres portais (entrada com contrato e eco de ordem em camadas, meio com gravador, livro de escritas e verificador fatorizado, saida com resposta montada por slots e selo de bloco), registro unico, arquivo de politica do dono, testes de construcao com executor e testador do caos, medicao pelas correcoes do dono e criterios de sucesso definidos antes de cada fase. A implantacao comeca pela fase 1, a medicao.

Licenca: MIT.
