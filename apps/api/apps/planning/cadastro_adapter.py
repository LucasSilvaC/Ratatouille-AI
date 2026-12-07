"""Adaptador determinístico do cadastro completo (Guardião) para o contrato do Planejador."""

from datetime import date
from decimal import Decimal
import json
import math
import re
import unicodedata

from ratatouille_agents.agents.planejador.agent import metas_da_entrada, refeicoes_por_dia_da_lista
from ratatouille_agents.agents.planejador.executor import validar_entrada_planejador
from ratatouille_agents.agents.planejador.serializacao import para_json
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.classificador_alimentos import (
    GRUPOS_REFEICAO,
)

from ..diagnosis.catalog import (
    ALERGIAS as CATALOGO_ALERGIAS,
    CONDICOES as CATALOGO_CONDICOES,
    ESTILOS as CATALOGO_ESTILOS,
    INTOLERANCIAS as CATALOGO_INTOLERANCIAS,
    REFEICOES as CATALOGO_REFEICOES,
)
from ..diagnosis.registration import REGISTRATION_FIELDS, REQUIRED_FIELDS
from .errors import EntradaInvalida


REGIOES_VALIDAS = frozenset({"Brasil", "Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"})
PRONOMES_VALIDOS = frozenset({"", "ela/dela", "ele/dele", "elu/delu"})
SEXOS_VALIDOS = frozenset({"F", "M"})
METODOS_VALIDOS = frozenset({"anjos", "eer2023"})
TIPOS_NAO_MISTURAR = frozenset({"carne", "ave", "peixe", "frutos_do_mar", "laticinio"})

SCHEMA_RESTRICOES = frozenset({
    "vegetariano", "vegano", "pescetariano", "sem_lactose", "alergia_leite",
    "alergia_ovo", "celiaco", "alergia_amendoim", "alergia_castanhas",
    "alergia_soja", "alergia_peixe", "alergia_crustaceos", "sem_carne_vermelha",
    "sem_carne_bovina", "sem_porco", "sem_frutos_do_mar",
    "sem_peixe_sem_escama", "sem_sangue", "sem_alcool",
})

PAL_FAIXAS = (
    (1.40, 1.54, "Sedentário", "inativo"),
    (1.55, 1.69, "Leve", "pouco_ativo"),
    (1.70, 1.99, "Moderado", "ativo"),
    (2.00, 2.40, "Vigoroso", "muito_ativo"),
)

ESTILO_REGRAS = {
    "onivora": {"restricoes": ()},
    "semivegetariana": {"restricoes": ("sem_carne_vermelha",)},
    "ovolactovegetariana": {"restricoes": ("vegetariano",)},
    "lactovegetariana": {
        "restricoes": ("vegetariano", "alergia_ovo"),
        "aviso": "Lactovegetariana usa alergia_ovo para excluir ovo.",
    },
    "vegana": {"restricoes": ("vegano",)},
    "pescetariana": {"restricoes": ("pescetariano",)},
    "mediterranea": {
        "restricoes": (),
        "aviso": "Mediterrânea é padrão alimentar e não gera exclusão automática.",
    },
}

ALERGIA_REGRAS = {
    "ovo": {"restricoes": ("alergia_ovo",)},
    "leite": {"restricoes": ("alergia_leite",)},
    "amendoim": {"restricoes": ("alergia_amendoim",)},
    "soja": {"restricoes": ("alergia_soja",)},
    "peixe": {"restricoes": ("alergia_peixe",)},
    "crustaceos": {"restricoes": ("alergia_crustaceos",)},
    "gergelim": {"restricoes": ("alergia_gergelim",)},
    "trigo": {
        "restricoes": ("celiaco",),
        "aviso": "Alergia a cereal mapeada para celiaco (exclui todo glúten).",
    },
    "centeio": {
        "restricoes": ("celiaco",),
        "aviso": "Alergia a cereal mapeada para celiaco (exclui todo glúten).",
    },
    "cevada": {
        "restricoes": ("celiaco",),
        "aviso": "Alergia a cereal mapeada para celiaco (exclui todo glúten).",
    },
    "aveia": {
        "restricoes": ("celiaco",),
        "aviso": "Alergia a cereal mapeada para celiaco (exclui todo glúten).",
    },
    **{
        castanha: {"restricoes": ("alergia_castanhas",)}
        for castanha in (
            "amendoa", "avela", "caju", "castanha_para",
            "macadamia", "noz", "peca", "pistache", "pinoli",
        )
    },
}

