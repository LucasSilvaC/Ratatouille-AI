"""Compara a saída do Planejador em duas versões do código (antes e depois das mudanças do nutricionista).

Execute pela raiz do monorepo, com o pacote instalado no ambiente:

    python packages/agents/agent-planejador/scripts/comparar_saidas.py coletar --rotulo nutricionista --saida nutricionista.json
    python packages/agents/agent-planejador/scripts/comparar_saidas.py graficos antes.json nutricionista.json --pasta graficos_comparacao

Colete a referencia em outro checkout com seu proprio ambiente instalado. O modo
graficos exige matplotlib apenas no ambiente que gerar os PNGs.

O cenário é fixo (perfis × regiões × dias) e o sorteio é determinístico, então as duas versões veem as mesmas
pessoas nos mesmos dias. A cada dia, a "escolha" simulada é a primeira opção de cada refeição.

Gráficos:
  1. saida_planejador.png   divisão da energia do dia entre refeições e entre macronutrientes
  2. proximidade.png        quanto as opções ficam perto das metas da refeição (energia, carboidrato, proteína,
                            gordura)
  3. variedade.png          alimentos diferentes na semana e tipos de proteína por dia e por semana
"""

from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from datetime import date
from pathlib import Path

PERFIS = {
    "mulher_30_pouco_ativa": {"sexo": "F", "idade": 30, "altura_cm": 165, "peso_kg": 60, "atividade": "pouco_ativo"},
    "homem_45_ativo": {"sexo": "M", "idade": 45, "altura_cm": 176, "peso_kg": 82, "atividade": "ativo"},
    "mulher_60_inativa": {"sexo": "F", "idade": 60, "altura_cm": 158, "peso_kg": 68, "atividade": "inativo"},
    "homem_25_vegetariano": {"sexo": "M", "idade": 25, "altura_cm": 180, "peso_kg": 74, "atividade": "pouco_ativo",
                             "_restricoes": ["vegetariano"]},
}
REGIOES = ("Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul")
DIAS = 7
KCAL_POR_G = {"carboidrato_g": 4, "proteina_g": 4, "gordura_g": 9}
NOME_REFEICAO = {"cafe_da_manha": "Café", "lanche_da_manha": "Lanche manhã", "almoco": "Almoço",
                 "lanche": "Lanche", "lanche_da_tarde": "Lanche tarde", "jantar": "Jantar"}


# ---------------------------------------------------------------- coletar
def coletar(rotulo: str, dias: int, data_inicio: date = date(2026, 12, 1)) -> dict:
    from ratatouille_agents.agents.planejador import Planejador

    registros = []
    for nome, perfil in PERFIS.items():
        dados = {k: v for k, v in perfil.items() if not k.startswith("_")}
        for regiao in REGIOES:
            p = Planejador.da_entrada({"dados_dri": dados, "regiao": regiao,
                                       "restricoes": perfil.get("_restricoes", [])}, chave_pessoa=nome, data=data_inicio)
            for dia in range(dias):
                for refeicao in p.refeicoes:
                    r = p.opcoes(refeicao)
                    for posicao, op in enumerate(r["opcoes"]):
                        registros.append({
                            "perfil": nome, "regiao": regiao, "dia": dia, "refeicao": refeicao,
                            "posicao": posicao, "metas": r["metas"], "totais": op["totais"],
                            "itens": [{k: i[k] for k in ("codigo", "alimento", "grupo", "subtipo", "gramas")}
                                      for i in op["itens"]],
                        })
                    if r["opcoes"]:
                        p.escolher(refeicao, 0)
                p.novo_dia()
            print(f"{rotulo}: {nome} / {regiao} ok")
    return {"rotulo": rotulo, "dias": dias, "data_inicio": data_inicio.isoformat(), "registros": registros}


