"""Testes da Nutripédia que não precisam de rede, PDFs nem do modelo de embeddings."""

import numpy as np
import pytest

from ratatouille_agents.tools.nutripedia.busca import (
    IndiceDePalavras,
    Nutripedia,
    fundir_rankings,
    melhores,
    tokenizar,
)
from ratatouille_agents.tools.nutripedia.config import ler_env, obter_chave_gemini
from ratatouille_agents.tools.nutripedia.resposta import (
    FRASE_RECUSA,
    GeradorGemini,
    citou_fonte,
    eh_recusa,
    montar_prompt,
    responder,
)
from ratatouille_agents.tools.nutripedia.trechos import (
    Trecho,
    carregar_indice,
    carregar_ou_criar_indice,
    dividir_em_trechos,
    ler_documentos_markdown,
    ler_fichas,
    salvar_indice,
)


class ModeloFalso:
    """Embedding de mentira: conta palavras de um vocabulário fixo e normaliza."""

    VOCABULARIO = ["gluten", "aveia", "diabetes", "insulina", "alergia", "amendoim"]

    def encode(self, texto, normalize_embeddings=True):
        palavras = tokenizar(texto)
        vetor = np.array([palavras.count(p) for p in self.VOCABULARIO], dtype=float) + 1e-6
        return vetor / np.linalg.norm(vetor)


TRECHOS = [
    Trecho("celiaca.pdf", 1, "A aveia pode conter gluten por contaminação cruzada no processamento."),
    Trecho("diabetes.pdf", 2, "O diabetes envolve a insulina e o controle da glicemia ao longo do dia."),
    Trecho("alergia.pdf", 3, "A alergia ao amendoim costuma persistir na vida adulta."),
    Trecho("guia.pdf", 4, "Prefira alimentos in natura e minimamente processados."),
]


@pytest.fixture
def nutripedia():
    modelo = ModeloFalso()
    vetores = np.array([modelo.encode(t.texto) for t in TRECHOS])
    return Nutripedia(TRECHOS, vetores, modelo)


# ---------- trechos ----------


def test_texto_curto_vira_um_trecho():
    assert dividir_em_trechos("arroz e feijão") == ["arroz e feijão"]


def test_trechos_respeitam_tamanho_e_se_sobrepoem():
    texto = " ".join(f"palavra{i}" for i in range(300))
    trechos = dividir_em_trechos(texto, tamanho=100, sobreposicao=20)
    assert len(trechos) > 1
    assert all(len(t) <= 100 for t in trechos)
    assert trechos[0].split()[-1] in trechos[1]  # a sobreposição repete o fim do trecho anterior
    assert trechos[-1].endswith("palavra299")


def test_fim_do_trecho_nao_parte_palavras():
    # Só o fim é cortado num espaço; o início do trecho seguinte (fim - sobreposição)
    # pode cair no meio de uma palavra. É o comportamento avaliado e usado no índice atual.
    texto = " ".join(["nutricao"] * 200)
    for trecho in dividir_em_trechos(texto, tamanho=100, sobreposicao=20):
        assert trecho.endswith("nutricao")


def test_indice_salvo_e_carregado(tmp_path):
    vetores = np.eye(len(TRECHOS))
    salvar_indice(tmp_path, TRECHOS, vetores)
    trechos, carregados = carregar_indice(tmp_path)
    assert trechos == TRECHOS
    assert np.array_equal(carregados, vetores)


def test_indice_ausente_devolve_none(tmp_path):
    assert carregar_indice(tmp_path / "nao-existe") is None


FICHA = """# Alergia a ovo

Tipo: alergia. Revisão por nutricionista: pendente.

## O que excluir

O **ovo** e todos os derivados: clara, gema, albumina, ovalbumina, lisozima e lecitina de ovo.

## Vazia

curta

## Fontes

- Anvisa. Perguntas e respostas sobre rotulagem de alimentos alergênicos, 6ª ed., 2024.
"""


