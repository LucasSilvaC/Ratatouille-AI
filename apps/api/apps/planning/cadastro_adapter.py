"""Adaptador determinístico do cadastro completo (Guardião) para o contrato do Planejador."""

from datetime import date
from functools import lru_cache
import os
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
from ratatouille_agents.agents.guardiao import StatusAtendimento
from ratatouille_agents.agents.guardiao.guardiao_api import analisar_cadastro
from ratatouille_agents.agents.guardiao.integracao import (
    IntegracaoGuardiaoInvalida, bloqueado_pela_matriz, carregar_politicas_aprovadas,
    entrada_planejador_do_guardiao, liberado_pela_matriz, mapear_restricoes_deterministicas,
)

from .errors import ConflitoSessao, EntradaInvalida, PlanejadorIndisponivel
from .policies import versao_politicas


REGIOES_VALIDAS = frozenset({"Brasil", "Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"})
PRONOMES_VALIDOS = frozenset({"", "ela/dela", "ele/dele", "elu/delu"})
SEXOS_VALIDOS = frozenset({"F", "M"})
METODOS_VALIDOS = frozenset({"anjos", "eer2023"})
TIPOS_NAO_MISTURAR = frozenset({"carne", "ave", "peixe", "frutos_do_mar", "laticinio"})

PAL_FAIXAS = (
    (1.40, 1.54, "Sedentário", "inativo"),
    (1.55, 1.69, "Leve", "pouco_ativo"),
    (1.70, 1.99, "Moderado", "ativo"),
    (2.00, 2.40, "Vigoroso", "muito_ativo"),
)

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
    itens, descartados = limpar_lista(texto)
    mapeados: list[str] = []
    nao_mapeados: list[str] = ["Declaração alimentar não validável"] if descartados else []
    tabela = SINONIMOS[grupo]
    for item in itens:
        normalizado = _normalizar_busca(item)
        if normalizado in tabela:
            mapeados.append(tabela[normalizado])
            continue
        nao_mapeados.append(item)
    return mapeados, nao_mapeados


def _dados_guardiao(valores, alergias_ids, alergias_livres, intol_ids, intol_livres):
    nomes_refeicoes = {
        "cafe": "cafe_da_manha", "lanche_manha": "lanche_da_manha", "almoco": "almoco",
        "lanche_tarde": "lanche_da_tarde", "jantar": "jantar", "ceia": "ceia",
    }
    nomes_alergias = {**LABELS_ALERGIAS, "gergelim": "Gergelim"}
    nomes_condicoes = {**LABELS_CONDICOES, "sii": "Síndrome do intestino irritável (SII)"}
    return {
        "data_nascimento": valores["data_nascimento"], "regiao": valores["regiao"],
        "altura_cm": round(valores["altura"] * 1000) / 10, "peso_kg": valores["peso"],
        "sexo_biologico": valores["sexo"], "atividade_pal": valores["pal"],
        "gestante": valores["gestante"], "amamentando": valores["amamentando"],
        "estilo_alimentar": valores["estilo_alimentar"],
        "alergias": [nomes_alergias[x] for x in alergias_ids] + alergias_livres,
        "intolerancias": [LABELS_INTOLERANCIAS[x] for x in intol_ids] + intol_livres,
        "condicoes_saude": [nomes_condicoes[x] for x in valores["condicoes_saude"]],
        "refeicoes": [nomes_refeicoes[x] for x in valores["refeicoes"]],
        "nao_gosta": "",
    }


