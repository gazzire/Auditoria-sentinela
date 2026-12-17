# Histórico de versões

## 2.2 (2026-12-17)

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
