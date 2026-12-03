"""Planejador alimentar: agente determinístico, sem LLM."""
from pathlib import Path

from .agent import Planejador, metas_do_perfil
from .executor import ExecutorPlanejador
from .tools.regras_nutricionais.metas_dri import ForaDoEscopo, calcular_dri
from .tools.regras_nutricionais.restricoes_alimentares import EntradaInvalida

CAMINHO_SCHEMA_ENTRADA = Path(__file__).parent / "data" / "entrada_planejador.schema.json"

__all__ = ["Planejador", "ExecutorPlanejador", "EntradaInvalida", "ForaDoEscopo",
           "calcular_dri", "metas_do_perfil", "CAMINHO_SCHEMA_ENTRADA"]
