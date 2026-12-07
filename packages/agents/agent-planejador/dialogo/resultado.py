from dataclasses import dataclass


@dataclass(frozen=True)
class RetornoFerramenta:
    ferramenta: str
    resultado: object


@dataclass(frozen=True)
class AcaoPendente:
    id: str
    ferramenta: str
    argumentos: dict


@dataclass(frozen=True)
class ResultadoConversa:
    texto: str
    ferramentas: tuple[str, ...]
    limite_atingido: bool = False
    avisos: tuple[str, ...] = ()
    avisos_metas: tuple[str, ...] = ()
    dados: tuple[RetornoFerramenta, ...] = ()
    acoes_pendentes: tuple[AcaoPendente, ...] = ()
