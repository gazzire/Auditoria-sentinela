"""Adaptador de exemplo para GitHub. Desligado por padrao (ESCOPO I2):
so funciona se a pessoa ligar, com o token dela, na infraestrutura dela.
Le commits pela API publica do repositorio indicado."""
import json
import urllib.request

from . import Adaptador


class AdaptadorGitHub(Adaptador):
    nome = "github"

    def __init__(self, repositorio, token=None):
        self.repositorio = repositorio
        self.token = token

    def ler_escritas(self, desde):
        url = f"https://api.github.com/repos/{self.repositorio}/commits?since={desde}"
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
        if self.token:
            req.add_header("Authorization", f"Bearer {self.token}")
        with urllib.request.urlopen(req, timeout=20) as resp:
            commits = json.loads(resp.read().decode("utf-8"))
        return [{"quando": c["commit"]["committer"]["date"], "id": c["sha"][:7],
                 "resumo": c["commit"]["message"].splitlines()[0]} for c in commits]
