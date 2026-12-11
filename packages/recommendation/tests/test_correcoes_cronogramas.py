"""Correções vindas da revisão dos cronogramas de exemplo (10 perfis, 3 dias cada)."""
from datetime import date

import pandas as pd
import pytest
from ratatouille_recommendation import Planejador
from ratatouille_recommendation.avaliador import AvaliadorIngredientes
from ratatouille_recommendation.montador import sem_acento

DIA = date(2026, 12, 14)


@pytest.mark.parametrize("descricao", ["Quibe, bovino, frito, c/sal", "Cereais, mistura p/ mingau",
                                       "Cuscuz, semolina, marroquino, cozido", "Tabule, c/ trigo para quibe",
                                       "Granola, caseira", "Panqueca nordestina, Bruaca"])
def test_celiaco_veta_preparacoes_com_trigo_que_a_tbca_nao_marca(descricao):
    av = AvaliadorIngredientes(restricoes=["celiaco"])
    assert av._veto_item(pd.Series({"descricao": descricao, "id_base": "", "alergeno_gluten": 0}))


@pytest.mark.parametrize("descricao", ["Cuscuz de milho, cozido", "Tapioca, c/ banana", "Mandioca, cozida"])
def test_celiaco_nao_veta_o_que_nao_tem_gluten(descricao):
    av = AvaliadorIngredientes(restricoes=["celiaco"])
    assert av._veto_item(pd.Series({"descricao": descricao, "id_base": "", "alergeno_gluten": 0})) is None


def test_vegano_tem_opcoes_em_todas_as_refeicoes():
    p = Planejador.da_entrada({"dados_dri": {"sexo": "M", "idade": 28, "altura_cm": 180, "peso_kg": 75,
                                             "pal": 1.7}, "regiao": "Sudeste", "restricoes": ["vegano"]},
                              data=DIA, chave_pessoa="vegano")
    for refeicao in p.refeicoes:
        r = p.opcoes(refeicao)
        assert r["opcoes"], (refeicao, r.get("motivo"))


def test_mesma_leguminosa_duas_vezes_e_vetada():
    p = Planejador.da_entrada({"dados_dri": {"sexo": "F", "idade": 25, "altura_cm": 168, "peso_kg": 58,
                                             "pal": 1.7}, "regiao": "Sul", "restricoes": ["vegetariano"]},
                              data=DIA, chave_pessoa="vegetariana")
    for refeicao in ("almoco", "jantar"):
        for op in p.opcoes(refeicao)["opcoes"]:
            nomes = [sem_acento(i["alimento"]).split(",")[0] for i in op["itens"]]
            assert not (sum("lentilha" in n for n in nomes) > 1 or sum("feijao" in n for n in nomes) > 1)


def test_fritura_e_embutido_descontam_na_nota():
    pen = AvaliadorIngredientes._penalidade_qualidade([
        [{"alimento": "Frango, grelhado"}, {"alimento": "Arroz, cozido"}],
        [{"alimento": "Frango, frito"}, {"alimento": "Arroz, cozido"}],
        [{"alimento": "Mortadela"}, {"alimento": "Batata, frita"}],
    ])
    assert pen[0] == 0 and pen[1] == pytest.approx(0.3) and pen[2] == pytest.approx(1.3)
