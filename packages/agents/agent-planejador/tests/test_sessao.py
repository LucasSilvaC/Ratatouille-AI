from datetime import date
import json
import os
from pathlib import Path
import subprocess
import sys
import pandas as pd
import pytest

from ratatouille_agents.agents.planejador import ExecutorPlanejador, Planejador
from ratatouille_agents.agents.planejador.sessao import (
    exportar_planejador,
    restaurar_planejador,
    assinatura_opcoes,
)
from test_planejador_executor import PERFIL, despensa_controlada
from test_conversa import ModeloRoteirizado
from ratatouille_agents.agents.planejador.conversa import ConversaPlanejador
from ratatouille_agents.agents.planejador.models.base import ChamadaFerramenta, RespostaModelo


def test_escolha_preserva_as_opcoes_exibidas_apos_roundtrip_json():
    despensa = despensa_controlada()
    entrada = {"dados_dri": PERFIL}
    original = Planejador.da_entrada(
        entrada, despensa=despensa, data=date(2026, 12, 6), variar=False,
        chave_pessoa="pessoa-1",
    )
    original.opcoes("almoco")
    snapshot = json.loads(json.dumps(exportar_planejador(original), allow_nan=False))
    restaurado = restaurar_planejador(
        entrada, snapshot, despensa=despensa, chave_pessoa="pessoa-1"
    )
    ExecutorPlanejador(original).executar("escolher", {"refeicao": "almoco", "posicao": 1})
    ExecutorPlanejador(restaurado).executar("escolher", {"refeicao": "almoco", "posicao": 1})
    assert restaurado.estado() == original.estado()
    assert restaurado.data == date(2026, 12, 6)
    pd.testing.assert_frame_equal(restaurado.mostradas["almoco"], original.mostradas["almoco"])
    assert restaurado.opcoes("almoco") == original.opcoes("almoco")


def test_confirmacao_e_historico_continuam_apos_reconstruir_a_conversa():
    despensa = despensa_controlada()
    entrada = {"dados_dri": PERFIL}
    agente = Planejador.da_entrada(entrada, despensa=despensa, chave_pessoa="pessoa-1")
    agente.opcoes("almoco")
    modelo = ModeloRoteirizado(RespostaModelo(chamadas=(
        ChamadaFerramenta("c1", "escolher", '{"refeicao":"almoco","posicao":0}'),
    )))
    conversa = ConversaPlanejador(ExecutorPlanejador(agente), modelo, max_turnos=2)
    proposta = conversa.responder("Escolhi a primeira")
    estado_agente = json.loads(json.dumps(exportar_planejador(agente), allow_nan=False))
    estado_conversa = json.loads(json.dumps(conversa.exportar_estado(), allow_nan=False))
    restaurado = restaurar_planejador(
        entrada, estado_agente, despensa=despensa, chave_pessoa="pessoa-1"
    )
    modelo_novo = ModeloRoteirizado(RespostaModelo(texto="Continuamos."))
    continuacao = ConversaPlanejador(ExecutorPlanejador(restaurado), modelo_novo)
    continuacao.restaurar_estado(estado_conversa)
    resposta = continuacao.confirmar(proposta.acoes_pendentes[0].id)
    assert resposta.dados[0].resultado["registrado"] is True
    with pytest.raises(ValueError, match="pendente"):
        continuacao.confirmar(proposta.acoes_pendentes[0].id)
    assert continuacao.responder("Continue").texto == "Continuamos."
    # O limite de dois turnos sobrevive à reconstrução.
    assert len([m for m in modelo_novo.pedidos[0][0] if m["role"] == "user"]) == 2


def test_snapshot_rejeita_bandit_incompativel_em_vez_de_ignora_lo():
    despensa = despensa_controlada()
    entrada = {"dados_dri": PERFIL}
    agente = Planejador.da_entrada(entrada, despensa=despensa)
    estado = exportar_planejador(agente)
    estado["bandit"] = {"almoco": {"A": [[1]], "b": [0]}}
    with pytest.raises(ValueError, match="Snapshot"):
        restaurar_planejador(entrada, estado, despensa=despensa, chave_pessoa="pessoa-1")


def test_troca_e_novo_dia_continuam_apos_restaurar():
    despensa = despensa_controlada()
    entrada = {"dados_dri": PERFIL}
    agente = Planejador.da_entrada(
        entrada, despensa=despensa, variar=False, data=date(2026, 12, 6),
        chave_pessoa="pessoa-1",
    )
    agente.opcoes("almoco")
    snapshot = json.loads(json.dumps(exportar_planejador(agente), allow_nan=False))
    restaurado = restaurar_planejador(
        entrada, snapshot, despensa=despensa, chave_pessoa="pessoa-1"
    )
    pedido = {"refeicao": "almoco", "posicao": 0, "grupo": "proteina", "n": 5}
    substitutos = ExecutorPlanejador(restaurado).executar("substitutos", pedido)
    assert substitutos == ExecutorPlanejador(agente).executar("substitutos", pedido)
    assert substitutos["substitutos"]
    troca = {key: value for key, value in pedido.items() if key != "n"}
    troca["codigo_novo"] = substitutos["substitutos"][0]["codigo"]
    assert ExecutorPlanejador(restaurado).executar("trocar", troca) == ExecutorPlanejador(agente).executar("trocar", troca)
    restaurado.escolher("almoco", 0)
    aprendizado = restaurado.estado()
    snapshot = json.loads(json.dumps(exportar_planejador(restaurado), allow_nan=False))
    continuacao = restaurar_planejador(
        entrada, snapshot, despensa=despensa, chave_pessoa="pessoa-1"
    )
    ExecutorPlanejador(continuacao).executar("novo_dia")
    assert continuacao.data == date(2026, 12, 7)
    assert continuacao.estado() == aprendizado
    assert not continuacao.mostradas
    assert not continuacao.estado_execucao.combinacoes


