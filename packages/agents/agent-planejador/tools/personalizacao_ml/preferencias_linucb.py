"""Extração de características e bandit contextual LinUCB para personalização por refeição."""
from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd

from ..geracao_cardapio.montador_combinacoes import GRUPOS_REFEICAO, SUBTIPOS
from ..regras_nutricionais.validador_seguranca import eh_frito


def nomes_caracteristicas_refeicao(refeicao: str) -> list[str]:
    """Retorna os nomes ordenados das features usadas pelo bandit em uma refeição."""
    nomes: list[str] = []
    for grupo in GRUPOS_REFEICAO[refeicao]:
        nomes += [f"{grupo}:{subtipo}" for subtipo, _ in SUBTIPOS[grupo]] + [f"{grupo}:outro"]
    return nomes + ["frito", "energia/meta", "bem_estar", "viés"]


def extrair_matriz_caracteristicas(
    itens_por_combinacao: Sequence[Sequence[Mapping]],
    energias_kcal: np.ndarray,
    pontuacoes_bem_estar: np.ndarray,
    refeicao: str,
    meta_energia_kcal: float,
) -> np.ndarray:
    """Constrói a matriz de características X (n_combinacoes x n_features)."""
    nomes = nomes_caracteristicas_refeicao(refeicao)
    indice_por_nome = {nome: idx for idx, nome in enumerate(nomes)}
    matriz = np.zeros((len(itens_por_combinacao), len(nomes)))

    for linha, itens in enumerate(itens_por_combinacao):
        for item in itens:
            matriz[linha, indice_por_nome[f"{item['grupo']}:{item['subtipo']}"]] = 1.0
        matriz[linha, indice_por_nome["frito"]] = float(
            any(eh_frito(item["alimento"]) for item in itens)
        )

    meta_segura = max(float(meta_energia_kcal), 1e-6)
    matriz[:, indice_por_nome["energia/meta"]] = energias_kcal / meta_segura
    matriz[:, indice_por_nome["bem_estar"]] = pontuacoes_bem_estar
    matriz[:, indice_por_nome["viés"]] = 1.0
    return matriz


class BanditLinUCB:
    """Bandit contextual LinUCB por refeição com persistência de estado por usuário."""

    def __init__(self, fator_exploracao: float = 0.8, peso_bem_estar: float = 1.0) -> None:
        self.fator_exploracao = fator_exploracao
        self.peso_bem_estar = peso_bem_estar
        self.modelos: dict[str, tuple[np.ndarray, np.ndarray]] = {}

    def obter_modelo(self, refeicao: str) -> tuple[np.ndarray, np.ndarray]:
        """Retorna (matriz_A, vetor_b) da refeição, inicializando se ainda não existir."""
        if refeicao not in self.modelos:
            dimensao = len(nomes_caracteristicas_refeicao(refeicao))
            self.modelos[refeicao] = (np.eye(dimensao), np.zeros(dimensao))
        return self.modelos[refeicao]

    def pontuar(
        self,
        matriz_caracteristicas: np.ndarray,
        pontuacoes_bem_estar: np.ndarray,
        refeicao: str,
    ) -> np.ndarray:
        """Calcula θᵀx + α·√(xᵀA⁻¹x) + λ·bem_estar resolvendo sistemas lineares sem inv()."""
        matriz_a, vetor_b = self.obter_modelo(refeicao)
        pesos_theta = np.linalg.solve(matriz_a, vetor_b)
        a_inv_x_transposto = np.linalg.solve(matriz_a, matriz_caracteristicas.T)
        incerteza = np.sqrt(np.maximum(0.0, np.einsum("ij,ji->i", matriz_caracteristicas, a_inv_x_transposto)))
        return (
            matriz_caracteristicas @ pesos_theta
            + self.fator_exploracao * incerteza
            + self.peso_bem_estar * pontuacoes_bem_estar
        )

    def registrar_escolha(
        self,
        refeicao: str,
        vetores_caracteristicas: Sequence[np.ndarray],
        indice_escolhido: int,
    ) -> None:
        """Atualiza A e b dando recompensa 1 à opção escolhida e 0 às demais."""
        vetores = list(vetores_caracteristicas)
        if not (0 <= indice_escolhido < len(vetores)):
            raise ValueError(
                f"indice_escolhido={indice_escolhido} fora do intervalo [0, {len(vetores) - 1}]"
            )
        matriz_a, vetor_b = self.obter_modelo(refeicao)
        matriz_a_atualizada = matriz_a.copy()
        vetor_b_atualizado = vetor_b.copy()
        for indice, vetor_x in enumerate(vetores):
            recompensa = 1.0 if indice == indice_escolhido else 0.0
            matriz_a_atualizada += np.outer(vetor_x, vetor_x)
            vetor_b_atualizado += recompensa * vetor_x
        self.modelos[refeicao] = (matriz_a_atualizada, vetor_b_atualizado)

    def explicar_pesos(self, refeicao: str, top: int = 5) -> tuple[pd.Series, pd.Series]:
        """Retorna os maiores e menores pesos θ aprendidos para a refeição."""
        matriz_a, vetor_b = self.obter_modelo(refeicao)
        pesos_theta = pd.Series(
            np.linalg.solve(matriz_a, vetor_b),
            index=nomes_caracteristicas_refeicao(refeicao),
        ).drop("viés")
        return pesos_theta.sort_values(ascending=False).head(top), pesos_theta.sort_values().head(top)

    def exportar_estado(self) -> dict[str, dict[str, list]]:
        """Serializa matrizes A e vetores b por refeição."""
        return {
            refeicao: {"A": matriz_a.tolist(), "b": vetor_b.tolist()}
            for refeicao, (matriz_a, vetor_b) in self.modelos.items()
        }

    def carregar_estado(self, estado: Mapping | None) -> None:
        """Restaura estado salvo, ignorando refeições desconhecidas ou dimensões incompatíveis."""
        for refeicao, dados_modelo in (estado or {}).items():
            if refeicao not in GRUPOS_REFEICAO:
                continue
            matriz_a = np.array(dados_modelo["A"], dtype=float)
            vetor_b = np.array(dados_modelo["b"], dtype=float)
            dimensao_esperada = len(nomes_caracteristicas_refeicao(refeicao))
            if matriz_a.shape == (dimensao_esperada, dimensao_esperada) and vetor_b.shape == (dimensao_esperada,):
                self.modelos[refeicao] = (matriz_a, vetor_b)
