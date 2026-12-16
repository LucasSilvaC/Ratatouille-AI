"""Classificação textual de alimentos em grupos, subtipos e elegibilidade para o prato."""
from __future__ import annotations

import re
import unicodedata

GRUPOS_REFEICAO = {
    "cafe_da_manha": ["carboidrato", "proteina", "fruta"],
    "lanche_da_manha": ["carboidrato", "proteina", "fruta"],
    "almoco": ["proteina", "carboidrato", "leguminosa", "legumes", "fruta"],
    "lanche": ["carboidrato", "proteina", "fruta"],
    "lanche_da_tarde": ["carboidrato", "proteina", "fruta"],
    "jantar": ["proteina", "carboidrato", "leguminosa", "legumes", "fruta"],
}
NOMES_REFEICAO = {
    "cafe_da_manha": "Café da manhã",
    "lanche_da_manha": "Lanche da manhã",
    "almoco": "Almoço",
    "lanche": "Lanche",
    "lanche_da_tarde": "Lanche da tarde",
    "jantar": "Jantar",
}
GRUPOS_FLV = ("legumes", "fruta")
NAO_FAZ_PAPEL = re.compile(
    r"pipoca|pimenta|aveia|farelo|farinha|semente|cevada|chia|louro|cebolinha|salsa|"
    r"coentro|alho|gengibre|oregano|manjericao|\bcasca\b|chips|salgadinho|snack|\bbarra\b|picles|"
    r"nestogeno|pao, de queijo"
)
CRU_SO_EM = {"legumes", "fruta"}

# Subtipos aprendidos pelo bandit: a ordem NÃO deve mudar para não invalidar estados salvos.
SUBTIPOS = {
    "proteina": [
        ("leguminosa", r"^feijao|lentilha|grao.de.bico|ervilha|(?<!oleo de )(?<!oleo )soja"),
        ("aves", r"frango|galinha|peru"),
        ("boi", r"\bboi\b|bovin|carne seca|charque|bife"),
        ("porco", r"porco|suin|pernil|lombo"),
        ("peixe", r"peixe|sardinha|atum|camarao|pescad|tilapia|merluza"),
        ("ovo", r"^ovo"),
        ("embutido", r"linguica|salsicha|presunto|mortadela|calabresa|salame"),
        ("leite", r"^leite|bebida lactea|bebida vegetal"),
        ("queijo", r"queijo|requeijao"),
        ("iogurte", r"iogurte|coalhada"),
    ],
    "carboidrato": [
        ("arroz", r"^arroz"),
        ("massa", r"macarrao|massa"),
        ("raiz", r"mandioca|aipim|macaxeira|inhame|cara\b|tapioca|farofa|beiju"),
        ("batata", r"^batata"),
        ("pao", r"^pao|torrada|biscoito|bolo"),
        ("milho", r"milho|cuscuz|polenta|fuba|pipoca"),
        ("aveia", r"aveia|granola|cereais"),
    ],
    "leguminosa": [
        ("carioca", r"carioca"),
        ("preto", r"preto"),
        ("fradinho", r"fradinho|corda|macassar"),
    ],
    "legumes": [
        ("folha_crua", r"alface|rucula|agriao|couve, crua|repolho, cru|acelga|chicoria"),
        ("cru", r"crua?\b|crua?,"),
        ("cozido", r"cozid|vapor|refogad|assad|drenad"),
    ],
    "fruta": [
        ("banana", r"^banana"),
        ("citrica", r"laranja|tangerina|mexerica|limao|abacaxi|acerola|ponka"),
        ("tropical", r"mamao|manga|melao|melancia|acai|goiaba|caju"),
        ("temperada", r"^maca|^pera|^uva|morango"),
    ],
}

# Subtipos conferidos antes dos demais ("Ovo, galinha" é ovo, não ave).
SUBTIPOS_PRIORITARIOS = {"proteina": ["ovo"]}

FORA_DO_PRATO = re.compile(
    r"^suco|nectar|refresco|doce|compota|calda|geleia|cristalizad|desidratad|"
    r"^farinha, (trigo|milho)|^amido|^fecula|^polvilho|^fermento|cru(a)?, |\bcrua?$|in natura, cru|"
    r"^tempero|^molho|shoyu|^misso|^pasta|^extrato|^caldo|^creme de leite|^leite condensado|^manteiga|^margarina"
)
CRU_PERMITIDO = re.compile(
    r"^(alface|tomate|pepino|cenoura|repolho|rucula|agriao|cebola|pimentao|beterraba|"
    r"couve|acelga|chicoria|almeirao|banana|maca|mamao|laranja|tangerina|manga|uva|pera|"
    r"abacaxi|melancia|melao|goiaba|abacate|kiwi|morango|caju|acerola|ameixa|pessego|"
    r"caqui|carambola|pitanga|jabuticaba|graviola|pinha|cupuacu|maracuja|limao|mexerica|acai|"
    r"nabo|berinjela|abobrinha|cereja|abiu)"
)


def normalizar_texto(texto: str) -> str:
    """Converte para minúsculas e remove acentos."""
    return "".join(
        caractere
        for caractere in unicodedata.normalize("NFKD", str(texto).lower())
        if not unicodedata.combining(caractere)
    )


def serve_no_prato(descricao: str) -> bool:
    """Indica se o alimento pode compor um prato (exclui sucos, doces, molhos e farinhas cruas)."""
    nome_normalizado = normalizar_texto(descricao)
    if CRU_PERMITIDO.match(nome_normalizado):
        return not re.search(r"suco|doce|compota|calda|geleia|cristalizad|desidratad|frit", nome_normalizado)
    return not FORA_DO_PRATO.search(nome_normalizado)


def faz_papel_no_grupo(descricao: str, grupo: str) -> bool:
    """Filtra temperos, petiscos, crus inadequados e pratos que ocupam outro grupo."""
    nome = re.split(r", \(|, [cs]/ ", normalizar_texto(descricao))[0]
    if NAO_FAZ_PAPEL.search(nome):
        return False
    if grupo not in CRU_SO_EM and re.search(r"\bcrua?\b|\bcrus\b", nome):
        return False
    if grupo == "proteina" and re.search(r"\barroz\b|macarr|massa", nome):
        return False
    return True


def classificar_subtipo(grupo: str, descricao: str) -> str:
    """Identifica o subtipo alimentar dentro do grupo para diversidade e aprendizado."""
    nome_normalizado = normalizar_texto(descricao)
    subtipos_grupo = SUBTIPOS.get(grupo, [])
    prioritarios = SUBTIPOS_PRIORITARIOS.get(grupo, [])
    subtipos_ordenados = sorted(subtipos_grupo, key=lambda item: item[0] not in prioritarios)
    for nome_subtipo, padrao_regex in subtipos_ordenados:
        if re.search(padrao_regex, nome_normalizado):
            return nome_subtipo
    return "outro"
