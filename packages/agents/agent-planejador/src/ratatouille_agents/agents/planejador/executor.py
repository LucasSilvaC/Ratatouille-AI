"""Entrada estruturada para ferramentas; futura seleção por LLM usa a mesma porta."""
from copy import deepcopy
from datetime import date

from jsonschema import Draft202012Validator, FormatChecker

from .agent import Planejador
from .tools.catalogo import CONTRATOS, listar_ferramentas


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
            "novo_dia": agente.novo_dia,
        }

    def ferramentas(self) -> list[dict]:
        return listar_ferramentas()

    def executar(self, ferramenta: str, argumentos: dict | None = None):
        if ferramenta not in self._operacoes:
            raise ValueError(f"ferramenta desconhecida: {ferramenta}")
        parametros = {} if argumentos is None else deepcopy(argumentos)
        Draft202012Validator(
            CONTRATOS[ferramenta]["parameters"], format_checker=FormatChecker(),
        ).validate(parametros)
        if ferramenta in {"escolher", "substitutos", "trocar"}:
            refeicao, posicao = parametros["refeicao"], parametros["posicao"]
            mostradas = self.agente.mostradas.get(refeicao)
            if mostradas is None or posicao >= len(mostradas):
                raise ValueError("gere opções antes de escolher ou trocar; posição indisponível")
            if "grupo" in parametros:
                grupos = {item["grupo"] for item in mostradas.iloc[posicao].itens}
                if parametros["grupo"] not in grupos:
                    raise ValueError("grupo indisponível na opção exibida")
        if ferramenta == "novo_dia" and "data" in parametros:
            parametros["data"] = date.fromisoformat(parametros["data"])
        return self._operacoes[ferramenta](**parametros)
