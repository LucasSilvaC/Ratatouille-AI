"""
Avaliador por ingredientes: veta, dá nota e escolhe as 3 opções de cada refeição, aprendendo com a escolha.

Recebe do Montador (montador.py) todas as combinações da refeição, já com gramas que
batem as metas da DRI, e faz três coisas:

  1. TRAVA       veta combinações com alérgeno ou restrição da pessoa (regras de restricoes.py),
                 com alimento de que ela não gosta, ou com sódio acima de 1,25 × o limite da refeição.
  2. BEM-ESTAR   nota de 0 a 1 em relação às metas da refeição:
                   15% energia perto da meta, 15% carboidrato perto da meta (o prato é montado em torno
                   dele), 10% proteína mínima atingida (passar do mínimo não dá ponto a mais), 15% fibra
                   atingida, 15% micronutrientes (ferro e vitamina B12 atingidos, média dos dois),
                   10% sódio dentro do limite, 10% gordura entre 20% e 30% da energia,
                   10% qualidade dos itens (Nutri-Score, menos 0,25 por item ultraprocessado (NOVA 4) e
                   menos 0,2 por item frito, que o Guia Alimentar recomenda evitar).
                 Só a metade de cima das aprovadas segue, contada dentro de cada tipo de proteína (para
                 nenhum tipo sumir da lista).
  3. BANDIT      LinUCB escolhe as 3 opções que a pessoa vê e aprende com a escolha:
                   nota = θᵀx + α·√(xᵀA⁻¹x) + λ·bem-estar,   θ = A⁻¹b
                   escolhida: recompensa 1; as outras duas: 0;   A ← A + xxᵀ,  b ← b + r·x
                 x são os subtipos de cada grupo (aves, peixe, leguminosa; arroz, raiz; folha crua; banana...),
                 se tem fritura, a energia relativa à meta, o bem-estar e um viés. O método (LinUCB, a
                 dedução de θ e a incerteza) está resumido no README do pacote.
                 As 3 opções são variadas: pelo menos 2 alimentos diferentes entre si e, se der, proteínas
                 de tipos diferentes, de tipos que ainda não apareceram nas outras refeições do dia, e
                 carboidratos diferentes. A variedade de proteína vem antes da de carboidrato. Se o Montador
                 sorteou alimentos (novidade), uma das 3 traz pelo menos um deles.

Pedidos da pessoa, além do perfil (o que ela fala na conversa ou o Guardião manda):
  * EVITAR     evitar_alimento(termo): o alimento sai de vez, como uma restrição. Vale no Montador (que recebe
               _veto_item), aqui e nas trocas. Origem "guardiao" (ingredientes_excluidos, com motivo e fonte)
               ou "conversa" (a pessoa pediu). Só o termo dado: nada de expandir "ácidos" para limão e laranja.
  * VER MENOS  preferir_menos(termo): o alimento continua permitido, mas cada opção que o traz perde
               PENALIDADE_VER_MENOS na nota por nível (até NIVEL_MAX_VER_MENOS pedidos).

O estado do bandit (A e b de cada refeição) e os pedidos feitos na conversa saem em estado() e voltam em
carregar(), para salvar por usuário. Os pedidos do Guardião não entram no estado: vêm na entrada de cada sessão.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from .montador import GRUPOS_REFEICAO, SODIO_VETO, SUBTIPOS, sem_acento
from .restricoes import RESTRICAO, par_proibido, tipos_do_alimento, validar_entrada

PESOS_BEM_ESTAR = {"energia": 0.15, "carboidrato": 0.15, "proteina": 0.10, "fibra": 0.15, "micronutrientes": 0.15,
                   "sodio": 0.10, "gordura": 0.10, "qualidade": 0.10}
MICRONUTRIENTES = {"ferro_mg": "ferro_mg", "vit_b12_mcg": "vit_b12_mcg"}     # coluna do prato: meta da refeição
NUTRISCORE = {"A": 1.0, "B": 0.75, "C": 0.5, "D": 0.25, "E": 0.0}
DESCONTO_FRITURA = 0.2      # por item frito, na nota de qualidade
# Na nota final (que ordena as opções), além do bem-estar: o Guia Alimentar pede evitar frituras e
# embutidos. O bem-estar vale até 1, então 0,3 por fritura e 1,0 por embutido mudam a ordem de verdade.
PENALIDADE_FRITURA = 0.3
PENALIDADE_EMBUTIDO = 1.0
BONUS_REGIONAL = 0.1          # por alimento regional da região da pessoa (alimentos_regionais.csv)
MAX_REGIONAIS_BONUS = 2
EMBUTIDO = re.compile(r"linguica|salsich|presunto|mortadela|calabresa|salame|\bbacon|apresuntado|toucinho|"
                      r"torresmo|hamburguer, bovino|nuggets|peito de peru|blanquet|churrasquinho misto")
LEGUMINOSA_BASE = re.compile(r"feijao|lentilha|grao de bico|grao-de-bico|homus|hommus|ervilha|\bfava|"
                             r"soja, grao|\bsoja\b")
PENALIDADE_VER_MENOS = 0.4  # por nível, na nota de cada opção que traz o alimento (o bem-estar vale até 1)
NIVEL_MAX_VER_MENOS = 3
MAX_PEDIDOS = 30            # termos em evitar e em ver menos, cada um
# critérios que o Guardião pode mandar excluir (excluir_criterios das fichas): só os que dá para conferir com os
# dados de cada alimento. (coluna, valor que exclui) ou um padrão no nome sem acento.
CRITERIOS = {
    "frituras": (None, r"\bfrit"),
    "ultraprocessados": (("nova", 4), None),
    "embutidos": (None, r"linguica|salsicha|presunto|mortadela|calabresa|salame|\bbacon"),
}
TERMO_VALIDO = re.compile(r"[a-z][a-z \-]{1,39}")
PREFERENCIAS = "_preferencias"      # chave dos pedidos da conversa no estado (as outras são refeições)


def termo_alimento(termo) -> str:
    """O termo de um pedido, sem acento e em minúsculas ("Limão " -> "limao"). ValueError se não é um nome de
    alimento simples (de 2 a 40 letras, espaços ou hífens)."""
    t = " ".join(sem_acento(str(termo)).replace("_", " ").split())
    if not TERMO_VALIDO.fullmatch(t):
        raise ValueError(f"termo inválido: {termo!r} (use o nome de um alimento, como 'limão')")
    return t


class AvaliadorIngredientes:
    def __init__(self, restricoes=(), nao_gosta=(), alpha: float = 0.8, lam: float = 1.0, seed: int = 0,
                 nao_misturar=(), garantir_novidade: bool = True):
        """restricoes e nao_misturar: nomes das listas RESTRICAO e TIPOS de restricoes.py (EntradaInvalida se não)."""
        self.restricoes, self.nao_misturar = validar_entrada(restricoes, nao_misturar)
        self.nao_gosta = [sem_acento(x).replace("_", " ") for x in nao_gosta if x]
        self.alpha, self.lam = alpha, lam
        self.garantir_novidade = garantir_novidade           # uma das 3 opções com um alimento sorteado
        self.rng = np.random.default_rng(seed)
        self.modelos: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        self.evitar: dict[str, dict] = {}       # termo -> {termo, motivo, origem, fonte}
        self.ver_menos: dict[str, dict] = {}    # termo -> {termo, nivel}
        self.criterios: dict[str, dict] = {}    # critério -> {criterio, motivo, fonte}
        self.regionais: set[str] = set()          # códigos dos alimentos regionais da pessoa (o Planejador põe)

    def excluir_criterio(self, criterio: str, motivo: str | None = None, fonte: str | None = None) -> dict:
        """Tira todo alimento que cai num critério de CRITERIOS (vem do Guardião). ValueError se o critério não
        está na lista."""
        c = str(criterio).strip().lower()
        if c not in CRITERIOS:
            raise ValueError(f"critério desconhecido: {criterio!r} (aceitos: {', '.join(CRITERIOS)})")
        self.criterios[c] = {"criterio": c, "motivo": str(motivo) if motivo else "orientação do Guardião",
                             **({"fonte": str(fonte)} if fonte else {})}
        return self.criterios[c]

    @staticmethod
    def _cai_no_criterio(criterio: str, nome: str, item) -> bool:
        coluna, rx = CRITERIOS[criterio]
        if coluna:
            col, valor = coluna
            v = item.get(col) if hasattr(item, "get") else None
            if v is not None and pd.notna(v) and int(v) == valor:
                return True
        return bool(rx and re.search(rx, nome))

    # ---------------------------------------------------------------- pedidos da pessoa
    def evitar_alimento(self, termo: str, motivo: str | None = None, origem: str = "conversa",
                        fonte: str | None = None) -> dict:
        """O alimento sai de todas as opções e trocas. origem: "conversa" ou "guardiao"."""
        if origem not in ("conversa", "guardiao"):
            raise ValueError("origem deve ser 'conversa' ou 'guardiao'")
        t = termo_alimento(termo)
        if t not in self.evitar and len(self.evitar) >= MAX_PEDIDOS:
            raise ValueError(f"no máximo {MAX_PEDIDOS} alimentos a evitar")
        atual = self.evitar.get(t)
        if atual and atual["origem"] == "guardiao" and origem == "conversa":
            return atual                        # o pedido do Guardião (com motivo e fonte) prevalece
        self.evitar[t] = {"termo": t, "origem": origem,
                          "motivo": str(motivo) if motivo else ("pedido na conversa" if origem == "conversa" else
                                                                "orientação do Guardião"),
                          **({"fonte": str(fonte)} if fonte else {})}
        self.ver_menos.pop(t, None)             # evitar já cobre o ver menos
        return self.evitar[t]

    def preferir_menos(self, termo: str) -> dict:
        """O alimento continua permitido, mas aparece menos: cada pedido sobe um nível (até NIVEL_MAX)."""
        t = termo_alimento(termo)
        if t in self.evitar:
            return {"termo": t, "nivel": 0, "ja_evitado": True}
        if t not in self.ver_menos and len(self.ver_menos) >= MAX_PEDIDOS:
            raise ValueError(f"no máximo {MAX_PEDIDOS} alimentos para ver menos")
        nivel = min(self.ver_menos.get(t, {}).get("nivel", 0) + 1, NIVEL_MAX_VER_MENOS)
        self.ver_menos[t] = {"termo": t, "nivel": nivel}
        return self.ver_menos[t]

    def preferencias(self) -> dict:
        """Os pedidos em vigor, para mostrar à pessoa."""
        return {"evitar": list(self.evitar.values()), "ver_menos": list(self.ver_menos.values()),
                "criterios_excluidos": list(self.criterios.values())}

    @staticmethod
    def _cita(termo: str, nome: str, id_base: str = "") -> bool:
        """O alimento cita o termo? Palavra inteira no começo ("ostra" não pega "amostras")."""
        return bool(re.search(r"\b" + re.escape(termo), nome)) or termo in id_base.split("|")

    @staticmethod
    def _penalidade_qualidade(itens_por_opcao) -> np.ndarray:
        """Desconto na nota por fritura e por embutido em cada opção (a qualidade do bem-estar já desconta
        um pouco; aqui o desconto é grande o bastante para mudar a ordem)."""
        def desconto(itens):
            nomes = [sem_acento(i["alimento"]) for i in itens]
            return (PENALIDADE_FRITURA * sum("frit" in n for n in nomes)
                    + PENALIDADE_EMBUTIDO * sum(bool(EMBUTIDO.search(n)) for n in nomes))
        return np.array([desconto(itens) for itens in itens_por_opcao], dtype=float)

    def _bonus_regional(self, itens_por_opcao) -> np.ndarray:
        """Bônus na nota por alimento regional da região da pessoa, até MAX_REGIONAIS_BONUS por opção: entre
        opções parecidas, vence a que tem o regional; pequeno o bastante para não passar por cima do gosto."""
        if not self.regionais:
            return np.zeros(len(itens_por_opcao))
        return np.array([BONUS_REGIONAL * min(MAX_REGIONAIS_BONUS, sum(i["codigo"] in self.regionais for i in itens))
                         for itens in itens_por_opcao], dtype=float)

    def _penalidade_ver_menos(self, itens_por_opcao) -> np.ndarray:
        if not self.ver_menos:
            return np.zeros(len(itens_por_opcao))
        return np.array([PENALIDADE_VER_MENOS * sum(v["nivel"] for v in self.ver_menos.values()
                                                    for i in itens if self._cita(v["termo"],
                                                                                 sem_acento(i["alimento"])))
                         for itens in itens_por_opcao])

    # ---------------------------------------------------------------- 1. trava
    def _veto_item(self, item) -> str | None:
        """Motivo para vetar UM alimento (restrição ou não gosta), ou None."""
        nome = sem_acento(item["descricao"])
        for r in self.restricoes:
            col, valor, rx = RESTRICAO.get(r, (None, None, None))
            if col and col in item.index and int(item[col]) != valor:
                return f"restrição: {r}"
            if rx and re.search(rx, nome):
                return f"restrição: {r}"
        id_base = sem_acento(item.get("id_base", "") or "").replace("_", " ")
        for x in self.nao_gosta:                       # palavra inteira no começo: "ostra" não pega "amostras"
            if self._cita(x, nome, id_base):
                return f"não gosta: {x}"
        for t, e in self.evitar.items():
            if self._cita(t, nome, id_base):
                return (f"orientação de saúde ({e['motivo']}): {t}" if e["origem"] == "guardiao"
                        else f"pediu para evitar: {t}")
        for c, e in self.criterios.items():
            if self._cai_no_criterio(c, nome, item):
                return f"orientação de saúde ({e['motivo']}): sem {c}"
        if self.nao_misturar:                          # um prato pronto que já junta os dois
            par = par_proibido(tipos_do_alimento(nome, item), self.nao_misturar)
            if par:
                return f"não misturar: {par[0]} e {par[1]}"
        return None

    def _vetos(self, df, meta_sodio):
        itens = df.attrs.get("itens")
        por_item = {c: self._veto_item(r) for c, r in itens.iterrows()} if itens is not None else {}
        tipos = ({c: tipos_do_alimento(sem_acento(r["descricao"]), r) for c, r in itens.iterrows()}
                 if self.nao_misturar and itens is not None else {})
        motivos = []
        for cods, sodio in zip(df.codigos_ordem, df.sodio_mg):
            m = next((por_item[c] for c in cods if por_item.get(c)), None)
            if m is None and tipos:                    # a combinação junta um par proibido
                par = par_proibido(set().union(*(tipos.get(c, set()) for c in cods)), self.nao_misturar)
                m = f"não misturar: {par[0]} e {par[1]}" if par else None
            if m is None and itens is not None:
                nomes = [sem_acento(itens.loc[c, "descricao"]) for c in cods if c in itens.index]
                bases = [LEGUMINOSA_BASE.search(n).group(0).replace("-", " ") for n in nomes
                         if LEGUMINOSA_BASE.search(n)]
                if len(bases) != len(set(bases)):
                    m = "a mesma leguminosa duas vezes no prato"
            if m is None and sodio > SODIO_VETO * meta_sodio:
                m = f"sódio acima de {SODIO_VETO:g} × o limite da refeição ({meta_sodio:.0f} mg)"
            motivos.append(m)
        return motivos

    # ---------------------------------------------------------------- 2. bem-estar
    @staticmethod
    def _qualidade(nutriscores, novas, itens):
        notas = [NUTRISCORE.get(str(ns), 0.5) - 0.25 * (int(nv) == 4) for ns, nv in zip(nutriscores, novas)]
        fritos = sum("frit" in sem_acento(i["alimento"]) for i in itens)
        return float(np.clip(np.mean(notas) - DESCONTO_FRITURA * fritos, 0, 1))

    def bem_estar(self, df, metas):
        perto = lambda v, m: 1 - np.minimum(np.abs(v / max(m, 1e-6) - 1), 1)
        atinge = lambda v, m: np.minimum(v / max(m, 1e-6), 1)
        energia = perto(df.energia_kcal, metas["energia_kcal"])
        carb = perto(df.carboidrato_total_g, metas.get("carboidrato_g", 0.6 * metas["energia_kcal"] / 4))
        prot = atinge(df.proteina_g, metas.get("proteina_g_min", metas["proteina_g"]))
        fibra = atinge(df.fibra_g, metas["fibra_g"])
        micros = [atinge(df[c], metas[m]) for c, m in MICRONUTRIENTES.items() if c in df and metas.get(m)]
        micro = np.mean(micros, axis=0) if micros else np.ones(len(df))
        lim = metas["sodio_mg_max"]
        sodio = np.where(df.sodio_mg <= lim, 1, np.maximum(0, 1 - (df.sodio_mg - lim) / lim))
        gmax = metas.get("gordura_g_max", 0.30 * metas["energia_kcal"] / 9)
        gmin = metas.get("gordura_g_min", 0.20 * metas["energia_kcal"] / 9)
        gordura = np.where(df.lipidios_g > gmax, np.maximum(0, 1 - (df.lipidios_g - gmax) / gmax),
                           np.where(df.lipidios_g < gmin, np.maximum(0, 1 - (gmin - df.lipidios_g) / gmin), 1))
        qual = np.array([self._qualidade(ns, nv, it) for ns, nv, it in zip(df.nutriscore, df.nova, df.itens)])
        w = PESOS_BEM_ESTAR
        return (w["energia"] * energia + w["carboidrato"] * carb + w["proteina"] * prot + w["fibra"] * fibra
                + w["micronutrientes"] * micro + w["sodio"] * sodio + w["gordura"] * gordura
                + w["qualidade"] * qual).round(4)

    # ---------------------------------------------------------------- características (o que o bandit vê)
    @staticmethod
    def nomes_caracteristicas(refeicao):
        nomes = []
        for g in GRUPOS_REFEICAO[refeicao]:
            nomes += [f"{g}:{s}" for s, _ in SUBTIPOS[g]] + [f"{g}:outro"]
        return nomes + ["frito", "energia/meta", "bem_estar", "viés"]

    def _caracteristicas(self, df, refeicao, metas):
        nomes = self.nomes_caracteristicas(refeicao)
        pos = {n: k for k, n in enumerate(nomes)}
        X = np.zeros((len(df), len(nomes)))
        for i, itens in enumerate(df.itens):
            for it in itens:
                X[i, pos[f"{it['grupo']}:{it['subtipo']}"]] = 1
            X[i, pos["frito"]] = float(any("frit" in sem_acento(it["alimento"]) for it in itens))
        X[:, pos["energia/meta"]] = df.energia_kcal / metas["energia_kcal"]
        X[:, pos["bem_estar"]] = df.bem_estar
        X[:, pos["viés"]] = 1
        return X

    # ---------------------------------------------------------------- 3. bandit
    def _modelo(self, refeicao):
        if refeicao not in self.modelos:
            d = len(self.nomes_caracteristicas(refeicao))
            self.modelos[refeicao] = (np.eye(d), np.zeros(d))
        return self.modelos[refeicao]

    def avaliar(self, combinacoes: pd.DataFrame, refeicao: str, metas: dict) -> pd.DataFrame:
        """Acrescenta motivo_veto, bem_estar e o vetor x a cada combinação."""
        df = combinacoes.copy()
        df.attrs = combinacoes.attrs
        df["motivo_veto"] = self._vetos(df, metas["sodio_mg_max"])
        df["bem_estar"] = self.bem_estar(df, metas)
        df["x"] = list(self._caracteristicas(df, refeicao, metas))
        return df

    @staticmethod
    def metade_de_cima_por_proteina(aprovadas):
        """A metade de cima do bem-estar DENTRO de cada tipo de proteína: um tipo inteiro (ex.: frango, com menos
        ferro que a carne de boi) não some da lista só por perder no bem-estar para os outros."""
        tipo_prot = aprovadas.itens.map(lambda it: next((i["subtipo"] for i in it if i["grupo"] == "proteina"), ""))
        return aprovadas[aprovadas.bem_estar >= aprovadas.bem_estar.groupby(tipo_prot).transform("median")]

    def tres_opcoes(self, combinacoes: pd.DataFrame, refeicao: str, metas: dict, politica: str = "bandit",
                    proteinas_do_dia=()):
        """Devolve (as 3 opções, resumo da avaliação). politica: bandit, fixa (só bem-estar) ou aleatoria.
        proteinas_do_dia: tipos de proteína (aves, boi, peixe...) já mostrados nas outras refeições do dia;
        se der, as opções trazem outros."""
        df = self.avaliar(combinacoes, refeicao, metas)
        aprovadas = df[df.motivo_veto.isna()]
        resumo = {"combinacoes": len(df), "vetadas": int(df.motivo_veto.notna().sum()),
                  "motivos_veto": df.motivo_veto.value_counts().head(5).to_dict()}
        if aprovadas.empty:
            resumo["saudaveis"] = 0
            return aprovadas, resumo
        ok = self.metade_de_cima_por_proteina(aprovadas)
        resumo["saudaveis"] = len(ok)
        X = np.stack(ok.x.to_numpy())
        if politica == "bandit":
            A, b = self._modelo(refeicao)
            Ainv = np.linalg.inv(A)
            nota = X @ (Ainv @ b) + self.alpha * np.sqrt(np.einsum("ij,ij->i", X @ Ainv, X)) \
                + self.lam * ok.bem_estar.to_numpy()
        elif politica == "fixa":
            nota = ok.bem_estar.to_numpy()
        else:
            nota = self.rng.random(len(ok))
        nota = (nota - self._penalidade_ver_menos(ok.itens) - self._penalidade_qualidade(ok.itens)
                + self._bonus_regional(ok.itens))
        ordem = np.argsort(-nota)
        cods = ok.codigos.to_numpy()
        tipo = lambda g: [next((i["subtipo"] for i in it if i["grupo"] == g), "") for it in ok.itens]
        item = lambda g: [next((i["codigo"] for i in it if i["grupo"] == g), "") for it in ok.itens]
        prot, carb = tipo("proteina"), item("carboidrato")
        ja_hoje = set(proteinas_do_dia)
        # embutido só entra na última passada (quando não há outra opção para completar as 3): a regra de
        # variedade abaixo vem antes da nota, e sem isso uma calabresa entra só por ser "outro tipo de proteína"
        embutido = np.array([any(EMBUTIDO.search(sem_acento(i["alimento"])) for i in it) for it in ok.itens])
        escolhidas: list[int] = []
        # variedade, do mais exigente ao menos: alimentos diferentes, proteína de outro tipo (e, antes de tudo,
        # de um tipo que não apareceu hoje), outro carboidrato
        for minimo, prot_dif, novo_hoje, carb_dif in (
                (2, True, True, True), (2, True, True, False), (2, True, False, True), (2, True, False, False),
                (2, False, False, True), (2, False, False, False), (1, False, False, False), (0, False, False, False)):
            for i in ordem:
                if len(escolhidas) == 3:
                    break
                if i in escolhidas or (novo_hoje and prot[i] in ja_hoje) or (embutido[i] and minimo > 0):
                    continue
                if all(len(cods[i] - cods[j]) >= minimo and (not prot_dif or prot[i] != prot[j])
                       and (not carb_dif or carb[i] != carb[j]) for j in escolhidas):
                    escolhidas.append(i)
        # uma das 3 é reservada para a novidade (um alimento sorteado pelo Montador), se houver alguma saudável:
        # sem isso o bandit tende a ficar no conhecido e nunca aprende sobre o resto da despensa
        novidade = np.array([any(i.get("novidade", False) for i in it) for it in ok.itens])
        if self.garantir_novidade and len(escolhidas) == 3 and not novidade[escolhidas].any() and novidade.any():
            outras = escolhidas[:2]
            for minimo in (2, 1, 0):
                i = next((i for i in ordem if novidade[i] and i not in outras
                          and all(len(cods[i] - cods[j]) >= minimo for j in outras)), None)
                if i is not None:
                    escolhidas = outras + [int(i)]
                    break
        opcoes = ok.iloc[escolhidas].copy()
        opcoes["nota"] = nota[escolhidas].round(3)
        opcoes["novidade"] = novidade[escolhidas]
        resumo["novidades_disponiveis"] = int(novidade.sum())
        return opcoes, resumo

    def registrar_escolha(self, refeicao: str, mostradas: pd.DataFrame, posicao_escolhida: int):
        """posicao_escolhida: 0, 1 ou 2 (a ordem em que as opções foram mostradas)."""
        A, b = self._modelo(refeicao)
        for k, x in enumerate(mostradas.x):
            A += np.outer(x, x)
            b += (1.0 if k == posicao_escolhida else 0.0) * x
        self.modelos[refeicao] = (A, b)

    def explicar(self, refeicao: str, top: int = 5):
        """O que o bandit aprendeu: os maiores e os menores pesos θ."""
        A, b = self._modelo(refeicao)
        th = pd.Series(np.linalg.solve(A, b), index=self.nomes_caracteristicas(refeicao)).drop("viés")
        return th.sort_values(ascending=False).head(top), th.sort_values().head(top)

    # ---------------------------------------------------------------- salvar e carregar por usuário
    def estado(self) -> dict:
        estado = {r: {"A": A.tolist(), "b": b.tolist()} for r, (A, b) in self.modelos.items()}
        conversa = [e for e in self.evitar.values() if e["origem"] == "conversa"]
        if conversa or self.ver_menos:
            estado[PREFERENCIAS] = {"evitar": [e["termo"] for e in conversa],
                                    "ver_menos": {t: v["nivel"] for t, v in self.ver_menos.items()}}
        return estado

    def carregar(self, estado: dict):
        estado = dict(estado or {})
        pedidos = estado.pop(PREFERENCIAS, None) or {}
        for t in pedidos.get("evitar", []):
            self.evitar_alimento(t, origem="conversa")
        for t, nivel in (pedidos.get("ver_menos") or {}).items():
            for _ in range(int(nivel)):
                self.preferir_menos(t)
        for r, m in estado.items():
            if r not in GRUPOS_REFEICAO:
                continue
            A, b = np.array(m["A"]), np.array(m["b"])
            if len(b) == len(self.nomes_caracteristicas(r)):        # ignora estado de versão antiga
                self.modelos[r] = (A, b)
