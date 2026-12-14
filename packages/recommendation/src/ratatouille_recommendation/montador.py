"""
Montador por ingredientes (sem receitas): monta as combinações de cada refeição do cronograma.

Para cada refeição, cada combinação tem um alimento de cada grupo:
    almoço e jantar        : proteína + carboidrato + leguminosa (feijão) + legumes + verduras + fruta
                             (os quatro quadrantes do pratinho de referência: cereais, proteínas, legumes e
                             verduras; e a fruta de sobremesa)
    café da manhã, lanches : carboidrato + proteína + fruta
O dia tem 3 refeições (café, almoço, jantar) ou 5 (com lanche da manhã e lanche da tarde); os dois lanches usam
os alimentos que a POF registra como lanche.
(O feijão tem grupo próprio no almoço e no jantar porque é assim que se come no Brasil: arroz E feijão E a
carne. Com o feijão no lugar da carne, o prato não chega à energia da refeição. Para tirar, é só remover
"leguminosa" de GRUPOS_REFEICAO.)
Os alimentos vêm da despensa (dados/despensa.csv). Em cada grupo, metade são os mais comidos naquela refeição e
região na POF 2017–2018 (camada "nucleo", com a porção típica de quem come aquilo) e metade é sorteada entre o
resto do núcleo e a camada "diversidade" (pratos e alimentos que a POF quase não registra: homus, falafel,
tofu...). Na proteína, os mais comidos são o mais comido de CADA tipo (aves, boi, peixe, ovo...), para as opções
não ficarem só em frango e carne de boi. Os nutrientes são os da TBCA (inclusive ferro e vitamina B12).

AS GRAMAS BATEM AS METAS DA DRI E RESPEITAM AS RESTRIÇÕES DO PRATO. Cada alimento começa na porção típica
da POF multiplicada pela ESCALA (energia da refeição / energia que essa refeição tem na POF para um adulto de
2.000 kcal, entre 0,6 e 1,6): um lanche de 10% do dia leva porções menores que o lanche típico. Depois:
  * frutas e legumes: se o prato tiver menos que a parte da refeição nos 400 g/dia da OMS (400 g × fração
    da refeição), essas porções crescem até atingir o mínimo (no máximo 1,75 vez);
  * proteína e carboidrato são multiplicados por fatores f_p e f_c (entre 0,5 e 1,75). A energia tem de
    ser exatamente a meta, e isso amarra f_p a f_c (uma reta). Cada restrição deixa só um intervalo de f_c:
      - f_p e f_c entre 0,5 e 1,75;
      - proteína entre o mínimo da DRI (o maior entre 0,8 g/kg e 10% da energia, na parte da refeição) e
        35% da energia;
      - carboidrato entre 45% e 65% da energia;
      - gordura entre 20% e 30% da energia (FAIXA_GORDURA da calculadora DRI, aplicada a cada refeição);
      - com faixas do Guardião (fichas revisadas), carboidrato e gordura usam as dele (metas["faixas_pct"]);
      - sódio até 1,25 × o limite da refeição (o mesmo limite da trava do Avaliador);
    Dentro do intervalo que sobra, f_c é escolhido para o CARBOIDRATO ficar perto da meta da refeição (60% da
    energia) sem que as porções fujam muito das típicas (PESO_PORCAO equilibra as duas coisas): o prato é
    montado em torno do carboidrato, e a proteína só precisa atingir o mínimo, em vez de crescer até o máximo.
    Se o intervalo é vazio, a combinação não serve e sai da lista.
As gramas são arredondadas de 5 em 5, e o prato é conferido de novo depois do arredondamento.
Se sobrarem menos de 20 combinações, o Montador relaxa em dois níveis e avisa no log: primeiro tira as faixas de
macronutrientes; se ainda nada couber, mantém só os limites das porções (a energia pode não fechar, e o
Avaliador ainda veta pelo sódio). Com faixas do Guardião (metas["faixas_do_guardiao"]) nada é relaxado: se nenhuma
combinação cabe nelas, a refeição fica sem opções seguras (SemOpcoesSeguras).
Restrições e "não gosta" da pessoa (vetar_item) são aplicados antes, para as contas valerem só para o que a
pessoa pode comer.

O Montador não escolhe nada: entrega TODAS as combinações com gramas e nutrientes. Quem veta, dá nota e
escolhe as 3 opções é o Avaliador (avaliador.py). A notação e a dedução das equações estão no README do pacote.
"""
from __future__ import annotations

import itertools
import re
import unicodedata
from pathlib import Path

import numpy as np
import pandas as pd

from .dri import FAIXA_CARBOIDRATO, FAIXA_GORDURA, FAIXA_PROTEINA
from .regionais import regionais_de
from .restricoes import tipos_do_alimento

ARQ_DESPENSA = Path(__file__).resolve().parent / "dados" / "despensa.csv"

# na ordem do dia
GRUPOS_REFEICAO = {
    "cafe_da_manha": ["carboidrato", "proteina", "fruta"],
    "lanche_da_manha": ["carboidrato", "proteina", "fruta"],
    "almoco": ["proteina", "carboidrato", "leguminosa", "legumes", "verduras", "fruta"],
    "lanche": ["carboidrato", "proteina", "fruta"],            # cronograma antigo de 4 refeições
    "lanche_da_tarde": ["carboidrato", "proteina", "fruta"],
    "jantar": ["proteina", "carboidrato", "leguminosa", "legumes", "verduras", "fruta"],
}
# a refeição da POF de onde vêm os alimentos (a despensa só tem um tipo de lanche)
REFEICAO_NA_DESPENSA = {"lanche_da_manha": "lanche", "lanche_da_tarde": "lanche"}
TOP_POR_GRUPO = {"leguminosa": 3, "legumes": 6, "verduras": 4}          # itens por grupo em cada refeição; os outros grupos usam top_por_grupo
# desses itens, quantos são os mais comidos (fixos); o resto é sorteado da cauda do núcleo e da diversidade
POPULARES = {"leguminosa": 2, "legumes": 3, "verduras": 2}              # os outros grupos usam metade de top_por_grupo
# no máximo quantos dos sorteados podem vir da camada de diversidade (TBCA fora da POF), por grupo. Os demais
# sorteados vêm da cauda do núcleo: alimentos que as pessoas comem naquela refeição e região, com porção da POF.
# A diversidade entra em todos os grupos com no máximo 1 item: falafel, tofu e lentilha na proteína e na
# leguminosa; inhame, pamonha e cuscuz no carboidrato; berinjela e aspargo nos legumes; cereja e graviola na fruta.
# O que não é prato (louro, casca de laranja, farelo) sai pelo faz_papel_no_grupo, e o prato que já traz carne,
# ave ou peixe (canelone de frango, escondidinho de camarão) sai fora da proteína (PRATO_COM_PROTEINA).
DIVERSIDADE_MAX = {"proteina": 1, "leguminosa": 1, "carboidrato": 1, "legumes": 1, "verduras": 1, "fruta": 1}
# verduras: folhas, flores e hastes (alface, couve, brócolis...). Na despensa (POF) elas estão no grupo "legumes";
# o Montador as separa pelo nome do alimento, para o prato ter os quatro quadrantes do pratinho de referência.
VERDURAS = re.compile(r"^(alface|rucula|agriao|couve(?!-de-bruxelas)|repolho|acelga|espinafre|almeirao|chicoria|"
                      r"escarola|mostarda|taioba|brocolis|couve-flor|aspargo|aipo|salsao|alho-poro|ora-pro-nobis|"
                      r"bertalha|vinagreira|cariru|jambu|serralha|endivia|radicchio|broto|catalonha|beldroega|"
                      r"folha|folhas|repolho roxo|mix de folhas|salada de folhas)\b")
