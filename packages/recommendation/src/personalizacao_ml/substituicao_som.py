"""
Substituidor: usa o mapa auto-organizável (SOM) treinado na TBCA para trocar um ingrediente por outro de
perfil nutricional parecido ("não tenho frango", "não gosto de abobrinha", "quero variar o arroz").

Dados: dados/tbca_som.csv (2.556 alimentos da TBCA tratada, sem as receitas: 37 nutrientes normalizados por Min-Max, grupo
NOVA, Nutri-Score, alérgenos, dietas e a ligação com os ingredientes do app) e dados/som_tbca.npz (o mapa).
Para retreinar o mapa: uv run --group som python scripts/treinar_som.py.

Como acha os substitutos:
  1. cada alimento está numa "gaveta" (neurônio) do mapa 10x10;
  2. os candidatos são ordenados pela distância entre as gavetas no mapa (0 = mesma gaveta, 1 = vizinha...)
     e, empatou, pela distância entre os 37 nutrientes;
  3. ficam só os do mesmo grupo do prato (proteína com proteína ou leguminosa, base com base), os que
     respeitam as restrições do perfil (alérgenos e dietas da TBCA) e os que não são o próprio alimento.
Com metodo="knn" ordena só pela distância (sem o mapa), para comparar.
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from ..regras_nutricionais.restricoes_alimentares import RESTRICAO, _norm, validar_entrada, vetar_por_alergia_leite

ARQ_TABELA = Path(__file__).resolve().parent.parent / "dados" / "tbca_som.csv"
ARQ_MAPA = Path(__file__).resolve().parent.parent / "dados" / "som_tbca.npz"


# grupos que podem trocar entre si no prato (a fonte de proteína pode ser animal ou leguminosa)
TROCA_ENTRE_GRUPOS = {
    "proteína animal": {"proteína animal", "leguminosa"},
    "leguminosa": {"leguminosa", "proteína animal"},
}

PADRAO_DERIVADO_NAO_REFEICAO = re.compile(r"extrato|fluido|bebida|pacoca|doce")


def _calcular_gavetas_mapa(
    matriz_nutrientes: np.ndarray,
    pesos_mapa: np.ndarray,
    lado_mapa: int,
) -> np.ndarray:
    """Mapeia cada alimento para a coordenada (linha, coluna) da BMU no mapa SOM."""
    pesos_neuronios = pesos_mapa.reshape(-1, matriz_nutrientes.shape[1])
    norma_alimentos = (matriz_nutrientes ** 2).sum(axis=1)[:, None]
    norma_neuronios = (pesos_neuronios ** 2).sum(axis=1)[None, :]
    distancias_quadradas = norma_alimentos + norma_neuronios - 2 * (matriz_nutrientes @ pesos_neuronios.T)
    indices_bmu = distancias_quadradas.argmin(axis=1)
    return np.column_stack([indices_bmu // lado_mapa, indices_bmu % lado_mapa])


def _extrair_ids_base(coluna_id_base: pd.Series) -> list[set[str]]:
    """Extrai o conjunto de ids vinculados ao app para cada alimento da tabela."""
    return [set(filter(None, str(valor).split("|"))) for valor in coluna_id_base]


class Substituidor:
    """Busca e ranqueia substitutos nutricionais usando o mapa SOM da TBCA."""

    def __init__(self, arq_tabela=ARQ_TABELA, arq_mapa=ARQ_MAPA):
        if not Path(arq_mapa).exists():
            raise FileNotFoundError(f"{arq_mapa} não existe: rode uv run --group som python scripts/treinar_som.py")

        self.tabela_alimentos = pd.read_csv(arq_tabela, dtype={"nutriscore": str}).fillna(
            {"id_base": "", "nutriscore": ""}
        )
        with np.load(arq_mapa) as dados_mapa:
            self.pesos_mapa = dados_mapa["pesos"]
            self.lado_mapa = int(dados_mapa["lado"])
            self.erro_quantizacao = float(dados_mapa["qe"])
            self.erro_topografico = float(dados_mapa["te"])
            colunas_nutrientes = [str(coluna) for coluna in dados_mapa["colunas"]]

        # Matriz de 37 nutrientes normalizados por Min-Max para cálculo de distância
        self.matriz_nutrientes = self.tabela_alimentos[colunas_nutrientes].to_numpy(float)
        self.gavetas_mapa = _calcular_gavetas_mapa(self.matriz_nutrientes, self.pesos_mapa, self.lado_mapa)
        self.nomes_normalizados = [_norm(descricao) for descricao in self.tabela_alimentos.descricao]
        self.ids_base_por_alimento = _extrair_ids_base(self.tabela_alimentos.id_base)

    # Aliases compatíveis com código e testes legados
    @property
    def d(self) -> pd.DataFrame:
        return self.tabela_alimentos

    @property
    def pesos(self) -> np.ndarray:
        return self.pesos_mapa

    @property
    def lado(self) -> int:
        return self.lado_mapa

    @property
    def qe(self) -> float:
        return self.erro_quantizacao

    @property
    def te(self) -> float:
        return self.erro_topografico

    @property
    def X(self) -> np.ndarray:
        return self.matriz_nutrientes

    @property
    def gaveta(self) -> np.ndarray:
        return self.gavetas_mapa

    @property
    def nomes_norm(self) -> list[str]:
        return self.nomes_normalizados

    @property
    def base(self) -> list[set[str]]:
        return self.ids_base_por_alimento

    # ------------------------------------------------------------------ busca do alimento de referência
    def _buscar_por_codigo(self, codigo: str | int) -> int | None:
        """Retorna o índice do alimento correspondente ao código TBCA informado."""
        posicoes = np.flatnonzero(self.tabela_alimentos.codigo.to_numpy() == codigo)
        if len(posicoes) == 0:
            return None
        return int(posicoes[0])

    def _buscar_por_id_app(self, id_app: str) -> int | None:
        """Retorna o índice do alimento vinculado ao id do app com nome mais simples."""
        candidatos = [
            indice for indice, ids_base in enumerate(self.ids_base_por_alimento) if id_app in ids_base
        ]
        if not candidatos:
            return None
        return min(candidatos, key=lambda indice: len(self.nomes_normalizados[indice]))

    def _buscar_por_texto(self, texto: str) -> int | None:
        """Retorna o índice do alimento mais aderente às palavras buscadas."""
        palavras = _norm(texto).replace(",", " ").split()
        if not palavras:
            return None
        candidatos = [
            indice
            for indice, nome_normalizado in enumerate(self.nomes_normalizados)
            if all(palavra in nome_normalizado for palavra in palavras)
        ]
        if not candidatos:
            return None
        # Prefere: começa com a 1ª palavra; não é prato pronto; está ligado ao app; nome mais curto
        primeira_palavra = palavras[0]
        return min(
            candidatos,
            key=lambda indice: (
                not self.nomes_normalizados[indice].startswith(primeira_palavra),
                "(" in self.nomes_normalizados[indice],
                not self.ids_base_por_alimento[indice],
                len(self.nomes_normalizados[indice]),
            ),
        )

    def achar(self, texto, id_app=None, codigo=None):
        """Índice do alimento na TBCA: pelo código da TBCA, pelo id da base do app ou pelas palavras do nome."""
        if codigo is not None:
            indice_por_codigo = self._buscar_por_codigo(codigo)
            if indice_por_codigo is not None:
                return indice_por_codigo
        if id_app:
            indice_por_id = self._buscar_por_id_app(id_app)
            if indice_por_id is not None:
                return indice_por_id
        return self._buscar_por_texto(texto)

    # ------------------------------------------------------------------ filtragem e ordenação
    def _alimento_permitido(self, indice_candidato: int, restricoes) -> bool:
        """Verifica se o candidato atende às restrições alimentares do perfil."""
        nome_normalizado = self.nomes_normalizados[indice_candidato]
        if "alergia_leite" in restricoes and vetar_por_alergia_leite(
            self.tabela_alimentos.iloc[indice_candidato], nome_normalizado
        ):
            return False
        for restricao in restricoes:
            if restricao == "alergia_leite":
                continue
            coluna, valor_esperado, padrao_nome = RESTRICAO.get(restricao, (None, None, None))
            if coluna and int(self.tabela_alimentos.at[indice_candidato, coluna]) != valor_esperado:
                return False
            if padrao_nome and re.search(padrao_nome, nome_normalizado):
                return False
        return True

    def _ordenar_candidatos(
        self,
        indice_referencia: int,
        metodo: str,
    ) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Ordena os índices dos alimentos por distância no mapa SOM ou apenas por kNN nutricional."""
        diferencas_nutrientes = self.matriz_nutrientes - self.matriz_nutrientes[indice_referencia]
        distancias_nutricionais = np.sqrt((diferencas_nutrientes ** 2).sum(axis=1))
        distancias_mapa = np.abs(self.gavetas_mapa - self.gavetas_mapa[indice_referencia]).max(axis=1)
        if metodo == "knn":
            ordem_candidatos = np.argsort(distancias_nutricionais)
        else:
            ordem_candidatos = np.lexsort((distancias_nutricionais, distancias_mapa))
        return ordem_candidatos, distancias_mapa, distancias_nutricionais

    def _candidato_elegivel(
        self,
        indice_referencia: int,
        indice_candidato: int,
        mesmo_grupo: bool,
        grupos_aceitos: set[str],
        grupo_referencia: str,
        nome_principal_referencia: str,
        restricoes,
        termos_evitar: list[str],
        so_na_base: bool,
    ) -> bool:
        """Decide se um candidato pode substituir o alimento de referência."""
        if indice_candidato == indice_referencia:
            return False
        ids_referencia = self.ids_base_por_alimento[indice_referencia]
        ids_candidato = self.ids_base_por_alimento[indice_candidato]
        if ids_referencia and (ids_candidato & ids_referencia):
            return False  # mesmo ingrediente em outro preparo

        nome_candidato = self.nomes_normalizados[indice_candidato]
        if not ids_referencia and nome_candidato.split(",")[0] == nome_principal_referencia:
            return False

        grupo_candidato = self.tabela_alimentos.grupo[indice_candidato]
        if mesmo_grupo and grupo_candidato not in grupos_aceitos:
            return False
        if grupo_candidato != grupo_referencia and PADRAO_DERIVADO_NAO_REFEICAO.search(nome_candidato):
            return False  # leguminosa no lugar de carne: só comida

        if not self._alimento_permitido(indice_candidato, restricoes):
            return False
        if any(termo and termo in nome_candidato for termo in termos_evitar):
            return False
        if so_na_base and not ids_candidato:
            return False
        return True

    # ------------------------------------------------------------------ substituir
    def substituir(
        self,
        texto,
        n=5,
        mesmo_grupo=True,
        restricoes=(),
        evitar=(),
        id_app=None,
        metodo="som",
        so_na_base=False,
        codigo=None,
    ):
        """so_na_base=True: só alimentos ligados a um ingrediente da base do app (dá para trocar na receita).
        codigo: código da TBCA do alimento (tem prioridade sobre texto e id_app)."""
        restricoes_validadas, _ = validar_entrada(restricoes)
        indice_referencia = self.achar(texto, id_app, codigo)
        if indice_referencia is None:
            return {"erro": f"não achei '{texto}' na TBCA", "dica": "tente o nome do alimento (ex.: frango, arroz)"}

        ordem_candidatos, distancias_mapa, distancias_nutricionais = self._ordenar_candidatos(
            indice_referencia, metodo
        )
        termos_evitar = [_norm(termo) for termo in evitar]
        nome_principal_referencia = self.nomes_normalizados[indice_referencia].split(",")[0]
        grupo_referencia = self.tabela_alimentos.grupo[indice_referencia]
        grupos_aceitos = TROCA_ENTRE_GRUPOS.get(grupo_referencia, {grupo_referencia})

        substitutos = []
        if n > 0:
            for indice_candidato in ordem_candidatos:
                if not self._candidato_elegivel(
                    indice_referencia=indice_referencia,
                    indice_candidato=indice_candidato,
                    mesmo_grupo=mesmo_grupo,
                    grupos_aceitos=grupos_aceitos,
                    grupo_referencia=grupo_referencia,
                    nome_principal_referencia=nome_principal_referencia,
                    restricoes=restricoes_validadas,
                    termos_evitar=termos_evitar,
                    so_na_base=so_na_base,
                ):
                    continue
                substitutos.append(
                    self._montar_item_substituto(
                        indice_candidato,
                        distancias_mapa[indice_candidato],
                        distancias_nutricionais[indice_candidato],
                    )
                )
                if len(substitutos) == n:
                    break

        descricao_metodo = (
            "SOM (mapa auto-organizável) 10x10 da TBCA" if metodo != "knn" else "kNN (só distância)"
        )
        return {
            "alimento": self.tabela_alimentos.descricao[indice_referencia],
            "grupo": grupo_referencia,
            "gaveta_no_mapa": [int(coordenada) for coordenada in self.gavetas_mapa[indice_referencia]],
            "por_100g": self._resumir_nutrientes(indice_referencia),
            "metodo": descricao_metodo,
            "substitutos": substitutos,
        }

    def _resumir_nutrientes(self, indice_alimento: int) -> dict:
        """Retorna os principais nutrientes por 100 g e indicadores do alimento."""
        registro = self.tabela_alimentos.iloc[indice_alimento]
        return {
            "kcal": round(float(registro.energia_kcal)),
            "proteina_g": round(float(registro.proteina_g), 1),
            "carboidrato_g": round(float(registro.carboidrato_total_g), 1),
            "lipidios_g": round(float(registro.lipidios_g), 1),
            "fibra_g": round(float(registro.fibra_g), 1),
            "nova": int(registro.nova),
            "nutriscore": registro.nutriscore,
        }

    def _montar_item_substituto(
        self,
        indice_candidato: int,
        casas_no_mapa: int,
        distancia_nutricional: float,
    ) -> dict:
        """Monta o dicionário de resposta para um alimento substituto."""
        if casas_no_mapa == 0:
            descricao_distancia = "mesma gaveta do mapa"
        else:
            sufixo_plural = "s" if casas_no_mapa > 1 else ""
            descricao_distancia = f"gaveta a {casas_no_mapa} casa{sufixo_plural} no mapa"
        return {
            "nome": self.tabela_alimentos.descricao[indice_candidato],
            "codigo": self.tabela_alimentos.codigo[indice_candidato],
            "motivo": f"{descricao_distancia} (perfil nutricional parecido)",
            "distancia_no_mapa": int(casas_no_mapa),
            "distancia_nutricional": round(float(distancia_nutricional), 3),
            "por_100g": self._resumir_nutrientes(indice_candidato),
            "na_base_do_app": sorted(self.ids_base_por_alimento[indice_candidato]),
        }
