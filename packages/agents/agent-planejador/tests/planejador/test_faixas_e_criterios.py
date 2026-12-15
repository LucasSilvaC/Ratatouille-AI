from datetime import date
import pytest
from ratatouille_agents.agents.planejador import EntradaInvalida, Planejador, calcular_dri
from ratatouille_agents.agents.planejador.tools.geracao_cardapio.avaliador_opcoes import AvaliadorIngredientes
from ratatouille_agents.agents.planejador.tools.regras_nutricionais.metas_dri import alvos_do_plano, faixas_do_plano
from ratatouille_agents.agents.planejador.tools.geracao_cardapio.montador_combinacoes import FAIXAS_MACRO, faixas_macro, sem_acento
PESSOA = {'sexo': 'F', 'idade': 30, 'altura_cm': 165, 'peso_kg': 60, 'pal': 1.62}
DIA = date(2026, 12, 9)
DIABETES = {'carboidrato_pct': [45, 55], 'gordura_pct': [20, 35], 'motivo': 'diabetes tipo 2', 'fonte': 'fichas/doencas/diabetes-tipo-2.md', 'revisado_por': 'nutricionista do projeto'}
TOLERANCIA = 0.02

def planejador(**entrada) -> Planejador:
    return Planejador.da_entrada({'dados_dri': PESSOA, 'regiao': 'Sudeste', **entrada}, data=DIA, chave_pessoa='teste')

def test_sem_faixas_tudo_continua_como_antes():
    d = calcular_dri('F', 30, 165, 60, pal=1.62)
    kcal = d['dia']['energia_kcal']
    assert d['dia']['faixas_pct'] == {'carboidrato': [45, 65], 'proteina': [10, 35], 'gordura': [20, 30]}
    assert d['dia']['carboidrato_g']['meta'] == round(max(130, 0.6 * kcal / 4), 1)
    assert d['dia']['gordura_g']['meta'] == round(0.25 * kcal / 9, 1)
    almoco = d['refeicoes']['almoco']
    assert faixas_macro(almoco) == FAIXAS_MACRO and almoco['faixas_do_guardiao'] is False

def test_faixa_de_carboidrato_muda_meta_e_faixa():
    d = calcular_dri('F', 30, 165, 60, pal=1.62, faixas_pct={'carboidrato': (0.45, 0.55)})
    kcal = d['dia']['energia_kcal']
    assert d['dia']['faixas_pct']['carboidrato'] == [45, 55]
    assert d['dia']['carboidrato_g']['max'] == round(0.55 * kcal / 4, 1)
    assert d['dia']['carboidrato_g']['meta'] == round(0.55 * kcal / 4, 1)
    assert faixas_macro(d['refeicoes']['almoco'])['carboidrato_total_g'] == (0.45, 0.55, 4)
    assert d['refeicoes']['almoco']['faixas_do_guardiao'] is True

def test_gordura_pode_ir_ate_35_com_ficha():
    f = faixas_do_plano({'gordura': (0.25, 0.35)})
    assert f['gordura'] == (0.25, 0.35)

@pytest.mark.parametrize('faixas', [{'carboidrato': (0.3, 0.4)}, {'carboidrato': (0.5, 0.7)}, {'gordura': (0.15, 0.25)}, {'carboidrato': (0.55, 0.5)}, {'proteina': (0.2, 0.3)}])
def test_faixa_fora_da_amdr_ou_invertida_e_recusada(faixas):
    with pytest.raises(ValueError):
        faixas_do_plano(faixas)

def test_metas_somam_no_maximo_100():
    carb, gord = alvos_do_plano(faixas_do_plano({'carboidrato': (0.55, 0.65), 'gordura': (0.3, 0.35)}))
    assert (carb, gord) == (pytest.approx(0.55), 0.3)
    assert carb + gord + 0.15 <= 1 + 1e-09

def test_opcoes_respeitam_a_faixa_da_ficha():
    p = planejador(faixas_macro=[DIABETES])
    for refeicao in ('almoco', 'jantar', 'cafe_da_manha'):
        r = p.opcoes(refeicao)
        assert r['opcoes'], refeicao
        for op in r['opcoes']:
            t = op['totais']
            frac = 4 * t['carboidrato_g'] / t['energia_kcal']
            assert 0.45 - TOLERANCIA - 0.005 <= frac <= 0.55 + TOLERANCIA + 0.005, (refeicao, frac)
        assert r['avaliacao']['nivel_restricoes'] == 1

def test_metas_macro_mostra_origem_e_fichas():
    assert planejador().metas_macro()['origem'] == 'padrao'
    m = planejador(faixas_macro=[DIABETES]).metas_macro()
    assert m['origem'] == 'guardiao'
    assert m['faixas_pct']['carboidrato'] == [45, 55]
    assert m['metas_pct']['carboidrato'] == pytest.approx(55, abs=0.2)
    assert m['fichas'] == [{'motivo': 'diabetes tipo 2', 'fonte': 'fichas/doencas/diabetes-tipo-2.md', 'revisado_por': 'nutricionista do projeto'}]

