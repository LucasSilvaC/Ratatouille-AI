"""Pedidos da pessoa além do perfil: o que o Guardião manda tirar (ingredientes_excluidos), o que ela pede para
evitar na conversa e o que ela pede para ver menos."""
from datetime import date

import pytest
from ratatouille_recommendation import EntradaInvalida, Planejador
from ratatouille_recommendation.avaliador import (
    NIVEL_MAX_VER_MENOS,
    PREFERENCIAS,
    AvaliadorIngredientes,
    termo_alimento,
)
from ratatouille_recommendation.montador import sem_acento

PESSOA = {"sexo": "F", "idade": 30, "altura_cm": 165, "peso_kg": 60, "pal": 1.62}
DIA = date(2026, 12, 9)


def alimentos(p: Planejador, refeicoes=None) -> str:
    """Os nomes de tudo o que aparece nas opções das refeições, sem acento."""
    nomes = []
    for refeicao in refeicoes or p.refeicoes:
        r = p.opcoes(refeicao)
        nomes += [sem_acento(i["alimento"]) for op in r["opcoes"] for i in op["itens"]]
    return " | ".join(nomes)


def planejador(**entrada) -> Planejador:
    return Planejador.da_entrada({"dados_dri": PESSOA, "regiao": "Sudeste", **entrada}, data=DIA,
                                 chave_pessoa="teste")


def primeiro_item(p: Planejador, grupo: str, refeicoes=("almoco", "jantar")) -> str:
    """Uma palavra de um alimento que aparece nas opções (para pedir para evitar algo que de fato aparece)."""
    for refeicao in refeicoes:
        for op in p.opcoes(refeicao)["opcoes"]:
            for i in op["itens"]:
                if sem_acento(i["grupo"]) == grupo:
                    return sem_acento(i["alimento"]).split(",")[0].split()[0]
    raise AssertionError(f"nenhum item de {grupo}")


# ---------------------------------------------------------------- termos
@pytest.mark.parametrize("termo, esperado", [("Limão", "limao"), ("  pão  de queijo ", "pao de queijo"),
                                             ("couve-flor", "couve-flor")])
def test_termo_e_normalizado(termo, esperado):
    assert termo_alimento(termo) == esperado


@pytest.mark.parametrize("termo", ["", "a", "limão; drop", "1234", "x" * 41, "<script>"])
def test_termo_invalido_e_recusado(termo):
    with pytest.raises(ValueError, match="termo inválido"):
        termo_alimento(termo)


# ---------------------------------------------------------------- Guardião: ingredientes_excluidos
def test_ingrediente_excluido_pelo_guardiao_some_do_dia_todo():
    livre = planejador()
    fruta = primeiro_item(livre, "fruta")
    p = planejador(ingredientes_excluidos=[{"identificador": fruta, "motivo": "refluxo",
                                            "fonte": "fichas/doencas/refluxo.md",
                                            "relacao": "DERIVADO_VERIFICADO", "proveniencia": {"tipo": "x"}}])
    assert fruta in alimentos(livre)
    assert fruta not in alimentos(p)
    assert p.preferencias()["evitar"] == [{"termo": fruta, "origem": "guardiao", "motivo": "refluxo",
                                           "fonte": "fichas/doencas/refluxo.md"}]


def test_ingrediente_excluido_mal_formado_e_recusado():
    with pytest.raises(EntradaInvalida, match="identificador"):
        planejador(ingredientes_excluidos=[{"motivo": "refluxo"}])
    with pytest.raises(EntradaInvalida, match="termo inválido"):
        planejador(ingredientes_excluidos=[{"identificador": "limão; tudo"}])


def test_veto_traz_o_motivo_do_guardiao():
    av = AvaliadorIngredientes()
    av.evitar_alimento("limão", motivo="refluxo", origem="guardiao")
    assert av._veto_item({"descricao": "Limão, Tahiti, in natura", "id_base": ""}) == \
        "orientação de saúde (refluxo): limao"
    assert av._veto_item({"descricao": "Laranja, pera, in natura", "id_base": ""}) is None


# ---------------------------------------------------------------- conversa: evitar
def test_evitar_na_conversa_vale_para_as_proximas_opcoes_e_trocas():
    p = planejador()
    carb = primeiro_item(p, "carboidrato")
    assert carb in alimentos(p, ["almoco", "jantar"])
    r = p.evitar_alimento(carb)
    assert r["pedido"] == {"termo": carb, "origem": "conversa", "motivo": "pedido na conversa"}
    assert carb not in alimentos(p, ["almoco", "jantar"])          # as combinações foram refeitas
    subs = p.substitutos("almoco", 0, "carboidrato", n=5)["substitutos"]
    assert all(carb not in sem_acento(s["nome"]) for s in subs)


def test_conversa_nao_rebaixa_um_pedido_do_guardiao():
    p = planejador(ingredientes_excluidos=[{"identificador": "limão", "motivo": "refluxo"}])
    p.evitar_alimento("limão")
    assert p.preferencias()["evitar"][0]["origem"] == "guardiao"


# ---------------------------------------------------------------- conversa: ver menos
def test_ver_menos_baixa_a_nota_mas_nao_proibe():
    p = planejador()
    carb = primeiro_item(p, "carboidrato")
    antes = sum(carb in sem_acento(i["alimento"]) for op in p.opcoes("almoco")["opcoes"] for i in op["itens"])
    for _ in range(NIVEL_MAX_VER_MENOS + 2):                      # passar do máximo não acumula
        pedido = p.preferir_menos(carb)["pedido"]
    assert pedido == {"termo": carb, "nivel": NIVEL_MAX_VER_MENOS}
    depois = sum(carb in sem_acento(i["alimento"]) for op in p.opcoes("almoco")["opcoes"] for i in op["itens"])
    assert depois < antes
    assert p.avaliador._veto_item({"descricao": carb.capitalize(), "id_base": ""}) is None   # continua permitido


def test_ver_menos_de_algo_ja_evitado_nao_faz_nada():
    p = planejador()
    p.evitar_alimento("limão")
    assert p.preferir_menos("limão")["pedido"]["ja_evitado"] is True
    assert p.preferencias()["ver_menos"] == []


# ---------------------------------------------------------------- salvar e carregar
def test_pedidos_da_conversa_voltam_com_o_estado_e_os_do_guardiao_nao():
    p = planejador(ingredientes_excluidos=[{"identificador": "laranja", "motivo": "refluxo"}])
    p.opcoes("almoco")
    p.escolher("almoco", 0)
    p.evitar_alimento("limão")
    p.preferir_menos("batata")
    p.preferir_menos("batata")
    estado = p.estado()
    assert estado[PREFERENCIAS] == {"evitar": ["limao"], "ver_menos": {"batata": 2}}
    q = Planejador.da_entrada({"dados_dri": PESSOA}, estado_bandit=estado)
    assert {e["termo"] for e in q.preferencias()["evitar"]} == {"limao"}
    assert q.preferencias()["ver_menos"] == [{"termo": "batata", "nivel": 2}]
    assert "almoco" in q.avaliador.modelos                       # o aprendizado também voltou


def test_estado_antigo_sem_pedidos_continua_valendo():
    p = planejador()
    p.opcoes("almoco")
    p.escolher("almoco", 0)
    estado = p.estado()
    assert PREFERENCIAS not in estado
    q = Planejador.da_entrada({"dados_dri": PESSOA}, estado_bandit=estado)
    assert q.preferencias() == {"evitar": [], "ver_menos": [], "criterios_excluidos": []}
