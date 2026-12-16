import csv
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

from ratatouille_agents.agents.guardiao.guardiao import (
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


def test_construir_casos_matriz_preserva_categorias_e_esperativas():
    casos = avaliar_guardiao.construir_casos_matriz()

    assert len(casos) == 66
    assert sum(caso["grupo"] == "Estilo alimentar" for caso in casos) == 8
    assert sum(caso["grupo"] == "Alergia" for caso in casos) == 21
    assert sum(caso["grupo"] == "Intolerancia" for caso in casos) == 8
    assert sum(caso["grupo"] == "Condicao de saude" for caso in casos) == 25
    assert sum(caso["grupo"] == "Condicao fora do cadastro" for caso in casos) == 4
    assert {
        caso["condicao"]
        for caso in casos
        if caso["grupo"] == "Condicao fora do cadastro"
    } == {"Asma", "Câncer (não especificado)", "Rinite", "HIV"}
    retocolite = next(caso for caso in casos if caso["condicao"] == "Retocolite ulcerativa")
    assert retocolite["classificacao_esperada"] == "NAO_ATENDE"
    assert all(caso["categoria"] for caso in casos)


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


def test_avaliacao_usa_categoria_da_matriz_no_rag_e_na_sugestao():
    resposta = SimpleNamespace(
        texto="A ficha descreve esta escolha alimentar [1].",
        modelo="gemini-teste",
        fontes=[
            SimpleNamespace(
                trecho=SimpleNamespace(
                    arquivo="vegana.md",
                    pagina=1,
                    texto="Trecho de apoio.",
                )
            )
        ],
        recusou=False,
        citou_fonte=True,
    )
    capturadas = []
    sugestao = SugestaoPoliticaGuardiao(
        politica_sugerida=ClassificacaoPoliticaSugerida.INCONCLUSIVO,
        fundamentacao=FundamentacaoSugestaoPolitica.INCONCLUSIVA,
        justificativa="A ficha não define a política de atendimento.",
        fontes=[ReferenciaFonte(documento="vegana.md", pagina=1)],
        modelo="gpt-6-luna",
    )

    linha = avaliar_guardiao.avaliar_caso(
        {
            "grupo": "Estilo alimentar",
            "condicao": "vegana",
            "categoria": avaliar_guardiao.CategoriaConsultaNutripedia.ESTILO_ALIMENTAR,
        },
        lambda pergunta: capturadas.append(pergunta) or resposta,
        lambda resposta_guardiao: capturadas.append(resposta_guardiao.categoria)
        or sugestao,
    )

    assert "estilo alimentar: vegana" in capturadas[0]
    assert capturadas[1] == avaliar_guardiao.CategoriaConsultaNutripedia.ESTILO_ALIMENTAR
    assert linha["Categoria"] == "estilo alimentar"


def test_atualizar_matriz_guarda_sugestao_sem_ativar_politica(tmp_path):
    caminho = tmp_path / "matriz.csv"
    campos = [
        "Categoria",
        "Declaracao do formulario",
        "Sugestao LLM - politica",
        "Sugestao LLM - IDs Planejador",
        "Politica aprovada (manual)",
        "IDs Planejador aprovados",
        "Fonte/criterio de aprovacao",
        "Estado da revisao",
        "Observacoes",
        "Expectativa manual anterior (nao ativa)",
    ]
    original = {
        campo: ""
        for campo in campos
    }
    original.update(
        {
            "Categoria": "Condicao de saude",
            "Declaracao do formulario": "Disfagia",
            "Estado da revisao": "PENDENTE",
            "Expectativa manual anterior (nao ativa)": "NAO_ATENDE",
        }
    )
    with caminho.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=campos, delimiter=";")
        escritor.writeheader()
        escritor.writerow(original)

    resultado = {
        "Estado da avaliação": "CONCLUIDA",
        "Classificação sugerida": "ATENDE",
        "Justificativa da sugestão": "Sugestão de teste, não aprovada.",
        "Regras sugeridas": json.dumps(
            [
                {
                    "descricao": "Regra candidata.",
                    "fontes": [
                        {
                            "documento": "disfagia.md",
                            "pagina": 2,
                            "trecho": "Trecho não deve ser copiado para a matriz.",
                        }
                    ],
                }
            ],
            ensure_ascii=False,
        ),
        "Fontes da sugestão": json.dumps(
            [
                {
                    "documento": "disfagia.md",
                    "pagina": 2,
                    "trecho": "Trecho não deve ser copiado para a matriz.",
                }
            ],
            ensure_ascii=False,
        ),
        "Fontes e trechos da Nutripédia": "",
        "Comparação com referência manual": "DIVERGENTE",
    }
    avaliar_guardiao.atualizar_matriz_csv(
        {"indice_matriz": 0},
        resultado,
        caminho,
    )

    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        linha = next(csv.DictReader(arquivo, delimiter=";"))
    assert linha["Estado da avaliação LLM"] == "CONCLUIDA"
    assert linha["Sugestao LLM - politica"] == "ATENDE"
    assert linha["Politica aprovada (manual)"] == ""
    assert linha["IDs Planejador aprovados"] == ""
    assert linha["Estado da revisao"] == "PENDENTE"
    assert linha["Expectativa manual anterior (nao ativa)"] == "NAO_ATENDE"
    assert "disfagia.md, p. 2" in linha["Fontes da sugestão LLM"]
    assert "Trecho não deve ser copiado" not in linha["Regras sugeridas pela LLM"]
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
