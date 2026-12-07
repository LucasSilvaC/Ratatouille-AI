"""Comportamentos portados das recomendações nutricionais, pelos contratos públicos."""
from datetime import date

import pandas as pd
import pytest

from ratatouille_agents.agents.planejador import Planejador
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.metas_dri import calcular_dri

MULHER = {"sexo": "F", "idade": 30, "altura_cm": 163, "peso_kg": 62, "atividade": "pouco_ativo"}


def test_perfil_aceita_tres_ou_cinco_refeicoes_com_lista_prioritaria():
    despensa = pd.DataFrame(columns=["regiao", "camada", "rank", "grupo", "descricao"])
    assert list(calcular_dri(**MULHER)["refeicoes"]) == [
        "cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar",
    ]
    entrada = {
        "dados_dri": MULHER, "refeicoes_por_dia": 5,
        "refeicoes": ["jantar", "almoco", "cafe_da_manha"],
    }
    agente = Planejador.da_entrada(entrada, despensa=despensa)
    assert agente.refeicoes == ["cafe_da_manha", "almoco", "jantar"]
    assert agente.metas["refeicoes"]["almoco"]["fracao"] == 0.40
    with pytest.raises(ValueError):
        calcular_dri(**MULHER, refeicoes_por_dia=6)
    with pytest.raises(ValueError):
        Planejador.da_entrada({**entrada, "refeicoes": ["almoco", "almoco", "jantar"]}, despensa=despensa)


def test_metas_nutricionais_incluem_ferro_b12_e_faixa_de_gordura():
    metas = calcular_dri(**MULHER)
    dia = metas["dia"]
    assert dia["ferro_mg"] == 18
    assert dia["vit_b12_mcg"] == 2.4
    assert dia["gordura_g"]["max"] == round(0.30 * dia["energia_kcal"] / 9, 1)
    assert dia["carboidrato_g"]["meta"] == round(0.60 * dia["energia_kcal"] / 4, 1)
    assert metas["refeicoes"]["almoco"]["ferro_mg"] == 5.4
    assert calcular_dri(**{**MULHER, "idade": 51})["dia"]["ferro_mg"] == 8
    assert calcular_dri(**{**MULHER, "sexo": "M"})["dia"]["ferro_mg"] == 8
    despensa = pd.DataFrame(columns=["regiao", "camada", "rank", "grupo", "descricao"])
    vegano = Planejador(MULHER, restricoes=["vegano"], despensa=despensa)
    assert vegano.metas["dia"]["ferro_mg"] == pytest.approx(32.4)
    assert any("B12" in aviso for aviso in vegano.metas["avisos"])


def test_porcoes_atingem_carboidrato_sem_excesso_de_gordura():
    from ratatouille_agents.agents.planejador.tools.geracao_cardapio.montador_combinacoes import MontadorIngredientes

    metas = calcular_dri(**MULHER)["refeicoes"]["almoco"]
    pratos = MontadorIngredientes(regiao="Nordeste").combinacoes("almoco", metas, semente=1)
    assert not pratos.empty
    assert (9 * pratos.lipidios_g / pratos.energia_kcal).between(0.179, 0.321).all()
    assert (pratos.carboidrato_total_g / metas["carboidrato_g"] - 1).abs().median() < 0.15
    assert (pratos.energia_kcal / metas["energia_kcal"] - 1).abs().max() <= 0.051


def test_amostragem_respeita_papel_do_grupo_refeicao_e_tipos_de_proteina():
    import numpy as np
    from ratatouille_agents.agents.planejador.tools.geracao_cardapio.montador_combinacoes import MontadorIngredientes

    montador = MontadorIngredientes(regiao="Sudeste")
    proteinas = montador.itens("almoco", "proteina")
    assert proteinas.subtipo.iloc[:5].is_unique
    for refeicao in ("cafe_da_manha", "lanche_da_manha", "lanche_da_tarde"):
        for semente in range(3):
            itens = montador.itens(refeicao, "carboidrato", rng=np.random.default_rng(semente))
            assert not set(itens.subtipo) & {"arroz", "massa"}
            assert not itens.descricao.str.contains("pipoca|farinha|farelo", case=False).any()


def test_opcoes_expoem_micronutrientes_e_percentuais():
    agente = Planejador(MULHER, data=date(2026, 12, 1))
    resultado = agente.opcoes("almoco")
    assert resultado["opcoes"]
    opcao = resultado["opcoes"][0]
    assert opcao["totais"]["ferro_mg"] > 0
    assert opcao["totais"]["vit_b12_mcg"] >= 0
    assert {"ferro", "vit_b12", "carboidrato"} <= set(opcao["percentual_da_meta"])


def test_bem_estar_premia_carboidrato_micros_e_proteina_apenas_ate_minimo():
    import numpy as np
    from ratatouille_agents.agents.planejador.tools.regras_nutricionais.pontuador_nutricional import CalculadoraBemEstar

    notas = CalculadoraBemEstar().calcular_pontuacao_lote(
        energias_kcal=np.array([600.0] * 4), proteinas_g=np.array([15.0, 30.0, 15.0, 15.0]),
        fibras_g=np.array([8.0] * 4), sodios_mg=np.array([300.0] * 4), lipidios_g=np.array([16.0] * 4),
        nutriscores=[["A"]] * 4, classificacoes_nova=[[1]] * 4,
        itens_por_combinacao=[[{"alimento": "Arroz cozido"}]] * 4,
        carboidratos_g=np.array([90.0, 90.0, 45.0, 90.0]),
        micronutrientes={"ferro_mg": np.array([5.0, 5.0, 5.0, 0.0]),
                        "vit_b12_mcg": np.array([0.7, 0.7, 0.7, 0.0])},
        metas={"energia_kcal": 600.0, "proteina_g": 22.5, "proteina_g_min": 15.0,
               "carboidrato_g": 90.0, "fibra_g": 8.0, "sodio_mg_max": 690.0,
               "ferro_mg": 5.0, "vit_b12_mcg": 0.7},
    )
    assert notas[0] == notas[1] == 1.0
    assert notas[2] == pytest.approx(0.925)
    assert notas[3] == pytest.approx(0.85)


