"""Importa a despensa inicial sem substituir os registros existentes."""

import csv
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from ...models import Alimento, AlimentoClassificacao, DespensaPlanejador


class Command(BaseCommand):
    help = "Importa classificações e entradas da despensa a partir do CSV."
    requires_migrations_checks = True

    def add_arguments(self, parser):
        parser.add_argument("arquivo", type=Path)

    @transaction.atomic
    def handle(self, *args, arquivo, **options):
        classificacoes = {}
        entradas = []
        try:
            with arquivo.open(encoding="utf-8-sig", newline="") as stream:
                for linha in csv.DictReader(stream):
                    codigo = linha["codigo"]
                    dados = {
                        "grupo_tbca": linha["grupo_tbca"],
                        "nova": int(linha["nova"]),
                        "nutriscore": linha["nutriscore"],
                        "id_base": linha["id_base"],
                        "marcacoes": {
                            chave: int(valor) if valor else None
                            for chave, valor in linha.items()
                            if chave.startswith(("alergeno_", "dieta_"))
                        },
                    }
                    if classificacoes.setdefault(codigo, dados) != dados:
                        raise CommandError(f"Classificações divergentes para {codigo}.")
                    entradas.append(DespensaPlanejador(
                        alimento_id=codigo,
                        regiao=linha["regiao"],
                        refeicao=linha["refeicao"],
                        grupo=linha["grupo"],
                        camada=linha["camada"],
                        vezes=int(linha["vezes"]),
                        porcao_g=float(linha["porcao_g"]),
                        rank=int(linha["rank"]) if linha["rank"] else None,
                    ))
        except (OSError, KeyError, TypeError, ValueError) as erro:
            raise CommandError(f"CSV da despensa inválido: {erro}") from erro

        if not entradas:
            raise CommandError("CSV da despensa vazio.")
        encontrados = set(Alimento.objects.filter(pk__in=classificacoes).values_list("pk", flat=True))
        faltantes = classificacoes.keys() - encontrados
        if faltantes:
            raise CommandError(f"{len(faltantes)} códigos da despensa não existem no catálogo.")

        AlimentoClassificacao.objects.bulk_create(
            [AlimentoClassificacao(alimento_id=codigo, **dados) for codigo, dados in classificacoes.items()],
            ignore_conflicts=True,
            batch_size=500,
        )
        DespensaPlanejador.objects.bulk_create(entradas, ignore_conflicts=True, batch_size=500)
        self.stdout.write(f"Despensa processada: {len(classificacoes)} códigos e {len(entradas)} entradas.")
