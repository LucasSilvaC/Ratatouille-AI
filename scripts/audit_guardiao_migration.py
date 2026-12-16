import argparse
import csv
from decimal import Decimal, InvalidOperation
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import zipfile


BASE = "154ab765fed5f0be78c65f6e62390d965788ebaa"
SOURCE = "4cc7aaf7a0d256556ac5d607b84606fd5805424d"
ROOT = Path(__file__).resolve().parents[1]
GUARDIAN = "packages/agents/agent-guardiao/"
PLANNER = "packages/agents/agent-planejador/"
ARCHIVE = "docs/archive/guardiao-4cc7aaf.zip"
KEY = ("regiao", "refeicao", "grupo", "codigo")
SOURCE_CSV = "packages/recommendation/src/ratatouille_recommendation/dados/despensa.csv"
CONTEXT_PATHS = (
    "README.md", "docs/architecture.md", ".gitignore", "package.json",
    "infra/.env.example", "infra/README.md", "infra/compose.yaml",
    "infra/docker/Dockerfile", "infra/database/seed.json",
)


def git(*arguments):
    return subprocess.check_output(["git", *arguments], cwd=ROOT)


def blob(commit, path):
    return git("show", f"{commit}:{path}")


def origin_paths():
    return git(
        "ls-tree", "-r", "--name-only", SOURCE, "--", "packages/agents",
        "packages/recommendation", "packages/montador-agent", "apps/ai-api",
        "docs/relatorio-guardiao-planejador.pdf", *CONTEXT_PATHS,
    ).decode("utf-8").splitlines()


def destination(path):
    replacements = (
        ("packages/agents/src/ratatouille_agents/agents/", GUARDIAN),
        ("packages/agents/src/ratatouille_agents/tools/nutripedia/", GUARDIAN + "nutripedia/"),
        ("packages/agents/data/nutripedia/fichas/", GUARDIAN + "data/nutripedia/fichas/"),
        ("packages/agents/docs/", GUARDIAN + "docs/"),
        ("packages/agents/evals/guardiao/", GUARDIAN + "evals/guardiao/"),
        ("packages/agents/tests/", GUARDIAN + "tests/"),
        ("packages/recommendation/src/ratatouille_recommendation/dados/", PLANNER + "data/"),
        ("packages/recommendation/scripts/", PLANNER + "scripts/"),
        ("packages/recommendation/tests/", PLANNER + "tests/planejador/"),
    )
    exact = {
        **{path: path for path in CONTEXT_PATHS},
        "packages/agents/src/ratatouille_agents/config.py": GUARDIAN + "config.py",
        "packages/agents/evals/guardiao/matriz_politicas_guardiao.csv": GUARDIAN + "data/matriz_politicas_guardiao.csv",
        "apps/ai-api/src/ratatouille_ai_api/integracao_guardiao.py": GUARDIAN + "integracao.py",
        "apps/ai-api/src/ratatouille_ai_api/main.py": "apps/api/apps/planning/application.py",
        "apps/ai-api/tests/test_fluxo_completo.py": "apps/api/apps/tests/test_planning_guardiao.py",
        "apps/ai-api/tests/test_montador_api.py": "apps/api/apps/tests/test_planning_api.py",
        "packages/recommendation/tests/test_contrato_guardiao.py": PLANNER + "tests/test_contrato_guardiao.py",
    }
    modules = {
        "planejador.py": "agent.py",
        "avaliador.py": "tools/geracao_cardapio/avaliador_opcoes.py",
        "montador.py": "tools/geracao_cardapio/montador_combinacoes.py",
        "restricoes.py": "tools/regras_nutricionais/restricoes_alimentares.py",
        "dri.py": "tools/regras_nutricionais/metas_dri.py",
        "som.py": "tools/personalizacao_ml/substituicao_som.py",
    }
    if path in exact:
        return exact[path]
    prefix = "packages/recommendation/src/ratatouille_recommendation/"
    if path.startswith(prefix) and path[len(prefix):] in modules:
        return PLANNER + modules[path[len(prefix):]]
    for prefix, target in replacements:
        if path.startswith(prefix):
            return target + path[len(prefix):]
    return None


def canonical(value):
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except InvalidOperation:
        return str(value)


def csv_rows(content):
    reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    return list(reader), list(reader.fieldnames)


def compare_rows(left, right):
    def indexed(rows):
        mapped = {tuple(str(row[column]) for column in KEY): row for row in rows}
        if len(mapped) != len(rows):
            raise ValueError("duplicate food keys")
        return mapped

    old, new = indexed(left), indexed(right)
    changes = []
    for key in sorted(old.keys() & new.keys()):
        for column in sorted(old[key].keys() | new[key].keys()):
            before, after = old[key].get(column), new[key].get(column)
            if canonical(before) != canonical(after):
                changes.append({"key": key, "column": column, "before": before, "after": after})
    return {
        "left_count": len(old), "right_count": len(new),
        "added": sorted(new.keys() - old.keys()), "removed": sorted(old.keys() - new.keys()),
        "changed_cells": changes,
    }


