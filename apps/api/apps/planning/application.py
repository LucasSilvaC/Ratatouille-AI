"""Coordena sessões locais por requisição e persiste por versão otimista."""

from dataclasses import asdict
from datetime import date
import json
import os

import pandas as pd
from django.conf import settings
from jsonschema import ValidationError

from ratatouille_agents.agents.planejador import ExecutorPlanejador, Planejador
from ratatouille_agents.agents.planejador.agent import metas_da_entrada
from ratatouille_agents.agents.planejador.cliente import ClientePlanejador
from ratatouille_agents.agents.planejador.conversa import ConversaPlanejador
from ratatouille_agents.agents.planejador.executor import validar_entrada_planejador
from ratatouille_agents.agents.planejador.serializacao import para_json
from ratatouille_agents.agents.planejador.sessao import exportar_planejador, restaurar_planejador
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.classificador_alimentos import GRUPOS_REFEICAO

from ..foods.despensa import carregar_despensa
from .errors import ConflitoSessao, EntradaInvalida, PlanejadorIndisponivel, SessaoNaoEncontrada
from .repositories import DjangoPerfilRepository, DjangoSessaoRepository
from .policies import validar_politicas_perfil


def criar_modelo():
    if not settings.PLANEJADOR_LLM_HABILITADO or not os.getenv("OPENAI_API_KEY"):
        raise PlanejadorIndisponivel()
    try:
        from ratatouille_agents.agents.planejador.models.openai_model import ModeloOpenAI
    except ImportError:
        raise PlanejadorIndisponivel() from None
    return ModeloOpenAI()


class _SemModelo:
    def responder(self, mensagens, ferramentas):
        raise PlanejadorIndisponivel()


