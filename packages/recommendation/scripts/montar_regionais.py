"""Uso: python scripts/montar_regionais.py scripts/quadro1_alimentos_regionais.txt <tbca.csv> \
           src/ratatouille_recommendation/dados/despensa.csv src/ratatouille_recommendation/dados/alimentos_regionais.csv
(<tbca.csv>: codigo, descricao e classe da aba nutrientes_limpos de TBCA_dados_modelo.xlsx.)

Gera dados/alimentos_regionais.csv: o Quadro 1 de Silva, Louzada e Levy (2022), feito a partir de
"Alimentos regionais brasileiros" (Ministério da Saúde, 2ª ed., 2015), ligado aos códigos da TBCA.

Regra de ligação: o nome do alimento tem que ser o INÍCIO da descrição TBCA (o primeiro pedaço antes da vírgula,
ou "nome, resto" para nomes com hífen: "banana-da-terra" -> "Banana, da terra"), só nas classes de frutas,
vegetais, leguminosas, cereais, sementes e miscelâneas (temperos). Pratos que só citam o alimento ficam de fora.
"""
import re
import sys
import unicodedata

import pandas as pd

QUADRO, TBCA, DESPENSA, SAIDA = sys.argv[1:5]
CLASSES = {"Frutas e derivados", "Vegetais e derivados", "Leguminosas e derivados", "Cereais e derivados",
           "Sementes e Oleaginosas", "Miscelâneas"}
SINONIMOS = {"castanha-do-pará": ["castanha do para", "castanha do brasil", "castanha, do para", "castanha, do brasil"],
             "feijão carioca": ["feijao, carioca"], "feijão-verde": ["feijao, verde"],
             "feijão-de-corda": ["feijao, de corda", "feijao, caupi", "feijao, fradinho"],
             "mandioca": ["mandioca", "aipim", "macaxeira"], "taro": ["taro", "inhame"],
             "mandioquinha-salsa": ["mandioquinha", "batata baroa"], "batata": ["batata, inglesa"],
             "batata-doce": ["batata, doce", "batata doce"], "milho-verde": ["milho, verde", "milho verde"],
             "tangerina": ["tangerina", "bergamota", "mexerica"], "abricó": ["abrico"], "sorva": ["sorvinha"],
             "taperebá": ["tapereba"], "araçá": ["araca"], "inhame-roxo": ["inhame, roxo"],
             "mostarda-de-folha": ["mostarda, folha", "mostarda folha"], "amora": ["amora preta", "amora"], "guandu": ["feijao, guandu", "guandu"], "fisalis": ["physalis", "fisalis"]}
GRUPO_LIVRO = {"Frutas": "fruta", "Legumes e Verduras": "legumes", "Leguminosas": "leguminosa",
               "Tubérculos, raízes e cereais": "carboidrato", "Farinhas": None}
TEMPEROS = {"pimenta-do-reino", "cebolinha", "coentro", "cheiro-verde", "açafrão-da-terra", "salsa", "canela",
            "cominho", "cravo", "cebola", "dendê"}


def n(s):
    return unicodedata.normalize("NFKD", str(s).lower()).encode("ascii", "ignore").decode().strip()


def chaves(nome):
    if nome in SINONIMOS:
        return [n(x) for x in SINONIMOS[nome]]
    base = n(nome)
    ks = {base.replace("-", " ")}
    if "-" in base:
        a, resto = base.split("-", 1)
        ks.add(f"{a}, {resto.replace('-', ' ')}")
    return sorted(ks)


t = pd.read_csv(TBCA)
t = t[t.classe.isin(CLASSES)].copy()
t["n"] = t.descricao.map(n).str.replace("-", " ").str.replace(r"\s+", " ", regex=True)
desp = pd.read_csv(DESPENSA, usecols=["codigo", "grupo"]).drop_duplicates("codigo")
grupo_desp = dict(zip(desp.codigo, desp.grupo, strict=False))

linhas = []
with open(QUADRO, encoding="utf-8") as f:
    quadro = f.read().splitlines()
for linha in quadro:
    regiao, grupo, alimentos = linha.rstrip("\n").split("|")
    for alimento in alimentos.split(";"):
        cods = set()
        for k in chaves(alimento):
            rx = r"^" + re.escape(k) + r"(,| \(|\(|$)"         # "Couve, crua" sim; "Couve flor", "Cajá manga" não
            cods |= set(t[t.n.str.match(rx)].codigo)
        desc = t.set_index("codigo").descricao
        if alimento == "batata":                         # "batata" não é batata-doce
            cods = {c for c in cods if "doce" not in n(desc[c])}
        if alimento == "caju":                           # a fruta, não a castanha torrada
            cods = {c for c in cods if "castanha" not in n(desc[c])}
        tipo = "tempero" if alimento in TEMPEROS else (GRUPO_LIVRO[grupo] or "farinha")
        if not cods:
            linhas.append({"regiao": regiao, "grupo_livro": grupo, "alimento": alimento, "tipo": tipo,
                           "codigo": "", "descricao_tbca": "", "na_despensa": False})
        for c in sorted(cods):
            linhas.append({"regiao": regiao, "grupo_livro": grupo, "alimento": alimento, "tipo": tipo,
                           "codigo": c, "descricao_tbca": t.set_index("codigo").descricao[c],
                           "na_despensa": c in grupo_desp})
out = pd.DataFrame(linhas)
out.to_csv(SAIDA, index=False)
