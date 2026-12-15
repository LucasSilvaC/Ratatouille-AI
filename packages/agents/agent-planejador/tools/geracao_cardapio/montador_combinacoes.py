"""
Montador por ingredientes: orquestra despensa, restrições de combinação, ajuste de porções e saída tabular.

Delegações:
  - `classificador_alimentos.py`: grupos, subtipos, normalização e elegibilidade (`serve_no_prato`).
  - `despensa.py`: carregamento da despensa e seleção/sorteio por camada (`nucleo` / `diversidade`).
  - `ajustador_porcoes.py`: solver linear de gramas e verificação das faixas nutricionais.
"""
from __future__ import annotations

import itertools

import numpy as np
import pandas as pd

from ..regras_nutricionais.classificador_alimentos import (
    GRUPOS_FLV,
    GRUPOS_REFEICAO,
    NOMES_REFEICAO,
    SUBTIPOS,
    classificar_subtipo as subtipo,
    normalizar_texto as sem_acento,
    serve_no_prato,
)
from ..regras_nutricionais.restricoes_alimentares import tipos_do_alimento
from .ajustador_porcoes import (
    ESCALA_MAX,
    ESCALA_MIN,
    FAIXAS_MACRO,
    FATOR_MAX,
    FATOR_MIN,
    FLV_DIA_G,
    FRACAO_POF,
    KCAL_REFERENCIA,
    MIN_COMBINACOES,
    TOLERANCIA,
    ajustar_porcoes_lote,
    calcular_intervalo_carboidrato,
    obter_proteina_minima as proteina_minima,
    verificar_faixas_nutricionais,
    faixas_macro,
    motivo_faixas_obrigatorias,
)
from .despensa import (
    ARQ_DESPENSA,
    POPULARES_POR_GRUPO as POPULARES,
    TOP_POR_GRUPO,
    carregar_camadas_despensa,
    refeicao_na_despensa,
    selecionar_itens_grupo,
)

NUTRIENTES = [
    "energia_kcal", "proteina_g", "carboidrato_total_g", "lipidios_g", "fibra_g", "sodio_mg",
    "ferro_mg", "vit_b12_mcg",
]


class SemOpcoesSeguras(ValueError):
    """Nenhuma combinação respeita as restrições da pessoa nesta refeição."""


