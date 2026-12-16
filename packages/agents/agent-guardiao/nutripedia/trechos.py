"""Leitura dos PDFs, divisão em trechos e índice de embeddings guardado em disco."""

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

TAMANHO = 500
SOBREPOSICAO = 100
MINIMO = 50  # páginas e trechos com menos caracteres são descartados


@dataclass(frozen=True)
class Trecho:
    arquivo: str
    pagina: int
    texto: str


def dividir_em_trechos(texto: str, tamanho: int = TAMANHO, sobreposicao: int = SOBREPOSICAO) -> list[str]:
    """Divide o texto em trechos de até `tamanho` caracteres que se sobrepõem.

    O corte é feito no último espaço da segunda metade do trecho, para não partir palavras.
    """
    trechos = []
    inicio = 0
    while inicio < len(texto):
        fim = inicio + tamanho
        if fim < len(texto):
            espaco = texto.rfind(" ", inicio + tamanho // 2, fim)
            if espaco != -1:
                fim = espaco
        trechos.append(texto[inicio:fim].strip())
        if fim >= len(texto):
            break
        inicio = fim - sobreposicao
    return trechos


def ler_pdfs(pasta: Path) -> list[Trecho]:
    """Lê todos os PDFs da pasta. PDFs escaneados (sem texto) ficam de fora, com aviso."""
    from pypdf import PdfReader

    arquivos = sorted(pasta.glob("*.pdf"))
    if not arquivos:
        raise FileNotFoundError(f"Nenhum PDF encontrado em {pasta}")
    trechos = []
    for caminho in arquivos:
        com_texto = 0
        for numero, pagina in enumerate(PdfReader(caminho).pages, start=1):
            texto = " ".join((pagina.extract_text() or "").split())
            if len(texto) < MINIMO:
                continue
            com_texto += 1
            trechos.extend(
                Trecho(caminho.name, numero, pedaco)
                for pedaco in dividir_em_trechos(texto)
                if len(pedaco) >= MINIMO
            )
        aviso = "  (sem texto: PDF escaneado, ficou de fora)" if com_texto == 0 else ""
        print(f"  {com_texto:4d} páginas | {caminho.name}{aviso}")
    return trechos


def _limpar_markdown(texto: str) -> str:
    return " ".join(texto.replace("**", "").replace("`", "").split())


def ler_fichas(pasta: Path) -> list[Trecho]:
    """Lê as fichas em Markdown (subpastas incluídas): um trecho por seção `## `.

    Cada trecho começa com o título da ficha e o da seção, para a busca saber de que alergia
    ou doença ele fala. `pagina` guarda o número da seção. Seções longas são divididas. O
    cabeçalho antes da primeira seção (tipo, status) e a seção "Fontes" ficam de fora do
    índice; continuam na ficha para quem lê.
    """
    trechos = []
    for caminho in sorted(pasta.rglob("*.md")):
        if caminho.name.lower() == "readme.md":
            continue
        nome = caminho.relative_to(pasta.parent).as_posix()
        titulo, secoes, atual = caminho.stem, [], None
        for linha in caminho.read_text(encoding="utf-8").splitlines():
            if linha.startswith("# "):
                titulo = linha[2:].strip()
            elif linha.startswith("## "):
                atual = [linha[3:].strip(), []]
                secoes.append(atual)
            elif atual is None:
                continue  # cabeçalho da ficha (tipo, status, revisão): metadado, não entra na busca
            else:
                atual[1].append(linha)
        for numero, (secao, linhas) in enumerate(secoes, start=1):
            corpo = _limpar_markdown("\n".join(linhas))
            if len(corpo) < MINIMO or secao.lower() == "fontes":  # a lista de fontes só atrapalha a busca
                continue
            prefixo = f"{titulo}. {secao}: "
            trechos.extend(
                Trecho(nome, numero, prefixo + pedaco)
                for pedaco in dividir_em_trechos(corpo, TAMANHO - len(prefixo))
            )
        print(f"  {len(secoes):4d} seções  | {nome}")
    return trechos


def salvar_indice(pasta: Path, trechos: list[Trecho], vetores: np.ndarray) -> None:
    pasta.mkdir(parents=True, exist_ok=True)
    np.save(pasta / "vetores.npy", vetores)
    with open(pasta / "trechos.json", "w", encoding="utf-8") as f:
        json.dump([asdict(t) for t in trechos], f, ensure_ascii=False)


def carregar_indice(pasta: Path) -> tuple[list[Trecho], np.ndarray] | None:
    arq_vetores, arq_trechos = pasta / "vetores.npy", pasta / "trechos.json"
    if not (arq_vetores.exists() and arq_trechos.exists()):
        return None
    with open(arq_trechos, encoding="utf-8") as f:
        trechos = [Trecho(**t) for t in json.load(f)]
    return trechos, np.load(arq_vetores)


def _arquivos_de_origem(pasta_pdfs: Path, pasta_fichas: Path | None) -> dict[str, str]:
    caminhos = [("pdf/" + p.name, p) for p in sorted(pasta_pdfs.glob("*.pdf"))]
    if pasta_fichas is not None and pasta_fichas.exists():
        caminhos += [
            ("ficha/" + p.relative_to(pasta_fichas).as_posix(), p)
            for p in sorted(pasta_fichas.rglob("*.md"))
            if p.name.lower() != "readme.md"
        ]
    return {nome: hashlib.sha256(caminho.read_bytes()).hexdigest() for nome, caminho in caminhos}


def carregar_ou_criar_indice(pasta_pdfs: Path, pasta_indice: Path, modelo,
                             pasta_fichas: Path | None = None, *, modelo_id: str | None = None) -> tuple[list[Trecho], np.ndarray]:
    nome_modelo = modelo_id or getattr(modelo, "model_name_or_path", None)
    identidade_modelo = nome_modelo or f"{type(modelo).__module__}.{type(modelo).__qualname__}"
    dimensao = getattr(modelo, "get_sentence_embedding_dimension", lambda: None)()
    origem = {
        "versao": 2, "arquivos": _arquivos_de_origem(pasta_pdfs, pasta_fichas),
        "modelo": identidade_modelo, "dimensao": dimensao,
    }
    arq_origem = pasta_indice / "origem.json"
    salvo = carregar_indice(pasta_indice)
    if salvo is not None and arq_origem.exists():
        anterior = json.loads(arq_origem.read_text(encoding="utf-8"))
        if anterior == origem:
            return salvo
    print("Criando o índice a partir dos PDFs e das fichas (leva cerca de 1 minuto)...")
    tem_fichas = pasta_fichas is not None and pasta_fichas.exists()
    trechos = ler_pdfs(pasta_pdfs) if any(pasta_pdfs.glob("*.pdf")) or not tem_fichas else []
    if tem_fichas:
        trechos += ler_fichas(pasta_fichas)
    if not trechos:
        raise FileNotFoundError(f"Nenhum PDF ou ficha com texto em {pasta_pdfs} e {pasta_fichas}")
    vetores = modelo.encode([t.texto for t in trechos], normalize_embeddings=True, show_progress_bar=True)
    salvar_indice(pasta_indice, trechos, vetores)
    arq_origem.write_text(json.dumps(origem, ensure_ascii=False, sort_keys=True), encoding="utf-8")
    return trechos, vetores
