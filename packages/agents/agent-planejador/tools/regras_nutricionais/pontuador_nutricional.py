"""Cálculo determinístico da pontuação de bem-estar nutricional das combinações."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np

from .validador_seguranca import eh_frito

PESOS_BEM_ESTAR = {
    "energia": 0.15,
    "carboidrato": 0.15,
    "proteina": 0.10,
    "fibra": 0.15,
    "micronutrientes": 0.15,
    "sodio": 0.10,
    "gordura": 0.10,
    "qualidade": 0.10,
}
MAPA_NUTRISCORE = {"A": 1.0, "B": 0.75, "C": 0.5, "D": 0.25, "E": 0.0}
NUTRISCORE_PADRAO = 0.5
PENALIDADE_ULTRAPROCESSADO = 0.25
DESCONTO_FRITURA = 0.2


class CalculadoraBemEstar:
    """Calcula a nota de bem-estar (0 a 1) de combinações em relação às metas da refeição."""

    def __init__(self, pesos: Mapping[str, float] | None = None) -> None:
        self.pesos = dict(pesos or PESOS_BEM_ESTAR)

    @staticmethod
    def calcular_qualidade(
        nutri_scores: Sequence[str],
        classificacoes_nova: Sequence[int | float],
        itens: Sequence[Mapping],
    ) -> float:
        """Avalia qualidade dos itens via Nutri-Score, grau NOVA e presença de frituras."""
        notas_itens = [
            MAPA_NUTRISCORE.get(str(nutri_score), NUTRISCORE_PADRAO)
            - PENALIDADE_ULTRAPROCESSADO * (int(nova) == 4)
            for nutri_score, nova in zip(nutri_scores, classificacoes_nova)
        ]
        quantidade_fritos = sum(eh_frito(item["alimento"]) for item in itens)
        return float(np.clip(np.mean(notas_itens) - DESCONTO_FRITURA * quantidade_fritos, 0, 1))

    def calcular_pontuacao_lote(
        self,
        energias_kcal: np.ndarray,
        proteinas_g: np.ndarray,
        fibras_g: np.ndarray,
        sodios_mg: np.ndarray,
        lipidios_g: np.ndarray,
        nutriscores: Sequence[Sequence[str]],
        classificacoes_nova: Sequence[Sequence[int | float]],
        itens_por_combinacao: Sequence[Sequence[Mapping]],
        metas: Mapping[str, float],
        carboidratos_g: np.ndarray | None = None,
        micronutrientes: Mapping[str, np.ndarray] | None = None,
    ) -> np.ndarray:
        """Retorna vetor de notas de bem-estar arredondadas para 4 casas decimais."""
        meta_energia = max(float(metas["energia_kcal"]), 1e-6)
        meta_proteina = max(float(metas.get("proteina_g_min", metas["proteina_g"])), 1e-6)
        meta_carboidrato = max(float(metas.get("carboidrato_g", 0.60 * meta_energia / 4)), 1e-6)
        meta_fibra = max(float(metas["fibra_g"]), 1e-6)
        limite_sodio = max(float(metas["sodio_mg_max"]), 1e-6)
        limite_gordura = max(float(metas.get("gordura_g_max", 0.30 * meta_energia / 9)), 1e-6)
        minimo_gordura = max(float(metas.get("gordura_g_min", 0.20 * meta_energia / 9)), 1e-6)

        nota_energia = 1.0 - np.minimum(np.abs(energias_kcal / meta_energia - 1.0), 1.0)
        nota_carboidrato = (
            1.0 - np.minimum(np.abs(carboidratos_g / meta_carboidrato - 1.0), 1.0)
            if carboidratos_g is not None else np.ones(len(energias_kcal))
        )
        notas_micros = [
            np.minimum(valores / metas[nutriente], 1.0)
            for nutriente, valores in (micronutrientes or {}).items() if metas.get(nutriente)
        ]
        nota_micronutrientes = np.mean(notas_micros, axis=0) if notas_micros else np.ones(len(energias_kcal))
        nota_proteina = np.minimum(proteinas_g / meta_proteina, 1.0)
        nota_fibra = np.minimum(fibras_g / meta_fibra, 1.0)
        nota_sodio = np.where(
            sodios_mg <= limite_sodio,
            1.0,
            np.maximum(0.0, 1.0 - (sodios_mg - limite_sodio) / limite_sodio),
        )
        nota_gordura = np.where(
            lipidios_g > limite_gordura,
            np.maximum(0.0, 1.0 - (lipidios_g - limite_gordura) / limite_gordura),
            np.where(lipidios_g < minimo_gordura,
                     np.maximum(0.0, lipidios_g / minimo_gordura), 1.0),
        )
        nota_qualidade = np.array(
            [
                self.calcular_qualidade(ns, nova, itens)
                for ns, nova, itens in zip(nutriscores, classificacoes_nova, itens_por_combinacao)
            ]
        )

        pesos = self.pesos
        pontuacao_total = (
            pesos["energia"] * nota_energia
            + pesos["carboidrato"] * nota_carboidrato
            + pesos["proteina"] * nota_proteina
            + pesos["fibra"] * nota_fibra
            + pesos["micronutrientes"] * nota_micronutrientes
            + pesos["sodio"] * nota_sodio
            + pesos["gordura"] * nota_gordura
            + pesos["qualidade"] * nota_qualidade
        )
        return np.round(pontuacao_total, 4)
