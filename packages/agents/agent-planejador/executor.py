"""Entrada estruturada compartilhada pela CLI e pelo adaptador HTTP/LLM."""

from copy import deepcopy
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from .agent import Planejador
from .tools.catalogo import CONTRATOS, listar_ferramentas


def validar_entrada_planejador(entrada: dict) -> None:
    """Valida o contrato JSON com precisão decimal para o passo de 0,01 do PAL."""
    caminho = Path(__file__).parent / "data" / "entrada_planejador.schema.json"
    schema = json.loads(caminho.read_text(encoding="utf-8"), parse_float=Decimal)
    valores = json.loads(json.dumps(entrada, allow_nan=False), parse_float=Decimal)
    Draft202012Validator(schema).validate(valores)


class ExecutorPlanejador:
    def __init__(self, agente: Planejador):
        self.agente = agente
        self._operacoes = {
            "metas": lambda: deepcopy(agente.metas),
            "dia": agente.dia,
            "opcoes": agente.opcoes,
            "escolher": agente.escolher,
            "substitutos": agente.substitutos,
            "trocar": agente.trocar,
            "estado": agente.estado,
            "explicar": self._explicar,
            "novo_dia": agente.novo_dia,
            "evitar_alimento": agente.evitar_alimento,
            "preferir_menos": agente.preferir_menos,
            "preferencias": agente.preferencias,
            "metas_macro": agente.metas_macro,
        }

    def ferramentas(self) -> list[dict]:
        return listar_ferramentas()

    def _explicar(self, refeicao: str) -> dict:
        prefere, evita = self.agente.explicar(refeicao)
        return {
            "refeicao": refeicao,
            "prefere": prefere.round(3).to_dict(),
            "evita": evita.round(3).to_dict(),
        }

    def executar(self, ferramenta: str, argumentos: dict | None = None):
        parametros = self.validar(ferramenta, argumentos)
        return self._operacoes[ferramenta](**parametros)

    def validar(self, ferramenta: str, argumentos: dict | None = None) -> dict:
        """Valida sem executar nem alterar a sessão."""
        if ferramenta not in self._operacoes:
            raise ValueError(f"ferramenta desconhecida: {ferramenta}")
        parametros = {} if argumentos is None else deepcopy(argumentos)
        Draft202012Validator(
            CONTRATOS[ferramenta]["parameters"],
            format_checker=FormatChecker(),
        ).validate(parametros)
        if ferramenta in {"escolher", "substitutos", "trocar"}:
            refeicao, posicao = parametros["refeicao"], parametros["posicao"]
            mostradas = self.agente.mostradas.get(refeicao)
            if mostradas is None or posicao >= len(mostradas):
                raise ValueError(
                    "gere opções antes de escolher ou trocar; posição indisponível"
                )
            if "grupo" in parametros:
                grupos = {item["grupo"] for item in mostradas.iloc[posicao].itens}
                if parametros["grupo"] not in grupos:
                    raise ValueError("grupo indisponível na opção exibida")
        if ferramenta == "novo_dia" and "data" in parametros:
            parametros["data"] = date.fromisoformat(parametros["data"])
        return parametros
