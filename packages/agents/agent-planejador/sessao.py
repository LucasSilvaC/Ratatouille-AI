"""Snapshot JSON interno da sessão; não recebe objetos Python serializados."""

from datetime import date
from hashlib import sha256
import json
import math

import numpy as np
import pandas as pd
from jsonschema import ValidationError

from .agent import Planejador
from .executor import validar_entrada_planejador


def _codificar(valor):
    if isinstance(valor, pd.DataFrame):
        return {
            "$tipo": "tabela",
            "colunas": _codificar(list(valor.columns)),
            "indice": _codificar(list(valor.index)),
            "nome_indice": valor.index.name,
            "dados": _codificar(valor.to_numpy(dtype=object).tolist()),
            "tipos": [str(tipo) for tipo in valor.dtypes],
            "atributos": _codificar(valor.attrs),
        }
    if valor is pd.NA:
        return {"$tipo": "ausente"}
    if isinstance(valor, np.ndarray):
        return {"$tipo": "array", "tipo": str(valor.dtype), "dados": _codificar(valor.tolist())}
    if isinstance(valor, np.generic):
        return _codificar(valor.item())
    if isinstance(valor, (tuple, frozenset)):
        itens = sorted(valor) if isinstance(valor, frozenset) else valor
        return {"$tipo": "conjunto" if isinstance(valor, frozenset) else "tupla", "dados": [_codificar(v) for v in itens]}
    if isinstance(valor, dict):
        if "$tipo" in valor:
            raise ValueError("campo reservado no snapshot")
        return {chave: _codificar(item) for chave, item in valor.items()}
    if isinstance(valor, list):
        return [_codificar(item) for item in valor]
    if isinstance(valor, float) and not math.isfinite(valor):
        return {"$tipo": "real", "dados": str(valor)}
    if valor is None or type(valor) in (str, bool, int, float):
        return valor
    raise ValueError("tipo não suportado no snapshot")


def _decodificar(valor):
    if isinstance(valor, list):
        return [_decodificar(item) for item in valor]
    if not isinstance(valor, dict):
        if valor is None or type(valor) in (str, bool, int, float):
            return valor
        raise ValueError("tipo inválido no snapshot")
    tipo = valor.get("$tipo")
    if tipo is None:
        return {chave: _decodificar(item) for chave, item in valor.items()}
    if tipo == "ausente":
        return pd.NA
    if tipo == "real":
        return {"nan": float("nan"), "inf": float("inf"), "-inf": -float("inf")}[valor["dados"]]
    if tipo == "tupla":
        return tuple(_decodificar(valor["dados"]))
    if tipo == "conjunto":
        return frozenset(_decodificar(valor["dados"]))
    if tipo == "array":
        return np.array(_decodificar(valor["dados"]), dtype=valor["tipo"])
    if tipo == "tabela":
        colunas = _decodificar(valor["colunas"])
        tabela = pd.DataFrame(
            _decodificar(valor["dados"]), columns=colunas,
            index=_decodificar(valor["indice"]),
        )
        if len(valor["tipos"]) != len(colunas):
            raise ValueError("tipos de tabela inválidos")
        for coluna, dtype in zip(colunas, valor["tipos"]):
            tabela[coluna] = tabela[coluna].astype(dtype)
        tabela.index.name = valor["nome_indice"]
        tabela.attrs = _decodificar(valor["atributos"])
        return tabela
    raise ValueError("tipo inválido no snapshot")


def _mostradas_persistiveis(agente: Planejador) -> dict:
    tabelas = {}
    for refeicao, tabela in agente.mostradas.items():
        copia = tabela.copy(deep=False)
        copia.attrs = {}
        tabelas[refeicao] = copia
    return tabelas


def exportar_planejador(agente: Planejador) -> dict:
    return {
        "versao": 1,
        "data": agente.data.isoformat(),
        "variar": agente.variar,
        "refeicoes_por_dia": len(agente.refeicoes),
        "rng": _codificar(agente.avaliador.rng.bit_generator.state),
        "bandit": agente.estado(),
        "mostradas": _codificar(_mostradas_persistiveis(agente)),
        "perfil": assinatura_perfil(agente),
        "revisao_preferencias": agente.revisao_preferencias,
    }


