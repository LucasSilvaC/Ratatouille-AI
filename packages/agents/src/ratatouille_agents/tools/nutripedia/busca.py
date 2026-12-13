"""Busca vetorial, por palavra-chave (BM25) e híbrida (fusão de rankings) sobre os trechos."""

import math
import re
import unicodedata
from collections import Counter
from dataclasses import dataclass

import numpy as np

from .trechos import Trecho

K = 5  # trechos enviados ao modelo; foi a melhor configuração na avaliação
CANDIDATOS = 20  # quantos resultados de cada busca entram na fusão
CONSTANTE_RRF = 60


@dataclass(frozen=True)
class Resultado:
    trecho: Trecho
    indice: int
    pontuacao: float  # pontuação da busca que produziu o resultado
    similaridade: float  # cosseno entre a pergunta e o trecho, de 0 a 1


def tokenizar(texto: str) -> list[str]:
    return [p for p in re.findall(r"\w+", texto.lower()) if len(p) >= 3]


def melhores(pontuacoes: np.ndarray, k: int) -> list[int]:
    """Índices das k maiores pontuações, da maior para a menor (empates mantêm a ordem original)."""
    return [int(i) for i in np.argsort(-pontuacoes, kind="stable")[:k]]


class IndiceDePalavras:
    """BM25: pontua os trechos pelas palavras da pergunta, valorizando as palavras raras."""

    def __init__(self, textos: list[str], k1: float = 1.5, b: float = 0.75):
        self.k1, self.b = k1, b
        self.contagens = [Counter(tokenizar(t)) for t in textos]
        self.tamanhos = [sum(c.values()) for c in self.contagens]
        self.tamanho_medio = (sum(self.tamanhos) / len(self.tamanhos)) if self.tamanhos else 0.0
        self.trechos_com_a_palavra: Counter[str] = Counter()
        for contagem in self.contagens:
            self.trechos_com_a_palavra.update(contagem.keys())

    def pontuar(self, consulta: str) -> np.ndarray:
        total = len(self.contagens)
        pontuacoes = np.zeros(total)
        for palavra in set(tokenizar(consulta)):
            n = self.trechos_com_a_palavra.get(palavra, 0)
            if n == 0:
                continue
            idf = math.log(1 + (total - n + 0.5) / (n + 0.5))
            for i, contagem in enumerate(self.contagens):
                f = contagem.get(palavra, 0)
                if f == 0:
                    continue
                ajuste_tamanho = 1 - self.b + self.b * self.tamanhos[i] / self.tamanho_medio
                pontuacoes[i] += idf * f * (self.k1 + 1) / (f + self.k1 * ajuste_tamanho)
        return pontuacoes


# Palavras dos títulos das fichas que não identificam uma condição ("Alergia a ovo" → ovo).
PALAVRAS_GENERICAS = {
    "alergia", "alergias", "alimentar", "alimentares", "alimentacao", "intolerancia", "doenca",
    "sindrome", "regras", "gerais", "que", "vale", "para", "todos", "tipos", "tipo", "sem", "com",
    "por", "dos", "das", "nao", "falta", "proteina", "alto", "altos", "aguda", "avancada", "dificuldade",
}
FICHAS_PRIORIZADAS = 2  # trechos de fichas citadas pelo nome que entram no começo do resultado


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto.lower()) if not unicodedata.combining(c))


def _palavras_do_nome(texto: str) -> set[str]:
    """Palavras que identificam uma condição, sem acento e sem o plural ("Crustáceos" → crustaceo).

    Números contam ("Diabetes tipo 1" ≠ "Diabetes tipo 2").
    """
    palavras = set()
    for p in re.findall(r"\w+", _sem_acento(texto)):
        if len(p) < 3 and not p.isdigit():
            continue
        if p in PALAVRAS_GENERICAS:
            continue
        palavras.add(p[:-1] if len(p) > 4 and p.endswith("s") else p)
    return palavras


def _mesma_palavra(a: str, b: str) -> bool:
    """Iguais, ou uma é a outra com uma letra a mais no fim (noz/noze)."""
    curta, longa = sorted((a, b), key=len)
    return longa.startswith(curta) and len(longa) - len(curta) <= 1


def fundir_rankings(*rankings: list[int], constante: int = CONSTANTE_RRF) -> dict[int, float]:
    """Reciprocal Rank Fusion: cada ranking soma 1 / (constante + posição) ao trecho."""
    pontos: dict[int, float] = {}
    for ranking in rankings:
        for posicao, indice in enumerate(ranking, start=1):
            pontos[indice] = pontos.get(indice, 0.0) + 1 / (constante + posicao)
    return pontos