PRATO_COM_PROTEINA = {"carne", "ave", "peixe", "frutos_do_mar"}
# no nome (sem a lista de ingredientes): arroz c/ feijão e arroz c/ ovo frito também ocupam dois grupos
PRATO_DE_DOIS_GRUPOS = re.compile(r"\bfeijao\b|lentilha|grao.de.bico|\bovos?\b|proteina de soja")
# um tipo de carboidrato abaixo desta fatia dos registros da POF (na refeição e região) não entra
FATIA_MINIMA_SUBTIPO = 0.05
GRUPOS_COM_FATIA_MINIMA = ("carboidrato",)
# tipos que só entram nas refeições principais. Na POF, arroz é 1% a 3% dos carboidratos do café da manhã, mas
# 3% a 13% dos do lanche (Norte e Nordeste): só a fatia mínima não o tiraria dos lanches.
REFEICOES_PRINCIPAIS = ("almoco", "jantar")
SO_NAS_REFEICOES_PRINCIPAIS = {"carboidrato": ("arroz", "massa")}
# não fazem o papel do grupo no prato: temperos, petiscos e itens que a POF registra na refeição mas que não fazem
# o papel do grupo (a pipoca, por exemplo, é o 2º carboidrato mais comido no lanche). Vale para a lista inteira,
# populares inclusive. Só olha o nome do alimento, sem o preparo (ver faz_papel_no_grupo).
# TEMPEROS: só quando são o próprio alimento (a 1ª palavra): "Alho, refogado" sai; "Carne, refogada (c/ alho)",
# "Pão de alho" e "Batata baroa (batata salsa)" ficam. NAO_FAZ_PAPEL: em qualquer palavra do nome.
TEMPEROS = re.compile(r"^(alho(?!-)|salsa|cebolinha|cheiro-verde|coentro|gengibre|oregano|manjericao|pimenta|"
                      r"louro|cominho|anis|canela|cravo|noz-moscada|colorau|urucum|cebola e alho|tomilho|alecrim|"
                      r"hortela|estragao|salvia|endro|curry|paprica|acafrao|curcuma|cardamomo)\b")
NAO_FAZ_PAPEL = re.compile(r"\b(pipoca|aveia|farelo|farinha|cevada|chia|casca|chips|salgadinho|snack|barra|picles|"
                           r"nestogeno)\b|\bpao,? de queijo\b")
CRU_SO_EM = {"legumes", "verduras", "fruta"}           # fora disso, alimento cru não entra (arroz cru, cereal cru)
GRUPOS_COM_REGIONAL = ("legumes", "verduras", "fruta")  # uma vaga sorteada vai para um alimento regional
NOMES_REFEICAO = {"cafe_da_manha": "Café da manhã", "lanche_da_manha": "Lanche da manhã", "almoco": "Almoço",
                  "lanche": "Lanche", "lanche_da_tarde": "Lanche da tarde", "jantar": "Jantar"}
FATOR_MIN, FATOR_MAX = 0.5, 1.75
KCAL_REFERENCIA = 2000                     # as porções típicas da POF são de um adulto médio
# parte do dia que cada refeição da POF costuma ter (o cronograma de 4 refeições, que segue a POF)
FRACAO_POF = {"cafe_da_manha": 0.20, "almoco": 0.35, "lanche": 0.15, "jantar": 0.30}
ESCALA_MIN, ESCALA_MAX = 0.6, 1.6
NUTRIENTES = ["energia_kcal", "proteina_g", "carboidrato_total_g", "lipidios_g", "fibra_g", "sodio_mg",
              "ferro_mg", "vit_b12_mcg"]
# faixas aceitáveis de macronutrientes, em fração da energia, e kcal por grama: AMDR da DRI para proteína e
# carboidrato; gordura entre 20% e 30% (FAIXA_GORDURA, pedido do nutricionista)
# (padrão; com faixas do Guardião, elas vêm nas metas da refeição: faixas_macro(metas))
FAIXAS_MACRO = {"proteina_g": (*FAIXA_PROTEINA, 4), "carboidrato_total_g": (*FAIXA_CARBOIDRATO, 4),
                "lipidios_g": (*FAIXA_GORDURA, 9)}


def faixas_macro(metas: dict) -> dict:
    """As faixas de macronutriente da refeição, {coluna: (mín, máx, kcal/g)}: as da calculadora DRI (que já
    trazem as do Guardião, em metas["faixas_pct"]) ou as padrão."""
    faixas = metas.get("faixas_pct") or {}
    return {c: (*faixas.get(c, (mn, mx)), kc) for c, (mn, mx, kc) in FAIXAS_MACRO.items()}
FLV_DIA_G = 400                            # OMS: pelo menos 400 g de frutas e hortaliças por dia
GRUPOS_FLV = ("legumes", "verduras", "fruta")
TOLERANCIA = 0.02                          # folga ao conferir um prato pronto (arredondamento de 5 g, trocas)
ENERGIA_TOLERANCIA = 0.05                  # depois do arredondamento de 5 g, energia a até 5% da meta
SODIO_VETO = 1.25                          # sódio até 1,25 × o limite da refeição (o Avaliador usa o mesmo)
# peso das porções típicas contra o carboidrato na meta: com 0,1, desviar 10% da meta de carboidrato custa o
# mesmo que mudar uma porção em 32%. Maior: porções mais perto das típicas; menor: carboidrato mais perto da meta.
PESO_PORCAO = 0.1
MIN_COMBINACOES = 20                       # com menos que isso, o Montador relaxa um nível

