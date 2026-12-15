"""Fluxo completo: cadastro → Guardião → adaptador → Planejador → opções, com dados DE TESTE."""
import unicodedata
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ratatouille_ai_api.integracao_guardiao import (
    IntegracaoGuardiaoInvalida,
    ler_bloco_ficha,
)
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
    "condicoes_saude": ["Diabetes tipo 2 / pré-diabetes", "Refluxo (DRGE)"],
    "refeicoes": ["cafe_da_manha", "lanche_da_manha", "almoco", "lanche_da_tarde", "jantar"],
}


def sem_acento(t: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", t.lower()) if not unicodedata.combining(c))


@pytest.fixture
def matriz_de_teste(monkeypatch):
    monkeypatch.setenv("RATATOUILLE_MATRIZ_POLITICAS", str(DADOS / "matriz_politicas_teste.csv"))
    monkeypatch.setenv("RATATOUILLE_FICHAS_DIR", str(DADOS / "fichas"))


def criar(cadastro: dict):
    return cliente.post("/montador/sessoes/cadastro",
                        json={"cadastro": cadastro, "data": "2026-12-09", "chave_pessoa": "fluxo"})


def test_cadastro_ate_as_opcoes(matriz_de_teste):
    r = criar(CADASTRO)
    assert r.status_code == 200, r.text
    s = r.json()
    assert s["guardiao"]["status_atendimento"] == "COM_CUIDADOS"
    assert "alergia_amendoim" in s["restricoes"]
    # bloco da ficha de diabetes: faixas
    assert s["metas_macro"]["origem"] == "guardiao"
    assert s["metas_macro"]["faixas_pct"]["carboidrato"] == [45, 55]
    assert s["metas_macro"]["fichas"][0]["fonte"] == "doencas/diabetes-tipo-2.md"
    # bloco da ficha de refluxo: alimento e critério
    assert {"termo": "limao", "origem": "guardiao", "motivo": "Refluxo (DRGE)",
            "fonte": "doencas/refluxo.md"} in s["preferencias"]["evitar"]
    assert s["preferencias"]["criterios_excluidos"][0]["criterio"] == "frituras"
    assert any("contaminação cruzada" in a for a in s["avisos"])          # o aviso da alergia chega
    # o dia inteiro respeita tudo
    dia = cliente.post(f"/montador/sessoes/{s['sessao_id']}/dia").json()
    for nome, refeicao in dia["refeicoes"].items():
        assert refeicao["opcoes"], (nome, refeicao.get("motivo"))
        for op in refeicao["opcoes"]:
            nomes = " | ".join(sem_acento(i["alimento"]) for i in op["itens"])
            assert "limao" not in nomes and "frit" not in nomes and "amendoim" not in nomes
            t = op["totais"]
            assert 4 * t["carboidrato_g"] / t["energia_kcal"] <= 0.575, nome


def test_condicao_sem_aprovacao_fica_pendente(matriz_de_teste):
    r = criar({**CADASTRO, "condicoes_saude": ["Hipertensão"]})
    assert r.status_code == 422
    detalhe = r.json()["detail"]
    assert detalhe["status_atendimento"] == "PENDENTE"
    assert any("Hipertensão" in p for p in detalhe["pendencias"])


def test_ficha_com_bloco_sem_revisao_bloqueia(matriz_de_teste):
    r = criar({**CADASTRO, "condicoes_saude": ["Gota / ácido úrico alto"]})
    assert r.status_code == 422
    assert "sem revisado_por" in r.json()["detail"]


def test_escolhas_conhecidas_nao_dependem_da_matriz(monkeypatch):
    from ratatouille_ai_api import integracao_guardiao

    monkeypatch.setattr(integracao_guardiao, "carregar_politicas_aprovadas", lambda: {})
    resposta = criar({**CADASTRO, "alergias": [], "condicoes_saude": []})
    assert resposta.status_code == 200, resposta.text
    assert resposta.json()["guardiao"]["status_atendimento"] == "PERMITIDO"
    assert resposta.json()["entrada_planejador"]["restricoes"] == []

def test_politica_nao_atende_bloqueia_sem_criar_pendencia(monkeypatch):
    from ratatouille_agents.agents.guardiao import StatusAtendimento
    from ratatouille_ai_api import integracao_guardiao

    monkeypatch.setattr(
        integracao_guardiao,
        "carregar_politicas_aprovadas",
        lambda: {
            ("estilo alimentar", "onivora"): integracao_guardiao.PoliticaAprovadaGuardiao(
                estado_revisao="APROVADA",
                politica="NAO_ATENDE",
                fonte_criterio_aprovacao="Revisão humana documentada.",
            )
        },
    )
    cadastro = {**CADASTRO, "alergias": [], "intolerancias": [], "condicoes_saude": []}
    resposta = criar(cadastro)
    assert resposta.status_code == 422
    detalhe = resposta.json()["detail"]
    assert detalhe["status_atendimento"] == StatusAtendimento.NAO_PERMITIDO.value
    assert detalhe["pendencias"] == []
    assert any("política aprovada na matriz" in alerta for alerta in detalhe["alertas"])


def test_cadastro_invalido_da_422(matriz_de_teste):
    assert criar({**CADASTRO, "peso_kg": 10}).status_code == 422


@pytest.mark.parametrize("texto, mensagem", [
    ("---\nexcluir_alimentos: limão\nrevisado_por: x\n---\n", "lista JSON"),
    ("---\ncarboidrato_pct: [45]\nrevisado_por: x\n---\n", "mínimo, máximo"),
    ("---\nexcluir_tudo: []\n---\n", "chave desconhecida"),
    ("---\nrevisado_por: x\nrevisado_por: y\n---\n", "chave repetida"),
    ("---\nrevisado_por: x\n", "fechamento"),
])
def test_bloco_mal_formado_e_recusado(tmp_path, texto, mensagem):
    ficha = tmp_path / "ficha.md"
    ficha.write_text(texto, encoding="utf-8")
    with pytest.raises(IntegracaoGuardiaoInvalida, match=mensagem):
        ler_bloco_ficha(ficha)


def test_ficha_sem_bloco_nao_acrescenta_nada(tmp_path):
    ficha = tmp_path / "ficha.md"
    ficha.write_text("# Ficha\n\nTexto.\n", encoding="utf-8")
    assert ler_bloco_ficha(ficha) is None


def test_ficha_fora_da_pasta_e_recusada(matriz_de_teste, tmp_path, monkeypatch):
    matriz = tmp_path / "matriz.csv"
    texto = (DADOS / "matriz_politicas_teste.csv").read_text(encoding="utf-8")
    matriz.write_text(texto.replace("doencas/refluxo.md", "../../matriz_politicas_teste.md"), encoding="utf-8")
    monkeypatch.setenv("RATATOUILLE_MATRIZ_POLITICAS", str(matriz))
    r = criar(CADASTRO)
    assert r.status_code == 422 and "fora da pasta" in r.json()["detail"]


# ---------------------------------------------------------------- RAG e diagnóstico
class _Trecho:
    arquivo, pagina, texto = "fichas/doencas/refluxo.md", 1, "trecho de teste"


class _Resultado:
    trecho, similaridade = _Trecho(), 0.9


class _RespostaFalsa:
    texto, modelo, recusou, citou_fonte = "Resposta de teste [1].", "falso", False, True
    fontes = (_Resultado(),)


def test_rag_ligado_anexa_respostas_sem_mudar_o_plano(matriz_de_teste, monkeypatch):
    from ratatouille_ai_api import main
    consultas = []
    monkeypatch.setattr(main, "_consultor_nutripedia", lambda: lambda c: consultas.append(c) or _RespostaFalsa())
    r = criar(CADASTRO)
    assert r.status_code == 200, r.text
    respostas = r.json()["guardiao"]["respostas_nutripedia"]
    assert len(respostas) == len(consultas) == 3                 # amendoim, diabetes, refluxo
    assert respostas[0]["fontes"][0]["documento"] == "fichas/doencas/refluxo.md"
    assert r.json()["metas_macro"]["faixas_pct"]["carboidrato"] == [45, 55]   # o plano é o mesmo


def test_rag_ligado_sem_chave_da_503(matriz_de_teste, monkeypatch):
    from ratatouille_ai_api import main
    monkeypatch.setenv("RATATOUILLE_RAG", "1")
    monkeypatch.setattr(main, "_CONSULTOR_NUTRIPEDIA", None)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.setattr("ratatouille_agents.config.ler_env", lambda *_: {}, raising=False)
    r = criar(CADASTRO)
    assert r.status_code == 503


def test_diagnostico_mostra_a_configuracao(matriz_de_teste):
    d = cliente.get("/montador/diagnostico").json()
    assert d["matriz_de_teste"] is True and d["rag_ligado"] is False
    assert {"categoria": "Condicao de saude", "declaracao": "Refluxo (DRGE)", "estado": "APROVADA",
            "ficha": "doencas/refluxo.md"} in d["declaracoes"]


def test_intolerancia_sem_id_vale_pela_exclusao_da_ficha(monkeypatch, tmp_path):
    """Uma intolerância sem ID do Planejador passa quando a ficha revisada traz o que excluir."""
    linhas = (DADOS / "matriz_politicas_teste.csv").read_text(encoding="utf-8-sig").splitlines()
    colunas = linhas[0].split(";")
    nova = dict.fromkeys(colunas, "")
    nova.update({"Categoria": "Intolerancia", "Declaracao do formulario": "Corantes alimentícios",
                 "Politica aprovada (manual)": "ATENDE", "IDs Planejador aprovados": "[]",
                 "Fonte/criterio de aprovacao": "teste", "Estado da revisao": "APROVADA",
                 "Ficha aprovada": "intolerancias/corantes.md"})
    matriz = tmp_path / "matriz.csv"
    matriz.write_text("\n".join([*linhas, ";".join(nova[c] for c in colunas)]) + "\n", encoding="utf-8")
    fichas = tmp_path / "fichas"
    (fichas / "intolerancias").mkdir(parents=True)
    corpo = "---\nexcluir_alimentos: {}\nrevisado_por: TESTE\n---\n# Corantes (FICHA DE TESTE)\n"
    monkeypatch.setenv("RATATOUILLE_MATRIZ_POLITICAS", str(matriz))
    monkeypatch.setenv("RATATOUILLE_FICHAS_DIR", str(fichas))
    cadastro = {**CADASTRO, "alergias": [], "condicoes_saude": [], "intolerancias": ["Corantes alimentícios"]}

    (fichas / "intolerancias" / "corantes.md").write_text(corpo.format("[]"), encoding="utf-8")
    r = criar(cadastro)
    assert r.status_code == 422
    assert "não tem restrição aplicável" in r.json()["detail"]

    (fichas / "intolerancias" / "corantes.md").write_text(corpo.format('["refrigerante"]'), encoding="utf-8")
    r = criar(cadastro)
    assert r.status_code == 200
    evitar = r.json()["preferencias"]["evitar"]
    assert [(e["termo"], e["origem"]) for e in evitar] == [("refrigerante", "guardiao")]


def test_bloco_da_ficha_aceita_lista_quebrada_pelo_prettier(tmp_path):
    from ratatouille_ai_api.integracao_guardiao import ler_bloco_ficha

    ficha = tmp_path / "ficha.md"
    ficha.write_text(
        '---\nexcluir_alimentos:\n  [\n    "refrigerante",\n    "gelatina",\n  ]\n'
        "excluir_criterios: []\nrevisado_por: TESTE\n---\n# Ficha\n",
        encoding="utf-8",
    )
    bloco = ler_bloco_ficha(ficha)
    assert bloco["excluir_alimentos"] == ["refrigerante", "gelatina"]
    assert bloco["revisado_por"] == "TESTE"
