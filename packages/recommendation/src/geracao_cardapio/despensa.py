"""Carregamento e amostragem da despensa por região, refeição e camada (núcleo/diversidade)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ..regras_nutricionais.classificador_alimentos import classificar_subtipo

ARQ_DESPENSA = Path(__file__).resolve().parent.parent / "dados" / "despensa.csv"
TOP_POR_GRUPO = {"leguminosa": 3}
POPULARES_POR_GRUPO = {"leguminosa": 2}


def carregar_camadas_despensa(
    despensa: pd.DataFrame | None = None,
    regiao: str = "Brasil",
    arquivo_despensa: Path = ARQ_DESPENSA,
) -> tuple[pd.DataFrame, pd.DataFrame, str]:
    """Carrega a despensa, resolve a região e separa as camadas núcleo e diversidade."""
    tabela = (
        despensa
        if despensa is not None
        else pd.read_csv(arquivo_despensa, dtype={"nutriscore": str, "id_base": str}).fillna(
            {"nutriscore": "", "id_base": ""}
        )
    )
    regiao_resolvida = regiao if regiao in set(tabela.regiao) else "Brasil"
    camada = tabela.camada if "camada" in tabela else pd.Series("nucleo", index=tabela.index)

    tabela_nucleo = tabela[(camada == "nucleo") & (tabela.regiao == regiao_resolvida)].sort_values("rank").copy()

    tabela_diversidade = tabela[camada == "diversidade"]
    if tabela_diversidade.empty and "camada" not in tabela and arquivo_despensa.exists():
        tabela_local = pd.read_csv(arquivo_despensa, dtype={"nutriscore": str, "id_base": str}).fillna(
            {"nutriscore": "", "id_base": ""}
        )
        tabela_diversidade = (
            tabela_local[tabela_local.camada == "diversidade"]
            if "camada" in tabela_local
            else tabela_local.iloc[:0]
        )

    colunas_comuns = [col for col in tabela_nucleo.columns if col in tabela_diversidade.columns]
    tabela_diversidade = tabela_diversidade[colunas_comuns].copy()

    for tabela_camada in (tabela_nucleo, tabela_diversidade):
        tabela_camada["subtipo"] = [
            classificar_subtipo(grupo, descricao)
            for grupo, descricao in zip(tabela_camada.grupo, tabela_camada.descricao)
        ]

    return tabela_nucleo, tabela_diversidade, regiao_resolvida


def selecionar_itens_grupo(
    tabela_nucleo: pd.DataFrame,
    tabela_diversidade: pd.DataFrame,
    refeicao: str,
    grupo: str,
    top_por_grupo: int = 8,
    vetar_item=None,
    rng: np.random.Generator | None = None,
) -> pd.DataFrame:
    """Seleciona os itens de um grupo para a refeição, combinando populares e sorteio por subtipo."""
    total_itens = TOP_POR_GRUPO.get(grupo, top_por_grupo)
    qtd_populares = POPULARES_POR_GRUPO.get(grupo, total_itens // 2)

    candidatos_nucleo = tabela_nucleo[
        (tabela_nucleo.refeicao == refeicao) & (tabela_nucleo.grupo == grupo)
    ]
    if vetar_item is not None:
        permitidos = candidatos_nucleo[[not vetar_item(linha) for _, linha in candidatos_nucleo.iterrows()]]
        if permitidos.empty:
            return candidatos_nucleo.head(total_itens).assign(novidade=False).reset_index(drop=True)
        candidatos_nucleo = permitidos

    if rng is None:
        return candidatos_nucleo.head(total_itens).assign(novidade=False).reset_index(drop=True)

    itens_populares = candidatos_nucleo.head(qtd_populares)
    candidatos_diversidade = tabela_diversidade[
        (tabela_diversidade.refeicao == refeicao) & (tabela_diversidade.grupo == grupo)
    ]
    if vetar_item is not None and len(candidatos_diversidade):
        candidatos_diversidade = candidatos_diversidade[
            [not vetar_item(linha) for _, linha in candidatos_diversidade.iterrows()]
        ]

    candidatos_sorteio = pd.concat([candidatos_nucleo.iloc[qtd_populares:], candidatos_diversidade]).drop_duplicates(
        "codigo"
    )
    candidatos_sorteio = candidatos_sorteio[~candidatos_sorteio.codigo.isin(itens_populares.codigo)].reset_index(
        drop=True
    )

    disponiveis = np.ones(len(candidatos_sorteio), dtype=bool)
    indices_sorteados: list[int] = []
    fila_subtipos: list[str] = []

    while len(indices_sorteados) < total_itens - qtd_populares and disponiveis.any():
        if not fila_subtipos:
            fila_subtipos = list(rng.permutation(sorted(candidatos_sorteio.subtipo[disponiveis].unique())))
        subtipo_atual = fila_subtipos.pop()
        indices_subtipo = np.flatnonzero(disponiveis & (candidatos_sorteio.subtipo == subtipo_atual).to_numpy())
        if not len(indices_subtipo):
            continue
        indice_escolhido = int(indices_subtipo[rng.integers(len(indices_subtipo))])
        indices_sorteados.append(indice_escolhido)
        disponiveis[indice_escolhido] = False

    resultado = pd.concat(
        [
            itens_populares.assign(novidade=False),
            candidatos_sorteio.iloc[indices_sorteados].assign(novidade=True),
        ]
    )
    return resultado.reset_index(drop=True)
