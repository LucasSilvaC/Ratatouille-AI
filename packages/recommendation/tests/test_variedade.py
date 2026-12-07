"""
Testes do sorteio de alimentos do Montador (variedade) e da opção reservada para a novidade.

    python -m pytest tests/test_variedade.py -q
"""
from datetime import date

import numpy as np
import pytest

from ratatouille_recommendation.avaliador import AvaliadorIngredientes
from ratatouille_recommendation.planejador import Planejador
from ratatouille_recommendation.montador import MontadorIngredientes

MULHER = {"sexo": "F", "idade": 30, "altura_cm": 163, "peso_kg": 62, "atividade": "pouco_ativo"}


@pytest.fixture(scope="module")
def m():
    return MontadorIngredientes(regiao="Sudeste")


def test_sem_sorteio_sao_os_mais_comidos(m):
    """Sem sorteio: na proteína, o mais comido de cada tipo vem primeiro (variedade), depois o resto pela POF."""
    t = m.itens("almoco", "proteina")
    assert len(t) == 8 and not t.novidade.any()
    k = t.subtipo.nunique()
    assert t.subtipo.iloc[:k].is_unique and k >= 5
    assert list(t["rank"].iloc[:k]) == sorted(t["rank"].iloc[:k])
    assert list(t["rank"].iloc[k:]) == sorted(t["rank"].iloc[k:])
    c = m.itens("almoco", "carboidrato")
    assert list(c["rank"]) == sorted(c["rank"])


def test_populares_fixos_e_sorteados_por_semente(m):
    a = m.itens("almoco", "proteina", rng=np.random.default_rng(1))
    b = m.itens("almoco", "proteina", rng=np.random.default_rng(1))
    c = m.itens("almoco", "proteina", rng=np.random.default_rng(2))
    assert len(a) == 8 and a.novidade.sum() == 4
    assert list(a.codigo) == list(b.codigo)                          # mesma semente, mesmos sorteados
    assert list(a.codigo[:4]) == list(c.codigo[:4])                  # os populares não mudam
    assert set(a.codigo[4:]) != set(c.codigo[4:])                    # os sorteados mudam
    assert a.codigo.is_unique


def test_sorteio_cobre_subtipos_diferentes(m):
    sub = m.itens("almoco", "proteina", rng=np.random.default_rng(3)).query("novidade").subtipo
    assert sub.nunique() >= 3


def test_vetados_sao_repostos(m):
    """Vetados saem ANTES de escolher: o grupo é completado com os seguintes e com a diversidade."""
    av = AvaliadorIngredientes(["sem_porco", "vegetariano"])
    sem = m.itens("almoco", "proteina", av._veto_item)               # só o núcleo: o que houver (até 8)
    com = m.itens("almoco", "proteina", av._veto_item, np.random.default_rng(5))
    assert 0 < len(sem) <= 8 and len(com) == 8
    for t in (sem, com):
        assert not any(av._veto_item(r) for _, r in t.iterrows())


def test_cronograma_varia_por_dia_e_repete_no_mesmo_dia():
    c = Planejador(MULHER, regiao="Sudeste", data=date(2026, 11, 24))
    hoje = [o["itens"] for o in c.opcoes("almoco")["opcoes"]]
    assert c.opcoes("almoco")["opcoes"][0]["itens"] == hoje[0]      # recarregar não muda
    c.novo_dia()
    assert c.data == date(2026, 11, 25)
    amanha = [o["itens"] for o in c.opcoes("almoco")["opcoes"]]
    assert amanha != hoje
    fixo = Planejador(MULHER, regiao="Sudeste", variar=False)
    assert not any(o["novidade"] for o in fixo.opcoes("almoco")["opcoes"])


def test_uma_opcao_traz_novidade():
    c = Planejador(MULHER, regiao="Sudeste", data=date(2026, 11, 24))
    for ref in c.refeicoes:
        ops = c.opcoes(ref)
        if ops["avaliacao"].get("novidades_disponiveis"):
            assert any(o["novidade"] for o in ops["opcoes"]), ref


