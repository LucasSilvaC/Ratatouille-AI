from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys
from textwrap import dedent
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, override_settings
from rest_framework.test import APITestCase
from rest_framework.throttling import ScopedRateThrottle


ENTRADA = {
    "dados_dri": {
        "sexo": "F", "idade": 30, "altura_cm": 163, "peso_kg": 62,
        "atividade": "pouco_ativo",
    },
    "avisos": ["Aviso canônico de teste"],
}


@lru_cache(maxsize=1)
def catalogo_tbca():
    """Despensa reduzida de registros reais, exclusiva dos testes HTTP."""
    import pandas as pd
    from ratatouille_agents.agents.planejador.tools.personalizacao_ml.substituicao_som import ARQ_TABELA

    tabela = pd.read_csv(ARQ_TABELA).fillna({"id_base": "", "nutriscore": ""})
    filtros = {
        "proteina": r"frango.*peito.*grelhad|ovo.*inteiro.*cozid",
        "carboidrato": r"^Arroz.*cozido",
        "leguminosa": r"^Feij.o.*cozido",
        "legumes": r"^Cenoura.*cozida",
        "fruta": r"^Banana, (?:prata|ouro|nanica), in natura",
    }
    partes = []
    for grupo, filtro in filtros.items():
        selecionados = tabela[tabela.descricao.str.contains(filtro, case=False, regex=True)].head(3)
        for refeicao in ("cafe_da_manha", "almoco", "lanche", "jantar"):
            partes.append(selecionados.assign(
                grupo=grupo, refeicao=refeicao, regiao="Brasil", camada="nucleo",
                rank=range(1, len(selecionados) + 1), porcao_g=100.0,
            ))
    return pd.concat(partes, ignore_index=True)


class PlanningInputTests(SimpleTestCase):
    def test_choices_e_openapi_acompanham_catalogo_ao_iniciar_o_processo(self):
        from ratatouille_agents.agents.planejador.tools.catalogo import listar_ferramentas

        processo = subprocess.run(
            [sys.executable, "-c", dedent('''
                import json
                import os
                os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project.settings")
                import django
                django.setup()
                from ratatouille_agents.agents.planejador.tools.catalogo import CONTRATOS
                CONTRATOS["ferramenta_de_catalogo"] = {
                    "description": "Ferramenta adicionada ao catálogo antes do startup HTTP.",
                    "parameters": {"type": "object", "properties": {}},
                }
                from apps.planning.serializers import ExecutarSerializer
                from drf_spectacular.generators import SchemaGenerator
                schema = SchemaGenerator().get_schema(request=None, public=True)
                campo = schema["components"]["schemas"]["Executar"]["properties"]["ferramenta"]
                if "$ref" in campo:
                    campo = schema["components"]["schemas"][campo["$ref"].rsplit("/", 1)[1]]
                def aceita(nome):
                    return ExecutarSerializer(data={
                        "versao": 1, "ferramenta": nome, "argumentos": {},
                    }).is_valid()
                print(json.dumps({
                    "aceita_nova": aceita("ferramenta_de_catalogo"),
                    "recusa_desconhecida": not aceita("ferramenta_inexistente"),
                    "choices": list(ExecutarSerializer().fields["ferramenta"].choices),
                    "enum": campo["enum"],
                }))
            ''')],
            cwd=Path(__file__).resolve().parents[2], capture_output=True,
            text=True, encoding="utf-8", timeout=30,
        )
        self.assertEqual(processo.returncode, 0, processo.stdout + processo.stderr)
        resultado = json.loads(processo.stdout)
        self.assertTrue(resultado["aceita_nova"])
        self.assertTrue(resultado["recusa_desconhecida"])
        canonicas = [ferramenta["name"] for ferramenta in listar_ferramentas()] + ["ferramenta_de_catalogo"]
        self.assertEqual(resultado["choices"], canonicas)
        self.assertEqual(resultado["enum"], canonicas)

    def test_version_requires_a_json_integer(self):
        from ..planning.serializers import ExecutarSerializer

        for value in (True, "1", 1.0):
            with self.subTest(value=value):
                serializer = ExecutarSerializer(data={
                    "versao": value, "ferramenta": "metas", "argumentos": {},
                })
                self.assertFalse(serializer.is_valid())
                self.assertIn("versao", serializer.errors)

    def test_unknown_fields_and_empty_messages_are_rejected(self):
        from ..planning.serializers import MensagemSerializer, NovaSessaoSerializer

        serializer = NovaSessaoSerializer(data={"entrada": {}, "usuario": 42})
        self.assertFalse(serializer.is_valid())
        for value in ("", "   ", 123):
            with self.subTest(value=value):
                serializer = MensagemSerializer(data={"versao": 1, "mensagem": value})
                self.assertFalse(serializer.is_valid())


