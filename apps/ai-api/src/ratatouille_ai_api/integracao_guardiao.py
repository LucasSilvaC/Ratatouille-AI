"""Adaptador com bloqueio explícito entre o resultado do Guardião e o Planejador.

Além das restrições aprovadas na matriz, a entrada do Planejador leva:
  * ingredientes_excluidos do ResultadoGuardiao (identificador, motivo e fonte);
  * o bloco estruturado da ficha que a linha aprovada da matriz aponta (coluna opcional
    "Ficha aprovada", caminho relativo à pasta de fichas). O bloco fica no topo da ficha,
    entre duas linhas "---", uma chave por linha, listas em JSON:

        ---
        excluir_alimentos: ["limão", "laranja"]
        excluir_criterios: ["frituras"]
        carboidrato_pct: [45, 55]
        gordura_pct: [20, 35]
        revisado_por: Nome de quem revisou
        ---

    Só vale com revisado_por preenchido; um bloco sem revisão numa ficha aprovada bloqueia
    a sessão. Ficha sem bloco não acrescenta nada.

Para testar sem mexer na matriz real: RATATOUILLE_MATRIZ_POLITICAS aponta outra matriz e
RATATOUILLE_FICHAS_DIR outra pasta de fichas.
"""

from __future__ import annotations

import csv
import json
import os
import re
import unicodedata
from datetime import date
from pathlib import Path
from typing import Literal, Mapping

from pydantic import BaseModel, ConfigDict, Field
from ratatouille_agents.agents.guardiao import (
    CategoriaConsultaNutripedia,
    ResultadoGuardiao,
    StatusAtendimento,
)
from ratatouille_recommendation.restricoes import validar_entrada


class IntegracaoGuardiaoInvalida(ValueError):
    """O resultado não pode ser representado com segurança pelo Planejador."""


