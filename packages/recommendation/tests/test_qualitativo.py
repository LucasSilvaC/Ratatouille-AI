"""A camada que a pessoa vê (qualitativo.py), o grupo de verduras e o cruzamento de duas regiões."""
import re
from datetime import date

import pandas as pd
import pytest
from ratatouille_recommendation.montador import (
    GRUPOS_REFEICAO,
    MontadorIngredientes,
    separar_verduras,
)
from ratatouille_recommendation.planejador import Planejador
from ratatouille_recommendation.qualitativo import (
    CARNES_OVOS,
    CEREAIS,
    FEIJOES,
    FONTE_MIN,
    LEITES,
    RAIZES,
    VDR,
    cor,
    cores,
    destaques,
    grupo_alimentar,
    micronutrientes,
    nome_curto,
    processamento,
    resumo_dia,
    resumo_refeicao,
)

DRI = {"sexo": "F", "idade": 30, "altura_cm": 165, "peso_kg": 60, "pal": 1.6}


@pytest.fixture(scope="module")
def dia_sudeste_nordeste():
    p = Planejador(DRI, regiao="Sudeste", regiao_origem="Nordeste", refeicoes_por_dia=3, data=date(2026, 12, 14))
    return p, p.dia()


# ---------------------------------------------------------------- VDR e destaques
def test_vdr_da_anvisa():
    """IN 75/2020, Anexo II."""
    assert VDR == {"vit_a_rae_mcg": 800, "vit_c_mg": 100, "vit_d_mcg": 15, "ferro_mg": 14, "zinco_mg": 11,
                   "selenio_mcg": 60, "fosforo_mg": 700, "magnesio_mg": 420, "potassio_mg": 3500,
                   "calcio_mg": 1000, "folato_mcg": 400, "vit_b12_mcg": 2.4}


def test_micronutrientes_cobrem_a_despensa():
    despensa = pd.read_csv(MontadorIngredientes.__init__.__globals__["ARQ_DESPENSA"], usecols=["codigo"])
    assert set(despensa.codigo) <= set(micronutrientes().index)


def test_destaque_so_com_15_por_cento_do_vdr():
    t = micronutrientes()
    codigo = t.vit_c_mg.idxmax()                                   # o alimento com mais vitamina C
    gramas_fonte = 100 * FONTE_MIN * VDR["vit_c_mg"] / t.loc[codigo, "vit_c_mg"]
    assert "vitamina C" in destaques([{"codigo": codigo, "gramas": 1.01 * gramas_fonte}])
    assert "vitamina C" not in destaques([{"codigo": codigo, "gramas": 0.99 * gramas_fonte}])


def test_no_maximo_tres_destaques_e_teor_desconhecido_nao_conta():
    assert destaques([{"codigo": "NAO-EXISTE", "gramas": 500}]) == []
    t = micronutrientes()
    itens = [{"codigo": c, "gramas": 300} for c in t.index[:40]]
    assert len(destaques(itens)) == 3


# ---------------------------------------------------------------- grupos alimentares
@pytest.mark.parametrize(("item", "esperado"), [
    ({"grupo": "proteina", "subtipo": "ovo", "alimento": "Ovo, galinha, cozido"}, (CARNES_OVOS, "animal")),
    ({"grupo": "proteina", "subtipo": "queijo", "alimento": "Queijo, minas, frescal"}, (LEITES, "animal")),
    ({"grupo": "proteina", "subtipo": "outro", "alimento": "Tofu, grelhado"}, (FEIJOES, "vegetal")),
    ({"grupo": "proteina", "subtipo": "leguminosa", "alimento": "Feijão, carioca"}, (FEIJOES, "vegetal")),
    ({"grupo": "carboidrato", "subtipo": "pao", "alimento": "Pão, trigo, francês"}, (CEREAIS, "vegetal")),
    ({"grupo": "carboidrato", "subtipo": "raiz", "alimento": "Mandioca, cozida"}, (RAIZES, "vegetal")),
])
def test_grupo_alimentar(item, esperado):
    assert grupo_alimentar(item) == esperado


def test_nome_curto_mantem_acentos_e_diz_o_alimento():
    assert nome_curto("Pão, trigo, francês") == "Pão (francês)"            # "trigo" não diz qual pão
    assert nome_curto("Couve, manteiga, refogada (c/ óleo, cebola e alho)") == "Couve"
    assert nome_curto("Carne, boi, patinho, grelhado") == "Carne (boi)"
    assert nome_curto("Peixe, água salgada, pescada, assada") == "Peixe (pescada)"
    assert nome_curto("Feijão, carioca, cozido") == "Feijão"


