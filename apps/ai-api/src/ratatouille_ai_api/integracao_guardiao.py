"""Adaptador com bloqueio explícito entre o resultado do Guardião e o Planejador."""

from __future__ import annotations

import csv
import json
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


def _normalizar_chave(valor: str) -> str:
    normalizado = unicodedata.normalize("NFKD", valor).casefold()
    sem_acentos = "".join(
        caractere for caractere in normalizado
        if not unicodedata.combining(caractere)
    )
    return " ".join(sem_acentos.split())


def carregar_politicas_aprovadas(
    caminho: Path = MATRIZ_POLITICAS,
) -> dict[ChavePolitica, PoliticaAprovadaGuardiao]:
    """Lê somente decisões manuais explicitamente aprovadas na matriz."""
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
            )
    return politicas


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
    if resultado.ingredientes_excluidos:
        raise IntegracaoGuardiaoInvalida(
            "o Planejador ainda não aplica ingredientes_excluidos; nenhuma sessão foi criada"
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

    declaracoes = (
        (CategoriaConsultaNutripedia.ESTILO_ALIMENTAR.value, [perfil.estilo_alimentar.value]),
        (CategoriaConsultaNutripedia.ALERGIA.value, perfil.alergias),
        (CategoriaConsultaNutripedia.INTOLERANCIA.value, perfil.intolerancias),
        (CategoriaConsultaNutripedia.CONDICAO_SAUDE.value, perfil.condicoes_saude),
    )
    for categoria, itens in declaracoes:
        for declaracao in itens:
            politica = _politica_aprovada(catalogo, categoria, declaracao)
            if categoria in {
                CategoriaConsultaNutripedia.ALERGIA.value,
                CategoriaConsultaNutripedia.INTOLERANCIA.value,
            } and not politica.ids_planejador_aprovados:
                raise IntegracaoGuardiaoInvalida(
                    f"a política para {categoria}: {declaracao} não tem restrição aplicável"
                )
            restricoes_politicas.extend(politica.ids_planejador_aprovados)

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