INTOLERANCIA_REGRAS = {
    "lactose": {"restricoes": ("sem_lactose",)},
    "gluten": {
        "restricoes": ("celiaco",),
        "aviso": "Intolerância ao glúten usa celiaco (exclui todo glúten).",
    },
    "frutose": {"restricoes": ("sem_frutose",)},
    "sacarose": {"restricoes": ("sem_sacarose",)},
    "frutos_do_mar": {"restricoes": ("sem_frutos_do_mar",)},
    "corantes": {"restricoes": ("sem_corantes",)},
    "porco": {"restricoes": ("sem_porco",)},
}

CONDICAO_REGRAS = {
    "celiaca": ("PARCIAL", ("celiaco",)),
    "dm2": ("ATENDE", ()),
    "dm1": ("NAO", ()),
    "dm_gest": ("NAO", ()),
    "has": ("ATENDE", ()),
    "dislip": ("ATENDE", ()),
    "drc": ("NAO", ()),
    "litiase": ("PARCIAL", ()),
    "drge": ("ATENDE", ()),
    "sii": ("PARCIAL", ()),
    "crohn": ("NAO", ()),
    "rcu": ("NAO", ()),
    "diverticulose": ("ATENDE", ()),
    "diverticulite": ("NAO", ()),
    "pancreatite": ("NAO", ()),
    "esteatose": ("PARCIAL", ()),
    "cirrose": ("NAO", ()),
    "anemia": ("PARCIAL", ()),
    "pku": ("NAO", ()),
    "fc": ("NAO", ()),
    "ta": ("NAO", ()),
    "disfagia": ("NAO", ()),
    "bariatrica": ("NAO", ()),
    "ic": ("NAO", ()),
    "gota": ("PARCIAL", ()),
}

SINONIMOS = {
    "alergia": {
        "gluten": "trigo", "trigo": "trigo", "centeio": "centeio", "cevada": "cevada",
        "aveia": "aveia", "gergelim": "gergelim", "sesamo": "gergelim",
        "camarao": "crustaceos", "lagosta": "crustaceos", "caranguejo": "crustaceos",
        "crustaceo": "crustaceos", "crustaceos": "crustaceos",
        "leite": "leite", "ovo": "ovo", "amendoim": "amendoim", "soja": "soja",
        "peixe": "peixe", "peixes": "peixe", "castanha": "caju", "caju": "caju",
        "noz": "noz", "nozes": "noz", "amendoa": "amendoa", "avela": "avela",
        "pistache": "pistache", "macadamia": "macadamia",
    },
    "intolerancia": {
        "lactose": "lactose", "leite": "lactose", "gluten": "gluten", "trigo": "gluten",
        "frutose": "frutose", "sacarose": "sacarose", "acucar": "sacarose",
        "frutos do mar": "frutos_do_mar", "camarao": "frutos_do_mar",
        "marisco": "frutos_do_mar", "corante": "corantes", "corantes": "corantes",
        "porco": "porco",
    },
}

LABELS_ESTILOS = dict(CATALOGO_ESTILOS)
LABELS_ALERGIAS = dict(CATALOGO_ALERGIAS)
LABELS_INTOLERANCIAS = dict(CATALOGO_INTOLERANCIAS)
LABELS_CONDICOES = dict(CATALOGO_CONDICOES)
REFEICOES_VALIDAS = frozenset(dict(CATALOGO_REFEICOES))

_INVISIVEIS_RE = re.compile(
    r"[\u0000-\u0009\u000b\u000c\u000e-\u001f\u007f-\u009f\u200b-\u200f\u2028-\u202e\u2060-\u206f\ufeff]"
)
_SUSPEITO_RE = re.compile(
    r"(ignor|instru|prompt|system|sistema|assistant|assistente|respond|"
    r"voc[eê]\s+[eé]|aja como|act as|regra|json|https?:|www\.|<|>|\{|\}|`|\[|\]|=)",
    re.IGNORECASE,
)
_CARACTERES_LISTA_RE = re.compile(r"[^\w '\-()]", re.UNICODE)
_CARACTERES_NOME_RE = re.compile(r"[^\W\d_ '\-]", re.UNICODE)


