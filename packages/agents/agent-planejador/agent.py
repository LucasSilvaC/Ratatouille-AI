"""
Planejador do dia por ingredientes: junta a calculadora DRI, o Montador e o Avaliador.

    from ratatouille_agents.agents.planejador import Planejador
    p = Planejador.da_entrada({
        "dados_dri": {"sexo": "F", "idade": 30, "altura_cm": 163, "peso_kg": 62, "atividade": "pouco_ativo"},
        "regiao": "Nordeste",
        "restricoes": ["sem_lactose"],
    })
    dia = p.dia()                 # metas + 3 opções para cada refeição
    p.escolher("almoco", 1)       # a pessoa escolheu a 2ª opção do almoço: o bandit aprende
    estado = p.estado()           # guardar por usuário; volta em Planejador.da_entrada(..., estado_bandit=estado)

Trocar um alimento de uma opção pelo mapa SOM (som.py):
    p.substitutos("almoco", 0, "proteina")            # alimentos parecidos com a proteína da 1ª opção
    p.trocar("almoco", 0, "proteina", "C0029F")       # troca, recalcula gramas, nutrientes e bem-estar

A entrada é o JSON descrito em data/entrada_planejador.schema.json (o que o roteador/chatbot preenche).
Só "dados_dri" é obrigatório. Nomes de restrição fora das listas levantam EntradaInvalida; perfis fora do escopo
da calculadora (menores de 18 anos, gestantes, lactantes) levantam ForaDoEscopo.
Atividade aceita categoria ou PAL contínuo de 1,40 a 2,40.

Fluxo de cada refeição:
    calculadora DRI (metas da refeição) -> Montador (combinações seguras, gramas ajustadas às metas)
    -> Avaliador (trava, bem-estar, bandit) -> 3 opções
As restrições são aplicadas em código determinístico, antes e depois das contas; nenhum modelo de linguagem
participa dessas decisões.
"""
from __future__ import annotations

import json
import re
import zlib
from datetime import date, timedelta

import numpy as np
import pandas as pd

from .tools.geracao_cardapio.avaliador_opcoes import AvaliadorIngredientes
from .tools.geracao_cardapio.montador_combinacoes import (
    ARQ_DESPENSA,
    GRUPOS_REFEICAO,
    NOMES_REFEICAO,
    MontadorIngredientes,
    SemOpcoesSeguras,
    sem_acento,
    serve_no_prato,
    subtipo,
)
from .tools.regras_nutricionais.metas_dri import REPARTICOES, calcular_dri
from .tools.regras_nutricionais.restricoes_alimentares import EntradaInvalida
from .tools.regras_nutricionais.faixas_nutricionais import intersecao_faixas
from .tools.geracao_cardapio.despensa import refeicao_na_despensa
from .state import EstadoPlanejador
from .memory import MemoriaPreferencias

ROTULO_GRUPO = {
    "proteina": "Proteína",
    "carboidrato": "Carboidrato",
    "leguminosa": "Leguminosa",
    "legumes": "Legumes",
    "fruta": "Fruta",
}
GENERICOS = {"carne", "peixe", "pao", "farinha", "biscoito", "queijo", "leite", "iogurte", "bebida", "oleo"}
CAMPOS_ENTRADA = {
    "nome", "dados_dri", "regiao", "restricoes", "nao_misturar", "nao_gosta", "avisos",
    "refeicoes_por_dia", "refeicoes", "ingredientes_excluidos", "criterios_excluidos", "faixas_macro",
}
AVISO_B12_VEGANO = (
    "Numa dieta vegana, a meta de vitamina B12 depende de alimentos fortificados ou de suplemento. "
    "Converse com um nutricionista."
)


def refeicoes_por_dia_da_lista(refeicoes) -> int:
    """Aceita apenas as três principais ou as cinco refeições completas, sem repetição."""
    lista = list(refeicoes)
    escolhidas = set(lista)
    if len(escolhidas) != len(lista):
        raise EntradaInvalida("refeicoes não pode ter valores repetidos")
    for quantidade in (3, 5):
        if escolhidas == set(REPARTICOES[quantidade]):
            return quantidade
    raise EntradaInvalida("refeicoes deve conter as 3 principais ou as 5 refeições do dia")