class PoliticaAprovadaGuardiao(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    estado_revisao: Literal["APROVADA"]
    politica: Literal["ATENDE", "NAO_ATENDE", "INCONCLUSIVO"]
    ids_planejador_aprovados: tuple[str, ...] = ()
    fonte_criterio_aprovacao: str = Field(min_length=1)
    ficha: str | None = None


ChavePolitica = tuple[str, str]
CatalogoPoliticas = Mapping[ChavePolitica, PoliticaAprovadaGuardiao]

MATRIZ_POLITICAS = (
    Path(__file__).resolve().parents[4]
    / "packages"
    / "agents"
    / "evals"
    / "guardiao"
    / "matriz_politicas_guardiao.csv"
)
FICHAS = (
    Path(__file__).resolve().parents[4]
    / "packages"
    / "agents"
    / "data"
    / "nutripedia"
    / "fichas"
)
CHAVES_BLOCO_FICHA = {
    "excluir_alimentos",
    "excluir_criterios",
    "carboidrato_pct",
    "gordura_pct",
    "revisado_por",
}
CATEGORIAS_MATRIZ = {
    "estilo alimentar": CategoriaConsultaNutripedia.ESTILO_ALIMENTAR.value,
    "alergia": CategoriaConsultaNutripedia.ALERGIA.value,
    "intolerancia": CategoriaConsultaNutripedia.INTOLERANCIA.value,
    "condicao de saude": CategoriaConsultaNutripedia.CONDICAO_SAUDE.value,
    "condicao fora do cadastro": CategoriaConsultaNutripedia.CONDICAO_SAUDE.value,
}

REGIOES_PLANEJADOR = {
    "Brasil",
    "Norte",
    "Nordeste",
    "Centro-Oeste",
    "Sudeste",
    "Sul",
}

# Deterministic mappings for explicit form selections. The matrix can add reviewed
# guidance and vetoes, but known restrictions do not require a matrix row.
_ESTILOS_RESTRICOES = {
    "onivora": [],
    "semivegetariana": ["sem_carne_vermelha"],
    "vegetariana": ["vegano"],
    "ovolactovegetariana": ["vegetariano"],
    "lactovegetariana": ["vegetariano", "sem_ovo"],
    "vegana": ["vegano"],
    "pescetariana": ["pescetariano"],
    "mediterranea": [],
}
_ALERGIAS_RESTRICOES = {
    "ovo": ["alergia_ovo"], "leite (aplv)": ["alergia_leite"],
    "amendoim": ["alergia_amendoim"], "soja": ["alergia_soja"],
    "peixes": ["alergia_peixe"], "crustaceos": ["alergia_crustaceos"],
    "gergelim": ["alergia_gergelim"], "trigo": ["alergia_trigo"],
    "centeio": ["alergia_centeio"], "cevada": ["alergia_cevada"],
    "aveia": ["alergia_aveia"],
    "amendoa": ["alergia_castanhas"], "avela": ["alergia_castanhas"],
    "castanha-de-caju": ["alergia_castanhas"],
    "castanha-do-brasil": ["alergia_castanhas"],
    "macadamia": ["alergia_castanhas"], "noz": ["alergia_castanhas"],
    "peca": ["alergia_castanhas"], "pistache": ["alergia_castanhas"],
    "pinoli": ["alergia_castanhas"],
}
_INTOLERANCIAS_RESTRICOES = {
    "lactose": ["sem_lactose"], "gluten": ["celiaco"],
    "frutos do mar": ["sem_frutos_do_mar"],
    "carne de porco": ["sem_porco"],
}


def mapear_restricoes_deterministicas(categoria: str, declaracao: str) -> list[str] | None:
    """Map explicit choices to known IDs; None means interpretation is still needed."""
    mapas = {
        CategoriaConsultaNutripedia.ESTILO_ALIMENTAR.value: _ESTILOS_RESTRICOES,
        CategoriaConsultaNutripedia.ALERGIA.value: _ALERGIAS_RESTRICOES,
        CategoriaConsultaNutripedia.INTOLERANCIA.value: _INTOLERANCIAS_RESTRICOES,
    }
    mapa = mapas.get(categoria)
    if mapa is None:
        return None
    return mapa.get(_normalizar_chave(declaracao))


def _normalizar_chave(valor: str) -> str:
    normalizado = unicodedata.normalize("NFKD", valor).casefold()
    sem_acentos = "".join(
        caractere for caractere in normalizado
        if not unicodedata.combining(caractere)
    )
    return " ".join(sem_acentos.split())


def _caminho_matriz() -> Path:
    return Path(os.environ.get("RATATOUILLE_MATRIZ_POLITICAS") or MATRIZ_POLITICAS)


def _pasta_fichas() -> Path:
    return Path(os.environ.get("RATATOUILLE_FICHAS_DIR") or FICHAS)


def carregar_politicas_aprovadas(
    caminho: Path | None = None,
) -> dict[ChavePolitica, PoliticaAprovadaGuardiao]:
    """Lê somente decisões manuais explicitamente aprovadas na matriz."""
    caminho = caminho or _caminho_matriz()
    politicas: dict[ChavePolitica, PoliticaAprovadaGuardiao] = {}
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=";")
        colunas = set(leitor.fieldnames or [])
        colunas_obrigatorias = {
            "Categoria",
            "Declaracao do formulario",
            "Politica aprovada (manual)",
            "IDs Planejador aprovados",
            "Fonte/criterio de aprovacao",
            "Estado da revisao",
        }
        faltantes = colunas_obrigatorias - colunas
        if faltantes:
            raise IntegracaoGuardiaoInvalida(
                f"matriz de políticas sem colunas obrigatórias: {', '.join(sorted(faltantes))}"
            )

        for numero_linha, linha in enumerate(leitor, start=2):
            if _normalizar_chave(linha["Estado da revisao"]) != "aprovada":
                continue

            categoria = CATEGORIAS_MATRIZ.get(
                _normalizar_chave(linha["Categoria"])
            )
            if categoria is None:
                raise IntegracaoGuardiaoInvalida(
                    f"categoria desconhecida na matriz, linha {numero_linha}"
                )
            declaracao = linha["Declaracao do formulario"].strip()
            politica = linha["Politica aprovada (manual)"].strip().upper()
            if politica not in {"ATENDE", "NAO_ATENDE", "INCONCLUSIVO"}:
                raise IntegracaoGuardiaoInvalida(
                    f"política aprovada inválida na matriz, linha {numero_linha}"
                )
            criterio = linha["Fonte/criterio de aprovacao"].strip()
            if not declaracao or not criterio:
                raise IntegracaoGuardiaoInvalida(
                    f"declaração ou critério de aprovação ausente na matriz, linha {numero_linha}"
                )

            ids_serializados = linha["IDs Planejador aprovados"].strip()
            try:
                ids = json.loads(ids_serializados) if ids_serializados else []
            except json.JSONDecodeError as erro:
                raise IntegracaoGuardiaoInvalida(
                    f"IDs aprovados devem ser uma lista JSON na linha {numero_linha}"
                ) from erro
            if not isinstance(ids, list) or any(not isinstance(item, str) for item in ids):
                raise IntegracaoGuardiaoInvalida(
                    f"IDs aprovados devem ser uma lista de textos na linha {numero_linha}"
                )
            if len(set(ids)) != len(ids):
                raise IntegracaoGuardiaoInvalida(
                    f"IDs aprovados repetidos na matriz, linha {numero_linha}"
                )
            try:
                validar_entrada(restricoes=ids)
            except ValueError as erro:
                raise IntegracaoGuardiaoInvalida(
                    f"ID de Planejador inválido na matriz, linha {numero_linha}: {erro}"
                ) from erro

            ficha = (linha.get("Ficha aprovada") or "").strip() or None
            chave = (categoria, _normalizar_chave(declaracao))
            if chave in politicas:
                raise IntegracaoGuardiaoInvalida(
                    f"política aprovada duplicada na matriz, linha {numero_linha}"
                )
            politicas[chave] = PoliticaAprovadaGuardiao(
                estado_revisao="APROVADA",
                politica=politica,
                ids_planejador_aprovados=tuple(ids),
                fonte_criterio_aprovacao=criterio,
                ficha=ficha,
            )
    return politicas


