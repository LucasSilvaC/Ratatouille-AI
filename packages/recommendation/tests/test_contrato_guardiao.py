import pandas as pd

"""Contrato Guardião → Planejador (packages/agents/docs/contrato-guardiao-planejador.md): PAL contínuo,
idade a partir de 18 anos, IDs de restrição fechados, avisos separados das regras e resultado explícito
quando não há opção segura."""
import pytest
from ratatouille_recommendation import (
    EntradaInvalida,
    ForaDoEscopo,
    Planejador,
    calcular_dri,
)
from ratatouille_recommendation.dri import NAF, categoria_eer_do_pal, tmb_anjos

PESSOA = dict(sexo="F", idade=30, altura_cm=165, peso_kg=60)


def test_pal_continuo_usa_tmb_vezes_pal_sem_arredondar():
    m = calcular_dri(**PESSOA, pal=1.62)
    assert m["metodo"] == "anjos"
    assert m["dia"]["energia_kcal"] == round(tmb_anjos("F", 30, 165, 60) * 1.62)
    assert m["dia"]["naf"] == 1.62
    # dois PAL da mesma categoria dão energias diferentes (o valor não vira categoria em silêncio)
    assert calcular_dri(**PESSOA, pal=1.70)["dia"]["energia_kcal"] > m["dia"]["energia_kcal"]


def test_pal_com_eer_enquadra_na_categoria_e_avisa():
    m = calcular_dri(**PESSOA, pal=1.62, metodo="eer2023")
    assert m["entrada"]["atividade"] == "ativo" == categoria_eer_do_pal(1.62)
    assert any("enquadrado" in a for a in m["avisos"])


@pytest.mark.parametrize("pal", [1.39, 2.41])
def test_pal_fora_da_faixa(pal):
    with pytest.raises(ValueError, match="pal"):
        calcular_dri(**PESSOA, pal=pal)


def test_sem_atividade_nem_pal():
    with pytest.raises(ValueError, match="atividade"):
        calcular_dri(**PESSOA)


def test_sedentario_e_inativo():
    a = calcular_dri(**PESSOA, atividade="sedentario", metodo="anjos")
    assert a["entrada"]["atividade"] == "inativo" and a["dia"]["naf"] == NAF["inativo"]


def test_dezoito_anos_aceito_com_aviso_e_dezessete_recusado():
    m = calcular_dri(**{**PESSOA, "idade": 18}, pal=1.5)
    assert any("18 anos" in a for a in m["avisos"])
    with pytest.raises(ForaDoEscopo):
        calcular_dri(**{**PESSOA, "idade": 17}, pal=1.5)


def test_entrada_do_guardiao_no_planejador():
    aviso = "Alergia a amendoim: sem garantia contra contaminação cruzada no preparo."
    p = Planejador.da_entrada({"dados_dri": {**PESSOA, "idade": 18, "pal": 1.62}, "regiao": "Sul",
                               "restricoes": ["alergia_amendoim"], "avisos": [aviso]})
    assert p.avisos == [aviso]                       # devolvido, não vira filtro
    assert p.metas["dia"]["naf"] == 1.62
    with pytest.raises(EntradaInvalida):            # ID desconhecido não é ignorado
        Planejador.da_entrada({"dados_dri": {**PESSOA, "pal": 1.62}, "restricoes": ["alergia_mostarda"]})


def test_sem_opcoes_seguras_e_explicito_e_nada_e_relaxado():
    # recusar todas as frutas da despensa (de todas as refeições e da diversidade) deixa o lanche sem fruta:
    # não há opção segura. Recusar só as do lanche não basta: o Montador busca frutas das outras refeições.
    base = Planejador.da_entrada({"dados_dri": {**PESSOA, "pal": 1.62}, "regiao": "Sudeste"}, variar=False)
    m = base.montador
    frutas = pd.concat([m.d[m.d.grupo == "fruta"].descricao, m.diversidade[m.diversidade.grupo == "fruta"].descricao])
    nao_gosta = sorted({d.split(",")[0].split()[0].lower() for d in frutas})
    p = Planejador.da_entrada({"dados_dri": {**PESSOA, "pal": 1.62}, "regiao": "Sudeste",
                               "nao_gosta": nao_gosta}, variar=False)
    r = p.opcoes("lanche_da_tarde")
    assert r["sem_opcoes_seguras"] is True and r["opcoes"] == [] and r["motivo"]
    with pytest.raises(ValueError, match="nenhuma opção mostrada"):
        p.escolher("lanche_da_tarde", 0)
    assert base.opcoes("lanche_da_tarde")["sem_opcoes_seguras"] is False      # sem as recusas, há opções


def test_posicao_invalida_vira_erro_de_entrada():
    p = Planejador.da_entrada({"dados_dri": {**PESSOA, "pal": 1.62}})
    p.opcoes("almoco")
    with pytest.raises(ValueError, match="posição"):
        p.escolher("almoco", 5)
