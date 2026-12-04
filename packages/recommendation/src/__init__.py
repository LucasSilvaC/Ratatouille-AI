"""Recomendação alimentar do RatatouilleAI: planejador do dia por ingredientes (Montador + Avaliador)."""
from .geracao_cardapio.avaliador_opcoes import AvaliadorIngredientes
from .geracao_cardapio.montador_combinacoes import MontadorIngredientes, SemOpcoesSeguras
from .planejador import Planejador
from .regras_nutricionais.metas_dri import ForaDoEscopo, calcular_dri
from .regras_nutricionais.restricoes_alimentares import RESTRICAO, TIPOS, EntradaInvalida, validar_entrada

__all__ = ["AvaliadorIngredientes", "EntradaInvalida", "ForaDoEscopo", "MontadorIngredientes", "Planejador",
           "RESTRICAO", "SemOpcoesSeguras", "TIPOS", "calcular_dri", "validar_entrada"]
