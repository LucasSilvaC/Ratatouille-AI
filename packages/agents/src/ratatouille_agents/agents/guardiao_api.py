"""Adaptador inicial de cadastro para a API local do protótipo."""

from __future__ import annotations

from typing import Any

from .guardiao import (
    AlertaGuardiao,
    EstadoPendenciaGuardiao,
    JustificativaGuardiao,
    OrientacaoSeguranca,
    PendenciaGuardiao,
    ResultadoGuardiao,
    StatusAtendimento,
    TipoPendenciaGuardiao,
    consolidar_status,
    validar_cadastro,
)


def analisar_cadastro(dados: dict[str, Any]) -> ResultadoGuardiao:
    """Valida o cadastro e mantém pendentes as análises ainda não integradas."""
    perfil = validar_cadastro(dados)
    tem_declaracoes_de_seguranca = bool(
        perfil.alergias or perfil.intolerancias or perfil.condicoes_saude
    )
    bloqueio_imc = not perfil.imc_atendido
    status = consolidar_status(
        bloqueio_deterministico=bloqueio_imc,
        risco_novo_nao_resolvido=bool(perfil.alergias or perfil.intolerancias),
        consulta_rag_necessaria=bool(perfil.condicoes_saude),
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
            for alergia in perfil.alergias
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
            for intolerancia in perfil.intolerancias
        )
        pendencias.extend(
            PendenciaGuardiao(
                tipo=TipoPendenciaGuardiao.CONSULTA_RAG,
                estado=EstadoPendenciaGuardiao.ABERTA,
                campo="condicoes_saude",
                descricao=(
                    "Consulta à Nutripédia ainda não integrada para a condição "
                    f"declarada: {condicao}."
                ),
            )
            for condicao in perfil.condicoes_saude
        )

    alertas: list[AlertaGuardiao] = []
    orientacoes: list[OrientacaoSeguranca] = []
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
    if perfil.intolerancias:
        alertas.append(
            AlertaGuardiao(
                descricao=(
                    "As regras para aplicar intolerâncias ainda não estão integradas "
                    "ao Planejador."
                )
            )
        )
    if perfil.condicoes_saude:
        alertas.append(
            AlertaGuardiao(
                descricao=(
                    "A consulta à Nutripédia e a política das fichas ainda não estão "
                    "integradas."
                )
            )
        )

    if bloqueio_imc:
        resumo = (
            f"IMC calculado: {perfil.imc} ({faixa_imc}). O atendimento está "
            "bloqueado porque o IMC está fora da faixa definida para este serviço."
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
        orientacoes_seguranca=orientacoes,
        alertas=alertas,
        pendencias=pendencias,
        status_atendimento=status,
        justificativa=JustificativaGuardiao(resumo=resumo),
    )
