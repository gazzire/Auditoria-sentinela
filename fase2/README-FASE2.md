# Fase 2, entrega 1: escritas, contrato, senha e reconciliacao

Desenho aprovado pelo dono em 2026-12-17, sob o ESCOPO.md. Entrega refeita apos o CASO-015.

## Pecas

1. **Contrato** (`registro.py: criar_contrato`): escrito por codigo a partir da ordem do dono. Campos: objeto, inclui, nao_inclui, efeitos por taxonomia fixa (drive, envio, publicacao, instalacao, exclusao, gasto, arquivo_local, git), quantidade, identificador e validade.
2. **Senha de uso unico** (`autorizar`): antes de qualquer escrita, executada ou relatada. Emitida so dentro do contrato e do arquivo de politica. Reuso recusado. Pedido fora do escopo fica registrado sem senha.
3. **Ancora externa**: no momento da emissao, a senha e ancorada num commit na branch `ancoras` do repositorio publico, com horario do servidor do GitHub. Nenhuma conta e usada: o nucleo nao depende de servico pessoal de ninguem. Sem rede, a ancora fica pendente-externa e a reconciliacao a trata como nao ancorada.
4. **Fronteira de execucao por ferramenta**: no arquivo de politica (`registro/politica.json`), mantido pelo dono. Ferramenta nova entra como relatada (classe R) ate o dono promover.
5. **Reconciliacao independente**: GitHub Actions agendado (`reconciliacao/reconciliacao-github.yml`) compara commits e fusoes com as senhas ancoradas na branch `ancoras`. Adaptadores sao pecas opcionais, desligados por padrao; o de exemplo le o GitHub. Destinos sem adaptador ligado ficam cobertos so pela senha e pelo livro de escritas, e o limite fica declarado: disciplina com deteccao parcial.

## Criterio da entrega 1

Duas semanas com zero escrita sem senha e zero escrita com senha fora do contrato, medido pela reconciliacao independente. As duas falhas sao contadas separadas: sem senha e o agente pulando a porta; com senha fora do contrato e a porta falhando.

## Limites declarados

- Sem hook de bloqueio, o agente ainda pode escrever sem pedir a senha. A reconciliacao independente garante que isso sempre aparece.
- A reconciliacao cobre so os destinos configurados: GitHub, Drive e Gmail.
- A Sentinela confere fidelidade a fonte, nao a verdade do mundo.

## O que o dono instala

Nada. A reconciliacao roda no GitHub Actions do proprio repositorio e a ancora usa a branch `ancoras`. Nenhuma senha, conta ou servico do dono e necessario.