# subtipos: o que a pessoa pode gostar ou não (são as características que o bandit do Avaliador aprende)
SUBTIPOS = {
    "proteina": [("leguminosa", r"^feijao|lentilha|grao.de.bico|ervilha|(?<!oleo de )(?<!oleo )soja"),
                 ("aves", r"frango|galinha|peru"),
                 ("boi", r"\bboi\b|bovin|carne seca|charque|bife"), ("porco", r"porco|suin|pernil|lombo"),
                 ("peixe", r"peixe|sardinha|atum|camarao|pescad|tilapia|merluza"), ("ovo", r"^ovo"),
                 ("embutido", r"linguica|salsicha|presunto|mortadela|calabresa|salame"),
                 ("leite", r"^leite|bebida lactea|bebida vegetal"), ("queijo", r"queijo|requeijao"),
                 ("iogurte", r"iogurte|coalhada")],
    "carboidrato": [("arroz", r"^arroz"), ("massa", r"macarrao|massa"),
                    ("raiz", r"mandioca|aipim|macaxeira|inhame|cara\b|tapioca|farofa|beiju"),
                    ("batata", r"^batata"), ("pao", r"^pao|torrada|biscoito|bolo"),
                    ("milho", r"milho|cuscuz|polenta|fuba|pipoca"), ("aveia", r"aveia|granola|cereais")],
    "leguminosa": [("carioca", r"carioca"), ("preto", r"preto"), ("fradinho", r"fradinho|corda|macassar")],
    "legumes": [("folha_crua", r"alface|rucula|agriao|couve, crua|repolho, cru|acelga|chicoria"),
                ("cru", r"crua?\b|crua?,"), ("cozido", r"cozid|vapor|refogad|assad|drenad")],
    "verduras": [("flor", r"brocolis|couve-flor"), ("crua", r"crua?\b|crua?,|crus\b"),
                 ("cozida", r"cozid|vapor|refogad|assad|drenad")],
    "fruta": [("banana", r"^banana"), ("citrica", r"laranja|tangerina|mexerica|limao|abacaxi|acerola|ponka"),
              ("tropical", r"mamao|manga|melao|melancia|acai|goiaba|caju"), ("temperada", r"^maca|^pera|^uva|morango")],
}


# o que NÃO é um item do prato: sucos, doces, farinhas e amidos crus, molhos, pastas e temperos
FORA_DO_PRATO = re.compile(
    r"^suco|nectar|refresco|doce|compota|calda|geleia|cristalizad|desidratad|"
    r"^farinha, (trigo|milho)|^amido|^fecula|^polvilho|^fermento|cru(a)?, |\bcrua?$|in natura, cru|"
    r"^tempero|^molho|shoyu|^misso|^pasta|^extrato|^caldo|^creme de leite|^leite condensado|^manteiga|^margarina")
# cru vale para salada e fruta
CRU_OK = re.compile(r"^(alface|tomate|pepino|cenoura|repolho|rucula|agriao|cebola|pimentao|beterraba|"
                    r"couve|acelga|chicoria|almeirao|banana|maca|mamao|laranja|tangerina|manga|uva|pera|"
                    r"abacaxi|melancia|melao|goiaba|abacate|kiwi|morango|caju|acerola|ameixa|pessego|"
                    r"caqui|carambola|pitanga|jabuticaba|graviola|pinha|cupuacu|maracuja|limao|mexerica|acai|"
                    r"nabo|berinjela|abobrinha|cereja|abiu)")


def serve_no_prato(descricao):
    """Alimento que pode ser um item do prato (fruta e salada cruas valem; farinha crua e molho não)."""
    n = sem_acento(descricao)
    if CRU_OK.match(n):
        return not re.search(r"suco|doce|compota|calda|geleia|cristalizad|desidratad|frit", n)
    return not FORA_DO_PRATO.search(n)


def refeicao_na_despensa(refeicao):
    """A refeição da despensa (POF) que fornece os alimentos: lanche da manhã e da tarde usam o lanche."""
    return REFEICAO_NA_DESPENSA.get(refeicao, refeicao)


def proteina_minima(metas):
    """Mínimo de proteína da refeição pela DRI. Metas antigas (sem proteina_g_min) usam a meta."""
    return metas.get("proteina_g_min", metas["proteina_g"])


def sem_acento(t):
    return "".join(c for c in unicodedata.normalize("NFKD", str(t).lower()) if not unicodedata.combining(c))


# subtipos conferidos antes dos outros ("Ovo, galinha" é ovo, não ave). A ORDEM de SUBTIPOS não muda: ela é a
# ordem das características do bandit, e mudá-la embaralharia o que já foi aprendido e salvo.
PRIMEIRO = {"proteina": ["ovo"]}


def subtipo(grupo, descricao):
    n = sem_acento(descricao)
    lista = SUBTIPOS.get(grupo, [])
    lista = sorted(lista, key=lambda st: st[0] not in PRIMEIRO.get(grupo, []))
    for nome, rx in lista:
        if re.search(rx, n):
            return nome
    return "outro"


def separar_verduras(tabela: pd.DataFrame) -> pd.DataFrame:
    """Passa para o grupo "verduras" as folhas, flores e hastes que a despensa (POF) guarda em "legumes"."""
    if tabela.empty or "grupo" not in tabela:
        return tabela
    tabela = tabela.copy()
    e_verdura = (tabela.grupo == "legumes") & tabela.descricao.map(
        lambda x: bool(VERDURAS.match(sem_acento(nome_sem_preparo(x))))).astype(bool)
    tabela.loc[e_verdura, "grupo"] = "verduras"
    return tabela


class SemOpcoesSeguras(ValueError):
    """Nenhuma combinação respeita as restrições de segurança da pessoa nesta refeição. As restrições nunca
    são relaxadas para completar o cardápio (contrato Guardião → Planejador): o Planejador devolve um
    resultado explícito (sem_opcoes_seguras=True)."""


def nome_sem_preparo(descricao: str) -> str:
    """O nome do alimento sem o preparo: tira o que está entre parênteses ("refogado (c/ óleo, cebola e alho)") e
    o que vem depois de c/, s/, com e sem ("c/ casca", "com casca", "s/ sal")."""
    nome = sem_parenteses(descricao)
    nome = re.split(r"(?:,|\s)\s*(?:[cs]/|com|sem)\s", nome)[0]
    return re.sub(r"\s+", " ", nome).strip(" ,")


