from src import Planejador
from src.geracao_cardapio.avaliador_opcoes import AvaliadorIngredientes
from src.regras_nutricionais.restricoes_alimentares import _norm
from ratatouille_agents.agents.planejador import Planejador as PlanejadorAtual
from ratatouille_agents.agents.planejador.tools.geracao_cardapio.avaliador_opcoes import AvaliadorIngredientes as AvaliadorAtual


def test_imports_legados_apontam_para_implementacao_canonica():
    assert Planejador is PlanejadorAtual
    assert AvaliadorIngredientes is AvaliadorAtual
    assert _norm("FEIJÃO") == "feijao"
