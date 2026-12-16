import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import StringIO
from threading import Barrier

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import close_old_connections, connection
from django.test import SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.utils import timezone

from ..planning.cipher import abrir_sessao, selar_sessao
from ..planning.application import PlanejamentoService
from ..planning.errors import ConflitoSessao, PlanejadorIndisponivel, SessaoNaoEncontrada
from ..planning.repositories import DjangoSessaoRepository
from ..models import SessaoPlanejador


@override_settings(SECRET_KEY="isolated-planning-encryption-test-key")
class PlanningCipherTests(SimpleTestCase):
    def test_snapshot_cifrado_pode_ser_lido_apenas_no_contexto_original(self):
        sessao_id = uuid.uuid4()
        payload = {"entrada": {"nome": "Perfil privado"}, "motor": {"versao": 1}}
        ciphertext = selar_sessao(payload, sessao_id=sessao_id, owner_id=42)
        self.assertNotIn("Perfil privado", ciphertext)
        self.assertEqual(abrir_sessao(ciphertext, sessao_id=sessao_id, owner_id=42), payload)
        for contexto in ((uuid.uuid4(), 42), (sessao_id, 43)):
            with self.assertRaises(ValueError):
                abrir_sessao(ciphertext, sessao_id=contexto[0], owner_id=contexto[1])

    def test_ciphertext_adulterado_e_troca_de_chave_falham_sem_conteudo_privado(self):
        sessao_id = uuid.uuid4()
        ciphertext = selar_sessao({"segredo": "privado"}, sessao_id=sessao_id, owner_id=1)
        with self.assertRaisesMessage(ValueError, "Sessão indisponível"):
            abrir_sessao("invalid", sessao_id=sessao_id, owner_id=1)
        with override_settings(SECRET_KEY="another-test-key"):
            with self.assertRaisesMessage(ValueError, "Sessão indisponível"):
                abrir_sessao(ciphertext, sessao_id=sessao_id, owner_id=1)


class PlanningRepositoryTests(TestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="storage-owner")
        self.repo = DjangoSessaoRepository()

    def test_cas_impede_sobrescrita_e_persiste_so_o_vencedor(self):
        registro = self.repo.criar(self.owner.pk, {"valor": "inicial"})
        primeiro, _ = self.repo.obter(self.owner.pk, registro.pk)
        segundo, _ = self.repo.obter(self.owner.pk, registro.pk)
        self.repo.salvar(primeiro, {"valor": "vencedor"})
        with self.assertRaises(ConflitoSessao):
            self.repo.salvar(segundo, {"valor": "perdedor"})
        atual, payload = self.repo.obter(self.owner.pk, registro.pk)
        self.assertEqual(atual.versao, 2)
        self.assertEqual(payload, {"valor": "vencedor"})

    def test_expiracao_cota_e_limpeza_preservam_sessoes_ativas(self):
        with override_settings(PLANEJADOR_MAX_SESSOES_USUARIO=1):
            registro = self.repo.criar(self.owner.pk, {})
            with self.assertRaises(ConflitoSessao):
                self.repo.criar(self.owner.pk, {})
            SessaoPlanejador.objects.filter(pk=registro.pk).update(expira_em=timezone.now() - timedelta(seconds=1))
            with self.assertRaises(SessaoNaoEncontrada):
                self.repo.obter(self.owner.pk, registro.pk)
            novo = self.repo.criar(self.owner.pk, {"novo": True})
        expirado = self.repo.criar(self.owner.pk, {})
        SessaoPlanejador.objects.filter(pk=expirado.pk).update(expira_em=timezone.now() - timedelta(seconds=1))
        call_command("limpar_sessoes_planejador", stdout=StringIO())
        self.assertEqual(list(SessaoPlanejador.objects.values_list("pk", flat=True)), [novo.pk])

    def test_limite_de_payload_e_exclusao_da_conta(self):
        with override_settings(PLANEJADOR_MAX_BYTES_SESSAO=10):
            with self.assertRaises(PlanejadorIndisponivel):
                self.repo.criar(self.owner.pk, {"entrada": "privada"})
        registro = self.repo.criar(self.owner.pk, {"entrada": "privada"})
        self.assertNotIn("privada", SessaoPlanejador.objects.get(pk=registro.pk).conteudo_cifrado)
        self.owner.delete()
        self.assertFalse(SessaoPlanejador.objects.filter(pk=registro.pk).exists())

    def test_titular_pode_excluir_sessao_ilegivel_sem_decifrar_conteudo(self):
        registro = self.repo.criar(self.owner.pk, {"entrada": "privada"})
        SessaoPlanejador.objects.filter(pk=registro.pk).update(conteudo_cifrado="corrompido")
        self.repo.excluir(self.owner.pk, registro.pk, 1)
        self.assertFalse(SessaoPlanejador.objects.filter(pk=registro.pk).exists())

    def test_catalogo_da_sessao_preserva_precisao_e_nao_depende_de_leitura_futura(self):
        from .test_planning_api import ENTRADA, catalogo_tbca

        catalogo = catalogo_tbca().copy()
        esperado = 0.12345678901234566
        catalogo.loc[catalogo.index[0], "fibra_g"] = esperado
        sessao = PlanejamentoService(catalogo_loader=lambda: catalogo).criar(self.owner.pk, ENTRADA)
        _, payload = self.repo.obter(self.owner.pk, sessao["sessao_id"])
        self.assertEqual(payload["catalogo"][0]["fibra_g"], esperado)
        # A consulta usa o snapshot e não precisa de outro acesso ao catálogo vivo.
        servico = PlanejamentoService(catalogo_loader=lambda: self.fail("Catálogo vivo não deve ser relido"))
        self.assertEqual(servico.consultar(self.owner.pk, sessao["sessao_id"])["versao"], 1)


@override_settings(PLANEJADOR_LLM_HABILITADO=True)
class PlanningConcurrencyTests(TransactionTestCase):
    def test_duas_chamadas_llm_na_mesma_versao_tem_um_unico_commit_sem_transacao_na_rede(self):
        from ratatouille_agents.agents.planejador.models.base import RespostaModelo
        from .test_planning_api import ENTRADA, catalogo_tbca

        owner = get_user_model().objects.create_user(username="concurrent-owner")
        criado = PlanejamentoService(catalogo_loader=catalogo_tbca).criar(owner.pk, ENTRADA)
        barreira = Barrier(2, timeout=20)

        class ModeloConcorrente:
            def responder(self, mensagens, ferramentas):
                if connection.in_atomic_block:
                    raise AssertionError("A chamada externa não pode segurar transação.")
                barreira.wait()
                return RespostaModelo(texto="Resposta concorrente")

        def chamada():
            close_old_connections()
            try:
                servico = PlanejamentoService(modelo_factory=ModeloConcorrente)
                return servico.conversar(owner.pk, criado["sessao_id"], 1, "Minhas metas")
            except ConflitoSessao:
                return "conflito"
            finally:
                close_old_connections()

        with ThreadPoolExecutor(max_workers=2) as pool:
            resultados = list(pool.map(lambda _: chamada(), range(2)))
        self.assertEqual(resultados.count("conflito"), 1)
        vencedor = next(resultado for resultado in resultados if isinstance(resultado, dict))
        self.assertEqual(vencedor["versao"], 2)
        self.assertEqual(PlanejamentoService().consultar(owner.pk, criado["sessao_id"])["versao"], 2)
