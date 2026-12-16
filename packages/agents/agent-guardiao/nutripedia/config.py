"""Caminhos e configuração da Nutripédia.

Os PDFs e o índice ficam fora do Git, em packages/agents/data/nutripedia/; as fichas em
Markdown, escritas pelo grupo, ficam no Git, em data/nutripedia/fichas/.
A chave do Gemini vem da variável de ambiente GEMINI_API_KEY ou de infra/.env,
o arquivo de ambiente único do monorepo.
"""

import os
from pathlib import Path

from ratatouille_agents.agents.guardiao.config import ARQUIVO_ENV, ler_env, obter_valor_env

# .../packages/agents/src/ratatouille_agents/tools/nutripedia/config.py
_PACOTE = Path(__file__).resolve().parents[1]

PASTA_DADOS = Path(os.environ.get("NUTRIPEDIA_DADOS") or _PACOTE / "data" / "nutripedia")
PASTA_PDFS = PASTA_DADOS / "pdfs"
PASTA_INDICE = PASTA_DADOS / "indice"
# fichas escritas pelo grupo (uma por alergia, doença, intolerância ou estilo); ficam no Git
PASTA_FICHAS = Path(os.environ.get("RATATOUILLE_FICHAS_DIR") or _PACOTE / "data" / "nutripedia" / "fichas")

MODELO_EMBEDDING = "paraphrase-multilingual-MiniLM-L12-v2"


def obter_chave_gemini(arquivo_env: Path = ARQUIVO_ENV) -> str | None:
    """Devolve a chave do Gemini do ambiente ou de infra/.env, ou None se não houver."""
    return obter_valor_env("GEMINI_API_KEY", arquivo_env)
