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
  * Proteína: RDA de 0,8 g/kg/dia; faixa aceitável (AMDR) de 10% a 35% da energia.
  * Carboidrato: RDA de 130 g/dia; AMDR de 45% a 65% da energia.
  * Gordura: faixa de planejamento de 20% a 30% da energia (AMDR até 35%).
  * Ferro: 18 mg para mulheres até 50 anos, 8 mg nos demais adultos; fator 1,8 para vegetarianos.
  * Vitamina B12: 2,4 mcg/dia; dietas veganas exigem aviso de fortificação/suplementação.
  * Fibra: AI de 14 g a cada 1.000 kcal.
  * Sódio: reduzir se passar de 2.300 mg/dia (CDRR, 2019).
  * Água total: AI de 3,7 L (homens) e 2,7 L (mulheres).
  * Gordura saturada e açúcar de adição abaixo de 10% da energia: vêm das Dietary Guidelines for Americans
    e do Guia Alimentar, não das DRI (a calculadora do USDA não traz esses limites).

Fora do escopo (devolve ForaDoEscopo, e o app deve encaminhar para um profissional):
  menores de 18 anos, gestantes e lactantes. Aos 18, usa equações de adultos com aviso,
  por decisão do produto. Pessoas abaixo do peso ou com obesidade recebem as metas,
  mas com um aviso, porque as equações estimam a energia para MANTER o peso atual.

Uso:
    from src.regras_nutricionais.metas_dri import calcular_dri
    calcular_dri(sexo="F", idade=30, altura_cm=165, peso_kg=62, atividade="pouco_ativo")
    calcular_dri(sexo="F", idade=30, altura_cm=165, peso_kg=62, atividade="pouco_ativo", metodo="anjos")
