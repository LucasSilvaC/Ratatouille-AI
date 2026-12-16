"""Coordena o perfil do Guardião e os planejamentos diários persistidos no PostgreSQL."""

from datetime import date, timedelta
import json

import pandas as pd
from jsonschema import ValidationError

from ratatouille_agents.agents.planejador import ExecutorPlanejador, Planejador
from ratatouille_agents.agents.planejador.serializacao import para_json
from ratatouille_agents.agents.planejador.sessao import exportar_planejador, restaurar_planejador

from ..foods.despensa import carregar_despensa
from ..models import SessaoPlanejador
from .cadastro_adapter import avaliar_cadastro
from .errors import ConflitoSessao, EntradaInvalida, PlanejadorIndisponivel
from .policies import validar_politicas_perfil
from .repositories import (
    DjangoPerfilRepository,
    DjangoPlanejamentoDiarioRepository,
    DjangoSessaoRepository,
)


def _assinatura_seguranca(entrada):
    if not entrada:
        return None
    return {
        "regiao": entrada.get("regiao"),
        "dados_dri": entrada.get("dados_dri"),
        "refeicoes": sorted(entrada.get("refeicoes", [])),
        "restricoes": sorted(entrada.get("restricoes", [])),
        "nao_misturar": sorted(sorted(par) for par in entrada.get("nao_misturar", [])),
        "nao_gosta": sorted(entrada.get("nao_gosta", [])),
        **{
            campo: sorted(json.dumps(item, sort_keys=True) for item in entrada.get(campo, []))
            for campo in ("ingredientes_excluidos", "criterios_excluidos", "faixas_macro")
        },
    }


def _serializar_perfil(registro, payload):
    return json.loads(para_json({
        "id": str(registro.pk),
        "versao": registro.versao,
        "restricoes_versao": registro.restricoes_versao,
        "sessao_ativa_id": str(registro.sessao_ativa_id) if registro.sessao_ativa_id else None,
        "cadastro": payload["cadastro"],
        "nao_misturar": payload["nao_misturar"],
        "metodo": payload["metodo"],
        "avaliacao": payload["avaliacao"],
        "entrada": payload["entrada"],
        "metas": payload["metas"],
        "atualizado_em": registro.atualizado_em.isoformat() if registro.atualizado_em else None,
    }))


def _serializar_dia(registro, payload, *, restricoes_versao_atual, perfil_desatualizado=False):
    return json.loads(para_json({
        "id": str(registro.pk),
        "data": registro.data.isoformat(),
        "versao": registro.versao,
        "perfil_versao": registro.perfil_versao,
        "precisa_revalidacao": (
            perfil_desatualizado
            or (restricoes_versao_atual is not None and registro.perfil_versao < restricoes_versao_atual)
        ),
        "regiao": registro.regiao,
        "energia_dia_kcal": registro.energia_dia_kcal,
        "metodo_energia": registro.metodo_energia,
        "avisos": payload["avisos"],
        "avisos_metas": payload["avisos_metas"],
        "refeicoes": payload["refeicoes"],
        "atualizado_em": registro.atualizado_em.isoformat() if registro.atualizado_em else None,
    }))


