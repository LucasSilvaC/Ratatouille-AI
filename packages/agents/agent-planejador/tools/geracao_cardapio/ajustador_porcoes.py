"""Solver matemático para ajuste de porções às metas DRI e verificação de faixas nutricionais."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np

from ..regras_nutricionais.classificador_alimentos import GRUPOS_FLV
from ..regras_nutricionais.validador_seguranca import SODIO_VETO
from ..regras_nutricionais.metas_dri import FAIXA_GORDURA

FATOR_MIN, FATOR_MAX = 0.5, 1.75
KCAL_REFERENCIA = 2000
ESCALA_MIN, ESCALA_MAX = 0.6, 1.6
FRACAO_POF = {"cafe_da_manha": 0.20, "almoco": 0.35, "lanche": 0.15, "jantar": 0.30}
FAIXAS_MACRO = {
    "proteina_g": (0.10, 0.35, 4),
    "carboidrato_total_g": (0.45, 0.65, 4),
    "lipidios_g": (*FAIXA_GORDURA, 9),
}
FLV_DIA_G = 400
TOLERANCIA = 0.02
ENERGIA_TOLERANCIA = 0.05
PESO_PORCAO = 0.1
MIN_COMBINACOES = 20


def faixas_macro(metas):
    if not metas.get("faixas_do_guardiao"):
        return dict(FAIXAS_MACRO)
    campos = {"proteina_g": ("proteina", 4), "carboidrato_total_g": ("carboidrato", 4),
              "lipidios_g": ("gordura", 9)}
    return {
        nutriente: (*[float(v) / 100 for v in metas["faixas_pct"][macro]], kcal)
        for nutriente, (macro, kcal) in campos.items()
    }


def motivo_faixas_obrigatorias(linha, metas):
    if not metas.get("faixas_do_guardiao"):
        return None
    energia = float(linha["energia_kcal"])
    if not np.isfinite(energia) or energia <= 0:
        return "energia inválida para verificar faixas obrigatórias"
    rotulos = {"proteina_g": "proteína", "carboidrato_total_g": "carboidrato", "lipidios_g": "gordura"}
    for nutriente, (minimo, maximo, kcal) in faixas_macro(metas).items():
        fracao = kcal * float(linha[nutriente]) / energia
        if not np.isfinite(fracao) or not minimo - 1e-9 <= fracao <= maximo + 1e-9:
            return f"{rotulos[nutriente]} fora da faixa obrigatória ({100 * minimo:g}–{100 * maximo:g}%)"
    return None


def obter_proteina_minima(metas: Mapping[str, float]) -> float:
    """Mínimo de proteína da refeição pela DRI (usa a meta se proteina_g_min não existir)."""
    return float(metas.get("proteina_g_min", metas["proteina_g"]))


def calcular_intervalo_carboidrato(
    grupos: Sequence[str],
    porcoes_g: np.ndarray,
    nutrientes_por_100g: Mapping[str, np.ndarray],
    metas: Mapping[str, float],
    aplicar_faixas_macros: bool = True,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Calcula intervalo de f_c e alvo que equilibra carboidrato na meta e porções típicas."""
    idx_proteina = grupos.index("proteina")
    idx_carboidrato = grupos.index("carboidrato")
    indices_fixos = [idx for idx in range(len(grupos)) if idx not in (idx_proteina, idx_carboidrato)]

    eps = 1e-6
    meta_energia = float(metas["energia_kcal"])
    energia_itens = nutrientes_por_100g["energia_kcal"] * porcoes_g
    energia_proteina = np.maximum(energia_itens[:, idx_proteina], eps)
    energia_carboidrato = np.maximum(energia_itens[:, idx_carboidrato], eps)
    energia_restante = meta_energia - energia_itens[:, indices_fixos].sum(1)

    qtd_combinacoes = len(energia_restante)
    limite_inf = np.full(qtd_combinacoes, FATOR_MIN)
    limite_sup = np.full(qtd_combinacoes, FATOR_MAX)
    limite_inf = np.maximum(limite_inf, (energia_restante - FATOR_MAX * energia_proteina) / energia_carboidrato)
    limite_sup = np.minimum(limite_sup, (energia_restante - FATOR_MIN * energia_proteina) / energia_carboidrato)

    min_proteina = obter_proteina_minima(metas)
    faixas: dict[str, tuple[float, float]] = {"proteina_g": (min_proteina, np.inf)}
    if "sodio_mg_max" in metas:
        faixas["sodio_mg"] = (-np.inf, SODIO_VETO * float(metas["sodio_mg_max"]))
    if aplicar_faixas_macros or metas.get("faixas_do_guardiao"):
        faixas.update(
            {
                nutriente: (frac_min * meta_energia / kcal_por_g, frac_max * meta_energia / kcal_por_g)
                for nutriente, (frac_min, frac_max, kcal_por_g) in faixas_macro(metas).items()
            }
        )
        faixas["proteina_g"] = (max(min_proteina, faixas["proteina_g"][0]), faixas["proteina_g"][1])

    for nutriente, (min_nutriente, max_nutriente) in faixas.items():
        valores = nutrientes_por_100g[nutriente] * porcoes_g
        termo_constante = valores[:, indices_fixos].sum(1) + valores[:, idx_proteina] * energia_restante / energia_proteina
        coef_carboidrato = valores[:, idx_carboidrato] - valores[:, idx_proteina] * energia_carboidrato / energia_proteina
        with np.errstate(divide="ignore", invalid="ignore"):
            coef_seguro = np.where(coef_carboidrato == 0, 1.0, coef_carboidrato)
            inf_local = np.where(
                coef_carboidrato > 0,
                (min_nutriente - termo_constante) / coef_seguro,
                np.where(coef_carboidrato < 0, (max_nutriente - termo_constante) / coef_seguro, -np.inf),
            )
            sup_local = np.where(
                coef_carboidrato > 0,
                (max_nutriente - termo_constante) / coef_seguro,
                np.where(coef_carboidrato < 0, (min_nutriente - termo_constante) / coef_seguro, np.inf),
            )
        inviavel_constante = (coef_carboidrato == 0) & (
            (termo_constante < min_nutriente) | (termo_constante > max_nutriente)
        )
        limite_inf = np.maximum(limite_inf, inf_local)
        limite_sup = np.minimum(limite_sup, sup_local)
        limite_sup = np.where(inviavel_constante, -np.inf, limite_sup)

    alvo_carboidrato = (energia_restante - energia_proteina) / energia_carboidrato
    if metas.get("carboidrato_g"):
        meta_carboidrato = float(metas["carboidrato_g"])
        carboidratos_itens = nutrientes_por_100g["carboidrato_total_g"] * porcoes_g
        termo_constante = (
            carboidratos_itens[:, indices_fixos].sum(1)
            + carboidratos_itens[:, idx_proteina] * energia_restante / energia_proteina
        )
        coef_carboidrato = (
            carboidratos_itens[:, idx_carboidrato]
            - carboidratos_itens[:, idx_proteina] * energia_carboidrato / energia_proteina
        )
        proteina_constante = energia_restante / energia_proteina
        proteina_coeficiente = -energia_carboidrato / energia_proteina
        # Mínimo da função quadrática: desvio relativo do carboidrato + desvios das duas porções.
        alvo_carboidrato = (
            coef_carboidrato * (meta_carboidrato - termo_constante) / meta_carboidrato**2
            + PESO_PORCAO * (1 - proteina_coeficiente * (proteina_constante - 1))
        ) / (coef_carboidrato**2 / meta_carboidrato**2 + PESO_PORCAO * (1 + proteina_coeficiente**2))
    return limite_inf, limite_sup, alvo_carboidrato


