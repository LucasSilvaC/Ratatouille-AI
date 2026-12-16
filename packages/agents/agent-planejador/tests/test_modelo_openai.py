import json

import httpx2
from openai import OpenAI
import pytest

from ratatouille_agents.agents.planejador.models.openai_model import (
    ErroModelo,
    ModeloOpenAI,
)


def test_sdk_converte_schemas_e_chamadas_sem_acesso_ao_provedor():
    pedidos = []

    def responder(request):
        pedidos.append(json.loads(request.content))
        return httpx2.Response(
            200,
            json={
                "id": "chatcmpl-teste",
                "object": "chat.completion",
                "created": 0,
                "model": "gpt-4o-mini",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "tool_calls",
                        "message": {
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [
                                {
                                    "id": "c1",
                                    "type": "function",
                                    "function": {
                                        "name": "opcoes",
                                        "arguments": '{"refeicao":"almoco"}',
                                    },
                                }
                            ],
                        },
                    }
                ],
            },
        )

    with OpenAI(
        api_key="chave-ficticia",
        http_client=httpx2.Client(transport=httpx2.MockTransport(responder)),
    ) as cliente:
        modelo = ModeloOpenAI(cliente=cliente)
        resposta = modelo.responder(
            [{"role": "user", "content": "Almoço"}],
            [
                {
                    "name": "opcoes",
                    "description": "Opções",
                    "parameters": {"type": "object"},
                }
            ],
        )
    assert resposta.chamadas[0].nome == "opcoes"
    assert json.loads(resposta.chamadas[0].argumentos) == {"refeicao": "almoco"}
    assert pedidos[0]["tools"][0]["function"]["name"] == "opcoes"
    assert pedidos[0]["parallel_tool_calls"] is False
    assert pedidos[0]["store"] is False


def test_erro_do_sdk_nao_expoe_resposta_sensivel_do_provedor():
    transporte = httpx2.MockTransport(
        lambda request: httpx2.Response(
            401,
            json={
                "error": {
                    "message": "CONTEUDO-SENSIVEL",
                    "type": "invalid_request_error",
                }
            },
        )
    )
    with OpenAI(
        api_key="chave-ficticia",
        max_retries=0,
        http_client=httpx2.Client(transport=transporte),
    ) as cliente:
        with pytest.raises(ErroModelo) as erro:
            ModeloOpenAI(cliente=cliente).responder(
                [{"role": "user", "content": "Olá"}], []
            )
    assert "CONTEUDO-SENSIVEL" not in str(erro.value)


def test_sdk_conversa_e_motor_compartilham_as_mesmas_opcoes():
    from ratatouille_agents.agents.planejador import ExecutorPlanejador, Planejador
    from ratatouille_agents.agents.planejador.conversa import ConversaPlanejador
    from test_planejador_executor import PERFIL, despensa_controlada

    pedidos = []

    def responder(request):
        corpo = json.loads(request.content)
        pedidos.append(corpo)
        mensagem = {"role": "assistant", "content": "Opções recebidas do Planejador."}
        if len(pedidos) == 1:
            mensagem = {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "c1",
                        "type": "function",
                        "function": {
                            "name": "opcoes",
                            "arguments": '{"refeicao":"almoco"}',
                        },
                    }
                ],
            }
        return httpx2.Response(
            200,
            json={
                "id": "chatcmpl-teste",
                "object": "chat.completion",
                "created": 0,
                "model": "gpt-4o-mini",
                "choices": [
                    {
                        "index": 0,
                        "finish_reason": "tool_calls" if len(pedidos) == 1 else "stop",
                        "message": mensagem,
                    }
                ],
            },
        )

    agente = Planejador(
        PERFIL, despensa=despensa_controlada(), avisos=["AVISO-INTEGRACAO"]
    )
    with OpenAI(
        api_key="chave-ficticia",
        http_client=httpx2.Client(transport=httpx2.MockTransport(responder)),
    ) as cliente:
        resultado = ConversaPlanejador(
            ExecutorPlanejador(agente), ModeloOpenAI(cliente=cliente)
        ).responder("Almoço")
    assert resultado.texto == "Opções recebidas do Planejador."
    retorno = json.loads(pedidos[1]["messages"][-1]["content"])
    assert retorno["opcoes"]
    assert retorno["avisos"] == ["AVISO-INTEGRACAO"]
    assert len(retorno["opcoes"]) == len(agente.mostradas["almoco"])
