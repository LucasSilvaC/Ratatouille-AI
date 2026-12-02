"""Adaptador inicial de cadastro para a API local do protótipo."""

from __future__ import annotations

from typing import Any

from .guardiao import (
    AlertaGuardiao,
    JustificativaGuardiao,
    OrientacaoSeguranca,
    ResultadoGuardiao,
    consolidar_status,
    validar_cadastro,
)


def analisar_cadastro(dados: dict[str, Any]) -> ResultadoGuardiao:
    """Valida o cadastro e mantém pendentes as análises ainda não integradas."""
    perfil = validar_cadastro(dados)
    tem_declaracoes_de_seguranca = bool(
        perfil.alergias or perfil.intolerancias or perfil.condicoes_saude
    )
    status = consolidar_status(
        risco_novo_nao_resolvido=bool(perfil.alergias or perfil.intolerancias),
        consulta_rag_necessaria=bool(perfil.condicoes_saude),
    )

    alertas: list[AlertaGuardiao] = []
    orientacoes: list[OrientacaoSeguranca] = []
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

    if tem_declaracoes_de_seguranca:
        resumo = (
            "Cadastro validado estruturalmente. A análise completa das declarações de "
            "segurança ainda não está integrada; o atendimento permanece pendente."
        )
    else:
        resumo = (
            "Cadastro validado estruturalmente. Nenhuma declaração de segurança foi "
            "informada; este protótipo não gera um plano alimentar."
        )

    return ResultadoGuardiao(
        perfil_validado=perfil,
        orientacoes_seguranca=orientacoes,
        alertas=alertas,
        status_atendimento=status,
        justificativa=JustificativaGuardiao(resumo=resumo),
    )
