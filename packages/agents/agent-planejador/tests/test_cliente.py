import json
import subprocess
import sys

from jsonschema import Draft202012Validator

from test_planejador_executor import PERFIL, despensa_controlada


def test_cliente_reutiliza_executor_existente_sem_perder_opcoes_e_aprendizado():
    from ratatouille_agents.agents.planejador import ExecutorPlanejador, Planejador
    from ratatouille_agents.agents.planejador.cliente import ClientePlanejador

    agente = Planejador(PERFIL, despensa=despensa_controlada(), avisos=["Aviso canônico"])
    executor = ExecutorPlanejador(agente)
    executor.executar("opcoes", {"refeicao": "almoco"})
    cliente = ClientePlanejador.do_executor(executor)
    resposta = cliente.executar({
        "ferramenta": "escolher", "argumentos": {"refeicao": "almoco", "posicao": 0},
    })
    assert resposta["ok"] is True
    assert resposta["dados"]["registrado"] is True
    assert resposta["avisos"] == ["Aviso canônico"]
    assert cliente.executar({"ferramenta": "estado", "argumentos": {}})["dados"] == agente.estado()


def test_cliente_executa_pedido_e_retorna_json_com_avisos():
    from ratatouille_agents.agents.planejador.cliente import ClientePlanejador

    cliente = ClientePlanejador(
        {"dados_dri": PERFIL, "avisos": ["Aviso canônico"]},
        despensa=despensa_controlada(),
    )
    resposta = cliente.executar({"ferramenta": "metas", "argumentos": {}})
    assert resposta["ok"] is True
    assert resposta["versao"] == "1"
    assert resposta["dados"]["dia"]["energia_kcal"] > 0
    assert resposta["avisos"] == ["Aviso canônico"]
    assert resposta["erro"] is None
    assert json.loads(json.dumps(resposta)) == resposta


def test_cliente_rejeita_pedido_invalido_com_erro_estavel_sem_expor_dados():
    from ratatouille_agents.agents.planejador.cliente import ClientePlanejador

    cliente = ClientePlanejador(
        {"dados_dri": PERFIL, "avisos": ["Aviso"]}, despensa=despensa_controlada()
    )
    resposta = cliente.executar(
        {"ferramenta": "escolher", "argumentos": {"refeicao": "almoco", "posicao": -1}}
    )
    assert resposta["ok"] is False
    assert resposta["dados"] is None
    assert resposta["erro"]["codigo"] == "pedido_invalido"
    assert resposta["avisos"] == ["Aviso"]


def test_contrato_cobre_sucesso_erro_e_sessao_com_escolha():
    from ratatouille_agents.agents.planejador.cliente import (
        ClientePlanejador,
        contrato_planejador,
    )

    cliente = ClientePlanejador({"dados_dri": PERFIL}, despensa=despensa_controlada())
    contrato = contrato_planejador()
    validador = Draft202012Validator(contrato["resultado"])
    for pedido in [
        {"ferramenta": "opcoes", "argumentos": {"refeicao": "almoco"}},
        {"ferramenta": "escolher", "argumentos": {"refeicao": "almoco", "posicao": 0}},
        {"ferramenta": "estado", "argumentos": {}},
        {"ferramenta": "novo_dia", "argumentos": {}},
        {"ferramenta": "inexistente", "argumentos": {}},
    ]:
        resposta = cliente.executar(pedido)
        validador.validate(resposta)
        if pedido["ferramenta"] == "estado":
            assert "almoco" in resposta["dados"]
        if pedido["ferramenta"] == "novo_dia":
            assert "data" in resposta["dados"]


def test_cli_publica_contrato_sem_catalogo_ou_credencial():
    processo = subprocess.run(
        [sys.executable, "-m", "ratatouille_agents.agents.planejador", "--contrato"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert processo.returncode == 0, processo.stderr
    contratos = json.loads(processo.stdout)
    assert set(contratos) == {"entrada", "pedido", "resultado"}


def test_cli_executa_pedido_json_e_devolve_envelope(tmp_path):
    entrada = tmp_path / "entrada.json"
    pedido = tmp_path / "pedido.json"
    despensa = tmp_path / "despensa.csv"
    entrada.write_text(json.dumps({"dados_dri": PERFIL}), encoding="utf-8")
    pedido.write_text(
        json.dumps({"ferramenta": "metas", "argumentos": {}}), encoding="utf-8"
    )
    despensa_controlada().to_csv(despensa, index=False)
    processo = subprocess.run(
        [
            sys.executable,
            "-m",
            "ratatouille_agents.agents.planejador",
            str(entrada),
            "--despensa",
            str(despensa),
            "--pedido",
            str(pedido),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    assert processo.returncode == 0, processo.stderr
    resposta = json.loads(processo.stdout)
    assert resposta["ok"] is True
    assert resposta["dados"]["dia"]["energia_kcal"] > 0


def test_schema_de_pedido_acompanha_catalogo_de_ferramentas():
    from ratatouille_agents.agents.planejador.cliente import contrato_planejador
    from ratatouille_agents.agents.planejador.tools.catalogo import listar_ferramentas

    schemas = {
        alternativa["properties"]["ferramenta"]["const"]: alternativa["properties"][
            "argumentos"
        ]
        for alternativa in contrato_planejador()["pedido"]["oneOf"]
    }
    assert schemas == {f["name"]: f["parameters"] for f in listar_ferramentas()}
