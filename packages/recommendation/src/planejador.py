"""Compatibilidade com o import legado src.planejador."""
import importlib
import sys

sys.modules[__name__] = importlib.import_module("ratatouille_agents.agents.planejador.agent")
