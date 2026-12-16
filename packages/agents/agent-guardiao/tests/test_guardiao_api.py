from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from ratatouille_agents.agents.guardiao.guardiao import (
    ClassificacaoPoliticaSugerida,
    EstadoExtracaoSugestao,
    EstadoPendenciaGuardiao,
    FaixaIMC,
    FundamentacaoSugestaoPolitica,
    ReferenciaFonte,
    StatusAtendimento,
    SugestaoPoliticaGuardiao,
    TipoPendenciaGuardiao,
)
from ratatouille_agents.agents.guardiao.guardiao_api import analisar_cadastro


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
    "campo",
    ["gestante", "lactante", "amamentando"],
)
def test_gestacao_ou_lactacao_bloqueiam_atendimento(campo):
    resultado = analisar_cadastro(cadastro(**{campo: True}))

    assert resultado.status_atendimento == StatusAtendimento.NAO_PERMITIDO
    assert resultado.pendencias == []
    assert any(
        "gestação" in alerta.descricao.casefold()
        or "lactação" in alerta.descricao.casefold()
        for alerta in resultado.alertas
    )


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


def test_analisar_cadastro_exibe_respostas_e_fontes_sem_liberar_restricoes():
    consultas = []

    def consultar(pergunta):
        consultas.append(pergunta)
        trecho = SimpleNamespace(
            arquivo="doenca-de-crohn.md",
            pagina=2,
            texto="Orientações alimentares gerais para a condição.",
        )
        fonte = SimpleNamespace(trecho=trecho)
        return SimpleNamespace(
            texto="A bibliografia descreve orientações gerais [1].",
            modelo="gemini-teste",
            fontes=[fonte],
            recusou=False,
            citou_fonte=True,
        )

    resultado = analisar_cadastro(
        cadastro(
            nome="Nome fictício",
            alergias=["Amendoim"],
            intolerancias=["Lactose"],
            condicoes_saude=["Doença de Crohn"],
        ),
        consultor_nutripedia=consultar,
    )

    assert len(consultas) == 3
    assert all("Nome fictício" not in consulta for consulta in consultas)
    assert len(resultado.respostas_nutripedia) == 3
    assert resultado.respostas_nutripedia[0].categoria == "alergia"
    assert resultado.respostas_nutripedia[0].fontes[0].documento == "doenca-de-crohn.md"
    assert resultado.respostas_nutripedia[0].modelo == "gemini-teste"
    resposta_json = resultado.model_dump(mode="json")["respostas_nutripedia"][0]
    assert resposta_json["categoria"] == "alergia"
    assert resposta_json["texto"] == "A bibliografia descreve orientações gerais [1]."
    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert resultado.restricoes == []


def test_sugestao_do_llm_fica_pendente_e_nao_altera_atendimento():
    fonte = ReferenciaFonte(
        documento="ficha.md",
        pagina=2,
        trecho="Recomendação registrada na ficha.",
    )

    resultado = analisar_cadastro(
        cadastro(condicoes_saude=["Condição fictícia"]),
        consultor_nutripedia=lambda _: SimpleNamespace(
            texto="Orientação citada [1].",
            modelo="gemini-teste",
            fontes=[
                SimpleNamespace(
                    trecho=SimpleNamespace(
                        arquivo="ficha.md",
                        pagina=2,
                        texto="Recomendação registrada na ficha.",
                    )
                )
            ],
            recusou=False,
            citou_fonte=True,
        ),
        extrator_politica=lambda _: SugestaoPoliticaGuardiao(
            politica_sugerida=ClassificacaoPoliticaSugerida.NAO_ATENDE,
            fundamentacao=FundamentacaoSugestaoPolitica.INFERIDA,
            justificativa="Rascunho a avaliar.",
            regras_sugeridas=[],
            fontes=[fonte],
            modelo="gpt-6-luna",
        ),
    )

    resposta = resultado.respostas_nutripedia[0]
    assert resposta.estado_extracao_sugestao == EstadoExtracaoSugestao.CONCLUIDA
    assert resposta.sugestao_politica.estado == "PENDENTE_AVALIACAO"
    assert resposta.sugestao_politica.politica_sugerida == "NAO_ATENDE"
    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert resultado.restricoes == []


