"""As tarefas do Montador/Planejador por HTTP, para o agente com LLM (packages/montador-agent) chamar.

Cada pessoa tem uma sessão: um Planejador criado a partir do JSON de entrada (o mesmo do schema
entrada_planejador.schema.json). As rotas são as tarefas que o agente pode puxar:

  POST /montador/sessoes                       cria a sessão (entrada + data opcional)
  POST /montador/sessoes/{id}/opcoes           as 3 opções de uma refeição
  POST /montador/sessoes/{id}/dia              as 3 opções de todas as refeições do dia
  POST /montador/sessoes/{id}/substitutos      alimentos parecidos com um item, pelo mapa SOM
  POST /montador/sessoes/{id}/trocar           troca um item por um dos substitutos
  POST /montador/sessoes/{id}/escolher         registra a opção escolhida (o Avaliador aprende)
  POST /montador/sessoes/{id}/explicar         o que o Avaliador aprendeu sobre a pessoa
  POST /montador/sessoes/{id}/novo-dia         passa para o dia seguinte (novos alimentos sorteados)
  GET  /montador/sessoes/{id}/estado           o estado do bandit (A e b) para guardar por usuário

Contrato Guardião → Planejador (packages/agents/agent-planejador/data/entrada_planejador.schema.json):
  * a entrada só aceita os campos do schema (nome, dados_dri, regiao, restricoes, nao_misturar, nao_gosta,
    avisos); restrições são IDs fixos e um ID desconhecido dá 422 (nada é ignorado em silêncio);
  * dados_dri aceita o PAL contínuo do Guardião (`pal`, 1,40 a 2,40) e idade a partir de 18 anos;
  * os `avisos` do Guardião (ex.: contaminação cruzada) não filtram alimentos: voltam em TODA resposta de
    opções (`avisos`), separados dos avisos da calculadora (`avisos_metas`), para o agente sempre mostrar;
  * se uma refeição não tem opção que respeite as restrições, a resposta é explícita
    (sem_opcoes_seguras=true, opcoes=[]): nenhuma restrição é relaxada;
  * as trocas (substitutos/trocar) reaplicam as mesmas restrições.
  O Guardião só cria a sessão quando o status permite o planejamento (não chamar com política bloqueada,
  risco pendente ou alergênico não resolvido).

Adaptador temporário local, a substituir pelo Django. Nenhuma rota decide alimento:
tudo vem do Planejador. Sessões em memória, um processo, chamadas serializadas.
Sem autenticação: inicializar somente em loopback, sem exposição pública.
"""

import json
import os
import uuid
from datetime import date
from threading import Lock
from typing import Literal

import numpy as np
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException
from jsonschema import ValidationError
from pydantic import BaseModel, ConfigDict, Field
from ratatouille_agents.agents.planejador import ExecutorPlanejador, Planejador
from ratatouille_agents.agents.planejador.executor import validar_entrada_planejador

Refeicao = Literal["cafe_da_manha", "almoco", "lanche", "jantar"]
Grupo = Literal["proteina", "carboidrato", "leguminosa", "legumes", "fruta"]
Posicao = Field(ge=0, le=2, description="0, 1 ou 2: a opção entre as 3 mostradas")

app = FastAPI(title="RatatouilleAI — API de IA", version="0.1.0",
              telemetry={"tracing": False, "metrics": False, "logs": False})
SESSOES: dict[str, Planejador] = {}
MAX_SESSOES = int(os.getenv("AI_API_MAX_SESSOES", "500"))
if MAX_SESSOES < 1:
    raise ValueError("AI_API_MAX_SESSOES deve ser positivo")
EXECUCAO = Lock()


def obter_despensa():
    caminho = os.getenv("AI_API_DESPENSA")
    if caminho:
        try:
            return pd.read_csv(caminho, dtype={"id_base": str, "nutriscore": str}).fillna(
                {"id_base": "", "nutriscore": ""})
        except OSError as erro:
            raise HTTPException(503, "catálogo indisponível; configure AI_API_DESPENSA") from erro
    return None


