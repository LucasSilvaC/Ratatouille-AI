from io import StringIO

from django.core.management import call_command
from rest_framework.test import APITestCase
from django.contrib.auth import get_user_model

from ..models import Classe, Pergunta


class QuestionnaireSeedTests(APITestCase):
    def test_seed_catalog_provisions_all_questions_even_with_existing_food_catalog(self):
        Classe.objects.create(nome="Classe existente")
        call_command("seed_catalog", stdout=StringIO())
        self.assertEqual(Pergunta.objects.count(), 18)
        question = Pergunta.objects.get(codigo="cadastro.nome.v1")
        identity = question.pk
        question.pergunta = "Nome personalizado"
        question.save()
        call_command("seed_catalog", stdout=StringIO())
        self.assertEqual(Pergunta.objects.count(), 18)
        question.refresh_from_db()
        self.assertEqual(question.pk, identity)
        self.assertEqual(question.pergunta, "Nome personalizado")
        self.client.force_authenticate(get_user_model().objects.create_user(username="catalog-reader"))
        response = self.client.get("/api/perguntas/")
        questions = response.data["results"]
        self.assertEqual([q["ordem"] for q in questions], list(range(1, 19)))
        indexed = {q["codigo"]: q for q in questions}
        self.assertEqual(len(indexed["cadastro.condicoes_saude.v1"]["opcoes"]), 25)
        self.assertEqual(len(indexed["cadastro.alergias.v1"]["opcoes"]), 20)
        self.assertEqual(indexed["cadastro.altura.v1"]["unidade"], "m")
        self.assertTrue(indexed["cadastro.data_nascimento.v1"]["obrigatoria"])
        self.assertEqual(indexed["cadastro.refeicoes.v1"]["valor_padrao"], ["cafe", "almoco", "jantar"])
