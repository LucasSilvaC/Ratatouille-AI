import pandas as pd
import pytest

from ratatouille_ai_api.main import SESSOES, app, obter_despensa


def despensa_controlada():
    """Alimentos reais da TBCA em uma despensa reduzida exclusiva dos testes."""
    from ratatouille_agents.agents.planejador.tools.personalizacao_ml.substituicao_som import ARQ_TABELA
    tabela = pd.read_csv(ARQ_TABELA).fillna({"id_base": "", "nutriscore": ""})
    filtros = {
        "proteina": r"frango.*peito.*grelhad|ovo.*inteiro.*cozid",
        "carboidrato": r"^Arroz.*cozido",
        "leguminosa": r"^Feij.o.*cozido",
        "legumes": r"^Cenoura.*cozida",
        "fruta": r"^Banana, (?:prata|ouro|nanica), in natura",
    }
    itens = []
    for grupo, filtro in filtros.items():
        selecionados = tabela[tabela.descricao.str.contains(filtro, case=False, regex=True)].head(3)
        assert not selecionados.empty, grupo
        for refeicao in ("cafe_da_manha", "almoco", "lanche", "jantar"):
            itens.append(selecionados.assign(
                grupo=grupo, refeicao=refeicao, regiao="Brasil",
                camada="nucleo", rank=range(1, len(selecionados) + 1), porcao_g=100.0,
            ))
    return pd.concat(itens, ignore_index=True)



@pytest.fixture(autouse=True)
def catalogo_e_sessoes_isolados():
    app.dependency_overrides[obter_despensa] = despensa_controlada
    SESSOES.clear()
    yield
    app.dependency_overrides.clear()
    SESSOES.clear()
