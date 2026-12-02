from pydantic import ValidationError
import pytest

from ratatouille_agents.agents.guardiao import (
    EstadoPendenciaGuardiao,
    FaixaIMC,
    StatusAtendimento,
    TipoPendenciaGuardiao,
)
from ratatouille_agents.agents.guardiao_api import analisar_cadastro


def cadastro(**alteracoes):
    dados = {
        "data_nascimento": "1990-01-01",
        "regiao": "Sudeste",
        "altura_cm": 165,
        "peso_kg": 62,
        "sexo_biologico": "F",
        "atividade_pal": "1.70",
        "estilo_alimentar": "onivora",
        "alergias": [],
        "intolerancias": [],
        "condicoes_saude": [],
        "refeicoes": ["cafe_da_manha", "almoco", "jantar"],
    }
    dados.update(alteracoes)
    return dados


def test_analisar_cadastro_sem_declaracoes_retorna_permitido():
    resultado = analisar_cadastro(cadastro())

    assert resultado.status_atendimento == StatusAtendimento.PERMITIDO
    assert resultado.perfil_validado.refeicoes
    assert resultado.perfil_validado.faixa_imc == FaixaIMC.PESO_NORMAL
    perfil_json = resultado.model_dump(mode="json")["perfil_validado"]
    assert perfil_json["faixa_imc"] == FaixaIMC.PESO_NORMAL.value
    assert perfil_json["imc"] == "22.77"


@pytest.mark.parametrize(
    "alteracoes, tipo_pendencia",
    [
        (
            {"alergias": ["Mostarda"]},
            TipoPendenciaGuardiao.ANALISE_SEGURANCA,
        ),
        (
            {"intolerancias": ["Lactose"]},
            TipoPendenciaGuardiao.ANALISE_SEGURANCA,
        ),
        (
            {"condicoes_saude": ["Doença de Crohn"]},
            TipoPendenciaGuardiao.CONSULTA_RAG,
        ),
    ],
)
def test_declaracoes_sem_integracao_de_seguranca_ficam_pendentes(
    alteracoes,
    tipo_pendencia,
):
    resultado = analisar_cadastro(cadastro(**alteracoes))

    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert resultado.alertas
    assert resultado.pendencias
    assert all(
        pendencia.estado == EstadoPendenciaGuardiao.ABERTA
        for pendencia in resultado.pendencias
    )
    assert all(pendencia.tipo == tipo_pendencia for pendencia in resultado.pendencias)
    pendencias_json = resultado.model_dump(mode="json")["pendencias"]
    assert all(pendencia["estado"] == "ABERTA" for pendencia in pendencias_json)


def test_alergia_retorna_aviso_de_contaminacao_cruzada():
    resultado = analisar_cadastro(cadastro(alergias=["Mostarda"]))

    assert len(resultado.orientacoes_seguranca) == 1
    assert "contaminação cruzada" in resultado.orientacoes_seguranca[0].texto


def test_analisar_cadastro_rejeita_entrada_invalida():
    with pytest.raises(ValidationError):
        analisar_cadastro(cadastro(altura_cm=251))

    with pytest.raises(ValidationError):
        analisar_cadastro(cadastro(altura_cm=99))


@pytest.mark.parametrize(
    "peso_kg, status, faixa",
    [
        ("73.96", StatusAtendimento.NAO_PERMITIDO, FaixaIMC.ABAIXO_DO_PESO_NORMAL),
        ("74", StatusAtendimento.PERMITIDO, FaixaIMC.PESO_NORMAL),
        ("139.96", StatusAtendimento.PERMITIDO, FaixaIMC.OBESIDADE_GRAU_I),
        ("140", StatusAtendimento.NAO_PERMITIDO, FaixaIMC.OBESIDADE_GRAU_II_OU_MAIS),
    ],
)
def test_imc_aplica_a_faixa_de_atendimento(peso_kg, status, faixa):
    resultado = analisar_cadastro(cadastro(altura_cm=200, peso_kg=peso_kg))

    assert resultado.status_atendimento == status
    assert resultado.perfil_validado.faixa_imc == faixa
    assert "IMC" in resultado.justificativa.resumo
    if status == StatusAtendimento.NAO_PERMITIDO:
        assert any("não permitido" in alerta.descricao for alerta in resultado.alertas)


def test_bloqueio_deterministico_nao_deixa_pendencias_abertas():
    resultado = analisar_cadastro(
        cadastro(altura_cm=200, peso_kg=140, alergias=["Amendoim"])
    )

    assert resultado.status_atendimento == StatusAtendimento.NAO_PERMITIDO
    assert resultado.pendencias == []