def verificar_faixas_nutricionais(
    totais: Mapping[str, np.ndarray],
    gramas_flv: np.ndarray | None,
    metas: Mapping[str, float],
    aplicar_faixas_macros: bool = True,
) -> np.ndarray:
    """Verifica quais combinações arredondadas respeitam proteína, macros, FLV e sódio."""
    energia_total = np.maximum(totais["energia_kcal"], 1e-6)
    aprovadas = np.abs(energia_total / metas["energia_kcal"] - 1) <= ENERGIA_TOLERANCIA
    aprovadas &= totais["proteina_g"] >= (1.0 - TOLERANCIA) * obter_proteina_minima(metas)

    if aplicar_faixas_macros or metas.get("faixas_do_guardiao"):
        tolerancia = 1e-9 if metas.get("faixas_do_guardiao") else TOLERANCIA
        for nutriente, (frac_min, frac_max, kcal_por_g) in faixas_macro(metas).items():
            fracao = kcal_por_g * totais[nutriente] / energia_total
            aprovadas &= (fracao >= frac_min - tolerancia) & (fracao <= frac_max + tolerancia)

    if gramas_flv is not None:
        minimo_flv = FLV_DIA_G * float(metas.get("fracao", 0.3))
        aprovadas &= gramas_flv >= (1.0 - TOLERANCIA) * minimo_flv - 5.0

    if "sodio_mg_max" in metas:
        aprovadas &= totais["sodio_mg"] <= SODIO_VETO * float(metas["sodio_mg_max"])
    return aprovadas


