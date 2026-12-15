from unittest.mock import patch

from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase

from ..models import PerfilPlanejador, PlanejamentoDiario, SessaoPlanejador
from .test_planning_api import catalogo_tbca
from .test_planning_cadastro import cadastro_base


class DailyPlanningApiTests(APITestCase):
    def test_nova_sessao_explicita_preserva_preferencias_persistidas_do_perfil(self):
        from .test_planning_api import ENTRADA

        self.assertEqual(self._salvar_perfil().status_code, 200)
        gerado = self.client.post(
            self.gerar_url, {"data_inicio": "2026-12-07", "quantidade_dias": 1}, format="json",
        )
        self.assertEqual(gerado.status_code, 200, gerado.json())
        perfil = self.client.get(self.perfil_url).json()["perfil"]
        evitar = self.client.post(
            f'/api/planejador/sessoes/{perfil["sessao_ativa_id"]}/executar/',
            {"versao": 1, "ferramenta": "evitar_alimento", "argumentos": {"termo": "arroz"}},
            format="json",
        )
        self.assertEqual(evitar.status_code, 200, evitar.json())
        with patch("apps.planning.application.carregar_despensa", return_value=catalogo_tbca()):
            nova = self.client.post("/api/planejador/sessoes/", {"entrada": ENTRADA}, format="json")
        self.assertEqual(nova.status_code, 201, nova.json())
        preferencias = self.client.post(
            f'/api/planejador/sessoes/{nova.json()["sessao_id"]}/executar/',
            {"versao": 1, "ferramenta": "preferencias", "argumentos": {}}, format="json",
        )
        self.assertEqual(preferencias.status_code, 200, preferencias.json())
        pedidos = preferencias.json()["resultado"]["dados"]["evitar"]
        self.assertTrue(any(p["termo"] == "arroz" for p in pedidos), pedidos)

    def test_mudanca_de_politica_do_servidor_exige_reavaliar_perfil_e_dias(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from ratatouille_agents.agents.guardiao.integracao import MATRIZ_POLITICAS

        with TemporaryDirectory() as pasta:
            matriz = Path(pasta) / "politicas.csv"
            matriz.write_bytes(MATRIZ_POLITICAS.read_bytes())
            with patch.dict("os.environ", {"RATATOUILLE_MATRIZ_POLITICAS": str(matriz)}):
                self.assertEqual(self._salvar_perfil().status_code, 200)
                gerado = self.client.post(
                    self.gerar_url, {"data_inicio": "2026-12-07", "quantidade_dias": 1}, format="json",
                )
                self.assertEqual(gerado.status_code, 200, gerado.json())
                perfil = self.client.get(self.perfil_url).json()["perfil"]
                matriz.write_bytes(matriz.read_bytes() + b"\n")
                resposta = self.client.post(
                    f'/api/planejador/sessoes/{perfil["sessao_ativa_id"]}/executar/',
                    {"versao": 1, "ferramenta": "opcoes", "argumentos": {"refeicao": "almoco"}},
                    format="json",
                )
                self.assertEqual(resposta.status_code, 409)
                resposta = self.client.post(f'{self.dias_url}2026-12-07/escolher/', {
                    "versao": gerado.json()["dias"][0]["versao"], "refeicao": "almoco", "posicao": 0,
                }, format="json")
                self.assertEqual(resposta.status_code, 409)
                self.assertEqual(self._salvar_perfil(versao=perfil["versao"]).status_code, 200)
                novo = self.client.post(
                    self.gerar_url, {"data_inicio": "2026-12-08", "quantidade_dias": 1}, format="json",
                )
                self.assertEqual(novo.status_code, 200, novo.json())

    def test_preferencia_da_sessao_ativa_invalida_dias_e_sobrevive_a_nova_geracao(self):
        self.assertEqual(self._salvar_perfil().status_code, 200)
        gerado = self.client.post(
            self.gerar_url, {"data_inicio": "2026-12-07", "quantidade_dias": 1}, format="json",
        )
        self.assertEqual(gerado.status_code, 200, gerado.json())
        perfil = self.client.get(self.perfil_url).json()["perfil"]
        url = f'/api/planejador/sessoes/{perfil["sessao_ativa_id"]}/executar/'
        evitar = self.client.post(url, {
            "versao": 1, "ferramenta": "evitar_alimento", "argumentos": {"termo": "arroz"},
        }, format="json")
        self.assertEqual(evitar.status_code, 200, evitar.json())
        antiga = self.client.post(f'{self.dias_url}2026-12-07/escolher/', {
            "versao": gerado.json()["dias"][0]["versao"], "refeicao": "almoco", "posicao": 0,
        }, format="json")
        self.assertEqual(antiga.status_code, 409, antiga.json())
        novo = self.client.post(
            self.gerar_url, {"data_inicio": "2026-12-08", "quantidade_dias": 1}, format="json",
        )
        self.assertEqual(novo.status_code, 200, novo.json())
        perfil = self.client.get(self.perfil_url).json()["perfil"]
        url = f'/api/planejador/sessoes/{perfil["sessao_ativa_id"]}/executar/'
        preferencias = self.client.post(url, {
            "versao": 1, "ferramenta": "preferencias", "argumentos": {},
        }, format="json")
        self.assertEqual(preferencias.status_code, 200, preferencias.json())
        pedidos = preferencias.json()["resultado"]["dados"]["evitar"]
        self.assertTrue(any(p["termo"] == "arroz" and p["origem"] == "conversa" for p in pedidos))
        for refeicao in novo.json()["dias"][0]["refeicoes"].values():
            for opcao in refeicao["opcoes"]:
                self.assertFalse(any("arroz" in i["alimento"].lower() for i in opcao["itens"]))

    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="diario-titular")
        self.other = get_user_model().objects.create_user(username="diario-outro")
        self.staff = get_user_model().objects.create_user(username="diario-staff", is_staff=True)
        self.catalogo = patch("apps.planning.daily_service.carregar_despensa", return_value=catalogo_tbca())
        self.catalogo.start()
        self.addCleanup(self.catalogo.stop)
        self.perfil_url = "/api/planejador/perfil/"
        self.dias_url = "/api/planejador/dias/"
        self.gerar_url = "/api/planejador/dias/gerar/"

    def _salvar_perfil(self, *, cadastro=None, nao_misturar=None, metodo="anjos", versao=None):
        self.client.force_authenticate(self.owner)
        body = {
            "cadastro": cadastro or cadastro_base(),
            "nao_misturar": nao_misturar if nao_misturar is not None else [],
            "metodo": metodo,
        }
        if versao is not None:
            body["versao"] = versao
        return self.client.put(self.perfil_url, body, format="json")

    def test_perfil_exige_autenticacao_e_isola_titular_inclusive_staff(self):
        self.assertEqual(self.client.get(self.perfil_url).status_code, 401)
        self.client.force_authenticate(self.owner)
        vazio = self.client.get(self.perfil_url)
        self.assertEqual(vazio.status_code, 200)
        self.assertEqual(vazio.json(), {"existe": False, "perfil": None})

        salvo = self._salvar_perfil()
        self.assertEqual(salvo.status_code, 200, salvo.json())
        self.assertIn("private", salvo["Cache-Control"])
        self.assertIn("no-store", salvo["Cache-Control"])
        perfil = salvo.json()["perfil"]
        self.assertEqual(perfil["versao"], 1)
        self.assertEqual(perfil["avaliacao"]["status"], "ATENDE")
        self.assertGreater(perfil["metas"]["energia_dia_kcal"], 0)
        self.assertEqual(perfil["metas"]["metodo"], "anjos")

        registro = PerfilPlanejador.objects.get(usuario=self.owner)
        self.assertNotIn('"nome":', registro.conteudo_cifrado)
        self.assertNotIn("1996-05-10", registro.conteudo_cifrado)

        # Conflito de versão otimista
        conflito = self._salvar_perfil(versao=1)
        self.assertEqual(conflito.status_code, 200, conflito.json())
        self.assertEqual(conflito.json()["perfil"]["versao"], 2)
        desatualizado = self._salvar_perfil(versao=1)
        self.assertEqual(desatualizado.status_code, 409)

        for actor in (self.other, self.staff):
            self.client.force_authenticate(actor)
            res = self.client.get(self.perfil_url)
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json(), {"existe": False, "perfil": None})

    def test_perfil_bloqueado_pelo_guardiao_impede_geracao(self):
        salvo = self._salvar_perfil(cadastro=cadastro_base(condicoes_saude=["dm1"]))
        self.assertEqual(salvo.status_code, 200, salvo.json())
        perfil = salvo.json()["perfil"]
        self.assertEqual(perfil["avaliacao"]["status"], "BLOQUEIA")
        self.assertIsNone(perfil["entrada"])
        self.assertIsNone(perfil["metas"])

        gerado = self.client.post(
            self.gerar_url,
            {"data_inicio": "2026-12-07", "quantidade_dias": 7, "politica": "bandit"},
            format="json",
        )
        self.assertEqual(gerado.status_code, 400)
        self.assertEqual(PlanejamentoDiario.objects.count(), 0)

    def test_gera_sete_dias_persiste_na_tabela_e_lista_por_semana_isolado_por_titular(self):
        self.assertEqual(self._salvar_perfil().status_code, 200)
        gerado = self.client.post(
            self.gerar_url,
            {"data_inicio": "2026-12-07", "quantidade_dias": 7, "politica": "bandit"},
            format="json",
        )
        self.assertEqual(gerado.status_code, 200, gerado.json())
        dias = gerado.json()["dias"]
        self.assertEqual(len(dias), 7)
        self.assertEqual([d["data"] for d in dias], [f"2026-12-{dia:02d}" for dia in range(7, 14)])
        self.assertEqual(PlanejamentoDiario.objects.filter(usuario=self.owner).count(), 7)
        self.assertLessEqual(SessaoPlanejador.objects.filter(usuario=self.owner).count(), 1)

        for dia in dias:
            self.assertNotIn("motor_snapshot", dia)
            self.assertEqual(set(dia["refeicoes"]), {"cafe_da_manha", "almoco", "jantar"})
            self.assertFalse(dia["precisa_revalidacao"])
            for ref in dia["refeicoes"].values():
                self.assertIsNone(ref["posicao_escolhida"])
                self.assertFalse(ref["sem_opcoes_seguras"])
                self.assertTrue(ref["opcoes"])

        # Listagem semanal
        listado = self.client.get(f"{self.dias_url}?inicio=2026-12-07&fim=2026-12-13")
        self.assertEqual(listado.status_code, 200)
        self.assertEqual(len(listado.json()["dias"]), 7)
        self.assertIn("no-store", listado["Cache-Control"])

        # Intervalo inválido
        self.assertEqual(self.client.get(f"{self.dias_url}?inicio=2026-12-01&fim=2027-02-01").status_code, 400)
        self.assertEqual(self.client.get(f"{self.dias_url}?inicio=2026-12-10&fim=2026-12-07").status_code, 400)

        # Isolamento por titular (outro usuário e staff veem vazio)
        for actor in (self.other, self.staff):
            self.client.force_authenticate(actor)
            res = self.client.get(f"{self.dias_url}?inicio=2026-12-07&fim=2026-12-13")
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json()["dias"], [])
            self.assertEqual(self.client.get(f"{self.dias_url}2026-12-09/").status_code, 404)

    def test_escolher_substitutos_e_trocar_em_dia_da_semana_e_conflito_versao(self):
        self.assertEqual(self._salvar_perfil().status_code, 200)
        self.assertEqual(
            self.client.post(
                self.gerar_url,
                {"data_inicio": "2026-12-07", "quantidade_dias": 7, "politica": "fixa"},
                format="json",
            ).status_code,
            200,
        )

        dia_url = f"{self.dias_url}2026-12-09/"
        escolhido = self.client.post(
            f"{dia_url}escolher/",
            {"versao": 1, "refeicao": "almoco", "posicao": 1},
            format="json",
        )
        self.assertEqual(escolhido.status_code, 200, escolhido.json())
        self.assertEqual(escolhido.json()["dia"]["versao"], 2)
        self.assertEqual(escolhido.json()["dia"]["refeicoes"]["almoco"]["posicao_escolhida"], 1)

        # Versão antiga -> 409
        conflito = self.client.post(
            f"{dia_url}escolher/",
            {"versao": 1, "refeicao": "almoco", "posicao": 0},
            format="json",
        )
        self.assertEqual(conflito.status_code, 409)

        # Substitutos via SOM
        subs = self.client.post(
            f"{dia_url}substitutos/",
            {"refeicao": "almoco", "posicao": 0, "grupo": "proteina", "n": 3},
            format="json",
        )
        self.assertEqual(subs.status_code, 200, subs.json())
        subs_data = subs.json()
        self.assertEqual(subs_data["original"]["grupo"], "proteina")
        self.assertTrue(subs_data["substitutos"])

        novo_codigo = subs_data["substitutos"][0]["codigo"]
        trocado = self.client.post(
            f"{dia_url}trocar/",
            {
                "versao": 2,
                "refeicao": "almoco",
                "posicao": 0,
                "grupo": "proteina",
                "codigo_novo": novo_codigo,
            },
            format="json",
        )
        self.assertEqual(trocado.status_code, 200, trocado.json())
        self.assertEqual(trocado.json()["dia"]["versao"], 3)
        itens = trocado.json()["dia"]["refeicoes"]["almoco"]["opcoes"][0]["itens"]
        self.assertTrue(any(item["codigo"] == novo_codigo for item in itens))

        # Código inválido -> 400
        invalido = self.client.post(
            f"{dia_url}trocar/",
            {
                "versao": 3,
                "refeicao": "almoco",
                "posicao": 0,
                "grupo": "proteina",
                "codigo_novo": "INVALIDO",
            },
            format="json",
        )
        self.assertEqual(invalido.status_code, 400)

    def test_alterar_restricoes_sinaliza_revalidacao_e_excluir_dia_exige_versao(self):
        salvo = self._salvar_perfil().json()["perfil"]
        self.assertEqual(
            self.client.post(
                self.gerar_url,
                {"data_inicio": "2026-12-07", "quantidade_dias": 7, "politica": "bandit"},
                format="json",
            ).status_code,
            200,
        )

        # Muda restrições no perfil
        editado = self._salvar_perfil(
            cadastro=cadastro_base(estilo_alimentar="vegana"),
            versao=salvo["versao"],
        )
        self.assertEqual(editado.status_code, 200, editado.json())
        self.assertEqual(editado.json()["perfil"]["restricoes_versao"], 2)

        listado = self.client.get(f"{self.dias_url}?inicio=2026-12-07&fim=2026-12-13").json()["dias"]
        self.assertTrue(all(dia["precisa_revalidacao"] for dia in listado))

        # Regerar limpa revalidação
        regerado = self.client.post(
            self.gerar_url,
            {"data_inicio": "2026-12-07", "quantidade_dias": 7, "politica": "bandit"},
            format="json",
        )
        self.assertEqual(regerado.status_code, 200)
        self.assertTrue(all(not dia["precisa_revalidacao"] for dia in regerado.json()["dias"]))

        # Exclusão exige titular e versão
        dia_url = f"{self.dias_url}2026-12-09/"
        versao_atual = regerado.json()["dias"][2]["versao"]
        self.assertEqual(self.client.delete(dia_url, {"versao": versao_atual + 1}, format="json").status_code, 409)
        self.assertEqual(self.client.delete(dia_url, {"versao": versao_atual}, format="json").status_code, 204)
        self.assertEqual(self.client.get(dia_url).status_code, 404)

    def test_restricao_nova_impede_escolha_troca_e_substitutos_do_dia_antigo(self):
        perfil = self._salvar_perfil().json()["perfil"]
        gerado = self.client.post(
            self.gerar_url,
            {"data_inicio": "2026-12-07", "quantidade_dias": 1},
            format="json",
        )
        self.assertEqual(gerado.status_code, 200, gerado.json())
        versao_dia = gerado.json()["dias"][0]["versao"]
        editado = self._salvar_perfil(
            cadastro=cadastro_base(estilo_alimentar="vegana"), versao=perfil["versao"],
        )
        self.assertEqual(editado.status_code, 200, editado.json())
        for acao, argumentos in (
            ("escolher", {"versao": versao_dia, "refeicao": "almoco", "posicao": 0}),
            ("substitutos", {"refeicao": "almoco", "posicao": 0, "grupo": "proteina"}),
            ("trocar", {"versao": versao_dia, "refeicao": "almoco", "posicao": 0,
                       "grupo": "proteina", "codigo_novo": "BRC001"}),
        ):
            with self.subTest(acao=acao):
                resposta = self.client.post(
                    f"{self.dias_url}2026-12-07/{acao}/", argumentos, format="json",
                )
                self.assertEqual(resposta.status_code, 409, resposta.json())

    def test_restricao_nova_invalida_sessoes_ativas_e_explicitamente_criadas(self):
        from ..planning.application import PlanejamentoService
        from ..planning.errors import ConflitoSessao, SessaoNaoEncontrada
        from ..planning.repositories import DjangoSessaoRepository

        perfil = self._salvar_perfil().json()["perfil"]
        service = PlanejamentoService(catalogo_loader=catalogo_tbca)
        sessao = service.criar(self.owner.pk, perfil["entrada"])
        repository = DjangoSessaoRepository()
        registro, payload = repository.obter(self.owner.pk, sessao["sessao_id"])
        atualizado = self._salvar_perfil(
            cadastro=cadastro_base(estilo_alimentar="vegana"), versao=perfil["versao"],
        )
        self.assertEqual(atualizado.status_code, 200, atualizado.json())
        with self.assertRaises(SessaoNaoEncontrada):
            service.consultar(self.owner.pk, sessao["sessao_id"])
        with self.assertRaises(ConflitoSessao):
            repository.salvar(registro, payload)

    def test_perfil_alterado_durante_geracao_nao_salva_dias_com_restricoes_antigas(self):
        from datetime import date
        from ..planning.daily_service import PlanejamentoDiarioService
        from ..planning.errors import ConflitoSessao

        perfil = self._salvar_perfil().json()["perfil"]

        def catalogo_com_alteracao_concorrente():
            salvo = self._salvar_perfil(
                cadastro=cadastro_base(estilo_alimentar="vegana"), versao=perfil["versao"],
            )
            self.assertEqual(salvo.status_code, 200)
            return catalogo_tbca()

        service = PlanejamentoDiarioService(catalogo_loader=catalogo_com_alteracao_concorrente)
        with self.assertRaises(ConflitoSessao):
            service.gerar_dias(self.owner.pk, data_inicio=date(2026, 12, 7), quantidade_dias=1)
        self.assertEqual(service.listar_dias(
            self.owner.pk, inicio=date(2026, 12, 7), fim=date(2026, 12, 7),
        ), {"dias": []})

    def test_entrada_explicita_nao_contorna_bloqueio_do_perfil(self):
        from ..planning.application import PlanejamentoService
        from ..planning.errors import EntradaInvalida
        from .test_planning_api import ENTRADA

        self._salvar_perfil(cadastro=cadastro_base(condicoes_saude=["dm1"]))
        with self.assertRaises(EntradaInvalida):
            PlanejamentoService(catalogo_loader=catalogo_tbca).criar(self.owner.pk, ENTRADA)

    def test_entrada_explicita_preserva_restricoes_do_perfil(self):
        from ..planning.application import PlanejamentoService
        from .test_planning_api import ENTRADA

        self._salvar_perfil(cadastro=cadastro_base(estilo_alimentar="vegana"))
        service = PlanejamentoService(catalogo_loader=catalogo_tbca)
        sessao = service.criar(self.owner.pk, ENTRADA)
        resultado = service.executar(
            self.owner.pk, sessao["sessao_id"], sessao["versao"], "opcoes", {"refeicao": "almoco"},
        )["resultado"]
        self.assertTrue(resultado["ok"])
        for opcao in resultado["dados"].get("opcoes", []):
            for alimento in opcao["itens"]:
                self.assertNotRegex(alimento["alimento"].lower(), r"frango|ovo|carne|peixe")

    def test_primeiro_perfil_invalida_sessao_criada_antes_do_cadastro(self):
        from ..planning.application import PlanejamentoService
        from ..planning.errors import SessaoNaoEncontrada
        from .test_planning_api import ENTRADA

        service = PlanejamentoService(catalogo_loader=catalogo_tbca)
        sessao = service.criar(self.owner.pk, ENTRADA)
        self._salvar_perfil(cadastro=cadastro_base(estilo_alimentar="vegana"))
        with self.assertRaises(SessaoNaoEncontrada):
            service.consultar(self.owner.pk, sessao["sessao_id"])

    def test_perfil_muda_durante_criacao_e_impede_salvar_sessao_antiga(self):
        from ..planning.application import PlanejamentoService
        from ..planning.errors import ConflitoSessao
        from .test_planning_api import ENTRADA

        perfil = self._salvar_perfil().json()["perfil"]

        def carregar_catalogo():
            self._salvar_perfil(
                cadastro=cadastro_base(estilo_alimentar="vegana"), versao=perfil["versao"],
            )
            return catalogo_tbca()

        with self.assertRaises(ConflitoSessao):
            PlanejamentoService(catalogo_loader=carregar_catalogo).criar(self.owner.pk, ENTRADA)
        self.assertFalse(SessaoPlanejador.objects.filter(usuario=self.owner).exists())
