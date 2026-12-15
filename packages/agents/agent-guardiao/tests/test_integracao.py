import pytest
from ratatouille_agents.agents.guardiao.integracao import IntegracaoGuardiaoInvalida, ler_bloco_ficha

@pytest.mark.parametrize("texto, mensagem", [
    ("---\nexcluir_alimentos: limão\nrevisado_por: x\n---\n", "lista JSON"),
    ("---\ncarboidrato_pct: [45]\nrevisado_por: x\n---\n", "mínimo, máximo"),
    ("---\nexcluir_tudo: []\n---\n", "chave desconhecida"),
    ("---\nrevisado_por: x\nrevisado_por: y\n---\n", "chave repetida"),
    ("---\nrevisado_por: x\n", "fechamento"),
])
def test_bloco_mal_formado_e_recusado(tmp_path, texto, mensagem):
    ficha = tmp_path / "ficha.md"
    ficha.write_text(texto, encoding="utf-8")
    with pytest.raises(IntegracaoGuardiaoInvalida, match=mensagem):
        ler_bloco_ficha(ficha)


def test_ficha_sem_bloco_nao_acrescenta_nada(tmp_path):
    ficha = tmp_path / "ficha.md"
    ficha.write_text("# Ficha\n\nTexto.\n", encoding="utf-8")
    assert ler_bloco_ficha(ficha) is None


def test_matriz_ativa_somente_aprovacao_manual(tmp_path):
    from ratatouille_agents.agents.guardiao.integracao import carregar_politicas_aprovadas

    matriz = tmp_path / "matriz.csv"
    matriz.write_text(
        "Categoria;Declaracao do formulario;Sugestao LLM - politica;"
        "Politica aprovada (manual);IDs Planejador aprovados;"
        "Fonte/criterio de aprovacao;Estado da revisao\n"
        "Estilo alimentar;onivora;ATENDE;;;;PENDENTE\n"
        "Estilo alimentar;semivegetariana;NAO_ATENDE;ATENDE;[];"
        "Revisão humana documentada;APROVADA\n"
        "Intolerancia;Lactose;ATENDE;ATENDE;[\"sem_lactose\"];"
        "Revisão humana documentada;APROVADA\n"
        "Condicao de saude;Asma;ATENDE;ATENDE;[];"
        "Revisão humana documentada;APROVADA\n"
        "Condicao fora do cadastro;HIV;ATENDE;ATENDE;[];"
        "Revisão humana documentada;APROVADA\n",
        encoding="utf-8-sig",
    )

    politicas = carregar_politicas_aprovadas(matriz)

    assert set(politicas) == {
        ("estilo alimentar", "semivegetariana"),
        ("intolerância", "lactose"),
        ("condição de saúde", "asma"),
        ("condição de saúde", "hiv"),
    }
    assert politicas[("estilo alimentar", "semivegetariana")].politica == "ATENDE"
    assert politicas[("intolerância", "lactose")].ids_planejador_aprovados == (
        "sem_lactose",
    )



from datetime import date
import json
from pathlib import Path

from ratatouille_agents.agents.guardiao import integracao
from ratatouille_agents.agents.guardiao.guardiao import (
    CategoriaConsultaNutripedia, JustificativaGuardiao, ReferenciaFonte,
    RegraOperacionalGuardiao, ResultadoGuardiao, StatusAtendimento, validar_cadastro,
)
from ratatouille_agents.agents.guardiao.guardiao_api import analisar_cadastro

DADOS = Path(__file__).parent / "dados"


def cadastro_integracao(**alteracoes):
    entrada = json.loads((Path(__file__).parent / "fixtures/cadastro.json").read_text(encoding="utf-8"))
    return {**entrada, **alteracoes}


@pytest.fixture
def politicas_teste(monkeypatch):
    monkeypatch.setenv("RATATOUILLE_FICHAS_DIR", str(DADOS / "fichas"))
    return integracao.carregar_politicas_aprovadas(DADOS / "matriz_politicas_teste.csv")


