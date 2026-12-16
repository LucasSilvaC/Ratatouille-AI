"""Geração de cardápio: montagem de combinações, avaliação e seleção de variedade."""
from .avaliador_opcoes import AvaliadorIngredientes
from .montador_combinacoes import MontadorIngredientes
from .seletor_variedade import selecionar_opcoes_variadas

__all__ = ["AvaliadorIngredientes", "MontadorIngredientes", "selecionar_opcoes_variadas"]
