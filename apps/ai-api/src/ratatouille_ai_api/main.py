"""As tarefas do Montador/Planejador por HTTP, para o agente com LLM (packages/montador-agent) chamar.

Cada pessoa tem uma sessão: um Planejador criado a partir do JSON de entrada (o mesmo do schema
entrada_planejador.schema.json). As rotas são as tarefas que o agente pode puxar:

  POST /montador/sessoes                       cria a sessão (entrada + data opcional)
  POST /montador/sessoes/guardiao              cria a sessão a partir de ResultadoGuardiao validado
  POST /montador/sessoes/cadastro              fluxo completo: cadastro → Guardião → adaptador → Planejador
  GET  /montador/diagnostico                   qual matriz, quais fichas e se o RAG está ligado (para a demo)
  POST /montador/sessoes/{id}/opcoes           as 3 opções de uma refeição
  POST /montador/sessoes/{id}/dia              as 3 opções de todas as refeições do dia
  POST /montador/sessoes/{id}/resumo-dia       quantos alimentos diferentes e de quantos grupos (refeições escolhidas)
  POST /montador/sessoes/{id}/substitutos      alimentos parecidos com um item, pelo mapa SOM
  POST /montador/sessoes/{id}/trocar           troca um item por um dos substitutos
  POST /montador/sessoes/{id}/escolher         registra a opção escolhida (o Avaliador aprende)
  POST /montador/sessoes/{id}/explicar         o que o Avaliador aprendeu sobre a pessoa
  POST /montador/sessoes/{id}/novo-dia         passa para o dia seguinte (novos alimentos sorteados)
  POST /montador/sessoes/{id}/evitar           a pessoa pediu para não ver mais um alimento (sai de tudo)
  POST /montador/sessoes/{id}/ver-menos        a pessoa gosta pouco de um alimento (continua, aparece menos)
  GET  /montador/sessoes/{id}/estado           o estado do bandit (A e b) e os pedidos da conversa, por usuário

Contrato Guardião → Planejador (packages/agents/docs/contrato-guardiao-planejador.md):
  * a entrada só aceita os campos do schema (nome, dados_dri, regiao, restricoes, nao_misturar, nao_gosta,
    avisos); restrições são IDs fixos e um ID desconhecido dá 422 (nada é ignorado em silêncio);
  * dados_dri aceita o PAL contínuo do Guardião (`pal`, 1,40 a 2,40) e idade a partir de 18 anos;
  * os `avisos` do Guardião (ex.: contaminação cruzada) não filtram alimentos: voltam em TODA resposta de
    opções (`avisos`), separados dos avisos da calculadora (`avisos_metas`), para o agente sempre mostrar;
  * se uma refeição não tem opção que respeite as restrições, a resposta é explícita
    (sem_opcoes_seguras=true, opcoes=[]): nenhuma restrição é relaxada;
  * as trocas (substitutos/trocar) reaplicam as mesmas restrições;
  * `ingredientes_excluidos` do Guardião ({"identificador", "motivo"?, "fonte"?}) saem como uma restrição;
  * `criterios_excluidos` do Guardião ({"criterio": frituras | ultraprocessados | embutidos, "motivo"?, "fonte"?})
    também saem como restrição;
  * `faixas_macro` do Guardião (fichas revisadas: {"carboidrato_pct"?, "gordura_pct"?, "revisado_por", ...}) mudam
    as metas e as faixas do Montador; o Planejador usa a interseção de todas e nunca as relaxa (sem combinação que
    caiba, a refeição volta com sem_opcoes_seguras); faixa fora da AMDR ou fichas incompatíveis dão 422;
  * toda resposta de opções traz `preferencias` (o que está sendo evitado, com origem e motivo, os critérios
    excluídos e o que aparece menos) e `metas_macro` (faixas e metas em uso e de onde vieram).
  O Guardião só cria a sessão quando o status permite o planejamento (não chamar com política bloqueada,
  risco pendente ou alergênico não resolvido).

  `/montador/sessoes/guardiao` aplica esse bloqueio e exige políticas ATENDE aprovadas. A rota
  `/montador/sessoes` continua aceitando entradas diretas para testes do Planejador e não substitui
  essa validação.

Visão para o usuário (?visao=usuario em /opcoes, /dia e /trocar): sem números de nutrientes, gramas, metas
nem notas. Cada opção traz os alimentos e `para_usuario` (grupos alimentares, fontes vegetais e animais, até 3
vitaminas e minerais de que a refeição é fonte, o pratinho de referência no almoço e no jantar, e a mensagem
pronta). As contas continuam por dentro; a visão completa (padrão) segue para depuração e para a bancada.

Nenhuma rota decide alimento por conta própria: tudo vem do Planejador. As sessões ficam em memória
(um processo). Com RATATOUILLE_MLOPS_DIR definida (ver mlops.py), o estado do bandit é salvo por pessoa
(chave_pessoa) a cada escolha e recuperado na próxima sessão dela, e cada passo vira um evento. GET /versoes
diz com que matriz, fichas, dados e modelos a API está rodando; GET /metricas, como ela está indo.
"""

