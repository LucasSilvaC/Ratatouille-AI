"""Recomendação alimentar do RatatouilleAI: planejador do dia por ingredientes (Montador + Avaliador)."""
from .avaliador import AvaliadorIngredientes
from .dri import ForaDoEscopo, calcular_dri
from .montador import MontadorIngredientes, SemOpcoesSeguras
from .planejador import Planejador
from .restricoes import RESTRICAO, TIPOS, EntradaInvalida, validar_entrada

__all__ = ["AvaliadorIngredientes", "EntradaInvalida", "ForaDoEscopo", "MontadorIngredientes", "Planejador",
           "RESTRICAO", "SemOpcoesSeguras", "TIPOS", "calcular_dri", "validar_entrada"]