def _itens_guardiao(dados, politicas):
    liberado = liberado_pela_matriz(politicas)
    bloqueado = bloqueado_pela_matriz(politicas)
    itens = []
    for categoria, grupo, declaracoes in (
        ("estilo alimentar", "Estilo", [dados["estilo_alimentar"]]),
        ("alergia", "Alergia", dados["alergias"]),
        ("intolerância", "Intolerância", dados["intolerancias"]),
        ("condição de saúde", "Condição", dados["condicoes_saude"]),
    ):
        for declaracao in declaracoes:
            veto = bloqueado(categoria, declaracao)
            resolvido = liberado(categoria, declaracao) or mapear_restricoes_deterministicas(categoria, declaracao) is not None
            itens.append({
                "grupo": grupo, "label": declaracao, "status": "NAO" if veto else "ATENDE" if resolvido else "PARCIAL",
                "motivo": "Veto da política aprovada." if veto else "Regra determinística ou política aprovada."
                          if resolvido else "Declaração exige análise de segurança.",
            })
    return itens


@lru_cache(maxsize=1)
def _criar_consultor_nutripedia():
    try:
        from ratatouille_agents.agents.guardiao.nutripedia import (
            GeradorGemini, criar_nutripedia, responder,
        )
        from ratatouille_agents.agents.guardiao.nutripedia.config import obter_chave_gemini
        chave = obter_chave_gemini()
        if not chave:
            raise PlanejadorIndisponivel()
        nutripedia, gerador = criar_nutripedia(), GeradorGemini(chave)
    except (ImportError, OSError, ValueError, RuntimeError):
        raise PlanejadorIndisponivel() from None
    return lambda pergunta: responder(nutripedia, gerador, pergunta)


