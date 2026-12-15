"""
Restrições alimentares que o planejador aceita (o contrato com o roteador/chatbot).

O roteador traduz o que a pessoa escreve ("sigo kosher") para nomes destas listas; o planejador não interpreta
texto livre. Um nome fora das listas levanta EntradaInvalida.

  RESTRICAO : restrição -> (coluna da TBCA, valor exigido, palavras proibidas no nome)
  TIPOS     : tipos de alimento usados em "não misturar no mesmo prato" (ex.: carne e laticínio)
"""
from __future__ import annotations

import re
from collections.abc import Iterable
from numbers import Real
from typing import Any

from .classificador_alimentos import normalizar_texto

# Alias mantido para compatibilidade com testes e módulos existentes.
_norm = normalizar_texto

# ----------------------------------------------------------------------------------------------------------
# ENTRADA DE RESTRIÇÕES (o contrato com o roteador). O roteador/formulário só pode mandar nomes destas listas;
# um nome desconhecido levanta EntradaInvalida (antes, era ignorado em silêncio).
#
# restricoes: restrição -> (coluna da TBCA, valor exigido, palavras proibidas no nome). O alimento sai se a
#   coluna não tiver o valor exigido OU se o nome (com a lista de ingredientes, nas receitas) tiver uma das
#   palavras. As colunas de alérgeno da TBCA foram detectadas pelo nome e 0 quer dizer "não detectado"; as
#   palavras são a segunda rede de segurança.
_PADRAO_PORCO = (
    r"porco|suin|bacon|toucinho|torresmo|banha|presunto|apresuntado|mortadela|salame|\bcopa\b|"
    r"\blombo(?! de (bacalhau|peixe|atum|salmao))|pernil|linguica|calabresa|paio|pepperoni|chouri|salsicha"
)
_PADRAO_FRUTOS_DO_MAR = (
    r"camar|lagost|caranguej|\bsiri\b|marisco|mexilh|ostra|\blula|polvo|vieira|sururu|lambreta|"
    r"molusco|frutos do mar|\bkani"
)
_PADRAO_PEIXE = (
    r"peixe|pescad|atum|sardinha|bacalhau|salmao|tilapia|merluza|corvina|robalo|badejo|abadejo|linguado|"
    r"tainha|anchova|cavala|truta|pirarucu|tambaqui|pacu|surubim|pintado|cacao\b|bagre|namorado|sushi"
)
_PADRAO_OVO_AVE = re.compile(r"ovos?,? (de )?(galinha|codorna)")

