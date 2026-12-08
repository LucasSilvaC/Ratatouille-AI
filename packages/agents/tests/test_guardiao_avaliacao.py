import importlib.util
from pathlib import Path
from types import SimpleNamespace

from ratatouille_agents.agents.guardiao import (
    ClassificacaoPoliticaSugerida,
    FundamentacaoSugestaoPolitica,
    ReferenciaFonte,
    SugestaoPoliticaGuardiao,
)


ARQUIVO_AVALIACAO = (
    Path(__file__).resolve().parents[1]
    / "evals"
    / "guardiao"
    / "avaliar.py"
)
ESPEC = importlib.util.spec_from_file_location("avaliar_guardiao", ARQUIVO_AVALIACAO)
avaliar_guardiao = importlib.util.module_from_spec(ESPEC)
assert ESPEC.loader is not None
ESPEC.loader.exec_module(avaliar_guardiao)


def test_construir_casos_inclui_cadastro_e_extras_sem_duplicar():
    casos = avaliar_guardiao.construir_casos(
        ["Hipertensão", "Asma"],
        ("Asma", "HIV"),
    )

    assert [(caso["grupo"], caso["condicao"]) for caso in casos] == [
        ("Cadastro", "Hipertensão"),
        ("Cadastro", "Asma"),
        ("Fora do cadastro", "HIV"),
    ]
    assert all(caso["classificacao_esperada"] == "" for caso in casos)


def test_construir_casos_cobre_as_25_condicoes_do_formulario():
    condicoes = avaliar_guardiao.carregar_condicoes_cadastro()
    casos = avaliar_guardiao.construir_casos(condicoes)

    assert len(condicoes) == 25
    assert len(casos) == 29
    assert sum(caso["grupo"] == "Fora do cadastro" for caso in casos) == 4


def test_referencias_manuais_cobrem_os_cinco_casos_sem_virar_politica():
    casos = avaliar_guardiao.construir_casos()
    esperados = {
        caso["condicao"]: caso["classificacao_esperada"]
        for caso in casos
        if caso["classificacao_esperada"]
    }

    assert esperados == {
        "Retocolite ulcerativa": "NAO_ATENDE",
        "Cirrose": "NAO_ATENDE",
        "Fenilcetonúria": "NAO_ATENDE",
        "Disfagia": "NAO_ATENDE",
        "Pós-bariátrica": "NAO_ATENDE",
    }


def test_caso_sem_cobertura_nao_finge_que_luna_avaliou_a_referencia():
    caso = next(
        caso
        for caso in avaliar_guardiao.construir_casos()
        if caso["condicao"] == "Retocolite ulcerativa"
    )
    resposta = SimpleNamespace(
        texto="A bibliografia consultada não cobre o assunto.",
        modelo="gemini-teste",
        fontes=[],
        recusou=True,
        citou_fonte=False,
    )
    chamadas_luna = []
    linha = avaliar_guardiao.avaliar_caso(
        caso,
        lambda _: resposta,
        lambda resposta: chamadas_luna.append(resposta),
    )

    assert linha["Referência manual (não ativa)"] == "NAO_ATENDE"
    assert linha["Estado da avaliação"] == "SEM_COBERTURA"
    assert linha["Comparação com referência manual"] == (
        "SEM AVALIAÇÃO DO LUNA — SEM_COBERTURA"
    )
    assert chamadas_luna == []


def test_divergencia_do_luna_e_comparada_sem_mudar_a_sugestao():
    caso = next(
        caso
        for caso in avaliar_guardiao.construir_casos()
        if caso["condicao"] == "Disfagia"
    )
    trecho = SimpleNamespace(
        arquivo="disfagia.md",
        pagina=2,
        texto="Trecho bibliográfico citado.",
    )
    resposta = SimpleNamespace(
        texto="Resposta bibliográfica [1].",
        modelo="gemini-teste",
        fontes=[SimpleNamespace(trecho=trecho)],
        recusou=False,
        citou_fonte=True,
    )
    sugestao = SugestaoPoliticaGuardiao(
        politica_sugerida=ClassificacaoPoliticaSugerida.ATENDE,
        fundamentacao=FundamentacaoSugestaoPolitica.EXPLICITA,
        justificativa="Sugestão de teste do modelo.",
        fontes=[ReferenciaFonte(documento="disfagia.md", pagina=2)],
        modelo="gpt-6-luna",
    )

    linha = avaliar_guardiao.avaliar_caso(
        caso,
        lambda _: resposta,
        lambda _: sugestao,
    )

    assert linha["Referência manual (não ativa)"] == "NAO_ATENDE"
    assert linha["Classificação sugerida"] == "ATENDE"
    assert linha["Comparação com referência manual"] == "DIVERGENTE"


def test_avaliacao_exporta_sugestao_e_deixa_campos_manuais_vazios(tmp_path):
    trecho = SimpleNamespace(
        arquivo="hipertensao.md",
        pagina=2,
        texto="Trecho de apoio.",
    )
    resposta = SimpleNamespace(
        texto="Resposta bibliográfica [1].",
        modelo="gemini-teste",
        fontes=[SimpleNamespace(trecho=trecho)],
        recusou=False,
        citou_fonte=True,
    )
    sugestao = SugestaoPoliticaGuardiao(
        politica_sugerida=ClassificacaoPoliticaSugerida.INCONCLUSIVO,
        fundamentacao=FundamentacaoSugestaoPolitica.INCONCLUSIVA,
        justificativa="A evidência não define a política de atendimento.",
        fontes=[ReferenciaFonte(documento="hipertensao.md", pagina=2)],
        modelo="gpt-6-luna",
    )
    linha = avaliar_guardiao.avaliar_caso(
        {"grupo": "Cadastro", "condicao": "Hipertensão"},
        lambda _: resposta,
        lambda _: sugestao,
    )

    assert linha["Estado da avaliação"] == "CONCLUIDA"
    assert linha["Classificação sugerida"] == "INCONCLUSIVO"
    assert linha["Avaliação manual da sugestão Luna"] == ""

    destino = tmp_path / "avaliacao.xlsx"
    avaliar_guardiao.exportar_planilha([linha], destino)

    from openpyxl import load_workbook

    livro = load_workbook(destino, data_only=True)
    planilha = livro["Resultados"]
    assert planilha.max_row == 2
    assert planilha["B2"].value == "Hipertensão"
    assert planilha["K2"].value == "INCONCLUSIVO"
    assert planilha["R2"].value is None
    assert planilha["T2"].value is None
    assert planilha["V2"].value is None
    assert "Como avaliar" in livro.sheetnames
