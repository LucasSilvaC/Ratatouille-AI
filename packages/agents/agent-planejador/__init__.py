"""Planejador alimentar: agente determinístico, sem LLM."""
from pathlib import Path

from ratatouille_agents.agents.planejador.agent import Planejador, metas_do_perfil
from ratatouille_agents.agents.planejador.executor import ExecutorPlanejador
from ratatouille_agents.agents.planejador.tools.geracao_cardapio.montador_combinacoes import SemOpcoesSeguras
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.metas_dri import ForaDoEscopo, calcular_dri
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.restricoes_alimentares import EntradaInvalida

CAMINHO_SCHEMA_ENTRADA = Path(__file__).parent / "data" / "entrada_planejador.schema.json"

__all__ = ["Planejador", "ExecutorPlanejador", "EntradaInvalida", "ForaDoEscopo", "SemOpcoesSeguras",
           "calcular_dri", "metas_do_perfil", "CAMINHO_SCHEMA_ENTRADA"]
