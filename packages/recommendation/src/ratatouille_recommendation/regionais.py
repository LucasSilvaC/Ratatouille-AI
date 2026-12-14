"""
Alimentos regionais: o que o livro "Alimentos regionais brasileiros" (Ministério da Saúde, 2ª ed., 2015) lista
para cada região, ligado aos códigos da TBCA (dados/alimentos_regionais.csv).

A lista vem do Quadro 1 de Silva, Louzada e Levy (2022), "Disponibilidade domiciliar de alimentos regionais no
Brasil: distribuição e evolução 2002-2018" (Segurança Alimentar e Nutricional, v. 29, e022007), feito a partir do
livro. A ligação aos códigos é por nome (scripts/montar_regionais.py): o nome do alimento tem que abrir a
descrição da TBCA. Alimento sem código na TBCA fica com o código vazio (não é inventado).

Entram no prato só frutas, legumes e verduras, leguminosas e tubérculos, raízes e cereais; temperos e farinhas
ficam fora (coluna tipo).

Uso:
  * Montador: uma vaga sorteada de legumes, verduras e frutas vai para um regional da região da pessoa (ou da
    de origem), entre os códigos da despensa (com porção da POF);
  * Avaliador: bônus pequeno na nota por alimento regional;
  * qualitativo: etiqueta "regional do <região>" e a conta no resumo do dia.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

ARQ_REGIONAIS = Path(__file__).resolve().parent / "dados" / "alimentos_regionais.csv"
TIPOS_NO_PRATO = ("fruta", "legumes", "leguminosa", "carboidrato")


@lru_cache(maxsize=1)
def tabela() -> pd.DataFrame:
    t = pd.read_csv(ARQ_REGIONAIS, dtype={"codigo": str}, keep_default_na=False)
    return t[(t.codigo != "") & t.tipo.isin(TIPOS_NO_PRATO)]


def regionais_de(regioes) -> dict[str, str]:
    """{código TBCA: região} dos alimentos regionais das regiões dadas, na ordem dada (a primeira vence quando o
    alimento é regional das duas). "Brasil" e regiões desconhecidas não têm regionais."""
    t = tabela()
    saida: dict[str, str] = {}
    for r in regioes:
        for c in t[t.regiao == r].codigo:
            saida.setdefault(c, r)
    return saida
