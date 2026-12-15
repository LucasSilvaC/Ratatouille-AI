import json
from types import SimpleNamespace

import pytest

from ratatouille_agents.agents.guardiao.config import obter_valor_env
from ratatouille_agents.agents.guardiao.guardiao import (
    ClassificacaoPoliticaSugerida,
    FundamentacaoSugestaoPolitica,
    ReferenciaFonte,
    RegraSugeridaGuardiao,
    SugestaoPoliticaGuardiao,
)
from ratatouille_agents.agents.guardiao.guardiao import RespostaNutripediaGuardiao
from ratatouille_agents.agents.guardiao.guardiao_llm import ExtratorPoliticaOpenAI


class ClienteOpenAIFalso:
    def __init__(self, saida):
        self.saida = saida
        self.responses = self
        self.argumentos = None

    def parse(self, **argumentos):
        self.argumentos = argumentos
        return SimpleNamespace(output_parsed=self.saida)


def resposta_nutripedia():
    return RespostaNutripediaGuardiao(
        categoria="condição de saúde",
        declaracao="Condição fictícia",
        texto="A ficha descreve uma orientação alimentar [1].",
        modelo="gemini-teste",
        recusou=False,
        citou_fonte=True,
        fontes=[
            ReferenciaFonte(
                documento="ficha.md",
                pagina=3,
                trecho="Orientação alimentar registrada.",
            )
        ],
    )


def test_extrator_usa_modelo_luna_e_mapeia_fontes_originais():
    cliente = ClienteOpenAIFalso(
        SimpleNamespace(
            politica_sugerida=ClassificacaoPoliticaSugerida.INCONCLUSIVO,
            fundamentacao=FundamentacaoSugestaoPolitica.INCONCLUSIVA,
            justificativa="A ficha não informa política de atendimento.",
            regras_sugeridas=[
                SimpleNamespace(
                    descricao="Considerar a orientação da ficha na avaliação.",
                    fontes_indices=[1],
                )
            ],
            fontes_indices=[1],
        )
    )

    sugestao = ExtratorPoliticaOpenAI(cliente=cliente)(resposta_nutripedia())

    assert cliente.argumentos["model"] == "gpt-6-luna"
    assert cliente.argumentos["text_format"].__name__ == "_SugestaoEstruturada"
    assert "rascunho para avaliação" in cliente.argumentos["instructions"]
    trecho = json.loads(cliente.argumentos["input"])["trechos"][0]
    entrada = json.loads(cliente.argumentos["input"])
    assert entrada["categoria"] == "condição de saúde"
    assert entrada["declaracao"] == "Condição fictícia"
    assert trecho["documento"] == "ficha.md"
    assert trecho["pagina"] == 3
    assert sugestao.estado == "PENDENTE_AVALIACAO"
    assert sugestao.modelo == "gpt-6-luna"
    assert sugestao.fontes[0].documento == "ficha.md"
    assert sugestao.regras_sugeridas[0].fontes[0].pagina == 3


def test_extrator_rejeita_indice_de_fonte_inexistente():
    cliente = ClienteOpenAIFalso(
        SimpleNamespace(
            politica_sugerida=ClassificacaoPoliticaSugerida.ATENDE,
            fundamentacao=FundamentacaoSugestaoPolitica.INFERIDA,
            justificativa="Rascunho.",
            regras_sugeridas=[],
            fontes_indices=[2],
        )
    )

    with pytest.raises(ValueError, match="índice de fonte inexistente"):
        ExtratorPoliticaOpenAI(cliente=cliente)(resposta_nutripedia())


def test_extrator_exige_saida_estruturada():
    cliente = ClienteOpenAIFalso(None)

    with pytest.raises(RuntimeError, match="saída estruturada"):
        ExtratorPoliticaOpenAI(cliente=cliente)(resposta_nutripedia())


def test_sugestao_nao_aceita_classificacao_e_fundamentacao_inconsistentes():
    fonte = ReferenciaFonte(documento="ficha.md")

    with pytest.raises(ValueError, match="devem concordar"):
        SugestaoPoliticaGuardiao(
            politica_sugerida=ClassificacaoPoliticaSugerida.NAO_ATENDE,
            fundamentacao=FundamentacaoSugestaoPolitica.INCONCLUSIVA,
            justificativa="Texto de teste.",
            regras_sugeridas=[
                RegraSugeridaGuardiao(
                    descricao="Regra de teste.",
                    fontes=[fonte],
                )
            ],
            fontes=[fonte],
            modelo="gpt-6-luna",
        )


def test_configuracao_openai_prioriza_ambiente_e_suporta_infra_env(
    monkeypatch,
    tmp_path,
):
    arquivo_env = tmp_path / ".env"
    arquivo_env.write_text("OPENAI_API_KEY=chave-teste\n", encoding="utf-8")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    assert obter_valor_env("OPENAI_API_KEY", arquivo_env) == "chave-teste"
    monkeypatch.setenv("OPENAI_API_KEY", "chave-ambiente")
    assert obter_valor_env("OPENAI_API_KEY", arquivo_env) == "chave-ambiente"


def test_extrator_fecha_cliente_apos_uso():
    class ClienteFalso:
        fechado = False

        def close(self):
            self.fechado = True

    cliente = ClienteFalso()
    extrator = ExtratorPoliticaOpenAI(cliente=cliente)
    extrator.close()
    extrator.close()
    assert cliente.fechado
