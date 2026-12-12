"""A visão para o usuário (?visao=usuario): sem números de nutrientes; resumo do dia; região de origem."""
from fastapi.testclient import TestClient
from ratatouille_ai_api.main import app

cliente = TestClient(app)
ENTRADA = {"dados_dri": {"sexo": "F", "idade": 30, "altura_cm": 165, "peso_kg": 60, "pal": 1.62},
           "regiao": "Sudeste", "regiao_origem": "Nordeste", "refeicoes_por_dia": 3}
NUMERICOS = {"gramas", "totais", "percentual_da_meta", "metas", "nota", "bem_estar", "porcao_tipica_g",
             "metas_macro", "avaliacao", "energia_dia_kcal"}


def chaves(x):
    if isinstance(x, dict):
        return set(x) | set().union(*(chaves(v) for v in x.values()))
    if isinstance(x, list):
        return set().union(*(chaves(v) for v in x)) if x else set()
    return set()


def sessao():
    r = cliente.post("/montador/sessoes", json={"entrada": ENTRADA, "data": "2026-12-14", "chave_pessoa": "v1"})
    assert r.status_code == 200, r.text
    return r.json()["sessao_id"]


def test_opcoes_e_dia_sem_numeros():
    s = sessao()
    r = cliente.post(f"/montador/sessoes/{s}/opcoes?visao=usuario", json={"refeicao": "almoco"})
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert not chaves(corpo) & NUMERICOS
    op = corpo["opcoes"][0]
    assert {"grupos_alimentares", "fontes", "destaques", "pratinho", "mensagem"} <= set(op["para_usuario"])
    assert {i["grupo"] for i in op["itens"]} >= {"Legumes", "Verduras"}
    dia = cliente.post(f"/montador/sessoes/{s}/dia?visao=usuario").json()
    assert not chaves(dia) & NUMERICOS
    assert set(dia["refeicoes"]) == {"cafe_da_manha", "almoco", "jantar"}


def test_visao_completa_continua_igual():
    s = sessao()
    op = cliente.post(f"/montador/sessoes/{s}/opcoes", json={"refeicao": "almoco"}).json()
    assert {"metas", "metas_macro"} <= set(op)
    assert {"totais", "para_usuario"} <= set(op["opcoes"][0])


def test_escolher_devolve_o_resumo_do_dia():
    s = sessao()
    cliente.post(f"/montador/sessoes/{s}/dia")
    for r in ("cafe_da_manha", "almoco"):
        resp = cliente.post(f"/montador/sessoes/{s}/escolher", json={"refeicao": r, "posicao": 0}).json()
    assert resp["resumo_do_dia"]["faltam"] == ["Jantar"]
    resumo = cliente.post(f"/montador/sessoes/{s}/resumo-dia").json()
    assert resumo["mensagem"].startswith("Hoje você consumiu")
    assert resumo["refeicoes_consideradas"] == ["Café da manhã", "Almoço"]


def test_trocar_na_visao_do_usuario():
    s = sessao()
    cliente.post(f"/montador/sessoes/{s}/opcoes", json={"refeicao": "almoco"})
    subs = cliente.post(f"/montador/sessoes/{s}/substitutos",
                        json={"refeicao": "almoco", "posicao": 0, "grupo": "verduras"}).json()
    if not subs["substitutos"]:
        return                                   # nenhuma verdura parecida passa na trava: nada a trocar
    r = cliente.post(f"/montador/sessoes/{s}/trocar?visao=usuario",
                     json={"refeicao": "almoco", "posicao": 0, "grupo": "verduras",
                           "codigo_novo": subs["substitutos"][0]["codigo"]})
    assert r.status_code == 200, r.text
    assert not chaves(r.json()) & NUMERICOS
