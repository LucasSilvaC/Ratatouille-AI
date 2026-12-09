"""
Calculadora DRI: metas de energia e macronutrientes do dia e de cada refeição, para adultos.

É a mesma base da calculadora do USDA (https://www.nal.usda.gov/human-nutrition-and-food-safety/dri-calculator):
as Dietary Reference Intakes das National Academies.

  * Energia, dois métodos (parâmetro `metodo`):
      - "eer2023" (padrão): equações de gasto energético total (EER) de 2023, uma por sexo e nível de
        atividade (National Academies, "Dietary Reference Intakes for Energy", 2023, Tabela S-1).
      - "anjos": método fatorial ajustado para brasileiros. Gasto do dia = TMB x NAF, com a TMB
        (taxa metabólica basal, o gasto em repouso) pela equação de Anjos, Wahrlich e Vasconcellos (2013),
        feita com adultos de Niterói, e o NAF (nível de atividade física) escolhido dentro das faixas
        do relatório FAO/OMS/UNU de 2004. As equações internacionais tendem a superestimar a TMB de
        brasileiros; esta dá valores menores.
    Idade em anos, altura em cm, peso em kg, resultado em kcal/dia. Os dois valores saem em
    dia["energia_por_metodo"], para comparar.
  * Carboidrato: RDA de 130 g/dia; AMDR de 45% a 65% da energia. É a meta em torno da qual o prato é
    montado (60% da energia), como pediu o nutricionista do projeto.
  * Proteína: RDA de 0,8 g/kg/dia; AMDR de 10% a 35% da energia. Planejamos para ATINGIR o mínimo (o maior
    entre 0,8 g/kg e 10% da energia), não para chegar ao máximo; a referência é 15% da energia.
  * Gordura: entre 20% e 30% da energia (a AMDR da DRI vai até 35%; o nutricionista do projeto pediu teto de
    30%), com referência em 25%.
  * Ferro: RDA de 8 mg/dia (homens e mulheres de 51 anos ou mais) e 18 mg/dia (mulheres de 19 a 50 anos);
    1,8 vez isso para vegetarianos e veganos, porque o ferro das plantas é menos absorvido (IOM, 2001).
    Limite superior (UL) de 45 mg/dia.
  * Vitamina B12: RDA de 2,4 µg/dia (IOM, 1998). Ela só existe em alimentos de origem animal: para
    veganos, o Planejador avisa que a meta depende de alimento fortificado ou suplemento.
  * Fibra: AI de 14 g a cada 1.000 kcal.
  * Sódio: reduzir se passar de 2.300 mg/dia (CDRR, 2019).
  * Água total: AI de 3,7 L (homens) e 2,7 L (mulheres).
  * Gordura saturada e açúcar de adição abaixo de 10% da energia: vêm das Dietary Guidelines for Americans
    e do Guia Alimentar, não das DRI (a calculadora do USDA não traz esses limites).

Atividade física: categoria (`atividade`) ou PAL contínuo (`pal`, de 1,40 a 2,40, como o Guardião envia).
  * Com PAL, o método padrão é Anjos: energia = TMB × PAL, sem arredondar o PAL para uma categoria.
  * A EER 2023 só tem coeficientes por categoria: com PAL e metodo="eer2023", o PAL é enquadrado na categoria
    da DRI (pouco ativo 1,40–1,59; ativo 1,60–1,89; muito ativo 1,90–2,49) e isso sai nos avisos.

Fora do escopo (devolve ForaDoEscopo, e o app deve encaminhar para um profissional):
  menores de 18 anos, gestantes e lactantes. Aos 18 anos (decisão do produto, contrato com o Guardião) usamos as
  equações e as RDA de adultos, com um aviso: a DRI ainda trata essa idade como adolescência. Pessoas abaixo do peso ou com obesidade recebem as metas,
  mas com um aviso, porque as equações estimam a energia para MANTER o peso atual.

Uso:
    from ratatouille_recommendation.dri import calcular_dri
    calcular_dri(sexo="F", idade=30, altura_cm=165, peso_kg=62, atividade="pouco_ativo")
    calcular_dri(sexo="F", idade=30, altura_cm=165, peso_kg=62, atividade="pouco_ativo", metodo="anjos")
    calcular_dri(sexo="F", idade=30, altura_cm=165, peso_kg=62, atividade="pouco_ativo", refeicoes_por_dia=3)
    calcular_dri(sexo="F", idade=30, altura_cm=165, peso_kg=62, pal=1.62)      # PAL contínuo (Guardião)
"""
from __future__ import annotations

