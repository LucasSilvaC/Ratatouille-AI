"""Contrato mínimo entre a conversa e um provedor de linguagem."""

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class ChamadaFerramenta:
    id: str
    nome: str
    argumentos: str


@dataclass(frozen=True)
class RespostaModelo:
    texto: str | None = None
    chamadas: tuple[ChamadaFerramenta, ...] = ()


class Modelo(Protocol):
    def responder(
        self, mensagens: list[dict], ferramentas: list[dict]
    ) -> RespostaModelo: ...
