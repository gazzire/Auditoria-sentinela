# Adaptador: middleware generico (exemplo, desligado por padrao)

Nada aqui e instalado automaticamente. Copie para o seu projeto e
ligue onde o seu agente monta a resposta final.

```python
import json
import subprocess
import sys

def auditar(pacote: dict) -> str:
    """Devolve o texto da auditoria. So entregue a resposta se o
    resultado for OK; RETRY pede correcao, BLOQUEADO e NAO VERIFICADO
    nunca saem como resposta confirmada."""
    proc = subprocess.run(
        [sys.executable, "sentinela.py", "/dev/stdin"],
        input=json.dumps(pacote), capture_output=True, text=True)
    return proc.stdout
```

Para agentes com MCP, prefira o servidor em `mcp/servidor.py`: ele
conta as tentativas pelo log e vem com a rede desligada.