import json
import os
import time
import uuid
from datetime import date
from decimal import Decimal
from typing import Literal

import numpy as np
from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, Field, field_validator
from ratatouille_agents.agents.guardiao import CadastroGuardiao, ResultadoGuardiao
from ratatouille_recommendation.dri import ForaDoEscopo
from ratatouille_recommendation.planejador import Planejador
from ratatouille_recommendation.restricoes import EntradaInvalida

from ratatouille_ai_api import integracao_guardiao, mlops
from ratatouille_ai_api.integracao_guardiao import criar_planejador_do_guardiao

Refeicao = Literal["cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar"]
Grupo = Literal["proteina", "carboidrato", "leguminosa", "legumes", "verduras", "fruta"]
Regiao = Literal["Brasil", "Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
Visao = Literal["completa", "usuario"]
Posicao = Field(ge=0, le=2, description="0, 1 ou 2: a opção entre as 3 mostradas")

app = FastAPI(title="RatatouilleAI — API de IA", version="0.1.0")
SESSOES: dict[str, Planejador] = {}
SESSOES_MLOPS: dict[str, dict] = {}       # sessão -> pseudônimo da pessoa e id das versões
MAX_SESSOES = int(os.getenv("AI_API_MAX_SESSOES", "500"))


class NovaSessao(BaseModel):
    entrada: dict = Field(description="JSON de entrada do Planejador, como o Guardião envia (contrato "
                                      "Guardião → Planejador): dados_dri, regiao, restricoes, avisos...")
    data: date | None = None
    chave_pessoa: str | None = Field(None, description="ID estável do usuário (semente do sorteio)")
    estado_bandit: dict | None = Field(None, description="o que /estado devolveu numa sessão anterior")


class NovaSessaoGuardiao(BaseModel):
    resultado_guardiao: ResultadoGuardiao
    data: date | None = None
    chave_pessoa: str | None = Field(None, description="ID estável do usuário (semente do sorteio)")
    estado_bandit: dict | None = Field(None, description="o que /estado devolveu numa sessão anterior")

    @field_validator("resultado_guardiao", mode="before")
    @classmethod
    def validar_perfil_serializado(cls, valor):
        if not isinstance(valor, dict):
            return valor
        resultado = dict(valor)
        perfil_serializado = resultado.get("perfil_validado")
        if not isinstance(perfil_serializado, dict):
            return resultado

        perfil_dados = dict(perfil_serializado)
        imc_serializado = perfil_dados.pop("imc", None)
        faixa_serializada = perfil_dados.pop("faixa_imc", None)
        perfil = CadastroGuardiao.model_validate(perfil_dados)
        if imc_serializado is not None and Decimal(str(imc_serializado)) != perfil.imc:
            raise ValueError("imc serializado não corresponde ao cadastro validado")
        if faixa_serializada is not None and faixa_serializada != perfil.faixa_imc.value:
            raise ValueError("faixa_imc serializada não corresponde ao cadastro validado")
        resultado["perfil_validado"] = perfil_dados
        return resultado


class NovaSessaoCadastro(BaseModel):
    cadastro: dict = Field(description="o cadastro como o formulário envia (CadastroGuardiao)")
    regiao_origem: Regiao | None = Field(None, description="região de origem da pessoa (opcional): as opções "
                                                           "cruzam os alimentos da região atual e da de origem")
    data: date | None = None
    chave_pessoa: str | None = Field(None, description="ID estável do usuário (semente do sorteio)")
    estado_bandit: dict | None = Field(None, description="o que /estado devolveu numa sessão anterior")


class PedidoRefeicao(BaseModel):
    refeicao: Refeicao


class PedidoItem(BaseModel):
    refeicao: Refeicao
    posicao: int = Posicao
    grupo: Grupo


class PedidoSubstitutos(PedidoItem):
    n: int = Field(5, ge=1, le=10)


class PedidoTroca(PedidoItem):
    codigo_novo: str = Field(description="código TBCA de um dos substitutos")


class PedidoEscolha(BaseModel):
    refeicao: Refeicao
    posicao: int = Posicao


class PedidoAlimento(BaseModel):
    termo: str = Field(min_length=2, max_length=40, description="o alimento como a pessoa falou, ex.: limão")


class PedidoNovoDia(BaseModel):
    data: date | None = None


def _json(x):
    """Converte o que o Planejador devolve (tipos do numpy e do pandas) em JSON puro. Valores que faltam na
    TBCA (NaN) e infinitos viram null: o JSON não tem NaN, e a resposta quebraria com erro 500."""
    def padrao(o):
        if isinstance(o, np.generic):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (date,)):
            return o.isoformat()
        return str(o)
    return json.loads(json.dumps(x, default=padrao), parse_constant=lambda _: None)


