"""Consulta declarações do Guardião e registra sugestões para avaliação manual.

Uso na raiz do repositório, com os extras `rag`, `openai` e `evaluation` instalados:
    .\\.venv\\Scripts\\python.exe .\\packages\\agents\\evals\\guardiao\\avaliar.py

O XLSX é salvo em evals/guardiao/resultados/ (fora do Git). Com --matriz, as colunas de
sugestão da matriz editável são atualizadas sem alterar as decisões aprovadas.
"""

from __future__ import annotations

import argparse
import csv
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

from ratatouille_agents.agents.guardiao.guardiao import (
    CategoriaConsultaNutripedia,
    ReferenciaFonte,
    RespostaNutripediaGuardiao,
    SugestaoPoliticaGuardiao,
)
from ratatouille_agents.agents.guardiao.guardiao_llm import (
    MODELO_GUARDIAO,
    ExtratorPoliticaOpenAI,
)
from ratatouille_agents.agents.guardiao.config import obter_valor_env
from ratatouille_agents.agents.guardiao.nutripedia import (
    K,
    GeradorGemini,
    criar_nutripedia,
    responder,
)


PASTA = Path(__file__).resolve().parent
FORMULARIO = PASTA.parents[1] / "tests" / "fixtures" / "cadastro.html"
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
    "Categoria",
)

LARGURAS = (
    16, 32, 68, 20, 24, 18, 14, 72, 72, 22, 24, 20, 65, 65, 65, 24,
    30, 30, 60, 28, 60, 38, 22,
)