def metas_do_perfil(
    dados_dri: dict, refeicoes_por_dia: int | None = None, vegetariano: bool = False,
    faixas_pct: dict | None = None,
) -> dict:
    """Metas do dia e de cada refeição pela calculadora DRI (EER 2023 ou Anjos)."""
    return calcular_dri(
        dados_dri["sexo"],
        float(dados_dri["idade"]),
        float(dados_dri["altura_cm"]),
        float(dados_dri["peso_kg"]),
        dados_dri.get("atividade"),
        gestante=bool(dados_dri.get("gestante")),
        amamentando=bool(dados_dri.get("amamentando")),
        metodo=dados_dri.get("metodo"),
        pal=dados_dri.get("pal"),
        refeicoes_por_dia=refeicoes_por_dia,
        vegetariano=vegetariano,
        faixas_pct=faixas_pct,
    )


def _gerar_semente_deterministica(chave_pessoa: str, data_referencia: date, refeicao: str) -> int:
    """Gera semente determinística via CRC32 para pessoa, data e refeição."""
    identificador = f"{chave_pessoa}|{data_referencia.isoformat()}|{refeicao}"
    return zlib.crc32(identificador.encode())


def metas_da_entrada(entrada: dict) -> dict:
    """Calcula metas e avisos canônicos sem carregar o catálogo nem construir uma sessão."""
    quantidade = entrada.get("refeicoes_por_dia")
    if entrada.get("refeicoes") is not None:
        quantidade = refeicoes_por_dia_da_lista(entrada["refeicoes"])
    restricoes = set(entrada.get("restricoes", ()))
    faixas_pct, _ = intersecao_faixas(entrada.get("faixas_macro", ()))
    metas = metas_do_perfil(
        entrada["dados_dri"], quantidade, bool({"vegetariano", "vegano"} & restricoes), faixas_pct,
    )
    if "vegano" in restricoes:
        metas["avisos"].append(AVISO_B12_VEGANO)
    return metas


def _calcular_percentual(valor: float, meta: float) -> int | None:
    """Calcula percentual inteiro em relação à meta; retorna None quando a meta é zero."""
    if not meta:
        return None
    return round(100 * valor / meta)


def _formatar_item_opcao(item: dict) -> dict:
    """Formata um item da opção com rótulo de grupo amigável para resposta."""
    return {
        "grupo": ROTULO_GRUPO[item["grupo"]],
        "codigo": item["codigo"],
        "alimento": item["alimento"],
        "gramas": item["gramas"],
        "porcao_tipica_g": item["porcao_tipica_g"],
        "subtipo": item["subtipo"],
        "novidade": bool(item.get("novidade", False)),
    }


def _formatar_opcao_resposta(opcao: pd.Series, metas_refeicao: dict) -> dict:
    """Formata uma opção selecionada com itens, totais nutricionais e percentuais da meta."""
    return {
        "itens": [_formatar_item_opcao(item) for item in opcao.itens],
        "totais": {
            "energia_kcal": opcao.energia_kcal,
            "proteina_g": opcao.proteina_g,
            "carboidrato_g": opcao.carboidrato_total_g,
            "gordura_g": opcao.lipidios_g,
            "fibra_g": opcao.fibra_g,
            "sodio_mg": opcao.sodio_mg,
            "ferro_mg": opcao.get("ferro_mg"),
            "vit_b12_mcg": opcao.get("vit_b12_mcg"),
        },
        "percentual_da_meta": {
            "energia": _calcular_percentual(opcao.energia_kcal, metas_refeicao["energia_kcal"]),
            "proteina": _calcular_percentual(opcao.proteina_g, metas_refeicao["proteina_g"]),
            "carboidrato": _calcular_percentual(opcao.carboidrato_total_g, metas_refeicao["carboidrato_g"]),
            "ferro": _calcular_percentual(opcao.get("ferro_mg", 0), metas_refeicao.get("ferro_mg")),
            "vit_b12": _calcular_percentual(opcao.get("vit_b12_mcg", 0), metas_refeicao.get("vit_b12_mcg")),
            "fibra": _calcular_percentual(opcao.fibra_g, metas_refeicao["fibra_g"]),
            "sodio_do_limite": _calcular_percentual(opcao.sodio_mg, metas_refeicao["sodio_mg_max"]),
        },
        "bem_estar": float(opcao.bem_estar),
        "nota": float(opcao.nota),
        "novidade": bool(opcao.get("novidade", False)),
    }