def sem_parenteses(descricao: str) -> str:
    """A descrição sem o que está entre parênteses (inclusive aninhados)."""
    nome = sem_acento(descricao)
    while True:                                     # parênteses aninhados: "(arroz para sushi (c/ vinagre...), ...)"
        menor = re.sub(r"\([^()]*\)", " ", nome)
        if menor == nome:
            break
        nome = menor
    return nome.split("(")[0]                       # um parêntese sem fechamento: o resto é preparo


def faz_papel_no_grupo(descricao: str, grupo: str) -> bool:
    """O alimento faz o papel do grupo num prato? Olha só o nome do alimento, sem o preparo (nome_sem_preparo)."""
    nome = nome_sem_preparo(descricao)
    if TEMPEROS.search(nome) or NAO_FAZ_PAPEL.search(nome):
        return False
    if grupo != "leguminosa" and re.search(r"\bsemente\b", nome):     # semente cozida de leguminosa é prato
        return False
    # cru olha a descrição inteira sem parênteses: em "Macarrão, c/ ovos, seco, cru" o cru vem depois do c/
    if grupo == "legumes" and re.search(r"\bfarofa\b", nome):            # farofa é carboidrato
        return False
    if grupo not in CRU_SO_EM and re.search(r"\bcrua?\b|\bcrus\b", sem_parenteses(descricao)):
        return False
    # prato de proteína que já traz o carboidrato (paella, yakisoba, frango c/ arroz): olha o nome inteiro
    if grupo == "proteina" and (re.search(r"\barroz\b|macarr", sem_acento(descricao)) or re.search(r"\bmassa\b", nome)):
        return False
    return True