# ---------------------------------------------------------------- métricas
def metricas(dados: dict) -> dict:
    regs = dados["registros"]
    escolhidas = [r for r in regs if r["posicao"] == 0]
    refeicoes = list(dict.fromkeys(r["refeicao"] for r in regs))

    # 1. saída: energia de cada refeição no dia e macronutrientes do dia (opção escolhida)
    por_dia: dict[tuple, list] = {}
    for r in escolhidas:
        por_dia.setdefault((r["perfil"], r["regiao"], r["dia"]), []).append(r)
    fracao_refeicao = {ref: [] for ref in refeicoes}
    macros_dia = {m: [] for m in KCAL_POR_G}
    for itens_dia in por_dia.values():
        total = sum(r["totais"]["energia_kcal"] for r in itens_dia)
        for r in itens_dia:
            fracao_refeicao[r["refeicao"]].append(100 * r["totais"]["energia_kcal"] / total)
        for m, k in KCAL_POR_G.items():
            macros_dia[m].append(100 * k * sum(r["totais"][m] for r in itens_dia) / total)

    # 2. proximidade: razão valor/meta de cada opção (1 = na meta)
    razoes = {m: {ref: [] for ref in refeicoes} for m in ("energia_kcal", *KCAL_POR_G)}
    for r in regs:
        for m in razoes:
            meta = r["metas"].get(m)
            if meta:
                razoes[m][r["refeicao"]].append(r["totais"][m] / meta)
    dentro_10 = {m: 100 * sum(abs(x - 1) <= 0.10 for v in razoes[m].values() for x in v)
                 / max(1, sum(len(v) for v in razoes[m].values())) for m in razoes}

    # 3. variedade: por pessoa-região na semana (opções escolhidas)
    semanas: dict[tuple, list] = {}
    for r in escolhidas:
        semanas.setdefault((r["perfil"], r["regiao"]), []).append(r)
    alimentos_semana, proteinas_semana, proteinas_dia, repeticao_proteina = [], [], [], []
    for regs_semana in semanas.values():
        itens = [i for r in regs_semana for i in r["itens"]]
        alimentos_semana.append(len({i["codigo"] for i in itens}))
        prot = [i for i in itens if i["grupo"] == "Proteína"]
        proteinas_semana.append(len({i["subtipo"] for i in prot}))
        for d in range(dados["dias"]):
            tipos = [i["subtipo"] for r in regs_semana if r["dia"] == d for i in r["itens"] if i["grupo"] == "Proteína"]
            if tipos:
                proteinas_dia.append(len(set(tipos)))
                repeticao_proteina.append(100 * (1 - len(set(tipos)) / len(tipos)))
    tipos_proteina = Counter(i["subtipo"] for r in escolhidas for i in r["itens"] if i["grupo"] == "Proteína")
    return {"rotulo": dados["rotulo"], "refeicoes": refeicoes, "fracao_refeicao": fracao_refeicao,
            "macros_dia": macros_dia, "razoes": razoes, "dentro_10": dentro_10,
            "alimentos_semana": alimentos_semana, "proteinas_semana": proteinas_semana,
            "proteinas_dia": proteinas_dia, "repeticao_proteina": repeticao_proteina,
            "tipos_proteina": tipos_proteina}


def faixa(valores):
    """Mediana e percentis 10 e 90."""
    v = sorted(valores)
    if not v:
        return float("nan"), float("nan"), float("nan")
    q = statistics.quantiles(v, n=10, method="inclusive") if len(v) > 1 else [v[0]] * 9
    return statistics.median(v), q[0], q[-1]


# ---------------------------------------------------------------- gráficos
CORES = ("#2a78d6", "#eb6834")          # versão de referência, versão nova
TINTA, TINTA_2, GRADE, FAIXA = "#0b0b0b", "#52514e", "#e6e5e1", "#efeeea"


def _eixo(ax, titulo=None, pad=6):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRADE)
    ax.tick_params(colors=TINTA_2, labelsize=9)
    ax.yaxis.grid(True, color=GRADE, linewidth=0.8)
    ax.set_axisbelow(True)
    if titulo:
        ax.set_title(titulo, loc="left", fontsize=11, color=TINTA, fontweight="bold", pad=pad)


def _ponto_e_bigode(ax, x, valores, cor, rotulo=None):
    mediana, p10, p90 = faixa(valores)
    ax.errorbar([x], [mediana], yerr=[[mediana - p10], [p90 - mediana]], fmt="o", color=cor, ecolor=cor,
                elinewidth=2, capsize=4, markersize=7, label=rotulo, markeredgecolor="white", markeredgewidth=1.2)
    return mediana