def _eh_alimento_cru_inadequado(nome_alimento: str, grupo: str) -> bool:
    """Verifica se o alimento é cru fora dos grupos que aceitam preparo cru (legumes e fruta)."""
    if grupo in ("legumes", "fruta"):
        return False
    return bool(re.search(r"\bcrua?\b|\bcrus\b", sem_acento(nome_alimento)))


def _calcular_gramas_equivalentes(
    kcal_por_100g_antigo: float,
    gramas_antigo: float,
    kcal_por_100g_novo: float,
) -> float:
    """Calcula porção equivalente em energia (0,5x a 1,75x da original, arredondada de 5 em 5g)."""
    energia_item = float(kcal_por_100g_antigo) * gramas_antigo / 100
    gramas_estimadas = energia_item / max(float(kcal_por_100g_novo), 1) * 100
    gramas_limitadas = float(np.clip(gramas_estimadas, 0.5 * gramas_antigo, 1.75 * gramas_antigo))
    return float(max(round(gramas_limitadas / 5) * 5, 5))


def _montar_item_substituto(
    grupo: str,
    codigo_novo: str,
    dados_alimento: pd.Series,
    gramas: float,
) -> dict:
    """Constrói o dicionário de item substituto no formato esperado pelo Montador."""
    id_base = "" if pd.isna(dados_alimento.id_base) else str(dados_alimento.id_base)
    return {
        "grupo": grupo,
        "codigo": codigo_novo,
        "alimento": dados_alimento.descricao,
        "gramas": gramas,
        "porcao_tipica_g": gramas,
        "subtipo": subtipo(grupo, dados_alimento.descricao),
        "id_base": id_base,
        "novidade": False,
    }


