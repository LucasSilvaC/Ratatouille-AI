"""Regras nutricionais determinísticas (metas DRI, restrições, segurança e bem-estar)."""
from .metas_dri import ForaDoEscopo, REPARTICAO, calcular_dri
from .pontuador_nutricional import CalculadoraBemEstar, PESOS_BEM_ESTAR
from .restricoes_alimentares import RESTRICAO, TIPOS, EntradaInvalida, validar_entrada
from .validador_seguranca import GuardiaoRestricoes, eh_frito

__all__ = [
    "CalculadoraBemEstar",
    "EntradaInvalida",
    "ForaDoEscopo",
    "GuardiaoRestricoes",
    "PESOS_BEM_ESTAR",
    "REPARTICAO",
    "RESTRICAO",
    "TIPOS",
    "calcular_dri",
    "eh_frito",
    "validar_entrada",
]
