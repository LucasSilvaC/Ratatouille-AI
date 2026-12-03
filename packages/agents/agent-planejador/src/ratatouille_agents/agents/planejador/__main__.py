"""CLI local: perfil estruturado → ferramenta determinística → JSON."""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from jsonschema import Draft202012Validator, ValidationError

from . import CAMINHO_SCHEMA_ENTRADA, ExecutorPlanejador, Planejador
from .tools.catalogo import listar_ferramentas


def _serializar(valor):
    if isinstance(valor, np.generic):
        return valor.item()
    raise TypeError(f"tipo não serializável: {type(valor).__name__}")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Planejador alimentar local, sem LLM.")
    parser.add_argument("entrada", nargs="?", type=Path, help="JSON do perfil alimentar")
    parser.add_argument("--despensa", type=Path, help="CSV da despensa; necessário se o padrão estiver ausente")
    parser.add_argument("--ferramenta", default="dia")
    parser.add_argument("--argumentos", default="{}", help="argumentos da ferramenta em JSON")
    parser.add_argument("--listar-ferramentas", action="store_true")
    args = parser.parse_args()
    if args.listar_ferramentas:
        print(json.dumps(listar_ferramentas(), ensure_ascii=False))
        return 0
    if args.entrada is None:
        parser.error("informe entrada.json ou --listar-ferramentas")
    try:
        entrada = json.loads(args.entrada.read_text(encoding="utf-8"))
        schema = json.loads(CAMINHO_SCHEMA_ENTRADA.read_text(encoding="utf-8"))
        Draft202012Validator(schema).validate(entrada)
        argumentos = json.loads(args.argumentos)
        despensa = None
        if args.despensa is not None:
            despensa = pd.read_csv(args.despensa, dtype={"id_base": str, "nutriscore": str}).fillna(
                {"id_base": "", "nutriscore": ""},
            )
        executor = ExecutorPlanejador(Planejador.da_entrada(entrada, despensa=despensa))
        resultado = executor.executar(args.ferramenta, argumentos)
        print(json.dumps(resultado, ensure_ascii=False, allow_nan=False, default=_serializar))
        return 0
    except ValidationError:
        print("entrada ou argumentos inválidos; consulte os schemas das ferramentas e do perfil", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError) as erro:
        print(f"não foi possível executar o planejador: {erro}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
