"""Fachada JSON de uma sessão determinística, sem dependência de LLM ou HTTP."""

import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker, ValidationError

from .agent import Planejador
from .executor import ExecutorPlanejador, validar_entrada_planejador
from .serializacao import para_json


def contrato_planejador() -> dict:
    """Schemas públicos independentes de catálogo, modelo e servidor."""
    pasta = Path(__file__).parent / "data"
    nomes = {
        "entrada": "entrada_planejador.schema.json",
        "pedido": "execucao_planejador.schema.json",
        "resultado": "resultado_execucao.schema.json",
    }
    return {
        nome: json.loads((pasta / arquivo).read_text(encoding="utf-8"))
        for nome, arquivo in nomes.items()
    }


class ClientePlanejador:
    def __init__(self, entrada: dict, **configuracao):
        validar_entrada_planejador(entrada)
        self._executor = ExecutorPlanejador(
            Planejador.da_entrada(entrada, **configuracao)
        )

    @classmethod
    def do_executor(cls, executor: ExecutorPlanejador) -> "ClientePlanejador":
        """Adapta uma sessão já construída ou restaurada sem recriar seu motor."""
        if not isinstance(executor, ExecutorPlanejador):
            raise TypeError("executor deve ser um ExecutorPlanejador")
        cliente = cls.__new__(cls)
        cliente._executor = executor
        return cliente

    def executar(self, pedido: dict) -> dict:
        try:
            Draft202012Validator(
                contrato_planejador()["pedido"], format_checker=FormatChecker()
            ).validate(pedido)
            dados = self._executor.executar(pedido["ferramenta"], pedido["argumentos"])
            dados = self._dados_operacao(pedido, dados)
            return self._resultado(pedido["ferramenta"], dados)
        except ValidationError:
            return self._falha(
                pedido,
                "pedido_invalido",
                "Pedido inválido; consulte o contrato de execução.",
            )
        except FileNotFoundError:
            return self._falha(
                pedido,
                "catalogo_indisponivel",
                "Catálogo indisponível; forneça uma despensa compatível.",
            )
        except (ValueError, KeyError, IndexError):
            return self._falha(
                pedido,
                "operacao_recusada",
                "Operação recusada; verifique as opções exibidas e os argumentos.",
            )

    def _dados_operacao(self, pedido: dict, dados) -> dict:
        respostas = {
            "escolher": lambda: {"registrado": True, **pedido["argumentos"]},
            "novo_dia": lambda: {"data": self._executor.agente.data.isoformat()},
        }
        return respostas.get(pedido["ferramenta"], lambda: dados)()

    def _falha(self, pedido, codigo: str, mensagem: str) -> dict:
        ferramenta = pedido.get("ferramenta") if isinstance(pedido, dict) else None
        ferramenta = ferramenta if isinstance(ferramenta, str) else None
        return self._resultado(
            ferramenta, None, {"codigo": codigo, "mensagem": mensagem}
        )

    def _resultado(self, ferramenta: str | None, dados, erro=None) -> dict:
        agente = self._executor.agente
        return json.loads(
            para_json(
                {
                    "versao": "1",
                    "ok": erro is None,
                    "ferramenta": ferramenta,
                    "dados": dados,
                    "avisos": agente.avisos,
                    "avisos_metas": agente.metas.get("avisos", []),
                    "erro": erro,
                }
            )
        )
