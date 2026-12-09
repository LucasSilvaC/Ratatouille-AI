"""Roda o fluxo inteiro e mostra cada etapa: cadastro → Guardião → entrada do Planejador → opções do dia.

    cd apps/ai-api
    uv run python scripts/fluxo_completo.py                      # cadastro de exemplo, matriz e fichas DE TESTE
    uv run python scripts/fluxo_completo.py --cadastro meu.json  # outro cadastro (JSON do formulário)
    uv run python scripts/fluxo_completo.py --matriz-real        # matriz e fichas de verdade (hoje bloqueia tudo)

A matriz e as fichas de teste (tests/dados) NÃO são revisão humana: servem só para ver o fluxo funcionando.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

DADOS_TESTE = Path(__file__).resolve().parents[1] / "tests" / "dados"
CADASTRO_EXEMPLO = {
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


def main() -> int:
    args = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    args.add_argument("--cadastro", type=Path, help="arquivo JSON com o cadastro")
    args.add_argument("--matriz-real", action="store_true", help="usa a matriz e as fichas do repositório")
    args.add_argument("--data", default="2026-12-09")
    opcoes = args.parse_args()
    if not opcoes.matriz_real:
        os.environ.setdefault("RATATOUILLE_MATRIZ_POLITICAS", str(DADOS_TESTE / "matriz_politicas_teste.csv"))
        os.environ.setdefault("RATATOUILLE_FICHAS_DIR", str(DADOS_TESTE / "fichas"))

    from fastapi.testclient import TestClient
    from ratatouille_ai_api.main import app

    cadastro = json.loads(opcoes.cadastro.read_text(encoding="utf-8")) if opcoes.cadastro else CADASTRO_EXEMPLO
    cliente = TestClient(app)
    print("== 1. cadastro")
    print(json.dumps(cadastro, ensure_ascii=False, indent=2))
    r = cliente.post("/montador/sessoes/cadastro",
                     json={"cadastro": cadastro, "data": opcoes.data, "chave_pessoa": "fluxo-completo"})
    if r.status_code != 200:
        print(f"\n== bloqueado ({r.status_code})")
        print(json.dumps(r.json()["detail"], ensure_ascii=False, indent=2))
        return 1
    s = r.json()
    print("\n== 2. Guardião")
    print(json.dumps(s["guardiao"], ensure_ascii=False, indent=2))
    print("\n== 3. entrada do Planejador (gerada pelo adaptador)")
    print(json.dumps(s["entrada_planejador"], ensure_ascii=False, indent=2))
    print("\n== 4. metas, restrições e preferências em uso")
    print(json.dumps({k: s[k] for k in ("energia_dia_kcal", "restricoes", "metas_macro", "preferencias",
                                         "avisos")}, ensure_ascii=False, indent=2))
    dia = cliente.post(f"/montador/sessoes/{s['sessao_id']}/dia").json()
    print("\n== 5. opções do dia (Montador + Avaliador)")
    for nome, refeicao in dia["refeicoes"].items():
        print(f"\n{nome}")
        if refeicao.get("sem_opcoes_seguras"):
            print(f"  sem opções seguras: {refeicao.get('motivo')}")
            continue
        for n, op in enumerate(refeicao["opcoes"], start=1):
            t = op["totais"]
            carb = 100 * 4 * t["carboidrato_g"] / t["energia_kcal"]
            gord = 100 * 9 * t["gordura_g"] / t["energia_kcal"]
            itens = "; ".join(f"{i['alimento']} ({i['gramas']:.0f} g)" for i in op["itens"])
            print(f"  {n}. {t['energia_kcal']:.0f} kcal, carb {carb:.0f}%, gord {gord:.0f}% | {itens}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
