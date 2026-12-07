import pandas as pd
import pytest

from ratatouille_agents.agents.planejador.tools.regras_nutricionais.validador_seguranca import (
    GuardiaoRestricoes,
)
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.restricoes_alimentares import (
    RESTRICAO,
)


@pytest.mark.parametrize(
    "restricao",
    ["alergia_amendoim", "alergia_ovo", "celiaco", "vegano", "alergia_leite"],
)
def test_informacao_ausente_nao_aprova_alimento(restricao):
    item = pd.Series({"descricao": "Preparação composta", "id_base": ""})

    assert (
        GuardiaoRestricoes([restricao]).verificar_item(item)
        == f"restrição: {restricao}"
    )


@pytest.mark.parametrize(
    "valor", [None, pd.NA, float("nan"), "0", "desconhecido", False, 0.5]
)
def test_informacao_invalida_nao_aprova_nem_interrompe_validacao(valor):
    item = pd.Series({"descricao": "Preparação composta", "alergeno_amendoim": valor})

    assert (
        GuardiaoRestricoes(["alergia_amendoim"]).verificar_item(item)
        == "restrição: alergia_amendoim"
    )


@pytest.mark.parametrize(
    "restricao,coluna,valor",
    [(nome, coluna, valor) for nome, (coluna, valor, _) in RESTRICAO.items() if coluna],
)
def test_restricoes_por_coluna_exigem_valor_exato(restricao, coluna, valor):
    guardiao = GuardiaoRestricoes([restricao])
    item = {"descricao": "Preparação composta", coluna: float(valor)}

    assert guardiao.verificar_item(item) is None
    item[coluna] = 1 - valor
    assert guardiao.verificar_item(item) == f"restrição: {restricao}"


def test_catalogo_sem_informacao_de_amendoim_nao_produz_opcoes():
    from ratatouille_agents.agents.planejador import ExecutorPlanejador, Planejador
    from test_planejador_executor import PERFIL, despensa_controlada

    despensa = despensa_controlada().drop(columns=["alergeno_amendoim"])
    agente = Planejador(PERFIL, restricoes=["alergia_amendoim"], despensa=despensa)

    resultado = ExecutorPlanejador(agente).executar("opcoes", {"refeicao": "almoco"})

    assert resultado["sem_opcoes_seguras"] is True
    assert resultado["opcoes"] == []
