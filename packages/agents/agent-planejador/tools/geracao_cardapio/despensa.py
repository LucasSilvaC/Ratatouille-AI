"""Carregamento e amostragem da despensa por região, refeição e camada (núcleo/diversidade)."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ..regras_nutricionais.classificador_alimentos import classificar_subtipo, faz_papel_no_grupo, normalizar_texto
from ..regras_nutricionais.restricoes_alimentares import tipos_do_alimento

ARQ_DESPENSA = Path(__file__).resolve().parents[2] / "data" / "despensa.csv"
TOP_POR_GRUPO = {"leguminosa": 3}
POPULARES_POR_GRUPO = {"leguminosa": 2}
REFEICAO_NA_DESPENSA = {"lanche_da_manha": "lanche", "lanche_da_tarde": "lanche"}
DIVERSIDADE_MAX = {"proteina": 1, "leguminosa": 1}
FATIA_MINIMA_SUBTIPO = 0.05
GRUPOS_COM_FATIA_MINIMA = ("carboidrato",)
REFEICOES_PRINCIPAIS = ("almoco", "jantar")
SO_NAS_REFEICOES_PRINCIPAIS = {"carboidrato": ("arroz", "massa")}


def refeicao_na_despensa(refeicao: str) -> str:
    """Os dois lanches do plano usam a única categoria de lanche registrada na POF."""
    return REFEICAO_NA_DESPENSA.get(refeicao, refeicao)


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
    tabela = tabela.copy()
    for nutriente in ("ferro_mg", "vit_b12_mcg"):
        if nutriente not in tabela:
            tabela[nutriente] = 0.0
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
    refeicao = refeicao_na_despensa(refeicao)
    qtd_populares = POPULARES_POR_GRUPO.get(grupo, total_itens // 2)

    candidatos_nucleo = tabela_nucleo[
        (tabela_nucleo.refeicao == refeicao) & (tabela_nucleo.grupo == grupo)
    ]
    filtrados = _filtrar_papel(candidatos_nucleo, grupo)
    filtrados = _so_tipos_comuns(filtrados, grupo)
    if refeicao not in REFEICOES_PRINCIPAIS:
        filtrados = filtrados[~filtrados.subtipo.isin(SO_NAS_REFEICOES_PRINCIPAIS.get(grupo, ()))]
    if not filtrados.empty:
        candidatos_nucleo = filtrados
    if vetar_item is not None:
        permitidos = candidatos_nucleo[[not vetar_item(linha) for _, linha in candidatos_nucleo.iterrows()]]
        if permitidos.empty:
            return candidatos_nucleo.head(total_itens).assign(novidade=False).reset_index(drop=True)
        candidatos_nucleo = permitidos

    if grupo == "proteina":
        primeiros = candidatos_nucleo.drop_duplicates("subtipo")
        candidatos_nucleo = pd.concat([primeiros, candidatos_nucleo.drop(primeiros.index)])

    if rng is None:
        return candidatos_nucleo.head(total_itens).assign(novidade=False).reset_index(drop=True)

    itens_populares = candidatos_nucleo.head(qtd_populares)
    limite_diversidade = DIVERSIDADE_MAX.get(grupo, 0)
    candidatos_diversidade = tabela_diversidade.iloc[:0]
    if limite_diversidade:
        candidatos_diversidade = tabela_diversidade[
            (tabela_diversidade.refeicao == refeicao) & (tabela_diversidade.grupo == grupo)
            & ~tabela_diversidade.codigo.isin(candidatos_nucleo.codigo)
        ]
        candidatos_diversidade = _filtrar_papel(candidatos_diversidade, grupo)
        if grupo == "leguminosa" and not candidatos_diversidade.empty:
            candidatos_diversidade = candidatos_diversidade[
                [not ({"carne", "ave", "peixe"} & tipos_do_alimento(normalizar_texto(nome)))
                 for nome in candidatos_diversidade.descricao]
            ]
    if vetar_item is not None and len(candidatos_diversidade):
        candidatos_diversidade = candidatos_diversidade[
            [not vetar_item(linha) for _, linha in candidatos_diversidade.iterrows()]
        ]

    qtd_sortear = total_itens - qtd_populares
    da_diversidade = _sortear_por_subtipo(candidatos_diversidade, min(limite_diversidade, qtd_sortear), rng)
    da_cauda = _sortear_por_subtipo(candidatos_nucleo.iloc[qtd_populares:], qtd_sortear - len(da_diversidade), rng)
    if len(da_diversidade) + len(da_cauda) < qtd_sortear and not candidatos_diversidade.empty:
        restantes = candidatos_diversidade[~candidatos_diversidade.codigo.isin(da_diversidade.codigo)]
        complemento = _sortear_por_subtipo(restantes, qtd_sortear - len(da_diversidade) - len(da_cauda), rng)
        da_diversidade = pd.concat([da_diversidade, complemento])
    resultado = pd.concat([
        itens_populares.assign(novidade=False),
        da_cauda.assign(novidade=True),
        da_diversidade.assign(novidade=True),
    ])
    return resultado.drop_duplicates("codigo").reset_index(drop=True)


def _filtrar_papel(tabela: pd.DataFrame, grupo: str) -> pd.DataFrame:
    if tabela.empty:
        return tabela
    return tabela[tabela.descricao.map(lambda descricao: faz_papel_no_grupo(descricao, grupo)).astype(bool)]


def _so_tipos_comuns(tabela: pd.DataFrame, grupo: str) -> pd.DataFrame:
    if grupo not in GRUPOS_COM_FATIA_MINIMA or tabela.empty or "vezes" not in tabela:
        return tabela
    fatia = tabela.groupby("subtipo").vezes.transform("sum") / max(float(tabela.vezes.sum()), 1.0)
    return tabela[fatia >= FATIA_MINIMA_SUBTIPO]


def _sortear_por_subtipo(tabela: pd.DataFrame, quantidade: int, rng: np.random.Generator) -> pd.DataFrame:
    """Sorteia um alimento por subtipo a cada rodada, sem repetir códigos."""
    tabela = tabela.drop_duplicates("codigo").reset_index(drop=True)
    disponiveis = np.ones(len(tabela), dtype=bool)
    indices_sorteados: list[int] = []
    fila_subtipos: list[str] = []

    while len(indices_sorteados) < quantidade and disponiveis.any():
        if not fila_subtipos:
            fila_subtipos = list(rng.permutation(sorted(tabela.subtipo[disponiveis].unique())))
        subtipo_atual = fila_subtipos.pop()
        indices_subtipo = np.flatnonzero(disponiveis & (tabela.subtipo == subtipo_atual).to_numpy())
        if not len(indices_subtipo):
            continue
        indice_escolhido = int(indices_subtipo[rng.integers(len(indices_subtipo))])
        indices_sorteados.append(indice_escolhido)
        disponiveis[indice_escolhido] = False

    return tabela.iloc[indices_sorteados]
