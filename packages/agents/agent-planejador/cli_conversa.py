"""Conversa de terminal com a LLM e o executor no mesmo processo Python."""

import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import sys

import pandas as pd
from jsonschema import ValidationError

from .agent import Planejador
from .conversa import ConversaPlanejador
from .executor import ExecutorPlanejador, validar_entrada_planejador
from .serializacao import para_json


def exibir_resultado(resultado):
    for aviso in (*resultado.avisos, *resultado.avisos_metas):
        print(f"Aviso: {aviso}")
    print(f"planejador> {resultado.texto}")
    for retorno in resultado.dados:
        print(f"  [{retorno.ferramenta}] {para_json(retorno.resultado)}")
    for acao in resultado.acoes_pendentes:
        print(f"  Ação pendente: {para_json(asdict(acao))}")
        print(f"  Para executar, digite: confirmar {acao.id}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Conversa local com o Planejador Python."
    )
    parser.add_argument(
        "--entrada", type=Path, default=os.getenv("MONTADOR_ENTRADA") or None
    )
    parser.add_argument(
        "--despensa", type=Path, default=os.getenv("AI_API_DESPENSA") or None
    )
    parser.add_argument("--max-passos", type=int, default=8)
    args = parser.parse_args()
    if args.entrada is None:
        parser.error("informe --entrada ou MONTADOR_ENTRADA")
    if not os.getenv("OPENAI_API_KEY"):
        parser.error("configure OPENAI_API_KEY no ambiente (infra/.env)")
    try:
        from .models.openai_model import ErroModelo, ModeloOpenAI
    except ImportError:
        print(
            "Instale o extra llm de packages/agents/agent-planejador.", file=sys.stderr
        )
        return 2
    modelo = None
    try:
        entrada = json.loads(args.entrada.read_text(encoding="utf-8"))
        validar_entrada_planejador(entrada)
        despensa = None
        if args.despensa:
            despensa = pd.read_csv(
                args.despensa, dtype={"id_base": str, "nutriscore": str}
            ).fillna({"id_base": "", "nutriscore": ""})
        agente = Planejador.da_entrada(entrada, despensa=despensa)
        modelo = ModeloOpenAI()
        conversa = ConversaPlanejador(
            ExecutorPlanejador(agente), modelo, max_passos=args.max_passos
        )
        for aviso in [*agente.avisos, *agente.metas.get("avisos", [])]:
            print(f"Aviso: {aviso}")
        print('Escreva "sair" para terminar.')
        while True:
            pergunta = input("você> ").strip()
            if not pergunta or pergunta.lower() == "sair":
                return 0
            if pergunta.startswith("confirmar "):
                try:
                    exibir_resultado(conversa.confirmar(pergunta.split(maxsplit=1)[1]))
                except ValueError as erro:
                    print(f"Não foi possível confirmar: {erro}")
                continue
            exibir_resultado(conversa.responder(pergunta))
    except (EOFError, KeyboardInterrupt):
        return 0
    except ValidationError:
        print("Perfil inválido; consulte o schema do Planejador.", file=sys.stderr)
        return 2
    except (OSError, ValueError, ErroModelo) as erro:
        print(f"Não foi possível continuar a conversa: {erro}", file=sys.stderr)
        return 2
    finally:
        if modelo is not None:
            modelo.close()


if __name__ == "__main__":
    raise SystemExit(main())