def _sessao(sessao_id: str) -> Planejador:
    if sessao_id not in SESSOES:
        raise HTTPException(404, "sessão não encontrada: crie outra em POST /montador/sessoes")
    return SESSOES[sessao_id]


def _executar(f):
    """Erros de entrada do Planejador viram 422 com a mensagem dele (o agente lê e corrige o pedido).
    ForaDoEscopo (menor de 18 anos, gestante, lactante) também é 422, com o encaminhamento na mensagem."""
    try:
        return _json(f())
    except (ForaDoEscopo, ValueError, KeyError, IndexError, EntradaInvalida) as e:
        raise HTTPException(422, str(e).strip("'\"")) from e


def _avisos(p: Planejador) -> dict:
    """O que acompanha toda resposta de opções: os avisos do Guardião e os da calculadora, separados, e os
    pedidos em vigor (o que está sendo evitado e o que aparece menos) e as faixas de macronutrientes em uso."""
    return {"avisos": p.avisos, "avisos_metas": p.metas.get("avisos", []), "preferencias": p.preferencias(),
            "metas_macro": p.metas_macro()}


@app.middleware("http")
async def _medir(request: Request, call_next):
    """Tempo e status de cada requisição, pela rota (sem o id da sessão), nas métricas e nos eventos."""
    inicio = time.perf_counter()
    resposta = await call_next(request)
    rota_ = request.scope.get("route")
    rota = f"{request.method} {getattr(rota_, 'path', request.url.path)}"
    ms = (time.perf_counter() - inicio) * 1000
    mlops.METRICAS.requisicao(rota, resposta.status_code, ms)
    if rota.split()[1] not in {"/health", "/metricas", "/versoes"}:
        mlops.registrar("requisicao", rota=rota, status=resposta.status_code, ms=round(ms, 1))
    return resposta


def _versoes() -> dict:
    return mlops.versoes(integracao_guardiao._caminho_matriz(), integracao_guardiao._pasta_fichas())


def _estado_inicial(chave_pessoa: str | None, estado_bandit: dict | None) -> tuple[dict | None, bool]:
    """O estado pedido, ou o salvo da pessoa (se houver); e se veio do disco."""
    if estado_bandit is not None:
        return estado_bandit, False
    salvo = mlops.carregar_estado(mlops.pseudonimo(chave_pessoa))
    return salvo, salvo is not None


def _guardar_sessao(p: Planejador, rota: str, chave_pessoa: str | None, recuperado: bool) -> dict:
    """Guarda a sessão (descartando a mais antiga no limite) e registra a criação. Devolve sessao_id e versões."""
    if len(SESSOES) >= MAX_SESSOES:
        antiga = next(iter(SESSOES))
        SESSOES.pop(antiga)
        SESSOES_MLOPS.pop(antiga, None)
    sessao_id = uuid.uuid4().hex
    versao = _versoes()["id"]
    pessoa = mlops.pseudonimo(chave_pessoa)
    SESSOES[sessao_id] = p
    SESSOES_MLOPS[sessao_id] = {"pessoa": pessoa, "versao": versao}
    if recuperado:
        mlops.METRICAS.contar("estados_recuperados")
    mlops.registrar("sessao_criada", rota=rota, sessao=sessao_id, pessoa=pessoa, versao=versao,
                    estado_recuperado=recuperado, n_refeicoes=len(p.refeicoes))
    return {"sessao_id": sessao_id, "versao": versao, "estado_recuperado": recuperado}


