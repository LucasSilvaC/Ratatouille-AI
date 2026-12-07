"""Leitura das configurações compartilhadas pelo pacote de agentes."""

import os
from pathlib import Path


_PACOTE = Path(__file__).resolve().parents[2]
_RAIZ = _PACOTE.parents[1]
ARQUIVO_ENV = _RAIZ / "infra" / ".env"


def ler_env(caminho: Path = ARQUIVO_ENV) -> dict[str, str]:
    """Lê pares CHAVE=valor de um arquivo .env."""
    valores: dict[str, str] = {}
    if not caminho.exists():
        return valores
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        valores[chave.strip()] = valor.strip().strip('"').strip("'")
    return valores


def obter_valor_env(nome: str, arquivo_env: Path = ARQUIVO_ENV) -> str | None:
    """Prioriza o ambiente do processo e usa infra/.env como fallback."""
    return os.environ.get(nome) or ler_env(arquivo_env).get(nome) or None
