"""Contratos independentes de provedor para as operações permitidas do agente."""
from copy import deepcopy
from .regras_nutricionais.classificador_alimentos import GRUPOS_REFEICAO

REFEICAO = {"type": "string", "enum": list(GRUPOS_REFEICAO)}
POLITICA = {"type": "string", "enum": ["bandit", "fixa", "aleatoria"]}
POSICAO = {"type": "integer", "minimum": 0, "maximum": 2}
GRUPO = {"type": "string", "enum": ["proteina", "carboidrato", "leguminosa", "legumes", "fruta"]}


def _contrato(descricao: str, propriedades: dict, obrigatorios=()) -> dict:
    return {
        "description": descricao,
        "parameters": {
            "type": "object", "properties": propriedades,
            "required": list(obrigatorios), "additionalProperties": False,
        },
    }


CONTRATOS = {
    "metas": _contrato("Consultar metas nutricionais do perfil.", {}),
    "dia": _contrato("Gerar opções para todas as refeições do dia.", {"politica": POLITICA}),
    "opcoes": _contrato("Gerar opções seguras para uma refeição.", {
        "refeicao": REFEICAO, "politica": POLITICA,
    }, ["refeicao"]),
    "escolher": _contrato("Registrar escolha explícita entre as opções exibidas.", {
        "refeicao": REFEICAO, "posicao": POSICAO,
    }, ["refeicao", "posicao"]),
    "substitutos": _contrato("Consultar substitutos revalidados pelo motor nutricional.", {
        "refeicao": REFEICAO, "posicao": POSICAO, "grupo": GRUPO,
        "n": {"type": "integer", "minimum": 1, "maximum": 20},
    }, ["refeicao", "posicao", "grupo"]),
    "trocar": _contrato("Trocar ingrediente e revalidar antes de alterar a opção.", {
        "refeicao": REFEICAO, "posicao": POSICAO, "grupo": GRUPO,
        "codigo_novo": {"type": "string", "minLength": 1},
    }, ["refeicao", "posicao", "grupo", "codigo_novo"]),
    "estado": _contrato("Exportar apenas o aprendizado LinUCB; não é uma sessão completa.", {}),
    "explicar": _contrato("Explicar as preferências aprendidas para uma refeição.", {
        "refeicao": REFEICAO,
    }, ["refeicao"]),
    "novo_dia": _contrato("Mudar o dia, limpar opções exibidas e preservar aprendizado.", {
        "data": {"type": "string", "format": "date"},
    }),
}


def listar_ferramentas() -> list[dict]:
    return [{"name": nome, **deepcopy(contrato)} for nome, contrato in CONTRATOS.items()]
