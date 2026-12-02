"""Teste manual do núcleo Python do Guardião pelo terminal."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import sys
from typing import Any

from pydantic import ValidationError

PASTA_AGENTS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PASTA_AGENTS / "src"))

from ratatouille_agents.agents.guardiao import (  # noqa: E402
    JustificativaGuardiao,
    PoliticaAtendimento,
    RespostaFichaRAG,
    ResultadoConsultaRAG,
    ResultadoGuardiao,
    consolidar_status,
    validar_cadastro,
)


def perguntar(texto: str, *, opcional: bool = False) -> str:
    while True:
        valor = input(f"{texto}{' (opcional)' if opcional else ''}: ").strip()
        if valor or opcional:
            return valor
        print("Este campo é obrigatório.")


def perguntar_lista(texto: str) -> list[str]:
    valor = perguntar(f"{texto} (separe por vírgulas)", opcional=True)
    return [item.strip() for item in valor.split(",") if item.strip()]


def perguntar_sim_nao(texto: str) -> bool:
    while True:
        valor = input(f"{texto} [s/N]: ").strip().lower()
        if valor in ("", "n", "nao", "não"):
            return False
        if valor in ("s", "sim"):
            return True
        print("Responda s ou n.")


def perguntar_resposta_rag() -> tuple[RespostaFichaRAG | None, bool]:
    print("\nSimulação opcional da resposta do RAG:")
    print("  0. Não consultar")
    print("  1. Ficha encontrada: ATENDE")
    print("  2. Ficha encontrada: NAO_ATENDE")
    print("  3. Busca ambígua")
    print("  4. Ficha não encontrada")
    print("  5. Consulta incompleta")
    print("  6. RAG indisponível")
    print("  7. Consulta necessária, mas sem resposta")

    while True:
        escolha = input("Escolha [0]: ").strip() or "0"
        if escolha in {"0", "1", "2", "3", "4", "5", "6", "7"}:
            break
        print("Escolha um número entre 0 e 7.")

    if escolha == "0":
        return None, False
    if escolha == "7":
        return None, True

    resultados = {
        "1": ResultadoConsultaRAG.ENCONTRADA,
        "2": ResultadoConsultaRAG.ENCONTRADA,
        "3": ResultadoConsultaRAG.AMBIGUA,
        "4": ResultadoConsultaRAG.NAO_ENCONTRADA,
        "5": ResultadoConsultaRAG.INCOMPLETA,
        "6": ResultadoConsultaRAG.INDISPONIVEL,
    }
    resultado = resultados[escolha]
    if resultado != ResultadoConsultaRAG.ENCONTRADA:
        return RespostaFichaRAG(resultado_consulta=resultado), True

    politica = (
        PoliticaAtendimento.ATENDE
        if escolha == "1"
        else PoliticaAtendimento.NAO_ATENDE
    )
    ficha_id = perguntar("ID fictício da ficha", opcional=True) or "ficha_teste"
    resposta = RespostaFichaRAG(
        resultado_consulta=ResultadoConsultaRAG.ENCONTRADA,
        categoria="condicao",
        ficha_id=ficha_id,
        politica_atendimento=politica,
        justificativa_politica="Política inserida manualmente para esta simulação.",
        referencia_politica=f"politica:{ficha_id}",
        versao_ficha="teste-manual",
    )
    return resposta, True


def coletar_cadastro() -> dict[str, Any]:
    print("Informe dados fictícios para testar o cadastro.")
    print("Use data AAAA-MM-DD, altura em cm e os códigos listados abaixo.\n")
    print(
        "Estilos: onivora, semivegetariana, ovolactovegetariana, "
        "lactovegetariana, vegana, pescetariana, mediterranea"
    )
    print(
        "Refeições: cafe_da_manha, lanche_da_manha, almoco, "
        "lanche_da_tarde, jantar, ceia\n"
    )
    return {
        "nome": perguntar("Nome", opcional=True) or None,
        "pronome": perguntar("Pronome", opcional=True) or None,
        "data_nascimento": perguntar("Data de nascimento (AAAA-MM-DD)"),
        "regiao": perguntar("Região"),
        "altura_cm": perguntar("Altura em cm"),
        "peso_kg": perguntar("Peso em kg"),
        "sexo_biologico": perguntar("Sexo biológico"),
        "atividade_pal": perguntar("Atividade PAL (1.40 a 2.40)"),
        "estilo_alimentar": perguntar("Estilo alimentar"),
        "alergias": perguntar_lista("Alergias"),
        "intolerancias": perguntar_lista("Intolerâncias"),
        "condicoes_saude": perguntar_lista("Condições de saúde"),
        "refeicoes": perguntar_lista("Refeições"),
        "nao_gosta": perguntar("Alimentos de que não gosta", opcional=True),
    }


def main() -> int:
    print("=== Simulador manual do backend do Guardião ===")
    print("Sem chamadas a LLM, Nutripédia ou Planejador.\n")

    dados = coletar_cadastro()
    try:
        perfil = validar_cadastro(dados, data_referencia=date.today())
    except ValidationError as erro:
        print("\nCadastro inválido:")
        print(
            json.dumps(
                {
                    "erro": "CADASTRO_INVALIDO",
                    "detalhes": erro.errors(include_url=False),
                },
                ensure_ascii=False,
                indent=2,
                default=str,
            )
        )
        return 1

    print("\nCadastro validado.")
    resposta_rag, consulta_rag_necessaria = perguntar_resposta_rag()
    sinais = {
        "bloqueio_deterministico": perguntar_sim_nao(
            "Simular bloqueio determinístico"
        ),
        "resposta_rag": resposta_rag,
        "consulta_rag_necessaria": consulta_rag_necessaria,
        "risco_novo_nao_resolvido": perguntar_sim_nao(
            "Simular risco novo não resolvido"
        ),
        "pendencias_abertas": perguntar_sim_nao(
            "Simular pendências abertas"
        ),
        "requer_cuidados": perguntar_sim_nao(
            "Simular necessidade de cuidados"
        ),
    }
    status = consolidar_status(**sinais)
    resultado = ResultadoGuardiao(
        perfil_validado=perfil,
        status_atendimento=status,
        justificativa=JustificativaGuardiao(
            resumo=(
                "Status consolidado pelo núcleo do Guardião com os sinais "
                "inseridos manualmente neste teste."
            )
        ),
    )
    saida = {
        "sinais_simulados": {
            "bloqueio_deterministico": sinais["bloqueio_deterministico"],
            "resposta_rag": (
                resposta_rag.model_dump(mode="json") if resposta_rag is not None else None
            ),
            "consulta_rag_necessaria": consulta_rag_necessaria,
            "risco_novo_nao_resolvido": sinais["risco_novo_nao_resolvido"],
            "pendencias_abertas": sinais["pendencias_abertas"],
            "requer_cuidados": sinais["requer_cuidados"],
        },
        "resultado_guardiao": resultado.model_dump(mode="json"),
    }
    print("\nSaída JSON:")
    print(json.dumps(saida, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
