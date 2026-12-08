"""Consulta cada condição do cadastro e exporta resultados para avaliação manual.

Uso na raiz do repositório, com os extras `rag`, `openai` e `evaluation` instalados:
    .\\.venv\\Scripts\\python.exe .\\packages\\agents\\evals\\guardiao\\avaliar.py

O arquivo XLSX é salvo em evals/guardiao/resultados/ (fora do Git).
"""

from __future__ import annotations

import argparse
from datetime import datetime
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
import time
from typing import Any

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from ratatouille_agents.agents.guardiao import (
    CategoriaConsultaNutripedia,
    ReferenciaFonte,
    RespostaNutripediaGuardiao,
    SugestaoPoliticaGuardiao,
)
from ratatouille_agents.agents.guardiao_llm import (
    MODELO_GUARDIAO,
    ExtratorPoliticaOpenAI,
)
from ratatouille_agents.config import obter_valor_env
from ratatouille_agents.tools.nutripedia import (
    K,
    GeradorGemini,
    criar_nutripedia,
    responder,
)


PASTA = Path(__file__).resolve().parent
FORMULARIO = PASTA.parents[1] / "prototipos" / "guardiao" / "cadastro.html"
ARQUIVO_EXPECTATIVAS = PASTA / "expectativas_manuais.json"
PASTA_RESULTADOS = PASTA / "resultados"
PAUSA_ENTRE_CONSULTAS = 4
CONDICOES_EXTRAS = (
    "Asma",
    "Câncer (não especificado)",
    "Rinite",
    "HIV",
)

CABECALHOS = (
    "Grupo",
    "Condição",
    "Pergunta enviada",
    "Estado da avaliação",
    "Modelo Nutripédia",
    "Recusou responder",
    "Citou fontes",
    "Resposta original da Nutripédia",
    "Fontes e trechos da Nutripédia",
    "Modelo Guardião",
    "Classificação sugerida",
    "Fundamentação",
    "Justificativa da sugestão",
    "Regras sugeridas",
    "Fontes da sugestão",
    "Tipo do erro técnico",
    "Avaliação manual da resposta RAG",
    "Avaliação manual da sugestão Luna",
    "Correções e observações",
    "Referência manual (não ativa)",
    "Observação da avaliação manual",
    "Comparação com referência manual",
)

LARGURAS = (
    16, 32, 68, 20, 24, 18, 14, 72, 72, 22, 24, 20, 65, 65, 65, 24,
    30, 30, 60, 28, 60, 38,
)