def _registrar_mostradas(sessao_id: str, p: Planejador, sem_opcoes: dict[str, bool]) -> None:
    """sem_opcoes: refeição -> se a resposta veio sem opção segura (aí p.mostradas ainda tem as anteriores)."""
    meta = SESSOES_MLOPS.get(sessao_id, {})
    for refeicao, vazia in sem_opcoes.items():
        mlops.METRICAS.contar("refeicoes_mostradas")
        tabela = p.mostradas.get(refeicao)
        if vazia or tabela is None or len(tabela) == 0:
            mlops.METRICAS.contar("sem_opcoes")
            mlops.registrar("sem_opcao_segura", sessao=sessao_id, pessoa=meta.get("pessoa"),
                            versao=meta.get("versao"), refeicao=refeicao, data=p.data.isoformat())
            continue
        mlops.registrar("opcoes_mostradas", sessao=sessao_id, pessoa=meta.get("pessoa"),
                        versao=meta.get("versao"), refeicao=refeicao, data=p.data.isoformat(),
                        **mlops.resumo_mostradas(tabela))


def _salvar_estado(sessao_id: str, p: Planejador) -> None:
    mlops.salvar_estado(SESSOES_MLOPS.get(sessao_id, {}).get("pessoa"), p.estado())


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/versoes")
def versoes():
    """Com que matriz, fichas, dados do Planejador e modelos a API está rodando (hashes e nomes)."""
    return _versoes()


@app.get("/metricas")
def metricas():
    """Contadores desde que a API subiu: requisições e tempos por rota, status do Guardião, refeições
    mostradas e sem opção segura, escolhas por posição, quantas foram a opção de maior nota do Avaliador e estados recuperados."""
    return mlops.METRICAS.resumo()


@app.post("/montador/sessoes")
def criar_sessao(pedido: NovaSessao):
    def criar():
        estado_bandit, recuperado = _estado_inicial(pedido.chave_pessoa, pedido.estado_bandit)
        p = Planejador.da_entrada(pedido.entrada, data=pedido.data, chave_pessoa=pedido.chave_pessoa,
                                  estado_bandit=estado_bandit)
        return {**_guardar_sessao(p, "direta", pedido.chave_pessoa, recuperado), "data": p.data, "refeicoes": p.refeicoes,
                "energia_dia_kcal": p.metas["dia"]["energia_kcal"], "metodo_energia": p.metas["metodo"],
                "restricoes": sorted(p.avaliador.restricoes), **_avisos(p)}
    return _executar(criar)


@app.post("/montador/sessoes/guardiao")
def criar_sessao_do_guardiao(pedido: NovaSessaoGuardiao):
    def criar():
        if pedido.resultado_guardiao.regras_operacionais:
            raise HTTPException(
                422,
                "regras operacionais com fontes so podem ser geradas no fluxo interno do Guardiao",
            )
        estado_bandit, recuperado = _estado_inicial(pedido.chave_pessoa, pedido.estado_bandit)
        p = criar_planejador_do_guardiao(
            pedido.resultado_guardiao,
            data=pedido.data,
            chave_pessoa=pedido.chave_pessoa,
            estado_bandit=estado_bandit,
        )
        return {**_guardar_sessao(p, "guardiao", pedido.chave_pessoa, recuperado), "data": p.data, "refeicoes": p.refeicoes,
                "energia_dia_kcal": p.metas["dia"]["energia_kcal"], "metodo_energia": p.metas["metodo"],
                "restricoes": sorted(p.avaliador.restricoes), **_avisos(p)}
    return _executar(criar)


_CONSULTOR_NUTRIPEDIA = None


def _rag_ligado() -> bool:
    return os.getenv("RATATOUILLE_RAG") == "1"


