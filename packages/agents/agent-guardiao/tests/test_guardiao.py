from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from ratatouille_agents.agents.guardiao.guardiao import (
    CadastroGuardiao,
    EstadoPendenciaGuardiao,
    FaixaIMC,
    FaixaPAL,
    JustificativaGuardiao,
    PendenciaGuardiao,
    PoliticaAtendimento,
    ResultadoGuardiao,
    RespostaFichaRAG,
    ResultadoConsultaRAG,
    StatusAtendimento,
    TipoPendenciaGuardiao,
    consolidar_status,
    faixa_pal,
    validar_cadastro,
)

DATA_REFERENCIA = date(2026, 12, 2)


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


def resultado_guardiao(status, pendencias):
    perfil = validar_cadastro(cadastro(), data_referencia=DATA_REFERENCIA)
    return ResultadoGuardiao(
        perfil_validado=perfil,
        pendencias=pendencias,
        status_atendimento=status,
        justificativa=JustificativaGuardiao(resumo="Resultado de teste."),
    )


def test_validar_cadastro_aceita_limites_confirmados():
    perfil = validar_cadastro(
        cadastro(altura_cm=100, peso_kg=250, atividade_pal="2.40"),
        data_referencia=DATA_REFERENCIA,
    )
    assert perfil.altura_cm == Decimal("100")
    assert perfil.peso_kg == Decimal("250")

    perfil_peso_minimo = validar_cadastro(
        cadastro(peso_kg=30),
        data_referencia=DATA_REFERENCIA,
    )
    assert perfil_peso_minimo.peso_kg == Decimal("30")


@pytest.mark.parametrize(
    "alteracoes",
    [
        {"altura_cm": 99},
        {"altura_cm": 251},
        {"peso_kg": "29.99"},
        {"peso_kg": "300.01"},
        {"atividade_pal": "1.401"},
        {"atividade_pal": "2.41"},
    ],
)
def test_validar_cadastro_rejeita_medidas_e_pal_fora_dos_limites(alteracoes):
    with pytest.raises(ValidationError):
        validar_cadastro(cadastro(**alteracoes), data_referencia=DATA_REFERENCIA)


@pytest.mark.parametrize(
    "peso_kg, faixa",
    [
        ("73.96", FaixaIMC.ABAIXO_DO_PESO_NORMAL),
        ("74", FaixaIMC.PESO_NORMAL),
        ("99.96", FaixaIMC.PESO_NORMAL),
        ("100", FaixaIMC.SOBREPESO),
        ("119.96", FaixaIMC.SOBREPESO),
        ("120", FaixaIMC.OBESIDADE_GRAU_I),
        ("139.96", FaixaIMC.OBESIDADE_GRAU_I),
        ("140", FaixaIMC.OBESIDADE_GRAU_II_OU_MAIS),
    ],
)
def test_imc_classifica_faixas_com_limites_precisos(peso_kg, faixa):
    perfil = validar_cadastro(
        cadastro(altura_cm=200, peso_kg=peso_kg),
        data_referencia=DATA_REFERENCIA,
    )

    assert perfil.faixa_imc == faixa
    assert perfil.imc_atendido == (
        faixa
        in {
            FaixaIMC.PESO_NORMAL,
            FaixaIMC.SOBREPESO,
            FaixaIMC.OBESIDADE_GRAU_I,
        }
    )


def test_validar_cadastro_exige_18_anos_completos():
    with pytest.raises(ValidationError, match="18 anos completos"):
        validar_cadastro(
            cadastro(data_nascimento="2008-12-03"),
            data_referencia=DATA_REFERENCIA,
        )

    perfil = validar_cadastro(
        cadastro(data_nascimento="2008-12-02"),
        data_referencia=DATA_REFERENCIA,
    )
    assert perfil.data_nascimento == date(2008, 12, 2)


def test_validar_cadastro_exige_tres_refeicoes_distintas():
    with pytest.raises(ValidationError):
        validar_cadastro(cadastro(refeicoes=["almoco", "jantar"]), data_referencia=DATA_REFERENCIA)

    with pytest.raises(ValidationError, match="valores repetidos"):
        validar_cadastro(
            cadastro(refeicoes=["almoco", "jantar", "jantar"]),
            data_referencia=DATA_REFERENCIA,
        )


@pytest.mark.parametrize(
    "valor, esperado",
    [
        ("1.40", FaixaPAL.SEDENTARIO),
        ("1.54", FaixaPAL.SEDENTARIO),
        ("1.55", FaixaPAL.POUCO_ATIVO),
        ("1.69", FaixaPAL.POUCO_ATIVO),
        ("1.70", FaixaPAL.ATIVO),
        ("1.99", FaixaPAL.ATIVO),
        ("2.00", FaixaPAL.MUITO_ATIVO),
        ("2.40", FaixaPAL.MUITO_ATIVO),
    ],
)
def test_faixa_pal_respeita_limites_inclusivos(valor, esperado):
    assert faixa_pal(Decimal(valor)) == esperado