def test_ficha_vira_um_trecho_por_secao_com_o_titulo(tmp_path):
    pasta = tmp_path / "fichas" / "alergias"
    pasta.mkdir(parents=True)
    (pasta / "ovo.md").write_text(FICHA, encoding="utf-8")
    (pasta / "README.md").write_text("# Leia-me\n\nNão é ficha, não entra no índice de jeito nenhum.", encoding="utf-8")
    trechos = ler_fichas(tmp_path / "fichas")
    assert [(t.arquivo, t.pagina) for t in trechos] == [("fichas/alergias/ovo.md", 1)]
    assert trechos[0].texto.startswith("Alergia a ovo. O que excluir: O ovo e todos")
    assert "**" not in trechos[0].texto


class ModeloEmLote:
    def __init__(self):
        self.chamadas = 0

    def encode(self, textos, normalize_embeddings=True, show_progress_bar=False):
        self.chamadas += 1
        return np.ones((len(textos), 2))


def test_indice_e_recriado_quando_entra_uma_ficha(tmp_path):
    pdfs, indice, fichas = tmp_path / "pdfs", tmp_path / "indice", tmp_path / "fichas"
    pdfs.mkdir()
    fichas.mkdir()
    (fichas / "ovo.md").write_text(FICHA, encoding="utf-8")
    modelo = ModeloEmLote()
    carregar_ou_criar_indice(pdfs, indice, modelo, fichas)
    carregar_ou_criar_indice(pdfs, indice, modelo, fichas)
    assert modelo.chamadas == 1  # nada mudou: usa o índice salvo
    (fichas / "leite.md").write_text(FICHA.replace("ovo", "leite"), encoding="utf-8")
    trechos, _ = carregar_ou_criar_indice(pdfs, indice, modelo, fichas)
    assert modelo.chamadas == 2
    assert {t.arquivo for t in trechos} == {"fichas/ovo.md", "fichas/leite.md"}
    (fichas / "ovo.md").write_text(FICHA + "\n## Nova seção\n\nTexto novo, longo o bastante para virar um trecho do índice.\n",
                                   encoding="utf-8")
    carregar_ou_criar_indice(pdfs, indice, modelo, fichas)
    assert modelo.chamadas == 3  # ficha editada também recria


PCDT = """<!-- source: https://www.gov.br/conitec/pcdt-exemplo.pdf -->

###### PORTARIA Nº 1, DE 1 DE JANEIRO DE 2020

Aprova o protocolo. Texto curto.

# PROTOCOLO CLÍNICO E DIRETRIZES TERAPÊUTICAS DA DOENÇA CELÍACA

#### 1. TRATAMENTO

O tratamento é a [dieta isenta de glúten](https://exemplo.gov.br/dieta) por toda a vida, com
leitura de rótulos. ![figura](imagem.png)

| Alimento | Pode? |
| --- | --- |
| Arroz | Sim, é naturalmente isento de glúten |

###### Ficha catalográfica

curta
"""


def test_pcdt_vira_trechos_com_o_nome_do_protocolo(tmp_path):
    pasta = tmp_path / "pcdt"
    pasta.mkdir()
    (pasta / "7.md").write_text(PCDT, encoding="utf-8")
    trechos = ler_documentos_markdown(pasta)
    assert len(trechos) == 1  # portaria e ficha catalográfica são curtas demais
    trecho = trechos[0]
    assert trecho.arquivo == "pcdt/7.md"
    assert trecho.texto.startswith("PCDT Doença celíaca. 1. TRATAMENTO: O tratamento é a dieta isenta")
    for sujeira in ("](", "http", "|", "---", "<!--", "imagem.png"):
        assert sujeira not in trecho.texto
    assert "Arroz Sim, é naturalmente isento de glúten" in trecho.texto


def test_indice_inclui_pcdt_e_recria_quando_entra_um(tmp_path):
    pdfs, indice, fichas, pcdt = (tmp_path / n for n in ("pdfs", "indice", "fichas", "pcdt"))
    for pasta in (pdfs, fichas, pcdt):
        pasta.mkdir()
    (fichas / "ovo.md").write_text(FICHA, encoding="utf-8")
    modelo = ModeloEmLote()
    carregar_ou_criar_indice(pdfs, indice, modelo, fichas, pcdt)
    (pcdt / "7.md").write_text(PCDT, encoding="utf-8")
    trechos, _ = carregar_ou_criar_indice(pdfs, indice, modelo, fichas, pcdt)
    assert modelo.chamadas == 2
    assert {t.arquivo for t in trechos} == {"fichas/ovo.md", "pcdt/7.md"}