class MontadorIngredientes:
    def __init__(self, despensa: pd.DataFrame | None = None, regiao: str = "Brasil", top_por_grupo: int = 8,
                 regiao_origem: str | None = None):
        """regiao: onde a pessoa mora; regiao_origem: de onde ela vem (opcional). Com as duas, os alimentos são
        cruzados: em cada grupo e refeição entram os mais comidos das DUAS regiões, intercalados pela posição na
        POF (o 1º de cada uma, depois o 2º de cada uma...); um alimento comum às duas aparece uma vez só."""
        d = despensa if despensa is not None else pd.read_csv(
            ARQ_DESPENSA, dtype={"nutriscore": str, "id_base": str}).fillna({"nutriscore": "", "id_base": ""})
        d = d.copy()
        for c in NUTRIENTES:                                    # despensa sem ferro/B12 (ex.: vinda da API)
            if c not in d:
                d[c] = 0.0
        if regiao not in set(d.regiao):
            regiao = "Brasil"                                   # região desconhecida: usa o Brasil inteiro
        if regiao_origem not in set(d.regiao) or regiao_origem == regiao:
            regiao_origem = None                                # sem origem (ou a mesma): só a região atual
        self.regiao, self.regiao_origem, self.top_por_grupo = regiao, regiao_origem, top_por_grupo
        regioes = [regiao] + ([regiao_origem] if regiao_origem else [])
        self.regionais = regionais_de(regioes)          # {código: região} dos alimentos regionais (regionais.py)
        camada = d.camada if "camada" in d else pd.Series("nucleo", index=d.index)
        d = separar_verduras(d)
        # núcleo das regiões, do mais comido ao menos comido (com duas, intercalado pela posição na POF)
        nucleo = d[(camada == "nucleo") & (d.regiao.isin(regioes))].copy()
        nucleo["_ordem_regiao"] = nucleo.regiao.map({r: k for k, r in enumerate(regioes)})
        nucleo = nucleo.sort_values(["rank", "_ordem_regiao"], kind="stable")
        self.d = nucleo.drop_duplicates(["refeicao", "grupo", "codigo"]).drop(columns="_ordem_regiao")
        # diversidade (Brasil): vem junto ou, se a despensa veio da API só com o núcleo, do arquivo local
        div = d[camada == "diversidade"]
        if div.empty and ARQ_DESPENSA.exists():
            local = pd.read_csv(ARQ_DESPENSA, dtype={"nutriscore": str, "id_base": str}) \
                .fillna({"nutriscore": "", "id_base": ""})
            div = local[local.camada == "diversidade"] if "camada" in local else local.iloc[:0]
        self.diversidade = separar_verduras(div[[c for c in self.d.columns if c in div.columns]].copy())
        for t in (self.d, self.diversidade):
            t["subtipo"] = [subtipo(g, n) for g, n in zip(t.grupo, t.descricao)]
        self.log: list[str] = []

    def _n(self, grupo):
        """(itens por grupo, quantos são populares)."""
        total = TOP_POR_GRUPO.get(grupo, self.top_por_grupo)
        return total, POPULARES.get(grupo, total // 2)

    def itens(self, refeicao, grupo, vetar_item=None, rng=None):
        """Os alimentos do grupo que o Montador combina nesta refeição.

        0. Tira o que não faz o papel do grupo num prato (NAO_FAZ_PAPEL: pipoca, temperos, farinha...) e o tipo
           de carboidrato que não é daquela refeição: arroz e macarrão só no almoço e no jantar, e um subtipo com
           menos de 5% dos registros da POF na refeição e região (ex.: batata no lanche do Sudeste) sai.
        1. Tira o que a pessoa não pode (vetar_item), da lista INTEIRA, antes de escolher: os vetados são
           repostos pelos seguintes, e o grupo continua cheio.
        2. Sem rng: os mais comidos da região (como antes). Na proteína, primeiro o mais comido de cada tipo
           (aves, boi, peixe, ovo...), depois o resto pela ordem da POF.
           Com rng: os POPULARES mais comidos (fixos) e o resto SORTEADO por subtipo (aves, peixe, leguminosa...):
           da cauda do núcleo (o que as pessoas comem naquela refeição e região) e até DIVERSIDADE_MAX itens da
           camada de diversidade (falafel, inhame, berinjela, cereja...), sem pratos que já trazem carne fora
           da proteína.
           Coluna novidade = sorteado.
        Se as regras esvaziam o grupo, devolve os mais comidos sem filtro: o Avaliador veta e explica."""
        total, n_pop = self._n(grupo)
        refeicao = refeicao_na_despensa(refeicao)
        no_prato = lambda t: t[t.descricao.map(lambda x: faz_papel_no_grupo(x, grupo)).astype(bool)] if len(t) else t
        nucleo = self.d[(self.d.refeicao == refeicao) & (self.d.grupo == grupo)]
        filtrado = self._so_tipos_da_refeicao(self._so_tipos_comuns(no_prato(nucleo), grupo), grupo, refeicao)
        nucleo = filtrado if len(filtrado) else nucleo                       # se esvaziar, fica como estava
        if nucleo.empty:                # a POF não registra o grupo nesta refeição e região (ex.: verduras):
            outras = self.d[(self.d.grupo == grupo) & (self.d.refeicao != refeicao)]     # as outras refeições
            outras = self._so_tipos_da_refeicao(no_prato(outras), grupo, refeicao)
            if len(outras):
                nucleo = outras.sort_values("vezes", ascending=False).drop_duplicates("codigo") \
                    if "vezes" in outras else outras.drop_duplicates("codigo")
        if vetar_item is not None:
            ok = nucleo[[not vetar_item(r) for _, r in nucleo.iterrows()]]
            if ok.empty:                 # ex.: vegano no café, onde as proteínas da POF são todas animais
                ok = self._do_grupo_em_outras_refeicoes(grupo, refeicao, vetar_item, no_prato)
            if ok.empty:
                return nucleo.head(total).assign(novidade=False).reset_index(drop=True)
            nucleo = ok
        if grupo == "proteina":         # variedade: o mais comido de cada tipo vem antes dos outros
            primeiros = nucleo.drop_duplicates("subtipo")
            nucleo = pd.concat([primeiros, nucleo.drop(primeiros.index)])
        if rng is None:
            return nucleo.head(total).assign(novidade=False).reset_index(drop=True)
        populares = nucleo.head(n_pop)
        cauda = nucleo.iloc[n_pop:]
        n_sortear = total - n_pop
        n_div = DIVERSIDADE_MAX.get(grupo, 0)
        div = self.diversidade.iloc[:0]
        if n_div:
            div = self.diversidade[(self.diversidade.refeicao == refeicao) & (self.diversidade.grupo == grupo)]
            div = self._so_tipos_da_refeicao(no_prato(div[~div.codigo.isin(nucleo.codigo)]), grupo, refeicao)
            if grupo != "proteina" and len(div):    # prato com carne (feijoada, canelone de frango) ocupa dois grupos
                div = div[[not (PRATO_COM_PROTEINA & tipos_do_alimento(sem_acento(x))) for x in div.descricao]]
            if grupo not in ("proteina", "leguminosa") and len(div):
                div = div[[not PRATO_DE_DOIS_GRUPOS.search(sem_parenteses(x)) for x in div.descricao]]
            if vetar_item is not None and len(div):
                div = div[[not vetar_item(r) for _, r in div.iterrows()]]
        # uma vaga para um alimento regional da região da pessoa (ou da de origem), em legumes, verduras e frutas
        da_reg = div.iloc[:0]
        if grupo in GRUPOS_COM_REGIONAL and self.regionais and n_sortear:
            reg = self._regionais_do_grupo(grupo, refeicao, no_prato, vetar_item)
            da_reg = self._sortear(reg[~reg.codigo.isin(populares.codigo)], 1, rng)
            n_sortear -= len(da_reg)
            if len(da_reg) and not da_reg.codigo.isin(self.d.codigo).all():   # veio da diversidade: conta no limite
                n_div = max(0, n_div - 1)
            cauda, div = cauda[~cauda.codigo.isin(da_reg.codigo)], div[~div.codigo.isin(da_reg.codigo)]
        # primeiro a diversidade (até n_div), depois a cauda do núcleo; se a cauda acabar, completa com a diversidade
        da_div = self._sortear(div, min(n_div, n_sortear), rng)
        da_cauda = self._sortear(cauda, n_sortear - len(da_div), rng)
        if len(da_div) + len(da_cauda) < n_sortear and len(div):
            resto = div[~div.codigo.isin(da_div.codigo)]
            da_div = pd.concat([da_div, self._sortear(resto, n_sortear - len(da_div) - len(da_cauda), rng)])
        t = pd.concat([populares.assign(novidade=False), da_reg.assign(novidade=True), da_cauda.assign(novidade=True),
                       da_div.assign(novidade=True)])
        return t.drop_duplicates("codigo").reset_index(drop=True)

    def _regionais_do_grupo(self, grupo, refeicao, no_prato, vetar_item):
        """Os alimentos regionais do grupo que a despensa tem (núcleo das regiões e diversidade), com porção da
        POF: primeiro os desta refeição, depois os das outras; sem os que a pessoa não pode."""
        fontes = [self.d, self.diversidade] if len(self.diversidade) else [self.d]
        t = pd.concat(fontes)
        t = t[(t.grupo == grupo) & t.codigo.isin(self.regionais)]
        if t.empty:
            return t
        t = self._so_tipos_da_refeicao(no_prato(t), grupo, refeicao)
        if len(t):                       # os mesmos filtros da diversidade: nada de prato com carne ou de dois grupos
            t = t[[not (PRATO_COM_PROTEINA & tipos_do_alimento(sem_acento(x)))
                   and not PRATO_DE_DOIS_GRUPOS.search(sem_parenteses(x)) for x in t.descricao]]
        if vetar_item is not None and len(t):
            t = t[[not vetar_item(r) for _, r in t.iterrows()]]
        if t.empty:
            return t
        t = t.assign(_outra=(t.refeicao != refeicao)).sort_values("_outra", kind="stable")
        return t.drop_duplicates("codigo").drop(columns="_outra")

    def _do_grupo_em_outras_refeicoes(self, grupo, refeicao, vetar_item, no_prato):
        """Quando as restrições tiram todo o grupo desta refeição: os alimentos permitidos do mesmo grupo nas
        outras refeições (e na camada de diversidade), dos mais comidos para os menos, sem repetir."""
        fontes = [self.d[(self.d.grupo == grupo) & (self.d.refeicao != refeicao)]]
        if len(self.diversidade):
            fontes.append(self.diversidade[self.diversidade.grupo == grupo])
        outros = pd.concat(fontes)
        outros = self._so_tipos_da_refeicao(no_prato(outros), grupo, refeicao)
        if outros.empty:
            return outros
        if "vezes" in outros:
            outros = outros.sort_values("vezes", ascending=False)
        outros = outros.drop_duplicates("codigo")
        return outros[[not vetar_item(r) for _, r in outros.iterrows()]]

    @staticmethod
    def _so_tipos_comuns(tabela, grupo):
        """Tira os subtipos com menos de FATIA_MINIMA_SUBTIPO dos registros da POF (na refeição e região)."""
        if grupo not in GRUPOS_COM_FATIA_MINIMA or tabela.empty or "vezes" not in tabela:
            return tabela
        fatia = tabela.groupby("subtipo").vezes.transform("sum") / max(float(tabela.vezes.sum()), 1.0)
        return tabela[fatia >= FATIA_MINIMA_SUBTIPO]

    @staticmethod
    def _so_tipos_da_refeicao(tabela, grupo, refeicao):
        """Tira os tipos que só cabem nas refeições principais (arroz e macarrão fora do café e dos lanches)."""
        so_principais = SO_NAS_REFEICOES_PRINCIPAIS.get(grupo, ())
        if tabela.empty or refeicao in REFEICOES_PRINCIPAIS or not so_principais:
            return tabela
        return tabela[~tabela.subtipo.isin(so_principais)]

    @staticmethod
    def _sortear(tabela, n, rng):
        """Sorteia n linhas passando pelos subtipos (aves, peixe, leguminosa...) em ordem sorteada, um alimento de
        cada por rodada, para os sorteados cobrirem tipos diferentes."""
        tabela = tabela.drop_duplicates("codigo").reset_index(drop=True)
        livre = np.ones(len(tabela), bool)
        escolhidos, fila = [], []
        while len(escolhidos) < n and livre.any():
            if not fila:
                fila = list(rng.permutation(sorted(tabela.subtipo[livre].unique())))
            st = fila.pop()                                              # primeiro o subtipo...
            cand = np.flatnonzero(livre & (tabela.subtipo == st).to_numpy())
            if not len(cand):
                continue
            k = int(cand[rng.integers(len(cand))])                       # ...depois um alimento dele
            escolhidos.append(k)
            livre[k] = False
        return tabela.iloc[escolhidos]

    # ---------------------------------------------------------------- combinações com gramas ajustadas
    def combinacoes(self, refeicao: str, metas: dict, vetar_item=None, nao_misturar=(), semente=None) -> pd.DataFrame:
        """metas: as da refeição vindas da calculadora DRI (energia_kcal, proteina_g, fibra_g, sodio_mg_max...).
        vetar_item: função (linha da despensa) -> motivo ou None, com as restrições e o "não gosta" da pessoa
        (o Cronograma passa a do Avaliador). Os alimentos vetados saem ANTES das contas, para que as
        restrições do prato sejam aplicadas só ao que a pessoa pode comer.
        nao_misturar: pares de tipos (TIPOS de restricoes.py, ex. ("carne", "laticinio")) que não podem estar no
        mesmo prato; as combinações que juntam um par saem antes das contas.
        semente: com um número, cada grupo leva os mais comidos e alguns alimentos sorteados (itens); a mesma
        semente dá os mesmos sorteados (o Cronograma usa pessoa, data e refeição).
        Devolve uma linha por combinação, com as gramas de cada item e os totais de nutrientes."""
        grupos = GRUPOS_REFEICAO[refeicao]
        rng = np.random.default_rng(semente) if semente is not None else None
        tabelas = [self.itens(refeicao, g, vetar_item, rng) for g in grupos]
        if any(t.empty for t in tabelas):
            raise SemOpcoesSeguras(f"nenhum alimento permitido para algum grupo de {refeicao} em {self.regiao} "
                                   "com as restrições da pessoa")
        idx = np.array(list(itertools.product(*[range(len(t)) for t in tabelas])))      # (n, grupos)
        codigos = np.column_stack([t.codigo.to_numpy()[idx[:, k]] for k, t in enumerate(tabelas)])
        distintos = np.array([len(set(c)) == len(c) for c in codigos])   # o mesmo alimento em 2 grupos: fora
        idx = idx[distintos]
        n_misturar = 0
        if nao_misturar:                                 # pares proibidos no mesmo prato (ex.: carne e laticínio)
            tipos = [[tipos_do_alimento(sem_acento(r["descricao"]), r) for _, r in t.iterrows()] for t in tabelas]
            junta = np.zeros(len(idx), bool)
            for u, w in nao_misturar:
                tem = {x: np.zeros(len(idx), bool) for x in (u, w)}
                for k, tk in enumerate(tipos):
                    for x in (u, w):
                        tem[x] |= np.array([x in s_ for s_ in tk], bool)[idx[:, k]]
                junta |= tem[u] & tem[w]
            n_misturar, idx = int(junta.sum()), idx[~junta]
            if not len(idx):
                raise SemOpcoesSeguras(f"nenhuma combinação para {refeicao} sem juntar {list(nao_misturar)}")
        # as porções da POF são de um adulto de 2.000 kcal, na refeição como a POF a registra (FRACAO_POF): um
        # lanche de 10% do dia (5 refeições) leva porções menores que o lanche típico; um almoço de 40% (3
        # refeições), maiores
        fracao_pof = FRACAO_POF.get(refeicao_na_despensa(refeicao), metas.get("fracao", 0.3))
        escala = float(np.clip(metas["energia_kcal"] / (fracao_pof * KCAL_REFERENCIA), ESCALA_MIN, ESCALA_MAX))
        porcao = escala * np.column_stack([t.porcao_g.to_numpy()[idx[:, k]] for k, t in enumerate(tabelas)])
        por100 = {c: np.column_stack([t[c].to_numpy()[idx[:, k]] for k, t in enumerate(tabelas)]) / 100
                  for c in NUTRIENTES}

        n_total = len(idx)
        ip, ic = grupos.index("proteina"), grupos.index("carboidrato")
        fixos = [k for k in range(len(grupos)) if k not in (ip, ic)]
        # frutas e legumes: no mínimo a parte da refeição nos 400 g/dia da OMS
        iflv = [k for k, g in enumerate(grupos) if g in GRUPOS_FLV]
        f_v = np.ones(n_total)
        if iflv:
            g_flv = porcao[:, iflv].sum(1)
            f_v = np.maximum(1, FLV_DIA_G * metas.get("fracao", 0.3) / np.maximum(g_flv, 1e-6))
            porcao[:, iflv] *= np.minimum(f_v, FATOR_MAX)[:, None]
        ok_flv = f_v <= FATOR_MAX + 1e-9

        # nível 1: todas as restrições; 2: sem as faixas de macronutrientes (o resto vale);
        # 3: só os limites dos fatores
        nivel = 0
        sem_relaxar = bool(metas.get("faixas_do_guardiao"))
        if sem_relaxar:
            f = faixas_macro(metas)
            faixas_txt = ", ".join(f"{nome} {100 * f[c][0]:.0f}–{100 * f[c][1]:.0f}%" for c, nome in
                                   (("carboidrato_total_g", "carboidrato"), ("lipidios_g", "gordura")))
        for nivel, macros in ((1, True), (2, False)):
            lo, hi, alvo = self._intervalo_fc(grupos, porcao, por100, metas, macros=macros)
            viavel = ok_flv & (lo <= hi)
            if sem_relaxar:
                if not viavel.any():
                    raise SemOpcoesSeguras(f"nenhuma combinação de {refeicao} cabe nas faixas de macronutrientes "
                                           f"do Guardião ({faixas_txt}); as faixas não são relaxadas")
                break
            if viavel.sum() >= min(MIN_COMBINACOES, n_total):
                break
        else:
            nivel = 3
            lo, hi = np.full(n_total, FATOR_MIN), np.full(n_total, FATOR_MAX)
            viavel = np.ones(n_total, bool)
        fc = np.clip(alvo, lo, hi)                       # carboidrato o mais perto possível da meta
        kcal = por100["energia_kcal"] * porcao
        resto = metas["energia_kcal"] - kcal[:, fixos].sum(1)
        fp = (resto - fc * kcal[:, ic]) / np.maximum(kcal[:, ip], 1e-6)
        if nivel == 3:
            fp = np.clip(fp, FATOR_MIN, FATOR_MAX)      # aqui a energia pode não fechar
        fator = np.ones_like(porcao)
        fator[:, ip], fator[:, ic] = fp, fc
        gramas = np.maximum(np.round(porcao * fator / 5) * 5, 5)

        descartadas = {"nao_misturar": n_misturar,
                       "frutas_e_legumes": int((~ok_flv).sum()) if nivel < 3 else 0,
                       "faixas": int((ok_flv & ~(lo <= hi)).sum()) if nivel < 3 else 0}
        idx, gramas = idx[viavel], gramas[viavel]
        por100 = {c: v[viavel] for c, v in por100.items()}
        # confere de novo depois do arredondamento de 5 g (em porções pequenas ele pode tirar o prato da faixa)
        passa = np.ones(len(idx), bool)
        if nivel < 3:
            tot = {c: (por100[c] * gramas).sum(1) for c in NUTRIENTES}
            g_flv = gramas[:, iflv].sum(1) if iflv else None
            passa = self._respeita(tot, g_flv, metas, macros=(nivel == 1))
            if not passa.any():                          # o arredondamento derrubou todas: mantém
                if sem_relaxar:
                    raise SemOpcoesSeguras(f"nenhuma combinação de {refeicao} cabe nas faixas de macronutrientes "
                                           f"do Guardião ({faixas_txt}) depois de arredondar as porções")
                passa[:] = True
        descartadas["arredondamento"] = int((~passa).sum())
        idx, gramas = idx[passa], gramas[passa]
        por100 = {c: v[passa] for c, v in por100.items()}
        totais = {c: (por100[c] * gramas).sum(1) for c in NUTRIENTES}
        registros = [t.to_dict("records") for t in tabelas]
        linhas = []
        for n, combo in enumerate(idx):
            itens = []
            for k, g in enumerate(grupos):
                r = registros[k][combo[k]]
                itens.append({"grupo": g, "codigo": r["codigo"], "alimento": r["descricao"],
                              "gramas": float(gramas[n, k]), "porcao_tipica_g": float(r["porcao_g"]),
                              "subtipo": r["subtipo"], "id_base": r["id_base"],
                              "novidade": bool(r.get("novidade", False))})
            linhas.append(itens)
        df = pd.DataFrame({"itens": linhas})
        for c in NUTRIENTES:
            df[c] = totais[c].round(1)
        df["desvio_energia"] = (df.energia_kcal / metas["energia_kcal"] - 1).round(3)
        df["codigos"] = [frozenset(i["codigo"] for i in it) for it in linhas]
        df["codigos_ordem"] = [tuple(i["codigo"] for i in it) for it in linhas]
        # tabela dos itens desta refeição (um por alimento): o Avaliador usa para a trava
        df.attrs["itens"] = pd.concat(tabelas).drop_duplicates("codigo").set_index("codigo")
        # atributos por item que o Avaliador usa (trava e qualidade)
        for col in [c for c in self.d.columns if c.startswith(("alergeno_", "dieta_"))] + ["nova"]:
            df[col] = list(np.column_stack([t[col].to_numpy()[idx[:, k]] for k, t in enumerate(tabelas)]))
        df["nutriscore"] = list(np.column_stack([t.nutriscore.to_numpy()[idx[:, k]] for k, t in enumerate(tabelas)]))
        df.attrs["escala"] = round(escala, 2)
        df.attrs["descartadas"] = descartadas
        df.attrs["nivel_restricoes"] = nivel
        aviso = {2: " — AVISO: poucas cabiam nas faixas de macronutrientes; faixas relaxadas",
                 3: " — AVISO: poucas fechavam a energia com proteína e sódio; só os limites das porções valem"}
        self.log.append(f"{refeicao}: {len(df)} de {n_total} combinações respeitam as restrições "
                        f"({' × '.join(str(len(t)) for t in tabelas)}), porções × {escala:.2f}"
                        + aviso.get(nivel, ""))
        return df

    @staticmethod
    def _intervalo_fc(grupos, porcao, por100, metas, macros=True):
        """Intervalo [lo, hi] de f_c em que todas as restrições valem, com a energia exatamente na meta.
        Com energia fixa, f_p = (resto − f_c·e_c) / e_p; então cada nutriente do prato é a + b·f_c, e cada
        faixa [L, U] vira um intervalo de f_c. Devolve também o f_c que põe o carboidrato do prato na meta da
        refeição (sem meta de carboidrato, o que deixaria f_p = 1)."""
        ip, ic = grupos.index("proteina"), grupos.index("carboidrato")
        fixos = [k for k in range(len(grupos)) if k not in (ip, ic)]
        eps = 1e-6
        E = metas["energia_kcal"]
        kcal = por100["energia_kcal"] * porcao
        e_p, e_c = np.maximum(kcal[:, ip], eps), np.maximum(kcal[:, ic], eps)
        resto = E - kcal[:, fixos].sum(1)
        n = len(resto)
        lo = np.full(n, FATOR_MIN)
        hi = np.full(n, FATOR_MAX)
        lo = np.maximum(lo, (resto - FATOR_MAX * e_p) / e_c)          # f_p <= 1,75
        hi = np.minimum(hi, (resto - FATOR_MIN * e_p) / e_c)          # f_p >= 0,5
        p_min = proteina_minima(metas)
        faixas = {"proteina_g": (p_min, np.inf)}
        if "sodio_mg_max" in metas:
            faixas["sodio_mg"] = (-np.inf, SODIO_VETO * metas["sodio_mg_max"])
        if macros:
            faixas.update({c: (mn * E / kc, mx * E / kc) for c, (mn, mx, kc) in faixas_macro(metas).items()})
            faixas["proteina_g"] = (max(p_min, faixas["proteina_g"][0]), faixas["proteina_g"][1])
        for c, (L, U) in faixas.items():
            nut = por100[c] * porcao
            a = nut[:, fixos].sum(1) + nut[:, ip] * resto / e_p
            b = nut[:, ic] - nut[:, ip] * e_c / e_p
            with np.errstate(divide="ignore", invalid="ignore"):
                b_seguro = np.where(b == 0, 1, b)
                l1 = np.where(b > 0, (L - a) / b_seguro, np.where(b < 0, (U - a) / b_seguro, -np.inf))
                h1 = np.where(b > 0, (U - a) / b_seguro, np.where(b < 0, (L - a) / b_seguro, np.inf))
            fora = (b == 0) & ((a < L) | (a > U))
            lo, hi = np.maximum(lo, l1), np.minimum(hi, h1)
            hi = np.where(fora, -np.inf, hi)
        alvo = (resto - e_p) / e_c                                    # f_p = 1
        if metas.get("carboidrato_g"):
            # carboidrato do prato a + b·f_c perto da meta M, sem fugir das porções típicas: minimiza
            #   J(f_c) = ((a + b·f_c − M) / M)² + μ·(f_c − 1)² + μ·(f_p − 1)²,   f_p = p0 + p1·f_c
            # (quadrática em f_c; o mínimo tem fórmula fechada, depois é cortado no intervalo [lo, hi])
            M, mu = metas["carboidrato_g"], PESO_PORCAO
            nut = por100["carboidrato_total_g"] * porcao
            a = nut[:, fixos].sum(1) + nut[:, ip] * resto / e_p
            b = nut[:, ic] - nut[:, ip] * e_c / e_p
            p0, p1 = resto / e_p, -e_c / e_p
            alvo = (b * (M - a) / M ** 2 + mu * (1 - p1 * (p0 - 1))) / (b ** 2 / M ** 2 + mu * (1 + p1 ** 2))
        return lo, hi, alvo

    @staticmethod
    def _respeita(tot, g_flv, metas, macros=True):
        """Quais pratos prontos respeitam as restrições (com folga de 2% por causa do arredondamento)."""
        E = np.maximum(tot["energia_kcal"], 1e-6)
        ok = np.abs(E / metas["energia_kcal"] - 1) <= ENERGIA_TOLERANCIA     # porções pequenas (lanche)
        ok &= tot["proteina_g"] >= (1 - TOLERANCIA) * proteina_minima(metas)
        if macros:
            for c, (mn, mx, kc) in faixas_macro(metas).items():
                frac = kc * tot[c] / E
                ok &= (frac >= mn - TOLERANCIA) & (frac <= mx + TOLERANCIA)
        if g_flv is not None:
            ok &= g_flv >= (1 - TOLERANCIA) * FLV_DIA_G * metas.get("fracao", 0.3) - 5
        if "sodio_mg_max" in metas:                     # sem folga: acima disso o Avaliador veta
            ok &= tot["sodio_mg"] <= SODIO_VETO * metas["sodio_mg_max"]
        return ok

    @staticmethod
    def fora_das_restricoes(linha: pd.Series, metas: dict) -> str:
        """Confere um prato pronto (ex.: depois de uma troca pelo SOM). Devolve "" se respeita as
        restrições do Montador, ou o motivo. Usa uma folga de 2% por causa do arredondamento."""
        E = float(linha["energia_kcal"]) or 1.0
        # (os totais da tabela vêm arredondados a 0,1; a folga extra de 0,05 g / 0,1% evita falso alarme)
        if float(linha["proteina_g"]) < (1 - TOLERANCIA) * proteina_minima(metas) - 0.05:
            return "proteína abaixo do mínimo da DRI"
        for c, (mn, mx, kc) in faixas_macro(metas).items():
            frac = kc * float(linha[c]) / E
            if frac < mn - TOLERANCIA - 0.001 or frac > mx + TOLERANCIA + 0.001:
                nome = {"proteina_g": "proteína", "carboidrato_total_g": "carboidrato", "lipidios_g": "gordura"}[c]
                return f"{nome} fora da faixa ({100 * frac:.0f}% da energia; aceito {100 * mn:.0f}–{100 * mx:.0f}%)"
        flv = sum(i["gramas"] for i in linha["itens"] if i["grupo"] in GRUPOS_FLV)
        minimo = FLV_DIA_G * metas.get("fracao", 0.3)
        if any(i["grupo"] in GRUPOS_FLV for i in linha["itens"]) and flv < (1 - TOLERANCIA) * minimo - 5:
            return f"frutas e legumes abaixo do mínimo ({flv:.0f} g; mínimo {minimo:.0f} g)"
        return ""

    # ---------------------------------------------------------------- uma combinação montada à mão (troca pelo SOM)
    @staticmethod
    def montar_linha(itens: list[dict], tabela: pd.DataFrame, metas: dict) -> pd.DataFrame:
        """Uma combinação no mesmo formato de combinacoes(), a partir de itens já com gramas.
        tabela: alimentos da TBCA indexados pelo código (nutrientes por 100 g, alérgenos, dietas, NOVA...)."""
        cods = [i["codigo"] for i in itens]
        t = tabela.loc[cods]
        g = np.array([i["gramas"] for i in itens], dtype=float)
        linha = {"itens": [itens]}
        for c in NUTRIENTES:
            linha[c] = [round(float((t[c].fillna(0).to_numpy() / 100 * g).sum()), 1)]
        df = pd.DataFrame(linha)
        df["desvio_energia"] = (df.energia_kcal / metas["energia_kcal"] - 1).round(3)
        df["codigos"] = [frozenset(cods)]
        df["codigos_ordem"] = [tuple(cods)]
        for col in [c for c in t.columns if c.startswith(("alergeno_", "dieta_"))] + ["nova", "nutriscore"]:
            df[col] = [t[col].to_numpy()]
        df.attrs["itens"] = t
        return df
