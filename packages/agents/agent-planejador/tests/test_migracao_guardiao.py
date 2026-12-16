from datetime import date

import pytest

from ratatouille_agents.agents.planejador import Planejador
from test_planejador_executor import PERFIL, despensa_controlada


def planejador(**entrada):
    return Planejador.da_entrada(
        {"dados_dri": PERFIL, **entrada}, despensa=despensa_controlada(),
        data=date(2026, 12, 9), chave_pessoa="migracao", variar=False,
    )


def test_exclusao_guardiao_vale_na_geracao_e_na_avaliacao():
    livre = planejador()
    assert livre.opcoes("almoco")["opcoes"]
    protegido = planejador(ingredientes_excluidos=[{
        "identificador": "arroz", "motivo": "restrição revisada", "fonte": "ficha.md",
    }])
    resultado = protegido.opcoes("almoco")
    assert resultado["sem_opcoes_seguras"] is True
    assert resultado["opcoes"] == []
    combinacoes = livre.estado_execucao.combinacoes["almoco"]
    avaliadas = protegido.avaliador.avaliar(combinacoes, "almoco", protegido.metas["refeicoes"]["almoco"])
    assert avaliadas.motivo_veto.str.contains("arroz").all()


@pytest.mark.parametrize("criterio,item,vetado", [
    ("frituras", {"descricao": "Batata frita", "nova": 3}, True),
    ("frituras", {"descricao": "Batata cozida", "nova": 1}, False),
    ("ultraprocessados", {"descricao": "Pão de forma", "nova": 4}, True),
    ("ultraprocessados", {"descricao": "Arroz", "nova": float("nan")}, False),
    ("embutidos", {"descricao": "Linguiça grelhada", "nova": 4}, True),
    ("embutidos", {"descricao": "Frango grelhado", "nova": 1}, False),
])
def test_criterios_da_ficha_sao_executaveis(criterio, item, vetado):
    protegido = planejador(criterios_excluidos=[{"criterio": criterio, "motivo": "ficha revisada"}])
    motivo = protegido.avaliador._veto_item({**item, "id_base": ""})
    assert bool(motivo) is vetado
    if vetado:
        assert motivo == f"orientação de saúde (ficha revisada): sem {criterio}"


@pytest.mark.parametrize("restricao,nome", [
    ("sem_ovo", "Ovo cozido"), ("alergia_ovo", "Maionese"),
    ("alergia_gergelim", "Tahine"), ("alergia_trigo", "Trigo"),
    ("alergia_centeio", "Centeio"), ("alergia_cevada", "Malte"),
    ("alergia_aveia", "Aveia"), ("alergia_castanhas", "Pinoli"),
])
def test_ids_adicionais_preservam_o_veto(restricao, nome):
    protegido = planejador(restricoes=[restricao])
    assert protegido.avaliador._veto_item({"descricao": nome, "alergeno_ovos": 0})


def test_faixas_revisadas_intersectam_e_limitam_metas():
    protegido = planejador(faixas_macro=[
        {"carboidrato_pct": [45, 55], "gordura_pct": [20, 35], "revisado_por": "equipe"},
        {"carboidrato_pct": [50, 65], "gordura_pct": [25, 35], "revisado_por": "equipe"},
    ])
    metas = protegido.metas_macro()
    assert metas["origem"] == "guardiao"
    assert metas["faixas_pct"] == {"carboidrato": [50, 55], "gordura": [25, 35], "proteina": [10, 35]}
    assert metas["metas_pct"]["carboidrato"] == pytest.approx(55, abs=0.05)
    assert len(metas["fichas"]) == 2
    assert protegido.metas["refeicoes"]["almoco"]["faixas_do_guardiao"] is True


def test_faixa_obrigatoria_nao_e_relaxada_na_falta_de_candidatos():
    protegido = planejador(faixas_macro=[{
        "carboidrato_pct": [45, 46], "gordura_pct": [34, 35], "revisado_por": "equipe",
    }])
    resultado = protegido.opcoes("almoco")
    assert resultado["sem_opcoes_seguras"] is True
    assert resultado["opcoes"] == []
    assert "faixas" in resultado["motivo"]