# ---------- busca ----------


FICHAS_DE_BUSCA = [
    Trecho("fichas/estilos/onivora.md", 1, "Alimentação onívora. O que é: come alimentos de origem vegetal e animal."),
    Trecho("fichas/doencas/diabetes-tipo-1.md", 1, "Diabetes tipo 1. O que é: o corpo não produz insulina."),
    Trecho("fichas/doencas/diabetes-tipo-2.md", 1, "Diabetes tipo 2 e pré-diabetes. O que evitar: ultraprocessados."),
    Trecho("fichas/doencas/diabetes-gestacional.md", 1, "Diabetes gestacional. O que é: diabetes na gravidez."),
    Trecho("fichas/intolerancias/frutose.md", 1, "Intolerância à frutose. O que excluir: mel e xarope de milho."),
    Trecho("fichas/intolerancias/frutos-do-mar.md", 1, "Intolerância a frutos do mar. O que excluir: camarão."),
]


@pytest.fixture
def com_fichas():
    trechos = TRECHOS + FICHAS_DE_BUSCA
    modelo = ModeloFalso()
    return Nutripedia(trechos, np.array([modelo.encode(t.texto) for t in trechos]), modelo)


@pytest.mark.parametrize(("consulta", "esperadas"), [
    ("Quais orientações a bibliografia apresenta para estilo alimentar: onivora?", ["fichas/estilos/onivora.md"]),
    ("condição de saúde: Diabetes tipo 1", ["fichas/doencas/diabetes-tipo-1.md"]),
    ("Diabetes tipo 2 / pré-diabetes", ["fichas/doencas/diabetes-tipo-2.md"]),
    ("intolerância: Frutose", ["fichas/intolerancias/frutose.md"]),
    ("Qual hormônio está envolvido no diabetes?", []),  # 3 fichas empatadas: ambíguo
    ("A aveia contém gluten?", []),
])
def test_fichas_citadas_pelo_nome(com_fichas, consulta, esperadas):
    assert com_fichas.fichas_citadas(consulta) == esperadas


def test_ficha_citada_vem_primeiro_na_busca_hibrida(com_fichas):
    resultados = com_fichas.buscar_hibrida("Orientações de alimentação e gluten para estilo alimentar: onívora", k=3)
    assert resultados[0].trecho.arquivo == "fichas/estilos/onivora.md"
    assert len({r.indice for r in resultados}) == 3  # sem repetir trechos


def test_tokenizar_ignora_palavras_curtas_e_caixa():
    assert tokenizar("A Aveia é de 2 tipos") == ["aveia", "tipos"]


def test_melhores_ordena_e_desempata_pela_ordem_original():
    assert melhores(np.array([0.1, 0.9, 0.9, 0.5]), 3) == [1, 2, 3]


def test_bm25_prefere_o_trecho_com_a_palavra_rara():
    indice = IndiceDePalavras([t.texto for t in TRECHOS])
    pontuacoes = indice.pontuar("amendoim")
    assert int(np.argmax(pontuacoes)) == 2
    assert pontuacoes[0] == 0


def test_bm25_sem_palavras_conhecidas_da_zero():
    indice = IndiceDePalavras([t.texto for t in TRECHOS])
    assert not indice.pontuar("xyz qwerty").any()


def test_fusao_premia_quem_aparece_nos_dois_rankings():
    pontos = fundir_rankings([0, 1, 2], [2, 3, 0])
    assert max(pontos, key=pontos.get) in (0, 2)
    assert pontos[0] > pontos[1] and pontos[2] > pontos[3]


def test_buscas_encontram_o_trecho_certo(nutripedia):
    for buscar in (nutripedia.buscar_vetorial, nutripedia.buscar_palavras, nutripedia.buscar_hibrida):
        resultados = buscar("A aveia tem gluten?", 2)
        assert resultados[0].trecho.arquivo == "celiaca.pdf"
        assert 0.0 <= resultados[0].similaridade <= 1.0 + 1e-9


def test_hibrida_devolve_k_resultados_sem_repetir(nutripedia):
    resultados = nutripedia.buscar_hibrida("insulina e diabetes", k=3)
    assert len(resultados) == 3
    assert len({r.indice for r in resultados}) == 3