def _consultor_nutripedia():
    """Com RATATOUILLE_RAG=1, a função que consulta a Nutripédia (busca nas fichas e PDFs + resposta do
    Gemini). Carregada uma vez só: o modelo de embeddings e o índice demoram. Sem a variável, None (o
    Guardião não consulta nada). O RAG só anexa evidências ao resultado: não libera nem bloqueia nada."""
    global _CONSULTOR_NUTRIPEDIA
    if not _rag_ligado():
        return None
    if _CONSULTOR_NUTRIPEDIA is None:
        try:
            from ratatouille_agents.tools.nutripedia import (
                GeradorGemini,
                criar_nutripedia,
                responder,
            )
            from ratatouille_agents.tools.nutripedia.config import obter_chave_gemini
        except ImportError as erro:
            raise HTTPException(503, "RATATOUILLE_RAG=1, mas as dependências do RAG não estão instaladas: "
                                     "rode `uv sync --extra rag` em packages/agents") from erro
        chave = obter_chave_gemini()
        if not chave:
            raise HTTPException(503, "RATATOUILLE_RAG=1, mas GEMINI_API_KEY não está definida no ambiente")
        nutripedia, gerador = criar_nutripedia(), GeradorGemini(chave)
        _CONSULTOR_NUTRIPEDIA = lambda consulta: responder(nutripedia, gerador, consulta)
    return _CONSULTOR_NUTRIPEDIA


def _respostas_rag(resultado) -> list[dict]:
    return [r.model_dump(mode="json") for r in resultado.respostas_nutripedia]


@app.get("/montador/diagnostico")
def diagnostico():
    """Como esta API está configurada: qual matriz de políticas e qual pasta de fichas ela lê, se a matriz é
    a de teste, se o RAG está ligado e as declarações da matriz com o estado de cada uma. Não expõe chaves."""
    caminho = integracao_guardiao._caminho_matriz()
    declaracoes = []
    try:
        import csv
        with caminho.open(encoding="utf-8-sig", newline="") as arquivo:
            for linha in csv.DictReader(arquivo, delimiter=";"):
                declaracoes.append({"categoria": (linha.get("Categoria") or "").strip(),
                                    "declaracao": (linha.get("Declaracao do formulario") or "").strip(),
                                    "estado": (linha.get("Estado da revisao") or "").strip(),
                                    "ficha": (linha.get("Ficha aprovada") or "").strip() or None})
    except OSError:
        pass
    return {"matriz_politicas": caminho.name,
            "matriz_de_teste": bool(os.getenv("RATATOUILLE_MATRIZ_POLITICAS")),
            "fichas": integracao_guardiao._pasta_fichas().name if os.getenv("RATATOUILLE_FICHAS_DIR") else "reais",
            "rag_ligado": _rag_ligado(),
            "declaracoes": declaracoes}


@app.post("/montador/sessoes/cadastro")
def criar_sessao_do_cadastro(pedido: NovaSessaoCadastro):
    """O fluxo inteiro: o Guardião analisa o cadastro (declarações liberadas só por políticas
    aprovadas na matriz), o adaptador monta a entrada (restrições, ingredientes, critérios e
    faixas das fichas aprovadas) e o Planejador cria a sessão. Status que não permite plano: 422
    com o status, as pendências e os alertas."""
    from ratatouille_agents.agents.guardiao import StatusAtendimento
    from ratatouille_agents.agents.guardiao_api import analisar_cadastro

    consultor = _consultor_nutripedia()        # fora do _executar: o 503 dele não vira 422

    def criar():
        catalogo = integracao_guardiao.carregar_politicas_aprovadas()
        from ratatouille_agents.agents.guardiao_llm import ExtratorPoliticaOpenAI
        from ratatouille_recommendation.restricoes import RESTRICAO

        resultado = analisar_cadastro(
            pedido.cadastro,
            consultor_nutripedia=consultor,
            extrator_politica=(
                ExtratorPoliticaOpenAI(restricoes_validas=set(RESTRICAO))
                if consultor is not None else None
            ),
            liberado_pela_matriz=integracao_guardiao.liberado_pela_matriz(catalogo),
            bloqueado_pela_matriz=integracao_guardiao.bloqueado_pela_matriz(catalogo),
            restricoes_deterministicas=integracao_guardiao.mapear_restricoes_deterministicas,
        )
        mlops.METRICAS.contar("guardiao", resultado.status_atendimento.value)
        if resultado.status_atendimento not in {StatusAtendimento.PERMITIDO, StatusAtendimento.COM_CUIDADOS}:
            mlops.registrar("guardiao_recusou", status=resultado.status_atendimento.value,
                            pessoa=mlops.pseudonimo(pedido.chave_pessoa), versao=_versoes()["id"])
            raise HTTPException(422, {
                "status_atendimento": resultado.status_atendimento.value,
                "justificativa": resultado.justificativa.resumo,
                "pendencias": [p.descricao for p in resultado.pendencias],
                "alertas": [a.descricao for a in resultado.alertas],
                "respostas_nutripedia": _respostas_rag(resultado),
            })
        entrada = integracao_guardiao.entrada_planejador_do_guardiao(
            resultado, data_referencia=pedido.data, politicas_aprovadas=catalogo)
        if pedido.regiao_origem:
            entrada["regiao_origem"] = pedido.regiao_origem
        estado_bandit, recuperado = _estado_inicial(pedido.chave_pessoa, pedido.estado_bandit)
        p = Planejador.da_entrada(entrada, data=pedido.data, chave_pessoa=pedido.chave_pessoa,
                                  estado_bandit=estado_bandit)
        return {**_guardar_sessao(p, "cadastro", pedido.chave_pessoa, recuperado), "data": p.data, "refeicoes": p.refeicoes,
                "energia_dia_kcal": p.metas["dia"]["energia_kcal"], "metodo_energia": p.metas["metodo"],
                "restricoes": sorted(p.avaliador.restricoes), **_avisos(p),
                "guardiao": {"status_atendimento": resultado.status_atendimento.value,
                             "justificativa": resultado.justificativa.resumo,
                             "alertas": [a.descricao for a in resultado.alertas],
                             "respostas_nutripedia": _respostas_rag(resultado)},
                "entrada_planejador": entrada}
    return _executar(criar)