def test_evitar_invalida_opcoes_e_confirmacao_anteriores():
    from ratatouille_agents.agents.planejador import ExecutorPlanejador
    from ratatouille_agents.agents.planejador.dialogo.confirmacoes import Confirmacoes

    agente = planejador()
    agente.opcoes("almoco")
    executor = ExecutorPlanejador(agente)
    confirmacoes = Confirmacoes()
    proposta = confirmacoes.propor(executor, "escolher", {"refeicao": "almoco", "posicao": 0})
    agente.evitar_alimento("arroz")
    assert agente.preferencias()["evitar"] == [{
        "termo": "arroz", "origem": "conversa", "motivo": "pedido na conversa",
    }]
    with pytest.raises(ValueError, match="nenhuma opção"):
        agente.escolher("almoco", 0)
    with pytest.raises(ValueError, match="mudaram"):
        confirmacoes.consumir(proposta.id, executor)
    assert agente.opcoes("almoco")["sem_opcoes_seguras"] is True


def test_preferir_menos_penaliza_sem_permitir_veto_ou_descartar_aprendizado():
    agente = planejador()
    antes = agente.opcoes("almoco", "fixa")
    for _ in range(5):
        pedido = agente.preferir_menos("Arroz")["pedido"]
    assert pedido == {"termo": "arroz", "nivel": 3}
    depois = agente.opcoes("almoco", "fixa")
    assert depois["opcoes"]
    assert max(opcao["nota"] for opcao in depois["opcoes"]) <= max(opcao["nota"] for opcao in antes["opcoes"]) - 1.19
    assert agente.avaliador._veto_item({"descricao": "Arroz", "id_base": ""}) is None
    agente.evitar_alimento("arroz")
    assert agente.preferir_menos("arroz")["pedido"]["ja_evitado"] is True
    assert agente.preferencias()["ver_menos"] == []


def test_preferencias_persistem_e_guardiao_nao_e_rebaixado():
    import json
    from ratatouille_agents.agents.planejador.sessao import exportar_planejador, restaurar_planejador, assinatura_opcoes

    entrada = {"dados_dri": PERFIL, "ingredientes_excluidos": [{"identificador": "limão", "motivo": "ficha"}]}
    agente = planejador(ingredientes_excluidos=entrada["ingredientes_excluidos"])
    agente.evitar_alimento("limão")
    agente.evitar_alimento("laranja")
    agente.preferir_menos("arroz")
    agente.opcoes("almoco")
    agente.escolher("almoco", 0)
    estado = agente.estado()
    assert estado["_preferencias"] == {"evitar": ["laranja"], "ver_menos": {"arroz": 1}}
    snapshot = json.loads(json.dumps(exportar_planejador(agente), allow_nan=False))
    restaurado = restaurar_planejador(entrada, snapshot, despensa=despensa_controlada(), chave_pessoa="migracao")
    assert restaurado.preferencias() == agente.preferencias()
    assert restaurado.estado() == agente.estado()
    assert assinatura_opcoes(restaurado) == assinatura_opcoes(agente)
    assert restaurado.revisao_preferencias == agente.revisao_preferencias
    assert restaurado.preferencias()["evitar"][0]["origem"] == "guardiao"


@pytest.mark.parametrize("ferramenta", ["evitar_alimento", "preferir_menos"])
def test_conversa_exige_confirmacao_para_mudar_preferencias(ferramenta):
    from ratatouille_agents.agents.planejador import ExecutorPlanejador
    from ratatouille_agents.agents.planejador.conversa import ConversaPlanejador
    from ratatouille_agents.agents.planejador.models.base import ChamadaFerramenta, RespostaModelo
    from test_conversa import ModeloRoteirizado

    agente = planejador()
    modelo = ModeloRoteirizado(RespostaModelo(chamadas=(
        ChamadaFerramenta("p1", ferramenta, '{"termo":"arroz"}'),
    )), RespostaModelo(texto="Consulte o resultado canônico."))
    executor = ExecutorPlanejador(agente)
    conversa = ConversaPlanejador(executor, modelo)
    proposta = conversa.responder("Quero mudar a frequência do arroz")
    assert len(proposta.acoes_pendentes) == 1
    assert executor.executar("preferencias") == {"evitar": [], "ver_menos": [], "criterios_excluidos": []}
    assert executor.executar("metas_macro")["origem"] == "padrao"
    resposta = conversa.confirmar(proposta.acoes_pendentes[0].id)
    assert resposta.dados[0].resultado["pedido"]["termo"] == "arroz"
    with pytest.raises(ValueError, match="pendente"):
        conversa.confirmar(proposta.acoes_pendentes[0].id)


