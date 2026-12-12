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
  * pratinho (almoço e jantar): os quatro quadrantes, cereais, proteínas (animais e vegetais), legumes e
    verduras, e a fruta de sobremesa.

No fim do dia (resumo_dia): quantos alimentos diferentes e de quantos grupos a pessoa consumiu nas refeições
escolhidas.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import pandas as pd

from .montador import nome_sem_preparo, sem_acento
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
SEM_DIZER = {"agua salgada", "agua doce"}         # o 2º pedaço não diz o alimento: usa o 3º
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


def resumo_refeicao(itens: list[dict], refeicao: str) -> dict:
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
    resumo = {"alimentos": [nome_curto(it["alimento"]) for it in itens], "grupos_alimentares": grupos,
              "n_grupos": len(grupos), "fontes": fontes, "destaques": nutrientes}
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


def resumo_dia(refeicoes: dict[str, list[dict]]) -> dict:
    """refeicoes: {refeição: itens da opção escolhida}. Quantos alimentos diferentes (pelo nome, sem preparo) e
    de quantos grupos alimentares."""
    alimentos, grupos = [], []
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
    mensagem = (f"Hoje você consumiu {n_a} {'alimento diferente' if n_a == 1 else 'alimentos diferentes'} de "
                f"{n_g} {'grupo alimentar' if n_g == 1 else 'grupos alimentares'}." if n_a else
                "Nenhuma refeição escolhida hoje ainda.")
    return {"n_alimentos": n_a, "n_grupos": n_g, "alimentos": alimentos, "grupos_alimentares": grupos,
            "refeicoes_consideradas": list(refeicoes), "mensagem": mensagem}
