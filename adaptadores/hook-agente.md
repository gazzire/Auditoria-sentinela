# Adaptador: hook de agente (exemplo, desligado por padrao)

Nada aqui e instalado automaticamente. Copie o arquivo para o seu
ambiente e ligue no seu agente se quiser.

O hook recebe o pacote JSON por stdin, chama a CLI da Sentinela e
devolve o estado. Estado diferente de OK significa: nao entregar a
resposta como confirmada.

```bash
#!/usr/bin/env bash
# hook-sentinela.sh: le o pacote de stdin, audita, imprime o resultado.
python3 "$(dirname "$0")/../sentinela.py" /dev/stdin
```

Uso: `echo '<pacote json>' | bash hook-sentinela.sh`

A CLI no repositorio testa links (rede ligada); `SENTINELA_REDE=0` desliga.