def test_criterio_nova_desconhecida_nao_inventa_classificacao():
    import pandas as pd

    agente = planejador(criterios_excluidos=[{"criterio": "ultraprocessados"}])
    assert agente.avaliador._veto_item({"descricao": "Arroz", "id_base": "", "nova": pd.NA}) is None


@pytest.mark.parametrize("faixas", [
    [{"carboidrato_pct": [float("nan"), 55], "revisado_por": "equipe"}],
    [{"gordura_pct": [20, float("inf")], "revisado_por": "equipe"}],
    [{"carboidrato_pct": [True, 55], "revisado_por": "equipe"}],
    [{"carboidrato_pct": [60, 65], "gordura_pct": [30, 35], "revisado_por": "equipe"}],
    [{"carboidrato_pct": [45, 50], "revisado_por": "equipe"},
     {"carboidrato_pct": [50, 55], "revisado_por": "equipe"}],
])
def test_faixas_nao_finitas_ou_incompativeis_sao_recusadas(faixas):
    with pytest.raises(ValueError):
        planejador(faixas_macro=faixas)


def test_snapshot_nao_reaplica_opcao_de_outro_perfil():
    from ratatouille_agents.agents.planejador.sessao import exportar_planejador, restaurar_planejador

    agente = planejador()
    agente.opcoes("almoco")
    snapshot = exportar_planejador(agente)
    with pytest.raises(ValueError, match="Snapshot"):
        restaurar_planejador(
            {"dados_dri": PERFIL, "ingredientes_excluidos": [{"identificador": "arroz"}]},
            snapshot, despensa=despensa_controlada(), chave_pessoa="migracao",
        )


def test_snapshot_legado_preserva_aprendizado_e_exige_novas_opcoes():
    from ratatouille_agents.agents.planejador.sessao import exportar_planejador, restaurar_planejador

    agente = planejador()
    agente.opcoes("almoco")
    agente.escolher("almoco", 0)
    snapshot = exportar_planejador(agente)
    snapshot.pop("perfil")
    snapshot.pop("revisao_preferencias")
    restaurado = restaurar_planejador(
        {"dados_dri": PERFIL}, snapshot, despensa=despensa_controlada(), chave_pessoa="migracao",
    )
    assert restaurado.estado() == agente.estado()
    assert restaurado.data == agente.data
    assert not restaurado.mostradas
    assert any("invalidadas" in aviso for aviso in restaurado.avisos)
    assert restaurado.opcoes("almoco")["opcoes"]


def test_preferencia_sem_opcoes_tambem_invalida_confirmacao():
    from ratatouille_agents.agents.planejador import ExecutorPlanejador
    from ratatouille_agents.agents.planejador.dialogo.confirmacoes import Confirmacoes

    agente = planejador()
    executor = ExecutorPlanejador(agente)
    confirmacoes = Confirmacoes()
    proposta = confirmacoes.propor(executor, "novo_dia", {})
    agente.evitar_alimento("limão")
    with pytest.raises(ValueError, match="mudaram"):
        confirmacoes.consumir(proposta.id, executor)


def test_exclusao_vale_na_troca_direta_e_nos_substitutos():
    agente = Planejador.da_entrada(
        {"dados_dri": PERFIL, "ingredientes_excluidos": [{"identificador": "frango"}]},
        data=date(2026, 12, 9), chave_pessoa="migracao", variar=False,
    )
    assert agente.opcoes("almoco")["opcoes"]
    candidatos = agente.substitutos("almoco", 0, "proteina", n=5)["substitutos"]
    assert all("frango" not in candidato["nome"].lower() for candidato in candidatos)
    with pytest.raises(ValueError, match="frango"):
        agente.trocar("almoco", 0, "proteina", "C0230F")