def test_resposta_rag_nao_atende_gera_bloqueio_de_politica():
    resposta = RespostaFichaRAG(
        resultado_consulta=ResultadoConsultaRAG.ENCONTRADA,
        categoria="condicao",
        ficha_id="doenca_de_crohn",
        politica_atendimento=PoliticaAtendimento.NAO_ATENDE,
        justificativa_politica="Política aprovada registrada na ficha.",
        referencia_politica="politica:doenca_de_crohn",
        versao_ficha="v1",
    )
    assert consolidar_status(resposta_rag=resposta) == StatusAtendimento.NAO_PERMITIDO


def test_politica_de_ficha_sem_proveniencia_e_rejeitada():
    with pytest.raises(ValidationError, match="proveniência"):
        RespostaFichaRAG(
            resultado_consulta=ResultadoConsultaRAG.ENCONTRADA,
            ficha_id="doenca_de_crohn",
            politica_atendimento=PoliticaAtendimento.NAO_ATENDE,
        )


@pytest.mark.parametrize(
    "status, estado, valido",
    [
        (StatusAtendimento.PENDENTE, EstadoPendenciaGuardiao.ABERTA, True),
        (StatusAtendimento.PENDENTE, EstadoPendenciaGuardiao.RESOLVIDA, False),
        (StatusAtendimento.PERMITIDO, EstadoPendenciaGuardiao.ABERTA, False),
        (StatusAtendimento.PERMITIDO, EstadoPendenciaGuardiao.RESOLVIDA, True),
        (StatusAtendimento.COM_CUIDADOS, EstadoPendenciaGuardiao.ABERTA, False),
        (StatusAtendimento.COM_CUIDADOS, EstadoPendenciaGuardiao.RESOLVIDA, True),
        (StatusAtendimento.NAO_PERMITIDO, EstadoPendenciaGuardiao.ABERTA, False),
        (StatusAtendimento.NAO_PERMITIDO, EstadoPendenciaGuardiao.RESOLVIDA, True),
    ],
)
def test_resultado_exige_coerencia_entre_status_e_pendencias(status, estado, valido):
    pendencia = PendenciaGuardiao(
        tipo=TipoPendenciaGuardiao.CONSULTA_RAG,
        estado=estado,
        campo="condicoes_saude",
        descricao="Consulta necessária para concluir a análise.",
    )

    if valido:
        resultado = resultado_guardiao(status, [pendencia])
        assert resultado.pendencias[0].estado == estado
    else:
        with pytest.raises(ValidationError, match="impedimento"):
            resultado_guardiao(status, [pendencia])


def test_pendente_exige_impedimento_aberto():
    with pytest.raises(ValidationError, match="PENDENTE exige"):
        resultado_guardiao(StatusAtendimento.PENDENTE, [])


def test_resposta_nao_resolve_automaticamente_pergunta_do_usuario():
    pendencia = PendenciaGuardiao(
        tipo=TipoPendenciaGuardiao.ESCLARECIMENTO_USUARIO,
        estado=EstadoPendenciaGuardiao.ABERTA,
        descricao="Identidade do alimento ainda não foi esclarecida.",
        campo="alergias",
        pergunta="Qual alimento causou a reação?",
        rodada=1,
        resposta="Não sei.",
    )

    resultado = resultado_guardiao(StatusAtendimento.PENDENTE, [pendencia])

    assert resultado.pendencias[0].resposta == "Não sei."
    assert resultado.pendencias[0].estado == EstadoPendenciaGuardiao.ABERTA


def test_pergunta_resolvida_precisa_ter_resposta_registrada():
    with pytest.raises(ValidationError, match="resposta registrada"):
        PendenciaGuardiao(
            tipo=TipoPendenciaGuardiao.ESCLARECIMENTO_USUARIO,
            estado=EstadoPendenciaGuardiao.RESOLVIDA,
            descricao="A informação foi esclarecida.",
            campo="alergias",
            pergunta="Qual alimento causou a reação?",
            rodada=1,
        )


@pytest.mark.parametrize(
    "resultado",
    [
        ResultadoConsultaRAG.NAO_ENCONTRADA,
        ResultadoConsultaRAG.AMBIGUA,
        ResultadoConsultaRAG.INCOMPLETA,
        ResultadoConsultaRAG.INDISPONIVEL,
    ],
)
def test_consulta_rag_necessaria_sem_ficha_valida_fica_pendente(resultado):
    resposta = RespostaFichaRAG(resultado_consulta=resultado)
    assert (
        consolidar_status(resposta_rag=resposta, consulta_rag_necessaria=True)
        == StatusAtendimento.PENDENTE
    )


def test_risco_novo_pendente_nao_vira_bloqueio_definitivo():
    assert (
        consolidar_status(risco_novo_nao_resolvido=True)
        == StatusAtendimento.PENDENTE
    )


def test_status_com_cuidados_e_permitido_sem_sinais_impeditivos():
    assert consolidar_status(requer_cuidados=True) == StatusAtendimento.COM_CUIDADOS
    assert consolidar_status() == StatusAtendimento.PERMITIDO


def test_preserva_limite_peso_do_cadastro_django():
    perfil = validar_cadastro(cadastro(peso_kg=300), data_referencia=DATA_REFERENCIA)
    assert perfil.peso_kg == Decimal("300")
    assert not perfil.imc_atendido