def analisar_com_politicas(cadastro, politicas):
    return analisar_cadastro(
        cadastro, data_referencia=date(2026, 12, 9),
        liberado_pela_matriz=integracao.liberado_pela_matriz(politicas),
        bloqueado_pela_matriz=integracao.bloqueado_pela_matriz(politicas),
        restricoes_deterministicas=integracao.mapear_restricoes_deterministicas,
    )


def test_cadastro_aprovado_preserva_exclusoes_faixas_e_avisos(politicas_teste):
    resultado = analisar_com_politicas(cadastro_integracao(), politicas_teste)
    entrada = integracao.entrada_planejador_do_guardiao(
        resultado, data_referencia=date(2026, 12, 9), politicas_aprovadas=politicas_teste,
    )
    assert resultado.status_atendimento == StatusAtendimento.COM_CUIDADOS
    assert entrada["restricoes"] == ["alergia_amendoim"]
    assert entrada["faixas_macro"][0]["carboidrato_pct"] == [45, 55]
    assert entrada["criterios_excluidos"][0]["criterio"] == "frituras"
    assert entrada["ingredientes_excluidos"][0]["identificador"]
    assert entrada["avisos"]
    assert "nome" not in entrada
    assert entrada["dados_dri"]["idade"] == 36


def test_regra_llm_citada_nao_substitui_politica_aprovada():
    perfil = validar_cadastro(cadastro_integracao(alergias=[], condicoes_saude=["Nova condicao"]))
    resultado = ResultadoGuardiao(
        perfil_validado=perfil, status_atendimento=StatusAtendimento.COM_CUIDADOS,
        justificativa=JustificativaGuardiao(resumo="Sugestao"),
        regras_operacionais=[RegraOperacionalGuardiao(
            categoria=CategoriaConsultaNutripedia.CONDICAO_SAUDE, declaracao="Nova condicao",
            restricoes_planejador=["sem_lactose"],
            fontes=[ReferenciaFonte(documento="ficha.md", trecho="Uma citacao")],
        )],
    )
    with pytest.raises(IntegracaoGuardiaoInvalida):
        integracao.entrada_planejador_do_guardiao(resultado, politicas_aprovadas={})


def test_ficha_apontada_por_politica_nao_pode_escapar_da_pasta(politicas_teste):
    catalogo = {
        chave: politica.model_copy(update={"ficha": "../../fora.md"}) if politica.ficha else politica
        for chave, politica in politicas_teste.items()
    }
    resultado = analisar_com_politicas(cadastro_integracao(), catalogo)
    with pytest.raises(IntegracaoGuardiaoInvalida, match="fora da pasta"):
        integracao.entrada_planejador_do_guardiao(resultado, politicas_aprovadas=catalogo)


def test_ficha_sem_revisor_nao_cria_entrada(politicas_teste):
    cadastro = cadastro_integracao(alergias=[], condicoes_saude=["Gota / \u00e1cido \u00farico alto"])
    resultado = analisar_com_politicas(cadastro, politicas_teste)
    with pytest.raises(IntegracaoGuardiaoInvalida, match="sem revisado_por"):
        integracao.entrada_planejador_do_guardiao(resultado, politicas_aprovadas=politicas_teste)


def test_escolhas_deterministicas_independem_da_matriz():
    cadastro = cadastro_integracao(condicoes_saude=[], estilo_alimentar="lactovegetariana")
    resultado = analisar_com_politicas(cadastro, {})
    entrada = integracao.entrada_planejador_do_guardiao(resultado, politicas_aprovadas={})
    assert entrada["restricoes"] == ["vegetariano", "sem_ovo", "alergia_amendoim"]


def test_ausencia_de_regra_para_alergia_mantem_pendente():
    resultado = analisar_com_politicas(
        cadastro_integracao(alergias=["Mostarda"], condicoes_saude=[]), {},
    )
    assert resultado.status_atendimento == StatusAtendimento.PENDENTE
    with pytest.raises(IntegracaoGuardiaoInvalida):
        integracao.entrada_planejador_do_guardiao(resultado, politicas_aprovadas={})
