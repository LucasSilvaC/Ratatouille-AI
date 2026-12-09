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
    assert s["refeicoes"] == ["cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar"]
    r = cliente.post(f"/montador/sessoes/{s['sessao_id']}/opcoes", json={"refeicao": "almoco"})
    assert r.status_code == 200
    opcoes = r.json()["opcoes"]
    assert len(opcoes) == 3
    assert all(not any("porco" in i["alimento"].lower() for i in o["itens"]) for o in opcoes)


def test_contrato_guardiao_avisos_e_pal():
    s = nova_sessao()
    assert s["avisos"] == [AVISO] and s["metodo_energia"] == "anjos"
    assert s["restricoes"] == ["alergia_amendoim", "sem_porco"]
    r = cliente.post(f"/montador/sessoes/{s['sessao_id']}/opcoes", json={"refeicao": "lanche_da_tarde"}).json()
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
    assert cliente.post(f"/montador/sessoes/{sid}/escolher", json={"refeicao": "lanche_da_tarde", "posicao": 0}).status_code == 422
    assert cliente.post(f"/montador/sessoes/{sid}/opcoes", json={"refeicao": "ceia"}).status_code == 422
    cliente.post(f"/montador/sessoes/{sid}/opcoes", json={"refeicao": "almoco"})
    assert cliente.post(f"/montador/sessoes/{sid}/trocar", json={"refeicao": "almoco", "posicao": 0,
                        "grupo": "carboidrato", "codigo_novo": "NAO-EXISTE"}).status_code == 422
    assert cliente.post("/montador/sessoes/nao-existe/dia").status_code == 404


def test_tres_refeicoes_por_dia():
    r = cliente.post("/montador/sessoes", json={"entrada": {**ENTRADA, "refeicoes_por_dia": 3}})
    assert r.status_code == 200 and r.json()["refeicoes"] == ["cafe_da_manha", "almoco", "jantar"]
    sid = r.json()["sessao_id"]
    assert cliente.post(f"/montador/sessoes/{sid}/opcoes", json={"refeicao": "lanche_da_tarde"}).status_code == 422


def test_novo_dia_muda_a_data():
    sid = nova_sessao()["sessao_id"]
    assert cliente.post(f"/montador/sessoes/{sid}/novo-dia").json()["data"] == "2026-12-02"


def test_ingredientes_excluidos_evitar_e_ver_menos():
    excluidos = [{"identificador": "laranja", "motivo": "refluxo", "fonte": "fichas/doencas/refluxo.md"}]
    r = cliente.post("/montador/sessoes", json={"entrada": {**ENTRADA, "ingredientes_excluidos": excluidos},
                                                "data": "2026-12-01", "chave_pessoa": "u1"})
    assert r.status_code == 200, r.text
    s = r.json()
    sid = s["sessao_id"]
    assert s["preferencias"]["evitar"][0] == {"termo": "laranja", "origem": "guardiao", "motivo": "refluxo",
                                              "fonte": "fichas/doencas/refluxo.md"}
    r = cliente.post(f"/montador/sessoes/{sid}/evitar", json={"termo": "Limão"})
    assert r.status_code == 200 and r.json()["pedido"]["termo"] == "limao"
    r = cliente.post(f"/montador/sessoes/{sid}/ver-menos", json={"termo": "batata"})
    assert r.status_code == 200 and r.json()["pedido"] == {"termo": "batata", "nivel": 1}
    dia = cliente.post(f"/montador/sessoes/{sid}/dia").json()
    assert {e["termo"] for e in dia["preferencias"]["evitar"]} == {"laranja", "limao"}
    nomes = " ".join(i["alimento"].lower() for ref in dia["refeicoes"].values()
                     for op in ref["opcoes"] for i in op["itens"])
    assert "laranja" not in nomes and "limão" not in nomes
    estado = cliente.get(f"/montador/sessoes/{sid}/estado").json()
    assert estado["_preferencias"] == {"evitar": ["limao"], "ver_menos": {"batata": 1}}
    assert cliente.post(f"/montador/sessoes/{sid}/evitar", json={"termo": "limão; tudo"}).status_code == 422