def avaliar_cadastro(
    cadastro: dict, *, nao_misturar=None, metodo: str | None = None,
    hoje: date | None = None, consultor_nutripedia=None, extrator_politica=None,
) -> dict:
    data_ref = hoje or date.today()
    valores, anos = _validar_cadastro(cadastro, hoje=data_ref)
    pares_nao_misturar = _validar_nao_misturar(nao_misturar)
    metodo_escolhido = "anjos" if metodo is None else metodo
    if type(metodo_escolhido) is not str or metodo_escolhido not in METODOS_VALIDOS:
        raise EntradaInvalida()
    bloqueios = []
    if anos < 18:
        bloqueios.append("Menores de 18 anos exigem acompanhamento especializado.")
    if valores["gestante"] or valores["amamentando"]:
        bloqueios.append("Gestação ou amamentação exigem acompanhamento especializado.")
    avaliacao = {
        "status": "BLOQUEIA" if bloqueios else "ATENDE", "idade": anos,
        "pal_faixa": _faixa_pal(valores["pal"])[0], "pendencias": [],
        "bloqueios": bloqueios, "motivos": list(bloqueios), "avisos": [],
        "restricoes_fora_schema": [], "itens": [],
    }
    resposta = {"cadastro": valores, "avaliacao": avaliacao, "entrada": None, "metas": None}
    if bloqueios:
        return resposta
    alergias_livres, alergias_desconhecidas = _mapear_texto_livre("alergia", valores["alergia_outra"])
    intol_livres, intol_desconhecidas = _mapear_texto_livre("intolerancia", valores["intolerancia_outra"])
    alergias = list(dict.fromkeys([*valores["alergias"], *alergias_livres]))
    intolerancias = list(dict.fromkeys([*valores["intolerancias"], *intol_livres]))
    dados = _dados_guardiao(valores, alergias, alergias_desconhecidas, intolerancias, intol_desconhecidas)
    try:
        refeicoes_por_dia_da_lista(dados["refeicoes"])
    except ValueError:
        raise EntradaInvalida() from None
    versao_atual = versao_politicas()
    try:
        politicas = carregar_politicas_aprovadas()
    except (OSError, ValueError):
        raise PlanejadorIndisponivel() from None
    avaliacao["itens"] = _itens_guardiao(dados, politicas)
    if consultor_nutripedia is None and os.getenv("GUARDIAO_RAG_HABILITADO", "false").lower() == "true":
        consultor_nutripedia = _criar_consultor_nutripedia()
    extrator_criado = None
    if (
        extrator_politica is None and consultor_nutripedia is not None
        and os.getenv("GUARDIAO_EXTRACAO_HABILITADA", "false").lower() == "true"
    ):
        from ratatouille_agents.agents.guardiao.guardiao_llm import ExtratorPoliticaOpenAI
        from ratatouille_agents.agents.planejador.tools.regras_nutricionais.restricoes_alimentares import RESTRICAO
        extrator_criado = ExtratorPoliticaOpenAI(restricoes_validas=set(RESTRICAO))
        extrator_politica = extrator_criado
    try:
        guardiao = analisar_cadastro(
            dados, data_referencia=data_ref, consultor_nutripedia=consultor_nutripedia,
            extrator_politica=extrator_politica, liberado_pela_matriz=liberado_pela_matriz(politicas),
            bloqueado_pela_matriz=bloqueado_pela_matriz(politicas),
            restricoes_deterministicas=mapear_restricoes_deterministicas,
        )
    except (ValueError, TypeError):
        raise EntradaInvalida() from None
    finally:
        if extrator_criado is not None and hasattr(extrator_criado, "close"):
            extrator_criado.close()
    permitido = guardiao.status_atendimento in {StatusAtendimento.PERMITIDO, StatusAtendimento.COM_CUIDADOS}
    avaliacao.update({
        "politicas_versao": versao_atual,
        "status": ("PARCIAL" if guardiao.status_atendimento == StatusAtendimento.COM_CUIDADOS else "ATENDE")
                  if permitido else "BLOQUEIA",
        "status_guardiao": guardiao.status_atendimento.value,
        "pendencias": [p.descricao for p in guardiao.pendencias],
        "motivos": [guardiao.justificativa.resumo],
        "avisos": [a.descricao for a in guardiao.alertas],
        "guardiao": guardiao.model_dump(mode="json", exclude={"perfil_validado"}),
    })
    if not permitido:
        avaliacao["bloqueios"] = [guardiao.justificativa.resumo]
        return resposta
    try:
        entrada = entrada_planejador_do_guardiao(
            guardiao, data_referencia=data_ref, politicas_aprovadas=politicas,
        )
    except IntegracaoGuardiaoInvalida:
        avaliacao["status"] = "BLOQUEIA"
        avaliacao["bloqueios"] = ["As declarações não possuem regras executáveis aprovadas."]
        return resposta
    nao_gosta, descartados = limpar_lista(valores["nao_gosta"])
    avisos = list(entrada.get("avisos", []))
    if alergias:
        avisos.append("Contaminação cruzada não verificável: verifique rótulos e preparo.")
    if valores["condicoes_saude"]:
        avisos.append("Sem avaliação clínica: este planejamento não substitui orientação profissional.")
    if descartados:
        avisos.append("Alguns termos informados em 'não gosta' foram ignorados na sanitização.")
    entrada.update({"nao_misturar": pares_nao_misturar, "nao_gosta": nao_gosta,
                    "avisos": list(dict.fromkeys(avisos))})
    avaliacao["avisos"] = entrada["avisos"]
    nome = _limpar_nome(valores["nome"])
    if nome:
        entrada["nome"] = nome
    entrada["dados_dri"].update({"metodo": metodo_escolhido,
                                  "gestante": valores["gestante"], "amamentando": valores["amamentando"]})
    try:
        validar_entrada_planejador(entrada)
        metas_brutas = metas_da_entrada(entrada)
    except (ValueError, TypeError):
        raise EntradaInvalida() from None
    resposta["entrada"] = entrada
    if versao_politicas() != versao_atual:
        raise ConflitoSessao()
    resposta["metas"] = json.loads(para_json({
        "energia_dia_kcal": metas_brutas["dia"]["energia_kcal"], "metodo": metas_brutas["metodo"],
        "refeicoes": [r for r in GRUPOS_REFEICAO if r in metas_brutas["refeicoes"]],
        "avisos_metas": metas_brutas.get("avisos", []), "metas_refeicoes": metas_brutas["refeicoes"],
    }))
    return resposta