"""
from __future__ import annotations

from .faixas_nutricionais import alvos_do_plano, faixas_do_plano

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
PAL_MIN, PAL_MAX = 1.40, 2.40
PAL_CATEGORIA_EER = ((1.40, "inativo"), (1.60, "pouco_ativo"), (1.90, "ativo"), (float("inf"), "muito_ativo"))
ALIASES_ATIVIDADE = {"sedentario": "inativo"}
METODOS = ("eer2023", "anjos")

# Como a energia do dia se divide entre as refeições do cronograma (soma 1)
REPARTICOES = {
    3: {"cafe_da_manha": 0.25, "almoco": 0.40, "jantar": 0.35},
    4: {"cafe_da_manha": 0.20, "almoco": 0.35, "lanche": 0.15, "jantar": 0.30},
    5: {"cafe_da_manha": 0.20, "lanche_da_manha": 0.10, "almoco": 0.30, "lanche_da_tarde": 0.10, "jantar": 0.30},
}
REFEICOES_POR_DIA = 5
REPARTICAO = REPARTICOES[REFEICOES_POR_DIA]

# Referências de planejamento da branch nutricionista; proteína precisa atingir o mínimo.
ALVO_PROTEINA, ALVO_CARBOIDRATO, ALVO_GORDURA = 0.15, 0.60, 0.25
FAIXA_GORDURA = (0.20, 0.30)
FATOR_FERRO_VEGETARIANO = 1.8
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


def eer_2023(sexo: str, idade: float, altura_cm: float, peso_kg: float, atividade: str) -> float:
    """Gasto energético do dia (kcal) pela equação EER de 2023."""
    constante, coef_idade, coef_altura, coef_peso = EER_2023[(sexo, atividade)]
    return constante + coef_idade * idade + coef_altura * altura_cm + coef_peso * peso_kg


def tmb_anjos(sexo: str, idade: float, altura_cm: float, peso_kg: float) -> float:
    """Taxa metabólica basal (kcal/dia, gasto em repouso) pela equação de Anjos et al. para brasileiros."""
    constante, coef_peso, coef_altura, coef_idade = TMB_ANJOS[sexo]
    return constante + coef_peso * peso_kg + coef_altura * altura_cm + coef_idade * idade


def categoria_eer_do_pal(pal: float) -> str:
    """Enquadra PAL na categoria da EER 2023, que não usa o valor contínuo."""
    return next(categoria for limite, categoria in PAL_CATEGORIA_EER if pal < limite)


def _validar_perfil(
    sexo: str,
    idade: float,
    altura_cm: float,
    peso_kg: float,
    atividade: str,
    gestante: bool,
    amamentando: bool,
) -> None:
    if gestante or amamentando:
        raise ForaDoEscopo(
            "Gestação e amamentação mudam muito as necessidades: procure um nutricionista "
            "ou o pré-natal para ter metas individuais."
        )
    if sexo not in ("M", "F"):
        raise ValueError("sexo deve ser 'M' ou 'F'")
    if atividade not in ATIVIDADES:
        raise ValueError(f"atividade deve ser uma de: {', '.join(ATIVIDADES)}")
    if idade < 18:
        raise ForaDoEscopo(
            "As metas para menores de 18 anos incluem a energia do crescimento e não são "
            "calculadas aqui: procure um nutricionista ou pediatra."
        )
    if idade > 120 or not 100 <= altura_cm <= 250 or not 30 <= peso_kg <= 300:
        raise ValueError("idade, altura ou peso fora de uma faixa plausível")


def _validar_reparticao(reparticao: dict[str, float]) -> None:
    if not reparticao or any(fracao <= 0 for fracao in reparticao.values()):
        raise ValueError("reparticao deve ter ao menos uma refeição com fração positiva")
    if abs(sum(reparticao.values()) - 1.0) > 1e-3:
        raise ValueError("as frações de reparticao devem somar 1.0")


def classificar_imc(imc: float) -> str:
    """Classifica o IMC adulto segundo faixas padrão da OMS."""
    if imc < 18.5:
        return "baixo peso"
    if imc < 25:
        return "eutrofia"
    if imc < 30:
        return "sobrepeso"
    return "obesidade"


def ferro_rda(sexo: str, idade: float, vegetariano: bool = False) -> float:
    """RDA de ferro dos adultos não gestantes, conforme IOM (2001)."""
    rda = 18.0 if sexo == "F" and idade <= 50 else 8.0
    return rda * (FATOR_FERRO_VEGETARIANO if vegetariano else 1)


def _calcular_metas_dia(
    sexo: str,
    idade: float,
    peso_kg: float,
    energia_kcal: float,
    energia_eer_kcal: float,
    energia_anjos_kcal: float,
    vegetariano: bool,
    faixas: dict,
) -> dict:
    proteina_rda = 0.8 * peso_kg
    alvo_carboidrato, alvo_gordura = alvos_do_plano(faixas)
    return {
        "energia_kcal": round(energia_kcal),
        "energia_por_metodo": {
            "eer2023": round(energia_eer_kcal),
            "anjos": round(energia_anjos_kcal),
        },
        "proteina_g": {
            "rda": round(proteina_rda, 1),
            "min": round(max(proteina_rda, 0.10 * energia_kcal / 4), 1),
            "max": round(0.35 * energia_kcal / 4, 1),
            "meta": round(max(proteina_rda, ALVO_PROTEINA * energia_kcal / 4), 1),
        },
        "carboidrato_g": {
            "rda": 130,
            "min": round(max(130, faixas["carboidrato"][0] * energia_kcal / 4), 1),
            "max": round(faixas["carboidrato"][1] * energia_kcal / 4, 1),
            "meta": round(max(130, alvo_carboidrato * energia_kcal / 4), 1),
        },
        "gordura_g": {
            "min": round(faixas["gordura"][0] * energia_kcal / 9, 1),
            "max": round(faixas["gordura"][1] * energia_kcal / 9, 1),
            "meta": round(alvo_gordura * energia_kcal / 9, 1),
        },
        "faixas_pct": {"carboidrato": [round(100 * v, 8) for v in faixas["carboidrato"]],
                       "gordura": [round(100 * v, 8) for v in faixas["gordura"]], "proteina": [10, 35]},
        "fibra_g": round(14 * energia_kcal / 1000, 1),
        "ferro_mg": round(ferro_rda(sexo, idade, vegetariano), 1),
        "ferro_mg_max": FERRO_UL_MG,
        "vit_b12_mcg": B12_RDA_MCG,
        "sodio_mg_max": 2300,
        "gordura_saturada_g_max": round(0.10 * energia_kcal / 9, 1),
        "acucar_adicao_g_max": round(0.10 * energia_kcal / 4, 1),
        "agua_l": 3.7 if sexo == "M" else 2.7,
    }


def _distribuir_por_refeicoes(metas_dia: dict, energia_kcal: float, reparticao: dict[str, float]) -> dict[str, dict]:
    return {
        nome_refeicao: {
            "fracao": fracao,
            "energia_kcal": round(fracao * energia_kcal),
            "proteina_g": round(fracao * metas_dia["proteina_g"]["meta"], 1),
            "proteina_g_min": round(fracao * metas_dia["proteina_g"]["min"], 1),
            "carboidrato_g": round(fracao * metas_dia["carboidrato_g"]["meta"], 1),
            "gordura_g": round(fracao * metas_dia["gordura_g"]["meta"], 1),
            "gordura_g_min": round(fracao * metas_dia["gordura_g"]["min"], 1),
            "gordura_g_max": round(fracao * metas_dia["gordura_g"]["max"], 1),
            "fibra_g": round(fracao * metas_dia["fibra_g"], 1),
            "ferro_mg": round(fracao * metas_dia["ferro_mg"], 2),
            "vit_b12_mcg": round(fracao * metas_dia["vit_b12_mcg"], 2),
            "sodio_mg_max": round(fracao * metas_dia["sodio_mg_max"]),
        }
        for nome_refeicao, fracao in reparticao.items()
    }


def _gerar_avisos_e_referencias(
    classificacao_imc: str,
    metodo: str,
    fator_atividade: float,
    tmb_kcal: float,
    metas_dia: dict,
) -> tuple[list[str], str, list[str]]:
    avisos: list[str] = []
    if classificacao_imc in ("baixo peso", "obesidade"):
        avisos.append(
            f"IMC na faixa de {classificacao_imc}: as equações estimam a energia para manter o peso atual. "
            "Para ganhar ou perder peso, procure um nutricionista."
        )
    if metodo == "anjos":
        metas_dia["tmb_kcal"] = round(tmb_kcal)
        metas_dia["naf"] = round(fator_atividade, 2)
        fonte = "calculadora DRI (energia: TMB de Anjos x NAF, ajustada para brasileiros)"
        referencias = REFERENCIAS_ANJOS + REFERENCIAS
    else:
        fonte = "calculadora DRI (equações EER 2023)"
        referencias = REFERENCIAS
    return avisos, fonte, referencias


def calcular_dri(
    sexo: str,
    idade: float,
    altura_cm: float,
    peso_kg: float,
    atividade: str | None = None,
    gestante: bool = False,
    amamentando: bool = False,
    reparticao: dict | None = None,
    metodo: str | None = None,
    pal: float | None = None,
    refeicoes_por_dia: int | None = None,
    vegetariano: bool = False,
    faixas_pct: dict | None = None,
) -> dict:
    """Metas do dia e por refeição. Levanta ForaDoEscopo ou ValueError se o perfil não serve.
    metodo: "eer2023" com categoria de atividade; com PAL, "anjos" usa TMB × PAL exato."""
    sexo_normalizado = str(sexo).upper()[:1]
    if pal is not None:
        pal = float(pal)
        if not PAL_MIN <= pal <= PAL_MAX:
            raise ValueError("pal deve estar entre 1,40 e 2,40")
        atividade = categoria_eer_do_pal(pal)
    atividade = ALIASES_ATIVIDADE.get(atividade, atividade)
    metodo_escolhido = metodo or ("anjos" if pal is not None else "eer2023")
    if metodo_escolhido not in METODOS:
        raise ValueError(f"metodo deve ser um de: {', '.join(METODOS)}")

    _validar_perfil(sexo_normalizado, idade, altura_cm, peso_kg, atividade, gestante, amamentando)

    quantidade_refeicoes = REFEICOES_POR_DIA if refeicoes_por_dia is None else refeicoes_por_dia
    if type(quantidade_refeicoes) is not int or quantidade_refeicoes not in REPARTICOES:
        raise ValueError("refeicoes_por_dia deve ser 3 ou 5 (4 apenas para compatibilidade Python)")
    reparticao_ativa = reparticao if reparticao is not None else REPARTICOES[quantidade_refeicoes]
    _validar_reparticao(reparticao_ativa)

    energia_eer_kcal = eer_2023(sexo_normalizado, idade, altura_cm, peso_kg, atividade)
    tmb_kcal = tmb_anjos(sexo_normalizado, idade, altura_cm, peso_kg)
    fator_atividade = pal if pal is not None else NAF[atividade]
    energia_anjos_kcal = tmb_kcal * fator_atividade
    energia_kcal = energia_anjos_kcal if metodo_escolhido == "anjos" else energia_eer_kcal

    imc = peso_kg / (altura_cm / 100) ** 2
    classificacao_imc = classificar_imc(imc)

    metas_dia = _calcular_metas_dia(
        sexo=sexo_normalizado,
        idade=idade,
        peso_kg=peso_kg,
        energia_kcal=energia_kcal,
        energia_eer_kcal=energia_eer_kcal,
        energia_anjos_kcal=energia_anjos_kcal,
        vegetariano=vegetariano,
        faixas=faixas_do_plano(faixas_pct),
    )
    metas_refeicoes = _distribuir_por_refeicoes(metas_dia, energia_kcal, reparticao_ativa)
    for metas_refeicao in metas_refeicoes.values():
        metas_refeicao["faixas_pct"] = {macro: list(faixa) for macro, faixa in metas_dia["faixas_pct"].items()}
        metas_refeicao["faixas_do_guardiao"] = bool(faixas_pct)
    avisos, fonte, referencias = _gerar_avisos_e_referencias(
        classificacao_imc=classificacao_imc,
        metodo=metodo_escolhido,
        fator_atividade=fator_atividade,
        tmb_kcal=tmb_kcal,
        metas_dia=metas_dia,
    )
    if idade < 19:
        avisos.append("Aos 18 anos a DRI ainda usa as equações de adolescentes (com energia de crescimento); "
                      "aqui usamos as de adultos.")
    if pal is not None and metodo_escolhido == "eer2023":
        avisos.append(f"A EER 2023 só tem coeficientes por categoria: o PAL {pal:.2f} foi enquadrado em "
                      f"'{atividade}'. Com metodo 'anjos', a energia usa o PAL exato.")

    return {
        "fonte": fonte,
        "metodo": metodo_escolhido,
        "entrada": {
            "sexo": sexo_normalizado,
            "idade": idade,
            "altura_cm": altura_cm,
            "peso_kg": peso_kg,
            "atividade": atividade,
            "pal": pal,
            "metodo": metodo_escolhido,
            "refeicoes_por_dia": len(reparticao_ativa),
            "vegetariano": vegetariano,
        },
        "imc": round(imc, 1),
        "classificacao_imc": classificacao_imc,
        "dia": metas_dia,
        "refeicoes": metas_refeicoes,
        "avisos": avisos,
        "referencias": referencias,
    }
