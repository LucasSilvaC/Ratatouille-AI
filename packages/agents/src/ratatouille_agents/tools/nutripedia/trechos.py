"""Leitura dos PDFs, divisão em trechos e índice de embeddings guardado em disco."""

import json
import re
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


_COMENTARIO = re.compile(r"<!--.*?-->", re.S)
_IMAGEM = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
_TAG = re.compile(r"</?[a-zA-Z][^>]*>")
_TITULO_PCDT = re.compile(
    r"PROTOCOLOS? CL[IÍ]NICOS? E DIRE?T\w* TERAP[EÊ]UTICAS?\s+(?:D[AOE]S?\s+)?(.{3,90})", re.I)


def _limpar_documento(texto: str) -> str:
    texto = _IMAGEM.sub(" ", _COMENTARIO.sub(" ", texto))
    texto = _TAG.sub(" ", _LINK.sub(r"\1", texto))
    texto = texto.replace("\\|", " ").replace("|", " ").replace("---", " ")
    return _limpar_markdown(texto)


def _titulo_do_documento(linhas: list[str], reserva: str) -> str:
    """O nome do protocolo (ex.: "PCDT Sobrepeso e Obesidade em Adultos") ou o primeiro título."""
    titulos = [_limpar_documento(linha.lstrip("#")) for linha in linhas if linha.startswith("#")]
    for titulo in titulos + [_limpar_documento(linha) for linha in linhas[:80]]:
        achado = _TITULO_PCDT.search(titulo)
        if achado:
            nome = achado.group(1).strip(" .:-")
            return "PCDT " + (nome.capitalize() if nome.isupper() else nome)
    return titulos[0] if titulos else reserva


def ler_documentos_markdown(pasta: Path) -> list[Trecho]:
    """Lê documentos longos já convertidos para Markdown (ex.: os PCDTs do Conitec).

    Cada título (`#` a `######`) abre uma seção; `pagina` guarda o número da seção. Cada trecho
    começa com o nome do documento e o da seção, como nas fichas. Links, imagens, tabelas e o
    comentário com a URL de origem são limpos; seções curtas (créditos, ficha catalográfica)
    ficam de fora.
    """
    trechos = []
    for caminho in sorted(pasta.glob("*.md")):
        if caminho.name.lower() == "readme.md":
            continue
        linhas = caminho.read_text(encoding="utf-8").splitlines()
        titulo = _titulo_do_documento(linhas, caminho.stem)
        nome = caminho.relative_to(pasta.parent).as_posix()
        secoes = [["", []]]  # o texto antes do primeiro título é a seção sem nome
        for linha in linhas:
            if linha.startswith("#"):
                secoes.append([_limpar_documento(linha.lstrip("#"))[:80], []])
            else:
                secoes[-1][1].append(linha)
        quantos = 0
        for numero, (secao, corpo_linhas) in enumerate(secoes, start=1):
            corpo = _limpar_documento("\n".join(corpo_linhas))
            if len(corpo) < MINIMO:
                continue
            prefixo = f"{titulo}. {secao}: " if secao else f"{titulo}: "
            pedacos = [p for p in dividir_em_trechos(corpo, TAMANHO - len(prefixo)) if len(p) >= MINIMO]
            trechos.extend(Trecho(nome, numero, prefixo + p) for p in pedacos)
            quantos += len(pedacos)
        print(f"  {quantos:5d} trechos | {nome} | {titulo[:70]}")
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


def _arquivos_de_origem(pasta_pdfs: Path, pasta_fichas: Path | None,
                        pasta_pcdt: Path | None = None) -> set[str]:
    """PDFs pelo nome; Markdown (fichas e PCDTs) pelo nome e tamanho, para que editar recrie o índice."""
    nomes = {p.name for p in pasta_pdfs.glob("*.pdf")}
    for pasta, arquivos in ((pasta_fichas, "rglob"), (pasta_pcdt, "glob")):
        if pasta is not None and pasta.exists():
            nomes |= {f"{p.relative_to(pasta.parent).as_posix()}:{p.stat().st_size}"
                      for p in getattr(pasta, arquivos)("*.md") if p.name.lower() != "readme.md"}
    return nomes


def carregar_ou_criar_indice(pasta_pdfs: Path, pasta_indice: Path, modelo,
                             pasta_fichas: Path | None = None,
                             pasta_pcdt: Path | None = None) -> tuple[list[Trecho], np.ndarray]:
    """Usa o índice salvo; se não existir, lê PDFs, fichas e PCDTs, calcula os embeddings e salva.

    O índice é recriado sozinho quando entra ou sai um arquivo, ou quando um Markdown muda de
    tamanho. Ao trocar o conteúdo de um PDF mantendo o nome, apague a pasta do índice.
    """
    origem = _arquivos_de_origem(pasta_pdfs, pasta_fichas, pasta_pcdt)
    arq_origem = pasta_indice / "origem.json"
    salvo = carregar_indice(pasta_indice)
    if salvo is not None:
        # índice antigo, sem origem.json: só PDFs; vale enquanto não houver fichas
        anterior = (set(json.loads(arq_origem.read_text(encoding="utf-8"))) if arq_origem.exists()
                    else {p.name for p in pasta_pdfs.glob("*.pdf")})
        if anterior == origem:
            return salvo
    print("Criando o índice a partir dos PDFs e das fichas (leva cerca de 1 minuto)...")
    tem_fichas = pasta_fichas is not None and pasta_fichas.exists()
    trechos = ler_pdfs(pasta_pdfs) if any(pasta_pdfs.glob("*.pdf")) or not tem_fichas else []
    if tem_fichas:
        trechos += ler_fichas(pasta_fichas)
    if pasta_pcdt is not None and pasta_pcdt.exists():
        trechos += ler_documentos_markdown(pasta_pcdt)
    if not trechos:
        raise FileNotFoundError(f"Nenhum PDF ou ficha com texto em {pasta_pdfs} e {pasta_fichas}")
    vetores = modelo.encode([t.texto for t in trechos], normalize_embeddings=True, show_progress_bar=True)
    salvar_indice(pasta_indice, trechos, vetores)
    arq_origem.write_text(json.dumps(sorted(origem), ensure_ascii=False), encoding="utf-8")
    return trechos, vetores