# (constante, idade, altura_cm, peso_kg) — Tabela S-1, adultos de 19 anos ou mais
EER_2023 = {
    ("M", "inativo"):     (753.07, -10.83, 6.50, 14.10),
    ("M", "pouco_ativo"): (581.47, -10.83, 8.30, 14.94),
    ("M", "ativo"):       (1004.82, -10.83, 6.52, 15.91),
    ("M", "muito_ativo"): (-517.88, -10.83, 15.61, 19.11),
    ("F", "inativo"):     (584.90, -7.01, 5.72, 11.71),
    ("F", "pouco_ativo"): (575.77, -7.01, 6.60, 12.14),
    ("F", "ativo"):       (710.25, -7.01, 6.54, 12.34),
    ("F", "muito_ativo"): (511.83, -7.01, 9.07, 12.56),
}
ATIVIDADES = ("inativo", "pouco_ativo", "ativo", "muito_ativo")

# TMB de Anjos et al. (2013), em kcal/dia: (constante, peso_kg, altura_cm, idade).
# ATENÇÃO: o artigo original rotulou estes coeficientes como kJ/dia; a errata (Public Health Nutr 16(8):1526)
# corrigiu: estes são os valores em kcal/dia.
TMB_ANJOS = {
    "M": (-450.5, 9.99, 7.14, -2.79),
    "F": (-814.3, 8.95, 8.87, -0.70),
}
# NAF (quantas vezes a TMB a pessoa gasta no dia). Escolha nossa dentro das faixas do relatório
# FAO/OMS/UNU de 2004: sedentário 1,40-1,69; ativo 1,70-1,99; vigoroso 2,00-2,40.
NAF = {"inativo": 1.40, "pouco_ativo": 1.55, "ativo": 1.75, "muito_ativo": 2.00}
# PAL contínuo (Guardião): de 1,40 a 2,40, em passos de 0,01
PAL_MIN, PAL_MAX = 1.40, 2.40
# categorias de PAL da DRI (IOM 2005; NASEM 2023), para enquadrar um PAL contínuo na EER 2023
PAL_CATEGORIA_EER = ((1.40, "inativo"), (1.60, "pouco_ativo"), (1.90, "ativo"), (float("inf"), "muito_ativo"))
ALIASES_ATIVIDADE = {"sedentario": "inativo"}       # rótulo usado pelo Guardião
IDADE_MINIMA = 18
METODOS = ("eer2023", "anjos")

# como a energia do dia se divide entre as refeições, para 3 ou 5 refeições por dia (cada uma soma 1).
# Refeições principais (almoço e jantar) com 30% a 40% da energia e café da manhã com 20% a 25%, perto das
# faixas do Programa de Alimentação do Trabalhador (principais 30–40%, menores 15–20%); com 5 refeições,
# os dois lanches dividem o que seria um lanche só. 4 refeições é o cronograma antigo, mantido por compatibilidade.
REPARTICOES = {
    3: {"cafe_da_manha": 0.25, "almoco": 0.40, "jantar": 0.35},
    4: {"cafe_da_manha": 0.20, "almoco": 0.35, "lanche": 0.15, "jantar": 0.30},
    5: {"cafe_da_manha": 0.20, "lanche_da_manha": 0.10, "almoco": 0.30, "lanche_da_tarde": 0.10, "jantar": 0.30},
}
REFEICOES_POR_DIA = 5                       # padrão
REPARTICAO = REPARTICOES[REFEICOES_POR_DIA]