def liberado_pela_matriz(catalogo: CatalogoPoliticas):
    """Função para o analisar_cadastro: a declaração tem política ATENDE aprovada?"""
    def liberado(categoria: str, declaracao: str) -> bool:
        politica = catalogo.get((categoria, _normalizar_chave(declaracao)))
        return (
            isinstance(politica, PoliticaAprovadaGuardiao)
            and politica.estado_revisao == "APROVADA"
            and politica.politica == "ATENDE"
            and bool(politica.fonte_criterio_aprovacao.strip())
        )
    return liberado


def bloqueado_pela_matriz(catalogo: CatalogoPoliticas):
    """Função para o analisar_cadastro: a política aprovada é NAO_ATENDE?"""
    def bloqueado(categoria: str, declaracao: str) -> bool:
        politica = catalogo.get((categoria, _normalizar_chave(declaracao)))
        return (
            isinstance(politica, PoliticaAprovadaGuardiao)
            and politica.estado_revisao == "APROVADA"
            and politica.politica == "NAO_ATENDE"
        )
    return bloqueado


def ler_bloco_ficha(caminho: Path) -> dict | None:
    """O bloco estruturado no topo da ficha, ou None se ela não tem bloco."""
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    if not linhas or linhas[0].strip() != "---":
        return None
    try:
        fim = next(i for i in range(1, len(linhas)) if linhas[i].strip() == "---")
    except StopIteration as erro:
        raise IntegracaoGuardiaoInvalida(
            f"bloco da ficha {caminho.name} sem a linha de fechamento ---"
        ) from erro
    # linhas recuadas continuam a chave de cima: o prettier quebra listas longas em várias linhas
    # (e deixa vírgula antes do "]")
    logicas: list[tuple[int, str]] = []
    for numero, linha in enumerate(linhas[1:fim], start=2):
        if not linha.strip():
            continue
        if linha[:1].isspace() and logicas:
            logicas[-1] = (logicas[-1][0], logicas[-1][1] + " " + linha.strip())
        else:
            logicas.append((numero, linha))
    bloco: dict = {}
    for numero, linha in logicas:
        linha = re.sub(r",\s*\]", "]", linha)
        chave, separador, valor = linha.partition(":")
        chave, valor = chave.strip(), valor.strip()
        if not separador or chave not in CHAVES_BLOCO_FICHA:
            raise IntegracaoGuardiaoInvalida(
                f"linha {numero} do bloco da ficha {caminho.name}: chave desconhecida"
            )
        if chave in bloco:
            raise IntegracaoGuardiaoInvalida(
                f"linha {numero} do bloco da ficha {caminho.name}: chave repetida"
            )
        if chave == "revisado_por":
            bloco[chave] = valor
            continue
        try:
            lista = json.loads(valor) if valor else []
        except json.JSONDecodeError as erro:
            raise IntegracaoGuardiaoInvalida(
                f"linha {numero} do bloco da ficha {caminho.name}: use uma lista JSON"
            ) from erro
        if not isinstance(lista, list):
            raise IntegracaoGuardiaoInvalida(
                f"linha {numero} do bloco da ficha {caminho.name}: use uma lista JSON"
            )
        if chave.endswith("_pct"):
            if lista and (
                len(lista) != 2
                or not all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in lista)
            ):
                raise IntegracaoGuardiaoInvalida(
                    f"linha {numero} do bloco da ficha {caminho.name}: use [mínimo, máximo]"
                )
        elif not all(isinstance(x, str) and x.strip() for x in lista):
            raise IntegracaoGuardiaoInvalida(
                f"linha {numero} do bloco da ficha {caminho.name}: use uma lista de textos"
            )
        bloco[chave] = lista
    return bloco


