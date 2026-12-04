import pytest
from fastapi.testclient import TestClient

from ratatouille_ai_api.main import app

cliente = TestClient(app)
AVISO = "Alergia a amendoim: sem garantia contra contaminação cruzada no preparo."
# como o Guardião envia (contrato Guardião → Planejador): PAL contínuo, IDs fixos, aviso obrigatório da alergia
ENTRADA = {
    "dados_dri": {"sexo": "F", "idade": 30, "altura_cm": 165, "peso_kg": 60, "pal": 1.62},
    "regiao": "Sudeste",
    "restricoes": ["sem_porco", "alergia_amendoim"],
    "avisos": [AVISO],
}


def nova_sessao(**extra):
    r = cliente.post("/montador/sessoes", json={"entrada": ENTRADA, "data": "2026-12-01", "chave_pessoa": "u1",
                                                **extra})
    assert r.status_code == 200, r.text
    return r.json()


def test_sessao_e_opcoes():
    s = nova_sessao()
    assert s["refeicoes"] == ["cafe_da_manha", "almoco", "lanche", "jantar"]
    r = cliente.post(f"/montador/sessoes/{s['sessao_id']}/opcoes", json={"refeicao": "almoco"})
    assert r.status_code == 200
    opcoes = r.json()["opcoes"]
    assert len(opcoes) == 3
    assert all(not any("porco" in i["alimento"].lower() for i in o["itens"]) for o in opcoes)


def test_contrato_guardiao_avisos_e_pal():
    s = nova_sessao()
    assert s["avisos"] == [AVISO] and s["metodo_energia"] == "anjos"
    assert s["restricoes"] == ["alergia_amendoim", "sem_porco"]
    r = cliente.post(f"/montador/sessoes/{s['sessao_id']}/opcoes", json={"refeicao": "lanche"}).json()
    assert r["avisos"] == [AVISO] and r["sem_opcoes_seguras"] is False      # o aviso volta em toda resposta
    d = cliente.post(f"/montador/sessoes/{s['sessao_id']}/dia").json()
    assert d["avisos"] == [AVISO]
    jovem = {**ENTRADA, "dados_dri": {**ENTRADA["dados_dri"], "idade": 18}}
    r = cliente.post("/montador/sessoes", json={"entrada": jovem})
    assert r.status_code == 200 and any("18 anos" in a for a in r.json()["avisos_metas"])
    menor = {**ENTRADA, "dados_dri": {**ENTRADA["dados_dri"], "idade": 17}}
    assert cliente.post("/montador/sessoes", json={"entrada": menor}).status_code == 422


def test_substituir_trocar_escolher_e_aprender():
    sid = nova_sessao()["sessao_id"]
    subs = cliente.post(f"/montador/sessoes/{sid}/substitutos",
                        json={"refeicao": "almoco", "posicao": 0, "grupo": "carboidrato", "n": 3})
    assert subs.status_code == 200, subs.text
    candidatos = subs.json()["substitutos"]
    assert candidatos
    troca = cliente.post(f"/montador/sessoes/{sid}/trocar",
                         json={"refeicao": "almoco", "posicao": 0, "grupo": "carboidrato",
                               "codigo_novo": candidatos[0]["codigo"]})
    assert troca.status_code == 200, troca.text
    novo = next(i for i in troca.json()["itens"] if i["grupo"] == "Carboidrato")
    assert novo["codigo"] == candidatos[0]["codigo"]
    assert cliente.post(f"/montador/sessoes/{sid}/escolher", json={"refeicao": "almoco", "posicao": 0}).json()[
        "registrado"]
    estado = cliente.get(f"/montador/sessoes/{sid}/estado").json()
    assert "almoco" in estado and estado["almoco"]["A"]
    ex = cliente.post(f"/montador/sessoes/{sid}/explicar", json={"refeicao": "almoco"}).json()
    assert ex["prefere"] and ex["evita"]


def test_estado_volta_numa_sessao_nova():
    sid = nova_sessao()["sessao_id"]
    cliente.post(f"/montador/sessoes/{sid}/opcoes", json={"refeicao": "jantar"})
    cliente.post(f"/montador/sessoes/{sid}/escolher", json={"refeicao": "jantar", "posicao": 2})
    estado = cliente.get(f"/montador/sessoes/{sid}/estado").json()
    sid2 = nova_sessao(estado_bandit=estado)["sessao_id"]
    assert cliente.get(f"/montador/sessoes/{sid2}/estado").json()["jantar"] == estado["jantar"]


def test_erros_viram_422_ou_404():
    assert cliente.post("/montador/sessoes", json={"entrada": {**ENTRADA, "restricoes": ["kosher"]}}).status_code == 422
    assert cliente.post("/montador/sessoes", json={"entrada": {"regiao": "Sul"}}).status_code == 422
    sid = nova_sessao()["sessao_id"]
    assert cliente.post(f"/montador/sessoes/{sid}/escolher", json={"refeicao": "lanche", "posicao": 0}).status_code == 422
    assert cliente.post(f"/montador/sessoes/{sid}/opcoes", json={"refeicao": "ceia"}).status_code == 422
    cliente.post(f"/montador/sessoes/{sid}/opcoes", json={"refeicao": "almoco"})
    assert cliente.post(f"/montador/sessoes/{sid}/trocar", json={"refeicao": "almoco", "posicao": 0,
                        "grupo": "carboidrato", "codigo_novo": "NAO-EXISTE"}).status_code == 422
    assert cliente.post("/montador/sessoes/nao-existe/dia").status_code == 404


def test_novo_dia_muda_a_data():
    sid = nova_sessao()["sessao_id"]
    assert cliente.post(f"/montador/sessoes/{sid}/novo-dia").json()["data"] == "2026-12-02"


def test_pal_valido_nao_e_recusado_por_arredondamento_binario():
    entrada = {**ENTRADA, "dados_dri": {**ENTRADA["dados_dri"], "pal": 1.88}}
    resposta = cliente.post("/montador/sessoes", json={"entrada": entrada})
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["metodo_energia"] == "anjos"


@pytest.mark.parametrize("dados", [{"pal": 1.625}, {"pal": 2.41}, {"gestante": True}, {"amamentando": True}])
def test_perfil_invalido_ou_fora_do_escopo_e_recusado(dados):
    entrada = {**ENTRADA, "dados_dri": {**ENTRADA["dados_dri"], **dados}}
    assert cliente.post("/montador/sessoes", json={"entrada": entrada}).status_code == 422


def test_ferramenta_nao_pode_sobrescrever_restricoes():
    sid = nova_sessao()["sessao_id"]
    resposta = cliente.post(f"/montador/sessoes/{sid}/opcoes",
                            json={"refeicao": "almoco", "restricoes": []})
    assert resposta.status_code == 422


def test_catalogo_ausente_tem_erro_de_servico_sem_expor_caminho(monkeypatch, tmp_path):
    from ratatouille_ai_api.main import obter_despensa
    app.dependency_overrides.pop(obter_despensa)
    monkeypatch.setenv("AI_API_DESPENSA", str(tmp_path / "ausente.csv"))
    resposta = cliente.post("/montador/sessoes", json={"entrada": ENTRADA})
    assert resposta.status_code == 503
    assert str(tmp_path) not in resposta.text