# metas usadas para PLANEJAR (dentro das faixas): 60% carboidrato (a âncora do prato), 15% proteína, 25% gordura
ALVO_CARBOIDRATO, ALVO_PROTEINA, ALVO_GORDURA = 0.60, 0.15, 0.25
FAIXA_GORDURA = (0.20, 0.30)                # fração da energia (pedido do nutricionista; a AMDR vai até 0,35)
FAIXA_CARBOIDRATO = (0.45, 0.65)            # AMDR
FAIXA_PROTEINA = (0.10, 0.35)               # AMDR
# Faixas que o Guardião pode mandar (de fichas revisadas): têm de caber na AMDR da DRI. Fora disso o plano precisa
# de um profissional, e a entrada é recusada.
LIMITES_FAIXAS = {"carboidrato": (0.45, 0.65), "gordura": (0.20, 0.35)}


def faixas_do_plano(faixas_pct: dict | None = None) -> dict:
    """As faixas de carboidrato e gordura (fração da energia) do plano: as padrão ou as que vieram do Guardião.
    faixas_pct: {"carboidrato": (mín, máx), "gordura": (mín, máx)}, em fração; cada uma é opcional e substitui a
    padrão daquele macronutriente. ValueError se uma faixa não é (mín < máx) dentro de LIMITES_FAIXAS."""
    faixas = {"carboidrato": FAIXA_CARBOIDRATO, "gordura": FAIXA_GORDURA}
    for macro, faixa in (faixas_pct or {}).items():
        if macro not in LIMITES_FAIXAS:
            raise ValueError(f"faixa de macronutriente desconhecida: {macro} (aceitas: carboidrato, gordura)")
        lo, hi = (float(x) for x in faixa)
        lim_lo, lim_hi = LIMITES_FAIXAS[macro]
        if not lim_lo - 1e-9 <= lo < hi <= lim_hi + 1e-9:
            raise ValueError(f"faixa de {macro} {100 * lo:.0f}–{100 * hi:.0f}% fora do aceito: mínimo menor que o "
                             f"máximo, dentro de {100 * lim_lo:.0f}–{100 * lim_hi:.0f}% da energia (AMDR)")
        faixas[macro] = (lo, hi)
    return faixas


def alvos_do_plano(faixas: dict) -> tuple[float, float]:
    """As metas de carboidrato e gordura (fração da energia) dentro das faixas: a referência padrão (60% e 25%)
    levada para a borda mais próxima quando cai fora. Se carboidrato + gordura + proteína (15%) passa de 100%, o
    carboidrato desce (sem sair da faixa) e depois a gordura."""
    carb = min(max(ALVO_CARBOIDRATO, faixas["carboidrato"][0]), faixas["carboidrato"][1])
    gord = min(max(ALVO_GORDURA, faixas["gordura"][0]), faixas["gordura"][1])
    if carb + gord + ALVO_PROTEINA > 1:
        carb = max(faixas["carboidrato"][0], 1 - gord - ALVO_PROTEINA)
    if carb + gord + ALVO_PROTEINA > 1:
        gord = max(faixas["gordura"][0], 1 - carb - ALVO_PROTEINA)
    return carb, gord
FATOR_FERRO_VEGETARIANO = 1.8               # IOM (2001): ferro de plantas é menos absorvido
FERRO_UL_MG = 45
B12_RDA_MCG = 2.4

