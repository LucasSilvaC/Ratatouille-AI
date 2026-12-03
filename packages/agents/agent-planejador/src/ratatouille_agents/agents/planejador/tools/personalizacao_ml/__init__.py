"""Modelos locais de personalização e similaridade (sem LLM)."""
from .preferencias_linucb import BanditLinUCB, extrair_matriz_caracteristicas, nomes_caracteristicas_refeicao
from .substituicao_som import Substituidor

__all__ = [
    "BanditLinUCB",
    "Substituidor",
    "extrair_matriz_caracteristicas",
    "nomes_caracteristicas_refeicao",
]
