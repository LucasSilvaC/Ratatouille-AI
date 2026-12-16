import json
import os
import subprocess
import sys


def test_configuracao_vazia_preserva_diretorios_do_corpus_distribuido():
    programa = """
import json
from pathlib import Path
from ratatouille_agents.agents.guardiao.nutripedia import config
pacote = Path(config.__file__).resolve().parents[1]
print(json.dumps({
    "dados": str(config.PASTA_DADOS), "fichas": str(config.PASTA_FICHAS),
    "esperado": str(pacote / "data" / "nutripedia"),
}))
"""
    processo = subprocess.run(
        [sys.executable, "-c", programa], capture_output=True, text=True,
        env={**os.environ, "NUTRIPEDIA_DADOS": "", "RATATOUILLE_FICHAS_DIR": ""},
        check=True, timeout=30,
    )
    caminhos = json.loads(processo.stdout)
    assert caminhos["dados"] == caminhos["esperado"]
    assert caminhos["fichas"] == os.path.join(caminhos["esperado"], "fichas")