REFERENCIAS = [
    "National Academies (2023). Dietary Reference Intakes for Energy — equações EER, Tabela S-1.",
    "Institute of Medicine (2005). DRI for Energy, Carbohydrate, Fiber, Fat, Fatty Acids, Cholesterol, "
    "Protein, and Amino Acids — RDA, AMDR e AI de fibra.",
    "National Academies (2019). DRI for Sodium and Potassium — CDRR de sódio.",
    "Institute of Medicine (2001). DRI for Vitamin A, Vitamin K, Arsenic, Boron, Chromium, Copper, Iodine, Iron, "
    "Manganese, Molybdenum, Nickel, Silicon, Vanadium, and Zinc — RDA e UL de ferro.",
    "Institute of Medicine (1998). DRI for Thiamin, Riboflavin, Niacin, Vitamin B6, Folate, Vitamin B12, "
    "Pantothenic Acid, Biotin, and Choline — RDA de vitamina B12.",
    "Institute of Medicine (2005). DRI for Water, Potassium, Sodium, Chloride, and Sulfate — AI de água.",
]
REFERENCIAS_ANJOS = [
    "Anjos LA, Wahrlich V, Vasconcellos MTL (2014). BMR in a Brazilian adult probability sample: the "
    "Nutrition, Physical Activity and Health Survey. Public Health Nutr 17:853-60 (errata: 16(8):1526) — TMB.",
    "FAO/WHO/UNU (2004). Human energy requirements — método fatorial e faixas de NAF.",
]


class ForaDoEscopo(ValueError):
    """Perfil para o qual a calculadora não dá metas (menor de 18 anos, gestante, lactante)."""


def eer_2023(sexo, idade, altura_cm, peso_kg, atividade):
    """Gasto energético do dia (kcal) pela equação EER de 2023."""
    a, b_idade, c_altura, d_peso = EER_2023[(sexo, atividade)]
    return a + b_idade * idade + c_altura * altura_cm + d_peso * peso_kg


def tmb_anjos(sexo, idade, altura_cm, peso_kg):
    """Taxa metabólica basal (kcal/dia, gasto em repouso) pela equação de Anjos et al. para brasileiros."""
    a, b_peso, c_altura, d_idade = TMB_ANJOS[sexo]
    return a + b_peso * peso_kg + c_altura * altura_cm + d_idade * idade


def _validar(sexo, idade, altura_cm, peso_kg, atividade, gestante, amamentando):
    if gestante or amamentando:
        raise ForaDoEscopo("Gestação e amamentação mudam muito as necessidades: procure um nutricionista "
                           "ou o pré-natal para ter metas individuais.")
    if sexo not in ("M", "F"):
        raise ValueError("sexo deve ser 'M' ou 'F'")
    if atividade not in ATIVIDADES:
        raise ValueError(f"atividade deve ser uma de: {', '.join(ATIVIDADES)}")
    if idade < IDADE_MINIMA:
        raise ForaDoEscopo("As metas para menores de 18 anos incluem a energia do crescimento e não são "
                           "calculadas aqui: procure um nutricionista ou pediatra.")
    if idade > 120 or not 100 <= altura_cm <= 250 or not 30 <= peso_kg <= 300:
        raise ValueError("idade, altura ou peso fora de uma faixa plausível")


def classificar_imc(imc):
    if imc < 18.5:
        return "baixo peso"
    if imc < 25:
        return "eutrofia"
    if imc < 30:
        return "sobrepeso"
    return "obesidade"


def ferro_rda(sexo, idade, vegetariano=False):
    """RDA de ferro (mg/dia) de adultos não gestantes (IOM, 2001)."""
    rda = 18.0 if sexo == "F" and idade <= 50 else 8.0
    return rda * (FATOR_FERRO_VEGETARIANO if vegetariano else 1)


def categoria_eer_do_pal(pal: float) -> str:
    """A categoria de atividade da DRI em que um PAL contínuo cai (para a EER 2023, que só tem categorias)."""
    return next(categoria for limite, categoria in PAL_CATEGORIA_EER if pal < limite)