def test_selecao_prioriza_proteinas_ainda_nao_exibidas_no_dia():
    from ratatouille_agents.agents.planejador.tools.geracao_cardapio.seletor_variedade import selecionar_opcoes_variadas

    selecionadas = selecionar_opcoes_variadas(
        indices_ordenados=[0, 1, 2, 3],
        codigos_por_combinacao=[frozenset({f"P{i}", f"C{i}"}) for i in range(4)],
        subtipos_proteina=["boi", "aves", "peixe", "ovo"],
        codigos_carboidrato=["C0", "C1", "C2", "C3"], flags_novidade=[False] * 4,
        proteinas_do_dia={"boi"},
    )
    assert selecionadas == [1, 2, 3]


def test_bem_estar_preserva_tipos_de_proteina_no_corte_de_elegiveis():
    from ratatouille_agents.agents.planejador.tools.geracao_cardapio.avaliador_opcoes import AvaliadorIngredientes

    aprovadas = pd.DataFrame({
        "itens": [[{"grupo": "proteina", "subtipo": tipo}] for tipo in ("boi", "boi", "aves", "aves")],
        "bem_estar": [0.9, 0.8, 0.5, 0.4],
    })
    elegiveis = AvaliadorIngredientes.metade_de_cima_por_proteina(aprovadas)
    assert list(elegiveis.index) == [0, 2]


def test_metas_da_entrada_consideram_programacao_e_restricao_vegana():
    from ratatouille_agents.agents.planejador.agent import metas_da_entrada

    entrada = {"dados_dri": MULHER, "refeicoes_por_dia": 3, "restricoes": ["vegano"]}
    metas = metas_da_entrada(entrada)
    assert len(metas["refeicoes"]) == 3
    assert metas["dia"]["ferro_mg"] == pytest.approx(32.4)
    assert any("B12" in aviso for aviso in metas["avisos"])


@pytest.mark.parametrize("quantidade", [3, 5])
def test_programacao_completa_gera_opcoes_e_restaura_a_sessao(quantidade):
    from ratatouille_agents.agents.planejador.sessao import exportar_planejador, restaurar_planejador
    from ratatouille_agents.agents.planejador.tools.geracao_cardapio.despensa import ARQ_DESPENSA

    entrada = {"dados_dri": MULHER, "refeicoes_por_dia": quantidade}
    despensa = pd.read_csv(ARQ_DESPENSA).fillna({"id_base": "", "nutriscore": ""})
    agente = Planejador.da_entrada(entrada, despensa=despensa, data=date(2026, 12, 1), chave_pessoa="teste")
    dia = agente.dia()
    assert len(dia["refeicoes"]) == quantidade
    assert all(len(refeicao["opcoes"]) == 3 for refeicao in dia["refeicoes"].values())
    restaurado = restaurar_planejador(
        entrada, exportar_planejador(agente), despensa=despensa, chave_pessoa="teste",
    )
    assert restaurado.refeicoes == agente.refeicoes
    restaurado.escolher("almoco", 0)
    assert "almoco" in restaurado.estado()


def test_os_dois_lanches_usam_sementes_e_alimentos_diferentes():
    agente = Planejador(MULHER, data=date(2026, 12, 1))
    codigos = []
    for refeicao in ("lanche_da_manha", "lanche_da_tarde"):
        resposta = agente.opcoes(refeicao)
        assert resposta["opcoes"]
        codigos.append({item["codigo"] for opcao in resposta["opcoes"] for item in opcao["itens"]})
    assert codigos[0] != codigos[1]


def test_contrato_json_aceita_lista_completa_e_recusa_programacao_invalida():
    from jsonschema import ValidationError
    from ratatouille_agents.agents.planejador.executor import validar_entrada_planejador

    validar_entrada_planejador({"dados_dri": MULHER, "refeicoes": ["jantar", "cafe_da_manha", "almoco"]})
    for refeicoes in ([], ["almoco", "almoco", "jantar"], ["cafe_da_manha", "almoco", "jantar", "ceia"]):
        with pytest.raises(ValidationError):
            validar_entrada_planejador({"dados_dri": MULHER, "refeicoes": refeicoes})


def test_recalculo_aceita_micro_ausente_mas_exige_nutrientes_basicos():
    from ratatouille_agents.agents.planejador.tools.geracao_cardapio.montador_combinacoes import MontadorIngredientes

    tabela = pd.DataFrame([{
        "codigo": "TEST01", "energia_kcal": 100.0, "proteina_g": 10.0,
        "carboidrato_total_g": 10.0, "lipidios_g": 2.0, "fibra_g": 2.0, "sodio_mg": 5.0,
        "nova": 1, "nutriscore": "A",
    }]).set_index("codigo")
    itens = [{"codigo": "TEST01", "gramas": 100.0}]
    metas = {"energia_kcal": 100.0}
    linha = MontadorIngredientes.montar_linha(itens, tabela, metas)
    assert linha.iloc[0].ferro_mg == 0.0
    assert linha.iloc[0].vit_b12_mcg == 0.0
    with pytest.raises(KeyError):
        MontadorIngredientes.montar_linha(itens, tabela.drop(columns="energia_kcal"), metas)