def ajustar_porcoes_lote(
    grupos: Sequence[str],
    porcoes_base_g: np.ndarray,
    nutrientes_por_100g: Mapping[str, np.ndarray],
    metas: Mapping[str, float],
) -> tuple[np.ndarray, np.ndarray, int, dict[str, int]]:
    """Ajusta as gramas (múltiplos de 5 g) para bater energia e restrições, com relaxamento em 3 níveis."""
    n_total = len(porcoes_base_g)
    porcoes = porcoes_base_g.copy()

    indices_flv = [idx for idx, grupo in enumerate(grupos) if grupo in GRUPOS_FLV]
    fator_flv = np.ones(n_total)
    if indices_flv:
        gramas_flv_atuais = porcoes[:, indices_flv].sum(1)
        minimo_flv = FLV_DIA_G * float(metas.get("fracao", 0.3))
        fator_flv = np.maximum(1.0, minimo_flv / np.maximum(gramas_flv_atuais, 1e-6))
        porcoes[:, indices_flv] *= np.minimum(fator_flv, FATOR_MAX)[:, None]
    flv_viavel = fator_flv <= FATOR_MAX + 1e-9

    nivel_restricoes = 0
    for nivel_restricoes, aplicar_macros in ((1, True), (2, False)):
        limite_inf, limite_sup, alvo_fc = calcular_intervalo_carboidrato(
            grupos, porcoes, nutrientes_por_100g, metas, aplicar_faixas_macros=aplicar_macros
        )
        viavel = flv_viavel & (limite_inf <= limite_sup)
        if metas.get("faixas_do_guardiao") or viavel.sum() >= min(MIN_COMBINACOES, n_total):
            break
    else:
        nivel_restricoes = 3
        limite_inf = np.full(n_total, FATOR_MIN)
        limite_sup = np.full(n_total, FATOR_MAX)
        viavel = np.ones(n_total, dtype=bool)

    idx_proteina = grupos.index("proteina")
    idx_carboidrato = grupos.index("carboidrato")
    indices_fixos = [idx for idx in range(len(grupos)) if idx not in (idx_proteina, idx_carboidrato)]

    fator_carboidrato = np.clip(alvo_fc, limite_inf, limite_sup)
    energia_itens = nutrientes_por_100g["energia_kcal"] * porcoes
    energia_restante = float(metas["energia_kcal"]) - energia_itens[:, indices_fixos].sum(1)
    fator_proteina = (
        energia_restante - fator_carboidrato * energia_itens[:, idx_carboidrato]
    ) / np.maximum(energia_itens[:, idx_proteina], 1e-6)
    if nivel_restricoes == 3:
        fator_proteina = np.clip(fator_proteina, FATOR_MIN, FATOR_MAX)

    fatores = np.ones_like(porcoes)
    fatores[:, idx_proteina] = fator_proteina
    fatores[:, idx_carboidrato] = fator_carboidrato
    gramas_ajustadas = np.maximum(np.round(porcoes * fatores / 5.0) * 5.0, 5.0)

    descartadas = {
        "frutas_e_legumes": int((~flv_viavel).sum()) if nivel_restricoes < 3 else 0,
        "faixas": int((flv_viavel & ~(limite_inf <= limite_sup)).sum()) if nivel_restricoes < 3 else 0,
    }
    return gramas_ajustadas, viavel, nivel_restricoes, descartadas