def test_trechos_e_vetores_precisam_combinar():
    with pytest.raises(ValueError):
        Nutripedia(TRECHOS, np.zeros((2, 6)), ModeloFalso())


# ---------- resposta ----------


def test_prompt_numera_trechos_com_fonte(nutripedia):
    prompt = montar_prompt("A aveia tem gluten?", nutripedia.buscar_hibrida("aveia gluten", 2))
    assert "[1] (celiaca.pdf, página 1)" in prompt
    assert "[2] (" in prompt
    assert FRASE_RECUSA in prompt
    assert "Resumo:" in prompt and "sobrescrito" in prompt
    assert prompt.rstrip().endswith("RESPOSTA:")


@pytest.mark.parametrize(
    "texto, esperado",
    [
        (f"Desculpe, {FRASE_RECUSA}.", True),
        ("A bibliografia consultada não traz essa informação.", True),
        ("A aveia pode conter glúten [1].", False),
    ],
)
def test_detecta_recusa(texto, esperado):
    assert eh_recusa(texto) is esperado


def test_detecta_citacao():
    assert citou_fonte("Resumo: sim, contém¹².")
    assert citou_fonte("Pode haver contaminação⁴.")
    assert citou_fonte("Sim, contém [2][4].")  # formato antigo continua aceito
    assert not citou_fonte("Sim, contém.")
    assert not citou_fonte("Contém 1 g por porção.")


class _Resposta:
    def __init__(self, text):
        self.text = text


class ClienteFalso:
    """Imita genai.Client: falha nos modelos indicados e responde no primeiro que sobrar."""

    def __init__(self, falhas):
        self.falhas = falhas
        self.chamados = []
        self.models = self

    def generate_content(self, model, contents):
        self.chamados.append(model)
        if model in self.falhas:
            raise RuntimeError(self.falhas[model])
        return _Resposta(f"Resposta de {model} [1]")


def test_gerador_usa_o_proximo_modelo_e_tira_o_que_estourou_a_cota():
    cliente = ClienteFalso({"a": "429 RESOURCE_EXHAUSTED"})
    gerador = GeradorGemini(cliente=cliente, modelos=["a", "b"], pausa=0)
    texto, modelo = gerador.gerar("oi")
    assert modelo == "b" and "b" in texto
    assert gerador.modelos == ["b"]


def test_gerador_desiste_depois_das_tentativas():
    cliente = ClienteFalso({"a": "500", "b": "timeout"})
    gerador = GeradorGemini(cliente=cliente, modelos=["a", "b"], tentativas=2, pausa=0)
    with pytest.raises(RuntimeError):
        gerador.gerar("oi")
    assert cliente.chamados == ["a", "b", "a", "b"]


def test_gerador_sem_chave_avisa():
    with pytest.raises(ValueError):
        GeradorGemini(chave=None)


def test_responder_devolve_texto_modelo_e_fontes(nutripedia):
    gerador = GeradorGemini(cliente=ClienteFalso({}), modelos=["m"], pausa=0)
    resposta = responder(nutripedia, gerador, "A aveia tem gluten?", k=2)
    assert resposta.modelo == "m"
    assert resposta.citou_fonte and not resposta.recusou
    assert len(resposta.fontes) == 2
    assert resposta.fontes[0].trecho.arquivo == "celiaca.pdf"


# ---------- configuração ----------


def test_ler_env_ignora_comentarios_e_aspas(tmp_path):
    arquivo = tmp_path / ".env"
    arquivo.write_text('# comentário\n\nPOSTGRES_DB=x\nGEMINI_API_KEY="abc"\n', encoding="utf-8")
    assert ler_env(arquivo) == {"POSTGRES_DB": "x", "GEMINI_API_KEY": "abc"}


def test_chave_do_ambiente_tem_prioridade(tmp_path, monkeypatch):
    arquivo = tmp_path / ".env"
    arquivo.write_text("GEMINI_API_KEY=do-arquivo\n", encoding="utf-8")
    monkeypatch.setenv("GEMINI_API_KEY", "do-ambiente")
    assert obter_chave_gemini(arquivo) == "do-ambiente"
    monkeypatch.delenv("GEMINI_API_KEY")
    assert obter_chave_gemini(arquivo) == "do-arquivo"
    assert obter_chave_gemini(tmp_path / "nao-existe") is None
