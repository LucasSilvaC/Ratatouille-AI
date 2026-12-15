"""
Relatório de monitoramento a partir dos eventos gravados pela API (RATATOUILLE_MLOPS_DIR/eventos/*.jsonl).

    uv run python scripts/relatorio_mlops.py --pasta ../../.mlops            # imprime em Markdown
    uv run python scripts/relatorio_mlops.py --pasta ../../.mlops --saida relatorio.md

Seções: versões em uso, Guardião (sessões criadas e recusas por status), qualidade das opções por semana
(refeições sem opção segura, concordância com o Avaliador, trocas), aprendizado do bandit (concordância
pela ordem da escolha de cada pessoa), variedade das escolhas por dia e serviço (tempo e erros por rota).
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from ratatouille_ai_api.mlops import ler_eventos

FAIXAS_ESCOLHA = ((1, 10), (11, 30), (31, 100), (101, None))


def _semana(ts: str) -> str:
    ano, semana, _ = datetime.fromisoformat(ts).isocalendar()
    return f"{ano}-S{semana:02d}"


def _pct(a: int, b: int) -> str:
    return f"{100 * a / b:.0f}%" if b else "—"


def _tabela(cabecalho: list[str], linhas: list[list]) -> list[str]:
    saida = ["| " + " | ".join(cabecalho) + " |", "|" + "---|" * len(cabecalho)]
    saida += ["| " + " | ".join(str(c) for c in linha) + " |" for linha in linhas]
    return saida + [""]


def relatorio(eventos: list[dict]) -> str:
    por_tipo = defaultdict(list)
    for e in eventos:
        por_tipo[e["tipo"]].append(e)
    out = ["# Relatório de MLOps do RatatouilleAI", "",
           f"{len(eventos)} eventos, de {eventos[0]['ts'][:10]} a {eventos[-1]['ts'][:10]}." if eventos
           else "Nenhum evento.", ""]
    if not eventos:
        return "\n".join(out)

    # versões
    versoes = Counter(e["versao"] for e in por_tipo["sessao_criada"])
    out += ["## Versões em uso", ""]
    out += _tabela(["id das versões", "sessões"], [[v, n] for v, n in versoes.most_common()])

    # Guardião
    criadas = len(por_tipo["sessao_criada"])
    recusas = Counter(e["status"] for e in por_tipo["guardiao_recusou"])
    total = criadas + sum(recusas.values())
    out += ["## Guardião", ""]
    linhas = [["sessão criada", criadas, _pct(criadas, total)]]
    linhas += [[status, n, _pct(n, total)] for status, n in recusas.most_common()]
    out += _tabela(["resultado do cadastro", "n", "%"], linhas)
    recuperados = sum(e.get("estado_recuperado", False) for e in por_tipo["sessao_criada"])
    out += [f"Sessões que retomaram o estado salvo do bandit: {recuperados} de {criadas}.", ""]

    # qualidade por semana
    semanas = defaultdict(Counter)
    for e in eventos:
        s = _semana(e["ts"])
        if e["tipo"] == "opcoes_mostradas":
            semanas[s]["mostradas"] += 1
        elif e["tipo"] == "sem_opcao_segura":
            semanas[s]["mostradas"] += 1
            semanas[s]["sem_opcao"] += 1
        elif e["tipo"] == "escolha":
            semanas[s]["escolhas"] += 1
            semanas[s]["maior_nota"] += bool(e.get("maior_nota"))
        elif e["tipo"] == "troca":
            semanas[s]["trocas"] += 1
    out += ["## Opções e escolhas por semana", "",
            ("Concordância = a pessoa escolheu a opção de maior nota do Avaliador. Com 3 opções, escolher ao "
             "acaso dá cerca de 33%."), ""]
    out += _tabela(["semana", "refeições mostradas", "sem opção segura", "escolhas", "concordância",
                    "trocas de item"],
                   [[s, c["mostradas"], _pct(c["sem_opcao"], c["mostradas"]), c["escolhas"],
                     _pct(c["maior_nota"], c["escolhas"]), c["trocas"]]
                    for s, c in sorted(semanas.items())])

    # aprendizado: concordância pela ordem da escolha de cada pessoa
    ordem = Counter()
    faixas = defaultdict(lambda: [0, 0])
    for e in por_tipo["escolha"]:
        if not e.get("pessoa"):
            continue
        ordem[e["pessoa"]] += 1
        n = ordem[e["pessoa"]]
        for ini, fim in FAIXAS_ESCOLHA:
            if n >= ini and (fim is None or n <= fim):
                faixas[(ini, fim)][0] += bool(e.get("maior_nota"))
                faixas[(ini, fim)][1] += 1
    out += ["## Aprendizado do bandit", "",
            ("Concordância pela ordem da escolha de cada pessoa (só pessoas com chave). Se o bandit aprende "
             "o gosto, a concordância sobe nas faixas mais adiante."), ""]
    out += _tabela(["escolhas da pessoa", "escolhas", "concordância"],
                   [[f"{ini}–{fim}" if fim else f"{ini}+", t, _pct(a, t)]
                    for (ini, fim), (a, t) in sorted(faixas.items())])

    # variedade
    dia = defaultdict(set)
    for e in por_tipo["escolha"]:
        dia[(e.get("pessoa") or e["sessao"], e["data"])].update(e["codigos"])
    if dia:
        n = np.array([len(c) for c in dia.values()])
        out += ["## Variedade", "",
                (f"Alimentos diferentes escolhidos por pessoa e dia: média {n.mean():.1f}, mínimo {n.min()}, "
                 f"máximo {n.max()} ({len(n)} pessoa-dias)."), ""]

    # serviço
    rotas = defaultdict(list)
    erros = Counter()
    for e in por_tipo["requisicao"]:
        rotas[e["rota"]].append(e["ms"])
        erros[e["rota"]] += e["status"] >= 500
    out += ["## Serviço", ""]
    out += _tabela(["rota", "n", "p50 (ms)", "p95 (ms)", "erros 5xx"],
                   [[r, len(v), f"{np.percentile(v, 50):.0f}", f"{np.percentile(v, 95):.0f}", erros[r]]
                    for r, v in sorted(rotas.items())])
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pasta", required=True, type=Path, help="a pasta de RATATOUILLE_MLOPS_DIR")
    ap.add_argument("--saida", type=Path, help="grava o Markdown neste arquivo em vez de imprimir")
    args = ap.parse_args()
    texto = relatorio(ler_eventos(args.pasta))
    if args.saida:
        args.saida.write_text(texto, encoding="utf-8")
        print(f"relatório em {args.saida}")
    else:
        print(texto)


if __name__ == "__main__":
    main()