class PlanejamentoService:
    def __init__(self, *, modelo_factory=None, catalogo_loader=None):
        self._modelo_factory = modelo_factory or criar_modelo
        self._catalogo_loader = catalogo_loader or carregar_despensa
        self._sessoes = DjangoSessaoRepository()
        self._perfis = DjangoPerfilRepository()

    def criar(self, owner_id, entrada, data=None):
        try:
            validar_entrada_planejador(entrada)
        except (ValidationError, ValueError, TypeError):
            raise EntradaInvalida() from None
        perfil = self._perfis.obter_opcional(owner_id)
        perfil_versao = perfil[0].versao if perfil is not None else 0
        if perfil is not None:
            if perfil[0].status_guardiao == "BLOQUEIA" or not perfil[1].get("entrada"):
                raise EntradaInvalida()
            validar_politicas_perfil(perfil[1])
            entrada = {**entrada}
            for campo in (
                "restricoes", "ingredientes_excluidos", "criterios_excluidos", "faixas_macro",
                "nao_misturar", "nao_gosta", "avisos",
            ):
                valores = list(entrada.get(campo, []))
                for valor in perfil[1]["entrada"].get(campo, []):
                    if valor not in valores:
                        valores.append(valor)
                if valores:
                    entrada[campo] = valores
        try:
            catalogo = pd.DataFrame(self._catalogo_loader())
            if catalogo.empty:
                raise PlanejadorIndisponivel()
        except (ValueError, OSError):
            raise PlanejadorIndisponivel() from None
        try:
            agente = Planejador.da_entrada(
                entrada, despensa=catalogo, data=data, chave_pessoa=str(owner_id),
                estado_bandit=perfil[1].get("estado_bandit") if perfil is not None else None,
            )
        except (ValidationError, ValueError, TypeError):
            raise EntradaInvalida() from None
        payload = {
            "v": 1, "entrada": entrada,
            "catalogo": json.loads(para_json(catalogo.astype(object).where(catalogo.notna(), None).to_dict("records"))),
            "motor": exportar_planejador(agente), "conversa": None,
        }
        if perfil is not None:
            validar_politicas_perfil(perfil[1])
        registro = self._sessoes.criar(owner_id, payload, perfil_versao=perfil_versao)
        return self._metadados(registro, payload)

    def consultar(self, owner_id, sessao_id):
        registro, payload = self._sessoes.obter(owner_id, sessao_id)
        return self._metadados(registro, payload)

    def executar(self, owner_id, sessao_id, versao, ferramenta, argumentos):
        def executar(agente, payload):
            executor = ExecutorPlanejador(agente)
            resultado = ClientePlanejador.do_executor(executor).executar({"ferramenta": ferramenta, "argumentos": argumentos})
            if not resultado["ok"]:
                if resultado["erro"]["codigo"] == "catalogo_indisponivel":
                    raise PlanejadorIndisponivel()
                raise EntradaInvalida()
            if ferramenta in {
                "opcoes", "dia", "escolher", "trocar", "novo_dia", "evitar_alimento", "preferir_menos",
            }:
                # O contexto anterior pode referir-se a opções substituídas pela operação.
                payload["conversa"] = None
            return resultado

        return self._atualizar(owner_id, sessao_id, versao, executar)

    def conversar(self, owner_id, sessao_id, versao, mensagem):
        if not isinstance(mensagem, str) or not mensagem.strip() or len(mensagem) > 4000:
            raise EntradaInvalida()

        def responder(agente, payload):
            if not settings.PLANEJADOR_LLM_HABILITADO:
                raise PlanejadorIndisponivel()
            modelo = self._modelo_factory()
            try:
                conversa = self._conversa(agente, payload, modelo)
                resultado = conversa.responder(mensagem)
                payload["conversa"] = conversa.exportar_estado()
                return json.loads(para_json(asdict(resultado)))
            except RuntimeError:
                raise PlanejadorIndisponivel() from None
            finally:
                if hasattr(modelo, "close"):
                    modelo.close()

        return self._atualizar(owner_id, sessao_id, versao, responder)

    def confirmar(self, owner_id, sessao_id, versao, acao_id):
        def confirmar(agente, payload):
            if payload["conversa"] is None:
                raise EntradaInvalida()
            conversa = self._conversa(agente, payload, _SemModelo())
            try:
                resultado = conversa.confirmar(acao_id)
            except ValueError:
                raise EntradaInvalida() from None
            payload["conversa"] = conversa.exportar_estado()
            return json.loads(para_json(asdict(resultado)))

        return self._atualizar(owner_id, sessao_id, versao, confirmar)

    def excluir(self, owner_id, sessao_id, versao):
        self._sessoes.excluir(owner_id, sessao_id, versao)

    def _atualizar(self, owner_id, sessao_id, versao, operacao):
        registro, payload = self._sessoes.obter(owner_id, sessao_id)
        if type(versao) is not int or versao != registro.versao:
            raise ConflitoSessao()
        agente = self._restaurar(payload, owner_id)
        preferencias_antes = agente.preferencias()
        perfil = self._perfis.obter_opcional(owner_id)
        if perfil is not None:
            validar_politicas_perfil(perfil[1])
        resultado = operacao(agente, payload)
        if perfil is not None:
            validar_politicas_perfil(perfil[1])
        payload["motor"] = exportar_planejador(agente)
        if (
            perfil is not None and perfil[0].sessao_ativa_id == registro.pk
            and preferencias_antes != agente.preferencias()
        ):
            with self._perfis.proteger_versao(
                owner_id, perfil[0].restricoes_versao, versao=perfil[0].versao,
            ):
                self._sessoes.salvar(registro, payload)
                self._perfis.atualizar_aprendizado_e_sessao(
                    owner_id, estado_bandit=agente.estado(), preferencias_mudaram=True,
                )
        else:
            self._sessoes.salvar(registro, payload)
        return {"sessao_id": str(registro.pk), "versao": registro.versao, "resultado": resultado}

    @staticmethod
    def _restaurar(payload, owner_id):
        try:
            if payload["v"] != 1:
                raise ValueError()
            return restaurar_planejador(
                payload["entrada"], payload["motor"], despensa=pd.DataFrame(payload["catalogo"]),
                chave_pessoa=str(owner_id),
            )
        except (KeyError, ValueError, TypeError, ValidationError):
            raise PlanejadorIndisponivel() from None

    @staticmethod
    def _conversa(agente, payload, modelo):
        conversa = ConversaPlanejador(ExecutorPlanejador(agente), modelo, max_passos=4)
        if payload["conversa"] is not None:
            try:
                conversa.restaurar_estado(payload["conversa"])
            except (ValueError, KeyError, TypeError):
                raise PlanejadorIndisponivel() from None
        return conversa

    @staticmethod
    def _metadados(registro, payload):
        try:
            if type(payload["v"]) is not int or payload["v"] != 1:
                raise ValueError()
            motor = payload["motor"]
            if type(motor["versao"]) is not int or motor["versao"] != 1:
                raise ValueError()
            if type(motor["variar"]) is not bool or not all(
                isinstance(motor[chave], dict) for chave in ("rng", "bandit", "mostradas")
            ):
                raise ValueError()
            if not isinstance(payload["catalogo"], list):
                raise ValueError()
            entrada = payload["entrada"]
            validar_entrada_planejador(entrada)
            metas = metas_da_entrada({"refeicoes_por_dia": motor.get("refeicoes_por_dia", 4), **entrada})
            return json.loads(para_json({
                "sessao_id": str(registro.pk), "versao": registro.versao,
                "data": date.fromisoformat(motor["data"]),
                "refeicoes": [refeicao for refeicao in GRUPOS_REFEICAO if refeicao in metas["refeicoes"]],
                "energia_dia_kcal": metas["dia"]["energia_kcal"],
                "metodo_energia": metas["metodo"], "avisos": entrada.get("avisos", []),
                "avisos_metas": metas.get("avisos", []),
            }))
        except (KeyError, ValueError, TypeError, ValidationError):
            raise PlanejadorIndisponivel() from None
