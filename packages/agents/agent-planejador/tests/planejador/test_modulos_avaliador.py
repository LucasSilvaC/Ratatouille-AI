"""Testes unitários isolados para seguranca, bem_estar, bandit e seletor."""
import numpy as np
import pandas as pd
import pytest

from ratatouille_agents.agents.planejador.tools.geracao_cardapio.seletor_variedade import selecionar_opcoes_variadas
from ratatouille_agents.agents.planejador.tools.personalizacao_ml.preferencias_linucb import BanditLinUCB, nomes_caracteristicas_refeicao
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.pontuador_nutricional import CalculadoraBemEstar
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.validador_seguranca import GuardiaoRestricoes, eh_frito


def test_eh_frito_ignora_acentos_e_maiusculas():
    assert eh_frito("Batata frita")
    assert eh_frito("BIFE FRITO")
    assert not eh_frito("Frango grelhado")


def test_guardiao_verifica_combinacao_por_sodio_e_mistura():
    guardiao = GuardiaoRestricoes(nao_misturar=[["ave", "laticinio"]])
    vetos = {"C1": None, "C2": None}
    tipos = {"C1": {"ave"}, "C2": {"laticinio"}}

    motivo_mistura = guardiao.verificar_combinacao(
        codigos_alimentos=["C1", "C2"],
        sodio_mg=300.0,
        limite_sodio_mg=600.0,
        vetos_por_codigo=vetos,
        tipos_por_codigo=tipos,
    )
    assert motivo_mistura == "não misturar: ave e laticinio"

    motivo_sodio = guardiao.verificar_combinacao(
        codigos_alimentos=["C1"],
        sodio_mg=900.0,
        limite_sodio_mg=600.0,
        vetos_por_codigo={"C1": None},
        tipos_por_codigo={"C1": {"ave"}},
    )
    assert "sódio acima de" in motivo_sodio


def test_calculadora_bem_estar_protege_contra_divisao_por_zero():
    calc = CalculadoraBemEstar()
    notas = calc.calcular_pontuacao_lote(
        energias_kcal=np.array([500.0]),
        proteinas_g=np.array([30.0]),
        fibras_g=np.array([8.0]),
        sodios_mg=np.array([0.0]),
        lipidios_g=np.array([0.0]),
        nutriscores=[["A"]],
        classificacoes_nova=[[1]],
        itens_por_combinacao=[[{"alimento": "Arroz cozido"}]],
        metas={
            "energia_kcal": 0.0,
            "proteina_g": 0.0,
            "fibra_g": 0.0,
            "sodio_mg_max": 0.0,
            "gordura_g_max": 0.0,
        },
    )
    assert np.isfinite(notas).all()
    assert 0.0 <= notas[0] <= 1.0


def test_bandit_valida_indice_e_shape_ao_carregar():
    bandit = BanditLinUCB()
    dim = len(nomes_caracteristicas_refeicao("almoco"))
    vetores = [np.zeros(dim), np.ones(dim)]

    with pytest.raises(ValueError):
        bandit.registrar_escolha("almoco", vetores, 2)
    with pytest.raises(ValueError):
        bandit.registrar_escolha("almoco", vetores, -1)

    bandit.carregar_estado({
        "almoco": {"A": [[1.0]], "b": [0.0]},
        "refeicao_inexistente": {"A": [[1.0]], "b": [0.0]},
    })
    assert "almoco" not in bandit.modelos
    assert "refeicao_inexistente" not in bandit.modelos


def test_seletor_garante_diversidade_e_novidade():
    indices_ordenados = [0, 1, 2, 3]
    codigos = [
        frozenset({"A", "B"}),
        frozenset({"A", "B"}),  # repetida
        frozenset({"C", "D"}),
        frozenset({"E", "F"}),
    ]
    subtipos_proteina = ["aves", "aves", "boi", "peixe"]
    codigos_carboidrato = ["R1", "R1", "R2", "R3"]
    flags_novidade = [False, False, False, True]

    selecionados = selecionar_opcoes_variadas(
        indices_ordenados=indices_ordenados,
        codigos_por_combinacao=codigos,
        subtipos_proteina=subtipos_proteina,
        codigos_carboidrato=codigos_carboidrato,
        flags_novidade=flags_novidade,
        quantidade=3,
        garantir_novidade=True,
    )
    assert selecionados == [0, 2, 3]


def test_dri_rejeita_reparticao_invalida():
    from ratatouille_agents.agents.planejador.tools.regras_nutricionais.metas_dri import calcular_dri

    perfil = dict(sexo="F", idade=30, altura_cm=163, peso_kg=62, atividade="pouco_ativo")
    with pytest.raises(ValueError):
        calcular_dri(**perfil, reparticao={"almoco": 0.5})
    with pytest.raises(ValueError):
        calcular_dri(**perfil, reparticao={"almoco": 1.0, "jantar": 0.0})
