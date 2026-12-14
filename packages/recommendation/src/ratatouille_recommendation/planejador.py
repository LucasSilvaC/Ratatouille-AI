"""
Planejador do dia por ingredientes: junta a calculadora DRI, o Montador e o Avaliador.

    from ratatouille_recommendation import Planejador
    p = Planejador.da_entrada({
        "dados_dri": {"sexo": "F", "idade": 30, "altura_cm": 163, "peso_kg": 62, "atividade": "pouco_ativo"},
        "regiao": "Nordeste",
        "restricoes": ["sem_lactose"],
        "refeicoes": ["cafe_da_manha", "almoco", "jantar"],   # ou as 5, com lanche_da_manha e lanche_da_tarde
    })
    dia = p.dia()                 # metas + 3 opções para cada refeição
    p.escolher("almoco", 1)       # a pessoa escolheu a 2ª opção do almoço: o bandit aprende
    estado = p.estado()           # guardar por usuário; volta em Planejador.da_entrada(..., estado_bandit=estado)

Trocar um alimento de uma opção pelo mapa SOM (som.py):
    p.substitutos("almoco", 0, "proteina")            # alimentos parecidos com a proteína da 1ª opção
    p.trocar("almoco", 0, "proteina", "C0029F")       # troca, recalcula gramas, nutrientes e bem-estar

A entrada é o JSON descrito em dados/entrada_planejador.schema.json (o que o roteador/chatbot preenche).
Só "dados_dri" é obrigatório. Nomes de restrição fora das listas levantam EntradaInvalida; perfis fora do escopo
da calculadora (menores de 18 anos, gestantes, lactantes) levantam ForaDoEscopo. A atividade vem como categoria
(`atividade`) ou como PAL contínuo (`pal`, 1,40 a 2,40), como o Guardião envia (contrato Guardião → Planejador).

Se nenhuma combinação respeita as restrições de segurança numa refeição, o resultado dela é explícito
(sem_opcoes_seguras=True, opcoes=[]): as restrições nunca são relaxadas para completar o cardápio.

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

from .avaliador import AvaliadorIngredientes
from .restricoes import EntradaInvalida
from .dri import REPARTICOES, calcular_dri
from .qualitativo import resumo_dia, resumo_refeicao
from .montador import (ARQ_DESPENSA, GRUPOS_REFEICAO, NOMES_REFEICAO, MontadorIngredientes, SemOpcoesSeguras,
                       refeicao_na_despensa,
                       sem_acento, serve_no_prato, subtipo)

ROTULO_GRUPO = {"proteina": "Proteína", "carboidrato": "Carboidrato", "leguminosa": "Leguminosa", "legumes": "Legumes",
                "verduras": "Verduras", "fruta": "Fruta"}
GENERICOS = {"carne", "peixe", "pao", "farinha", "biscoito", "queijo", "leite", "iogurte", "bebida", "oleo"}
CAMPOS_ENTRADA = {"nome", "dados_dri", "regiao", "regiao_origem", "restricoes", "nao_misturar", "nao_gosta", "avisos",
                  "ingredientes_excluidos", "criterios_excluidos", "faixas_macro",
                  "refeicoes_por_dia", "refeicoes"}
AVISO_B12_VEGANO = ("A vitamina B12 só existe em alimentos de origem animal: numa dieta vegana, a meta de B12 "
                    "depende de alimentos fortificados ou de suplemento. Converse com um nutricionista.")


def refeicoes_por_dia_da_lista(refeicoes) -> int:
    """A lista de refeições do Guardião vira 3 ou 5 refeições; outra combinação é recusada."""
    escolhidas = set(refeicoes)
    if len(escolhidas) != len(list(refeicoes)):
        raise EntradaInvalida("refeicoes não pode ter valores repetidos")
    for n, reparticao in REPARTICOES.items():
        if n != 4 and escolhidas == set(reparticao):
            return n
    aceitas = " ou ".join(str(sorted(REPARTICOES[n], key=list(GRUPOS_REFEICAO).index)) for n in (3, 5))
    raise EntradaInvalida(f"refeicoes não suportadas: {sorted(escolhidas)}. O plano tem 3 ou 5 refeições: {aceitas}")


MACROS_DAS_FICHAS = {"carboidrato_pct": "carboidrato", "gordura_pct": "gordura"}


def intersecao_faixas(faixas_macro) -> tuple[dict, list]:
    """As faixas de macronutriente das fichas que o Guardião mandou, uma por ficha, viram UMA faixa por
    macronutriente: a interseção de todas (cada ficha é uma condição da pessoa, e o plano tem de respeitar todas).
    Cada item: {"carboidrato_pct"?: [mín, máx], "gordura_pct"?: [mín, máx], "revisado_por", "motivo"?, "fonte"?},
    em % da energia. Só valem fichas revisadas (revisado_por preenchido). Interseção vazia: EntradaInvalida, nada
    é escolhido no lugar. Devolve ({"carboidrato": (mín, máx)...} em fração, as fichas usadas)."""
    faixas, fichas = {}, []
    for ficha in faixas_macro or ():
        if not isinstance(ficha, dict):
            raise EntradaInvalida("cada item de faixas_macro precisa ser um objeto")
        if not str(ficha.get("revisado_por") or "").strip():
            raise EntradaInvalida("faixas_macro: só fichas revisadas (revisado_por preenchido) podem mudar as metas")
        if not set(MACROS_DAS_FICHAS) & set(ficha):
            raise EntradaInvalida("faixas_macro: cada item precisa de carboidrato_pct e/ou gordura_pct")
        for campo, macro in MACROS_DAS_FICHAS.items():
            if campo not in ficha:
                continue
            faixa = ficha[campo]
            if (not isinstance(faixa, (list, tuple)) or len(faixa) != 2
                    or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in faixa)):
                raise EntradaInvalida(f"faixas_macro: {campo} deve ser [mínimo, máximo] em % da energia")
            lo, hi = faixa[0] / 100, faixa[1] / 100
            if lo >= hi:
                raise EntradaInvalida(f"faixas_macro: {campo} com mínimo maior ou igual ao máximo")
            atual = faixas.get(macro)
            novo = (max(lo, atual[0]), min(hi, atual[1])) if atual else (lo, hi)
            if novo[0] >= novo[1]:
                raise EntradaInvalida(f"faixas_macro: as fichas pedem faixas de {macro} incompatíveis (sem "
                                      "interseção); o plano precisa de um profissional")
            faixas[macro] = novo
        fichas.append({k: str(ficha[k]) for k in ("motivo", "fonte", "revisado_por") if ficha.get(k)})
    return faixas, fichas


def metas_do_perfil(dados_dri: dict, refeicoes_por_dia: int | None = None, vegetariano: bool = False,
                    faixas_pct: dict | None = None) -> dict:
    """Metas do dia e de cada refeição pela calculadora DRI (EER 2023 ou Anjos). Atividade por categoria
    (`atividade`) ou PAL contínuo (`pal`, como o Guardião envia)."""
    return calcular_dri(dados_dri["sexo"], float(dados_dri["idade"]), float(dados_dri["altura_cm"]),
                        float(dados_dri["peso_kg"]), dados_dri.get("atividade"),
                        gestante=bool(dados_dri.get("gestante")), amamentando=bool(dados_dri.get("amamentando")),
                        metodo=dados_dri.get("metodo"), pal=dados_dri.get("pal"),
                        refeicoes_por_dia=refeicoes_por_dia, vegetariano=vegetariano, faixas_pct=faixas_pct)


class Planejador:
    def __init__(self, dados_dri: dict, restricoes=(), nao_gosta=(), regiao: str = "Brasil", regiao_origem=None,
                 nao_misturar=(), avisos=(), estado_bandit: dict | None = None, despensa: pd.DataFrame | None = None,
                 data: date | None = None, variar: bool = True, chave_pessoa: str | None = None,
                 refeicoes_por_dia: int | None = None, refeicoes=None, ingredientes_excluidos=(),
                 criterios_excluidos=(), faixas_macro=()):
        """restricoes  : nomes de RESTRICAO (restricoes.py), ex. ["sem_porco", "sem_frutos_do_mar"]
        nao_misturar : pares de TIPOS que não vão no mesmo prato, ex. [["carne", "laticinio"]]
        nao_gosta    : alimentos recusados (palavras do nome)
        regiao_origem: de onde a pessoa vem (opcional); com ela, os alimentos cruzam as duas regiões (Montador)
        avisos       : o que o roteador não conseguiu traduzir em regra; só é devolvido, não é usado
        variar       : em cada refeição o Montador usa os mais comidos e alguns alimentos sorteados. O sorteio
                       depende da pessoa (chave_pessoa), da data e da refeição: o mesmo dia dá as mesmas
                       opções; outro dia (novo_dia) traz outros. variar=False: só os mais comidos.
        chave_pessoa : identificador estável da pessoa para o sorteio (o ID do usuário); sem ele, usa o perfil.
        refeicoes_por_dia: 3 (café, almoço, jantar) ou 5 (com lanche da manhã e da tarde); padrão 5.
        refeicoes    : a lista de refeições do Guardião (as 3 ou as 5); substitui refeicoes_por_dia.
        ingredientes_excluidos: alimentos que o Guardião manda tirar, cada um {"identificador": "limão",
                       "motivo"?, "fonte"?} (os campos relacao e proveniencia do Guardião são aceitos e
                       ignorados). Saem como uma restrição: no Montador, no Avaliador e nas trocas.
        criterios_excluidos: critérios que o Guardião manda tirar, cada um {"criterio": "frituras", "motivo"?,
                       "fonte"?}; só os de CRITERIOS (avaliador.py). Também saem como restrição.
        faixas_macro : faixas de carboidrato e gordura das fichas revisadas, uma por ficha (intersecao_faixas).
                       Mudam as metas da calculadora DRI e as faixas que o Montador respeita."""
        if refeicoes is not None:
            refeicoes_por_dia = refeicoes_por_dia_da_lista(refeicoes)
        self.avaliador = AvaliadorIngredientes(restricoes, nao_gosta, nao_misturar=nao_misturar)
        for ing in ingredientes_excluidos or ():
            if not isinstance(ing, dict) or not ing.get("identificador"):
                raise EntradaInvalida("cada item de ingredientes_excluidos precisa de identificador")
            try:
                self.avaliador.evitar_alimento(ing["identificador"], motivo=ing.get("motivo"), origem="guardiao",
                                               fonte=ing.get("fonte"))
            except ValueError as erro:
                raise EntradaInvalida(f"ingredientes_excluidos: {erro}") from erro
        for crit in criterios_excluidos or ():
            if not isinstance(crit, dict) or not crit.get("criterio"):
                raise EntradaInvalida("cada item de criterios_excluidos precisa de criterio")
            try:
                self.avaliador.excluir_criterio(crit["criterio"], motivo=crit.get("motivo"), fonte=crit.get("fonte"))
            except ValueError as erro:
                raise EntradaInvalida(f"criterios_excluidos: {erro}") from erro
        faixas_pct, self._fichas_macro = intersecao_faixas(faixas_macro)
        self.avisos = [str(a) for a in avisos]
        vegetariano = bool({"vegetariano", "vegano"} & set(self.avaliador.restricoes))
        try:
            self.metas = metas_do_perfil(dados_dri, refeicoes_por_dia, vegetariano=vegetariano,
                                         faixas_pct=faixas_pct)
        except ValueError as erro:
            if faixas_pct and "faixa" in str(erro):
                raise EntradaInvalida(f"faixas_macro: {erro}") from erro
            raise
        if "vegano" in self.avaliador.restricoes:
            self.metas["avisos"].append(AVISO_B12_VEGANO)
        self.montador = MontadorIngredientes(despensa, regiao=regiao, regiao_origem=regiao_origem)
        self.avaliador.regionais = set(self.montador.regionais)     # bônus para os alimentos regionais
        self.avaliador.carregar(estado_bandit)
        self.data = data or date.today()
        self.variar = variar
        self.chave_pessoa = chave_pessoa or json.dumps(dados_dri, sort_keys=True, default=str)
        self._combinacoes: dict = {}
        self.mostradas: dict = {}
        self.escolhidas: dict = {}          # refeição -> posição escolhida hoje (para o resumo do dia)
        self._som = None

    @classmethod
    def da_entrada(cls, entrada: dict, **kwargs) -> "Planejador":
        """Monta o planejador a partir do JSON de entrada (dados/entrada_planejador.schema.json)."""
        desconhecidos = set(entrada) - CAMPOS_ENTRADA
        if desconhecidos:
            raise ValueError(f"campos desconhecidos na entrada: {', '.join(sorted(desconhecidos))}")
        if "dados_dri" not in entrada:
            raise ValueError("a entrada precisa de dados_dri")
        return cls(entrada["dados_dri"], restricoes=entrada.get("restricoes", []),
                   nao_gosta=entrada.get("nao_gosta", []), regiao=entrada.get("regiao") or "Brasil",
                   regiao_origem=entrada.get("regiao_origem"),
                   nao_misturar=entrada.get("nao_misturar", []), avisos=entrada.get("avisos", []),
                   refeicoes_por_dia=entrada.get("refeicoes_por_dia"), refeicoes=entrada.get("refeicoes"),
                   ingredientes_excluidos=entrada.get("ingredientes_excluidos", []),
                   criterios_excluidos=entrada.get("criterios_excluidos", []),
                   faixas_macro=entrada.get("faixas_macro", []), **kwargs)

    @property
    def refeicoes(self):
        return [r for r in GRUPOS_REFEICAO if r in self.metas["refeicoes"]]

    def semente(self, refeicao: str) -> int | None:
        """Semente do sorteio de alimentos: pessoa + data + refeição (None se variar=False)."""
        if not self.variar:
            return None
        return zlib.crc32(f"{self.chave_pessoa}|{self.data.isoformat()}|{refeicao}".encode())

    def novo_dia(self, data: date | None = None):
        """Passa para o dia seguinte (ou para a data dada): novos alimentos sorteados; o aprendizado continua."""
        self.data = data or self.data + timedelta(days=1)
        self._combinacoes, self.mostradas, self.escolhidas = {}, {}, {}

    def opcoes(self, refeicao: str, politica: str = "bandit") -> dict:
        """As 3 opções de uma refeição. politica: "bandit" (padrão), "fixa" (só bem-estar) ou "aleatoria"."""
        if refeicao not in self.refeicoes:
            raise ValueError(f"refeição desconhecida: {refeicao}; use uma de: {', '.join(self.refeicoes)}")
        metas = self.metas["refeicoes"][refeicao]
        if refeicao not in self._combinacoes:
            try:
                self._combinacoes[refeicao] = self.montador.combinacoes(
                    refeicao, metas, vetar_item=self.avaliador._veto_item,
                    nao_misturar=self.avaliador.nao_misturar, semente=self.semente(refeicao))
            except SemOpcoesSeguras as erro:
                self.mostradas.pop(refeicao, None)
                return self._sem_opcoes(refeicao, metas, str(erro), {})
        # tipos de proteína já mostrados nas outras refeições de hoje: as opções desta tentam trazer outros
        ja_hoje = {i["subtipo"] for r, ops in self.mostradas.items() if r != refeicao
                   for it in ops.itens for i in it if i["grupo"] == "proteina"}
        ops, resumo = self.avaliador.tres_opcoes(self._combinacoes[refeicao], refeicao, metas, politica,
                                                 proteinas_do_dia=ja_hoje)
        comb = self._combinacoes[refeicao]
        resumo = {**resumo, "nivel_restricoes": comb.attrs.get("nivel_restricoes"),
                  "descartadas": comb.attrs.get("descartadas", {})}
        if ops.empty:
            self.mostradas.pop(refeicao, None)
            return self._sem_opcoes(refeicao, metas, "todas as combinações foram barradas pelas travas de "
                                    "segurança do Avaliador", resumo)
        self.mostradas[refeicao] = ops
        return {"refeicao": NOMES_REFEICAO[refeicao], "metas": metas, "avaliacao": resumo,
                "sem_opcoes_seguras": False, "opcoes": [self._formatar(r, metas, refeicao, self.montador.regionais)
                                                          for _, r in ops.iterrows()]}

    @staticmethod
    def _sem_opcoes(refeicao, metas, motivo, resumo) -> dict:
        """Resultado explícito quando nada respeita as restrições: nenhuma restrição é relaxada."""
        return {"refeicao": NOMES_REFEICAO[refeicao], "metas": metas, "avaliacao": resumo,
                "sem_opcoes_seguras": True, "motivo": motivo, "opcoes": []}

    def dia(self, politica: str = "bandit") -> dict:
        return {"data": self.data.isoformat(), "energia_dia_kcal": self.metas["dia"]["energia_kcal"],
                "avisos_metas": self.metas.get("avisos", []), "avisos": self.avisos,
                "refeicoes": {r: self.opcoes(r, politica) for r in self.refeicoes}}

    def escolher(self, refeicao: str, posicao: int):
        """posicao: 0, 1 ou 2 (opção escolhida entre as últimas mostradas para essa refeição)."""
        self._mostrada(refeicao, posicao)
        self.avaliador.registrar_escolha(refeicao, self.mostradas[refeicao], posicao)
        self.escolhidas[refeicao] = posicao

    def resumo_do_dia(self) -> dict:
        """Quantos alimentos diferentes e de quantos grupos alimentares a pessoa consumiu nas refeições que
        escolheu hoje (qualitativo.resumo_dia). As refeições ainda não escolhidas ficam em "faltam"."""
        escolhidas = {r: list(self.mostradas[r].iloc[p].itens) for r, p in self.escolhidas.items()
                      if r in self.mostradas and p < len(self.mostradas[r])}
        resumo = resumo_dia({NOMES_REFEICAO[r]: escolhidas[r] for r in self.refeicoes if r in escolhidas},
                            self.montador.regionais)
        resumo["faltam"] = [NOMES_REFEICAO[r] for r in self.refeicoes if r not in escolhidas]
        return resumo

    def _mostrada(self, refeicao: str, posicao: int):
        """A opção `posicao` entre as últimas mostradas da refeição (ValueError se não existe)."""
        if refeicao not in self.mostradas:
            raise ValueError(f"nenhuma opção mostrada ainda para {refeicao}")
        if not 0 <= posicao < len(self.mostradas[refeicao]):
            raise ValueError(f"posição {posicao} inválida: há {len(self.mostradas[refeicao])} opções em {refeicao}")
        return self.mostradas[refeicao].iloc[posicao]

    def estado(self) -> dict:
        """O que o Avaliador aprendeu (A e b por refeição) e os pedidos feitos na conversa, para guardar por
        usuário."""
        return self.avaliador.estado()

    # ---------------------------------------------------------------- pedidos feitos na conversa
    def evitar_alimento(self, termo: str) -> dict:
        """A pessoa pediu para não ver mais um alimento: ele sai de todas as opções e trocas a partir de agora
        (as combinações são refeitas). Só o termo dado, sem expandir para outros alimentos."""
        pedido = self.avaliador.evitar_alimento(termo, origem="conversa")
        self._combinacoes = {}
        return {"pedido": pedido, "preferencias": self.preferencias()}

    def preferir_menos(self, termo: str) -> dict:
        """A pessoa gosta pouco de um alimento: ele continua permitido, mas aparece menos."""
        pedido = self.avaliador.preferir_menos(termo)
        return {"pedido": pedido, "preferencias": self.preferencias()}

    def preferencias(self) -> dict:
        """O que está sendo evitado (pelo Guardião ou a pedido), os critérios excluídos pelo Guardião e o que
        aparece menos, para mostrar à pessoa."""
        return self.avaliador.preferencias()

    def metas_macro(self) -> dict:
        """As faixas e metas de macronutrientes em uso (% da energia) e de onde vieram: "padrao" ou "guardiao",
        com as fichas (motivo, fonte, revisado_por)."""
        dia, kcal = self.metas["dia"], self.metas["dia"]["energia_kcal"]
        return {"origem": "guardiao" if self._fichas_macro else "padrao",
                "faixas_pct": dia["faixas_pct"],
                "metas_pct": {"carboidrato": round(400 * dia["carboidrato_g"]["meta"] / kcal, 1),
                              "proteina": round(400 * dia["proteina_g"]["meta"] / kcal, 1),
                              "gordura": round(900 * dia["gordura_g"]["meta"] / kcal, 1)},
                "fichas": self._fichas_macro}

    def explicar(self, refeicao: str, top: int = 5):
        """Os maiores e os menores pesos aprendidos pelo bandit (o que a pessoa prefere e o que evita)."""
        return self.avaliador.explicar(refeicao, top=top)

    # ---------------------------------------------------------------- troca de alimento pelo mapa SOM
    @property
    def som(self):
        if self._som is None:                       # carrega o mapa só na primeira troca pedida
            from .som import Substituidor
            self._som = Substituidor()
            # a tabela da troca: a TBCA do SOM e, para os pratos da despensa que não estão nela (diversidade),
            # as linhas da própria despensa, que têm os mesmos nutrientes, alérgenos e dietas
            tab = self._som.d.set_index("codigo")
            extra = pd.concat([self.montador.d, self.montador.diversidade]).drop_duplicates("codigo") \
                .set_index("codigo")
            extra = extra[~extra.index.isin(tab.index)]
            self._tabela = pd.concat([tab, extra[[c for c in tab.columns if c in extra.columns]]])
        return self._som

    @staticmethod
    def _mesmo_alimento(nome):
        """Chave do alimento sem corte nem preparo: 'Repolho, cru' e 'Repolho, branco, cozido' -> 'repolho'.
        Quando o primeiro termo da TBCA é genérico ('Carne, frango, peito'), usa os dois primeiros
        ('carne, frango'), para frango e boi continuarem diferentes."""
        termos = [t.strip() for t in sem_acento(nome).split(",")]
        return ", ".join(termos[:2]) if termos[0] in GENERICOS else termos[0]

    def _comuns(self, refeicao, grupo):
        """Códigos dos alimentos que as pessoas comem naquela refeição e grupo, em qualquer região (POF)."""
        if not hasattr(self, "_despensa_toda"):
            d = pd.read_csv(ARQ_DESPENSA, usecols=["refeicao", "grupo", "codigo", "camada"])
            self._despensa_toda = d[d.camada == "nucleo"]           # o que as pessoas comem (POF)
        d = self._despensa_toda
        return set(d[(d.refeicao == refeicao_na_despensa(refeicao)) & (d.grupo == grupo)].codigo)

    def substitutos(self, refeicao: str, posicao: int, grupo: str, n: int = 5) -> dict:
        """Alimentos com perfil nutricional parecido com o item `grupo` da opção `posicao`, pelo mapa SOM.

        Regras, nesta ordem:
          * restrições e "não gosta" da pessoa (o Substituidor já filtra);
          * só o que pode ser item do prato (sem molho, pasta, farinha crua; cru só em salada e fruta);
          * um por alimento: cortes e preparos do mesmo alimento contam como um só, e o próprio sai;
          * primeiro os alimentos que as pessoas comem nessa refeição (POF, qualquer região), na ordem do
            mapa; se faltar, completa com os outros. 'comum' diz de qual dos dois veio."""
        item = next((i for i in self._mostrada(refeicao, posicao).itens if i["grupo"] == grupo), None)
        if item is None:
            raise ValueError(f"a opção {posicao} de {refeicao} não tem item do grupo {grupo}")
        res = self.som.substituir(item["alimento"], n=15 * n, restricoes=self.avaliador.restricoes,
                                  evitar=[*self.avaliador.nao_gosta, *self.avaliador.evitar],
                                  codigo=item["codigo"])
        comuns = self._comuns(refeicao, grupo)
        vistos, candidatos = {self._mesmo_alimento(item["alimento"])}, []
        for x in res.get("substitutos", []):
            chave = self._mesmo_alimento(x["nome"])
            if chave in vistos or not serve_no_prato(x["nome"]):
                continue
            if grupo not in ("legumes", "verduras", "fruta") and re.search(r"\bcrua?\b|\bcrus\b", sem_acento(x["nome"])):
                continue
            vistos.add(chave)
            candidatos.append({**{k: x[k] for k in ("codigo", "nome", "motivo", "distancia_no_mapa", "por_100g")},
                               "comum": x["codigo"] in comuns})
        ordem = [c for c in candidatos if c["comum"]] + [c for c in candidatos if not c["comum"]]
        saida, barrados = [], 0
        for c in ordem:                     # só oferece o que passa na trava depois da troca (ex.: sódio)
            linha = self._linha_trocada(refeicao, posicao, grupo, c["codigo"])
            if linha.motivo_veto.iloc[0]:
                barrados += 1
                continue
            c["gramas"] = next(i["gramas"] for i in linha.itens.iloc[0] if i["grupo"] == grupo)
            c["bem_estar_depois"] = float(linha.bem_estar.iloc[0])
            saida.append(c)
            if len(saida) == n:
                break
        return {"original": item, "gaveta_no_mapa": res.get("gaveta_no_mapa"), "substitutos": saida,
                "barrados_pela_trava": barrados}

    def _linha_trocada(self, refeicao, posicao, grupo, codigo_novo):
        """A opção com o item trocado, já avaliada (trava, nutrientes, bem-estar), sem mudar nada ainda.
        O novo alimento fica com a MESMA energia do item antigo (gramas entre 0,5 e 1,75 vez as do
        original, de 5 em 5)."""
        tab = self._tabela
        metas = self.metas["refeicoes"][refeicao]
        antiga = self._mostrada(refeicao, posicao)
        itens = [dict(i) for i in antiga.itens]
        k = next(j for j, i in enumerate(itens) if i["grupo"] == grupo)
        velho, novo = itens[k], tab.loc[codigo_novo]
        kcal_item = float(tab.loc[velho["codigo"], "energia_kcal"]) * velho["gramas"] / 100
        gramas = kcal_item / max(float(novo.energia_kcal), 1) * 100
        gramas = float(np.clip(gramas, 0.5 * velho["gramas"], 1.75 * velho["gramas"]))
        gramas = max(round(gramas / 5) * 5, 5)
        itens[k] = {"grupo": grupo, "codigo": codigo_novo, "alimento": novo.descricao, "gramas": float(gramas),
                    "porcao_tipica_g": float(gramas), "subtipo": subtipo(grupo, novo.descricao),
                    "id_base": "" if pd.isna(novo.id_base) else str(novo.id_base), "novidade": False}
        linha = self.avaliador.avaliar(self.montador.montar_linha(itens, tab, metas), refeicao, metas)
        if not linha.motivo_veto.iloc[0]:           # as restrições do Montador valem também para a troca
            motivo = self.montador.fora_das_restricoes(linha.iloc[0], metas)
            if motivo:
                linha["motivo_veto"] = motivo
        linha["nota"] = antiga.nota
        linha["novidade"] = any(i.get("novidade", False) for i in itens)
        return linha

    def trocar(self, refeicao: str, posicao: int, grupo: str, codigo_novo: str) -> dict:
        """Troca o item `grupo` da opção `posicao` pelo alimento `codigo_novo` e reavalia a opção.
        A opção trocada substitui a antiga entre as mostradas, então escolher() registra a troca e o bandit
        aprende com a opção como ela ficou. Levanta ValueError se a troca não passar na trava."""
        self.som                                            # garante o mapa e a tabela carregados
        if not any(i["grupo"] == grupo for i in self._mostrada(refeicao, posicao).itens):
            raise ValueError(f"a opção {posicao} de {refeicao} não tem item do grupo {grupo}")
        if codigo_novo not in self._tabela.index:
            raise ValueError(f"código desconhecido: {codigo_novo}")
        linha = self._linha_trocada(refeicao, posicao, grupo, codigo_novo)
        if linha.motivo_veto.iloc[0]:
            raise ValueError(f"essa troca não passa na trava: {linha.motivo_veto.iloc[0]}")
        ops = self.mostradas[refeicao]
        linha.index = [ops.index[posicao]]
        self.mostradas[refeicao] = pd.concat([ops.iloc[:posicao], linha[ops.columns], ops.iloc[posicao + 1:]])
        return self._formatar(self.mostradas[refeicao].iloc[posicao], self.metas["refeicoes"][refeicao], refeicao,
                              self.montador.regionais)

    @staticmethod
    def _formatar(r, metas, refeicao="", regionais=None):
        pct = lambda v, m: round(100 * v / m) if m else None
        return {
            "itens": [{"grupo": ROTULO_GRUPO[i["grupo"]], "codigo": i["codigo"], "alimento": i["alimento"],
                       "gramas": i["gramas"], "porcao_tipica_g": i["porcao_tipica_g"], "subtipo": i["subtipo"],
                       "novidade": bool(i.get("novidade", False))} for i in r.itens],
            "totais": {"energia_kcal": r.energia_kcal, "carboidrato_g": r.carboidrato_total_g,
                       "proteina_g": r.proteina_g, "gordura_g": r.lipidios_g, "fibra_g": r.fibra_g,
                       "sodio_mg": r.sodio_mg, "ferro_mg": r.get("ferro_mg"), "vit_b12_mcg": r.get("vit_b12_mcg")},
            "percentual_da_meta": {"energia": pct(r.energia_kcal, metas["energia_kcal"]),
                                   "carboidrato": pct(r.carboidrato_total_g, metas.get("carboidrato_g")),
                                   "proteina": pct(r.proteina_g, metas["proteina_g"]),
                                   "fibra": pct(r.fibra_g, metas["fibra_g"]),
                                   "ferro": pct(r.get("ferro_mg", 0), metas.get("ferro_mg")),
                                   "vit_b12": pct(r.get("vit_b12_mcg", 0), metas.get("vit_b12_mcg")),
                                   "sodio_do_limite": pct(r.sodio_mg, metas["sodio_mg_max"])},
            "bem_estar": float(r.bem_estar), "nota": float(r.nota),
            "novidade": bool(r.get("novidade", False)),
            # o que a pessoa vê, sem números de nutrientes (qualitativo.py)
            "para_usuario": resumo_refeicao(list(r.itens), refeicao, regionais),
        }