def test_peixe_aparece_com_e_sem_sorteio():
    """Peixe não está entre os mais comidos do almoço do Sudeste, mas aparece: a proteína traz o mais comido de
    cada tipo (variedade) e o sorteio traz outros; o bandit aprende com a escolha."""
    vistos = {}
    for variar in (False, True):
        c = Planejador(MULHER, regiao="Sudeste", variar=variar, data=date(2026, 11, 1))
        n = 0
        for _ in range(12):
            c.opcoes("almoco")
            sub = [next(i["subtipo"] for i in it if i["grupo"] == "proteina") for it in c.mostradas["almoco"].itens]
            n += sub.count("peixe")
            c.escolher("almoco", sub.index("peixe") if "peixe" in sub else 0)
            c.novo_dia()
        vistos[variar] = n
    assert vistos[False] > 0 and vistos[True] > 0


def test_sorteio_so_traz_itens_de_prato():
    """O sorteio não traz temperos, farinhas, cereal cru nem pratos de dois grupos, em nenhuma região."""
    import re

    from ratatouille_recommendation.montador import faz_papel_no_grupo, nome_sem_preparo, sem_acento
    from ratatouille_recommendation.restricoes import tipos_do_alimento

    for regiao in ("Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"):
        m = MontadorIngredientes(regiao=regiao)
        for semente in range(5):
            for refeicao in ("cafe_da_manha", "almoco", "lanche", "jantar"):
                for grupo in ("proteina", "carboidrato", "leguminosa", "legumes", "fruta"):
                    t = m.itens(refeicao, grupo, rng=np.random.default_rng(semente))
                    for descricao in t[t.novidade].descricao:
                        assert faz_papel_no_grupo(descricao, grupo), descricao
                        nome = nome_sem_preparo(descricao)
                        if grupo not in ("legumes", "fruta"):
                            assert not re.search(r"\bcrua?\b", nome), nome
                        if grupo == "leguminosa":
                            assert not {"carne", "ave", "peixe"} & tipos_do_alimento(nome), nome
                    assert t.novidade.sum() <= len(t)


def test_diversidade_no_maximo_um_por_grupo(m):
    from ratatouille_recommendation.montador import DIVERSIDADE_MAX

    for semente in range(10):
        for grupo in ("proteina", "carboidrato", "legumes", "fruta"):
            t = m.itens("almoco", grupo, rng=np.random.default_rng(semente))
            vindos_da_div = t.codigo.isin(m.diversidade.codigo) & ~t.codigo.isin(m.d.codigo)
            assert vindos_da_div.sum() <= DIVERSIDADE_MAX.get(grupo, 0)


def test_pipoca_nao_entra_nem_como_popular():
    """A pipoca é o 2º carboidrato mais comido no lanche (POF), mas não é prato: sai até dos populares."""
    for regiao in ("Nordeste", "Sudeste", "Sul"):
        m = MontadorIngredientes(regiao=regiao)
        for rng in (None, np.random.default_rng(0)):
            t = m.itens("lanche", "carboidrato", rng=rng)
            assert not t.descricao.str.contains("pipoca", case=False).any()


@pytest.mark.parametrize("refeicao", ["cafe_da_manha", "lanche_da_manha", "lanche_da_tarde"])
def test_sem_arroz_nem_macarrao_no_cafe_e_no_lanche(refeicao):
    """Arroz e macarrão ficam só no almoço e no jantar."""
    for regiao in ("Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul", "Brasil"):
        m = MontadorIngredientes(regiao=regiao)
        for rng in (None, np.random.default_rng(1), np.random.default_rng(2)):
            t = m.itens(refeicao, "carboidrato", rng=rng)
            assert not set(t.subtipo) & {"arroz", "massa"}, (regiao, list(t.descricao))
    assert {"arroz"} <= set(MontadorIngredientes(regiao="Sudeste").itens("almoco", "carboidrato").subtipo)


def test_tipo_raro_sai_pela_fatia_minima():
    """Batata é cerca de 1% dos carboidratos do lanche no Sudeste (POF): abaixo de 5%, sai."""
    t = MontadorIngredientes(regiao="Sudeste").itens("lanche", "carboidrato", rng=np.random.default_rng(0))
    assert "batata" not in set(t.subtipo)


def test_fatia_minima_e_calculada_por_regiao():
    """A regra usa os registros da POF de cada região: mandioca e tapioca ficam no café do Norte."""
    norte = MontadorIngredientes(regiao="Norte").itens("cafe_da_manha", "carboidrato", rng=np.random.default_rng(0))
    assert "raiz" in set(norte.subtipo)