def calcular_dri(sexo: str, idade: float, altura_cm: float, peso_kg: float, atividade: str | None = None,
                 gestante: bool = False, amamentando: bool = False, reparticao: dict | None = None,
                 metodo: str | None = None, refeicoes_por_dia: int | None = None, vegetariano: bool = False,
                 pal: float | None = None, faixas_pct: dict | None = None) -> dict:
    """Metas do dia e por refeição. Levanta ForaDoEscopo ou ValueError se o perfil não serve.
    metodo: "eer2023" (DRI, padrão) ou "anjos" (TMB de Anjos x NAF, ajustado para brasileiros).
    refeicoes_por_dia: 3 (café, almoço, jantar) ou 5 (com lanche da manhã e da tarde); padrão 5.
    vegetariano: True para vegetarianos e veganos (a meta de ferro é 1,8 vez maior).
    pal: nível de atividade contínuo (1,40 a 2,40). Com ele, o método padrão é "anjos" (TMB × PAL).
    faixas_pct: faixas de carboidrato e/ou gordura vindas do Guardião (fichas revisadas), em fração da energia,
        ex. {"carboidrato": (0.45, 0.55)}. Substituem as padrão (45–65% e 20–30%) e mudam as metas (faixas_do_plano
        e alvos_do_plano). Saem em dia["faixas_pct"] e em cada refeição, para o Montador."""
    sexo = str(sexo).upper()[:1]
    avisos = []
    if pal is not None:
        pal = float(pal)
        if not PAL_MIN <= pal <= PAL_MAX:
            raise ValueError("pal deve estar entre 1,40 e 2,40")
        metodo = metodo or "anjos"
        atividade = categoria_eer_do_pal(pal)
        if metodo == "eer2023":
            avisos.append(f"A EER 2023 só tem coeficientes por categoria: o PAL {pal:.2f} foi enquadrado em "
                          f"'{atividade}'. Com metodo 'anjos', a energia usa o PAL exato.")
    metodo = metodo or "eer2023"
    atividade = ALIASES_ATIVIDADE.get(atividade, atividade)
    if metodo not in METODOS:
        raise ValueError(f"metodo deve ser um de: {', '.join(METODOS)}")
    if atividade is None:
        raise ValueError("informe atividade (categoria) ou pal (1,40 a 2,40)")
    _validar(sexo, idade, altura_cm, peso_kg, atividade, gestante, amamentando)
    if idade < 19:
        avisos.append("Aos 18 anos a DRI ainda usa as equações de adolescentes (com energia de crescimento); "
                      "aqui usamos as de adultos.")
    kcal_eer = eer_2023(sexo, idade, altura_cm, peso_kg, atividade)
    tmb = tmb_anjos(sexo, idade, altura_cm, peso_kg)
    fator_atividade = pal if pal is not None else NAF[atividade]
    kcal_anjos = tmb * fator_atividade
    kcal = kcal_anjos if metodo == "anjos" else kcal_eer
    imc = peso_kg / (altura_cm / 100) ** 2

    proteina_rda = 0.8 * peso_kg
    faixas = faixas_do_plano(faixas_pct)
    alvo_carb, alvo_gord = alvos_do_plano(faixas)
    c_min, c_max = faixas["carboidrato"]
    g_min, g_max = faixas["gordura"]
    if 130 > c_max * kcal / 4:
        avisos.append(f"A RDA de carboidrato (130 g) passa de {100 * c_max:.0f}% da energia deste plano: a meta de "
                      "carboidrato fica nos 130 g, acima da faixa.")
    dia = {
        "energia_kcal": round(kcal),
        "energia_por_metodo": {"eer2023": round(kcal_eer), "anjos": round(kcal_anjos)},
        "carboidrato_g": {"rda": 130, "min": round(max(130, c_min * kcal / 4), 1), "max": round(c_max * kcal / 4, 1),
                          "meta": round(max(130, alvo_carb * kcal / 4), 1)},
        "proteina_g": {"rda": round(proteina_rda, 1),
                       "min": round(max(proteina_rda, 0.10 * kcal / 4), 1), "max": round(0.35 * kcal / 4, 1),
                       "meta": round(max(proteina_rda, ALVO_PROTEINA * kcal / 4), 1)},
        "gordura_g": {"min": round(g_min * kcal / 9, 1), "max": round(g_max * kcal / 9, 1),
                      "meta": round(alvo_gord * kcal / 9, 1)},
        "faixas_pct": {"carboidrato": [round(100 * c_min, 1), round(100 * c_max, 1)],
                       "proteina": [100 * FAIXA_PROTEINA[0], 100 * FAIXA_PROTEINA[1]],
                       "gordura": [round(100 * g_min, 1), round(100 * g_max, 1)]},
        "fibra_g": round(14 * kcal / 1000, 1),
        "ferro_mg": round(ferro_rda(sexo, idade, vegetariano), 1),
        "ferro_mg_max": FERRO_UL_MG,
        "vit_b12_mcg": B12_RDA_MCG,
        "sodio_mg_max": 2300,
        "gordura_saturada_g_max": round(0.10 * kcal / 9, 1),
        "acucar_adicao_g_max": round(0.10 * kcal / 4, 1),
        "agua_l": 3.7 if sexo == "M" else 2.7,
    }

    if reparticao is None:
        n = refeicoes_por_dia or REFEICOES_POR_DIA
        if n not in REPARTICOES:
            raise ValueError("refeicoes_por_dia deve ser 3 ou 5")
        reparticao = REPARTICOES[n]
    refeicoes = {}
    for nome, fracao in reparticao.items():
        refeicoes[nome] = {
            "fracao": fracao,
            "energia_kcal": round(fracao * kcal),
            "proteina_g": round(fracao * dia["proteina_g"]["meta"], 1),
            "proteina_g_min": round(fracao * dia["proteina_g"]["min"], 1),
            "carboidrato_g": round(fracao * dia["carboidrato_g"]["meta"], 1),
            "gordura_g": round(fracao * dia["gordura_g"]["meta"], 1),
            "gordura_g_min": round(fracao * dia["gordura_g"]["min"], 1),
            "gordura_g_max": round(fracao * dia["gordura_g"]["max"], 1),
            "fibra_g": round(fracao * dia["fibra_g"], 1),
            "ferro_mg": round(fracao * dia["ferro_mg"], 2),
            "vit_b12_mcg": round(fracao * dia["vit_b12_mcg"], 2),
            "sodio_mg_max": round(fracao * dia["sodio_mg_max"]),
            # faixas em fração da energia, com os nomes das colunas da TBCA (o Montador usa direto)
            "faixas_pct": {"proteina_g": FAIXA_PROTEINA, "carboidrato_total_g": (c_min, c_max),
                           "lipidios_g": (g_min, g_max)},
            "faixas_do_guardiao": bool(faixas_pct),       # o Montador não relaxa faixas que vieram do Guardião
        }

    classe = classificar_imc(imc)
    if classe in ("baixo peso", "obesidade"):
        avisos.append(f"IMC na faixa de {classe}: as equações estimam a energia para manter o peso atual. "
                      "Para ganhar ou perder peso, procure um nutricionista.")
    if metodo == "anjos":
        dia["tmb_kcal"] = round(tmb)
        dia["naf"] = round(fator_atividade, 2)
        fonte = "calculadora DRI (energia: TMB de Anjos x NAF, ajustada para brasileiros)"
        referencias = REFERENCIAS_ANJOS + REFERENCIAS
    else:
        fonte = "calculadora DRI (equações EER 2023)"
        referencias = REFERENCIAS
    return {
        "fonte": fonte,
        "metodo": metodo,
        "entrada": {"sexo": sexo, "idade": idade, "altura_cm": altura_cm, "peso_kg": peso_kg,
                    "atividade": atividade, "pal": pal, "metodo": metodo, "refeicoes_por_dia": len(reparticao),
                    "vegetariano": vegetariano},
        "imc": round(imc, 1),
        "classificacao_imc": classe,
        "dia": dia,
        "refeicoes": refeicoes,
        "avisos": avisos,
        "referencias": referencias,
    }