def test_falha_na_sugestao_fica_explicita_sem_liberar_atendimento():
    def falhar(_):
        raise RuntimeError("erro privado do provedor")

    resultado = analisar_cadastro(
        cadastro(condicoes_saude=["Condição fictícia"]),
        consultor_nutripedia=lambda _: SimpleNamespace(
            texto="Orientação citada [1].",
            modelo="gemini-teste",
            fontes=[
                SimpleNamespace(
                    trecho=SimpleNamespace(
                        arquivo="ficha.md",
                        pagina=2,
                        texto="Trecho de referência.",
                    )
                )
            ],
            recusou=False,
            citou_fonte=True,
        ),
        extrator_politica=falhar,
    )

    resposta = resultado.respostas_nutripedia[0]
    assert resposta.estado_extracao_sugestao == EstadoExtracaoSugestao.INDISPONIVEL
    assert resposta.sugestao_politica is None
    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert any(
        "sugestão preliminar de política" in alerta.descricao
        for alerta in resultado.alertas
    )
    assert "erro privado do provedor" not in str(resultado.model_dump(mode="json"))


def test_sugestao_sem_fontes_nao_chama_llm_e_fica_indisponivel():
    chamadas = []
    resultado = analisar_cadastro(
        cadastro(condicoes_saude=["Condição fictícia"]),
        consultor_nutripedia=lambda _: SimpleNamespace(
            texto="Orientação sem citação.",
            modelo="gemini-teste",
            fontes=[],
            recusou=False,
            citou_fonte=False,
        ),
        extrator_politica=lambda resposta: chamadas.append(resposta),
    )

    resposta = resultado.respostas_nutripedia[0]
    assert chamadas == []
    assert resposta.estado_extracao_sugestao == EstadoExtracaoSugestao.INDISPONIVEL
    assert resultado.status_atendimento == StatusAtendimento.PENDENTE


def test_falha_na_consulta_nutripedia_e_explicita_e_mantem_pendente():
    def consultar(_):
        raise RuntimeError("erro interno do provedor")

    resultado = analisar_cadastro(
        cadastro(condicoes_saude=["Doença de Crohn"]),
        consultor_nutripedia=consultar,
    )

    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert resultado.respostas_nutripedia == []
    assert any("Nutripédia não respondeu" in alerta.descricao for alerta in resultado.alertas)
    assert "erro interno do provedor" not in str(resultado.model_dump(mode="json"))


def test_recusa_da_nutripedia_fica_visivel_e_nao_vira_evidencia():
    resultado = analisar_cadastro(
        cadastro(condicoes_saude=["Condição sem cobertura"]),
        consultor_nutripedia=lambda _: SimpleNamespace(
            texto="A bibliografia consultada não cobre o assunto.",
            modelo="gemini-teste",
            fontes=[],
            recusou=True,
            citou_fonte=False,
        ),
    )

    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert resultado.respostas_nutripedia[0].recusou
    assert any("não encontrou informação suficiente" in alerta.descricao for alerta in resultado.alertas)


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


def _cadastro_com_declaracoes() -> dict:
    return {
        "data_nascimento": "1990-01-01",
        "regiao": "Sudeste",
        "altura_cm": 165,
        "peso_kg": 62,
        "sexo_biologico": "F",
        "atividade_pal": "1.70",
        "estilo_alimentar": "onivora",
        "alergias": ["Amendoim"],
        "intolerancias": [],
        "condicoes_saude": ["Refluxo (DRGE)"],
        "refeicoes": ["cafe_da_manha", "almoco", "jantar"],
    }


def test_declaracoes_liberadas_pela_matriz_ficam_com_cuidados():
    from ratatouille_agents.agents.guardiao.guardiao import StatusAtendimento
    from ratatouille_agents.agents.guardiao.guardiao_api import analisar_cadastro

    resultado = analisar_cadastro(
        _cadastro_com_declaracoes(), liberado_pela_matriz=lambda categoria, declaracao: True
    )
    assert resultado.status_atendimento == StatusAtendimento.COM_CUIDADOS
    assert resultado.pendencias == []
    assert any("contaminação cruzada" in o.texto for o in resultado.orientacoes_seguranca)


def test_declaracao_nao_liberada_continua_pendente():
    from ratatouille_agents.agents.guardiao.guardiao import StatusAtendimento
    from ratatouille_agents.agents.guardiao.guardiao_api import analisar_cadastro

    resultado = analisar_cadastro(
        _cadastro_com_declaracoes(),
        liberado_pela_matriz=lambda categoria, declaracao: declaracao == "Amendoim",
    )
    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert [p.campo for p in resultado.pendencias] == ["condicoes_saude"]


