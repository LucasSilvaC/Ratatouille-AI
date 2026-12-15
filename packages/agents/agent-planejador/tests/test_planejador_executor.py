from datetime import date

import pandas as pd
import pytest
from jsonschema import ValidationError

from ratatouille_agents.agents.planejador import ExecutorPlanejador, Planejador


PERFIL = {"sexo": "F", "idade": 30, "altura_cm": 163, "peso_kg": 62, "atividade": "pouco_ativo"}


def test_executor_calcula_metas_sem_llm_e_sem_catalogo_local():
    despensa = pd.DataFrame(columns=["regiao", "camada", "rank", "grupo", "descricao"])
    agente = Planejador.da_entrada({"dados_dri": PERFIL}, despensa=despensa, data=date(2026, 12, 3))
    metas = ExecutorPlanejador(agente).executar("metas")
    assert metas["dia"]["energia_kcal"] > 0
    assert set(metas["refeicoes"]) == {"cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar"}


def test_executor_rejeita_ferramentas_e_argumentos_fora_do_contrato():
    despensa = pd.DataFrame(columns=["regiao", "camada", "rank", "grupo", "descricao"])
    executor = ExecutorPlanejador(Planejador(PERFIL, despensa=despensa))
    with pytest.raises(ValueError, match="desconhecida"):
        executor.executar("__init__")
    with pytest.raises(ValidationError):
        executor.executar("metas", {"restricoes": []})
    with pytest.raises(ValidationError):
        executor.executar("opcoes", {"refeicao": "almoco", "politica": "ignorar_restricoes"})
    with pytest.raises(ValidationError):
        executor.executar("escolher", {"refeicao": "almoco", "posicao": -1})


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


def test_opcoes_escolha_memoria_e_novo_dia_preservam_regras():
    import json
    agente = Planejador(
        PERFIL, restricoes=["sem_lactose"], despensa=despensa_controlada(),
        variar=False, data=date(2026, 12, 3),
    )
    executor = ExecutorPlanejador(agente)
    resposta = executor.executar("opcoes", {"refeicao": "almoco", "politica": "fixa"})
    assert resposta["opcoes"]
    for opcao in resposta["opcoes"]:
        assert opcao["totais"]["sodio_mg"] <= resposta["metas"]["sodio_mg_max"]
        assert all("leite" not in item["alimento"].lower() for item in opcao["itens"])
    executor.executar("escolher", {"refeicao": "almoco", "posicao": 0})
    estado = json.loads(json.dumps(executor.executar("estado")))
    assert "almoco" in estado
    executor.executar("novo_dia", {"data": "2026-12-04"})
    assert agente.data == date(2026, 12, 4)
    assert executor.executar("estado") == estado
    with pytest.raises(ValueError, match="gere"):
        executor.executar("escolher", {"refeicao": "almoco", "posicao": 0})
    restaurado = Planejador(PERFIL, despensa=despensa_controlada(), estado_bandit=estado)
    assert restaurado.estado() == estado


def test_schemas_sao_validos_e_catalogo_nao_altera_contratos_internos():
    from jsonschema import Draft202012Validator
    from ratatouille_agents.agents.planejador.tools.catalogo import listar_ferramentas
    ferramentas = listar_ferramentas()
    assert {item["name"] for item in ferramentas} == {
        "metas", "dia", "opcoes", "escolher", "substitutos", "trocar", "estado", "explicar", "novo_dia",
        "evitar_alimento", "preferir_menos", "preferencias", "metas_macro",
    }
    for ferramenta in ferramentas:
        Draft202012Validator.check_schema(ferramenta["parameters"])
    ferramentas[0]["parameters"]["additionalProperties"] = True
    assert listar_ferramentas()[0]["parameters"]["additionalProperties"] is False


def test_substitutos_usam_despensa_fornecida_sem_arquivo_global():
    agente = Planejador(PERFIL, despensa=despensa_controlada(), variar=False)
    executor = ExecutorPlanejador(agente)
    executor.executar("opcoes", {"refeicao": "almoco", "politica": "fixa"})
    resultado = executor.executar("substitutos", {
        "refeicao": "almoco", "posicao": 0, "grupo": "proteina", "n": 1,
    })
    assert resultado["original"]["grupo"] == "proteina"
    assert len(resultado["substitutos"]) <= 1
    assert resultado["barrados_pela_trava"] >= 0
