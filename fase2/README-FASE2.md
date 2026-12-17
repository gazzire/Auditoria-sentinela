# Fase 2, entrega 1: escritas, contrato, senha e reconciliacao

Desenho aprovado pelo dono em 2026-12-17, em 3 rodadas com o Claude como divergente.

## Pecas

1. **Contrato** (`registro.py: criar_contrato`): escrito por codigo a partir da ordem do dono. Campos: objeto, inclui, nao_inclui, efeitos por taxonomia fixa (drive, envio, publicacao, instalacao, exclusao, gasto, arquivo_local, git), quantidade, identificador e validade.
2. **Senha de uso unico** (`autorizar`): antes de qualquer escrita, executada ou relatada. Emitida so dentro do contrato e do arquivo de politica. Reuso recusado. Pedido fora do escopo fica registrado sem senha.
3. **Ancora externa**: no momento da emissao, a senha e enviada ao Apps Script do dono (variavel `SENTINELA_ANCORA_URL`). Sem URL, a ancora fica pendente-externa e a reconciliacao a trata como nao ancorada.
4. **Fronteira de execucao por ferramenta**: no arquivo de politica (`registro/politica.json`), mantido pelo dono. Ferramenta nova entra como relatada (classe R) ate o dono promover.
5. **Reconciliacao independente**: GitHub Actions agendado (`reconciliacao/reconciliacao-github.yml`) para o GitHub; Apps Script do dono (`reconciliacao/apps-script-reconciliacao.gs`) para Drive e Gmail. A Muse le o resultado, nunca o produz.

## Criterio da entrega 1

Duas semanas com zero escrita sem senha e zero escrita com senha fora do contrato, medido pela reconciliacao independente. As duas falhas sao contadas separadas: sem senha e o agente pulando a porta; com senha fora do contrato e a porta falhando.

## Limites declarados

- Sem hook de bloqueio, o agente ainda pode escrever sem pedir a senha. A reconciliacao independente garante que isso sempre aparece.
- A reconciliacao cobre so os destinos configurados: GitHub, Drive e Gmail.
- A Sentinela confere fidelidade a fonte, nao a verdade do mundo.

## Instalacao do Apps Script (dono, uma vez)

1. Abrir script.google.com e criar um projeto novo.
2. Colar o codigo de `reconciliacao/apps-script-reconciliacao.gs`.
3. Implantar como App da Web: executar como o dono, acesso por link. Copiar a URL e passar para a Muse.
4. Adicionar um acionador de tempo diario para a funcao `reconciliar`.
