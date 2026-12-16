"""Testes unitários isolados para classificador_alimentos e ajustador_porcoes."""
import numpy as np

from ratatouille_agents.agents.planejador.tools.geracao_cardapio.ajustador_porcoes import (
    calcular_intervalo_carboidrato,
    verificar_faixas_nutricionais,
)
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.classificador_alimentos import (
    classificar_subtipo,
    normalizar_texto,
    serve_no_prato,
)


def test_classificador_alimentos_normalizacao_e_subtipo():
    assert normalizar_texto("Feijão Carioca, Cozido") == "feijao carioca, cozido"
    assert classificar_subtipo("proteina", "Ovo, galinha, inteiro, cozido") == "ovo"
    assert classificar_subtipo("proteina", "Carne, frango, peito, grelhado") == "aves"
    assert classificar_subtipo("fruta", "Banana, prata, crua") == "banana"
    assert serve_no_prato("Banana, prata, crua")
    assert not serve_no_prato("Suco de laranja")


def test_ajustador_porcoes_intervalo_e_verificacao():
    grupos = ["proteina", "carboidrato"]
    porcoes_g = np.array([[100.0, 150.0]])
    nutrientes_por_100g = {
        "energia_kcal": np.array([[160.0, 130.0]]) / 100.0,
        "proteina_g": np.array([[30.0, 2.5]]) / 100.0,
        "carboidrato_total_g": np.array([[0.0, 28.0]]) / 100.0,
        "lipidios_g": np.array([[3.5, 0.3]]) / 100.0,
        "sodio_mg": np.array([[60.0, 2.0]]) / 100.0,
    }
    metas = {
        "energia_kcal": 400.0,
        "proteina_g": 20.0,
        "proteina_g_min": 15.0,
        "sodio_mg_max": 600.0,
    }
    limite_inf, limite_sup, alvo = calcular_intervalo_carboidrato(
        grupos, porcoes_g, nutrientes_por_100g, metas, aplicar_faixas_macros=False
    )
    assert limite_inf[0] <= limite_sup[0]
    assert np.isfinite(alvo[0])

    totais_ok = {
        "energia_kcal": np.array([400.0]),
        "proteina_g": np.array([25.0]),
        "carboidrato_total_g": np.array([50.0]),
        "lipidios_g": np.array([11.0]),
        "sodio_mg": np.array([300.0]),
    }
    assert verificar_faixas_nutricionais(totais_ok, None, metas, aplicar_faixas_macros=True)[0]