RESTRICAO = {
    "vegetariano": ("dieta_vegetariano", 1, None),
    "vegano": ("dieta_vegano", 1, None),
    "pescetariano": (
        None,
        None,
        r"\bboi\b|bovin|carneiro|cordeiro|ovino|cabrito|caprino|vitela|frango|galinha|"
        r"\bperu\b|\bpato\b|chester|figado|charque|carne seca|" + _PADRAO_PORCO,
    ),
    "sem_lactose": ("alergeno_leite", 0, r"\bleite|queijo|manteiga|iogurte|requeijao|creme de leite"),
    "alergia_leite": (
        "alergeno_leite",
        0,
        r"\bleite\b(?! de (coco|soja|amendoa|castanha|arroz|aveia)\b)|queijo|(?<!couve-)(?<!couve, )"
        r"manteiga|iogurte|requeijao|\bnata\b|coalhada|ricota|mucarela|parmesao|catupiry|chantilly|"
        r"casein[ao]|lactoglobulina|lactoalbumina|\bwhey\b",
    ),
    "alergia_ovo": ("alergeno_ovos", 0, r"\bovo|maionese|omelete"),
    "sem_ovo": ("alergeno_ovos", 0, r"\bovo|maionese|omelete"),
    "alergia_gergelim": (None, None, r"gergelim|sesamo|tahine|tahini|ajonjoli"),
    "alergia_trigo": (None, None, r"trigo|wheat|germem de trigo"),
    "alergia_centeio": (None, None, r"centeio|rye"),
    "alergia_cevada": (None, None, r"cevada|barley|malte"),
    "alergia_aveia": (None, None, r"aveia|oat"),
    "celiaco": ("alergeno_gluten", 0, r"trigo|\bpao\b|macarrao|biscoito|aveia|cevada|centeio"),
    "alergia_amendoim": ("alergeno_amendoim", 0, r"amendoim|pacoca|pe de moleque"),
    "alergia_castanhas": (
        "alergeno_castanhas_nozes",
        0,
        r"castanha|\bnoz|nozes|amendoa|avela|pistache|macadamia|pecan|pinoli|pinha",
    ),
    "alergia_soja": ("alergeno_soja", 0, r"\bsoja|tofu|shoyu|misso|edamame|tempeh"),
    "alergia_peixe": ("alergeno_peixes", 0, _PADRAO_PEIXE),
    "alergia_crustaceos": ("alergeno_crustaceos", 0, r"camar|lagost|caranguej|\bsiri\b|\bkani"),
    "sem_carne_vermelha": (
        None,
        None,
        r"\bboi\b|bovin|porco|suin|carneiro|cordeiro|cabrito|linguica|bacon|"
        r"mortadela|presunto|salame|figado|charque|carne seca|toucinho",
    ),
    "sem_carne_bovina": (None, None, r"\bboi\b|bovin|vitela|charque|carne seca|carne de sol|figado bovino"),
    "sem_porco": (None, None, _PADRAO_PORCO),
    "sem_frutos_do_mar": ("alergeno_crustaceos", 0, _PADRAO_FRUTOS_DO_MAR),
    "sem_peixe_sem_escama": (
        None,
        None,
        r"cacao\b|bagre|enguia|moreia|tubarao|arraia|\braia\b|pintado|surubim|"
        r"\bjau\b|mandi\b|piraiba|filhote|pirarara|cachara",
    ),
    "sem_sangue": (None, None, r"molho pardo|cabidela|chouri|morcela|sarapatel|sangue"),
    "sem_alcool": (
        None,
        None,
        r"(?<!vinagre de )vinho|cerveja|cachaca|conhaque|\brum\b|licor|vodka|whisky|"
        r"\bsaque\b|\bsake\b|marsala|flambad",
    ),
}

# nao_misturar: pares de TIPOS que não podem estar no mesmo prato (por exemplo, carne e laticínio). Tipo ->
#   (coluna da TBCA que marca o tipo, palavras no nome). O par vale para a combinação inteira e também dentro de
#   um prato pronto (um strogonoff com creme de leite já junta ave e laticínio).
TIPOS = {
    "carne": (
        None,
        r"\bboi\b|bovin|carneiro|cordeiro|ovino|cabrito|caprino|vitela|figado|charque|carne seca|"
        r"\bcarne\b(?!,? (de )?(soja|frango|peru|pato|galinha|chester|peixe))|" + _PADRAO_PORCO,
    ),
    "ave": (None, r"frango|galinha|\bperu\b|\bpato\b|chester|codorna"),
    "peixe": ("alergeno_peixes", _PADRAO_PEIXE),
    "frutos_do_mar": ("alergeno_crustaceos", _PADRAO_FRUTOS_DO_MAR),
    # só pelas palavras: a coluna de leite da TBCA marca a couve-manteiga
    "laticinio": (
        None,
        r"\bleite\b(?! de (coco|soja|amendoa|castanha|arroz|aveia))|queijo|(?<!couve-)(?<!couve, )"
        r"manteiga|iogurte|requeijao|creme de leite|\bnata\b|coalhada|ricota|mucarela|parmesao|"
        r"catupiry|chantilly",
    ),
}


def vetar_por_alergia_leite(item: Any, nome_normalizado: str) -> bool:
    """Veta ingredientes com sinal de leite ou sem informação utilizável no catálogo."""
    return vetar_por_restricao(item, "alergia_leite", nome_normalizado)


def vetar_por_restricao(item: Any, restricao: str, nome_normalizado: str) -> bool:
    """Exige informação numérica explícita; dado ausente ou inválido não autoriza."""
    coluna, valor_exigido, padrao = RESTRICAO[restricao]
    if coluna and not _informacao_compativel(item.get(coluna), valor_exigido):
        return True
    return bool(padrao and re.search(padrao, nome_normalizado))