@pytest.mark.parametrize("descricao, grupo, fica", [
    # o preparo ("refogado (c/ óleo, cebola e alho)", "c/ casca") não conta: o alimento fica
    ("Carne, frango, inteiro, refogada (c/ óleo, cebola e alho), c/ sal", "proteina", True),
    ("Couve, manteiga, refogada (c/ óleo, cebola e alho), c/ sal", "legumes", True),
    ("Peixe, água salgada, pescada, ensopado (c/ cebola, tomate e pimentão), c/ óleo, c/ sal", "proteina", True),
    ("Pera, ´Park´,  c/ casca, in natura, Pyrus communis L.", "fruta", True),
    ("Crustáceo, camarão, Sete Barbas, sem cabeça, com casca, frito, s/ sal", "proteina", True),
    # palavra inteira: coalho não é alho, pimentão não é pimenta, batata salsa é batata
    ("Queijo, coalho", "proteina", True),
    ("Pimentão, verde, cru, Capsicum annuum L.", "legumes", True),
    ("Batata, baroa (mandioquinha, batata salsa), s/ casca, cozida", "carboidrato", True),
    ("Alho-poró, cozido, drenado, s/ óleo, s/ sal", "legumes", True),
    ("Pão de alho, assado, (pão francês, maionese, alho)", "carboidrato", True),
    ("Orelha-de-padre, semente, seca, cozida, s/ óleo, c/ sal", "leguminosa", True),
    # temperos, petiscos, cascas e crus continuam fora
    ("Alho, refogado (c/ óleo de soja), s/ sal", "legumes", False),
    ("Salsa, cozida, drenada, s/ óleo, s/ sal", "legumes", False),
    ("Pimenta, branca, em grão, Piper nigrum", "legumes", False),
    ("Cheiro-verde (50% cebolinha verde, 50% salsa), cozido, s/ óleo, s/ sal", "legumes", False),
    ("Cominho, semente, Cuminum cyminum", "legumes", False),
    ("Laranja, casca, in natura, Citrus spp.", "fruta", False),
    ("Milho, pipoca, preparada, c/ óleo de soja, c/ açúcar", "carboidrato", False),
    ("Aveia, flocos, finos, Avena sativa", "carboidrato", False),
    ("Macarrão, trigo, seco, cru (média de diferentes marcas)", "carboidrato", False),
    ("Pão, de queijo, industrializado, assado", "carboidrato", False),
    # prato de proteína que já traz o carboidrato
    ("Paella de frutos do mar, c/ sal, (arroz polido, frutos do mar - camarão, lula)", "proteina", False),
    ("Sushi, (arroz para sushi (c/ vinagre de arroz, açúcar e sal), alga nori, salmão e cream cheese)",
     "proteina", False),
])
def test_faz_papel_no_grupo_olha_o_alimento_e_nao_o_preparo(descricao, grupo, fica):
    from ratatouille_recommendation.montador import faz_papel_no_grupo

    assert faz_papel_no_grupo(descricao, grupo) is fica


def test_diversidade_volta_sem_pratos_de_dois_grupos():
    """A diversidade entra em todos os grupos, mas fora da proteína não traz prato com carne, peixe, feijão ou ovo."""
    from ratatouille_recommendation.montador import PRATO_DE_DOIS_GRUPOS, sem_acento, sem_parenteses
    from ratatouille_recommendation.restricoes import tipos_do_alimento

    vieram = set()
    for regiao in ("Norte", "Nordeste", "Sudeste", "Sul"):
        m = MontadorIngredientes(regiao=regiao)
        so_div = set(m.diversidade.codigo) - set(m.d.codigo)
        for semente in range(5):
            for refeicao in ("cafe_da_manha", "almoco", "lanche", "jantar"):
                for grupo in ("carboidrato", "legumes", "fruta"):
                    t = m.itens(refeicao, grupo, rng=np.random.default_rng(semente))
                    for descricao in t[t.codigo.isin(so_div)].descricao:
                        vieram.add(grupo)
                        assert not {"carne", "ave", "peixe", "frutos_do_mar"} & tipos_do_alimento(sem_acento(descricao))
                        assert not PRATO_DE_DOIS_GRUPOS.search(sem_parenteses(descricao)), descricao
    assert vieram == {"carboidrato", "legumes", "fruta"}