def graficos(arquivos: list[Path], pasta: Path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ms = [metricas(json.loads(a.read_text(encoding="utf-8"))) for a in arquivos]
    rotulos = [m["rotulo"] for m in ms]
    pasta.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRADE, "figure.dpi": 150})
    duracoes = sorted({json.loads(a.read_text(encoding="utf-8"))["dias"] for a in arquivos})
    dias_rotulo = "/".join(map(str, duracoes))
    rodape = (f"{len(PERFIS)} perfis × {len(REGIOES)} regiões × {dias_rotulo} dias; "
              "ponto = mediana, barra = percentis 10 a 90")

    # 1. saída: divisão da energia entre refeições (barra segmentada) e macronutrientes do dia
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1, 1.25]})
    # a mesma refeição tem a mesma cor nas duas barras; os lanches, um tom neutro
    tom = {"cafe_da_manha": "#9fc2ed", "almoco": "#2a78d6", "jantar": "#1f5aa3"}
    for i, m in enumerate(ms):
        base = 0
        for j, ref in enumerate(m["refeicoes"]):
            v = statistics.mean(m["fracao_refeicao"][ref])
            cor = tom.get(ref, "#dcdad4")
            a1.bar(i, v, bottom=base, color=cor, edgecolor="white", linewidth=2, width=0.6)
            cor_txt = "white" if cor in ("#2a78d6", "#1f5aa3") else TINTA
            a1.text(i, base + v / 2, f"{NOME_REFEICAO.get(ref, ref)}\n{v:.0f}%", ha="center", va="center",
                    fontsize=8.5, color=cor_txt)
            base += v
    a1.set_xticks(range(len(ms)), rotulos)
    a1.set_ylim(0, 100)
    a1.set_ylabel("% da energia do dia", color=TINTA_2)
    _eixo(a1, "Energia do dia por refeição (média)")

    nomes_macro = {"carboidrato_g": "Carboidrato", "proteina_g": "Proteína", "gordura_g": "Gordura"}
    alvos = {"carboidrato_g": (45, 65), "proteina_g": (10, 35), "gordura_g": (20, 30)}
    for k, macro in enumerate(nomes_macro):
        lo, hi = alvos[macro]
        a2.add_patch(plt.Rectangle((k - 0.4, lo), 0.8, hi - lo, color=FAIXA, zorder=0))
        for i, m in enumerate(ms):
            _ponto_e_bigode(a2, k + (i - (len(ms) - 1) / 2) * 0.22, m["macros_dia"][macro], CORES[i % 2],
                            m["rotulo"] if k == 0 else None)
    a2.set_xticks(range(3), list(nomes_macro.values()))
    a2.set_ylabel("% da energia do dia", color=TINTA_2)
    a2.legend(frameon=False, fontsize=9, loc="upper right")
    _eixo(a2, "Macronutrientes do dia (% da energia)", pad=20)
    a2.text(0.0, 1.015, "faixa cinza = alvo atual: carboidrato 45–65%, proteína 10–35%, gordura 20–30%",
            transform=a2.transAxes, fontsize=8, color=TINTA_2, va="bottom")
    fig.suptitle("Saída do Planejador: como a energia do dia se divide", x=0.01, ha="left", fontsize=13,
                 fontweight="bold", color=TINTA)
    fig.text(0.01, 0.01, rodape + "; opção escolhida = a 1ª de cada refeição", fontsize=8, color=TINTA_2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(pasta / "saida_planejador.png")
    plt.close(fig)

    # 2. proximidade: razão valor/meta por nutriente (todas as opções), e % dentro de ±10%
    nutr = {"energia_kcal": "Energia", "carboidrato_g": "Carboidrato", "proteina_g": "Proteína",
            "gordura_g": "Gordura"}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 4.6), gridspec_kw={"width_ratios": [1.5, 1]})
    a1.axhspan(90, 110, color=FAIXA, zorder=0)
    a1.axhline(100, color=TINTA_2, linewidth=0.8, linestyle="--")
    for k, n in enumerate(nutr):
        for i, m in enumerate(ms):
            vals = [100 * x for v in m["razoes"][n].values() for x in v]
            _ponto_e_bigode(a1, k + (i - (len(ms) - 1) / 2) * 0.22, vals, CORES[i % 2], m["rotulo"] if k == 0 else None)
    a1.set_xticks(range(len(nutr)), list(nutr.values()))
    a1.set_ylabel("% da meta da refeição", color=TINTA_2)
    a1.legend(frameon=False, fontsize=9)
    _eixo(a1, "Valor da opção em % da meta da refeição (faixa = ±10%)")
    largura = 0.8 / len(ms)
    for i, m in enumerate(ms):
        xs = [k + (i - (len(ms) - 1) / 2) * largura for k in range(len(nutr))]
        ys = [m["dentro_10"][n] for n in nutr]
        a2.bar(xs, ys, width=largura - 0.04, color=CORES[i % 2], label=m["rotulo"])
        for x, y in zip(xs, ys):
            a2.text(x, y + 1.5, f"{y:.0f}%", ha="center", fontsize=8.5, color=TINTA)
    a2.set_xticks(range(len(nutr)), list(nutr.values()))
    a2.set_ylim(0, 105)
    a2.set_ylabel("% das opções", color=TINTA_2)
    _eixo(a2, "Opções a até 10% da meta")
    fig.suptitle("Proximidade: quanto as opções ficam perto das metas", x=0.01, ha="left", fontsize=13,
                 fontweight="bold", color=TINTA)
    fig.text(0.01, 0.01, rodape + "; as 3 opções de cada refeição", fontsize=8, color=TINTA_2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(pasta / "proximidade.png")
    plt.close(fig)

    # 3. variedade
    fig, axs = plt.subplots(1, 3, figsize=(12, 4.4))
    paineis = (("alimentos_semana", "Alimentos diferentes na semana", "alimentos"),
               ("proteinas_semana", "Tipos de proteína na semana", "tipos"),
               ("proteinas_dia", "Tipos de proteína por dia", "tipos"))
    for ax, (chave, titulo, unidade) in zip(axs, paineis):
        for i, m in enumerate(ms):
            med = _ponto_e_bigode(ax, i, m[chave], CORES[i % 2])
            ax.text(i + 0.12, med, f"{med:.0f}" if med >= 10 else f"{med:.1f}", va="center", fontsize=9, color=TINTA)
        ax.set_xticks(range(len(ms)), rotulos)
        ax.set_xlim(-0.6, len(ms) - 0.4)
        ax.set_ylim(bottom=0)
        ax.set_ylabel(unidade, color=TINTA_2)
        _eixo(ax, titulo)
    fig.suptitle("Variedade dos alimentos escolhidos", x=0.01, ha="left", fontsize=13, fontweight="bold",
                 color=TINTA)
    fig.text(0.01, 0.01, rodape, fontsize=8, color=TINTA_2)
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    fig.savefig(pasta / "variedade.png")
    plt.close(fig)

    # resumo em texto
    linhas = ["| Métrica | " + " | ".join(rotulos) + " |", "|---" * (len(ms) + 1) + "|"]
    def lin(nome, f):
        linhas.append(f"| {nome} | " + " | ".join(f(m) for m in ms) + " |")
    for macro, nome in nomes_macro.items():
        lin(f"{nome} do dia (% kcal, mediana)", lambda m, k=macro: f"{faixa(m['macros_dia'][k])[0]:.1f}")
    for n, nome in nutr.items():
        lin(f"Opções a até 10% da meta de {nome.lower()}", lambda m, k=n: f"{m['dentro_10'][k]:.0f}%")
    lin("Alimentos diferentes na semana (mediana)", lambda m: f"{faixa(m['alimentos_semana'])[0]:.0f}")
    lin("Tipos de proteína na semana (mediana)", lambda m: f"{faixa(m['proteinas_semana'])[0]:.0f}")
    lin("Tipos de proteína por dia (mediana)", lambda m: f"{faixa(m['proteinas_dia'])[0]:.1f}")
    lin("Proteína repetida no mesmo dia (média)", lambda m: f"{statistics.mean(m['repeticao_proteina']):.0f}%")
    (pasta / "resumo.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
    print("\n".join(linhas))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="comando", required=True)
    c = sub.add_parser("coletar", help="roda o Planejador desta versão e salva as opções num JSON")
    c.add_argument("--rotulo", required=True, help='nome da versão no gráfico, ex. "antes" ou "nutricionista"')
    c.add_argument("--saida", type=Path, required=True)
    c.add_argument("--dias", type=int, default=DIAS)
    c.add_argument("--data-inicio", type=date.fromisoformat, default=date(2026, 12, 1))
    g = sub.add_parser("graficos", help="compara os JSONs coletados e salva os gráficos")
    g.add_argument("arquivos", type=Path, nargs="+", help="o primeiro é a referência")
    g.add_argument("--pasta", type=Path, default=Path("graficos_comparacao"))
    a = ap.parse_args()
    if a.comando == "coletar":
        if a.dias < 1:
            ap.error("--dias deve ser positivo")
        a.saida.write_text(json.dumps(coletar(a.rotulo, a.dias, a.data_inicio), ensure_ascii=False), encoding="utf-8")
        print(f"salvo em {a.saida}")
    else:
        graficos(a.arquivos, a.pasta)


if __name__ == "__main__":
    main()