def _normalizar_busca(texto: str) -> str:
    sem_acentos = "".join(
        c for c in unicodedata.normalize("NFD", texto) if unicodedata.category(c) != "Mn"
    )
    return re.sub(r"\s+", " ", sem_acentos).lower().strip()


def _limpar_nome(valor: str) -> str:
    bruto = _INVISIVEIS_RE.sub("", unicodedata.normalize("NFKC", valor))
    limpo = "".join(c for c in bruto if c.isalpha() or c in " '-")
    return re.sub(r"\s+", " ", limpo).strip()[:60]


def limpar_lista(texto: str) -> tuple[list[str], list[str]]:
    itens: list[str] = []
    descartados: list[str] = []
    bruto = _INVISIVEIS_RE.sub(" ", unicodedata.normalize("NFKC", texto))[:400]
    for parte_raw in re.split(r"[,;\n]", bruto):
        parte = parte_raw.strip()
        if len(parte) < 2:
            continue
        limpo = re.sub(r"\s+", " ", _CARACTERES_LISTA_RE.sub("", parte)).strip()[:40]
        if _SUSPEITO_RE.search(parte) or len(limpo.split(" ")) > 5:
            descartados.append(parte[:60])
        elif len(limpo) < 2 or not any(ch.isalpha() for ch in limpo):
            descartados.append(parte[:60])
        elif len(itens) >= 10:
            descartados.append(limpo)
        else:
            itens.append(limpo)
    return itens, descartados


def _casas_decimais(valor: float) -> int:
    decimal = Decimal(str(valor))
    exponent = decimal.as_tuple().exponent
    if not isinstance(exponent, int):
        return 99
    digits = "".join(str(d) for d in decimal.as_tuple().digits)
    trailing = len(digits) - len(digits.rstrip("0"))
    return max(0, -exponent - trailing) if decimal else 0


def _validar_numero(valor, minimo: float, maximo: float, casas: int) -> float:
    if type(valor) not in (int, float) or not math.isfinite(valor):
        raise EntradaInvalida()
    if valor < minimo or valor > maximo or _casas_decimais(valor) > casas:
        raise EntradaInvalida()
    return float(valor)


def _validar_lista_opcoes(valor, permitidos, *, min_itens: int = 0) -> list[str]:
    if not isinstance(valor, list) or any(type(item) is not str for item in valor):
        raise EntradaInvalida()
    if len(set(valor)) != len(valor) or any(item not in permitidos for item in valor):
        raise EntradaInvalida()
    if len(valor) < min_itens:
        raise EntradaInvalida()
    return list(valor)


