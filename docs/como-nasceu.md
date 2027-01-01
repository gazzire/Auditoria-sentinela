# Como nasceu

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

## Registro do dia, 17 de dezembro de 2026

O dia inteiro foi de trabalho contínuo: cerca de 16 horas, das 5h da manhã às 22h05, com a Sentinela nascendo às 06h03 e a última fusão às 21h17. O fechamento do dia:

- **579 testes de regressão verdes** no main, mais 73 da fase 2.
- **Escapes conhecidos: zero.** O benchmark sintético fecha com 0 escapes em 58 ataques e 1 alarme falso declarado em 18.
- **Alarme falso reduzido à noite:** nas 94 formas legítimas do revisor, as barradas por engano caíram de 43 para 6 entre o código das 17h48 e o fechamento, sem abrir escape novo. As rodadas da noite abriram as portas da data completa, do link exato, da âncora derivada, dos planos em forma fechada e do futuro simples em primeira pessoa, cada uma fechando a porta para a pressuposição de ação anterior, inclusive na forma com "re".
- **O relatório semanal ganhou a contagem certa de esgotamento:** o relatório contava a partir da quarta tentativa e a Sentinela bloqueia na terceira; corrigido no PR #27, com o motivo do bloqueio gravado no log.
- **A verificação final é o uso real:** a Sentinela audita as respostas da IA que a chama, e o relatório semanal mostra quantas auditorias rodaram. Num aplicativo sem portão obrigatório, a cobertura depende de a IA chamar a Sentinela; o relatório torna isso visível.