def test_sem_matriz_nada_e_liberado():
    from ratatouille_agents.agents.guardiao.guardiao import StatusAtendimento
    from ratatouille_agents.agents.guardiao.guardiao_api import analisar_cadastro

    resultado = analisar_cadastro(_cadastro_com_declaracoes())
    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert {p.campo for p in resultado.pendencias} == {"alergias", "condicoes_saude"}


def test_sugestao_atende_com_ids_e_fontes_nao_autoriza_condicao():
    from ratatouille_agents.agents.guardiao.guardiao import RegraSugeridaGuardiao

    fonte = ReferenciaFonte(documento="ficha.md", pagina=1, trecho="Trecho de evidência.")
    resultado = analisar_cadastro(
        cadastro(condicoes_saude=["Condição fictícia"]),
        consultor_nutripedia=lambda _: SimpleNamespace(
            texto="Orientação [1].", modelo="simulado", recusou=False, citou_fonte=True,
            fontes=[SimpleNamespace(trecho=SimpleNamespace(
                arquivo="ficha.md", pagina=1, texto="Trecho de evidência.",
            ))],
        ),
        extrator_politica=lambda _: SugestaoPoliticaGuardiao(
            politica_sugerida=ClassificacaoPoliticaSugerida.ATENDE,
            fundamentacao=FundamentacaoSugestaoPolitica.INFERIDA,
            justificativa="Sugestão sem aprovação.",
            regras_sugeridas=[RegraSugeridaGuardiao(
                descricao="Excluir lactose.", fontes=[fonte], restricoes_planejador=["sem_lactose"],
            )],
            fontes=[fonte], modelo="simulado",
        ),
    )
    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert resultado.regras_operacionais == []
    assert resultado.respostas_nutripedia[0].sugestao_politica.estado == "PENDENTE_AVALIACAO"


def test_analise_usa_data_referencia_para_idade():
    from datetime import date

    resultado = analisar_cadastro(
        cadastro(data_nascimento="2008-12-02"), data_referencia=date(2026, 12, 2),
    )
    assert resultado.status_atendimento == StatusAtendimento.PERMITIDO
    with pytest.raises(ValidationError):
        analisar_cadastro(
            cadastro(data_nascimento="2008-12-03"), data_referencia=date(2026, 12, 2),
        )


@pytest.mark.parametrize("politica,fundamentacao", [
    (ClassificacaoPoliticaSugerida.NAO_ATENDE, FundamentacaoSugestaoPolitica.INFERIDA),
    (ClassificacaoPoliticaSugerida.INCONCLUSIVO, FundamentacaoSugestaoPolitica.INCONCLUSIVA),
])
def test_sugestao_impeditiva_mantem_pendente_mesmo_com_politica_aprovada(politica, fundamentacao):
    fonte = ReferenciaFonte(documento="ficha.md", pagina=1, trecho="Evidência ambígua.")
    resultado = analisar_cadastro(
        cadastro(condicoes_saude=["Condição fictícia"]),
        liberado_pela_matriz=lambda *_: True,
        consultor_nutripedia=lambda _: SimpleNamespace(
            texto="Orientação [1].", modelo="simulado", recusou=False, citou_fonte=True,
            fontes=[SimpleNamespace(trecho=SimpleNamespace(
                arquivo="ficha.md", pagina=1, texto="Evidência ambígua.",
            ))],
        ),
        extrator_politica=lambda _: SugestaoPoliticaGuardiao(
            politica_sugerida=politica, fundamentacao=fundamentacao,
            justificativa="Risco não esclarecido.", regras_sugeridas=[],
            fontes=[fonte], modelo="simulado",
        ),
    )
    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert resultado.pendencias
    assert resultado.regras_operacionais == []


def test_bloqueio_deterministico_dispensa_envio_ao_provedor():
    consultas = []
    resultado = analisar_cadastro(
        cadastro(gestante=True, condicoes_saude=["Condição fictícia"]),
        consultor_nutripedia=lambda pergunta: consultas.append(pergunta) or SimpleNamespace(
            texto="Resposta sem dados adicionais.", modelo="simulado", recusou=True,
            citou_fonte=False, fontes=[],
        ),
    )
    assert resultado.status_atendimento == StatusAtendimento.NAO_PERMITIDO
    assert consultas == []


def test_resposta_rag_malformada_mantem_pendente():
    resultado = analisar_cadastro(
        cadastro(condicoes_saude=["Condição fictícia"]),
        consultor_nutripedia=lambda _: SimpleNamespace(texto="Resposta sem contrato"),
    )
    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    assert resultado.respostas_nutripedia == []
    assert resultado.alertas