def seed_rows(content=None):
    content = content or (ROOT / "infra/database/seed.json").read_bytes()
    fixture = json.loads(content.decode("utf-8"))
    tables = {}
    for row in fixture:
        tables.setdefault(row["model"], {})[row["pk"]] = row["fields"]
    nutrient_columns = {
        ("Energia", "kcal"): "energia_kcal", ("Proteína", "g"): "proteina_g",
        ("Carboidrato total", "g"): "carboidrato_total_g", ("Lipídios", "g"): "lipidios_g",
        ("Fibra alimentar", "g"): "fibra_g", ("Sódio", "mg"): "sodio_mg",
        ("Ferro", "mg"): "ferro_mg", ("Vitamina B12", "mcg"): "vit_b12_mcg",
    }
    eligible = {row["alimento"] for row in tables["api.despensaplanejador"].values()}
    nutrients = {}
    for measurement in tables["api.alimentonutriente"].values():
        if measurement["alimento"] not in eligible or measurement["valor_numerico"] is None:
            continue
        definition = tables["api.nutriente"][measurement["nutriente"]]
        column = nutrient_columns.get((definition["componente"], definition["unidade"]))
        if column:
            food = nutrients.setdefault(measurement["alimento"], {})
            if column in food:
                raise ValueError("duplicate nutrient in fixture")
            food[column] = measurement["valor_numerico"]
    result = []
    for pantry in tables["api.despensaplanejador"].values():
        code = pantry["alimento"]
        classification = tables["api.alimentoclassificacao"][code]
        result.append({
            **{column: value for column, value in pantry.items() if column != "alimento"},
            **{column: value for column, value in classification.items() if column != "marcacoes"},
            **classification["marcacoes"], **nutrients.get(code, {}),
            "codigo": code, "descricao": tables["api.alimento"][code]["descricao"],
        })
    return result


def audit_catalogs(output, postgres=False):
    old, columns = csv_rows(blob(SOURCE, SOURCE_CSV))
    current, _ = csv_rows((ROOT / (PLANNER + "data/despensa.csv")).read_bytes())
    report = {
        "source": SOURCE, "base": BASE, "key": KEY, "columns": columns,
        "source_vs_current_csv": compare_rows(old, current),
        "csv_vs_versioned_postgresql_fixture": compare_rows(current, seed_rows()),
        "base_fixture_vs_current_fixture": compare_rows(seed_rows(blob(BASE, "infra/database/seed.json")), seed_rows()),
        "runtime_postgresql": "not measured by this offline audit; requires disposable DB + carregar_despensa",
        "audit_date": "2026-12-15", "randomness": "not used; deterministic catalog comparison",
    }
    if postgres:
        import os
        import sys
        sys.path.insert(0, str(ROOT / "apps/api"))
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", "project.settings")
        import django
        django.setup()
        from apps.foods.despensa import carregar_despensa
        runtime = carregar_despensa()
        report["runtime_postgresql"] = {
            "csv_vs_runtime": compare_rows(current, runtime),
            "fixture_vs_runtime": compare_rows(seed_rows(), runtime),
        }
    (output / "catalog-comparison.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n",
    )
    return report


def audit_manifest(output):
    archive_path = ROOT / ARCHIVE
    archive_path.parent.mkdir(parents=True, exist_ok=True)
    manifest = []
    with zipfile.ZipFile(archive_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in origin_paths():
            content = blob(SOURCE, path)
            entry = zipfile.ZipInfo(path, (2026, 12, 15, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(entry, content)
            target = destination(path)
            exists = target is not None and (ROOT / target).is_file()
            identical = exists and (ROOT / target).read_bytes() == content
            manifest.append({
                "source": path, "commit": SOURCE,
                "git_blob": git("rev-parse", f"{SOURCE}:{path}").decode().strip(),
                "sha256": sha256(content).hexdigest(), "bytes": len(content),
                "destination": target,
                "action": "Reutilizar" if identical else "Adaptar" if target else "Arquivar",
                "destination_present": exists,
                "destination_sha256": sha256((ROOT / target).read_bytes()).hexdigest() if exists else None,
                "archive": f"{ARCHIVE}!/{path}",
                "state": "preservado; validar comportamento na matriz" if exists else "preservado no arquivo histórico",
                "rationale": "Destino atual preserva arquitetura Django/Planejador; consulte matriz semântica."
                if target else "Artefato histórico ou infraestrutura substituída; não reativado como serviço.",
            })
    with zipfile.ZipFile(archive_path) as archive:
        for entry in manifest:
            if sha256(archive.read(entry["source"])).hexdigest() != entry["sha256"]:
                raise ValueError("archive integrity failure")
    (output / "content-manifest.json").write_text(
        json.dumps({"source": SOURCE, "base": BASE, "entries": manifest}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8", newline="\n",
    )
    return manifest


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT / "docs/migration-guardiao")
    parser.add_argument("--postgres", action="store_true")
    arguments = parser.parse_args()
    arguments.output.mkdir(parents=True, exist_ok=True)
    catalogs = audit_catalogs(arguments.output, postgres=arguments.postgres)
    manifest = audit_manifest(arguments.output)
    print(json.dumps({
        "files_preserved": len(manifest),
        "source_csv_changes": len(catalogs["source_vs_current_csv"]["changed_cells"]),
        "fixture_changes": len(catalogs["csv_vs_versioned_postgresql_fixture"]["changed_cells"]),
        "archive_sha256": sha256((ROOT / ARCHIVE).read_bytes()).hexdigest(),
    }))


if __name__ == "__main__":
    main()
