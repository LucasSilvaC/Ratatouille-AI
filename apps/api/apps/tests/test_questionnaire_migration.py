from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase

from ..diagnosis.sealed_responses import seal_response


class QuestionnaireMigrationTests(TransactionTestCase):
    def test_upgrade_infers_types_and_preserves_ciphertext_and_profile(self):
        before = [("api", "0006_despensa_planejador")]
        after = [("api", "0007_pergunta_casas_decimais_pergunta_codigo_and_more")]
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        executor.migrate(before)
        try:
            old = executor.loader.project_state(before).apps
            user = old.get_model("api", "User").objects.create(
                username="legacy-migration", genero="Outro", idade=40, disposicao=0.7)
            question = old.get_model("api", "Pergunta").objects.create(
                pergunta="Texto antigo", aceita_texto_livre=True)
            choice = old.get_model("api", "Pergunta").objects.create(
                pergunta="Escolha antiga", opcoes=["Sim", "Não"])
            answer = old.get_model("api", "Resposta")(
                usuario_id=user.pk, pergunta_id=question.pk)
            sealed = seal_response('false', answer_id=answer.pk, owner_id=user.pk,
                                   question_id=question.pk)
            answer.resposta = sealed
            answer.save()
            MigrationExecutor(connection).migrate(after)
            current = MigrationExecutor(connection).loader.project_state(after).apps
            migrated = current.get_model("api", "Resposta").objects.get(pk=answer.pk)
            self.assertEqual(migrated.resposta, sealed)
            self.assertEqual(migrated.formato, "texto-v1")
            self.assertEqual(current.get_model("api", "Pergunta").objects.get(pk=question.pk).tipo, "texto")
            self.assertEqual(current.get_model("api", "Pergunta").objects.get(pk=choice.pk).tipo, "escolha_unica")
            profile = current.get_model("api", "User").objects.get(pk=user.pk)
            self.assertEqual((profile.genero, profile.idade, profile.disposicao), ("Outro", 40, 0.7))
        finally:
            MigrationExecutor(connection).migrate(latest)