def test_varias_fichas_usam_a_intersecao():
    outra = {'carboidrato_pct': [50, 65], 'gordura_pct': [25, 35], 'revisado_por': 'x'}
    m = planejador(faixas_macro=[DIABETES, outra]).metas_macro()
    assert m['faixas_pct']['carboidrato'] == [50, 55]
    assert m['faixas_pct']['gordura'] == [25, 35]
    assert len(m['fichas']) == 2

@pytest.mark.parametrize('fichas, mensagem', [([DIABETES, {'carboidrato_pct': [56, 65], 'revisado_por': 'x'}], 'incompatíveis'), ([{**DIABETES, 'revisado_por': ''}], 'revisadas'), ([{'carboidrato_pct': [45, 55]}], 'revisadas'), ([{'revisado_por': 'x'}], 'carboidrato_pct e/ou gordura_pct'), ([{'carboidrato_pct': [30, 40], 'revisado_por': 'x'}], 'AMDR'), ([{'carboidrato_pct': '45-55', 'revisado_por': 'x'}], 'mínimo, máximo'), ([{'carboidrato_pct': [55, 45], 'revisado_por': 'x'}], 'mínimo maior')])
def test_fichas_problematicas_recusam_a_entrada(fichas, mensagem):
    with pytest.raises(EntradaInvalida, match=mensagem):
        planejador(faixas_macro=fichas)

def test_troca_pelo_som_respeita_a_faixa_da_ficha():
    p = planejador(faixas_macro=[DIABETES])
    p.opcoes('almoco')
    subs = p.substitutos('almoco', 0, 'carboidrato', n=5)['substitutos']
    for s in subs:
        linha = p._simular_troca_item('almoco', 0, 'carboidrato', s['codigo']).iloc[0]
        assert 4 * linha.carboidrato_total_g / linha.energia_kcal <= 0.55 + TOLERANCIA + 0.005
    metas = p.metas['refeicoes']['almoco']
    linha = p._simular_troca_item('almoco', 0, 'carboidrato', subs[0]['codigo']).iloc[0].copy() if subs else None
    if linha is not None:
        linha['carboidrato_total_g'] = 0.6 * linha.energia_kcal / 4
        assert 'carboidrato fora da faixa' in p.montador.fora_das_restricoes(linha, metas)

def test_faixas_do_cafe_se_mantem_ou_ausencia_de_opcoes_e_explicita():
    p = planejador(faixas_macro=[{'carboidrato_pct': [45, 55], 'revisado_por': 'x'}])
    r = p.opcoes('cafe_da_manha')
    if r['opcoes']:
        assert r['sem_opcoes_seguras'] is False
        assert r['avaliacao']['nivel_restricoes'] == 1
        for opcao in r['opcoes']:
            totais = opcao['totais']
            assert 0.45 <= 4 * totais['carboidrato_g'] / totais['energia_kcal'] <= 0.55
            assert 0.20 <= 9 * totais['gordura_g'] / totais['energia_kcal'] <= 0.30
    else:
        assert r['sem_opcoes_seguras'] is True
        assert 'carboidrato 45–55%, gordura 20–30%' in r['motivo']
    assert p.opcoes('almoco')['opcoes']

@pytest.mark.parametrize('criterio, item, vetado', [('frituras', {'descricao': 'Batata, inglesa, frita', 'nova': 3}, True), ('frituras', {'descricao': 'Batata, inglesa, cozida', 'nova': 1}, False), ('ultraprocessados', {'descricao': 'Pão, de forma', 'nova': 4}, True), ('ultraprocessados', {'descricao': 'Pão, francês', 'nova': 3}, False), ('ultraprocessados', {'descricao': 'Arroz, cozido', 'nova': float('nan')}, False), ('embutidos', {'descricao': 'Linguiça, de porco, grelhada', 'nova': 4}, True), ('embutidos', {'descricao': 'Frango, peito, grelhado', 'nova': 1}, False)])
def test_criterio_veta_o_que_cai_nele(criterio, item, vetado):
    av = AvaliadorIngredientes()
    av.guardiao.preferencias.excluir_criterio(criterio, motivo='hipertensão')
    motivo = av._veto_item({**item, 'id_base': ''})
    assert bool(motivo) is vetado
    if vetado:
        assert motivo == f'orientação de saúde (hipertensão): sem {criterio}'

def test_criterio_some_das_opcoes_do_dia():
    livre = planejador()
    nomes = lambda p: ' | '.join((sem_acento(i['alimento']) for r in ('almoco', 'jantar') for op in p.opcoes(r)['opcoes'] for i in op['itens']))
    p = planejador(criterios_excluidos=[{'criterio': 'frituras', 'motivo': 'refluxo'}, {'criterio': 'embutidos', 'motivo': 'hipertensão'}])
    assert 'frit' not in nomes(p)
    assert not any((x in nomes(p) for x in ('linguica', 'salsicha', 'presunto', 'mortadela', 'calabresa')))
    assert nomes(livre)
    assert [c['criterio'] for c in p.preferencias()['criterios_excluidos']] == ['frituras', 'embutidos']

def test_criterio_desconhecido_e_recusado():
    with pytest.raises(EntradaInvalida, match='critério desconhecido'):
        planejador(criterios_excluidos=[{'criterio': 'alimentos ácidos'}])
    with pytest.raises(EntradaInvalida, match='precisa de criterio'):
        planejador(criterios_excluidos=[{'motivo': 'x'}])
