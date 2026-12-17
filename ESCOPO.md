# Escopo da Auditoria Sentinela

Aprovado pelo dono em 2026-12-17. Este arquivo e o contrato do projeto: toda proposta, toda rodada e todo PR sao conferidos contra ele antes de qualquer outra coisa.

A Sentinela e um auditor para qualquer inteligencia artificial nao errar. Ela confere se a resposta ou a acao esta certa ou errada antes de chegar ao usuario. Nenhuma IA e a peca central: qualquer agente pode ser auditado, e qualquer agente pode operar a auditoria.

## Invariantes

- **I1.** Nenhuma peca depende de uma IA ou plataforma especifica.
- **I2.** Nenhuma peca depende de conta, senha, dado ou acao do dono para funcionar. Ela e autonoma. O nucleo funciona sem nenhuma conta. Peca opcional que usa conta de alguem vem desligada e so e ligada pela propria pessoa, na propria infraestrutura. Esclarecimento (2026-12-17): a infraestrutura nao depende do dono (conta, senha, instalacao). As ordens dependem dele, por definicao: confirmar uma ordem e acao do dono, e e o coracao do projeto.
- **I3.** Nenhum dado pessoal e lido sem pedido explicito, e nenhum dado pessoal e publicado.

## Como as invariantes sao conferidas

1. **Rodadas:** o primeiro item de toda rodada, antes de "defeito da proposta", e "a proposta respeita I1 a I3?", com resposta explicita. O divergente ataca primeiro o escopo, depois o mecanismo.
2. **PRs:** a descricao de todo PR traz uma secao "Invariantes" dizendo como o diff respeita I1, I2 e I3.
3. **CI:** um teste varre o diff por gatilhos de dependencia (nomes de servicos pessoais, `oauth`, `credencial`, `senha do dono`, `DriveApp`, `GmailApp`, nomes de IAs especificas). Havendo gatilho sem justificativa na secao "Invariantes", o CI falha.
4. **Casos:** erro de escopo vira caso no banco de casos e teste permanente. O CASO-015 e o primeiro: desenho fora do escopo do dono, originado pelo divergente e aceito pelo convergente, por ausencia de checagem contra o escopo do projeto em cada rodada.

## O que a Sentinela nao e

- Nao e uma ferramenta de uma IA especifica, nem um servico que le as contas do dono.
- Nao garante a verdade do mundo: confere fidelidade a fonte e a ordem do dono.
- Nao substitui o julgamento do dono: ela impede que o erro saia disfarcado de acerto.