def assinatura_opcoes(agente: Planejador) -> str:
    dados = [agente.data.isoformat(), _codificar(_mostradas_persistiveis(agente)), agente.estado(),
             agente.revisao_preferencias, assinatura_perfil(agente)]
    texto = json.dumps(dados, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return sha256(texto.encode("utf-8")).hexdigest()


def assinatura_perfil(agente: Planejador) -> str:
    preferencias = agente.preferencias()
    perfil = {
        "metas": agente.metas, "restricoes": agente.avaliador.restricoes,
        "nao_gosta": agente.avaliador.nao_gosta, "nao_misturar": agente.avaliador.nao_misturar,
        "regiao": agente.montador.regiao,
        "ingredientes_excluidos": [pedido for pedido in preferencias["evitar"] if pedido["origem"] == "guardiao"],
        "criterios_excluidos": preferencias["criterios_excluidos"],
    }
    texto = json.dumps(perfil, sort_keys=True, ensure_ascii=False, allow_nan=False)
    return sha256(texto.encode("utf-8")).hexdigest()


def restaurar_planejador(
    entrada: dict, estado: dict, *, despensa: pd.DataFrame, chave_pessoa: str
) -> Planejador:
    try:
        campos_obrigatorios = {"versao", "data", "variar", "rng", "bandit", "mostradas"}
        if not isinstance(estado, dict) or not campos_obrigatorios.issubset(estado) or (
            set(estado) - campos_obrigatorios - {"refeicoes_por_dia", "perfil", "revisao_preferencias"}
        ):
            raise ValueError("campos inválidos")
        if type(estado["versao"]) is not int or estado["versao"] != 1:
            raise ValueError("versão inválida")
        if type(estado["variar"]) is not bool or not isinstance(estado["bandit"], dict):
            raise ValueError("estado inválido")
        validar_entrada_planejador(entrada)
        quantidade_refeicoes = estado.get("refeicoes_por_dia", 4)
        if type(quantidade_refeicoes) is not int or quantidade_refeicoes not in (3, 4, 5):
            raise ValueError("programação inválida")
        agente = Planejador.da_entrada(
            {"refeicoes_por_dia": quantidade_refeicoes, **entrada},
            despensa=despensa, chave_pessoa=chave_pessoa,
            data=date.fromisoformat(estado["data"]), variar=estado["variar"],
            estado_bandit=estado["bandit"],
        )
        if len(agente.refeicoes) != quantidade_refeicoes:
            raise ValueError("programação incompatível")
        if "perfil" in estado and estado["perfil"] != assinatura_perfil(agente):
            raise ValueError("perfil incompatível")
        revisao = estado.get("revisao_preferencias", 0)
        if type(revisao) is not int or revisao < 0:
            raise ValueError("revisão de preferências inválida")
        agente.revisao_preferencias = revisao
        agente._snapshot_legado = "perfil" not in estado
        if agente.estado() != estado["bandit"]:
            raise ValueError("preferências incompatíveis")
        for matriz, vetor in agente.avaliador.bandit.modelos.values():
            if not np.isfinite(matriz).all() or not np.isfinite(vetor).all():
                raise ValueError("preferências inválidas")
        agente.avaliador.rng.bit_generator.state = _decodificar(estado["rng"])
        tabelas = _decodificar(estado["mostradas"])
        if not isinstance(tabelas, dict) or any(
            refeicao not in agente.refeicoes or not isinstance(tabela, pd.DataFrame)
            for refeicao, tabela in tabelas.items()
        ):
            raise ValueError("tabelas inválidas")
        if "perfil" in estado:
            agente.estado_execucao.mostradas = tabelas
        elif tabelas:
            agente.avisos.append("As opções de uma sessão antiga foram invalidadas; gere novas opções.")
        return agente
    except (KeyError, TypeError, ValueError, OverflowError, ValidationError) as erro:
        raise ValueError("Snapshot do Planejador inválido ou incompatível.") from erro
