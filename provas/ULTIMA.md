# Prova semanal: FUNCIONANDO

Data: 2026-12-21, 09:33 (horario de Brasilia).
Codigo provado: commit `7f9f483f754caa65bcb03b9ac88162b4e5c957e1` do main.

| Verificacao | Resultado |
| --- | --- |
| Testes de regressao | 575/575 |
| Testes da fase 2 | 73/73 |
| Benchmark sintetico, escapes | 0/58 |
| Escapes conhecidos | 0 |
| Benchmark sintetico, alarmes falsos declarados | 1/18 |
| Uso real, escapes | 0/125 |
| Uso real, alarmes falsos declarados | 3/65 |
| Gerador de variacoes, escapes | 0/9130 |
| Exemplo aprovado aceito | OK |
| Exemplo reprovado barrado (exige RETRY) | RETRY |

Origem desta execucao: execucao local da conversa GitHub, em
21/12/2026, rodando provas/gerar_prova.py do pedido de fusao 31
contra o commit atual do main. O agendamento do GitHub ainda nao
roda sozinho, porque o pedido de fusao 31 continua aberto, sem
fusao. Nao foi uma execucao do GitHub Actions.

O que mudou desde a prova anterior, de 19/12/2026: o main avancou
do commit c143fe7 para o commit 7f9f483, com a fusao do pedido 20
(publicacao no indice de pacotes) em 19/12/2026. As suites e os
benchmarks rodaram de novo contra o codigo atual nesta data e os
numeros sairam iguais aos da prova anterior: regressao 575/575,
fase 2 73/73, escapes 0/58, uso real 0/125, gerador 0/9130. Se
algo falhar, esta pagina diz FALHOU. Nenhum numero aqui e escrito
a mao.