def _informacao_compativel(valor: Any, valor_exigido: int) -> bool:
    if isinstance(valor, bool) or not isinstance(valor, Real):
        return False
    return bool(valor == valor_exigido)


class EntradaInvalida(ValueError):
    """Restrição ou tipo que o Montador não conhece (o roteador mandou um nome fora das listas)."""


def _validar_restricoes(restricoes: Iterable[str]) -> list[str]:
    """Valida e normaliza a lista de restrições aceitas pelo planejador."""
    lista_restricoes = list(restricoes)
    desconhecidas = [nome for nome in lista_restricoes if nome not in RESTRICAO]
    if desconhecidas:
        raise EntradaInvalida(
            f"restrição desconhecida: {', '.join(desconhecidas)}; "
            f"as aceitas são: {', '.join(RESTRICAO)}"
        )
    return lista_restricoes


def _validar_pares_nao_misturar(nao_misturar: Iterable[Iterable[str]]) -> list[tuple[str, str]]:
    """Valida e normaliza os pares de tipos que não podem ser combinados."""
    pares_validados: list[tuple[str, str]] = []
    for par in nao_misturar:
        par_normalizado = tuple(par)
        possui_tipo_invalido = any(tipo not in TIPOS for tipo in par_normalizado)
        if len(par_normalizado) != 2 or possui_tipo_invalido or par_normalizado[0] == par_normalizado[1]:
            raise EntradaInvalida(
                f"par de não misturar inválido: {list(par_normalizado)}; "
                f"use dois tipos diferentes entre: {', '.join(TIPOS)}"
            )
        pares_validados.append((par_normalizado[0], par_normalizado[1]))
    return pares_validados


def validar_entrada(
    restricoes: Iterable[str] = (),
    nao_misturar: Iterable[Iterable[str]] = (),
) -> tuple[list[str], list[tuple[str, str]]]:
    """Confere a entrada e devolve (restricoes, nao_misturar) normalizados. Levanta EntradaInvalida."""
    return _validar_restricoes(restricoes), _validar_pares_nao_misturar(nao_misturar)


def _item_possui_coluna_ativa(item: Any, coluna_tbca: str | None) -> bool:
    """Verifica se a coluna informada da TBCA está presente e marcada como ativa (1)."""
    if not coluna_tbca or item is None:
        return False
    if coluna_tbca not in item.index:
        return False
    return int(item[coluna_tbca]) == 1


def _alimento_corresponde_ao_tipo(
    nome_normalizado: str,
    item: Any,
    coluna_tbca: str | None,
    padrao_regex: str,
) -> bool:
    """Indica se o alimento pertence ao tipo pela coluna da TBCA ou pelo nome normalizado."""
    if _item_possui_coluna_ativa(item, coluna_tbca):
        return True
    return bool(re.search(padrao_regex, nome_normalizado))


def tipos_do_alimento(nome_norm: str, item: Any = None) -> set[str]:
    """Conjunto de TIPOS do alimento (ou prato) pelo nome sem acento e, se houver, pelas colunas da TBCA.

    Ovo de galinha não é ave.
    """
    nome_sem_ovo_ave = _PADRAO_OVO_AVE.sub("ovo", nome_norm)
    return {
        nome_tipo
        for nome_tipo, (coluna_tbca, padrao_regex) in TIPOS.items()
        if _alimento_corresponde_ao_tipo(nome_sem_ovo_ave, item, coluna_tbca, padrao_regex)
    }


def par_proibido(
    tipos: set[str] | frozenset[str],
    nao_misturar: Iterable[tuple[str, str]],
) -> tuple[str, str] | None:
    """O primeiro par de nao_misturar coberto pelo conjunto de tipos, ou None."""
    for par in nao_misturar:
        primeiro_tipo, segundo_tipo = par
        if primeiro_tipo in tipos and segundo_tipo in tipos:
            return par
    return None
