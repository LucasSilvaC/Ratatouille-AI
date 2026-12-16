import json
from pathlib import Path
from tempfile import TemporaryDirectory

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import SimpleTestCase


class PlanningCommandTests(SimpleTestCase):
    def test_invalid_profile_is_rejected_before_reading_catalog(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "perfil.json"
            path.write_text(json.dumps({"dados_dri": {}}), encoding="utf-8")
            with self.assertRaisesMessage(CommandError, "Perfil inválido"):
                call_command("gerar_planejamento", entrada=path)
