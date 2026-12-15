"""MLOps da API: estado do bandit salvo e recuperado por pessoa, eventos sem dados de saúde, versões e métricas."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from ratatouille_ai_api import mlops
from ratatouille_ai_api.main import app

cliente = TestClient(app)
DADOS = Path(__file__).parent / "dados"
CADASTRO = {
    "data_nascimento": "1990-01-01",
    "regiao": "Sudeste",
    "altura_cm": 165,
    "peso_kg": 62,
    "sexo_biologico": "F",
    "atividade_pal": "1.70",
    "estilo_alimentar": "onivora",
    "alergias": ["Amendoim"],
    "intolerancias": [],
    "condicoes_saude": ["Diabetes tipo 2 / pré-diabetes"],
    "refeicoes": ["cafe_da_manha", "almoco", "jantar"],
}


@pytest.fixture
def pasta_mlops(monkeypatch, tmp_path):
    monkeypatch.setenv("RATATOUILLE_MATRIZ_POLITICAS", str(DADOS / "matriz_politicas_teste.csv"))
    monkeypatch.setenv("RATATOUILLE_FICHAS_DIR", str(DADOS / "fichas"))
    monkeypatch.setenv("RATATOUILLE_MLOPS_DIR", str(tmp_path))
    monkeypatch.setenv("RATATOUILLE_MLOPS_SAL", "sal-de-teste")
    mlops.METRICAS.reiniciar()
    return tmp_path


def criar(chave="pessoa-1", cadastro=CADASTRO):
    return cliente.post("/montador/sessoes/cadastro",
                        json={"cadastro": cadastro, "data": "2026-12-15", "chave_pessoa": chave})


def test_estado_salvo_na_escolha_e_recuperado_na_sessao_seguinte(pasta_mlops):
    r = criar()
    assert r.status_code == 200
    assert r.json()["estado_recuperado"] is False
    sid = r.json()["sessao_id"]
    assert cliente.post(f"/montador/sessoes/{sid}/opcoes", json={"refeicao": "almoco"}).status_code == 200
    assert cliente.post(f"/montador/sessoes/{sid}/escolher",
                        json={"refeicao": "almoco", "posicao": 2}).status_code == 200

    arquivos = list((pasta_mlops / "estado").glob("*.json"))
    assert len(arquivos) == 1
    assert "pessoa-1" not in arquivos[0].name                      # só o pseudônimo
    estado_antes = cliente.get(f"/montador/sessoes/{sid}/estado").json()

    r2 = criar()
    assert r2.json()["estado_recuperado"] is True
    estado_depois = cliente.get(f"/montador/sessoes/{r2.json()['sessao_id']}/estado").json()
    assert estado_depois == estado_antes                            # o bandit continua de onde parou

    assert criar(chave="outra-pessoa").json()["estado_recuperado"] is False


def test_sem_chave_pessoa_nada_e_salvo(pasta_mlops):
    r = cliente.post("/montador/sessoes/cadastro", json={"cadastro": CADASTRO, "data": "2026-12-15"})
    sid = r.json()["sessao_id"]
    cliente.post(f"/montador/sessoes/{sid}/opcoes", json={"refeicao": "almoco"})
    cliente.post(f"/montador/sessoes/{sid}/escolher", json={"refeicao": "almoco", "posicao": 0})
    assert not (pasta_mlops / "estado").exists()
    escolha = [e for e in mlops.ler_eventos(pasta_mlops) if e["tipo"] == "escolha"]
    assert escolha and escolha[0]["pessoa"] is None


def test_eventos_sem_dados_de_saude(pasta_mlops):
    sid = criar().json()["sessao_id"]
    cliente.post(f"/montador/sessoes/{sid}/dia")
    cliente.post(f"/montador/sessoes/{sid}/escolher", json={"refeicao": "jantar", "posicao": 0})
    cliente.post(f"/montador/sessoes/{sid}/evitar", json={"termo": "jiló"})
    recusado = criar(cadastro={**CADASTRO, "gestante": True})
    assert recusado.status_code == 422

    eventos = mlops.ler_eventos(pasta_mlops)
    tipos = {e["tipo"] for e in eventos}
    assert {"sessao_criada", "opcoes_mostradas", "escolha", "pedido_conversa", "guardiao_recusou",
            "requisicao"} <= tipos
    texto = "\n".join(json.dumps(e, ensure_ascii=False) for e in eventos)
    for proibido in ["Amendoim", "Diabetes", "amendoim", "jil", "gestante", "pessoa-1", "1990-01-01"]:
        assert proibido not in texto
    mostradas = [e for e in eventos if e["tipo"] == "opcoes_mostradas"]
    assert len(mostradas) == 3                                       # café, almoço e jantar do /dia
    assert all(len(e["codigos"]) == len(e["notas"]) for e in mostradas)
    recusa = next(e for e in eventos if e["tipo"] == "guardiao_recusou")
    assert recusa["status"] == "NAO_PERMITIDO"
    versao = next(e for e in eventos if e["tipo"] == "sessao_criada")["versao"]
    assert all(e["versao"] == versao for e in eventos if e["tipo"] in {"opcoes_mostradas", "escolha"})


def test_sem_pasta_nada_e_gravado(monkeypatch, tmp_path):
    monkeypatch.delenv("RATATOUILLE_MLOPS_DIR", raising=False)
    monkeypatch.setenv("RATATOUILLE_MATRIZ_POLITICAS", str(DADOS / "matriz_politicas_teste.csv"))
    monkeypatch.setenv("RATATOUILLE_FICHAS_DIR", str(DADOS / "fichas"))
    monkeypatch.chdir(tmp_path)
    r = criar()
    assert r.status_code == 200 and r.json()["estado_recuperado"] is False
    assert list(tmp_path.iterdir()) == []


def test_versoes_mudam_com_a_matriz(pasta_mlops, monkeypatch, tmp_path):
    v = cliente.get("/versoes").json()
    assert set(v["dados"]) == {"matriz", "fichas", "despensa", "tbca", "som", "regionais"}
    assert "ausente" not in v["dados"].values()
    assert v["modelos"]["embedding_rag"] and v["modelos"]["llm_montador"]
    assert criar().json()["versao"] == v["id"]

    outra = tmp_path / "matriz.csv"
    outra.write_bytes((DADOS / "matriz_politicas_teste.csv").read_bytes() + b"\n")
    monkeypatch.setenv("RATATOUILLE_MATRIZ_POLITICAS", str(outra))
    v2 = cliente.get("/versoes").json()
    assert v2["dados"]["matriz"] != v["dados"]["matriz"] and v2["id"] != v["id"]


def test_metricas(pasta_mlops):
    sid = criar().json()["sessao_id"]
    notas = cliente.post(f"/montador/sessoes/{sid}/opcoes", json={"refeicao": "almoco"}).json()
    melhor = max(range(len(notas["opcoes"])), key=lambda i: notas["opcoes"][i]["nota"])
    cliente.post(f"/montador/sessoes/{sid}/escolher", json={"refeicao": "almoco", "posicao": melhor})
    criar(cadastro={**CADASTRO, "gestante": True})
    m = cliente.get("/metricas").json()
    assert m["guardiao_status"] == {"COM_CUIDADOS": 1, "NAO_PERMITIDO": 1}
    assert m["escolhas_por_posicao"] == {str(melhor): 1}
    assert m["taxa_escolha_maior_nota"] == 1.0
    assert m["refeicoes_mostradas"] == 1
    assert m["requisicoes"]["POST /montador/sessoes/{sessao_id}/opcoes 200"] == 1
    assert m["latencia"]["POST /montador/sessoes/cadastro"]["n"] == 2


def test_relatorio_dos_eventos(pasta_mlops):
    import importlib.util

    sid = criar().json()["sessao_id"]
    cliente.post(f"/montador/sessoes/{sid}/opcoes", json={"refeicao": "almoco"})
    cliente.post(f"/montador/sessoes/{sid}/escolher", json={"refeicao": "almoco", "posicao": 1})
    criar(cadastro={**CADASTRO, "gestante": True})
    caminho = Path(__file__).resolve().parents[1] / "scripts" / "relatorio_mlops.py"
    spec = importlib.util.spec_from_file_location("relatorio_mlops", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    texto = modulo.relatorio(mlops.ler_eventos(pasta_mlops))
    for secao in ["## Versões em uso", "## Guardião", "## Opções e escolhas por semana",
                  "## Aprendizado do bandit", "## Variedade", "## Serviço"]:
        assert secao in texto
    assert "| NAO_PERMITIDO | 1 |" in texto
