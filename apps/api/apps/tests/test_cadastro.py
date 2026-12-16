from io import StringIO

from django.contrib.auth import get_user_model
from django.core.management import call_command
from rest_framework.test import APITestCase

from ..models import Pergunta, Resposta
from django.db import connection


class CadastroTests(APITestCase):
    def setUp(self):
        call_command("seed_questionnaire", stdout=StringIO())
        self.owner = get_user_model().objects.create_user(username="cadastro-owner")
        self.other = get_user_model().objects.create_user(username="cadastro-other", is_staff=True)
        self.client.force_authenticate(self.owner)
        self.payload = {
            "nome": "Ana", "pronome": "ela/dela", "data_nascimento": "1996-05-10",
            "regiao": "Sudeste", "altura": 1.65, "peso": 62, "sexo": "F",
            "gestante": False, "amamentando": False, "pal": 1.55,
            "estilo_alimentar": "onivora", "alergias": ["leite"], "alergia_outra": "",
            "intolerancias": [], "intolerancia_outra": "", "condicoes_saude": [],
            "refeicoes": ["cafe", "almoco", "jantar"], "nao_gosta": "jiló, fígado",
        }

    def test_full_registration_is_encrypted_and_returns_only_historical_metadata(self):
        first = self.client.post("/api/cadastro/", self.payload, format="json")
        self.assertEqual(first.status_code, 201, first.json())
        self.assertEqual(len(first.data["respostas"]), 18)
        self.assertIn("no-store", first["Cache-Control"])
        for metadata in first.data["respostas"]:
            self.assertEqual(set(metadata), {"id", "pergunta", "usuario", "criada_em"})
            self.assertEqual(metadata["usuario"], self.owner.pk)
        rows = Resposta.objects.filter(usuario=self.owner)
        self.assertEqual(rows.count(), 18)
        self.assertTrue(all(row.formato == "json-v1" for row in rows))
        self.assertTrue(all('jiló' not in row.resposta for row in rows))
        second = self.client.post("/api/cadastro/", self.payload, format="json")
        self.assertEqual(second.status_code, 201)
        self.assertTrue({m["id"] for m in first.data["respostas"]}.isdisjoint(
            {m["id"] for m in second.data["respostas"]}))
        self.assertEqual(Resposta.objects.filter(usuario=self.owner).count(), 36)
        self.owner.refresh_from_db()
        self.assertIsNone(self.owner.peso)
        self.assertEqual(self.owner.nome, "")

    def test_invalid_registration_has_no_partial_writes_and_safe_field_errors(self):
        for changes in (
            {"altura": "1.65"}, {"peso": 29.9}, {"pal": 1.551}, {"regiao": "XX"},
            {"sexo": "M", "gestante": True}, {"sexo": "M", "amamentando": True},
            {"data_nascimento": "2999-01-01"}, {"data_nascimento": "1800-01-01"},
            {"data_nascimento": "2025-02-29"}, {"refeicoes": []},
            {"condicoes_saude": ["dm2", "dm2"]}, {"alergias": ["segredo-invalido"]},
            {"idade": 30}, {"usuario": self.other.pk}, {"nome": "x" * 61},
            {"nao_gosta": "x" * 301}, {"alergias": None},
        ):
            response = self.client.post("/api/cadastro/", {**self.payload, **changes}, format="json")
            self.assertEqual(response.status_code, 400, changes)
            self.assertIn("fields", response.json())
            self.assertNotIn("segredo-invalido", str(response.json()))
            self.assertEqual(Resposta.objects.count(), 0)

    def test_minimal_registration_uses_only_checkbox_and_optional_group_defaults(self):
        required = {key: self.payload[key] for key in (
            "data_nascimento", "regiao", "altura", "peso", "sexo", "pal", "estilo_alimentar", "refeicoes")}
        result = self.client.post("/api/cadastro/", required, format="json")
        self.assertEqual(result.status_code, 201, result.json())
        codes = set(Resposta.objects.values_list("pergunta__codigo", flat=True))
        self.assertEqual(len(codes), 13)
        self.assertIn("cadastro.gestante.v1", codes)
        self.assertIn("cadastro.alergias.v1", codes)
        self.assertNotIn("cadastro.nome.v1", codes)
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.get("/api/respostas/").data["count"], 0)
        answer = result.data["respostas"][0]
        url = f"/api/respostas/{answer['id']}/"
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.patch(url, {"resposta": False}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(url).status_code, 404)
        self.client.force_authenticate(None)
        self.assertEqual(self.client.post("/api/cadastro/", required, format="json").status_code, 401)

    def test_database_failure_after_first_insert_rolls_back_entire_registration(self):
        with connection.cursor() as cursor:
            cursor.execute("""
                CREATE FUNCTION fail_second_answer() RETURNS trigger LANGUAGE plpgsql AS $$
                BEGIN
                    IF EXISTS (SELECT 1 FROM respostas WHERE usuario_id = NEW.usuario_id) THEN
                        RAISE EXCEPTION 'isolated test failure';
                    END IF;
                    RETURN NEW;
                END $$;
                CREATE TRIGGER fail_answer BEFORE INSERT ON respostas
                FOR EACH ROW EXECUTE FUNCTION fail_second_answer();
            """)
        self.client.raise_request_exception = False
        try:
            response = self.client.post("/api/cadastro/", self.payload, format="json")
            self.assertEqual(response.status_code, 500)
            self.assertEqual(Resposta.objects.count(), 0)
        finally:
            with connection.cursor() as cursor:
                cursor.execute("DROP TRIGGER fail_answer ON respostas; DROP FUNCTION fail_second_answer();")

    def test_missing_catalog_fails_closed_without_writes(self):
        Pergunta.objects.filter(codigo="cadastro.altura.v1").delete()
        response = self.client.post("/api/cadastro/", self.payload, format="json")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(Resposta.objects.count(), 0)

    def test_all_eight_required_fields_are_enforced(self):
        for field in ("data_nascimento", "regiao", "altura", "peso", "sexo", "pal", "estilo_alimentar", "refeicoes"):
            payload = {key: value for key, value in self.payload.items() if key != field}
            response = self.client.post("/api/cadastro/", payload, format="json")
            self.assertEqual(response.status_code, 400, field)
            self.assertIn(field, response.json()["fields"])
            self.assertEqual(Resposta.objects.count(), 0)