def _opcao_para_usuario(op: dict) -> dict:
    """Uma opção sem números: os alimentos (grupo, código e nome, para trocar) e o bloco para_usuario."""
    return {"itens": [{"grupo": i["grupo"], "codigo": i["codigo"], "alimento": i["alimento"],
                       "novidade": i.get("novidade", False)} for i in op["itens"]],
            "para_usuario": op["para_usuario"], "novidade": op.get("novidade", False)}


def _refeicao_para_usuario(r: dict) -> dict:
    """As opções de uma refeição sem metas, notas, gramas nem totais de nutrientes."""
    return {"refeicao": r["refeicao"], "sem_opcoes_seguras": r["sem_opcoes_seguras"],
            **({"motivo": r["motivo"]} if r.get("motivo") else {}),
            "opcoes": [_opcao_para_usuario(op) for op in r["opcoes"]]}


def _avisos_para_usuario(p: Planejador) -> dict:
    """Os avisos em texto (Guardião e calculadora) e o que está sendo evitado; sem as faixas de macronutrientes."""
    return {"avisos": p.avisos, "avisos_metas": p.metas.get("avisos", []), "preferencias": p.preferencias()}


@app.post("/montador/sessoes/{sessao_id}/opcoes")
def opcoes(sessao_id: str, pedido: PedidoRefeicao, visao: Visao = "completa"):
    p = _sessao(sessao_id)
    if visao == "usuario":
        resposta = _executar(lambda: {**_refeicao_para_usuario(p.opcoes(pedido.refeicao)),
                                      **_avisos_para_usuario(p)})
    else:
        resposta = _executar(lambda: {**p.opcoes(pedido.refeicao), **_avisos(p)})
    _registrar_mostradas(sessao_id, p, {pedido.refeicao: resposta["sem_opcoes_seguras"]})
    return resposta


@app.post("/montador/sessoes/{sessao_id}/dia")
def dia(sessao_id: str, visao: Visao = "completa"):
    p = _sessao(sessao_id)
    if visao == "usuario":
        def dia_usuario():
            d = p.dia()
            return {"data": d["data"], "refeicoes": {r: _refeicao_para_usuario(o) for r, o in d["refeicoes"].items()},
                    **_avisos_para_usuario(p)}
        resposta = _executar(dia_usuario)
    else:
        resposta = _executar(lambda: {**p.dia(), **_avisos(p)})
    _registrar_mostradas(sessao_id, p, {r: o["sem_opcoes_seguras"] for r, o in resposta["refeicoes"].items()})
    return resposta


@app.post("/montador/sessoes/{sessao_id}/resumo-dia")
def resumo_dia(sessao_id: str):
    """Quantos alimentos diferentes e de quantos grupos alimentares a pessoa consumiu nas refeições que escolheu
    hoje (POST /escolher), com a mensagem pronta; `faltam` lista as refeições ainda não escolhidas."""
    p = _sessao(sessao_id)
    return _executar(p.resumo_do_dia)