class Pedido(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NovaSessao(Pedido):
    entrada: dict = Field(description="JSON de entrada do Planejador, como o Guardião envia (contrato "
                                      "Guardião → Planejador): dados_dri, regiao, restricoes, avisos...")
    data: date | None = None
    chave_pessoa: str | None = Field(None, description="ID estável do usuário (semente do sorteio)")
    estado_bandit: dict | None = Field(None, description="o que /estado devolveu numa sessão anterior")


class PedidoRefeicao(Pedido):
    refeicao: Refeicao


class PedidoItem(Pedido):
    refeicao: Refeicao
    posicao: int = Posicao
    grupo: Grupo


class PedidoSubstitutos(PedidoItem):
    n: int = Field(5, ge=1, le=10)


class PedidoTroca(PedidoItem):
    codigo_novo: str = Field(description="código TBCA de um dos substitutos")


class PedidoEscolha(Pedido):
    refeicao: Refeicao
    posicao: int = Posicao


class PedidoNovoDia(Pedido):
    data: date | None = None


def _json(x):
    """Converte o que o Planejador devolve (tipos do numpy e do pandas) em JSON puro."""
    def padrao(o):
        if isinstance(o, np.generic):
            return o.item()
        if isinstance(o, np.ndarray):
            return o.tolist()
        if isinstance(o, (date,)):
            return o.isoformat()
        raise TypeError(f"tipo não serializável: {type(o).__name__}")
    return json.loads(json.dumps(x, default=padrao, allow_nan=False))


def _sessao(sessao_id: str) -> Planejador:
    if sessao_id not in SESSOES:
        raise HTTPException(404, "sessão não encontrada: crie outra em POST /montador/sessoes")
    return SESSOES[sessao_id]


def _executar(f):
    """Erros de entrada do Planejador viram 422 com a mensagem dele (o agente lê e corrige o pedido).
    Perfis fora do escopo também são 422, com o encaminhamento na mensagem."""
    try:
        with EXECUCAO:
            return _json(f())
    except ValidationError as erro:
        raise HTTPException(422, "entrada ou argumentos inválidos; consulte o schema do Planejador") from erro
    except FileNotFoundError as erro:
        raise HTTPException(503, "catálogo indisponível; configure AI_API_DESPENSA") from erro
    except (ValueError, KeyError, IndexError) as e:
        raise HTTPException(422, str(e).strip("'\"")) from e


def _avisos(p: Planejador) -> dict:
    """Os avisos que acompanham toda resposta de opções: os do Guardião e os da calculadora, separados."""
    return {"avisos": p.avisos, "avisos_metas": p.metas.get("avisos", [])}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/montador/sessoes")
def criar_sessao(pedido: NovaSessao, despensa=Depends(obter_despensa)):
    def criar():
        validar_entrada_planejador(pedido.entrada)
        p = Planejador.da_entrada(pedido.entrada, data=pedido.data, chave_pessoa=pedido.chave_pessoa,
                                  estado_bandit=pedido.estado_bandit, despensa=despensa)
        if len(SESSOES) >= MAX_SESSOES:
            SESSOES.pop(next(iter(SESSOES)))                # descarta a mais antiga
        sessao_id = uuid.uuid4().hex
        SESSOES[sessao_id] = p
        return {"sessao_id": sessao_id, "data": p.data, "refeicoes": p.refeicoes,
                "energia_dia_kcal": p.metas["dia"]["energia_kcal"], "metodo_energia": p.metas["metodo"],
                "restricoes": sorted(p.avaliador.restricoes), **_avisos(p)}
    return _executar(criar)


@app.post("/montador/sessoes/{sessao_id}/opcoes")
def opcoes(sessao_id: str, pedido: PedidoRefeicao):
    p = _sessao(sessao_id)
    return _executar(lambda: {**ExecutorPlanejador(p).executar("opcoes", pedido.model_dump()), **_avisos(p)})


@app.post("/montador/sessoes/{sessao_id}/dia")
def dia(sessao_id: str):
    p = _sessao(sessao_id)
    return _executar(lambda: {**ExecutorPlanejador(p).executar("dia"), **_avisos(p)})


@app.post("/montador/sessoes/{sessao_id}/substitutos")
def substitutos(sessao_id: str, pedido: PedidoSubstitutos):
    p = _sessao(sessao_id)

    def buscar():
        if pedido.refeicao not in p.mostradas:
            ops = ExecutorPlanejador(p).executar("opcoes", {"refeicao": pedido.refeicao})
            if ops["sem_opcoes_seguras"]:
                return {**ops, **_avisos(p)}
        return {**ExecutorPlanejador(p).executar("substitutos", pedido.model_dump()), **_avisos(p)}
    return _executar(buscar)


@app.post("/montador/sessoes/{sessao_id}/trocar")
def trocar(sessao_id: str, pedido: PedidoTroca):
    p = _sessao(sessao_id)
    return _executar(lambda: {**ExecutorPlanejador(p).executar("trocar", pedido.model_dump()), **_avisos(p)})


@app.post("/montador/sessoes/{sessao_id}/escolher")
def escolher(sessao_id: str, pedido: PedidoEscolha):
    p = _sessao(sessao_id)

    def registrar():
        ExecutorPlanejador(p).executar("escolher", pedido.model_dump())
        return {"registrado": True, "refeicao": pedido.refeicao, "posicao": pedido.posicao}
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
    def mudar():
        argumentos = pedido.model_dump(mode="json", exclude_none=True) if pedido else {}
        ExecutorPlanejador(p).executar("novo_dia", argumentos)
        return {"data": p.data.isoformat()}
    return _executar(mudar)


@app.get("/montador/sessoes/{sessao_id}/estado")
def estado(sessao_id: str):
    return _executar(lambda: ExecutorPlanejador(_sessao(sessao_id)).executar("estado"))
