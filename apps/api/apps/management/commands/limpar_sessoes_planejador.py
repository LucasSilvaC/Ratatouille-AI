from django.core.management.base import BaseCommand
from django.utils import timezone

from ...models import SessaoPlanejador


class Command(BaseCommand):
    help = "Remove somente sessões expiradas do Planejador."

    def handle(self, **options):
        quantidade, _ = SessaoPlanejador.objects.filter(expira_em__lte=timezone.now()).delete()
        self.stdout.write(f"Sessões expiradas removidas: {quantidade}.")
