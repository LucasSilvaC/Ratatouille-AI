import numpy as np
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


def test_sessao_de_guardiao_aceita_mapeamento_deterministico_sem_matriz(monkeypatch):
    from ratatouille_agents.agents.guardiao_api import analisar_cadastro

    from ratatouille_ai_api import integracao_guardiao

    resultado = analisar_cadastro(
        {
            "data_nascimento": "1990-01-01",
            "regiao": "Sudeste",
            "altura_cm": 165,
            "peso_kg": 62,
            "sexo_biologico": "F",
            "atividade_pal": "1.70",
            "estilo_alimentar": "onivora",
            "alergias": [],
            "intolerancias": [],
            "condicoes_saude": [],
            "refeicoes": ["cafe_da_manha", "almoco", "jantar"],
        }
    )
    payload = {"resultado_guardiao": resultado.model_dump(mode="json")}

    monkeypatch.setattr(integracao_guardiao, "carregar_politicas_aprovadas", lambda: {})
    sem_aprovacao = cliente.post("/montador/sessoes/guardiao", json=payload)
    assert sem_aprovacao.status_code == 200, sem_aprovacao.text
    assert sem_aprovacao.json()["refeicoes"] == ["cafe_da_manha", "almoco", "jantar"]

    monkeypatch.setattr(
        integracao_guardiao,
        "carregar_politicas_aprovadas",
        lambda: {
            ("estilo alimentar", "onivora"): integracao_guardiao.PoliticaAprovadaGuardiao(
                estado_revisao="APROVADA",
                politica="ATENDE",
                fonte_criterio_aprovacao="Revisão humana documentada.",
            )
        },
    )
    liberada = cliente.post("/montador/sessoes/guardiao", json=payload)
    assert liberada.status_code == 200, liberada.text
    assert liberada.json()["refeicoes"] == ["cafe_da_manha", "almoco", "jantar"]

    from ratatouille_agents.agents.guardiao import (
        ProvenienciaRestricao,
        RestricaoGuardiao,
        TipoOrigemRestricao,
    )

    resultado_id_invalido = resultado.model_copy(
        update={
            "restricoes": [
                RestricaoGuardiao(
                    identificador="alergia_mostarda",
                    proveniencia=ProvenienciaRestricao(
                        tipo=TipoOrigemRestricao.DECLARACAO_USUARIO,
                        referencia="declaração do cadastro",
                    ),
                )
            ]
        }
    )
    rejeitada = cliente.post(
        "/montador/sessoes/guardiao",
        json={"resultado_guardiao": resultado_id_invalido.model_dump(mode="json")},
    )
    assert rejeitada.status_code == 422
    assert "restrição desconhecida" in rejeitada.json()["detail"]

    resultado_id_sem_aprovacao = resultado.model_copy(
        update={
            "restricoes": [
                RestricaoGuardiao(
                    identificador="vegano",
                    proveniencia=ProvenienciaRestricao(
                        tipo=TipoOrigemRestricao.REGRA_DETERMINISTICA,
                        referencia="regra não aprovada",
                    ),
                )
            ]
        }
    )
    rejeitada = cliente.post(
        "/montador/sessoes/guardiao",
        json={
            "resultado_guardiao": resultado_id_sem_aprovacao.model_dump(mode="json")
        },
    )
    assert rejeitada.status_code == 422
    assert "sem correspondência aprovada na matriz" in rejeitada.json()["detail"]


def test_sessao_de_guardiao_recusa_status_pendente():
    from ratatouille_agents.agents.guardiao_api import analisar_cadastro

    resultado = analisar_cadastro(
        {
            "data_nascimento": "1990-01-01",
            "regiao": "Sudeste",
            "altura_cm": 165,
            "peso_kg": 62,
            "sexo_biologico": "F",
            "atividade_pal": "1.70",
            "estilo_alimentar": "onivora",
            "alergias": ["Mostarda"],
            "intolerancias": [],
            "condicoes_saude": [],
            "refeicoes": ["cafe_da_manha", "almoco", "jantar"],
        }
    )
    resposta = cliente.post(
        "/montador/sessoes/guardiao",
        json={"resultado_guardiao": resultado.model_dump(mode="json")},
    )
    assert resposta.status_code == 422
    assert "status PENDENTE" in resposta.json()["detail"]


def test_sessao_de_guardiao_recusa_status_nao_permitido():
    from ratatouille_agents.agents.guardiao_api import analisar_cadastro

    resultado = analisar_cadastro(
        {
            "data_nascimento": "1990-01-01",
            "regiao": "Sudeste",
            "altura_cm": 165,
            "peso_kg": 40,
            "sexo_biologico": "F",
            "atividade_pal": "1.70",
            "estilo_alimentar": "onivora",
            "alergias": [],
            "intolerancias": [],
            "condicoes_saude": [],
            "refeicoes": ["cafe_da_manha", "almoco", "jantar"],
        }
    )
    resposta = cliente.post(
        "/montador/sessoes/guardiao",
        json={"resultado_guardiao": resultado.model_dump(mode="json")},
    )
    assert resposta.status_code == 422
    assert "status NAO_PERMITIDO" in resposta.json()["detail"]


