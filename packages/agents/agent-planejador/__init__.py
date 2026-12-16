"""Planejador alimentar: motor determinístico e conversa LLM opcional."""

from pathlib import Path

from ratatouille_agents.agents.planejador.agent import Planejador, metas_do_perfil
from ratatouille_agents.agents.planejador.executor import ExecutorPlanejador
from ratatouille_agents.agents.planejador.cliente import (
    ClientePlanejador,
    contrato_planejador,
)
from ratatouille_agents.agents.planejador.conversa import (
    ConversaPlanejador,
    ResultadoConversa,
)
from ratatouille_agents.agents.planejador.tools.geracao_cardapio.montador_combinacoes import (
    SemOpcoesSeguras,
)
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.metas_dri import (
    ForaDoEscopo,
    calcular_dri,
)
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.restricoes_alimentares import (
    EntradaInvalida,
)

CAMINHO_SCHEMA_ENTRADA = (
    Path(__file__).parent / "data" / "entrada_planejador.schema.json"
)

__all__ = [
    "Planejador",
    "ExecutorPlanejador",
    "ClientePlanejador",
    "contrato_planejador",
    "ConversaPlanejador",
    "ResultadoConversa",
    "EntradaInvalida",
    "ForaDoEscopo",
    "SemOpcoesSeguras",
    "calcular_dri",
    "metas_do_perfil",
    "CAMINHO_SCHEMA_ENTRADA",
]