# ---------------------------------------------------------------- o que a pessoa vê
def test_mensagem_sem_numeros_de_nutrientes(dia_sudeste_nordeste):
    _, dia = dia_sudeste_nordeste
    for refeicao in dia["refeicoes"].values():
        for op in refeicao["opcoes"]:
            u = op["para_usuario"]
            # o único número é a contagem de grupos
            texto = u["mensagem"].replace("vitamina B12", "vitamina B")
            assert set(re.findall(r"\d+", texto)) <= {str(u["n_grupos"])}, u["mensagem"]
            assert not re.search(r"kcal|\bg\b|%|mg|mcg", u["mensagem"])
            assert u["n_grupos"] == len(u["grupos_alimentares"]) >= 3
            assert len(u["destaques"]) <= 3


def test_pratinho_no_almoco_e_no_jantar(dia_sudeste_nordeste):
    _, dia = dia_sudeste_nordeste
    for nome, refeicao in dia["refeicoes"].items():
        for op in refeicao["opcoes"]:
            u = op["para_usuario"]
            if nome in ("almoco", "jantar"):
                assert u["pratinho"]["completo"], u["pratinho"]
                assert all(u["pratinho"][q] for q in ("cereais", "proteinas", "legumes", "verduras"))
                assert "quatro quadrantes" in u["mensagem"]
            else:
                assert "pratinho" not in u


def test_resumo_do_dia_conta_alimentos_e_grupos(dia_sudeste_nordeste):
    p, dia = dia_sudeste_nordeste
    p.escolhidas = {}
    assert p.resumo_do_dia()["n_alimentos"] == 0
    assert p.resumo_do_dia()["faltam"] == ["Café da manhã", "Almoço", "Jantar"]
    for r in p.refeicoes:
        p.escolher(r, 0)
    resumo = p.resumo_do_dia()
    nomes = {a for r in dia["refeicoes"].values() for a in r["opcoes"][0]["para_usuario"]["alimentos"]}
    assert resumo["n_alimentos"] == len(nomes)
    assert resumo["faltam"] == []
    assert resumo["mensagem"].startswith(f"Hoje você consumiu {len(nomes)} alimentos diferentes de "
                                         f"{resumo['n_grupos']} grupos alimentares.")
    # almoço e jantar trazem feijão, fruta e verduras: os três marcadores saudáveis do Sisvan
    assert resumo["marcadores_saudaveis"] == ["feijão", "frutas frescas", "verduras e/ou legumes"]
    assert "os três marcadores de alimentação saudável do SUS" in resumo["mensagem"]


def test_resumo_dia_sem_refeicoes():
    assert resumo_dia({})["mensagem"] == "Nenhuma refeição escolhida hoje ainda."


def test_resumo_refeicao_de_cafe():
    itens = [{"grupo": "carboidrato", "subtipo": "pao", "alimento": "Pão, trigo, francês", "codigo": "x", "gramas": 50},
             {"grupo": "proteina", "subtipo": "ovo", "alimento": "Ovo, galinha, mexido", "codigo": "y", "gramas": 50},
             {"grupo": "fruta", "subtipo": "citrica", "alimento": "Laranja, pera", "codigo": "z", "gramas": 150}]
    u = resumo_refeicao(itens, "cafe_da_manha")
    assert u["grupos_alimentares"] == ["cereais", "carnes e ovos", "frutas"]
    assert u["fontes"] == {"vegetal": True, "animal": True}
    assert u["mensagem"].startswith("Com essa refeição, você consome 3 grupos alimentares: cereais, carnes e ovos e "
                                    "frutas. Ela contempla fontes vegetais e animais.")


# ---------------------------------------------------------------- verduras
def test_verduras_separadas_dos_legumes():
    t = pd.DataFrame({"grupo": ["legumes"] * 5 + ["fruta"],
                      "descricao": ["Alface, crua", "Couve, manteiga, refogada (c/ óleo)", "Brócolis, cozido",
                                    "Tomate, cru", "Cenoura, cozida", "Couve, ?"]})
    assert separar_verduras(t).grupo.tolist() == ["verduras", "verduras", "verduras", "legumes", "legumes", "fruta"]