def test_sessao_de_guardiao_recusa_alergia_sem_restricao_aplicavel(monkeypatch):
    from datetime import date
    from decimal import Decimal

    from ratatouille_agents.agents.guardiao import (
        CadastroGuardiao,
        JustificativaGuardiao,
        ResultadoGuardiao,
        StatusAtendimento,
    )

    from ratatouille_ai_api import integracao_guardiao

    perfil = CadastroGuardiao(
        data_nascimento=date(1990, 1, 1),
        regiao="Sudeste",
        altura_cm=165,
        peso_kg=62,
        sexo_biologico="F",
        atividade_pal=Decimal("1.70"),
        estilo_alimentar="onivora",
        alergias=["Mostarda"],
        intolerancias=[],
        condicoes_saude=[],
        refeicoes=["cafe_da_manha", "almoco", "jantar"],
    )
    resultado = ResultadoGuardiao(
        perfil_validado=perfil,
        status_atendimento=StatusAtendimento.COM_CUIDADOS,
        justificativa=JustificativaGuardiao(resumo="Revisão concluída."),
    )
    monkeypatch.setattr(
        integracao_guardiao,
        "carregar_politicas_aprovadas",
        lambda: {
            ("estilo alimentar", "onivora"): integracao_guardiao.PoliticaAprovadaGuardiao(
                estado_revisao="APROVADA",
                politica="ATENDE",
                fonte_criterio_aprovacao="Revisão humana documentada.",
            ),
            ("alergia", "mostarda"): integracao_guardiao.PoliticaAprovadaGuardiao(
                estado_revisao="APROVADA",
                politica="ATENDE",
                fonte_criterio_aprovacao="Revisão humana documentada.",
            ),
        },
    )

    resposta = cliente.post(
        "/montador/sessoes/guardiao",
        json={"resultado_guardiao": resultado.model_dump(mode="json")},
    )
    assert resposta.status_code == 422
    assert "não tem restrição aplicável" in resposta.json()["detail"]


def test_matriz_ativa_somente_aprovacao_manual(tmp_path):
    from ratatouille_ai_api.integracao_guardiao import carregar_politicas_aprovadas

    matriz = tmp_path / "matriz.csv"
    matriz.write_text(
        "Categoria;Declaracao do formulario;Sugestao LLM - politica;"
        "Politica aprovada (manual);IDs Planejador aprovados;"
        "Fonte/criterio de aprovacao;Estado da revisao\n"
        "Estilo alimentar;onivora;ATENDE;;;;PENDENTE\n"
        "Estilo alimentar;semivegetariana;NAO_ATENDE;ATENDE;[];"
        "Revisão humana documentada;APROVADA\n"
        "Intolerancia;Lactose;ATENDE;ATENDE;[\"sem_lactose\"];"
        "Revisão humana documentada;APROVADA\n"
        "Condicao de saude;Asma;ATENDE;ATENDE;[];"
        "Revisão humana documentada;APROVADA\n"
        "Condicao fora do cadastro;HIV;ATENDE;ATENDE;[];"
        "Revisão humana documentada;APROVADA\n",
        encoding="utf-8-sig",
    )

    politicas = carregar_politicas_aprovadas(matriz)

    assert set(politicas) == {
        ("estilo alimentar", "semivegetariana"),
        ("intolerância", "lactose"),
        ("condição de saúde", "asma"),
        ("condição de saúde", "hiv"),
    }
    assert politicas[("estilo alimentar", "semivegetariana")].politica == "ATENDE"
    assert politicas[("intolerância", "lactose")].ids_planejador_aprovados == (
        "sem_lactose",
    )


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


def test_faixas_macro_e_criterios_do_guardiao():
    fichas = [{"carboidrato_pct": [45, 55], "gordura_pct": [20, 35], "motivo": "diabetes tipo 2",
               "fonte": "fichas/doencas/diabetes-tipo-2.md", "revisado_por": "nutricionista"}]
    criterios = [{"criterio": "frituras", "motivo": "refluxo"}]
    r = cliente.post("/montador/sessoes", json={"entrada": {**ENTRADA, "faixas_macro": fichas,
                                                            "criterios_excluidos": criterios},
                                                "data": "2026-12-01", "chave_pessoa": "u1"})
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["metas_macro"]["origem"] == "guardiao"
    assert s["metas_macro"]["faixas_pct"]["carboidrato"] == [45, 55]
    assert s["metas_macro"]["fichas"][0]["revisado_por"] == "nutricionista"
    assert s["preferencias"]["criterios_excluidos"] == [{"criterio": "frituras", "motivo": "refluxo"}]
    almoco = cliente.post(f"/montador/sessoes/{s['sessao_id']}/opcoes", json={"refeicao": "almoco"}).json()
    assert almoco["metas_macro"]["origem"] == "guardiao"
    for op in almoco["opcoes"]:
        assert 4 * op["totais"]["carboidrato_g"] / op["totais"]["energia_kcal"] <= 0.575
        assert all("frit" not in i["alimento"].lower() for i in op["itens"])


def test_faixas_macro_invalidas_dao_422():
    def criar(fichas):
        return cliente.post("/montador/sessoes", json={"entrada": {**ENTRADA, "faixas_macro": fichas}})
    assert criar([{"carboidrato_pct": [30, 40], "revisado_por": "x"}]).status_code == 422
    assert criar([{"carboidrato_pct": [45, 55]}]).status_code == 422
    r = criar([{"carboidrato_pct": [45, 50], "revisado_por": "x"}, {"carboidrato_pct": [55, 65], "revisado_por": "y"}])
    assert r.status_code == 422 and "incompatíveis" in r.json()["detail"]
    r = cliente.post("/montador/sessoes", json={"entrada": {**ENTRADA, "criterios_excluidos": [{"criterio": "ácidos"}]}})
    assert r.status_code == 422 and "critério desconhecido" in r.json()["detail"]


def test_nan_da_tbca_vira_null():
    from ratatouille_ai_api.main import _json
    assert _json({"a": float("nan"), "b": [np.float64("inf"), 1.5]}) == {"a": None, "b": [None, 1.5]}