@pytest.mark.parametrize("estado", [{}, {"versao": 2}, None, {"versao": True}])
def test_snapshot_invalido_retorna_erro_seguro(estado):
    with pytest.raises(ValueError, match="Snapshot do Planejador inválido"):
        restaurar_planejador(
            {"dados_dri": PERFIL}, estado,
            despensa=despensa_controlada(), chave_pessoa="pessoa-1",
        )


def test_snapshot_conversa_rejeita_versao_e_historico_sem_alterar_sessao():
    agente = Planejador(PERFIL, despensa=despensa_controlada())
    conversa = ConversaPlanejador(ExecutorPlanejador(agente), ModeloRoteirizado())
    original = conversa.exportar_estado()
    invalido = {**original, "versao": 2}
    with pytest.raises(ValueError, match="Snapshot da conversa inválido"):
        conversa.restaurar_estado(invalido)
    invalido = {**original, "historico": {**original["historico"], "turnos": [[{"role": "system", "content": "inválido"}]]}}
    with pytest.raises(ValueError, match="Snapshot da conversa inválido"):
        conversa.restaurar_estado(invalido)
    assert conversa.exportar_estado() == original


def test_assinatura_de_confirmacao_sobrevive_a_outro_processo_python():
    entrada = {"dados_dri": PERFIL}
    agente = Planejador.da_entrada(
        entrada, despensa=despensa_controlada(), chave_pessoa="pessoa-1"
    )
    agente.opcoes("almoco")
    programa = """
import json, sys
sys.path.insert(0, sys.argv[1])
from test_planejador_executor import despensa_controlada
from ratatouille_agents.agents.planejador.sessao import restaurar_planejador, assinatura_opcoes
payload = json.load(sys.stdin)
agente = restaurar_planejador(payload['entrada'], payload['estado'], despensa=despensa_controlada(), chave_pessoa='pessoa-1')
print(assinatura_opcoes(agente))
"""
    processo = subprocess.run(
        [sys.executable, "-c", programa, str(Path(__file__).parent)],
        input=json.dumps({"entrada": entrada, "estado": exportar_planejador(agente)}, allow_nan=False),
        text=True, encoding="utf-8", capture_output=True, timeout=30,
        env={**os.environ, "PYTHONHASHSEED": "237"},
    )
    assert processo.returncode == 0, processo.stderr
    assert processo.stdout.strip() == assinatura_opcoes(agente)


def test_politica_aleatoria_continua_a_sequencia_apos_restauracao():
    entrada = {"dados_dri": PERFIL}
    despensa = despensa_controlada()
    agente = Planejador.da_entrada(
        entrada, despensa=despensa, chave_pessoa="pessoa-1"
    )
    agente.opcoes("almoco", politica="aleatoria")
    snapshot = json.loads(json.dumps(exportar_planejador(agente), allow_nan=False))
    restaurado = restaurar_planejador(
        entrada, snapshot, despensa=despensa, chave_pessoa="pessoa-1"
    )
    for _ in range(3):
        assert restaurado.opcoes("almoco", politica="aleatoria") == agente.opcoes("almoco", politica="aleatoria")


def test_snapshot_persiste_opcoes_mas_reconstroi_cache_de_combinacoes():
    entrada = {"dados_dri": PERFIL}
    despensa = despensa_controlada()
    agente = Planejador.da_entrada(
        entrada, despensa=despensa, chave_pessoa="pessoa-1"
    )
    agente.dia()
    snapshot = exportar_planejador(agente)
    assert "combinacoes" not in snapshot
    assert all(tabela["atributos"] == {} for tabela in snapshot["mostradas"].values())
    restaurado = restaurar_planejador(
        entrada, json.loads(json.dumps(snapshot)), despensa=despensa, chave_pessoa="pessoa-1"
    )
    assert restaurado.dia() == agente.dia()
def test_snapshot_legado_sem_programacao_restaura_quatro_refeicoes():
    from ratatouille_agents.agents.planejador import Planejador
    from ratatouille_agents.agents.planejador.sessao import exportar_planejador, restaurar_planejador
    from test_planejador_executor import PERFIL, despensa_controlada

    entrada = {"dados_dri": PERFIL}
    despensa = despensa_controlada()
    legado = Planejador(PERFIL, despensa=despensa, refeicoes_por_dia=4)
    snapshot = exportar_planejador(legado)
    snapshot.pop("refeicoes_por_dia", None)
    restaurado = restaurar_planejador(entrada, snapshot, despensa=despensa, chave_pessoa="teste")
    assert restaurado.refeicoes == ["cafe_da_manha", "almoco", "lanche", "jantar"]