@app.post("/montador/sessoes/{sessao_id}/substitutos")
def substitutos(sessao_id: str, pedido: PedidoSubstitutos):
    p = _sessao(sessao_id)

    def buscar():
        if pedido.refeicao not in p.mostradas:
            ops = p.opcoes(pedido.refeicao)                 # as opções ainda não tinham sido mostradas
            if ops["sem_opcoes_seguras"]:
                return {**ops, **_avisos(p)}
        return p.substitutos(pedido.refeicao, pedido.posicao, pedido.grupo, n=pedido.n)
    return _executar(buscar)


@app.post("/montador/sessoes/{sessao_id}/trocar")
def trocar(sessao_id: str, pedido: PedidoTroca, visao: Visao = "completa"):
    p = _sessao(sessao_id)

    def trocar_item():
        op = p.trocar(pedido.refeicao, pedido.posicao, pedido.grupo, pedido.codigo_novo)
        meta = SESSOES_MLOPS.get(sessao_id, {})
        mlops.registrar("troca", sessao=sessao_id, pessoa=meta.get("pessoa"), versao=meta.get("versao"),
                        refeicao=pedido.refeicao, posicao=pedido.posicao, grupo=pedido.grupo,
                        codigo_novo=pedido.codigo_novo)
        return _opcao_para_usuario(op) if visao == "usuario" else op
    return _executar(trocar_item)


@app.post("/montador/sessoes/{sessao_id}/escolher")
def escolher(sessao_id: str, pedido: PedidoEscolha):
    p = _sessao(sessao_id)

    def registrar():
        p.escolher(pedido.refeicao, pedido.posicao)
        meta = SESSOES_MLOPS.get(sessao_id, {})
        tabela = p.mostradas[pedido.refeicao]
        notas = tabela["nota"].astype(float)
        maior_nota = bool(notas.iloc[pedido.posicao] >= notas.max())
        mlops.METRICAS.contar("escolhas", pedido.posicao)
        if maior_nota:
            mlops.METRICAS.contar("escolhas_maior_nota")
        mlops.registrar("escolha", sessao=sessao_id, pessoa=meta.get("pessoa"), versao=meta.get("versao"),
                        refeicao=pedido.refeicao, data=p.data.isoformat(), posicao=pedido.posicao,
                        codigos=list(tabela.iloc[pedido.posicao]["codigos"]),
                        nota=round(float(notas.iloc[pedido.posicao]), 4), maior_nota=maior_nota)
        _salvar_estado(sessao_id, p)
        return {"registrado": True, "refeicao": pedido.refeicao, "posicao": pedido.posicao,
                "resumo_do_dia": p.resumo_do_dia()}
    return _executar(registrar)


@app.post("/montador/sessoes/{sessao_id}/explicar")
def explicar(sessao_id: str, pedido: PedidoRefeicao):
    p = _sessao(sessao_id)

    def ler():
        prefere, evita = p.explicar(pedido.refeicao)
        return {"refeicao": pedido.refeicao, "prefere": prefere.round(3).to_dict(),
                "evita": evita.round(3).to_dict()}
    return _executar(ler)


@app.post("/montador/sessoes/{sessao_id}/novo-dia")
def novo_dia(sessao_id: str, pedido: PedidoNovoDia | None = None):
    p = _sessao(sessao_id)
    p.novo_dia(pedido.data if pedido else None)
    return {"data": p.data.isoformat()}


@app.post("/montador/sessoes/{sessao_id}/evitar")
def evitar(sessao_id: str, pedido: PedidoAlimento):
    p = _sessao(sessao_id)
    resposta = _executar(lambda: p.evitar_alimento(pedido.termo))
    _salvar_estado(sessao_id, p)            # o termo fica no estado da pessoa, não nos eventos
    mlops.registrar("pedido_conversa", sessao=sessao_id, tipo_pedido="evitar")
    return resposta


@app.post("/montador/sessoes/{sessao_id}/ver-menos")
def ver_menos(sessao_id: str, pedido: PedidoAlimento):
    p = _sessao(sessao_id)
    resposta = _executar(lambda: p.preferir_menos(pedido.termo))
    _salvar_estado(sessao_id, p)
    mlops.registrar("pedido_conversa", sessao=sessao_id, tipo_pedido="ver_menos")
    return resposta


@app.get("/montador/sessoes/{sessao_id}/estado")
def estado(sessao_id: str):
    return _json(_sessao(sessao_id).estado())