class Nutripedia:
    """Busca na bibliografia de nutrição.

    `modelo` é qualquer objeto com `encode(texto, normalize_embeddings=True)`, como um
    SentenceTransformer. `vetores` são os embeddings normalizados dos trechos, na mesma ordem.
    """

    def __init__(self, trechos: list[Trecho], vetores: np.ndarray, modelo):
        if len(trechos) != len(vetores):
            raise ValueError("O número de trechos e de vetores precisa ser o mesmo.")
        self.trechos = trechos
        self.vetores = vetores
        self.modelo = modelo
        self.palavras = IndiceDePalavras([t.texto for t in trechos])
        # ficha → (palavras do título que identificam a condição, índices dos trechos dela)
        self.fichas: dict[str, tuple[set[str], list[int]]] = {}
        for i, t in enumerate(trechos):
            if t.arquivo.startswith("fichas/"):
                nome, indices = self.fichas.setdefault(t.arquivo, (_palavras_do_nome(t.texto.split(". ", 1)[0]), []))
                indices.append(i)

    def fichas_citadas(self, consulta: str) -> list[str]:
        """Fichas cujo título a pergunta cita pelo nome ("estilo alimentar: onívora" → onivora.md).

        Ficam as que casam mais palavras do título; no empate, a de título mais curto
        ("Doença celíaca" ganha de "Intolerância ao glúten (sensibilidade não celíaca)").
        Mais de 2 empatadas (ex.: só "diabetes") é ambíguo, e nenhuma é escolhida.
        """
        palavras = _palavras_do_nome(consulta)
        casadas = {}
        for arquivo, (nome, _) in self.fichas.items():
            n = sum(any(_mesma_palavra(palavra_do_nome, p) for p in palavras) for palavra_do_nome in nome)
            casadas[arquivo] = (n, n / len(nome)) if nome else (0, 0.0)
        mais_palavras = max((n for n, _ in casadas.values()), default=0)
        if mais_palavras == 0:
            return []
        empatadas = {arquivo: fracao for arquivo, (n, fracao) in casadas.items() if n == mais_palavras}
        if len(empatadas) > 2:
            return []
        maior_fracao = max(empatadas.values())
        return [arquivo for arquivo, fracao in empatadas.items() if fracao == maior_fracao]

    def _vetor(self, consulta: str) -> np.ndarray:
        return self.modelo.encode(consulta, normalize_embeddings=True)

    def _resultados(self, indices: list[int], pontuacoes, vetor: np.ndarray) -> list[Resultado]:
        return [
            Resultado(self.trechos[i], i, float(pontuacoes[i]), float(self.vetores[i] @ vetor))
            for i in indices
        ]

    def buscar_vetorial(self, consulta: str, k: int = K) -> list[Resultado]:
        vetor = self._vetor(consulta)
        pontuacoes = self.vetores @ vetor
        return self._resultados(melhores(pontuacoes, k), pontuacoes, vetor)

    def buscar_palavras(self, consulta: str, k: int = K) -> list[Resultado]:
        pontuacoes = self.palavras.pontuar(consulta)
        return self._resultados(melhores(pontuacoes, k), pontuacoes, self._vetor(consulta))

    def buscar_hibrida(self, consulta: str, k: int = K, candidatos: int = CANDIDATOS) -> list[Resultado]:
        vetor = self._vetor(consulta)
        por_vetor = melhores(self.vetores @ vetor, candidatos)
        por_palavra = melhores(self.palavras.pontuar(consulta), candidatos)
        pontos = fundir_rankings(por_vetor, por_palavra)
        # a ficha da condição citada pelo nome vem primeiro; o resto segue a fusão
        da_ficha = [i for arquivo in self.fichas_citadas(consulta) for i in self.fichas[arquivo][1]]
        da_ficha = sorted(da_ficha, key=lambda i: -float(self.vetores[i] @ vetor))[:min(FICHAS_PRIORIZADAS, k)]
        resto = [i for i in sorted(pontos, key=pontos.get, reverse=True) if i not in da_ficha]
        escolhidos = (da_ficha + resto)[:k]
        return self._resultados(escolhidos, {i: pontos.get(i, 0.0) for i in escolhidos}, vetor)