class PlanejamentoDiarioService:
    def __init__(self, *, catalogo_loader=None):
        self._catalogo_loader = catalogo_loader or carregar_despensa
        self._perfis = DjangoPerfilRepository()
        self._dias = DjangoPlanejamentoDiarioRepository()
        self._sessoes = DjangoSessaoRepository()

    def _carregar_catalogo(self):
        try:
            catalogo = pd.DataFrame(self._catalogo_loader())
            if catalogo.empty:
                raise PlanejadorIndisponivel()
            return catalogo
        except (ValueError, OSError):
            raise PlanejadorIndisponivel() from None

    def obter_perfil(self, owner_id):
        encontrado = self._perfis.obter_opcional(owner_id)
        if encontrado is None:
            return {"existe": False, "perfil": None}
        registro, payload = encontrado
        return {"existe": True, "perfil": _serializar_perfil(registro, payload)}

    def salvar_perfil(self, owner_id, *, cadastro, nao_misturar=None, metodo=None, versao=None):
        anterior = self._perfis.obter_opcional(owner_id)
        avaliado = avaliar_cadastro(cadastro, nao_misturar=nao_misturar, metodo=metodo)
        estado_bandit = None
        restricoes_mudaram = False
        if anterior is not None:
            registro_ant, payload_ant = anterior
            estado_bandit = payload_ant.get("estado_bandit")
            if (
                registro_ant.status_guardiao != avaliado["avaliacao"]["status"]
                or payload_ant.get("avaliacao", {}).get("politicas_versao")
                != avaliado["avaliacao"].get("politicas_versao")
                or _assinatura_seguranca(payload_ant.get("entrada"))
                != _assinatura_seguranca(avaliado["entrada"])
            ):
                restricoes_mudaram = True

        payload = {
            "v": 1,
            "cadastro": avaliado["cadastro"],
            "nao_misturar": nao_misturar or [],
            "metodo": metodo or "anjos",
            "avaliacao": avaliado["avaliacao"],
            "entrada": avaliado["entrada"],
            "metas": avaliado["metas"],
            "estado_bandit": estado_bandit,
        }
        registro, salvo = self._perfis.salvar(
            owner_id,
            payload,
            status_guardiao=avaliado["avaliacao"]["status"],
            restricoes_mudaram=restricoes_mudaram,
            expected_versao=versao if versao is not None else (anterior[0].versao if anterior else 0),
        )
        return {"existe": True, "perfil": _serializar_perfil(registro, salvo)}

    def listar_dias(self, owner_id, *, inicio, fim):
        if inicio > fim or (fim - inicio).days > 30:
            raise EntradaInvalida()
        perfil = self._perfis.obter_opcional(owner_id)
        restricoes_versao = perfil[0].restricoes_versao if perfil is not None else None
        itens = self._dias.listar_intervalo(owner_id, inicio, fim)
        perfil_desatualizado = self._perfil_desatualizado(perfil)
        return {
            "dias": [
                _serializar_dia(
                    reg, payload, restricoes_versao_atual=restricoes_versao,
                    perfil_desatualizado=perfil_desatualizado,
                )
                for reg, payload in itens
            ]
        }

    def consultar_dia(self, owner_id, *, data_dia):
        perfil = self._perfis.obter_opcional(owner_id)
        restricoes_versao = perfil[0].restricoes_versao if perfil is not None else None
        registro, payload = self._dias.obter(owner_id, data_dia)
        return {"dia": _serializar_dia(
            registro, payload, restricoes_versao_atual=restricoes_versao,
            perfil_desatualizado=self._perfil_desatualizado(perfil),
        )}

    @staticmethod
    def _perfil_desatualizado(perfil):
        if perfil is None:
            return True
        try:
            validar_politicas_perfil(perfil[1])
        except ConflitoSessao:
            return True
        return False

    def excluir_dia(self, owner_id, *, data_dia, versao):
        self._dias.excluir(owner_id, data_dia, versao)

    def gerar_dias(self, owner_id, *, data_inicio, quantidade_dias=7, politica="bandit"):
        if type(quantidade_dias) is not int or not 1 <= quantidade_dias <= 14:
            raise EntradaInvalida()
        perfil = self._perfis.obter_opcional(owner_id)
        if perfil is None:
            raise EntradaInvalida()
        registro_perfil, payload_perfil = perfil
        entrada = payload_perfil.get("entrada")
        if registro_perfil.status_guardiao == "BLOQUEIA" or entrada is None:
            raise EntradaInvalida()

        catalogo = self._carregar_catalogo()
        with self._perfis.proteger_versao(
            owner_id, registro_perfil.restricoes_versao, versao=registro_perfil.versao,
        ):
            resultado = self._gerar_dias_validos(
                owner_id, registro_perfil, payload_perfil, entrada, catalogo,
                data_inicio, quantidade_dias, politica,
            )
            validar_politicas_perfil(payload_perfil)
            return resultado

    def _gerar_dias_validos(
        self, owner_id, registro_perfil, payload_perfil, entrada, catalogo,
        data_inicio, quantidade_dias, politica,
    ):
        try:
            agente = Planejador.da_entrada(
                entrada,
                despensa=catalogo,
                data=data_inicio,
                chave_pessoa=str(owner_id),
                estado_bandit=payload_perfil.get("estado_bandit"),
            )
        except (ValidationError, ValueError, TypeError):
            raise EntradaInvalida() from None

        dias_salvos = []
        for offset in range(quantidade_dias):
            data_atual = data_inicio + timedelta(days=offset)
            if offset > 0:
                agente.novo_dia(data_atual)
            resultado_dia = agente.dia(politica=politica)
            refeicoes = {
                chave: {**dados, "posicao_escolhida": None}
                for chave, dados in resultado_dia["refeicoes"].items()
            }
            payload_dia = json.loads(para_json({
                "v": 1,
                "entrada": entrada,
                "avisos": resultado_dia["avisos"],
                "avisos_metas": resultado_dia["avisos_metas"],
                "refeicoes": refeicoes,
                "motor_snapshot": exportar_planejador(agente),
            }))
            reg_dia, salvo_dia = self._dias.salvar_dia_gerado(
                owner_id,
                data_dia=data_atual,
                perfil_versao=registro_perfil.restricoes_versao,
                regiao=entrada.get("regiao", "Brasil"),
                energia_dia_kcal=resultado_dia["energia_dia_kcal"],
                metodo_energia=agente.metas["metodo"],
                payload=payload_dia,
            )
            dias_salvos.append(
                _serializar_dia(
                    reg_dia, salvo_dia, restricoes_versao_atual=registro_perfil.restricoes_versao,
                )
            )

        sessao_id = self._sincronizar_sessao_ativa(owner_id, registro_perfil, entrada, catalogo, agente)
        self._perfis.atualizar_aprendizado_e_sessao(
            owner_id,
            estado_bandit=json.loads(para_json(agente.estado())),
            sessao_ativa_id=sessao_id,
        )
        return {"dias": dias_salvos}

    def _sincronizar_sessao_ativa(self, owner_id, registro_perfil, entrada, catalogo, agente):
        if registro_perfil.sessao_ativa_id:
            SessaoPlanejador.objects.filter(
                pk=registro_perfil.sessao_ativa_id, usuario_id=owner_id,
            ).delete()
        catalogo_json = json.loads(
            para_json(catalogo.astype(object).where(catalogo.notna(), None).to_dict("records"))
        )
        payload_sessao = {
            "v": 1,
            "entrada": entrada,
            "catalogo": catalogo_json,
            "motor": exportar_planejador(agente),
            "conversa": None,
        }
        try:
            sessao = self._sessoes.criar(owner_id, payload_sessao)
            return sessao.pk
        except ConflitoSessao:
            return None

    def _restaurar_agente_do_dia(self, owner_id, payload_dia, *, entrada_fallback=None):
        entrada = payload_dia.get("entrada") or entrada_fallback
        if not entrada:
            raise PlanejadorIndisponivel()
        catalogo = self._carregar_catalogo()
        try:
            return restaurar_planejador(
                entrada,
                payload_dia["motor_snapshot"],
                despensa=catalogo,
                chave_pessoa=str(owner_id),
            )
        except (KeyError, ValueError, TypeError, ValidationError):
            raise PlanejadorIndisponivel() from None

    def escolher(self, owner_id, *, data_dia, versao, refeicao, posicao):
        registro, payload_dia = self._dias.obter(owner_id, data_dia)
        if type(versao) is not int or versao != registro.versao:
            raise ConflitoSessao()
        perfil = self._perfis.obter_opcional(owner_id)
        self._validar_perfil_do_dia(registro, perfil)
        entrada_fallback = perfil[1].get("entrada") if perfil else None
        agente = self._restaurar_agente_do_dia(owner_id, payload_dia, entrada_fallback=entrada_fallback)
        try:
            ExecutorPlanejador(agente).executar("escolher", {"refeicao": refeicao, "posicao": posicao})
        except (ValidationError, ValueError, KeyError, IndexError):
            raise EntradaInvalida() from None

        payload_dia["refeicoes"][refeicao]["posicao_escolhida"] = posicao
        payload_dia["motor_snapshot"] = json.loads(para_json(exportar_planejador(agente)))
        with self._perfis.proteger_versao(owner_id, registro.perfil_versao):
            self._dias.atualizar(registro, payload_dia)
            self._perfis.atualizar_aprendizado_e_sessao(
                owner_id, estado_bandit=json.loads(para_json(agente.estado())),
            )
        restricoes_versao = perfil[0].restricoes_versao if perfil else None
        return {"dia": _serializar_dia(registro, payload_dia, restricoes_versao_atual=restricoes_versao)}

    def substitutos(self, owner_id, *, data_dia, refeicao, posicao, grupo, n=5):
        registro, payload_dia = self._dias.obter(owner_id, data_dia)
        perfil = self._perfis.obter_opcional(owner_id)
        self._validar_perfil_do_dia(registro, perfil)
        entrada_fallback = perfil[1].get("entrada") if perfil else None
        agente = self._restaurar_agente_do_dia(owner_id, payload_dia, entrada_fallback=entrada_fallback)
        try:
            resultado = ExecutorPlanejador(agente).executar(
                "substitutos",
                {"refeicao": refeicao, "posicao": posicao, "grupo": grupo, "n": n},
            )
        except (ValidationError, ValueError, KeyError, IndexError):
            raise EntradaInvalida() from None
        with self._perfis.proteger_versao(owner_id, registro.perfil_versao):
            return json.loads(para_json(resultado))

    def trocar(self, owner_id, *, data_dia, versao, refeicao, posicao, grupo, codigo_novo):
        registro, payload_dia = self._dias.obter(owner_id, data_dia)
        if type(versao) is not int or versao != registro.versao:
            raise ConflitoSessao()
        perfil = self._perfis.obter_opcional(owner_id)
        self._validar_perfil_do_dia(registro, perfil)
        entrada_fallback = perfil[1].get("entrada") if perfil else None
        agente = self._restaurar_agente_do_dia(owner_id, payload_dia, entrada_fallback=entrada_fallback)
        try:
            nova_opcao = ExecutorPlanejador(agente).executar(
                "trocar",
                {
                    "refeicao": refeicao,
                    "posicao": posicao,
                    "grupo": grupo,
                    "codigo_novo": codigo_novo,
                },
            )
        except (ValidationError, ValueError, KeyError, IndexError):
            raise EntradaInvalida() from None

        payload_dia["refeicoes"][refeicao]["opcoes"][posicao] = json.loads(para_json(nova_opcao))
        payload_dia["motor_snapshot"] = json.loads(para_json(exportar_planejador(agente)))
        with self._perfis.proteger_versao(owner_id, registro.perfil_versao):
            self._dias.atualizar(registro, payload_dia)
        restricoes_versao = perfil[0].restricoes_versao if perfil else None
        return {"dia": _serializar_dia(registro, payload_dia, restricoes_versao_atual=restricoes_versao)}

    @staticmethod
    def _validar_perfil_do_dia(registro, perfil):
        if (
            perfil is None
            or perfil[0].status_guardiao == "BLOQUEIA"
            or registro.perfil_versao != perfil[0].restricoes_versao
        ):
            raise ConflitoSessao()
        validar_politicas_perfil(perfil[1])
