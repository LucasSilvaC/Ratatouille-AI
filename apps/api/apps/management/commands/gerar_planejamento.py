"""Gera um planejamento JSON com o catálogo do PostgreSQL."""

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from ...foods.despensa import carregar_despensa


PERFIL_DE_TESTE = {
    "dados_dri": {
        "sexo": "F", "idade": 30, "altura_cm": 163, "peso_kg": 62, "atividade": "pouco_ativo",
    },
    "regiao": "Sudeste",
    "restricoes": ["alergia_leite"],
}


class Command(BaseCommand):
    help = "Gera uma refeição ou um dia de planejamento em JSON usando o catálogo do banco."

    def add_arguments(self, parser):
        parser.add_argument(
            "--refeicao", choices=("cafe_da_manha", "almoco", "lanche", "jantar", "dia"), default="almoco",
        )
        parser.add_argument("--entrada", type=Path, help="Arquivo JSON de perfil. Por padrão usa o perfil de teste.")

    def handle(self, *args, refeicao, entrada, **options):
        try:
            import pandas as pd
            from jsonschema import ValidationError
            from ratatouille_agents.agents.planejador import Planejador
            from ratatouille_agents.agents.planejador.executor import validar_entrada_planejador
            from ratatouille_agents.agents.planejador.serializacao import para_json
        except ImportError as erro:
            raise CommandError("Instale packages/agents/agent-planejador no ambiente Python da API.") from erro

        try:
            perfil = PERFIL_DE_TESTE if entrada is None else json.loads(entrada.read_text(encoding="utf-8-sig"))
            if not isinstance(perfil, dict):
                raise ValueError("A entrada precisa ser um objeto JSON.")
            validar_entrada_planejador(perfil)
            catalogo = pd.DataFrame(carregar_despensa())
            planejador = Planejador.da_entrada(perfil, despensa=catalogo, variar=False)
            plano = planejador.dia() if refeicao == "dia" else planejador.opcoes(refeicao)
            saida = para_json(plano)
        except ValidationError as erro:
            raise CommandError("Perfil inválido; consulte o schema do Planejador.") from erro
        except (OSError, ValueError) as erro:
            raise CommandError(str(erro)) from erro
        self.stdout.write(saida)