ARQUIVO_MATRIZ = PASTA / "matriz_politicas_guardiao.csv"
ROTULOS_ESTILO = {
    "onivora": "onívora",
    "semivegetariana": "semivegetariana",
    "vegetariana": "vegetariana",
    "ovolactovegetariana": "ovolactovegetariana",
    "lactovegetariana": "lactovegetariana",
    "vegana": "vegana",
    "pescetariana": "pescetariana",
    "mediterranea": "mediterrânea",
}
CATEGORIAS_MATRIZ = {
    "Alergia": CategoriaConsultaNutripedia.ALERGIA,
    "Intolerancia": CategoriaConsultaNutripedia.INTOLERANCIA,
    "Estilo alimentar": CategoriaConsultaNutripedia.ESTILO_ALIMENTAR,
    "Condicao de saude": CategoriaConsultaNutripedia.CONDICAO_SAUDE,
    "Condicao fora do cadastro": CategoriaConsultaNutripedia.CONDICAO_SAUDE,
}
CAMPOS_RESULTADO_MATRIZ = (
    "Estado da avaliação LLM",
    "Justificativa da sugestão LLM",
    "Regras sugeridas pela LLM",
    "Fontes da sugestão LLM",
    "Comparação com referência manual",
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


def construir_casos_matriz(
    caminho: Path = ARQUIVO_MATRIZ,
) -> list[dict[str, Any]]:
    casos: list[dict[str, Any]] = []
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=";")
        for indice, linha in enumerate(leitor):
            categoria_nome = linha.get("Categoria", "")
            categoria = CATEGORIAS_MATRIZ.get(categoria_nome)
            declaracao = linha.get("Declaracao do formulario", "").strip()
            if categoria is None:
                raise ValueError(
                    f"Categoria desconhecida na linha {indice + 2}: {categoria_nome}"
                )
            if not declaracao:
                raise ValueError(f"Declaração vazia na linha {indice + 2}")

            if categoria == CategoriaConsultaNutripedia.ESTILO_ALIMENTAR:
                declaracao = ROTULOS_ESTILO.get(declaracao, declaracao)
            elif declaracao == "Outra (texto livre)":
                declaracao = f"{categoria.value} não especificada (texto livre)"

            casos.append(
                {
                    "grupo": categoria_nome,
                    "condicao": declaracao,
                    "categoria": categoria,
                    "indice_matriz": indice,
                    "classificacao_esperada": linha.get(
                        "Expectativa manual anterior (nao ativa)", ""
                    ),
                    "observacao_manual": "",
                    "estado_avaliacao": linha.get(
                        "Estado da avaliação LLM", ""
                    ),
                }
            )
    if not casos:
        raise ValueError(f"Nenhuma declaração encontrada na matriz: {caminho}")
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
    categoria = caso.get(
        "categoria",
        CategoriaConsultaNutripedia.CONDICAO_SAUDE,
    )
    pergunta = (
        "Quais orientações alimentares e cuidados gerais a bibliografia "
        f"apresenta para {categoria.value}: "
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
        "Categoria": categoria.value,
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
        categoria=categoria,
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


def _fontes_resumidas(texto_json: str) -> str:
    if not texto_json:
        return ""
    fontes = json.loads(texto_json)
    descricoes = []
    for fonte in fontes:
        descricao = fonte["documento"]
        if fonte.get("pagina") is not None:
            descricao += f", p. {fonte['pagina']}"
        if descricao not in descricoes:
            descricoes.append(descricao)
    return "; ".join(descricoes)


def _regras_resumidas(texto_json: str) -> str:
    if not texto_json:
        return ""
    regras = json.loads(texto_json)
    linhas = []
    for regra in regras:
        fontes = _fontes_resumidas(
            json.dumps(regra.get("fontes", []), ensure_ascii=False)
        )
        linhas.append(
            f"{regra['descricao']}" + (f" [{fontes}]" if fontes else "")
        )
    return "\n".join(linhas)


def atualizar_matriz_csv(
    caso: dict[str, Any],
    resultado: dict[str, Any],
    caminho: Path = ARQUIVO_MATRIZ,
) -> None:
    with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
        leitor = csv.DictReader(arquivo, delimiter=";")
        campos = list(leitor.fieldnames or [])
        linhas = list(leitor)
    for campo in CAMPOS_RESULTADO_MATRIZ:
        if campo not in campos:
            campos.append(campo)
    indice = caso["indice_matriz"]
    if indice >= len(linhas):
        raise ValueError(f"A linha {indice + 2} da matriz não existe mais.")

    linha = linhas[indice]
    linha["Estado da avaliação LLM"] = resultado["Estado da avaliação"]
    linha["Sugestao LLM - politica"] = resultado["Classificação sugerida"]
    linha["Justificativa da sugestão LLM"] = resultado["Justificativa da sugestão"]
    linha["Regras sugeridas pela LLM"] = _regras_resumidas(
        resultado["Regras sugeridas"]
    )
    fontes_sugestao = resultado["Fontes da sugestão"]
    if not fontes_sugestao:
        fontes_sugestao = resultado["Fontes e trechos da Nutripédia"]
    linha["Fontes da sugestão LLM"] = _fontes_resumidas(fontes_sugestao)
    linha["Comparação com referência manual"] = resultado[
        "Comparação com referência manual"
    ]
    if not linha.get("Observacoes"):
        linha["Observacoes"] = (
            "IDs do Planejador não são gerados pelo extrator; exigem mapeamento "
            "e validação determinística."
        )

    temporario = caminho.with_suffix(".csv.tmp")
    with temporario.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(
            arquivo,
            fieldnames=campos,
            delimiter=";",
            extrasaction="ignore",
        )
        escritor.writeheader()
        escritor.writerows(linhas)
    temporario.replace(caminho)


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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--matriz",
        action="store_true",
        help="Avalia as declarações da matriz e atualiza apenas as colunas da LLM.",
    )
    parser.add_argument(
        "--limite",
        type=int,
        help="Limita o número de linhas da matriz a consultar (útil para retomada/teste).",
    )
    argumentos = parser.parse_args()
    if argumentos.limite is not None and argumentos.limite < 1:
        parser.error("--limite precisa ser maior que zero")
    if argumentos.limite is not None and not argumentos.matriz:
        parser.error("--limite só pode ser usado com --matriz")
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if not obter_valor_env("GEMINI_API_KEY"):
        raise SystemExit("GEMINI_API_KEY não está configurada em infra/.env.")
    if not obter_valor_env("OPENAI_API_KEY"):
        raise SystemExit("OPENAI_API_KEY não está configurada em infra/.env.")

    if argumentos.matriz:
        todos_casos = construir_casos_matriz()
        estados_concluidos = {"CONCLUIDA", "SEM_COBERTURA", "SEM_FONTES"}
        pendentes = [
            caso
            for caso in todos_casos
            if caso["estado_avaliacao"] not in estados_concluidos
        ]
        casos = pendentes
        if argumentos.limite is not None:
            casos = casos[:argumentos.limite]
        print(
            f"Matriz: {len(todos_casos) - len(pendentes)} já avaliadas, "
            f"{len(pendentes)} pendentes, {len(casos)} nesta execução.",
            flush=True,
        )
        if not casos:
            print("Nenhuma linha pendente para avaliar.")
            return
    else:
        casos = construir_casos()
    agora = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = PASTA_RESULTADOS / f"avaliacao_guardiao_{agora}.xlsx"
    if not argumentos.matriz and destino.exists():
        raise SystemExit(f"O arquivo de saída já existe: {destino}")

    nutripedia = criar_nutripedia()
    if argumentos.matriz:
        gerador = GeradorGemini(
            obter_valor_env("GEMINI_API_KEY"),
            modelos=(
                "gemini-3.5-flash-lite",
                "gemini-3.1-flash-lite",
                "gemini-3.5-flash",
            ),
            tentativas=1,
            pausa=0,
        )
    else:
        gerador = GeradorGemini(obter_valor_env("GEMINI_API_KEY"))
    extrator = ExtratorPoliticaOpenAI()
    consultar = lambda pergunta: responder(nutripedia, gerador, pergunta, K)
    linhas: list[dict[str, Any]] = []

    for indice, caso in enumerate(casos, start=1):
        linha = avaliar_caso(caso, consultar, extrator)
        linhas.append(linha)
        if argumentos.matriz:
            atualizar_matriz_csv(caso, linha)
        else:
            exportar_planilha(linhas, destino)
        print(
            f"[{indice}/{len(casos)}] {caso['categoria'].value if 'categoria' in caso else 'condição de saúde'} "
            f"{caso['condicao']}: "
            f"{linha['Estado da avaliação']}",
            flush=True,
        )
        if indice < len(casos):
            pausa = 2 if argumentos.matriz else PAUSA_ENTRE_CONSULTAS
            time.sleep(pausa)

    if argumentos.matriz:
        print(f"Matriz atualizada em {ARQUIVO_MATRIZ}")
    else:
        print(f"Planilha salva em {destino}")


if __name__ == "__main__":
    main()
