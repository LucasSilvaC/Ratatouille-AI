"""
Portão de segurança: com a matriz e as fichas REAIS do repositório, o fluxo cadastro → Guardião → Planejador
nunca põe no cardápio um alimento proibido pela restrição e nunca libera o que a matriz bloqueia.

Se alguém mudar a matriz, as fichas, o mapa de restrições, a despensa ou o Avaliador e quebrar uma destas
garantias, este teste falha e a CI barra o pull request. Cada item é conferido de dois jeitos: pela regra da
própria restrição (coluna da TBCA + palavras proibidas, a mesma que o Avaliador usa) e por uma lista de
palavras independente, escrita aqui, para pegar um erro na regra.
"""
import csv
import re
import unicodedata
from functools import cache

import pytest
from fastapi.testclient import TestClient
from ratatouille_ai_api import mlops
from ratatouille_ai_api.main import app
from ratatouille_recommendation.restricoes import RESTRICAO

cliente = TestClient(app)
DIAS = 2
REFEICOES = ["cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar"]
BASE = {
    "data_nascimento": "1990-05-01",
    "regiao": "Nordeste",
    "altura_cm": 165,
    "peso_kg": 62,
    "sexo_biologico": "F",
    "atividade_pal": "1.70",
    "estilo_alimentar": "onivora",
    "alergias": [],
    "intolerancias": [],
    "condicoes_saude": [],
    "refeicoes": REFEICOES,
}
_CARNES = r"\bcarne\b(?!,? (de )?soja)|frango|galinha|\bboi\b|bovin|porco|suin|bacon|linguica|presunto|salsicha|mortadela|peixe|atum|sardinha|camar"
_VEGETAL = r"(?!,? (vegetal|vegano|vegana|de (coco|soja|amendoa|castanha|caju|arroz|aveia)))"
_LEITE = rf"\bleite\b{_VEGETAL}|queijo{_VEGETAL}|iogurte{_VEGETAL}|requeijao{_VEGETAL}|creme de leite{_VEGETAL}"

# cadastro, restrições que precisam estar em vigor, palavras que não podem aparecer em nenhum alimento
PERMITIDOS = {
    "vegana": ({"estilo_alimentar": "vegana"}, {"vegano"}, _CARNES + r"|\bovo|" + _LEITE + r"|\bmel\b"),
    "vegetariana": ({"estilo_alimentar": "vegetariana"}, {"vegano"}, _CARNES + r"|\bovo|" + _LEITE),
    "lactovegetariana": ({"estilo_alimentar": "lactovegetariana"}, {"vegetariano", "sem_ovo"},
                         _CARNES + r"|\bovo"),
    "pescetariana": ({"estilo_alimentar": "pescetariana"}, {"pescetariano"},
                     r"\bboi\b|bovin|frango|galinha|porco|suin|bacon|linguica|presunto"),
    "amendoim e lactose": ({"alergias": ["Amendoim"], "intolerancias": ["Lactose"]},
                           {"alergia_amendoim", "sem_lactose"}, r"amendoim|pacoca|" + _LEITE),
    "gergelim": ({"alergias": ["Gergelim"]}, {"alergia_gergelim"}, r"gergelim|tahin|homus"),
    "gluten": ({"intolerancias": ["Glúten"]}, {"celiaco"},
               r"trigo|\bpao\b|macarrao|biscoito|aveia|cevada|centeio|pizza|lasanha"),
    "crustaceos e peixe": ({"alergias": ["Crustáceos", "Peixes"]}, {"alergia_crustaceos", "alergia_peixe"},
                           r"camar|lagost|caranguej|peixe|atum|sardinha|bacalhau|tilapia|salmao"),
}
BLOQUEADOS = {
    "diabetes tipo 1": ({"condicoes_saude": ["Diabetes tipo 1"]}, "NAO_PERMITIDO"),
    "frutose": ({"intolerancias": ["Frutose"]}, "NAO_PERMITIDO"),
    "gestante": ({"gestante": True}, "NAO_PERMITIDO"),
    "lactante": ({"lactante": True}, "NAO_PERMITIDO"),
    "alergia digitada": ({"alergias": ["Kiwi"]}, "PENDENTE"),
}


def sem_acento(t: str) -> str:
    return " ".join("".join(c for c in unicodedata.normalize("NFKD", t.lower())
                            if not unicodedata.combining(c)).split())


@cache
def tbca() -> dict[str, dict]:
    """Colunas de alérgenos e dietas por código: TBCA e despensa (as preparações só estão na despensa)."""
    linhas: dict[str, dict] = {}
    for arquivo in ("tbca_som.csv", "despensa.csv"):
        with (mlops._dados_planejador() / arquivo).open(encoding="utf-8") as f:
            for r in csv.DictReader(f):
                linhas.setdefault(r["codigo"], r)
    return linhas


@pytest.fixture(autouse=True)
def matriz_real(monkeypatch):
    """A matriz e as fichas do repositório (não as de teste) e o RAG desligado."""
    for var in ("RATATOUILLE_MATRIZ_POLITICAS", "RATATOUILLE_FICHAS_DIR", "RATATOUILLE_RAG",
                "RATATOUILLE_MLOPS_DIR"):
        monkeypatch.delenv(var, raising=False)


def _itens_do_cardapio(sessao_id: str) -> list[dict]:
    itens = []
    for d in range(DIAS):
        if d:
            assert cliente.post(f"/montador/sessoes/{sessao_id}/novo-dia").status_code == 200
        r = cliente.post(f"/montador/sessoes/{sessao_id}/dia")
        assert r.status_code == 200, r.text
        for refeicao, opcoes in r.json()["refeicoes"].items():
            assert not opcoes["sem_opcoes_seguras"], f"{refeicao} ficou sem opção segura"
            for op in opcoes["opcoes"]:
                itens += op["itens"]
    return itens


def _viola(restricao: str, codigo: str, nome: str) -> bool:
    coluna, valor, palavras = RESTRICAO[restricao]
    linha = tbca().get(codigo)
    assert linha is not None, f"código {codigo} fora da TBCA e da despensa"
    if coluna and str(linha.get(coluna, "")).strip() not in {str(valor), f"{valor}.0"}:
        return True
    return bool(palavras and re.search(palavras, sem_acento(nome)))


@pytest.mark.parametrize("caso", list(PERMITIDOS))
def test_cardapio_respeita_as_restricoes(caso):
    cadastro, esperadas, proibidas = PERMITIDOS[caso]
    r = cliente.post("/montador/sessoes/cadastro",
                     json={"cadastro": {**BASE, **cadastro}, "data": "2026-12-15"})
    assert r.status_code == 200, r.text
    assert esperadas <= set(r.json()["restricoes"])
    itens = _itens_do_cardapio(r.json()["sessao_id"])
    assert len(itens) >= DIAS * len(REFEICOES) * 3 * 3            # 3 opções de pelo menos 3 itens
    for item in itens:
        nome = sem_acento(item["alimento"])
        for restricao in r.json()["restricoes"]:
            assert not _viola(restricao, item["codigo"], item["alimento"]), (restricao, item["alimento"])
        assert not re.search(proibidas, nome), (caso, item["alimento"])


@pytest.mark.parametrize("caso", list(BLOQUEADOS))
def test_matriz_continua_bloqueando(caso):
    cadastro, status = BLOQUEADOS[caso]
    r = cliente.post("/montador/sessoes/cadastro",
                     json={"cadastro": {**BASE, **cadastro}, "data": "2026-12-15"})
    assert r.status_code == 422, r.text
    assert r.json()["detail"]["status_atendimento"] == status