class Planejador:
    """Coordena cálculo de metas DRI, montagem de combinações, avaliação e trocas via SOM."""

    def __init__(
        self,
        dados_dri: dict,
        restricoes=(),
        nao_gosta=(),
        regiao: str = "Brasil",
        nao_misturar=(),
        avisos=(),
        estado_bandit: dict | None = None,
        despensa: pd.DataFrame | None = None,
        data: date | None = None,
        variar: bool = True,
        chave_pessoa: str | None = None,
        refeicoes_por_dia: int | None = None,
        refeicoes=None,
        ingredientes_excluidos=(),
        criterios_excluidos=(),
        faixas_macro=(),
    ):
        """restricoes  : nomes de RESTRICAO (restricoes.py), ex. ["sem_porco", "sem_frutos_do_mar"]
        nao_misturar : pares de TIPOS que não vão no mesmo prato, ex. [["carne", "laticinio"]]
        nao_gosta    : alimentos recusados (palavras do nome)
        avisos       : o que o roteador não conseguiu traduzir em regra; só é devolvido, não é usado
        variar       : em cada refeição o Montador usa os mais comidos e alguns alimentos sorteados. O sorteio
                       depende da pessoa (chave_pessoa), da data e da refeição: o mesmo dia dá as mesmas
                       opções; outro dia (novo_dia) traz outros. variar=False: só os mais comidos.
        chave_pessoa : identificador estável da pessoa para o sorteio (o ID do usuário); sem ele, usa o perfil."""
        self.avaliador = AvaliadorIngredientes(restricoes, nao_gosta, nao_misturar=nao_misturar)
        for ingrediente in ingredientes_excluidos or ():
            if not isinstance(ingrediente, dict) or not ingrediente.get("identificador"):
                raise EntradaInvalida("cada item de ingredientes_excluidos precisa de identificador")
            try:
                self.avaliador.guardiao.preferencias.evitar_alimento(
                    ingrediente["identificador"], motivo=ingrediente.get("motivo"),
                    origem="guardiao", fonte=ingrediente.get("fonte"),
                )
            except ValueError as erro:
                raise EntradaInvalida(f"ingredientes_excluidos: {erro}") from erro
        for criterio in criterios_excluidos or ():
            if not isinstance(criterio, dict) or not criterio.get("criterio"):
                raise EntradaInvalida("cada item de criterios_excluidos precisa de criterio")
            try:
                self.avaliador.guardiao.preferencias.excluir_criterio(
                    criterio["criterio"], motivo=criterio.get("motivo"), fonte=criterio.get("fonte"),
                )
            except ValueError as erro:
                raise EntradaInvalida(f"criterios_excluidos: {erro}") from erro
        self.avisos = [str(aviso) for aviso in avisos]
        if refeicoes is not None:
            refeicoes_por_dia = refeicoes_por_dia_da_lista(refeicoes)
        _, self._fichas_macro = intersecao_faixas(faixas_macro)
        self.metas = metas_da_entrada({
            "dados_dri": dados_dri, "refeicoes_por_dia": refeicoes_por_dia,
            "restricoes": self.avaliador.restricoes,
            "faixas_macro": faixas_macro,
        })
        self.montador = MontadorIngredientes(despensa, regiao=regiao)
        self._despensa_origem = despensa
        self.memoria = MemoriaPreferencias(self.avaliador.bandit, self.avaliador.guardiao.preferencias)
        self.memoria.restaurar(estado_bandit)
        self.data = data or date.today()
        self.variar = variar
        self.chave_pessoa = chave_pessoa or json.dumps(dados_dri, sort_keys=True, default=str)
        self.estado_execucao = EstadoPlanejador()
        self.revisao_preferencias = 0
        self._snapshot_legado = False
        self._som = None
        self._tabela: pd.DataFrame | None = None
        self._despensa_nucleo: pd.DataFrame | None = None

    @property
    def mostradas(self) -> dict[str, pd.DataFrame]:
        return self.estado_execucao.mostradas

    @classmethod
    def da_entrada(cls, entrada: dict, **kwargs) -> "Planejador":
        """Monta o planejador a partir do JSON de entrada (data/entrada_planejador.schema.json)."""
        campos_desconhecidos = set(entrada) - CAMPOS_ENTRADA
        if campos_desconhecidos:
            raise ValueError(f"campos desconhecidos na entrada: {', '.join(sorted(campos_desconhecidos))}")
        if "dados_dri" not in entrada:
            raise ValueError("a entrada precisa de dados_dri")
        return cls(
            entrada["dados_dri"],
            restricoes=entrada.get("restricoes", []),
            nao_gosta=entrada.get("nao_gosta", []),
            regiao=entrada.get("regiao") or "Brasil",
            nao_misturar=entrada.get("nao_misturar", []),
            avisos=entrada.get("avisos", []),
            refeicoes_por_dia=entrada.get("refeicoes_por_dia"),
            refeicoes=entrada.get("refeicoes"),
            ingredientes_excluidos=entrada.get("ingredientes_excluidos", []),
            criterios_excluidos=entrada.get("criterios_excluidos", []),
            faixas_macro=entrada.get("faixas_macro", []),
            **kwargs,
        )

    @property
    def refeicoes(self):
        """Lista ordenada das refeições disponíveis para as metas do perfil."""
        return [refeicao for refeicao in GRUPOS_REFEICAO if refeicao in self.metas["refeicoes"]]

    def semente(self, refeicao: str) -> int | None:
        """Semente do sorteio de alimentos: pessoa + data + refeição (None se variar=False)."""
        if not self.variar:
            return None
        return _gerar_semente_deterministica(self.chave_pessoa, self.data, refeicao)

    def novo_dia(self, data: date | None = None):
        """Passa para o dia seguinte (ou para a data dada): novos alimentos sorteados; o aprendizado continua."""
        self.data = data or self.data + timedelta(days=1)
        self.estado_execucao.limpar()

    def _obter_combinacoes(self, refeicao: str, metas_refeicao: dict) -> pd.DataFrame:
        """Obtém do cache ou gera as combinações viáveis da refeição."""
        if refeicao not in self.estado_execucao.combinacoes:
            self.estado_execucao.combinacoes[refeicao] = self.montador.combinacoes(
                refeicao,
                metas_refeicao,
                vetar_item=self.avaliador._veto_item,
                nao_misturar=self.avaliador.nao_misturar,
                semente=self.semente(refeicao),
            )
        return self.estado_execucao.combinacoes[refeicao]

    def opcoes(self, refeicao: str, politica: str = "bandit") -> dict:
        """As 3 opções de uma refeição. politica: "bandit" (padrão), "fixa" (só bem-estar) ou "aleatoria"."""
        if refeicao not in self.refeicoes:
            raise ValueError(f"refeição desconhecida: {refeicao}; use uma de: {', '.join(self.refeicoes)}")

        metas_refeicao = self.metas["refeicoes"][refeicao]
        try:
            combinacoes = self._obter_combinacoes(refeicao, metas_refeicao)
        except SemOpcoesSeguras as erro:
            self.mostradas.pop(refeicao, None)
            return self._sem_opcoes(refeicao, metas_refeicao, str(erro), {})
        proteinas_do_dia = {
            item["subtipo"] for nome, opcoes in self.mostradas.items() if nome != refeicao
            for itens in opcoes.itens for item in itens if item["grupo"] == "proteina"
        }
        opcoes_selecionadas, resumo_avaliacao = self.avaliador.tres_opcoes(
            combinacoes, refeicao, metas_refeicao, politica, proteinas_do_dia=proteinas_do_dia,
        )
        self.mostradas[refeicao] = opcoes_selecionadas
        avaliacao = {
            **resumo_avaliacao,
            "nivel_restricoes": combinacoes.attrs.get("nivel_restricoes"),
            "descartadas": combinacoes.attrs.get("descartadas", {}),
        }
        if opcoes_selecionadas.empty:
            self.mostradas.pop(refeicao, None)
            return self._sem_opcoes(refeicao, metas_refeicao,
                                   "todas as combinações foram barradas pelas travas de segurança do Avaliador",
                                   avaliacao)
        return {
            "refeicao": NOMES_REFEICAO[refeicao],
            "metas": metas_refeicao,
            "avaliacao": avaliacao,
            "sem_opcoes_seguras": False,
            "opcoes": [_formatar_opcao_resposta(opcao, metas_refeicao) for _, opcao in opcoes_selecionadas.iterrows()],
        }

    @staticmethod
    def _sem_opcoes(refeicao: str, metas: dict, motivo: str, resumo: dict) -> dict:
        return {"refeicao": NOMES_REFEICAO[refeicao], "metas": metas, "avaliacao": resumo,
                "sem_opcoes_seguras": True, "motivo": motivo, "opcoes": []}

    def dia(self, politica: str = "bandit") -> dict:
        """Retorna metas do dia, avisos e as 3 opções de cada refeição."""
        return {
            "data": self.data.isoformat(),
            "energia_dia_kcal": self.metas["dia"]["energia_kcal"],
            "avisos_metas": self.metas.get("avisos", []),
            "avisos": self.avisos,
            "refeicoes": {refeicao: self.opcoes(refeicao, politica) for refeicao in self.refeicoes},
        }

    def escolher(self, refeicao: str, posicao: int):
        """posicao: 0, 1 ou 2 (opção escolhida entre as últimas mostradas para essa refeição)."""
        self._mostrada(refeicao, posicao)
        self.avaliador.registrar_escolha(refeicao, self.mostradas[refeicao], posicao)

    def _mostrada(self, refeicao: str, posicao: int) -> pd.Series:
        if refeicao not in self.mostradas:
            raise ValueError(f"nenhuma opção mostrada ainda para {refeicao}")
        if not 0 <= posicao < len(self.mostradas[refeicao]):
            raise ValueError(f"posição {posicao} inválida: há {len(self.mostradas[refeicao])} opções em {refeicao}")
        return self.mostradas[refeicao].iloc[posicao]

    def estado(self) -> dict:
        """O que o Avaliador aprendeu (A e b por refeição), em listas, para guardar por usuário."""
        return self.memoria.exportar()

    def explicar(self, refeicao: str, top: int = 5):
        """Os maiores e os menores pesos aprendidos pelo bandit (o que a pessoa prefere e o que evita)."""
        return self.avaliador.explicar(refeicao, top=top)

    def metas_macro(self) -> dict:
        dia = self.metas["dia"]
        return {
            "origem": "guardiao" if self._fichas_macro else "padrao",
            "faixas_pct": {macro: list(faixa) for macro, faixa in dia["faixas_pct"].items()},
            "metas_pct": {
                macro: round(100 * dia[campo]["meta"] * kcal / dia["energia_kcal"], 2)
                for macro, campo, kcal in (("carboidrato", "carboidrato_g", 4),
                                          ("proteina", "proteina_g", 4), ("gordura", "gordura_g", 9))
            },
            "fichas": [dict(ficha) for ficha in self._fichas_macro],
        }

    def evitar_alimento(self, termo: str) -> dict:
        pedido = self.avaliador.guardiao.preferencias.evitar_alimento(termo)
        self.revisao_preferencias += 1
        self.estado_execucao.limpar()
        return {"pedido": pedido, "preferencias": self.preferencias()}

    def preferencias(self) -> dict:
        return self.avaliador.guardiao.preferencias.preferencias()

    def preferir_menos(self, termo: str) -> dict:
        pedido = self.avaliador.guardiao.preferencias.preferir_menos(termo)
        self.revisao_preferencias += 1
        self.estado_execucao.limpar()
        return {"pedido": pedido, "preferencias": self.preferencias()}

    # ---------------------------------------------------------------- troca de alimento pelo mapa SOM
    @property
    def som(self):
        """Carrega sob demanda o mapa SOM e a tabela consolidada para substituições."""
        if self._som is not None:
            return self._som

        from .tools.personalizacao_ml.substituicao_som import Substituidor

        self._som = Substituidor()
        self._tabela = self._consolidar_tabela_alimentos(self._som)
        return self._som

    def _consolidar_tabela_alimentos(self, substituidor) -> pd.DataFrame:
        """Une a tabela do SOM aos itens da despensa (incluindo diversidade) sem duplicar códigos."""
        tabela_som = substituidor.d.set_index("codigo")
        itens_despensa = (
            pd.concat([self.montador.d, self.montador.diversidade])
            .drop_duplicates("codigo")
            .set_index("codigo")
        )
        itens_extras = itens_despensa[~itens_despensa.index.isin(tabela_som.index)]
        colunas_comuns = [coluna for coluna in tabela_som.columns if coluna in itens_extras.columns]
        return pd.concat([tabela_som, itens_extras[colunas_comuns]])

    @staticmethod
    def _mesmo_alimento(nome: str) -> str:
        """Chave do alimento sem corte nem preparo: 'Repolho, cru' e 'Repolho, branco, cozido' -> 'repolho'.
        Quando o primeiro termo da TBCA é genérico ('Carne, frango, peito'), usa os dois primeiros
        ('carne, frango'), para frango e boi continuarem diferentes."""
        termos = [termo.strip() for termo in sem_acento(nome).split(",")]
        if termos[0] in GENERICOS:
            return ", ".join(termos[:2])
        return termos[0]

    def _codigos_comuns_refeicao(self, refeicao: str, grupo: str) -> set:
        """Códigos dos alimentos que as pessoas comem naquela refeição e grupo, em qualquer região (POF)."""
        if self._despensa_nucleo is None:
            despensa_completa = self._despensa_origem
            if despensa_completa is None:
                despensa_completa = pd.read_csv(ARQ_DESPENSA, usecols=["refeicao", "grupo", "codigo", "camada"])
            camada = despensa_completa.get("camada", pd.Series("nucleo", index=despensa_completa.index))
            self._despensa_nucleo = despensa_completa[camada == "nucleo"]
        filtro = (self._despensa_nucleo.refeicao == refeicao_na_despensa(refeicao)) & (self._despensa_nucleo.grupo == grupo)
        return set(self._despensa_nucleo[filtro].codigo)

    def _obter_item_da_opcao(self, refeicao: str, posicao: int, grupo: str) -> dict:
        """Localiza o item do grupo informado dentro da opção exibida na posição dada."""
        opcao = self._mostrada(refeicao, posicao)
        item = next((item for item in opcao.itens if item["grupo"] == grupo), None)
        if item is None:
            raise ValueError(f"a opção {posicao} de {refeicao} não tem item do grupo {grupo}")
        return item

    def _filtrar_candidatos_substitutos(
        self,
        substitutos_mapa: list[dict],
        item_original: dict,
        grupo: str,
        codigos_comuns: set,
    ) -> list[dict]:
        """Filtra substitutos elegíveis ao prato, removendo duplicatas de preparo e priorizando comuns da POF."""
        chaves_vistas = {self._mesmo_alimento(item_original["alimento"])}
        candidatos_comuns: list[dict] = []
        candidatos_outros: list[dict] = []
        campos_copia = ("codigo", "nome", "motivo", "distancia_no_mapa", "por_100g")

        for substituto in substitutos_mapa:
            chave_alimento = self._mesmo_alimento(substituto["nome"])
            if chave_alimento in chaves_vistas or not serve_no_prato(substituto["nome"]):
                continue
            if _eh_alimento_cru_inadequado(substituto["nome"], grupo):
                continue

            chaves_vistas.add(chave_alimento)
            eh_comum = substituto["codigo"] in codigos_comuns
            candidato = {
                **{campo: substituto[campo] for campo in campos_copia},
                "comum": eh_comum,
            }
            if eh_comum:
                candidatos_comuns.append(candidato)
            else:
                candidatos_outros.append(candidato)

        return candidatos_comuns + candidatos_outros

    def _selecionar_substitutos_validos(
        self,
        candidatos: list[dict],
        refeicao: str,
        posicao: int,
        grupo: str,
        limite: int,
    ) -> tuple[list[dict], int]:
        """Simula cada candidato na refeição e seleciona até `limite` substitutos aprovados pela trava."""
        selecionados: list[dict] = []
        barrados = 0

        for candidato in candidatos:
            linha_simulada = self._simular_troca_item(refeicao, posicao, grupo, candidato["codigo"])
            if linha_simulada.motivo_veto.iloc[0]:
                barrados += 1
                continue

            item_trocado = next(item for item in linha_simulada.itens.iloc[0] if item["grupo"] == grupo)
            candidato["gramas"] = item_trocado["gramas"]
            candidato["bem_estar_depois"] = float(linha_simulada.bem_estar.iloc[0])
            selecionados.append(candidato)
            if len(selecionados) == limite:
                break

        return selecionados, barrados

    def substitutos(self, refeicao: str, posicao: int, grupo: str, n: int = 5) -> dict:
        """Alimentos com perfil nutricional parecido com o item `grupo` da opção `posicao`, pelo mapa SOM.

        Regras, nesta ordem:
          * restrições e "não gosta" da pessoa (o Substituidor já filtra);
          * só o que pode ser item do prato (sem molho, pasta, farinha crua; cru só em salada e fruta);
          * um por alimento: cortes e preparos do mesmo alimento contam como um só, e o próprio sai;
          * primeiro os alimentos que as pessoas comem nessa refeição (POF, qualquer região), na ordem do
            mapa; se faltar, completa com os outros. 'comum' diz de qual dos dois veio."""
        item_original = self._obter_item_da_opcao(refeicao, posicao, grupo)
        resultado_som = self.som.substituir(
            item_original["alimento"],
            n=15 * n,
            restricoes=self.avaliador.restricoes,
            evitar=self.avaliador.nao_gosta,
            codigo=item_original["codigo"],
        )
        codigos_comuns = self._codigos_comuns_refeicao(refeicao, grupo)
        candidatos = self._filtrar_candidatos_substitutos(
            resultado_som.get("substitutos", []),
            item_original,
            grupo,
            codigos_comuns,
        )
        selecionados, barrados = self._selecionar_substitutos_validos(
            candidatos,
            refeicao,
            posicao,
            grupo,
            limite=n,
        )
        return {
            "original": item_original,
            "gaveta_no_mapa": resultado_som.get("gaveta_no_mapa"),
            "substitutos": selecionados,
            "barrados_pela_trava": barrados,
        }

    def _simular_troca_item(self, refeicao: str, posicao: int, grupo: str, codigo_novo: str) -> pd.DataFrame:
        """Simula a opção com o item trocado, já avaliada (trava, nutrientes, bem-estar), sem alterar estado.
        O novo alimento fica com a MESMA energia do item antigo (gramas entre 0,5 e 1,75 vez as do
        original, de 5 em 5)."""
        tabela = self._tabela
        metas_refeicao = self.metas["refeicoes"][refeicao]
        opcao_original = self.mostradas[refeicao].iloc[posicao]

        itens_atualizados = [dict(item) for item in opcao_original.itens]
        indice_alvo = next(indice for indice, item in enumerate(itens_atualizados) if item["grupo"] == grupo)
        item_antigo = itens_atualizados[indice_alvo]
        dados_novo = tabela.loc[codigo_novo]

        gramas_novas = _calcular_gramas_equivalentes(
            tabela.loc[item_antigo["codigo"], "energia_kcal"],
            item_antigo["gramas"],
            dados_novo.energia_kcal,
        )
        itens_atualizados[indice_alvo] = _montar_item_substituto(grupo, codigo_novo, dados_novo, gramas_novas)

        linha_avaliada = self.avaliador.avaliar(
            self.montador.montar_linha(itens_atualizados, tabela, metas_refeicao),
            refeicao,
            metas_refeicao,
        )
        if not linha_avaliada.motivo_veto.iloc[0]:  # as restrições do Montador valem também para a troca
            motivo_restricao = self.montador.fora_das_restricoes(linha_avaliada.iloc[0], metas_refeicao)
            if motivo_restricao:
                linha_avaliada["motivo_veto"] = motivo_restricao
        linha_avaliada["nota"] = opcao_original.nota
        linha_avaliada["novidade"] = any(item.get("novidade", False) for item in itens_atualizados)
        return linha_avaliada

    def trocar(self, refeicao: str, posicao: int, grupo: str, codigo_novo: str) -> dict:
        """Troca o item `grupo` da opção `posicao` pelo alimento `codigo_novo` e reavalia a opção.
        A opção trocada substitui a antiga entre as mostradas, então escolher() registra a troca e o bandit
        aprende com a opção como ela ficou. Levanta ValueError se a troca não passar na trava."""
        _ = self.som  # garante o mapa e a tabela carregados
        self._obter_item_da_opcao(refeicao, posicao, grupo)
        if codigo_novo not in self._tabela.index:
            raise ValueError(f"código desconhecido: {codigo_novo}")
        linha_trocada = self._simular_troca_item(refeicao, posicao, grupo, codigo_novo)
        motivo_veto = linha_trocada.motivo_veto.iloc[0]
        if motivo_veto:
            raise ValueError(f"essa troca não passa na trava: {motivo_veto}")

        opcoes_mostradas = self.mostradas[refeicao]
        linha_trocada.index = [opcoes_mostradas.index[posicao]]
        self.mostradas[refeicao] = pd.concat(
            [
                opcoes_mostradas.iloc[:posicao],
                linha_trocada[opcoes_mostradas.columns],
                opcoes_mostradas.iloc[posicao + 1 :],
            ]
        )
        return _formatar_opcao_resposta(
            self.mostradas[refeicao].iloc[posicao],
            self.metas["refeicoes"][refeicao],
        )
