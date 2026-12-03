"""Compatibilidade: implementacao canonica em packages/agents."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("ratatouille_agents.agents.planejador.tools.regras_nutricionais.classificador_alimentos")
