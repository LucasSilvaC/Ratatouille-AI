"""
O que a pessoa vê: a refeição em grupos alimentares, fontes vegetais e animais, os nutrientes de destaque e o
pratinho de referência, SEM números de nutrientes (pedido das nutricionistas: sair da perspectiva quantitativa).

As contas continuam por dentro (o Montador ainda fecha energia e macronutrientes, e o Guardião ainda veta);
este módulo só decide o que é mostrado.

Para cada opção de refeição (resumo_refeicao):
  * grupos alimentares do Guia Alimentar (cereais, raízes e tubérculos, feijões, carnes e ovos, leites e queijos,
    legumes, verduras, frutas), sem repetir;
  * fontes: vegetal, animal ou as duas;
  * destaques: até 3 vitaminas e minerais de que a refeição é FONTE. Para cada nutriente n,
        fração_n = Σ_i (g_i / 100) · c_{i,n} / VDR_n
    com g_i as gramas do item, c_{i,n} o teor na TBCA por 100 g e VDR_n o valor diário de referência da ANVISA
    (IN 75/2020, Anexo II). A refeição é fonte de n quando fração_n ≥ FONTE_MIN (o critério de "fonte de" da
    rotulagem, 15% do VDR, aplicado à refeição). Entre os que passam, os 3 de maior fração. A fração não é
    mostrada: só o nome do nutriente. Teor desconhecido na TBCA conta como zero (nunca afirma fonte sem dado).
  * processamento (Guia Alimentar): a base da refeição são alimentos in natura ou minimamente processados?
    Quais são processados e quais são ultraprocessados (classificação NOVA da TBCA, coluna nova da despensa)?
  * cores (Embrapa Hortaliças, "Hortaliças em revista" n. 2, 2012, "cores e sabores"): as cores das frutas,
    legumes e verduras do prato (verde, amarelo-alaranjado, vermelho, roxo, branco) e o que cada uma traz;
  * pratinho (almoço e jantar): os quatro quadrantes do Guia Alimentar, cereais, proteínas (animais e
    vegetais), legumes e verduras, e a fruta de sobremesa.

No fim do dia (resumo_dia): quantos alimentos diferentes e de quantos grupos a pessoa consumiu nas refeições
escolhidas, as cores do dia e os marcadores de consumo alimentar do SUS (Sisvan, formulário para 2 anos ou
mais: saudáveis = feijão, frutas frescas, verduras e/ou legumes; não saudáveis = hambúrguer e/ou embutidos,
bebidas adoçadas, macarrão instantâneo/salgadinho/biscoito salgado, biscoito recheado/doces/guloseimas).
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

from .montador import ARQ_DESPENSA, nome_sem_preparo, sem_acento
from .restricoes import tipos_do_alimento

ARQ_MICRONUTRIENTES = Path(__file__).resolve().parent / "dados" / "micronutrientes.csv"

# ANVISA, IN 75/2020, Anexo II (VDR para rotulagem dos alimentos em geral)
VDR = {
    "vit_a_rae_mcg": 800, "vit_c_mg": 100, "vit_d_mcg": 15, "ferro_mg": 14, "zinco_mg": 11, "selenio_mcg": 60,
    "fosforo_mg": 700, "magnesio_mg": 420, "potassio_mg": 3500, "calcio_mg": 1000, "folato_mcg": 400,
    "vit_b12_mcg": 2.4,
}
NOME_NUTRIENTE = {
    "vit_a_rae_mcg": "vitamina A", "vit_c_mg": "vitamina C", "vit_d_mcg": "vitamina D", "ferro_mg": "ferro",
    "zinco_mg": "zinco", "selenio_mcg": "selênio", "fosforo_mg": "fósforo", "magnesio_mg": "magnésio",
    "potassio_mg": "potássio", "calcio_mg": "cálcio", "folato_mcg": "folato", "vit_b12_mcg": "vitamina B12",
}
FONTE_MIN = 0.15            # "fonte de": 15% do VDR (rotulagem), aqui por refeição
MAX_DESTAQUES = 3

# grupos alimentares (Guia Alimentar para a População Brasileira), na ordem em que aparecem no texto
CEREAIS, RAIZES, FEIJOES = "cereais", "raízes e tubérculos", "feijões e leguminosas"
CARNES_OVOS, LEITES = "carnes e ovos", "leites e queijos"
LEGUMES, VERDURAS, FRUTAS = "legumes", "verduras", "frutas"
ORDEM_GRUPOS = [CEREAIS, RAIZES, FEIJOES, CARNES_OVOS, LEITES, LEGUMES, VERDURAS, FRUTAS]
SUBTIPO_ANIMAL = {"aves": CARNES_OVOS, "boi": CARNES_OVOS, "porco": CARNES_OVOS, "peixe": CARNES_OVOS,
                  "ovo": CARNES_OVOS, "embutido": CARNES_OVOS, "leite": LEITES, "queijo": LEITES,
                  "iogurte": LEITES}
# pratinho de referência do almoço e do jantar: quadrante -> grupos alimentares que o ocupam
QUADRANTES = {"cereais": (CEREAIS, RAIZES), "proteinas": (FEIJOES, CARNES_OVOS, LEITES),
              "legumes": (LEGUMES,), "verduras": (VERDURAS,)}
NOME_QUADRANTE = {"cereais": "cereais (ou carboidrato)", "proteinas": "proteínas (vegetais e animais)",
                  "legumes": "legumes", "verduras": "verduras"}
REFEICOES_COM_PRATINHO = ("almoco", "jantar")

# ---------------------------------------------------------------- cores (Embrapa Hortaliças, 2012)
# só frutas, legumes e verduras. A ordem importa: a cor dita no nome ("cebola roxa", "pimentão vermelho") vem antes
# do alimento; o que não está aqui fica sem cor (nada é inventado).
VERDE, AMARELO, VERMELHO, ROXO, BRANCO = "verde", "amarelo-alaranjado", "vermelho", "roxo", "branco"
ORDEM_CORES = [VERDE, AMARELO, VERMELHO, ROXO, BRANCO]
REGRAS_COR = [
    (ROXO, r"\brox[ao]s?\b|berinjela|beterraba|acai|^uva|amora|jabuticaba|ameixa|figo|mirtilo"),
    (BRANCO, r"\bbranc[ao]s?\b"),
    (VERMELHO, (r"\bvermelh|tomate|melancia|morango|acerola|cereja|pitanga|framboesa|roma\b|rabanete|goiaba|"
               r"cranberry")),
    (AMARELO, (r"\bamarel|cenoura|abobora|moranga|jerimum|cabotia|melao|mamao|manga|laranja|tangerina|mexerica|"
              r"pessego|caqui|maracuja|abacaxi|banana|carambola|caju|pequi|buriti|nespera")),
    (VERDE, (r"\bverde\b|alface|rucula|agriao|couve(?!-flor)|brocolis|espinafre|acelga|chicoria|almeirao|escarola|"
            r"mostarda|taioba|ora-pro-nobis|vagem|abobrinha|chuchu|quiabo|pepino|jilo|maxixe|kiwi|abacate|limao|"
            r"ervilha|aspargo|bertalha|vinagreira|jambu|salsao|aipo|pimentao")),
    (BRANCO, r"cebola|couve-flor|alho|repolho|nabo|palmito|cogumelo|champignon|^coco"),
]
SOBRE_COR = {   # o que a cor traz, como a Embrapa resume (validar com as nutricionistas antes de mostrar)
    VERDE: "pró-vitamina A, luteína, vitaminas do complexo B, C e K, cálcio, ferro, magnésio e potássio",
    AMARELO: "pró-vitamina A, vitamina C, carotenoides e flavonoides",
    VERMELHO: "licopeno, vitamina C e ácidos fenólicos",
    ROXO: "antocianinas",
    BRANCO: "flavonoides, selênio e compostos sulfurados",
}
GRUPOS_COM_COR = ("legumes", "verduras", "fruta")

# ---------------------------------------------------------------- marcadores do consumo alimentar (Sisvan)
MARCADORES_SAUDAVEIS = ["feijão", "frutas frescas", "verduras e/ou legumes"]
MARCADORES_NAO_SAUDAVEIS = {
    "hambúrguer e/ou embutidos": r"hamburguer|linguica|salsich|presunto|mortadela|calabresa|salame|bacon|"
                                 r"apresuntado|nuggets|peito de peru|blanquet",
    "bebidas adoçadas": r"refrigerante|refresco|nectar|suco.*(adocad|c/ acucar|industrializ)|bebida.*(adocad|achocolat)",
    "macarrão instantâneo, salgadinhos de pacote ou biscoitos salgados": r"macarrao instantaneo|lamen|miojo|"
                                                                         r"salgadinho|chips|biscoito.*(salgado|agua e sal|cream cracker)",
    "biscoito recheado, doces ou guloseimas": r"biscoito.*(recheado|doce|maisena|maria)|\bdoce\b|chocolate|bala\b|"
                                              r"sorvete|pudim|brigadeiro|bolo\b|guloseima",
}


@lru_cache(maxsize=1)
def micronutrientes() -> pd.DataFrame:
    """Teor por 100 g (TBCA) das vitaminas e minerais de VDR, por código; vazio conta como zero."""
    t = pd.read_csv(ARQ_MICRONUTRIENTES, dtype={"codigo": str}).set_index("codigo")
    return t.reindex(columns=list(VDR)).fillna(0.0)


def _e_animal(alimento: str) -> bool:
    nome = sem_acento(nome_sem_preparo(alimento))
    return bool(tipos_do_alimento(nome)) or nome.startswith("ovo")


def grupo_alimentar(item: dict) -> tuple[str, str]:
    """(grupo alimentar, "vegetal" ou "animal") de um item da opção (grupo do Montador, subtipo e alimento)."""
    grupo, subtipo, alimento = item["grupo"], item.get("subtipo", ""), item.get("alimento", "")
    if grupo == "carboidrato":
        return (RAIZES if subtipo in ("raiz", "batata") else CEREAIS), "vegetal"
    if grupo == "leguminosa":
        return FEIJOES, "vegetal"
    if grupo == "legumes":
        return LEGUMES, "vegetal"
    if grupo == "verduras":
        return VERDURAS, "vegetal"
    if grupo == "fruta":
        return FRUTAS, "vegetal"
    # proteína
    if subtipo in SUBTIPO_ANIMAL:
        return SUBTIPO_ANIMAL[subtipo], "animal"
    if subtipo == "leguminosa" or not _e_animal(alimento):
        return FEIJOES, "vegetal"
    return CARNES_OVOS, "animal"


@lru_cache(maxsize=1)
def _nova() -> dict:
    """Grau de processamento (NOVA 1 a 4, TBCA) por código, da despensa."""
    d = pd.read_csv(ARQ_DESPENSA, usecols=["codigo", "nova"], dtype={"codigo": str}).dropna()
    return dict(zip(d.codigo, d.nova.astype(int), strict=False))


def processamento(itens: list[dict]) -> dict:
    """Os alimentos da opção por grau de processamento (NOVA): in natura ou minimamente processados (1 e 2; a
    TBCA põe aqui as preparações caseiras, como arroz com óleo e sal), processados (3) e ultraprocessados (4).
    Sem classificação, o alimento não entra em nenhuma lista."""
    nova = _nova()
    grupos = {"in_natura_ou_minimamente": [], "processados": [], "ultraprocessados": []}
    for it in itens:
        n = nova.get(it["codigo"])
        if n is None:
            continue
        chave = "in_natura_ou_minimamente" if n <= 2 else "processados" if n == 3 else "ultraprocessados"
        grupos[chave].append(nome_curto(it["alimento"]))
    classificados = sum(len(v) for v in grupos.values())
    grupos["base_in_natura"] = bool(classificados) and len(grupos["in_natura_ou_minimamente"]) * 2 >= classificados
    return grupos


def cor(item: dict) -> str | None:
    """A cor de uma fruta, legume ou verdura (Embrapa), pelo nome; None para os outros grupos ou sem regra."""
    if item["grupo"] not in GRUPOS_COM_COR:
        return None
    nome = sem_acento(item.get("alimento", ""))
    base = sem_acento(nome_sem_preparo(item.get("alimento", "")))
    for c, rx in REGRAS_COR:
        if re.search(rx, base) or (c in (ROXO, BRANCO, VERMELHO, AMARELO) and re.search(rx.split("|")[0], nome)):
            return c
    return None


def cores(itens: list[dict]) -> list[str]:
    achadas = {c for c in map(cor, itens) if c}
    return [c for c in ORDEM_CORES if c in achadas]


def destaques(itens: list[dict]) -> list[str]:
    """Até MAX_DESTAQUES vitaminas e minerais de que a refeição é fonte (fração do VDR ≥ FONTE_MIN), da maior
    fração para a menor. Só os nomes."""
    tabela = micronutrientes()
    total = pd.Series(0.0, index=list(VDR))
    for it in itens:
        if it["codigo"] in tabela.index:
            total += tabela.loc[it["codigo"]] * float(it["gramas"]) / 100
    fracao = total / pd.Series(VDR)
    fonte = fracao[fracao >= FONTE_MIN].sort_values(ascending=False)
    return [NOME_NUTRIENTE[n] for n in fonte.index[:MAX_DESTAQUES]]


def _lista(nomes: list[str]) -> str:
    return nomes[0] if len(nomes) == 1 else ", ".join(nomes[:-1]) + " e " + nomes[-1]


# nomes que sozinhos não dizem o alimento: levam o 2º pedaço da descrição ("Carne, boi, ..." -> "Carne (boi)")
NOME_GENERICO = {"carne", "peixe", "queijo", "leite", "pao", "farinha", "biscoito", "bolo", "suco", "bebida",
                 "salada", "crustaceo", "molusco"}
SEM_DIZER = {"agua salgada", "agua doce", "trigo"}         # o 2º pedaço não diz o alimento: usa o 3º
PREPARO = re.compile(r"^(cru|crua|crus|cozid|refogad|frit|assad|grelhad|drenad|ensopad|vapor|[cs]/|com |sem |"
                     r"inteir|sem casca|c/ casca|s/ casca|desnatad|integral$|polido|industrializad|caseir)")


def nome_curto(alimento: str) -> str:
    """O nome do alimento para a pessoa, com os acentos da TBCA e sem preparo nem nome científico
    ("Couve, manteiga, refogada (c/ óleo...)" -> "Couve"; "Carne, boi, patinho, grelhado" -> "Carne (boi)")."""
    partes = [p.strip() for p in re.split(r"[,(]", str(alimento)) if p.strip()]
    if not partes:
        return str(alimento)
    nome = partes[0]
    resto = [p for p in partes[1:] if sem_acento(p) not in SEM_DIZER]
    if sem_acento(nome) in NOME_GENERICO and resto and not PREPARO.match(sem_acento(resto[0])):
        nome = f"{nome} ({resto[0]})"
    return nome[:1].upper() + nome[1:]


def _regionais(itens: list[dict], regionais: dict | None) -> list[dict]:
    """Os alimentos regionais da opção: [{alimento, regiao}], sem repetir o nome."""
    saida, vistos = [], set()
    for it in itens:
        reg = (regionais or {}).get(it["codigo"])
        nome = nome_curto(it["alimento"])
        if reg and nome not in vistos:
            vistos.add(nome)
            saida.append({"alimento": nome, "regiao": reg})
    return saida


def _frase_regionais(regs: list[dict], comeco: str) -> str:
    """Uma região: "<começo> do Nordeste: maxixe e caju." Duas: "<começo>: maxixe (Nordeste) e pequi (Sul)."."""
    regioes = {r["regiao"] for r in regs}
    if len(regioes) == 1:
        return f"{comeco} do {regioes.pop()}: {_lista([r['alimento'] for r in regs])}."
    return f"{comeco}: {_lista([r['alimento'] + ' (' + r['regiao'] + ')' for r in regs])}."


def resumo_refeicao(itens: list[dict], refeicao: str, regionais: dict | None = None) -> dict:
    """O que a pessoa vê de uma opção: alimentos, grupos, fontes, destaques, pratinho e a mensagem. Sem números
    de nutrientes."""
    grupos, origens = [], set()
    for it in itens:
        g, o = grupo_alimentar(it)
        origens.add(o)
        if g not in grupos:
            grupos.append(g)
    grupos.sort(key=ORDEM_GRUPOS.index)
    nutrientes = destaques(itens)
    fontes = {"vegetal": "vegetal" in origens, "animal": "animal" in origens}
    palavra = "grupo alimentar" if len(grupos) == 1 else "grupos alimentares"
    texto = [f"Com essa refeição, você consome {len(grupos)} {palavra}: {_lista(grupos)}."]
    if fontes["vegetal"] and fontes["animal"]:
        texto.append("Ela contempla fontes vegetais e animais.")
    elif fontes["vegetal"]:
        texto.append("Todas as fontes são vegetais.")
    if nutrientes:
        texto.append(f"É fonte de {_lista(nutrientes)}.")
    proc = processamento(itens)
    if proc["base_in_natura"] and not proc["processados"] and not proc["ultraprocessados"]:
        texto.append("Todos os alimentos são in natura ou minimamente processados.")
    elif proc["base_in_natura"]:
        texto.append("A base da refeição são alimentos in natura ou minimamente processados.")
    if proc["ultraprocessados"]:
        ultra = proc["ultraprocessados"]
        texto.append(f"{'Um alimento é ultraprocessado' if len(ultra) == 1 else 'Alguns alimentos são ultraprocessados'}"
                     f": {_lista(ultra)}. O Guia Alimentar recomenda evitar ultraprocessados.")
    cs = cores(itens)
    if cs:
        texto.append(f"{'A cor' if len(cs) == 1 else 'As cores'} das frutas e hortaliças: {_lista(cs)}.")
    regs = _regionais(itens, regionais)
    if regs:
        texto.append(_frase_regionais(regs, "Alimento regional" if len(regs) == 1 else "Alimentos regionais"))
    resumo = {"alimentos": [nome_curto(it["alimento"]) for it in itens], "grupos_alimentares": grupos,
              "n_grupos": len(grupos), "fontes": fontes, "destaques": nutrientes, "processamento": proc,
              "cores": cs, "sobre_cores": {c: SOBRE_COR[c] for c in cs}, "regionais": regs}
    if refeicao in REFEICOES_COM_PRATINHO:
        pratinho = {q: [nome_curto(it["alimento"]) for it in itens if grupo_alimentar(it)[0] in gs]
                    for q, gs in QUADRANTES.items()}
        pratinho["sobremesa"] = [nome_curto(it["alimento"]) for it in itens if grupo_alimentar(it)[0] == FRUTAS]
        faltam = [NOME_QUADRANTE[q] for q in QUADRANTES if not pratinho[q]]
        resumo["pratinho"] = {**pratinho, "completo": not faltam}
        texto.append("O prato preenche os quatro quadrantes do pratinho de referência." if not faltam else
                     f"No pratinho de referência, falta {_lista(faltam)}.")
    resumo["mensagem"] = " ".join(texto)
    return resumo


def resumo_dia(refeicoes: dict[str, list[dict]], regionais: dict | None = None) -> dict:
    """refeicoes: {refeição: itens da opção escolhida}. Quantos alimentos diferentes (pelo nome, sem preparo) e
    de quantos grupos alimentares, as cores do dia e os marcadores do consumo alimentar do Sisvan."""
    alimentos, grupos = [], []
    todos = [it for itens in refeicoes.values() for it in itens]
    for itens in refeicoes.values():
        for it in itens:
            nome = nome_curto(it["alimento"])
            if nome not in alimentos:
                alimentos.append(nome)
            g = grupo_alimentar(it)[0]
            if g not in grupos:
                grupos.append(g)
    grupos.sort(key=ORDEM_GRUPOS.index)
    n_a, n_g = len(alimentos), len(grupos)
    if not n_a:
        return {"n_alimentos": 0, "n_grupos": 0, "alimentos": [], "grupos_alimentares": [], "cores": [], "regionais": [],
                "marcadores_saudaveis": [], "marcadores_nao_saudaveis": [], "refeicoes_consideradas": [],
                "mensagem": "Nenhuma refeição escolhida hoje ainda."}
    saudaveis = [m for m, tem in zip(MARCADORES_SAUDAVEIS, (
        FEIJOES in grupos and any(re.search(r"feijao", sem_acento(it["alimento"])) for it in todos),
        FRUTAS in grupos, LEGUMES in grupos or VERDURAS in grupos), strict=True) if tem]
    nao_saudaveis = [m for m, rx in MARCADORES_NAO_SAUDAVEIS.items()
                     if any(re.search(rx, sem_acento(nome_sem_preparo(it["alimento"]))) for it in todos)]
    cs = cores(todos)
    texto = [(f"Hoje você consumiu {n_a} {'alimento diferente' if n_a == 1 else 'alimentos diferentes'} de "
             f"{n_g} {'grupo alimentar' if n_g == 1 else 'grupos alimentares'}.")]
    if len(saudaveis) == len(MARCADORES_SAUDAVEIS):
        texto.append("Teve feijão, frutas frescas e verduras ou legumes, os três marcadores de alimentação "
                     "saudável do SUS.")
    else:
        faltou = [m for m in MARCADORES_SAUDAVEIS if m not in saudaveis]
        texto.append(f"Dos marcadores de alimentação saudável do SUS, faltou {_lista(faltou)}.")
    if nao_saudaveis:
        texto.append(f"Teve {_lista(nao_saudaveis)}, marcador{'es' if len(nao_saudaveis) > 1 else ''} de "
                     f"alimentação não saudável.")
    if cs:
        texto.append(f"Cores do dia: {_lista(cs)}.")
    regs = _regionais(todos, regionais)
    if regs:
        texto.append(_frase_regionais(regs, f"Você comeu {len(regs)} {'alimento regional' if len(regs) == 1 else 'alimentos regionais'}"))
    return {"n_alimentos": n_a, "n_grupos": n_g, "alimentos": alimentos, "grupos_alimentares": grupos,
            "cores": cs, "regionais": regs, "marcadores_saudaveis": saudaveis, "marcadores_nao_saudaveis": nao_saudaveis,
            "refeicoes_consideradas": list(refeicoes), "mensagem": " ".join(texto)}
