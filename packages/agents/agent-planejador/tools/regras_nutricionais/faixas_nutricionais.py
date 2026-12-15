import math
from numbers import Real

from .restricoes_alimentares import EntradaInvalida

FAIXAS_PADRAO = {"carboidrato": (0.45, 0.65), "gordura": (0.20, 0.30)}
LIMITES_FAIXAS = {"carboidrato": (0.45, 0.65), "gordura": (0.20, 0.35)}
MACROS_DAS_FICHAS = {"carboidrato_pct": "carboidrato", "gordura_pct": "gordura"}


def faixas_do_plano(faixas_pct=None):
    faixas = dict(FAIXAS_PADRAO)
    for macro, faixa in (faixas_pct or {}).items():
        if macro not in LIMITES_FAIXAS:
            raise ValueError(f"faixa de macronutriente desconhecida: {macro}")
        if not isinstance(faixa, (list, tuple)) or len(faixa) != 2:
            raise ValueError("faixa deve ser [mínimo, máximo]")
        if any(isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v) for v in faixa):
            raise ValueError("faixa deve conter números finitos")
        minimo, maximo = map(float, faixa)
        limite_minimo, limite_maximo = LIMITES_FAIXAS[macro]
        if not limite_minimo - 1e-9 <= minimo < maximo <= limite_maximo + 1e-9:
            raise ValueError(f"faixa de {macro} fora da AMDR ou com mínimo maior ou igual ao máximo")
        faixas[macro] = (minimo, maximo)
    if faixas["carboidrato"][0] + faixas["gordura"][0] + 0.15 > 1 + 1e-9:
        raise ValueError("faixas incompatíveis com a meta de proteína")
    return faixas


def alvos_do_plano(faixas):
    carboidrato = min(max(0.60, faixas["carboidrato"][0]), faixas["carboidrato"][1])
    gordura = min(max(0.25, faixas["gordura"][0]), faixas["gordura"][1])
    carboidrato = max(faixas["carboidrato"][0], min(carboidrato, 1 - gordura - 0.15))
    gordura = max(faixas["gordura"][0], min(gordura, 1 - carboidrato - 0.15))
    return carboidrato, gordura


def intersecao_faixas(faixas_macro):
    faixas, fichas = {}, []
    for ficha in faixas_macro or ():
        if not isinstance(ficha, dict):
            raise EntradaInvalida("cada item de faixas_macro precisa ser um objeto")
        if not isinstance(ficha.get("revisado_por"), str) or not ficha["revisado_por"].strip():
            raise EntradaInvalida("faixas_macro: só fichas revisadas podem mudar as metas")
        if not set(MACROS_DAS_FICHAS) & set(ficha):
            raise EntradaInvalida("faixas_macro precisa de carboidrato_pct e/ou gordura_pct")
        for campo, macro in MACROS_DAS_FICHAS.items():
            if campo not in ficha:
                continue
            faixa = ficha[campo]
            if not isinstance(faixa, (list, tuple)) or len(faixa) != 2 or any(
                isinstance(v, bool) or not isinstance(v, Real) or not math.isfinite(v) for v in faixa
            ):
                raise EntradaInvalida(f"faixas_macro: {campo} deve ser [mínimo, máximo] com números finitos")
            minimo, maximo = (float(v) / 100 for v in faixa)
            try:
                faixas_do_plano({macro: (minimo, maximo)})
            except ValueError as erro:
                raise EntradaInvalida(f"faixas_macro: {erro}") from erro
            atual = faixas.get(macro, (minimo, maximo))
            intersecao = (max(minimo, atual[0]), min(maximo, atual[1]))
            if intersecao[0] >= intersecao[1]:
                raise EntradaInvalida(f"faixas_macro: fichas incompatíveis para {macro}")
            faixas[macro] = intersecao
        fichas.append({campo: str(ficha[campo]) for campo in ("motivo", "fonte", "revisado_por") if ficha.get(campo)})
    try:
        faixas_do_plano(faixas)
    except ValueError as erro:
        raise EntradaInvalida(f"faixas_macro: {erro}") from erro
    return faixas, fichas
