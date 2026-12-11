"""Run every recipe in DuckDB and write docs/recipes.md with the SQL and its result.

    python -m cookbook.run              # all recipes
    python -m cookbook.run 05           # one recipe by number
"""
from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RECIPES = ROOT / "recipes"


@dataclass
class Recipe:
    number: str
    path: Path
    title: str
    question: str
    technique: str
    sql: str


def load(path: Path) -> Recipe:
    text = path.read_text()
    head = dict(re.findall(r"^-- (Recipe|Question|Technique): (.+)$", text, flags=re.M))
    sql = "\n".join(l for l in text.splitlines() if not re.match(r"-- (Recipe|Question|Technique):", l)).strip()
    return Recipe(path.name[:2], path, head["Recipe"], head["Question"], head["Technique"], sql.rstrip(";"))


def recipes() -> list[Recipe]:
    return [load(p) for p in sorted(RECIPES.glob("[0-9][0-9]_*.sql")) if not p.name.startswith("00")]


def connect() -> duckdb.DuckDBPyConnection:
    os.chdir(ROOT)
    con = duckdb.connect()
    con.execute((RECIPES / "00_setup.sql").read_text())
    return con


def run(con: duckdb.DuckDBPyConnection, r: Recipe) -> pd.DataFrame:
    return con.execute(r.sql).df()


def fmt(df: pd.DataFrame, n: int = 12) -> str:
    shown = df.head(n).copy()
    for c in shown.columns:
        if pd.api.types.is_datetime64_any_dtype(shown[c]):
            shown[c] = shown[c].dt.strftime("%Y-%m-%d") if (shown[c].dt.hour == 0).all() else shown[c].dt.strftime("%Y-%m-%d %H:%M")
        elif pd.api.types.is_float_dtype(shown[c]):
            big = shown[c].abs().max() >= 1000
            shown[c] = shown[c].map(lambda v: "" if pd.isna(v) else (f"{v:,.0f}" if big else f"{v:.3g}"))
        elif pd.api.types.is_integer_dtype(shown[c]) and not c.endswith(("_id", "_no", "period", "quarter")):
            shown[c] = shown[c].map("{:,}".format)
    more = f"\n\n_{len(df) - n} more rows._" if len(df) > n else ""
    return shown.to_markdown(index=False, disable_numparse=True) + more


def main(argv: list[str]) -> None:
    con = connect()
    todo = [r for r in recipes() if not argv or r.number in argv]
    md = ["# Recipes and results", "",
          "Every query below runs on the synthetic data in `data/`. Results are the first rows of the output.", ""]
    for r in todo:
        df = run(con, r)
        md += [f"## {r.number}. {r.title}", "", f"**Question:** {r.question}", "", f"**Technique:** {r.technique}", "",
               "```sql", r.sql + ";", "```", "", fmt(df), ""]
        print(f"{r.number} {r.title}: {len(df)} rows")
    if not argv:
        (ROOT / "docs" / "recipes.md").write_text("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1:])