class PlanningApiTests(APITestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="planejamento-titular")
        self.other = get_user_model().objects.create_user(username="planejamento-outro")
        self.staff = get_user_model().objects.create_user(username="planejamento-staff", is_staff=True)
        self.catalogo = patch("apps.planning.application.carregar_despensa", return_value=catalogo_tbca())
        self.catalogo.start()
        self.addCleanup(self.catalogo.stop)
        self.url = "/api/planejador/sessoes/"

    def criar(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.url, {"entrada": ENTRADA, "data": "2026-12-06"}, format="json")
        self.assertEqual(response.status_code, 201, response.json())
        return response.json()

    def test_criacao_e_consulta_exigem_titular_autenticado_inclusive_staff(self):
        response = self.client.post(self.url, {"entrada": ENTRADA}, format="json")
        self.assertEqual(response.status_code, 401)
        sessao = self.criar()
        self.assertEqual(sessao["versao"], 1)
        self.assertEqual(sessao["avisos"], ENTRADA["avisos"])
        self.assertGreater(sessao["energia_dia_kcal"], 0)
        url = f'{self.url}{sessao["sessao_id"]}/'
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertIn("private", response["Cache-Control"])
        self.assertIn("no-store", response["Cache-Control"])
        for actor in (self.other, self.staff):
            self.client.force_authenticate(actor)
            self.assertEqual(self.client.get(url).status_code, 404)

    def test_opcoes_sobrevivem_entre_pedidos_e_versao_antiga_nao_registra_escolha(self):
        sessao = self.criar()
        url = f'{self.url}{sessao["sessao_id"]}/executar/'
        response = self.client.post(url, {
            "versao": 1, "ferramenta": "opcoes", "argumentos": {"refeicao": "almoco"},
        }, format="json")
        self.assertEqual(response.status_code, 200, response.json())
        self.assertEqual(response.json()["versao"], 2)
        self.assertEqual(response.json()["resultado"]["avisos"], ENTRADA["avisos"])
        self.assertTrue(response.json()["resultado"]["dados"]["opcoes"])
        pedido = {"versao": 1, "ferramenta": "escolher", "argumentos": {"refeicao": "almoco", "posicao": 0}}
        self.assertEqual(self.client.post(url, pedido, format="json").status_code, 409)
        response = self.client.post(url, {**pedido, "versao": 2}, format="json")
        self.assertEqual(response.status_code, 200, response.json())
        self.assertEqual(response.json()["versao"], 3)
        self.assertTrue(response.json()["resultado"]["dados"]["registrado"])

    def test_exclusao_exige_titular_e_versao_atual(self):
        sessao = self.criar()
        url = f'{self.url}{sessao["sessao_id"]}/'
        for actor in (self.other, self.staff):
            self.client.force_authenticate(actor)
            self.assertEqual(self.client.delete(url, {"versao": 1}, format="json").status_code, 404)
        self.client.force_authenticate(self.owner)
        self.assertEqual(self.client.delete(url, {"versao": 2}, format="json").status_code, 409)
        self.assertEqual(self.client.delete(url, {"versao": 1}, format="json").status_code, 204)
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_perfil_e_argumentos_invalidos_nao_expoem_conteudo_nem_alteram_versao(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(self.url, {"entrada": {"nome": "valor-privado"}}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertNotIn(b"valor-privado", response.content)
        self.assertEqual(response.json()["code"], "validation_error")
        sessao = self.criar()
        url = f'{self.url}{sessao["sessao_id"]}/'
        for pedido in (
            {"versao": 1, "ferramenta": "metas", "argumentos": {}, "usuario": self.other.pk},
            {"versao": True, "ferramenta": "metas", "argumentos": {}},
            {"versao": 1, "ferramenta": "opcoes", "argumentos": {"restricoes": []}},
        ):
            with self.subTest(pedido=pedido):
                response = self.client.post(url + "executar/", pedido, format="json")
                self.assertEqual(response.status_code, 400, response.json())
                self.assertEqual(self.client.get(url).data["versao"], 1)

    def test_operacoes_nao_permitem_acesso_de_outro_usuario_ou_anonimo(self):
        sessao = self.criar()
        url = f'{self.url}{sessao["sessao_id"]}/'
        pedidos = (
            ("executar/", {"versao": 1, "ferramenta": "metas", "argumentos": {}}),
            ("mensagens/", {"versao": 1, "mensagem": "Mostre metas"}),
            ("confirmacoes/", {"versao": 1, "acao_id": "a" * 32}),
        )
        for actor, expected in ((None, 401), (self.other, 404), (self.staff, 404)):
            self.client.force_authenticate(actor)
            for rota, payload in pedidos:
                with self.subTest(actor=actor, rota=rota):
                    self.assertEqual(self.client.post(url + rota, payload, format="json").status_code, expected)

    @override_settings(PLANEJADOR_LLM_HABILITADO=True)
    def test_proposta_da_llm_exige_confirmacao_unica_em_outra_requisicao(self):
        from ratatouille_agents.agents.planejador.models.base import ChamadaFerramenta, RespostaModelo

        class ModeloEscolha:
            def responder(self, mensagens, ferramentas):
                return RespostaModelo(chamadas=(ChamadaFerramenta(
                    "call-escolher", "escolher", '{"refeicao":"almoco","posicao":0}',
                ),))

        sessao = self.criar()
        url = f'{self.url}{sessao["sessao_id"]}/'
        response = self.client.post(url + "executar/", {
            "versao": 1, "ferramenta": "opcoes", "argumentos": {"refeicao": "almoco"},
        }, format="json")
        self.assertEqual(response.status_code, 200, response.json())
        with patch("apps.planning.application.criar_modelo", return_value=ModeloEscolha()):
            response = self.client.post(url + "mensagens/", {
                "versao": 2, "mensagem": "Escolho a primeira opção do almoço",
            }, format="json")
        self.assertEqual(response.status_code, 200, response.json())
        resultado = response.json()["resultado"]
        self.assertEqual(resultado["avisos"], ENTRADA["avisos"])
        self.assertTrue(resultado["dados"][0]["resultado"]["confirmacao_necessaria"])
        acao_id = resultado["acoes_pendentes"][0]["id"]
        response = self.client.post(url + "executar/", {
            "versao": 3, "ferramenta": "metas", "argumentos": {},
        }, format="json")
        self.assertEqual(response.status_code, 200)
        with override_settings(PLANEJADOR_LLM_HABILITADO=False):
            response = self.client.post(url + "confirmacoes/", {"versao": 4, "acao_id": acao_id}, format="json")
        self.assertEqual(response.status_code, 200, response.json())
        self.assertTrue(response.json()["resultado"]["dados"][0]["resultado"]["registrado"])
        self.assertEqual(response.json()["resultado"]["acoes_pendentes"], [])
        response = self.client.post(url + "confirmacoes/", {"versao": 5, "acao_id": acao_id}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get(url).json()["versao"], 5)

    @override_settings(PLANEJADOR_LLM_HABILITADO=True)
    def test_falha_do_provedor_e_flag_desabilitada_nao_alteram_sessao(self):
        class ModeloFalho:
            fechado = False

            def responder(self, mensagens, ferramentas):
                raise RuntimeError("segredo-do-provedor")

            def close(self):
                self.fechado = True

        sessao = self.criar()
        url = f'{self.url}{sessao["sessao_id"]}/'
        modelo = ModeloFalho()
        with patch("apps.planning.application.criar_modelo", return_value=modelo):
            response = self.client.post(url + "mensagens/", {"versao": 1, "mensagem": "Mostre metas"}, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json()["code"], "service_unavailable")
        self.assertNotIn(b"segredo-do-provedor", response.content)
        self.assertTrue(modelo.fechado)
        self.assertEqual(self.client.get(url).json()["versao"], 1)
        with override_settings(PLANEJADOR_LLM_HABILITADO=False):
            response = self.client.post(url + "mensagens/", {"versao": 1, "mensagem": "Mostre metas"}, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.client.get(url).json()["versao"], 1)

    def test_catalogo_indisponivel_retorna_503_sem_diagnostico_privado(self):
        self.client.force_authenticate(self.owner)
        with patch("apps.planning.application.carregar_despensa", side_effect=ValueError("catalogo-privado")):
            response = self.client.post(self.url, {"entrada": ENTRADA}, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(b"catalogo-privado", response.content)

    @override_settings(CACHES={"default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "planejamento-http-throttle-geral",
    }})
    def test_limite_geral_retorna_429_e_retry_after_antes_de_executar(self):
        with patch.dict(ScopedRateThrottle.THROTTLE_RATES, {"planejamento": "1/minute"}):
            sessao = self.criar()
            url = f'{self.url}{sessao["sessao_id"]}/'
            response = self.client.get(url)
            self.assertEqual(response.status_code, 429, response.json())
            self.assertEqual(response.json()["code"], "throttled")
            self.assertGreater(int(response["Retry-After"]), 0)
            response = self.client.post(url + "executar/", {
                "versao": 1, "ferramenta": "metas", "argumentos": {},
            }, format="json")
            self.assertEqual(response.status_code, 429)

    @override_settings(PLANEJADOR_LLM_HABILITADO=True, CACHES={"default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "planejamento-http-throttle-llm",
    }})
    def test_limite_llm_impede_nova_chamada_ao_provedor(self):
        from ratatouille_agents.agents.planejador.models.base import RespostaModelo

        class ModeloContador:
            chamadas = 0

            def responder(self, mensagens, ferramentas):
                self.chamadas += 1
                return RespostaModelo(texto="Consulte os dados canônicos.")

        sessao = self.criar()
        url = f'{self.url}{sessao["sessao_id"]}/mensagens/'
        modelo = ModeloContador()
        with patch.dict(ScopedRateThrottle.THROTTLE_RATES, {"planejamento_llm": "1/minute"}):
            with patch("apps.planning.application.criar_modelo", return_value=modelo):
                response = self.client.post(url, {"versao": 1, "mensagem": "Mostre metas"}, format="json")
                self.assertEqual(response.status_code, 200, response.json())
                response = self.client.post(url, {"versao": 2, "mensagem": "Mostre metas novamente"}, format="json")
                self.assertEqual(response.status_code, 429, response.json())
                self.assertGreater(int(response["Retry-After"]), 0)
        self.assertEqual(modelo.chamadas, 1)