@pytest.mark.parametrize("regiao", ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"])
def test_almoco_e_jantar_tem_verduras_em_toda_regiao(regiao):
    assert "verduras" in GRUPOS_REFEICAO["almoco"]
    m = MontadorIngredientes(regiao=regiao)
    for refeicao in ("almoco", "jantar"):
        assert len(m.itens(refeicao, "verduras")), (regiao, refeicao)
        assert not len(set(m.itens(refeicao, "verduras").codigo) & set(m.itens(refeicao, "legumes").codigo))


# ---------------------------------------------------------------- duas regiões
def test_cruza_a_regiao_atual_e_a_de_origem():
    sul, norte = MontadorIngredientes(regiao="Sul"), MontadorIngredientes(regiao="Norte")
    as_duas = MontadorIngredientes(regiao="Sul", regiao_origem="Norte")
    assert set(sul.d.codigo) | set(norte.d.codigo) == set(as_duas.d.codigo)
    assert not as_duas.d.duplicated(["refeicao", "grupo", "codigo"]).any()
    # os mais comidos das duas regiões entram juntos (intercalados pela posição na POF)
    for grupo in ("carboidrato", "proteina", "fruta"):
        topo = set(as_duas.itens("almoco", grupo).codigo)
        assert sul.itens("almoco", grupo).codigo.iloc[0] in topo
        assert norte.itens("almoco", grupo).codigo.iloc[0] in topo


def test_origem_igual_ou_desconhecida_e_so_a_regiao_atual():
    sul = MontadorIngredientes(regiao="Sul")
    for origem in (None, "Sul", "Marte"):
        m = MontadorIngredientes(regiao="Sul", regiao_origem=origem)
        assert m.regiao_origem is None
        assert m.d.codigo.tolist() == sul.d.codigo.tolist()


def test_entrada_aceita_regiao_origem():
    p = Planejador.da_entrada({"dados_dri": DRI, "regiao": "Sul", "regiao_origem": "Nordeste"})
    assert (p.montador.regiao, p.montador.regiao_origem) == ("Sul", "Nordeste")


# ---------------------------------------------------------------- processamento, cores, marcadores do SUS
def item(grupo, alimento, codigo="x"):
    return {"grupo": grupo, "subtipo": "", "alimento": alimento, "codigo": codigo, "gramas": 100}


def test_processamento_pela_nova_da_tbca():
    from ratatouille_recommendation.qualitativo import _nova
    nova = _nova()
    natura = next(c for c, n in nova.items() if n == 1)
    ultra = next(c for c, n in nova.items() if n == 4)
    p = processamento([item("carboidrato", "Arroz, cozido", natura), item("fruta", "Banana", natura),
                       item("proteina", "Linguiça, frita", ultra)])
    assert p["in_natura_ou_minimamente"] == ["Arroz", "Banana"]
    assert p["ultraprocessados"] == ["Linguiça"]
    assert p["base_in_natura"]
    u = resumo_refeicao([item("carboidrato", "Arroz, cozido", natura), item("proteina", "Linguiça, frita", ultra),
                         item("fruta", "Banana", natura)], "cafe_da_manha")
    assert "Um alimento é ultraprocessado: Linguiça. O Guia Alimentar recomenda evitar ultraprocessados." \
        in u["mensagem"]


@pytest.mark.parametrize(("grupo", "alimento", "esperada"), [
    ("verduras", "Couve, manteiga, refogada", "verde"), ("legumes", "Cenoura, crua", "amarelo-alaranjado"),
    ("legumes", "Tomate, cru", "vermelho"), ("legumes", "Beterraba, cozida", "roxo"),
    ("verduras", "Couve-flor, cozida", "branco"), ("verduras", "Repolho, roxo, cru", "roxo"),
    ("legumes", "Pimentão, vermelho, cru", "vermelho"), ("fruta", "Goiaba, branca", "branco"),
    ("fruta", "Maçã, c/ casca", None), ("carboidrato", "Abóbora, cozida", None),
])
def test_cores_da_embrapa(grupo, alimento, esperada):
    assert cor(item(grupo, alimento)) == esperada


def test_cores_sem_repetir_e_em_ordem():
    itens = [item("legumes", "Tomate, cru"), item("verduras", "Alface, crua"), item("fruta", "Morango")]
    assert cores(itens) == ["verde", "vermelho"]
    u = resumo_refeicao(itens, "almoco")
    assert u["cores"] == ["verde", "vermelho"] and set(u["sobre_cores"]) == {"verde", "vermelho"}
    assert "As cores das frutas e hortaliças: verde e vermelho." in u["mensagem"]


def test_marcadores_do_sus_no_resumo_do_dia():
    r = resumo_dia({"Almoço": [item("leguminosa", "Feijão, carioca"), item("proteina", "Linguiça, calabresa"),
                               item("carboidrato", "Arroz, cozido")]})
    assert r["marcadores_saudaveis"] == ["feijão"]
    assert r["marcadores_nao_saudaveis"] == ["hambúrguer e/ou embutidos"]
    assert "faltou frutas frescas e verduras e/ou legumes" in r["mensagem"]
    assert "Teve hambúrguer e/ou embutidos, marcador de alimentação não saudável." in r["mensagem"]
