from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase


class TypedQuestionnaireTests(APITestCase):
    def setUp(self):
        self.owner = get_user_model().objects.create_user(username="typed-owner")
        self.staff = get_user_model().objects.create_user(username="typed-staff", is_staff=True)

    def question(self, **contract):
        self.client.force_authenticate(self.staff)
        response = self.client.post("/api/perguntas/", {
            "pergunta": "Pergunta de teste", **contract,
        }, format="json")
        self.assertEqual(response.status_code, 201, response.json())
        self.client.force_authenticate(self.owner)
        return response.data["id"]

    def answer(self, question, value):
        return self.client.post("/api/respostas/", {
            "pergunta": question, "resposta": value,
        }, format="json")

    def test_multiple_choice_preserves_empty_selection_and_rejects_invalid_lists(self):
        question = self.question(tipo="escolha_multipla", opcoes=[
            {"valor": "leite", "rotulo": "Leite (APLV)"},
            {"valor": "ovo", "rotulo": "Ovo"},
        ])
        for value in ([], ["leite"], ["leite", "ovo"]):
            response = self.answer(question, value)
            self.assertEqual(response.status_code, 201, response.json())
            self.assertNotIn("resposta", response.data)
            self.assertIn("criada_em", response.data)
        for value in (["leite", "leite"], ["desconhecido"], "leite", [True], None):
            self.assertEqual(self.answer(question, value).status_code, 400)
        self.assertEqual(self.client.get("/api/respostas/").data["count"], 3)

    def test_number_enforces_json_type_bounds_and_decimal_precision(self):
        question = self.question(tipo="numero", numero_minimo=1, numero_maximo=2.5,
                                 casas_decimais=2, unidade="m")
        for value in (1, 1.65, 2.5):
            self.assertEqual(self.answer(question, value).status_code, 201)
        for value in (True, "1.65", 0.99, 2.51, 1.651, [], None):
            self.assertEqual(self.answer(question, value).status_code, 400)

    def test_date_requires_iso_calendar_date(self):
        question = self.question(tipo="data")
        self.assertEqual(self.answer(question, "2000-02-29").status_code, 201)
        for value in ("2025-02-29", "20000229", "29/02/2000", "2000-02-29T12:00:00Z", 2000, False):
            self.assertEqual(self.answer(question, value).status_code, 400)

    def test_boolean_distinguishes_negative_from_unanswered(self):
        question = self.question(tipo="booleano")
        for value in (False, True):
            self.assertEqual(self.answer(question, value).status_code, 201)
        for value in (0, 1, "false", "true", None, []):
            self.assertEqual(self.answer(question, value).status_code, 400)

    def test_text_respects_explicit_lengths_without_coercing_other_types(self):
        question = self.question(tipo="texto", texto_minimo=0, texto_maximo=5)
        for value in ("", "jiló", "12345"):
            self.assertEqual(self.answer(question, value).status_code, 201)
        for value in ("123456", 123, False, [], None):
            self.assertEqual(self.answer(question, value).status_code, 400)

    def test_single_choice_separates_label_from_value_including_optional_empty_value(self):
        question = self.question(tipo="escolha_unica", opcoes=[
            {"valor": "", "rotulo": "Prefiro não informar"},
            {"valor": "F", "rotulo": "Feminino"},
        ])
        for value in ("", "F"):
            self.assertEqual(self.answer(question, value).status_code, 201)
        for value in ("Feminino", ["F"], 1, False):
            self.assertEqual(self.answer(question, value).status_code, 400)

    def test_staff_cannot_publish_contradictory_or_unknown_contracts(self):
        self.client.force_authenticate(self.staff)
        for contract in (
            {"tipo": "desconhecido"},
            {"tipo": "numero", "numero_minimo": 3, "numero_maximo": 2},
            {"tipo": "texto", "texto_minimo": 5, "texto_maximo": 2},
            {"tipo": "numero", "casas_decimais": 99},
            {"tipo": "escolha_unica", "opcoes": []},
            {"tipo": "booleano", "opcoes": ["Sim"]},
            {"tipo": "escolha_multipla", "opcoes": ["a"], "escolhas_minimas": 2},
            {"tipo": "numero", "valor_padrao": "1.55"},
        ):
            response = self.client.post("/api/perguntas/", {
                "pergunta": "Contrato inválido", **contract,
            }, format="json")
            self.assertEqual(response.status_code, 400, contract)

    def test_answered_question_contract_is_immutable_but_label_can_be_corrected(self):
        question = self.question(tipo="numero", numero_minimo=1, numero_maximo=2.5,
                                 casas_decimais=2, unidade="m")
        self.assertEqual(self.answer(question, 1.65).status_code, 201)
        self.client.force_authenticate(self.staff)
        url = f"/api/perguntas/{question}/"
        for changes in ({"tipo": "texto"}, {"numero_minimo": 0}, {"casas_decimais": 1},
                        {"unidade": "cm"}, {"codigo": "alterado.v2"}):
            self.assertEqual(self.client.patch(url, changes, format="json").status_code, 400)
        self.assertEqual(self.client.patch(url, {"pergunta": "Altura em metros"}).status_code, 200)

    def test_unknown_fields_in_typed_http_contract_are_rejected(self):
        question = self.question(tipo="booleano")
        response = self.client.post("/api/respostas/", {
            "pergunta": question, "resposta": True, "calorias": 1800,
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.client.force_authenticate(self.staff)
        response = self.client.post("/api/perguntas/", {
            "pergunta": "Pergunta", "tipo": "booleano", "regra_arbitraria": {},
        }, format="json")
        self.assertEqual(response.status_code, 400)

