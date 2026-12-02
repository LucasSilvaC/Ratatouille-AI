from pydantic import ValidationError
import pytest

from ratatouille_agents.agents.guardiao import StatusAtendimento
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


@pytest.mark.parametrize(
    "alteracoes",
    [
        {"alergias": ["Mostarda"]},
        {"intolerancias": ["Lactose"]},
        {"condicoes_saude": ["Doença de Crohn"]},
    ],
)
def test_declaracoes_sem_integracao_de_seguranca_ficam_pendentes(alteracoes):
    resultado = analisar_cadastro(cadastro(**alteracoes))

    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert resultado.alertas


def test_alergia_retorna_aviso_de_contaminacao_cruzada():
    resultado = analisar_cadastro(cadastro(alergias=["Mostarda"]))

    assert len(resultado.orientacoes_seguranca) == 1
    assert "contaminação cruzada" in resultado.orientacoes_seguranca[0].texto


def test_analisar_cadastro_rejeita_entrada_invalida():
    with pytest.raises(ValidationError):
        analisar_cadastro(cadastro(altura_cm=251))
