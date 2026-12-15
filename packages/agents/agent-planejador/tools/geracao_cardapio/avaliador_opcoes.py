"""
Avaliador por ingredientes: orquestra trava de segurança, bem-estar, bandit LinUCB e seleção variada.

Recebe do Montador (montador.py) todas as combinações da refeição, já com gramas que
batem as metas da DRI, e coordena:

  1. TRAVA       (`seguranca.py`) veta combinações com alérgeno, restrição, aversão ou sódio elevado.
  2. BEM-ESTAR   (`bem_estar.py`) calcula nota de 0 a 1 em relação às metas da refeição.
  3. BANDIT      (`bandit.py`) usa LinUCB para ranquear e aprender com as escolhas do usuário.
  4. SELEÇÃO     (`seletor.py`) garante variedade entre as 3 opções e reserva cota para novidade.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ..personalizacao_ml.preferencias_linucb import (
    BanditLinUCB,
    extrair_matriz_caracteristicas,
    nomes_caracteristicas_refeicao,
)
from ..regras_nutricionais.pontuador_nutricional import (
    DESCONTO_FRITURA,
    MAPA_NUTRISCORE as NUTRISCORE,
    PESOS_BEM_ESTAR,
    CalculadoraBemEstar,
)
from ..regras_nutricionais.restricoes_alimentares import tipos_do_alimento
from ..regras_nutricionais.validador_seguranca import GuardiaoRestricoes
from .montador_combinacoes import sem_acento
from .seletor_variedade import selecionar_opcoes_variadas
from .ajustador_porcoes import motivo_faixas_obrigatorias


class AvaliadorIngredientes:
    """Fachada compatível com DataFrames que delega regras e ML para módulos especializados."""

    def __init__(
        self,
        restricoes=(),
        nao_gosta=(),
        alpha: float = 0.8,
        lam: float = 1.0,
        seed: int = 0,
        nao_misturar=(),
        garantir_novidade: bool = True,
    ) -> None:
        self.guardiao = GuardiaoRestricoes(restricoes=restricoes, nao_gosta=nao_gosta, nao_misturar=nao_misturar)
        self.calculadora_bem_estar = CalculadoraBemEstar()
        self.bandit = BanditLinUCB(fator_exploracao=alpha, peso_bem_estar=lam)

        self.restricoes = self.guardiao.restricoes
        self.nao_misturar = self.guardiao.nao_misturar
        self.nao_gosta = self.guardiao.nao_gosta
        self.alpha = alpha
        self.lam = lam
        self.garantir_novidade = garantir_novidade
        self.rng = np.random.default_rng(seed)
        self.modelos = self.bandit.modelos

    # ---------------------------------------------------------------- 1. trava
    def _veto_item(self, item) -> str | None:
        """Motivo para vetar um único alimento (restrição, aversão ou mistura proibida), ou None."""
        return self.guardiao.verificar_item(item)

    def _vetos(self, combinacoes: pd.DataFrame, limite_sodio_mg: float) -> list[str | None]:
        itens_tabela = combinacoes.attrs.get("itens")
        vetos_por_codigo = (
            {codigo: self.guardiao.verificar_item(linha) for codigo, linha in itens_tabela.iterrows()}
            if itens_tabela is not None
            else {}
        )
        tipos_por_codigo = (
            {
                codigo: tipos_do_alimento(sem_acento(linha["descricao"]), linha)
                for codigo, linha in itens_tabela.iterrows()
            }
            if self.nao_misturar and itens_tabela is not None
            else {}
        )
        return [
            self.guardiao.verificar_combinacao(
                codigos_alimentos=codigos_ordem,
                sodio_mg=sodio_mg,
                limite_sodio_mg=limite_sodio_mg,
                vetos_por_codigo=vetos_por_codigo,
                tipos_por_codigo=tipos_por_codigo,
            )
            for codigos_ordem, sodio_mg in zip(combinacoes.codigos_ordem, combinacoes.sodio_mg)
        ]

    # ---------------------------------------------------------------- 2. bem-estar
    def bem_estar(self, combinacoes: pd.DataFrame, metas: dict) -> np.ndarray:
        """Calcula a nota de bem-estar (0 a 1) para todas as combinações do DataFrame."""
        return self.calculadora_bem_estar.calcular_pontuacao_lote(
            energias_kcal=combinacoes.energia_kcal.to_numpy(dtype=float),
            proteinas_g=combinacoes.proteina_g.to_numpy(dtype=float),
            fibras_g=combinacoes.fibra_g.to_numpy(dtype=float),
            sodios_mg=combinacoes.sodio_mg.to_numpy(dtype=float),
            lipidios_g=combinacoes.lipidios_g.to_numpy(dtype=float),
            nutriscores=combinacoes.nutriscore,
            classificacoes_nova=combinacoes.nova,
            itens_por_combinacao=combinacoes.itens,
            metas=metas,
            carboidratos_g=combinacoes.carboidrato_total_g.to_numpy(dtype=float),
            micronutrientes={
                nutriente: combinacoes[nutriente].to_numpy(dtype=float)
                for nutriente in ("ferro_mg", "vit_b12_mcg") if nutriente in combinacoes
            },
        )

    # ---------------------------------------------------------------- características (o que o bandit vê)
    @staticmethod
    def nomes_caracteristicas(refeicao: str) -> list[str]:
        return nomes_caracteristicas_refeicao(refeicao)

    # ---------------------------------------------------------------- 3. bandit e seleção
    def avaliar(self, combinacoes: pd.DataFrame, refeicao: str, metas: dict) -> pd.DataFrame:
        """Acrescenta motivo_veto, bem_estar e o vetor x a cada combinação."""
        resultado = combinacoes.copy()
        resultado.attrs = combinacoes.attrs
        resultado["motivo_veto"] = self._vetos(resultado, metas["sodio_mg_max"])
        if metas.get("faixas_do_guardiao"):
            resultado["motivo_veto"] = [
                veto or motivo_faixas_obrigatorias(linha, metas)
                for veto, (_, linha) in zip(resultado["motivo_veto"], resultado.iterrows())
            ]
        resultado["bem_estar"] = self.bem_estar(resultado, metas)
        matriz_x = extrair_matriz_caracteristicas(
            itens_por_combinacao=resultado.itens,
            energias_kcal=resultado.energia_kcal.to_numpy(dtype=float),
            pontuacoes_bem_estar=resultado["bem_estar"].to_numpy(dtype=float),
            refeicao=refeicao,
            meta_energia_kcal=metas["energia_kcal"],
        )
        resultado["x"] = list(matriz_x)
        return resultado

    def _pontuar_elegiveis(
        self,
        elegiveis: pd.DataFrame,
        refeicao: str,
        politica: str,
    ) -> np.ndarray:
        if politica == "bandit":
            matriz_x = np.stack(elegiveis.x.to_numpy())
            return self.bandit.pontuar(
                matriz_caracteristicas=matriz_x,
                pontuacoes_bem_estar=elegiveis.bem_estar.to_numpy(),
                refeicao=refeicao,
            )
        if politica == "fixa":
            return elegiveis.bem_estar.to_numpy()
        return self.rng.random(len(elegiveis))

    @staticmethod
    def metade_de_cima_por_proteina(aprovadas: pd.DataFrame) -> pd.DataFrame:
        """Corta pela mediana de cada subtipo, preservando proteínas com notas menores."""
        tipos = aprovadas.itens.map(
            lambda itens: next((item["subtipo"] for item in itens if item["grupo"] == "proteina"), "")
        )
        medianas = aprovadas.bem_estar.groupby(tipos).transform("median")
        return aprovadas[aprovadas.bem_estar >= medianas]

    def tres_opcoes(
        self, combinacoes: pd.DataFrame, refeicao: str, metas: dict, politica: str = "bandit",
        proteinas_do_dia=(),
    ):
        """Devolve (as 3 opções, resumo da avaliação). politica: bandit, fixa (só bem-estar) ou aleatoria."""
        avaliadas = self.avaliar(combinacoes, refeicao, metas)
        aprovadas = avaliadas[avaliadas.motivo_veto.isna()]
        resumo = {
            "combinacoes": len(avaliadas),
            "vetadas": int(avaliadas.motivo_veto.notna().sum()),
            "motivos_veto": avaliadas.motivo_veto.value_counts().head(5).to_dict(),
        }
        if aprovadas.empty:
            resumo["saudaveis"] = 0
            return aprovadas, resumo

        elegiveis = self.metade_de_cima_por_proteina(aprovadas)
        resumo["saudaveis"] = len(elegiveis)

        pontuacoes = self._pontuar_elegiveis(elegiveis, refeicao, politica)
        pontuacoes = pontuacoes - self.guardiao.preferencias.penalidades(elegiveis.itens)
        indices_ordenados = np.argsort(-pontuacoes)

        subtipos_proteina = [
            next((item["subtipo"] for item in itens if item["grupo"] == "proteina"), "")
            for itens in elegiveis.itens
        ]
        codigos_carboidrato = [
            next((item["codigo"] for item in itens if item["grupo"] == "carboidrato"), "")
            for itens in elegiveis.itens
        ]
        flags_novidade = np.array([any(item.get("novidade", False) for item in itens) for itens in elegiveis.itens])

        indices_selecionados = selecionar_opcoes_variadas(
            indices_ordenados=indices_ordenados,
            codigos_por_combinacao=elegiveis.codigos.to_numpy(),
            subtipos_proteina=subtipos_proteina,
            codigos_carboidrato=codigos_carboidrato,
            flags_novidade=flags_novidade,
            quantidade=3,
            garantir_novidade=self.garantir_novidade,
            proteinas_do_dia=proteinas_do_dia,
        )

        opcoes = elegiveis.iloc[indices_selecionados].copy()
        opcoes["nota"] = pontuacoes[indices_selecionados].round(3)
        opcoes["novidade"] = flags_novidade[indices_selecionados]
        resumo["novidades_disponiveis"] = int(flags_novidade.sum())
        return opcoes, resumo

    def registrar_escolha(self, refeicao: str, mostradas: pd.DataFrame, posicao_escolhida: int) -> None:
        """posicao_escolhida: 0, 1 ou 2 (a ordem em que as opções foram mostradas)."""
        self.bandit.registrar_escolha(refeicao, mostradas.x, posicao_escolhida)

    def explicar(self, refeicao: str, top: int = 5):
        """O que o bandit aprendeu: os maiores e os menores pesos θ."""
        return self.bandit.explicar_pesos(refeicao, top=top)

    # ---------------------------------------------------------------- salvar e carregar por usuário
    def estado(self) -> dict:
        return self.bandit.exportar_estado()

    def carregar(self, estado: dict) -> None:
        self.bandit.carregar_estado(estado)
