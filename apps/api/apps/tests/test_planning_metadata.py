from copy import deepcopy
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APITestCase

from ratatouille_agents.agents.planejador.agent import metas_do_perfil

from ..models import SessaoPlanejador
from ..planning.repositories import DjangoSessaoRepository
from .test_planning_api import ENTRADA, catalogo_tbca


class PlanningMetadataTests(APITestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="titular-metadados")
        self.client.force_authenticate(self.owner)
        catalogo = patch("apps.planning.application.carregar_despensa", return_value=catalogo_tbca())
        catalogo.start()
        self.addCleanup(catalogo.stop)
        self.url = "/api/planejador/sessoes/"

    def criar(self, entrada=None):
        response = self.client.post(self.url, {
            "entrada": entrada or ENTRADA, "data": "2026-12-06",
        }, format="json")
        self.assertEqual(response.status_code, 201, response.json())
        return response.json()

    def test_consulta_retorna_metadados_sem_reconstruir_motor_ou_catalogo(self):
        criado = self.criar()
        url = f'{self.url}{criado["sessao_id"]}/'
        with (
            patch("apps.planning.application.restaurar_planejador", side_effect=AssertionError("motor reconstruído")),
            patch("apps.planning.application.Planejador.da_entrada", side_effect=AssertionError("motor construído")),
            patch("apps.planning.application.pd.DataFrame", side_effect=AssertionError("DataFrame construído")),
            patch("apps.planning.application.carregar_despensa", side_effect=AssertionError("catálogo recarregado")),
        ):
            response = self.client.get(url)
        self.assertEqual(response.status_code, 200, response.json())
        self.assertEqual(response.json(), criado)

    def test_consulta_reflete_data_e_versao_apos_mudar_o_dia(self):
        criado = self.criar()
        url = f'{self.url}{criado["sessao_id"]}/'
        response = self.client.post(url + "executar/", {
            "versao": 1, "ferramenta": "novo_dia", "argumentos": {"data": "2026-12-08"},
        }, format="json")
        self.assertEqual(response.status_code, 200, response.json())
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200, response.json())
        self.assertEqual(response.json(), {**criado, "data": "2026-12-08", "versao": 2})

    def test_programacao_explicita_e_aviso_vegano_sao_iguais_na_criacao_e_consulta(self):
        entrada = {**deepcopy(ENTRADA), "refeicoes_por_dia": 3, "restricoes": ["vegano"]}
        criado = self.criar(entrada)
        self.assertEqual(criado["refeicoes"], ["cafe_da_manha", "almoco", "jantar"])
        self.assertTrue(any("B12" in aviso for aviso in criado["avisos_metas"]))
        consultado = self.client.get(f'{self.url}{criado["sessao_id"]}/')
        self.assertEqual(consultado.status_code, 200)
        self.assertEqual(consultado.json(), criado)

    def test_consulta_preserva_metas_e_avisos_canonicos_de_18_anos_com_pal(self):
        entrada = deepcopy(ENTRADA)
        entrada["dados_dri"].pop("atividade")
        entrada["dados_dri"].update(idade=18, pal=1.67)
        entrada["avisos"] = ["Aviso alimentar canônico"]
        criado = self.criar(entrada)
        metas = metas_do_perfil(entrada["dados_dri"])
        response = self.client.get(f'{self.url}{criado["sessao_id"]}/')
        self.assertEqual(response.status_code, 200, response.json())
        resultado = response.json()
        self.assertEqual(resultado["metodo_energia"], "anjos")
        self.assertEqual(resultado["energia_dia_kcal"], metas["dia"]["energia_kcal"])
        self.assertEqual(resultado["avisos"], entrada["avisos"])
        self.assertEqual(resultado["avisos_metas"], metas["avisos"])
        self.assertTrue(any("18 anos" in aviso for aviso in resultado["avisos_metas"]))

    def test_snapshot_incompativel_retorna_503_sem_expor_conteudo(self):
        criado = self.criar()
        repo = DjangoSessaoRepository()
        registro, original = repo.obter(self.owner.pk, criado["sessao_id"])
        for caminho, valor in ((["v"], 2), (["motor", "versao"], True), (["motor", "data"], "conteudo-privado")):
            with self.subTest(caminho=caminho):
                payload = deepcopy(original)
                destino = payload
                for chave in caminho[:-1]:
                    destino = destino[chave]
                destino[caminho[-1]] = valor
                repo.salvar(registro, payload)
                response = self.client.get(f'{self.url}{criado["sessao_id"]}/')
                self.assertEqual(response.status_code, 503)
                self.assertEqual(response.json()["code"], "service_unavailable")
                self.assertNotIn(b"conteudo-privado", response.content)

    def test_consulta_leve_continua_recusando_sessao_expirada(self):
        criado = self.criar()
        SessaoPlanejador.objects.filter(pk=criado["sessao_id"]).update(
            expira_em=timezone.now() - timedelta(seconds=1),
        )
        response = self.client.get(f'{self.url}{criado["sessao_id"]}/')
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["code"], "not_found")