class MontadorIngredientes:
    """Combina itens da despensa por refeição e ajusta porções às metas DRI."""

    def __init__(self, despensa: pd.DataFrame | None = None, regiao: str = "Brasil", top_por_grupo: int = 8):
        self.top_por_grupo = top_por_grupo
        self.d, self.diversidade, self.regiao = carregar_camadas_despensa(
            despensa=despensa,
            regiao=regiao,
            arquivo_despensa=ARQ_DESPENSA,
        )
        self.log: list[str] = []

    def _n(self, grupo: str) -> tuple[int, int]:
        """Retorna (itens por grupo, quantidade de itens populares fixos)."""
        total = TOP_POR_GRUPO.get(grupo, self.top_por_grupo)
        return total, POPULARES.get(grupo, total // 2)

    def itens(self, refeicao: str, grupo: str, vetar_item=None, rng=None) -> pd.DataFrame:
        """Seleciona os alimentos do grupo para a refeição (populares + sorteio por subtipo)."""
        return selecionar_itens_grupo(
            tabela_nucleo=self.d,
            tabela_diversidade=self.diversidade,
            refeicao=refeicao,
            grupo=grupo,
            top_por_grupo=self.top_por_grupo,
            vetar_item=vetar_item,
            rng=rng,
        )

    @staticmethod
    def _filtrar_nao_misturar(
        indices: np.ndarray,
        tabelas_grupos: list[pd.DataFrame],
        nao_misturar,
        refeicao: str,
    ) -> tuple[np.ndarray, int]:
        """Remove combinações que juntam pares de tipos proibidos no mesmo prato."""
        if not nao_misturar:
            return indices, 0
        tipos_por_grupo = [
            [tipos_do_alimento(sem_acento(linha["descricao"]), linha) for _, linha in tabela.iterrows()]
            for tabela in tabelas_grupos
        ]
        combina_proibido = np.zeros(len(indices), dtype=bool)
        for tipo_a, tipo_b in nao_misturar:
            presente = {tipo_a: np.zeros(len(indices), dtype=bool), tipo_b: np.zeros(len(indices), dtype=bool)}
            for col_grupo, tipos_grupo in enumerate(tipos_por_grupo):
                for tipo in (tipo_a, tipo_b):
                    presente[tipo] |= np.array([tipo in tipos_item for tipos_item in tipos_grupo], dtype=bool)[
                        indices[:, col_grupo]
                    ]
            combina_proibido |= presente[tipo_a] & presente[tipo_b]

        qtd_descartada = int(combina_proibido.sum())
        indices_filtrados = indices[~combina_proibido]
        if not len(indices_filtrados):
            raise SemOpcoesSeguras(f"nenhuma combinação para {refeicao} sem juntar {list(nao_misturar)}")
        return indices_filtrados, qtd_descartada

    def combinacoes(
        self,
        refeicao: str,
        metas: dict,
        vetar_item=None,
        nao_misturar=(),
        semente=None,
    ) -> pd.DataFrame:
        """Monta todas as combinações viáveis da refeição com gramas ajustadas às metas DRI."""
        grupos = GRUPOS_REFEICAO[refeicao]
        rng = np.random.default_rng(semente) if semente is not None else None
        tabelas_grupos = [self.itens(refeicao, grupo, vetar_item, rng) for grupo in grupos]
        if any(tabela.empty for tabela in tabelas_grupos):
            raise SemOpcoesSeguras(f"nenhum alimento permitido para algum grupo de {refeicao} em {self.regiao}")

        indices = np.array(list(itertools.product(*[range(len(tabela)) for tabela in tabelas_grupos])))
        codigos_matriz = np.column_stack(
            [tabela.codigo.to_numpy()[indices[:, idx_g]] for idx_g, tabela in enumerate(tabelas_grupos)]
        )
        indices = indices[np.array([len(set(linha)) == len(linha) for linha in codigos_matriz])]
        indices, qtd_nao_misturar = self._filtrar_nao_misturar(indices, tabelas_grupos, nao_misturar, refeicao)

        fracao_pof = FRACAO_POF.get(refeicao_na_despensa(refeicao), metas.get("fracao", 0.3))
        escala = float(np.clip(metas["energia_kcal"] / (fracao_pof * KCAL_REFERENCIA), ESCALA_MIN, ESCALA_MAX))
        porcoes_base = escala * np.column_stack(
            [tabela.porcao_g.to_numpy()[indices[:, idx_g]] for idx_g, tabela in enumerate(tabelas_grupos)]
        )
        nutrientes_por_100g = {
            nutriente: np.column_stack(
                [tabela[nutriente].to_numpy()[indices[:, idx_g]] for idx_g, tabela in enumerate(tabelas_grupos)]
            )
            / 100.0
            for nutriente in NUTRIENTES
        }

        qtd_total = len(indices)
        gramas, viavel, nivel_restricoes, descartadas = ajustar_porcoes_lote(
            grupos=grupos,
            porcoes_base_g=porcoes_base,
            nutrientes_por_100g=nutrientes_por_100g,
            metas=metas,
        )
        descartadas["nao_misturar"] = qtd_nao_misturar

        indices = indices[viavel]
        gramas = gramas[viavel]
        nutrientes_por_100g = {nutriente: valores[viavel] for nutriente, valores in nutrientes_por_100g.items()}

        indices_flv = [idx for idx, grupo in enumerate(grupos) if grupo in GRUPOS_FLV]
        passa_arredondamento = np.ones(len(indices), dtype=bool)
        if nivel_restricoes < 3:
            totais_parciais = {nutriente: (nutrientes_por_100g[nutriente] * gramas).sum(1) for nutriente in NUTRIENTES}
            gramas_flv = gramas[:, indices_flv].sum(1) if indices_flv else None
            passa_arredondamento = verificar_faixas_nutricionais(
                totais_parciais, gramas_flv, metas, aplicar_faixas_macros=(nivel_restricoes == 1)
            )
            if not passa_arredondamento.any() and not metas.get("faixas_do_guardiao"):
                passa_arredondamento[:] = True
        descartadas["arredondamento"] = int((~passa_arredondamento).sum())

        indices = indices[passa_arredondamento]
        gramas = gramas[passa_arredondamento]
        nutrientes_por_100g = {
            nutriente: valores[passa_arredondamento] for nutriente, valores in nutrientes_por_100g.items()
        }
        if metas.get("faixas_do_guardiao") and not len(indices):
            faixas = metas["faixas_pct"]
            raise SemOpcoesSeguras(
                "nenhuma combinação respeita as faixas obrigatórias: "
                f"carboidrato {faixas['carboidrato'][0]:g}–{faixas['carboidrato'][1]:g}%, "
                f"gordura {faixas['gordura'][0]:g}–{faixas['gordura'][1]:g}%"
            )
        totais = {nutriente: (nutrientes_por_100g[nutriente] * gramas).sum(1) for nutriente in NUTRIENTES}

        registros_grupos = [tabela.to_dict("records") for tabela in tabelas_grupos]
        linhas_itens = [
            [
                {
                    "grupo": grupo,
                    "codigo": registros_grupos[idx_g][combo[idx_g]]["codigo"],
                    "alimento": registros_grupos[idx_g][combo[idx_g]]["descricao"],
                    "gramas": float(gramas[idx_linha, idx_g]),
                    "porcao_tipica_g": float(registros_grupos[idx_g][combo[idx_g]]["porcao_g"]),
                    "subtipo": registros_grupos[idx_g][combo[idx_g]]["subtipo"],
                    "id_base": registros_grupos[idx_g][combo[idx_g]]["id_base"],
                    "novidade": bool(registros_grupos[idx_g][combo[idx_g]].get("novidade", False)),
                }
                for idx_g, grupo in enumerate(grupos)
            ]
            for idx_linha, combo in enumerate(indices)
        ]

        df = pd.DataFrame({"itens": linhas_itens})
        for nutriente in NUTRIENTES:
            df[nutriente] = totais[nutriente].round(1)
        df["desvio_energia"] = (df.energia_kcal / metas["energia_kcal"] - 1.0).round(3)
        df["codigos"] = [frozenset(item["codigo"] for item in itens) for itens in linhas_itens]
        df["codigos_ordem"] = [tuple(item["codigo"] for item in itens) for itens in linhas_itens]
        df.attrs["itens"] = pd.concat(tabelas_grupos).drop_duplicates("codigo").set_index("codigo")
        for col in [c for c in self.d.columns if c.startswith(("alergeno_", "dieta_"))] + ["nova"]:
            df[col] = list(
                np.column_stack(
                    [tabela[col].to_numpy()[indices[:, idx_g]] for idx_g, tabela in enumerate(tabelas_grupos)]
                )
            )
        df["nutriscore"] = list(
            np.column_stack(
                [tabela.nutriscore.to_numpy()[indices[:, idx_g]] for idx_g, tabela in enumerate(tabelas_grupos)]
            )
        )
        df.attrs["escala"] = round(escala, 2)
        df.attrs["descartadas"] = descartadas
        df.attrs["nivel_restricoes"] = nivel_restricoes

        avisos = {
            2: " — AVISO: poucas cabiam nas faixas de macronutrientes; faixas relaxadas",
            3: " — AVISO: poucas fechavam a energia com proteína e sódio; só os limites das porções valem",
        }
        tamanhos = " × ".join(str(len(tabela)) for tabela in tabelas_grupos)
        self.log.append(
            f"{refeicao}: {len(df)} de {qtd_total} combinações respeitam as restrições "
            f"({tamanhos}), porções × {escala:.2f}{avisos.get(nivel_restricoes, '')}"
        )
        return df

    @staticmethod
    def _intervalo_fc(grupos, porcao, por100, metas, macros=True):
        return calcular_intervalo_carboidrato(grupos, porcao, por100, metas, aplicar_faixas_macros=macros)

    @staticmethod
    def _respeita(tot, g_flv, metas, macros=True):
        return verificar_faixas_nutricionais(tot, g_flv, metas, aplicar_faixas_macros=macros)

    @staticmethod
    def fora_das_restricoes(linha: pd.Series, metas: dict) -> str:
        """Confere um prato pronto (ex.: depois de uma troca pelo SOM). Devolve "" ou o motivo."""
        energia = float(linha["energia_kcal"]) or 1.0
        motivo_obrigatorio = motivo_faixas_obrigatorias(linha, metas)
        if motivo_obrigatorio:
            return motivo_obrigatorio
        if float(linha["proteina_g"]) < (1.0 - TOLERANCIA) * proteina_minima(metas) - 0.05:
            return "proteína abaixo do mínimo da DRI"
        rotulos = {"proteina_g": "proteína", "carboidrato_total_g": "carboidrato", "lipidios_g": "gordura"}
        for nutriente, (frac_min, frac_max, kcal_por_g) in faixas_macro(metas).items():
            fracao = kcal_por_g * float(linha[nutriente]) / energia
            if fracao < frac_min - TOLERANCIA - 0.001 or fracao > frac_max + TOLERANCIA + 0.001:
                return (
                    f"{rotulos[nutriente]} fora da faixa "
                    f"({100 * fracao:.0f}% da energia; aceito {100 * frac_min:.0f}–{100 * frac_max:.0f}%)"
                )
        gramas_flv = sum(item["gramas"] for item in linha["itens"] if item["grupo"] in GRUPOS_FLV)
        minimo_flv = FLV_DIA_G * metas.get("fracao", 0.3)
        if any(item["grupo"] in GRUPOS_FLV for item in linha["itens"]) and gramas_flv < (1.0 - TOLERANCIA) * minimo_flv - 5:
            return f"frutas e legumes abaixo do mínimo ({gramas_flv:.0f} g; mínimo {minimo_flv:.0f} g)"
        return ""

    @staticmethod
    def montar_linha(itens: list[dict], tabela: pd.DataFrame, metas: dict) -> pd.DataFrame:
        """Monta uma combinação no mesmo formato de combinacoes(), a partir de itens já com gramas."""
        codigos = [item["codigo"] for item in itens]
        subtabela = tabela.loc[codigos]
        gramas = np.array([item["gramas"] for item in itens], dtype=float)
        linha = {"itens": [itens]}
        for nutriente in NUTRIENTES:
            valores = (
                pd.Series(0.0, index=subtabela.index)
                if nutriente in ("ferro_mg", "vit_b12_mcg") and nutriente not in subtabela
                else subtabela[nutriente]
            )
            linha[nutriente] = [round(float((valores.fillna(0).to_numpy() / 100 * gramas).sum()), 1)]
        df = pd.DataFrame(linha)
        df["desvio_energia"] = (df.energia_kcal / metas["energia_kcal"] - 1.0).round(3)
        df["codigos"] = [frozenset(codigos)]
        df["codigos_ordem"] = [tuple(codigos)]
        for col in [c for c in subtabela.columns if c.startswith(("alergeno_", "dieta_"))] + ["nova", "nutriscore"]:
            df[col] = [subtabela[col].to_numpy()]
        df.attrs["itens"] = subtabela
        return df
