"""Pedidos do nutricionista: 3 ou 5 refeições, gordura entre 20% e 30%, prato montado em torno do carboidrato,
ferro e vitamina B12, variedade de proteína."""
from datetime import date

import numpy as np
import pytest

from ratatouille_recommendation import Planejador
from ratatouille_recommendation.dri import FAIXA_GORDURA, REPARTICOES, calcular_dri
from ratatouille_recommendation.montador import MontadorIngredientes

MULHER = {"sexo": "F", "idade": 30, "altura_cm": 163, "peso_kg": 62, "atividade": "pouco_ativo"}


@pytest.mark.parametrize("n, refeicoes", [
    (3, ["cafe_da_manha", "almoco", "jantar"]),
    (5, ["cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar"]),
])
def test_3_ou_5_refeicoes(n, refeicoes):
    assert abs(sum(REPARTICOES[n].values()) - 1) < 1e-9
    p = Planejador.da_entrada({"dados_dri": MULHER, "refeicoes_por_dia": n}, data=date(2026, 12, 1))
    assert p.refeicoes == refeicoes
    dia = p.dia()
    assert list(dia["refeicoes"]) == refeicoes
    assert all(len(r["opcoes"]) == 3 for r in dia["refeicoes"].values())


def test_padrao_sao_5_refeicoes_e_outro_numero_e_recusado():
    assert len(calcular_dri(**MULHER)["refeicoes"]) == 5
    with pytest.raises(ValueError):
        calcular_dri(**MULHER, refeicoes_por_dia=6)


def test_os_dois_lanches_trazem_alimentos_diferentes():
    p = Planejador(MULHER, data=date(2026, 12, 1))
    codigos = {}
    for r in ("lanche_da_manha", "lanche_da_tarde"):
        p.opcoes(r)
        codigos[r] = {i["codigo"] for it in p.mostradas[r].itens for i in it}
    assert codigos["lanche_da_manha"] != codigos["lanche_da_tarde"]


def test_gordura_entre_20_e_30_por_cento():
    d = calcular_dri(**MULHER)["dia"]
    assert FAIXA_GORDURA == (0.20, 0.30)
    assert d["gordura_g"]["max"] == round(0.30 * d["energia_kcal"] / 9, 1)
    m = MontadorIngredientes(regiao="Sudeste")
    metas = calcular_dri(**MULHER)["refeicoes"]["almoco"]
    df = m.combinacoes("almoco", metas, semente=3)
    frac = 9 * df.lipidios_g / df.energia_kcal
    assert frac.between(0.20 - 0.021, 0.30 + 0.021).all()


def test_prato_montado_em_torno_do_carboidrato(monkeypatch):
    """O carboidrato fica mais perto da meta do que ficaria só preservando as porções típicas; a proteína só
    precisa passar do mínimo."""
    import ratatouille_recommendation.montador as mod
    metas = calcular_dri(**MULHER)["refeicoes"]
    m = MontadorIngredientes(regiao="Nordeste")
    desvio = lambda df, r: (df.carboidrato_total_g / metas[r]["carboidrato_g"] - 1).abs().median()
    for refeicao in ("almoco", "jantar", "cafe_da_manha"):
        df = m.combinacoes(refeicao, metas[refeicao], semente=1)
        assert (df.proteina_g >= 0.98 * metas[refeicao]["proteina_g_min"] - 0.05).all()
        with monkeypatch.context() as mp:
            mp.setattr(mod, "PESO_PORCAO", 1e6)               # só as porções típicas importam
            so_porcoes = m.combinacoes(refeicao, metas[refeicao], semente=1)
        assert desvio(df, refeicao) < desvio(so_porcoes, refeicao), refeicao
        assert desvio(df, refeicao) < 0.15, refeicao


def test_metas_de_ferro_e_b12():
    assert calcular_dri(**MULHER)["dia"]["ferro_mg"] == 18
    assert calcular_dri(**{**MULHER, "idade": 55})["dia"]["ferro_mg"] == 8
    assert calcular_dri(**{**MULHER, "sexo": "M"})["dia"]["ferro_mg"] == 8
    assert calcular_dri(**MULHER, vegetariano=True)["dia"]["ferro_mg"] == pytest.approx(32.4)
    d = calcular_dri(**MULHER)
    assert d["dia"]["vit_b12_mcg"] == 2.4
    assert d["refeicoes"]["almoco"]["ferro_mg"] == pytest.approx(0.30 * 18)


def test_opcoes_mostram_ferro_e_b12():
    p = Planejador(MULHER, data=date(2026, 12, 1))
    op = p.opcoes("almoco")["opcoes"][0]
    assert op["totais"]["ferro_mg"] > 0 and "ferro" in op["percentual_da_meta"]
    assert "vit_b12" in op["percentual_da_meta"]


def test_vegano_tem_meta_de_ferro_maior_e_aviso_de_b12():
    p = Planejador(MULHER, restricoes=["vegano"], data=date(2026, 12, 1))
    assert p.metas["dia"]["ferro_mg"] == pytest.approx(32.4)
    assert any("B12" in a for a in p.metas["avisos"])
    assert not any("B12" in a for a in Planejador(MULHER).metas["avisos"])