def _campos_da_ficha(declaracao: str, ficha: str) -> dict[str, list]:
    """O que o bloco da ficha acrescenta à entrada do Planejador."""
    pasta = _pasta_fichas().resolve()
    caminho = (pasta / ficha).resolve()
    if pasta not in caminho.parents or caminho.suffix != ".md":
        raise IntegracaoGuardiaoInvalida(f"ficha aprovada fora da pasta de fichas: {ficha}")
    if not caminho.is_file():
        raise IntegracaoGuardiaoInvalida(f"ficha aprovada não encontrada: {ficha}")
    bloco = ler_bloco_ficha(caminho)
    if not bloco:
        return {}
    revisado_por = str(bloco.get("revisado_por") or "").strip()
    if not revisado_por:
        raise IntegracaoGuardiaoInvalida(
            f"a ficha {ficha} tem bloco de orientações sem revisado_por; nenhuma sessão foi criada"
        )
    campos: dict[str, list] = {
        "ingredientes_excluidos": [
            {"identificador": alimento, "motivo": declaracao, "fonte": ficha}
            for alimento in bloco.get("excluir_alimentos", [])
        ],
        "criterios_excluidos": [
            {"criterio": criterio, "motivo": declaracao, "fonte": ficha}
            for criterio in bloco.get("excluir_criterios", [])
        ],
        "faixas_macro": [],
    }
    faixa = {
        chave: bloco[chave]
        for chave in ("carboidrato_pct", "gordura_pct")
        if bloco.get(chave)
    }
    if faixa:
        campos["faixas_macro"].append(
            {**faixa, "revisado_por": revisado_por, "motivo": declaracao, "fonte": ficha}
        )
    return campos


MOTIVO_RELACAO = {
    "DECLARADO_DIRETAMENTE": "declarado pela pessoa",
    "DERIVADO_VERIFICADO": "derivado verificado pelo Guardião",
}


def _ingrediente_excluido(ingrediente) -> dict:
    proveniencia = ingrediente.proveniencia
    fonte = proveniencia.referencia + (
        f" (versão {proveniencia.versao})" if proveniencia.versao else ""
    )
    relacao = getattr(ingrediente.relacao, "value", str(ingrediente.relacao))
    return {
        "identificador": ingrediente.identificador,
        "motivo": MOTIVO_RELACAO.get(relacao, relacao),
        "fonte": fonte,
    }


def _politica_aprovada(
    catalogo: CatalogoPoliticas,
    categoria: str,
    declaracao: str,
) -> PoliticaAprovadaGuardiao:
    chave = (categoria, _normalizar_chave(declaracao))
    politica = catalogo.get(chave)
    if politica is None:
        raise IntegracaoGuardiaoInvalida(
            f"não há política aprovada para {categoria}: {declaracao}"
        )
    if not isinstance(politica, PoliticaAprovadaGuardiao):
        raise IntegracaoGuardiaoInvalida(
            f"a política para {categoria}: {declaracao} não tem formato válido"
        )
    if politica.estado_revisao != "APROVADA":
        raise IntegracaoGuardiaoInvalida(
            f"a política para {categoria}: {declaracao} não foi aprovada"
        )
    if politica.politica != "ATENDE":
        raise IntegracaoGuardiaoInvalida(
            f"a política para {categoria}: {declaracao} não permite gerar plano"
        )
    if not politica.fonte_criterio_aprovacao.strip():
        raise IntegracaoGuardiaoInvalida(
            f"a política para {categoria}: {declaracao} não tem critério de aprovação"
        )
    return politica