def test_avaliacao_e_troca_vetam_faixa_obrigatoria_fora_do_limite():
    livre = planejador()
    livre.opcoes("almoco")
    combinacoes = livre.estado_execucao.combinacoes["almoco"].copy()
    combinacoes["carboidrato_total_g"] = 0.60 * combinacoes["energia_kcal"] / 4
    protegido = planejador(faixas_macro=[{"carboidrato_pct": [45, 55], "revisado_por": "equipe"}])
    metas = protegido.metas["refeicoes"]["almoco"]
    avaliadas = protegido.avaliador.avaliar(combinacoes, "almoco", metas)
    assert avaliadas["motivo_veto"].str.contains("carboidrato fora da faixa obrigatória").all()
    assert "carboidrato fora da faixa obrigatória" in protegido.montador.fora_das_restricoes(combinacoes.iloc[0], metas)


@pytest.mark.parametrize("ferramenta,argumentos", [
    ("evitar_alimento", {"termo": "limão"}), ("preferir_menos", {"termo": "arroz"}),
    ("preferencias", {}), ("metas_macro", {}),
])
def test_novas_ferramentas_usam_envelope_canonico(ferramenta, argumentos):
    from ratatouille_agents.agents.planejador import ClientePlanejador, ExecutorPlanejador
    from ratatouille_agents.agents.planejador.executor import validar_entrada_planejador

    validar_entrada_planejador({"dados_dri": PERFIL, "restricoes": ["sem_ovo"]})
    cliente = ClientePlanejador.do_executor(ExecutorPlanejador(planejador()))
    resultado = cliente.executar({"ferramenta": ferramenta, "argumentos": argumentos})
    assert resultado["ok"] is True
    assert resultado["ferramenta"] == ferramenta
    assert isinstance(resultado["dados"], dict)
    assert resultado["erro"] is None


def test_confirmacao_legada_e_cancelada_sem_perder_historico_ou_reaplicar_veto():
    from ratatouille_agents.agents.planejador import ExecutorPlanejador
    from ratatouille_agents.agents.planejador.conversa import ConversaPlanejador
    from ratatouille_agents.agents.planejador.models.base import ChamadaFerramenta, RespostaModelo
    from ratatouille_agents.agents.planejador.sessao import exportar_planejador, restaurar_planejador
    from test_conversa import ModeloRoteirizado

    agente = planejador()
    agente.opcoes("almoco")
    conversa = ConversaPlanejador(ExecutorPlanejador(agente), ModeloRoteirizado(RespostaModelo(chamadas=(
        ChamadaFerramenta("c1", "escolher", '{"refeicao":"almoco","posicao":0}'),
    ))))
    proposta = conversa.responder("Escolhi a primeira")
    snapshot = exportar_planejador(agente)
    snapshot.pop("perfil")
    snapshot.pop("revisao_preferencias")
    historico = conversa.exportar_estado()
    historico["confirmacoes"]["assinatura"] = "assinatura_da_versao_anterior"
    restaurado = restaurar_planejador(
        {"dados_dri": PERFIL, "ingredientes_excluidos": [{"identificador": "arroz"}]},
        snapshot, despensa=despensa_controlada(), chave_pessoa="migracao",
    )
    continuacao = ConversaPlanejador(ExecutorPlanejador(restaurado), ModeloRoteirizado())
    continuacao.restaurar_estado(historico)
    assert continuacao.exportar_estado()["historico"] == historico["historico"]
    assert continuacao.exportar_estado()["confirmacoes"] is None
    assert any("confirmação" in aviso and "invalidada" in aviso for aviso in restaurado.avisos)
    with pytest.raises(ValueError, match="pendente"):
        continuacao.confirmar(proposta.acoes_pendentes[0].id)
    assert restaurado.opcoes("almoco")["sem_opcoes_seguras"] is True
