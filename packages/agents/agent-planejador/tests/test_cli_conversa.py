import json
import os
import subprocess
import sys

from test_planejador_executor import PERFIL, despensa_controlada


def test_terminal_inicia_com_catalogo_real_e_sai_sem_api_ou_chamada_ao_modelo(tmp_path):
    entrada = tmp_path / "entrada.json"
    entrada.write_text(
        json.dumps({"dados_dri": PERFIL, "avisos": ["AVISO-TESTE"]}), encoding="utf-8"
    )
    despensa = tmp_path / "despensa.csv"
    despensa_controlada().to_csv(despensa, index=False)
    resultado = subprocess.run(
        [
            sys.executable,
            "-m",
            "ratatouille_agents.agents.planejador.cli_conversa",
            "--entrada",
            str(entrada),
            "--despensa",
            str(despensa),
        ],
        input="sair\n",
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
        cwd=tmp_path,
        env={
            **os.environ,
            "OPENAI_API_KEY": "chave-ficticia",
            "PYTHONIOENCODING": "utf-8",
        },
    )
    assert resultado.returncode == 0, resultado.stderr
    assert "AVISO-TESTE" in resultado.stdout


def test_terminal_informa_chave_ausente_sem_tentar_conectar(tmp_path):
    ambiente = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
    resultado = subprocess.run(
        [
            sys.executable,
            "-m",
            "ratatouille_agents.agents.planejador.cli_conversa",
            "--entrada",
            "entrada.json",
        ],
        capture_output=True,
        text=True,
        timeout=30,
        cwd=tmp_path,
        env=ambiente,
    )
    assert resultado.returncode == 2
    assert "OPENAI_API_KEY" in resultado.stderr
