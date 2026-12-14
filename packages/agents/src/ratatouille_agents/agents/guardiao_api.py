"""Adaptador inicial de cadastro para a API local do protótipo."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ratatouille_agents.tools.nutripedia.resposta import Resposta

from .guardiao import (
    AlertaGuardiao,
    CategoriaConsultaNutripedia,
    EstadoExtracaoSugestao,
    EstadoPendenciaGuardiao,
    JustificativaGuardiao,
    OrientacaoSeguranca,
    PendenciaGuardiao,
    ReferenciaFonte,
    ResultadoGuardiao,
    RespostaNutripediaGuardiao,
    StatusAtendimento,
    SugestaoPoliticaGuardiao,
    TipoPendenciaGuardiao,
    consolidar_status,
    validar_cadastro,
)

LOGGER = logging.getLogger(__name__)


def analisar_cadastro(
    dados: dict[str, Any],
    *,
    consultor_nutripedia: Callable[[str], Resposta] | None = None,
    extrator_politica: (
        Callable[[RespostaNutripediaGuardiao], SugestaoPoliticaGuardiao] | None
    ) = None,
    liberado_pela_matriz: Callable[[str, str], bool] | None = None,
) -> ResultadoGuardiao:
    """Valida o cadastro e anexa evidências da Nutripédia sem liberar regras pendentes.

    liberado_pela_matriz(categoria, declaracao) diz se a declaração tem política ATENDE
    aprovada por revisão humana (matriz de políticas). Uma alergia, intolerância ou
    condição liberada deixa de abrir pendência e o atendimento fica COM_CUIDADOS; as
    não liberadas continuam pendentes. Sem a função, nada é liberado (como antes).
    """
    perfil = validar_cadastro(dados)

    def liberado(categoria: CategoriaConsultaNutripedia, declaracao: str) -> bool:
        return bool(
            liberado_pela_matriz is not None
            and liberado_pela_matriz(categoria.value, declaracao)
        )

    alergias_pendentes = [
        item for item in perfil.alergias
        if not liberado(CategoriaConsultaNutripedia.ALERGIA, item)
    ]
    intolerancias_pendentes = [
        item for item in perfil.intolerancias
        if not liberado(CategoriaConsultaNutripedia.INTOLERANCIA, item)
    ]
    condicoes_pendentes = [
        item for item in perfil.condicoes_saude
        if not liberado(CategoriaConsultaNutripedia.CONDICAO_SAUDE, item)
    ]
    liberadas_pela_matriz = (
        len(perfil.alergias) - len(alergias_pendentes)
        + len(perfil.intolerancias) - len(intolerancias_pendentes)
        + len(perfil.condicoes_saude) - len(condicoes_pendentes)
    )
    bloqueio_imc = not perfil.imc_atendido
    bloqueio_gestacao_ou_lactacao = perfil.gestante or perfil.lactante or perfil.amamentando
    respostas_nutripedia: list[RespostaNutripediaGuardiao] = []
    consultas_indisponiveis: set[tuple[str, str]] = set()
    sugestoes_indisponiveis: list[tuple[str, str]] = []
    declaracoes = [
        (CategoriaConsultaNutripedia.ALERGIA, item) for item in perfil.alergias
    ] + [
        (CategoriaConsultaNutripedia.INTOLERANCIA, item)
        for item in perfil.intolerancias
    ] + [
        (CategoriaConsultaNutripedia.CONDICAO_SAUDE, item)
        for item in perfil.condicoes_saude
    ]

    if consultor_nutripedia is not None and not bloqueio_imc:
        for categoria, declaracao in declaracoes:
            consulta = (
                f"Quais orientações alimentares e cuidados gerais a bibliografia "
                f"apresenta para {categoria}: {declaracao}?"
            )
            try:
                resposta = consultor_nutripedia(consulta)
            except Exception as erro:
                LOGGER.warning(
                    "Consulta à Nutripédia indisponível (%s)",
                    type(erro).__name__,
                )
                consultas_indisponiveis.add((categoria, declaracao))
                continue

            fontes = [
                ReferenciaFonte(
                    documento=resultado.trecho.arquivo,
                    pagina=resultado.trecho.pagina,
                    trecho=resultado.trecho.texto,
                )
                for resultado in resposta.fontes
            ]
            resposta_guardiao = RespostaNutripediaGuardiao(
                categoria=categoria,
                declaracao=declaracao,
                texto=resposta.texto,
                modelo=resposta.modelo,
                recusou=resposta.recusou,
                citou_fonte=resposta.citou_fonte,
                fontes=fontes,
            )
            if extrator_politica is not None and not resposta_guardiao.recusou:
                try:
                    if not resposta_guardiao.citou_fonte or not resposta_guardiao.fontes:
                        raise ValueError("resposta sem fontes citadas")
                    sugestao = SugestaoPoliticaGuardiao.model_validate(
                        extrator_politica(resposta_guardiao)
                    )
                    resposta_guardiao = resposta_guardiao.model_copy(
                        update={
                            "sugestao_politica": sugestao,
                            "estado_extracao_sugestao": EstadoExtracaoSugestao.CONCLUIDA,
                        }
                    )
                except Exception as erro:
                    LOGGER.warning(
                        "Extração de sugestão de política indisponível (%s)",
                        type(erro).__name__,
                    )
                    resposta_guardiao = resposta_guardiao.model_copy(
                        update={
                            "estado_extracao_sugestao": (
                                EstadoExtracaoSugestao.INDISPONIVEL
                            )
                        }
                    )
                    sugestoes_indisponiveis.append((categoria, declaracao))
            respostas_nutripedia.append(resposta_guardiao)

    tem_declaracoes_de_seguranca = bool(
        perfil.alergias or perfil.intolerancias or perfil.condicoes_saude
    )
    status = consolidar_status(
        bloqueio_deterministico=bloqueio_imc or bloqueio_gestacao_ou_lactacao,
        risco_novo_nao_resolvido=bool(alergias_pendentes or intolerancias_pendentes),
        consulta_rag_necessaria=bool(condicoes_pendentes),
        requer_cuidados=bool(liberadas_pela_matriz),
    )

    pendencias: list[PendenciaGuardiao] = []
    if status == StatusAtendimento.PENDENTE:
        pendencias.extend(
            PendenciaGuardiao(
                tipo=TipoPendenciaGuardiao.ANALISE_SEGURANCA,
                estado=EstadoPendenciaGuardiao.ABERTA,
                campo="alergias",
                descricao=(
                    "Mapeamento de ingredientes e derivados ainda não integrado "
                    f"para a alergia declarada: {alergia}."
                ),
            )
            for alergia in alergias_pendentes
        )
        pendencias.extend(
            PendenciaGuardiao(
                tipo=TipoPendenciaGuardiao.ANALISE_SEGURANCA,
                estado=EstadoPendenciaGuardiao.ABERTA,
                campo="intolerancias",
                descricao=(
                    "Aplicação das regras de intolerância ainda não integrada "
                    f"para a declaração: {intolerancia}."
                ),
            )
            for intolerancia in intolerancias_pendentes
        )
        pendencias.extend(
            PendenciaGuardiao(
                tipo=TipoPendenciaGuardiao.CONSULTA_RAG,
                estado=EstadoPendenciaGuardiao.ABERTA,
                campo="condicoes_saude",
                descricao=(
                    "A consulta bibliográfica não substitui a validação da política "
                    f"de atendimento para a condição declarada: {condicao}."
                ),
            )
            for condicao in condicoes_pendentes
        )

    alertas: list[AlertaGuardiao] = []
    orientacoes: list[OrientacaoSeguranca] = []
    alertas.extend(
        AlertaGuardiao(
            descricao=(
                "Não foi possível gerar uma sugestão preliminar de política para "
                f"{categoria}: {declaracao}. A avaliação continua pendente."
            )
        )
        for categoria, declaracao in sugestoes_indisponiveis
    )
    faixa_imc = perfil.faixa_imc.value.lower().replace("_", " ")
    if bloqueio_imc:
        alertas.append(
            AlertaGuardiao(
                descricao=(
                    f"Atendimento não permitido: IMC {perfil.imc} ({faixa_imc}). "
                    "A faixa atendida é de IMC 18,5 até abaixo de 35,0."
                )
            )
        )
    if perfil.gestante:
        alertas.append(
            AlertaGuardiao(
                descricao=(
                    "Gestação informada. Este serviço não gera o plano automaticamente "
                    "e a pessoa deve continuar o acompanhamento pré-natal."
                )
            )
        )
    if perfil.lactante or perfil.amamentando:
        alertas.append(
            AlertaGuardiao(
                descricao=(
                    "Lactação/amamentação informada. Este serviço não gera o plano "
                    "automaticamente e a pessoa deve ser acompanhada por profissional."
                )
            )
        )
    if perfil.alergias:
        alertas.append(
            AlertaGuardiao(
                descricao=(
                    "Alergias declaradas recebidas. A identificação de ingredientes, "
                    "derivados e fontes de contaminação cruzada ainda não está integrada."
                )
            )
        )
        orientacoes.append(
            OrientacaoSeguranca(
                texto=(
                    "Há declaração de alergia. Este protótipo não verifica contaminação "
                    "cruzada; confira rótulos e condições de preparo."
                )
            )
        )
    if intolerancias_pendentes:
        alertas.append(
            AlertaGuardiao(
                descricao=(
                    "As regras para aplicar intolerâncias ainda não estão integradas "
                    "ao Planejador."
                )
            )
        )
    if condicoes_pendentes:
        for condicao in condicoes_pendentes:
            if (
                CategoriaConsultaNutripedia.CONDICAO_SAUDE,
                condicao,
            ) in consultas_indisponiveis:
                alertas.append(
                    AlertaGuardiao(
                        descricao=(
                            f"A Nutripédia não respondeu para a condição declarada: "
                            f"{condicao}. A análise permanece pendente."
                        )
                    )
                )
            elif consultor_nutripedia is None:
                alertas.append(
                    AlertaGuardiao(
                        descricao=(
                            "A consulta à Nutripédia não foi configurada para a "
                            f"condição declarada: {condicao}."
                        )
                    )
                )

    for categoria, declaracao in (
        [
            (CategoriaConsultaNutripedia.ALERGIA, item)
            for item in perfil.alergias
        ]
        + [
            (CategoriaConsultaNutripedia.INTOLERANCIA, item)
            for item in perfil.intolerancias
        ]
    ):
        if (categoria, declaracao) in consultas_indisponiveis:
            alertas.append(
                AlertaGuardiao(
                    descricao=(
                        f"A Nutripédia não respondeu para a {categoria} declarada: "
                        f"{declaracao}. A análise permanece pendente."
                    )
                )
            )

    for resposta in respostas_nutripedia:
        if resposta.recusou:
            alertas.append(
                AlertaGuardiao(
                    descricao=(
                        f"A Nutripédia não encontrou informação suficiente para "
                        f"{resposta.categoria}: {resposta.declaracao}."
                    ),
                    fontes=resposta.fontes,
                )
            )
        elif not resposta.citou_fonte:
            alertas.append(
                AlertaGuardiao(
                    descricao=(
                        f"A resposta da Nutripédia para {resposta.categoria}: "
                        f"{resposta.declaracao} não citou fontes."
                    ),
                    fontes=resposta.fontes,
                )
            )

    if bloqueio_imc:
        resumo = (
            f"IMC calculado: {perfil.imc} ({faixa_imc}). O atendimento está "
            "bloqueado porque o IMC está fora da faixa definida para este serviço."
        )
    elif bloqueio_gestacao_ou_lactacao:
        resumo = (
            "Cadastro validado estruturalmente. O atendimento está bloqueado "
            "porque gestação ou lactação exigem acompanhamento especializado."
        )
    elif tem_declaracoes_de_seguranca and status == StatusAtendimento.COM_CUIDADOS:
        resumo = (
            f"Cadastro validado estruturalmente. IMC calculado: {perfil.imc} "
            f"({faixa_imc}). Todas as declarações de segurança têm política "
            "aprovada por revisão humana na matriz; o atendimento segue com cuidados."
        )
    elif tem_declaracoes_de_seguranca:
        resumo = (
            f"Cadastro validado estruturalmente. IMC calculado: {perfil.imc} "
            f"({faixa_imc}). A análise completa das declarações de "
            "segurança ainda não está integrada; o atendimento permanece pendente."
        )
    else:
        resumo = (
            f"Cadastro validado estruturalmente. IMC calculado: {perfil.imc} "
            f"({faixa_imc}). Nenhuma declaração de segurança foi "
            "informada; este protótipo não gera um plano alimentar."
        )

    return ResultadoGuardiao(
        perfil_validado=perfil,
        respostas_nutripedia=respostas_nutripedia,
        orientacoes_seguranca=orientacoes,
        alertas=alertas,
        pendencias=pendencias,
        status_atendimento=status,
        justificativa=JustificativaGuardiao(resumo=resumo),
    )
