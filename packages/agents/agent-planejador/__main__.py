"""CLI local: perfil estruturado → ferramenta determinística → JSON."""

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from jsonschema import ValidationError

from . import ExecutorPlanejador, Planejador
from .cliente import ClientePlanejador, contrato_planejador
from .executor import validar_entrada_planejador
from .serializacao import para_json
from .tools.catalogo import listar_ferramentas


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Planejador alimentar local, sem LLM.")
    parser.add_argument(
        "entrada", nargs="?", type=Path, help="JSON do perfil alimentar"
    )
    parser.add_argument(
        "--despensa",
        type=Path,
        help="CSV da despensa; necessário se o padrão estiver ausente",
    )
    parser.add_argument("--ferramenta", default="dia")
    parser.add_argument(
        "--argumentos", default="{}", help="argumentos da ferramenta em JSON"
    )
    parser.add_argument("--listar-ferramentas", action="store_true")
    parser.add_argument(
        "--contrato",
        action="store_true",
        help="exibir schemas de entrada, pedido e resultado",
    )
    parser.add_argument(
        "--pedido", type=Path, help="JSON ferramenta/argumentos; saída em envelope v1"
    )
    args = parser.parse_args()
    if args.contrato:
        print(para_json(contrato_planejador()))
        return 0
    if args.listar_ferramentas:
        print(json.dumps(listar_ferramentas(), ensure_ascii=False))
        return 0
    if args.entrada is None:
        parser.error("informe entrada.json ou --listar-ferramentas")
    try:
        entrada = json.loads(args.entrada.read_text(encoding="utf-8"))
        validar_entrada_planejador(entrada)
        argumentos = json.loads(args.argumentos)
        despensa = None
        if args.despensa is not None:
            despensa = pd.read_csv(
                args.despensa, dtype={"id_base": str, "nutriscore": str}
            ).fillna(
                {"id_base": "", "nutriscore": ""},
            )
        if args.pedido is not None:
            pedido = json.loads(args.pedido.read_text(encoding="utf-8"))
            resultado = ClientePlanejador(entrada, despensa=despensa).executar(pedido)
            print(para_json(resultado))
            return 0 if resultado["ok"] else 2
        executor = ExecutorPlanejador(Planejador.da_entrada(entrada, despensa=despensa))
        resultado = executor.executar(args.ferramenta, argumentos)
        print(para_json(resultado))
        return 0
    except ValidationError:
        print(
            "entrada ou argumentos inválidos; consulte os schemas das ferramentas e do perfil",
            file=sys.stderr,
        )
        return 2
    except (OSError, ValueError, TypeError) as erro:
        print(f"não foi possível executar o planejador: {erro}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
