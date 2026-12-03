"""Provisiona somente perguntas ausentes, identificadas por código estável."""

from django.core.management import BaseCommand
from django.db import transaction

from ...diagnosis.catalog import default_questions
from ...models import Pergunta


class Command(BaseCommand):
    help = "Cria as perguntas padrão do cadastro sem sobrescrever customizações."
    requires_migrations_checks = True

    @transaction.atomic
    def handle(self, *args, **options):
        created = 0
        for definition in default_questions():
            code = definition.pop("codigo")
            _, inserted = Pergunta.objects.get_or_create(codigo=code, defaults=definition)
            created += inserted
        self.stdout.write(f"Perguntas criadas: {created}.")