def _validar_cadastro(payload: dict, *, hoje: date) -> tuple[dict, int]:
    if type(payload) is not dict or set(payload) - set(REGISTRATION_FIELDS):
        raise EntradaInvalida()
    valores = {
        "nome": "",
        "pronome": "",
        "gestante": False,
        "amamentando": False,
        "alergias": [],
        "alergia_outra": "",
        "intolerancias": [],
        "intolerancia_outra": "",
        "condicoes_saude": [],
        "nao_gosta": "",
        **payload,
    }
    for campo in REQUIRED_FIELDS:
        if campo not in valores:
            raise EntradaInvalida()

    for campo, max_len in (("nome", 60), ("alergia_outra", 120), ("intolerancia_outra", 120), ("nao_gosta", 300)):
        if type(valores[campo]) is not str or len(valores[campo]) > max_len:
            raise EntradaInvalida()

    if type(valores["pronome"]) is not str or valores["pronome"] not in PRONOMES_VALIDOS:
        raise EntradaInvalida()
    if type(valores["regiao"]) is not str or valores["regiao"] not in REGIOES_VALIDAS:
        raise EntradaInvalida()
    if type(valores["sexo"]) is not str or valores["sexo"] not in SEXOS_VALIDOS:
        raise EntradaInvalida()
    if type(valores["gestante"]) is not bool or type(valores["amamentando"]) is not bool:
        raise EntradaInvalida()
    if valores["sexo"] == "M" and (valores["gestante"] or valores["amamentando"]):
        raise EntradaInvalida()

    nasc_raw = valores["data_nascimento"]
    if type(nasc_raw) is not str or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", nasc_raw):
        raise EntradaInvalida()
    try:
        nascimento = date.fromisoformat(nasc_raw)
    except ValueError:
        raise EntradaInvalida() from None
    anos = hoje.year - nascimento.year - ((hoje.month, hoje.day) < (nascimento.month, nascimento.day))
    if nascimento > hoje or anos > 120:
        raise EntradaInvalida()

    valores["altura"] = _validar_numero(valores["altura"], 1.0, 2.5, 2)
    valores["peso"] = _validar_numero(valores["peso"], 30.0, 300.0, 1)
    valores["pal"] = _validar_numero(valores["pal"], 1.4, 2.4, 2)

    if type(valores["estilo_alimentar"]) is not str or valores["estilo_alimentar"] not in LABELS_ESTILOS:
        raise EntradaInvalida()
    valores["alergias"] = _validar_lista_opcoes(valores["alergias"], LABELS_ALERGIAS)
    valores["intolerancias"] = _validar_lista_opcoes(valores["intolerancias"], LABELS_INTOLERANCIAS)
    valores["condicoes_saude"] = _validar_lista_opcoes(valores["condicoes_saude"], LABELS_CONDICOES)
    valores["refeicoes"] = _validar_lista_opcoes(valores["refeicoes"], REFEICOES_VALIDAS, min_itens=1)
    return valores, anos


def _validar_nao_misturar(nao_misturar) -> list[list[str]]:
    if nao_misturar is None:
        return []
    if not isinstance(nao_misturar, list):
        raise EntradaInvalida()
    pares: list[list[str]] = []
    vistos: set[tuple[str, str]] = set()
    for item in nao_misturar:
        if not isinstance(item, list) or len(item) != 2 or any(type(x) is not str for x in item):
            raise EntradaInvalida()
        a, b = item
        if a == b or a not in TIPOS_NAO_MISTURAR or b not in TIPOS_NAO_MISTURAR:
            raise EntradaInvalida()
        chave = tuple(sorted((a, b)))
        if chave in vistos:
            raise EntradaInvalida()
        vistos.add(chave)
        pares.append([a, b])
    return pares


def _faixa_pal(pal: float) -> tuple[str, str]:
    for _min, maximo, nome, atividade in PAL_FAIXAS:
        if pal <= maximo + 1e-9:
            return nome, atividade
    return PAL_FAIXAS[-1][2], PAL_FAIXAS[-1][3]


def _mapear_texto_livre(grupo: str, texto: str) -> tuple[list[str], list[str]]:
    itens, _ = limpar_lista(texto)
    mapeados: list[str] = []
    nao_mapeados: list[str] = []
    tabela = SINONIMOS[grupo]
    for item in itens:
        normalizado = _normalizar_busca(item)
        if normalizado in tabela:
            mapeados.append(tabela[normalizado])
            continue
        palavras = normalizado.split()
        hit = next((tabela[k] for k in tabela if k in palavras), None)
        if hit:
            mapeados.append(hit)
        else:
            nao_mapeados.append(item)
    return mapeados, nao_mapeados