def test_variedade_de_proteina_nas_opcoes_e_no_dia():
    """As 3 opções de cada refeição têm proteínas de tipos diferentes, e o jantar evita os tipos do almoço."""
    p = Planejador(MULHER, regiao="Sudeste", refeicoes_por_dia=3, data=date(2026, 12, 1))
    tipos = lambda r: [next(i["subtipo"] for i in it if i["grupo"] == "proteina") for it in p.mostradas[r].itens]
    p.opcoes("almoco")
    p.opcoes("jantar")
    assert len(set(tipos("almoco"))) == 3 and len(set(tipos("jantar"))) == 3
    # o jantar traz todos os tipos novos que puder (até 3), entre os que cabem nas metas
    comb = p.avaliador.avaliar(p._combinacoes["jantar"], "jantar", p.metas["refeicoes"]["jantar"])
    cabem = {next(i["subtipo"] for i in it if i["grupo"] == "proteina")
             for it in comb[comb.motivo_veto.isna()].itens}
    # embutido não conta: ele só entra quando não há outra opção (revisão dos cronogramas)
    novos_possiveis = cabem - set(tipos("almoco")) - {"embutido"}
    assert len(set(tipos("jantar")) - set(tipos("almoco"))) >= min(3, len(novos_possiveis))


def test_nenhum_tipo_de_proteina_some_pelo_bem_estar():
    """O corte do bem-estar é feito dentro de cada tipo de proteína."""
    from ratatouille_recommendation.avaliador import AvaliadorIngredientes
    metas = calcular_dri(**MULHER)["refeicoes"]["almoco"]
    df = MontadorIngredientes(regiao="Nordeste").combinacoes("almoco", metas)
    av = AvaliadorIngredientes()
    avaliadas = av.avaliar(df, "almoco", metas)
    aprovadas = avaliadas[avaliadas.motivo_veto.isna()]
    tipo = lambda t: {next(i["subtipo"] for i in it if i["grupo"] == "proteina") for it in t.itens}
    elegiveis = av.metade_de_cima_por_proteina(aprovadas)
    assert tipo(elegiveis) == tipo(aprovadas)
    assert len(elegiveis) < len(aprovadas)


# ---- contrato com o Guardião (packages/agents/docs/contrato-guardiao-planejador.md) ----

def test_aceita_18_anos_com_aviso_e_recusa_17():
    from ratatouille_recommendation.dri import ForaDoEscopo
    d = calcular_dri(**{**MULHER, "idade": 18})
    assert any("18 anos" in a for a in d["avisos"])
    with pytest.raises(ForaDoEscopo):
        calcular_dri(**{**MULHER, "idade": 17})


def test_pal_continuo_entra_exato_no_metodo_anjos():
    from ratatouille_recommendation.dri import tmb_anjos
    base = {k: v for k, v in MULHER.items() if k != "atividade"}
    d = calcular_dri(**base, pal=1.62)
    assert d["metodo"] == "anjos" and d["dia"]["naf"] == 1.62
    assert d["dia"]["energia_kcal"] == round(tmb_anjos("F", 30, 163, 62) * 1.62)
    assert calcular_dri(**base, pal=1.63)["dia"]["energia_kcal"] > d["dia"]["energia_kcal"]


def test_pal_com_eer_e_enquadrado_na_categoria_e_avisado():
    base = {k: v for k, v in MULHER.items() if k != "atividade"}
    d = calcular_dri(**base, pal=1.62, metodo="eer2023")
    assert d["entrada"]["atividade"] == "ativo"
    assert any("enquadrado" in a for a in d["avisos"])
    assert calcular_dri(**base, pal=1.45, metodo="eer2023")["entrada"]["atividade"] == "pouco_ativo"
    with pytest.raises(ValueError):
        calcular_dri(**base, pal=2.5)
    with pytest.raises(ValueError):
        calcular_dri(**base)


def test_entrada_no_formato_do_guardiao():
    entrada = {
        "dados_dri": {"sexo": "F", "idade": 18, "altura_cm": 163, "peso_kg": 62, "pal": 1.62},
        "regiao": "Nordeste",
        "refeicoes": ["cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar"],
    }
    p = Planejador.da_entrada(entrada, data=date(2026, 12, 1))
    assert p.refeicoes == ["cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar"]
    assert p.metas["metodo"] == "anjos"
    tres = Planejador.da_entrada({**entrada, "refeicoes": ["jantar", "almoco", "cafe_da_manha"]})
    assert tres.refeicoes == ["cafe_da_manha", "almoco", "jantar"]


@pytest.mark.parametrize("refeicoes", [
    ["cafe_da_manha", "almoco", "lanche_da_tarde", "jantar"],
    ["cafe_da_manha", "almoco", "jantar", "ceia"],
    ["cafe_da_manha", "almoco", "almoco", "jantar"],
])
def test_combinacao_de_refeicoes_fora_do_plano_e_recusada(refeicoes):
    from ratatouille_recommendation.restricoes import EntradaInvalida
    with pytest.raises((EntradaInvalida, ValueError)):
        Planejador.da_entrada({"dados_dri": MULHER, "refeicoes": refeicoes})


def test_atividade_sedentario_do_guardiao():
    assert calcular_dri(**{**MULHER, "atividade": "sedentario"})["entrada"]["atividade"] == "inativo"