def entrada_planejador_do_guardiao(
    resultado: ResultadoGuardiao,
    *,
    data_referencia: date | None = None,
    politicas_aprovadas: CatalogoPoliticas | None = None,
) -> dict:
    """Converte apenas declarações aprovadas em uma entrada validável pelo Planejador."""
    if resultado.status_atendimento not in {
        StatusAtendimento.PERMITIDO,
        StatusAtendimento.COM_CUIDADOS,
    }:
        raise IntegracaoGuardiaoInvalida(
            f"status {resultado.status_atendimento.value} não permite gerar plano"
        )
    catalogo = (
        carregar_politicas_aprovadas()
        if politicas_aprovadas is None
        else politicas_aprovadas
    )
    perfil = resultado.perfil_validado
    restricoes_resultado = [
        restricao.identificador for restricao in resultado.restricoes
    ]
    validar_entrada(restricoes=restricoes_resultado)
    restricoes_politicas: list[str] = []
    campos_fichas: dict[str, list] = {
        "ingredientes_excluidos": [
            _ingrediente_excluido(ingrediente)
            for ingrediente in resultado.ingredientes_excluidos
        ],
        "criterios_excluidos": [],
        "faixas_macro": [],
    }

    declaracoes = (
        (CategoriaConsultaNutripedia.ESTILO_ALIMENTAR.value, [perfil.estilo_alimentar.value]),
        (CategoriaConsultaNutripedia.ALERGIA.value, perfil.alergias),
        (CategoriaConsultaNutripedia.INTOLERANCIA.value, perfil.intolerancias),
        (CategoriaConsultaNutripedia.CONDICAO_SAUDE.value, perfil.condicoes_saude),
    )
    for categoria, itens in declaracoes:
        for declaracao in itens:
            chave = (categoria, _normalizar_chave(declaracao))
            politica_existente = catalogo.get(chave)
            restricoes_diretas = mapear_restricoes_deterministicas(categoria, declaracao)
            if categoria == CategoriaConsultaNutripedia.ESTILO_ALIMENTAR.value:
                if politica_existente is not None and politica_existente.politica == "NAO_ATENDE":
                    raise IntegracaoGuardiaoInvalida("estilo alimentar vetado pela matriz")
                if restricoes_diretas is None:
                    raise IntegracaoGuardiaoInvalida(f"estilo alimentar desconhecido: {declaracao}")
                restricoes_politicas.extend(restricoes_diretas)
                if politica_existente is not None and politica_existente.politica == "ATENDE":
                    restricoes_politicas.extend(politica_existente.ids_planejador_aprovados)
                    if politica_existente.ficha:
                        for campo, itens_ficha in _campos_da_ficha(declaracao, politica_existente.ficha).items():
                            campos_fichas[campo].extend(itens_ficha)
                continue
            if categoria in {
                CategoriaConsultaNutripedia.ALERGIA.value,
                CategoriaConsultaNutripedia.INTOLERANCIA.value,
            } and restricoes_diretas is not None:
                if politica_existente is not None and politica_existente.politica == "NAO_ATENDE":
                    raise IntegracaoGuardiaoInvalida("Declaracao vetada pela matriz.")
                restricoes_politicas.extend(restricoes_diretas)
                if politica_existente is not None and politica_existente.politica == "ATENDE":
                    restricoes_politicas.extend(politica_existente.ids_planejador_aprovados)
                    if politica_existente.ficha:
                        for campo, itens_ficha in _campos_da_ficha(declaracao, politica_existente.ficha).items():
                            campos_fichas[campo].extend(itens_ficha)
                continue
            regra_fonte = next(
                (
                    regra for regra in resultado.regras_operacionais
                    if regra.categoria.value == categoria
                    and _normalizar_chave(regra.declaracao) == chave[1]
                ),
                None,
            )
            regra_fonte_aplicavel = (
                regra_fonte is not None
                and categoria == CategoriaConsultaNutripedia.CONDICAO_SAUDE.value
            )
            if regra_fonte_aplicavel:
                if politica_existente is not None and politica_existente.politica == "NAO_ATENDE":
                    raise IntegracaoGuardiaoInvalida(
                        f"policy veto for {categoria}: {declaracao}"
                    )
                try:
                    validar_entrada(restricoes=regra_fonte.restricoes_planejador)
                except ValueError as erro:
                    raise IntegracaoGuardiaoInvalida(
                        f"cited rule contains an invalid restriction: {erro}"
                    ) from erro
                restricoes_politicas.extend(regra_fonte.restricoes_planejador)
                if politica_existente is None or politica_existente.politica != "ATENDE":
                    continue
            politica = _politica_aprovada(catalogo, categoria, declaracao)
            da_ficha = _campos_da_ficha(declaracao, politica.ficha) if politica.ficha else {}
            exclui_pela_ficha = bool(
                da_ficha.get("ingredientes_excluidos") or da_ficha.get("criterios_excluidos")
            )
            # alergia ou intolerância precisa tirar algo do cardápio: por ID do Planejador ou pela
            # lista de exclusão da ficha revisada
            if categoria in {
                CategoriaConsultaNutripedia.ALERGIA.value,
                CategoriaConsultaNutripedia.INTOLERANCIA.value,
            } and not (politica.ids_planejador_aprovados or exclui_pela_ficha):
                raise IntegracaoGuardiaoInvalida(
                    f"a política para {categoria}: {declaracao} não tem restrição aplicável"
                )
            restricoes_politicas.extend(politica.ids_planejador_aprovados)
            for campo, itens in da_ficha.items():
                campos_fichas[campo].extend(itens)

    ids_aprovados = set(restricoes_politicas)
    nao_aprovadas = set(restricoes_resultado) - ids_aprovados
    if nao_aprovadas:
        raise IntegracaoGuardiaoInvalida(
            "restrições do Guardião sem correspondência aprovada na matriz: "
            + ", ".join(sorted(nao_aprovadas))
        )

    restricoes = list(dict.fromkeys(restricoes_politicas + restricoes_resultado))
    validar_entrada(restricoes=restricoes)

    sexo = perfil.sexo_biologico.strip().upper()
    if sexo not in {"F", "M"}:
        raise IntegracaoGuardiaoInvalida(
            f"sexo_biologico não reconhecido pelo Planejador: {perfil.sexo_biologico}"
        )
    if perfil.regiao not in REGIOES_PLANEJADOR:
        raise IntegracaoGuardiaoInvalida(
            f"região não reconhecida pelo Planejador: {perfil.regiao}"
        )

    referencia = data_referencia or date.today()
    idade = referencia.year - perfil.data_nascimento.year
    if (referencia.month, referencia.day) < (
        perfil.data_nascimento.month,
        perfil.data_nascimento.day,
    ):
        idade -= 1

    refeicoes = [refeicao.value for refeicao in perfil.refeicoes]
    refeicoes_aceitas = {
        frozenset({"cafe_da_manha", "almoco", "jantar"}),
        frozenset(
            {
                "cafe_da_manha",
                "lanche_da_manha",
                "almoco",
                "lanche_da_tarde",
                "jantar",
            }
        ),
    }
    if frozenset(refeicoes) not in refeicoes_aceitas:
        raise IntegracaoGuardiaoInvalida(
            "o Planejador aceita apenas café da manhã, almoço e jantar, "
            "ou essas refeições mais os dois lanches"
        )

    nao_gosta = [
        item.strip()
        for item in re.split(r"[,;\r\n]+", perfil.nao_gosta)
        if item.strip()
    ]
    avisos = list(
        dict.fromkeys(
            [alerta.descricao for alerta in resultado.alertas]
            + [orientacao.texto for orientacao in resultado.orientacoes_seguranca]
        )
    )
    return {
        "dados_dri": {
            "sexo": sexo,
            "idade": idade,
            "altura_cm": float(perfil.altura_cm),
            "peso_kg": float(perfil.peso_kg),
            "pal": float(perfil.atividade_pal),
        },
        "regiao": perfil.regiao,
        "restricoes": restricoes,
        "refeicoes": refeicoes,
        "nao_gosta": nao_gosta,
        "avisos": avisos,
        **{campo: itens for campo, itens in campos_fichas.items() if itens},
    }


def criar_planejador_do_guardiao(
    resultado: ResultadoGuardiao,
    *,
    data: date | None = None,
    chave_pessoa: str | None = None,
    estado_bandit: dict | None = None,
    politicas_aprovadas: CatalogoPoliticas | None = None,
):
    """Cria Planejador somente depois dos bloqueios e validações do adaptador."""
    from ratatouille_recommendation.planejador import Planejador

    entrada = entrada_planejador_do_guardiao(
        resultado,
        data_referencia=data,
        politicas_aprovadas=politicas_aprovadas,
    )
    return Planejador.da_entrada(
        entrada,
        data=data,
        chave_pessoa=chave_pessoa,
        estado_bandit=estado_bandit,
    )