def avaliar_cadastro(
    cadastro: dict,
    *,
    nao_misturar=None,
    metodo: str | None = None,
    hoje: date | None = None,
) -> dict:
    """Valida cadastro completo, aplica regras do Guardião e gera entrada canônica do Planejador."""
    data_ref = hoje or date.today()
    valores, anos = _validar_cadastro(cadastro, hoje=data_ref)
    pares_nao_misturar = _validar_nao_misturar(nao_misturar)
    metodo_escolhido = "anjos" if metodo is None else metodo
    if type(metodo_escolhido) is not str or metodo_escolhido not in METODOS_VALIDOS:
        raise EntradaInvalida()

    gestante = valores["sexo"] == "F" and valores["gestante"]
    amamentando = valores["sexo"] == "F" and valores["amamentando"]

    bloqueios: list[str] = []
    if anos < 18:
        bloqueios.append(f"Idade {anos}: menores de 18 anos exigem acompanhamento com nutricionista ou pediatra.")
    if gestante:
        bloqueios.append("Gestante: encaminhar ao acompanhamento pré-natal especializado.")
    if amamentando:
        bloqueios.append("Amamentando: encaminhar ao acompanhamento nutricional especializado.")

    alergias_livres_ids, alergias_nao_mapeadas = _mapear_texto_livre("alergia", valores["alergia_outra"])
    intol_livres_ids, intol_nao_mapeadas = _mapear_texto_livre("intolerancia", valores["intolerancia_outra"])

    alergias_ids = list(dict.fromkeys([*valores["alergias"], *alergias_livres_ids]))
    intol_ids = list(dict.fromkeys([*valores["intolerancias"], *intol_livres_ids]))

    itens_avaliados: list[dict] = []
    estilo_id = valores["estilo_alimentar"]
    regra_estilo = ESTILO_REGRAS[estilo_id]
    itens_avaliados.append({
        "grupo": "Estilo",
        "label": LABELS_ESTILOS[estilo_id],
        "status": "ATENDE",
        "restricoes": list(regra_estilo["restricoes"]),
        "aviso": regra_estilo.get("aviso"),
        "motivo": "Estilo alimentar vira exclusão por grupo." if regra_estilo["restricoes"] else "Sem exclusão.",
    })

    for alergia_id in alergias_ids:
        regra = ALERGIA_REGRAS[alergia_id]
        itens_avaliados.append({
            "grupo": "Alergia",
            "label": LABELS_ALERGIAS[alergia_id],
            "status": "ATENDE",
            "restricoes": list(regra["restricoes"]),
            "aviso": regra.get("aviso"),
            "motivo": "Exclusão lógica do grupo informado.",
        })
    for termo in alergias_nao_mapeadas:
        itens_avaliados.append({
            "grupo": "Alergia",
            "label": f'"{termo}" (texto livre)',
            "status": "NAO",
            "restricoes": [],
            "aviso": None,
            "motivo": "Alergia fora da lista fechada: o Guardião não garante a exclusão.",
        })

    for intol_id in intol_ids:
        regra = INTOLERANCIA_REGRAS[intol_id]
        itens_avaliados.append({
            "grupo": "Intolerância",
            "label": LABELS_INTOLERANCIAS[intol_id],
            "status": "ATENDE",
            "restricoes": list(regra["restricoes"]),
            "aviso": regra.get("aviso"),
            "motivo": "Exclusão lógica do grupo informado.",
        })
    for termo in intol_nao_mapeadas:
        itens_avaliados.append({
            "grupo": "Intolerância",
            "label": f'"{termo}" (texto livre)',
            "status": "PARCIAL",
            "restricoes": [],
            "aviso": f'Intolerância "{termo}" não verificável automaticamente.',
            "motivo": "Fora da lista fechada: segue apenas com aviso.",
        })

    for cond_id in valores["condicoes_saude"]:
        cond_status, cond_restricoes = CONDICAO_REGRAS[cond_id]
        motivo_map = {
            "ATENDE": "Condição compatível com regras gerais, sem validação clínica automática.",
            "PARCIAL": "Atendimento parcial: apenas orientação geral, sem validação clínica.",
            "NAO": "Condição não atendida automaticamente: exige acompanhamento especializado.",
        }
        itens_avaliados.append({
            "grupo": "Condição",
            "label": LABELS_CONDICOES[cond_id],
            "status": cond_status,
            "restricoes": list(cond_restricoes),
            "aviso": None,
            "motivo": motivo_map[cond_status],
        })

    restricoes_todas: list[str] = []
    avisos_set: dict[str, None] = {}
    for item in itens_avaliados:
        for r in item["restricoes"]:
            if r not in restricoes_todas:
                restricoes_todas.append(r)
        if item.get("aviso"):
            avisos_set[item["aviso"]] = None

    restricoes_schema = [r for r in restricoes_todas if r in SCHEMA_RESTRICOES]
    restricoes_fora_schema = [r for r in restricoes_todas if r not in SCHEMA_RESTRICOES]
    for r in restricoes_fora_schema:
        avisos_set[f"Restrição {r} ainda não é filtrada pelo catálogo do Planejador."] = None

    if any(item["grupo"] == "Alergia" for item in itens_avaliados):
        avisos_set[
            "Contaminação cruzada não verificável: verifique rótulos e preparo."
        ] = None
    if any(item["grupo"] == "Condição" for item in itens_avaliados):
        avisos_set[
            "Sem avaliação clínica: este planejamento não substitui orientação de profissional de saúde."
        ] = None

    status = "ATENDE"
    if any(item["status"] == "PARCIAL" for item in itens_avaliados) or restricoes_fora_schema:
        status = "PARCIAL"
    if bloqueios or any(item["status"] == "NAO" for item in itens_avaliados):
        status = "BLOQUEIA"

    nao_gosta_lista, nao_gosta_descartados = limpar_lista(valores["nao_gosta"])
    if nao_gosta_descartados:
        avisos_set["Alguns termos informados em 'não gosta' foram ignorados na sanitização."] = None

    pal_faixa_nome, _atividade = _faixa_pal(valores["pal"])
    motivos = list(bloqueios) + [
        f'{item["grupo"]}: {item["label"]} — {item["motivo"]}'
        for item in itens_avaliados
        if item["status"] != "ATENDE" or item["restricoes"]
    ]

    avaliacao = {
        "status": status,
        "idade": anos,
        "pal_faixa": pal_faixa_nome,
        "pendencias": [],
        "bloqueios": bloqueios,
        "motivos": motivos,
        "avisos": list(avisos_set),
        "restricoes_fora_schema": restricoes_fora_schema,
        "itens": [
            {
                "grupo": item["grupo"],
                "label": item["label"],
                "status": item["status"],
                "motivo": item["motivo"],
            }
            for item in itens_avaliados
        ],
    }

    if status == "BLOQUEIA":
        return {
            "cadastro": valores,
            "avaliacao": avaliacao,
            "entrada": None,
            "metas": None,
        }

    dados_dri = {
        "sexo": valores["sexo"],
        "idade": anos,
        "altura_cm": round(valores["altura"] * 1000) / 10,
        "peso_kg": valores["peso"],
        "pal": valores["pal"],
        "metodo": metodo_escolhido,
        "gestante": gestante,
        "amamentando": amamentando,
    }
    nome_limpo = _limpar_nome(valores["nome"])
    nomes_refeicoes = {
        "cafe": "cafe_da_manha", "lanche_manha": "lanche_da_manha", "almoco": "almoco",
        "lanche_tarde": "lanche_da_tarde", "jantar": "jantar", "ceia": "ceia",
    }
    refeicoes = [nomes_refeicoes[nome] for nome in valores["refeicoes"]]
    try:
        refeicoes_por_dia_da_lista(refeicoes)
    except ValueError:
        raise EntradaInvalida() from None
    entrada = {
        **({"nome": nome_limpo} if nome_limpo else {}),
        "dados_dri": dados_dri,
        "regiao": valores["regiao"],
        "restricoes": restricoes_schema,
        "nao_misturar": pares_nao_misturar,
        "nao_gosta": nao_gosta_lista,
        "avisos": list(avisos_set),
        "refeicoes": refeicoes,
    }
    validar_entrada_planejador(entrada)
    metas_brutas = metas_da_entrada(entrada)
    metas = json.loads(para_json({
        "energia_dia_kcal": metas_brutas["dia"]["energia_kcal"],
        "metodo": metas_brutas["metodo"],
        "refeicoes": [r for r in GRUPOS_REFEICAO if r in metas_brutas["refeicoes"]],
        "avisos_metas": metas_brutas.get("avisos", []),
        "metas_refeicoes": metas_brutas["refeicoes"],
    }))

    return {
        "cadastro": valores,
        "avaliacao": avaliacao,
        "entrada": entrada,
        "metas": metas,
    }