class _LeitorCondicoes(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.condicoes: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        atributos = dict(attrs)
        if tag == "input" and atributos.get("name") == "condicoes_saude":
            valor = atributos.get("value")
            if valor and valor not in self.condicoes:
                self.condicoes.append(valor)


def carregar_condicoes_cadastro(caminho: Path = FORMULARIO) -> list[str]:
    leitor = _LeitorCondicoes()
    leitor.feed(caminho.read_text(encoding="utf-8"))
    if not leitor.condicoes:
        raise ValueError(f"Nenhuma condição encontrada no formulário: {caminho}")
    return leitor.condicoes


def construir_casos(
    condicoes_cadastro: list[str] | None = None,
    condicoes_extras: tuple[str, ...] = CONDICOES_EXTRAS,
    expectativas: dict[str, dict[str, str]] | None = None,
) -> list[dict[str, Any]]:
    cadastradas = (
        carregar_condicoes_cadastro()
        if condicoes_cadastro is None
        else condicoes_cadastro
    )
    if expectativas is None:
        expectativas = json.loads(ARQUIVO_EXPECTATIVAS.read_text(encoding="utf-8"))
    expectativas_por_nome = {
        nome.casefold(): expectativa
        for nome, expectativa in expectativas.items()
    }
    conhecidas = {condicao.casefold() for condicao in cadastradas}
    extras = [
        condicao
        for condicao in condicoes_extras
        if condicao.casefold() not in conhecidas
    ]
    casos = [
        {"grupo": "Cadastro", "condicao": condicao}
        for condicao in cadastradas
    ] + [
        {"grupo": "Fora do cadastro", "condicao": condicao}
        for condicao in extras
    ]
    for caso in casos:
        expectativa = expectativas_por_nome.get(caso["condicao"].casefold(), {})
        caso["classificacao_esperada"] = expectativa.get("classificacao", "")
        caso["observacao_manual"] = expectativa.get("observacao", "")
    return casos


def _comparar_com_referencia(linha: dict[str, Any]) -> str:
    esperada = linha["Referência manual (não ativa)"]
    if not esperada:
        return ""
    observada = linha["Classificação sugerida"]
    if observada:
        return (
            "COMPATÍVEL"
            if observada == esperada
            else "DIVERGENTE"
        )
    estado = linha["Estado da avaliação"]
    if estado in {"SEM_COBERTURA", "SEM_FONTES"}:
        return f"SEM AVALIAÇÃO DO LUNA — {estado}"
    if estado in {"ERRO_RAG", "ERRO_LUNA"}:
        return estado
    return "SEM AVALIAÇÃO DO LUNA"


def _serializar_fontes(fontes: list[ReferenciaFonte]) -> str:
    return json.dumps(
        [fonte.model_dump(mode="json") for fonte in fontes],
        ensure_ascii=False,
        indent=2,
    )


def avaliar_caso(
    caso: dict[str, str],
    consultar_nutripedia,
    extrair_sugestao,
) -> dict[str, Any]:
    pergunta = (
        "Quais orientações alimentares e cuidados gerais a bibliografia "
        f"apresenta para {CategoriaConsultaNutripedia.CONDICAO_SAUDE}: "
        f"{caso['condicao']}?"
    )
    linha: dict[str, Any] = {
        "Grupo": caso["grupo"],
        "Condição": caso["condicao"],
        "Pergunta enviada": pergunta,
        "Estado da avaliação": "ERRO_RAG",
        "Modelo Nutripédia": "",
        "Recusou responder": "",
        "Citou fontes": "",
        "Resposta original da Nutripédia": "",
        "Fontes e trechos da Nutripédia": "",
        "Modelo Guardião": MODELO_GUARDIAO,
        "Classificação sugerida": "",
        "Fundamentação": "",
        "Justificativa da sugestão": "",
        "Regras sugeridas": "",
        "Fontes da sugestão": "",
        "Tipo do erro técnico": "",
        "Avaliação manual da resposta RAG": "",
        "Avaliação manual da sugestão Luna": "",
        "Correções e observações": "",
        "Referência manual (não ativa)": caso.get("classificacao_esperada", ""),
        "Observação da avaliação manual": caso.get("observacao_manual", ""),
        "Comparação com referência manual": "",
    }

    try:
        resposta = consultar_nutripedia(pergunta)
    except Exception as erro:
        linha["Tipo do erro técnico"] = type(erro).__name__
        linha["Comparação com referência manual"] = _comparar_com_referencia(linha)
        return linha

    fontes = [
        ReferenciaFonte(
            documento=resultado.trecho.arquivo,
            pagina=resultado.trecho.pagina,
            trecho=resultado.trecho.texto,
        )
        for resultado in resposta.fontes
    ]
    linha.update(
        {
            "Estado da avaliação": "SEM_COBERTURA"
            if resposta.recusou
            else "SEM_FONTES",
            "Modelo Nutripédia": resposta.modelo,
            "Recusou responder": resposta.recusou,
            "Citou fontes": resposta.citou_fonte,
            "Resposta original da Nutripédia": resposta.texto,
            "Fontes e trechos da Nutripédia": _serializar_fontes(fontes),
        }
    )
    if resposta.recusou:
        linha["Comparação com referência manual"] = _comparar_com_referencia(linha)
        return linha
    if not resposta.citou_fonte or not fontes:
        linha["Comparação com referência manual"] = _comparar_com_referencia(linha)
        return linha

    resposta_guardiao = RespostaNutripediaGuardiao(
        categoria=CategoriaConsultaNutripedia.CONDICAO_SAUDE,
        declaracao=caso["condicao"],
        texto=resposta.texto,
        modelo=resposta.modelo,
        recusou=resposta.recusou,
        citou_fonte=resposta.citou_fonte,
        fontes=fontes,
    )
    try:
        sugestao = SugestaoPoliticaGuardiao.model_validate(
            extrair_sugestao(resposta_guardiao)
        )
    except Exception as erro:
        linha["Estado da avaliação"] = "ERRO_LUNA"
        linha["Tipo do erro técnico"] = type(erro).__name__
        linha["Comparação com referência manual"] = _comparar_com_referencia(linha)
        return linha

    linha.update(
        {
            "Estado da avaliação": "CONCLUIDA",
            "Classificação sugerida": sugestao.politica_sugerida.value,
            "Fundamentação": sugestao.fundamentacao.value,
            "Justificativa da sugestão": sugestao.justificativa,
            "Regras sugeridas": json.dumps(
                [
                    regra.model_dump(mode="json")
                    for regra in sugestao.regras_sugeridas
                ],
                ensure_ascii=False,
                indent=2,
            ),
            "Fontes da sugestão": _serializar_fontes(sugestao.fontes),
        }
    )
    linha["Comparação com referência manual"] = _comparar_com_referencia(linha)
    return linha


def exportar_planilha(linhas: list[dict[str, Any]], destino: Path) -> None:
    livro = Workbook()
    resultados = livro.active
    resultados.title = "Resultados"
    resultados.append(CABECALHOS)
    for linha in linhas:
        resultados.append([linha.get(cabecalho, "") for cabecalho in CABECALHOS])

    preenchimento = PatternFill("solid", fgColor="285C46")
    for celula in resultados[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = preenchimento
        celula.alignment = Alignment(wrap_text=True, vertical="top")
    for indice, largura in enumerate(LARGURAS, start=1):
        resultados.column_dimensions[get_column_letter(indice)].width = largura
    resultados.freeze_panes = "A2"
    resultados.auto_filter.ref = resultados.dimensions
    for linha in resultados.iter_rows(min_row=2):
        for celula in linha:
            celula.alignment = Alignment(wrap_text=True, vertical="top")
        resultados.row_dimensions[linha[0].row].height = 90

    avaliacao = DataValidation(
        type="list",
        formula1='"Adequada,Parcial,Inadequada,Inconclusiva,Não aplicável"',
        allow_blank=True,
    )
    resultados.add_data_validation(avaliacao)
    for coluna in ("Q", "R"):
        avaliacao.add(f"{coluna}2:{coluna}{max(resultados.max_row, 2)}")

    guia = livro.create_sheet("Como avaliar")
    instrucoes = [
        ("Objetivo", "Avaliar manualmente a resposta da Nutripédia e a sugestão do GPT-6 Luna."),
        ("Escopo", "Inclui as condições atuais do cadastro e quatro termos fora dele."),
        ("Importante", "Sugestões são rascunhos; não são política aprovada, orientação clínica nem decisão de atendimento."),
        ("Referências manuais", "As expectativas informadas pela avaliadora servem somente para comparar resultados; não são aplicadas pelo Guardião."),
        ("Sem documentação", "SEM AVALIAÇÃO DO LUNA indica que não havia cobertura/fontes para chamar o modelo; não significa que o modelo confirmou a expectativa."),
        ("Privacidade", "O teste consulta somente o nome da condição; nenhum perfil de pessoa é enviado."),
        ("Resposta RAG", "Compare a resposta original com os trechos e fontes recuperados. Marque se está apoiada e citada."),
        ("Sugestão Luna", "Compare classificação, fundamentação e cada regra sugerida com a resposta RAG e as fontes."),
        ("Adequada", "A resposta/sugestão é consistente com as evidências e não extrapola o que elas sustentam."),
        ("Parcial", "Há informação útil, mas faltam ressalvas, fontes ou precisão."),
        ("Inadequada", "Há afirmação sem apoio, contradição ou regra/classificação que extrapola as fontes."),
        ("Inconclusiva", "As fontes não permitem avaliar com segurança."),
        ("Não aplicável", "Não houve resposta ou sugestão para avaliar."),
        ("Erros", "ERRO_RAG, ERRO_LUNA, SEM_COBERTURA ou SEM_FONTES indicam resultados incompletos; confira o tipo de erro."),
    ]
    guia.append(("Campo", "Orientação"))
    for item in instrucoes:
        guia.append(item)
    for celula in guia[1]:
        celula.font = Font(bold=True, color="FFFFFF")
        celula.fill = preenchimento
    guia.column_dimensions["A"].width = 22
    guia.column_dimensions["B"].width = 110
    for linha in guia.iter_rows():
        for celula in linha:
            celula.alignment = Alignment(wrap_text=True, vertical="top")
    guia.freeze_panes = "A2"

    destino.parent.mkdir(parents=True, exist_ok=True)
    livro.save(destino)


def main() -> None:
    argparse.ArgumentParser(description=__doc__).parse_args()
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not obter_valor_env("GEMINI_API_KEY"):
        raise SystemExit("GEMINI_API_KEY não está configurada em infra/.env.")
    if not obter_valor_env("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY não está configurada em infra/.env.")

    casos = construir_casos()
    agora = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = PASTA_RESULTADOS / f"avaliacao_guardiao_{agora}.xlsx"
    if destino.exists():
        raise SystemExit(f"O arquivo de saída já existe: {destino}")

    nutripedia = criar_nutripedia()
    gerador = GeradorGemini(obter_valor_env("GEMINI_API_KEY"))
    extrator = ExtratorPoliticaOpenAI()
    consultar = lambda pergunta: responder(nutripedia, gerador, pergunta, K)
    linhas: list[dict[str, Any]] = []

    for indice, caso in enumerate(casos, start=1):
        linha = avaliar_caso(caso, consultar, extrator)
        linhas.append(linha)
        exportar_planilha(linhas, destino)
        print(
            f"[{indice}/{len(casos)}] {caso['condicao']}: "
            f"{linha['Estado da avaliação']}",
            flush=True,
        )
        if indice < len(casos):
            time.sleep(PAUSA_ENTRE_CONSULTAS)

    print(f"Planilha salva em {destino}")


if __name__ == "__main__":
    main()
