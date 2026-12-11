"""Every recipe runs, and the key answers match an independent pandas calculation."""
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from cookbook.run import connect, recipes, run

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def con():
    cwd = os.getcwd()
    c = connect()
    yield c
    os.chdir(cwd)


@pytest.fixture(scope="module")
def results(con):
    return {r.number: run(con, r) for r in recipes()}


@pytest.fixture(scope="module")
def ol():
    df = pd.read_parquet(ROOT / "data" / "fact_order_line.parquet")
    return df.sort_values("loaded_at").drop_duplicates(["order_id", "line_no"])


def test_every_recipe_runs_and_returns_rows(results):
    assert len(results) == 17
    assert all(len(df) > 0 for df in results.values())


def test_every_recipe_has_a_question_and_technique():
    for r in recipes():
        assert r.title and r.question.endswith(("?", "."))
        assert r.technique


def test_dedup_view_removes_exactly_the_duplicates(con, ol):
    raw = con.execute("SELECT COUNT(*) FROM fact_order_line_raw").fetchone()[0]
    clean = con.execute("SELECT COUNT(*) FROM fact_order_line").fetchone()[0]
    assert raw - clean == 40 and clean == len(ol)


def test_fill_rate_matches_pandas(results, ol):
    sql = results["02"]
    total_lines = sql.lines.sum()
    weighted = (sql.line_fill_rate * sql.lines).sum() / total_lines
    assert weighted == pytest.approx((ol.qty_shipped == ol.qty_ordered).mean(), abs=1e-4)


def test_abc_matches_pandas(results, ol):
    s = ol.groupby("item_id").net_sales.sum().sort_values(ascending=False)
    before = (s.cumsum() - s) / s.sum()
    a_items = int((before < 0.80).sum())
    assert results["03"].set_index("abc_class").loc["A", "items"] == a_items


def test_longest_stockout_streak_matches_pandas(results):
    inv = pd.read_parquet(ROOT / "data" / "fact_inventory_daily.parquet").sort_values(["dc_code", "item_id", "date"])
    out = inv[inv.on_hand_units == 0].copy()
    out["key"] = out.date - pd.to_timedelta(out.groupby(["dc_code", "item_id"]).cumcount(), unit="D")
    longest = out.groupby(["dc_code", "item_id", "key"]).size().max()
    assert results["05"].days_out.max() == longest


def test_margin_uses_cost_valid_on_the_order_date(results, ol):
    cost = pd.read_parquet(ROOT / "data" / "dim_item_cost.parquet")
    cost[["valid_from", "valid_to"]] = cost[["valid_from", "valid_to"]].astype(str)
    m = ol.merge(cost, on="item_id")
    d = m.order_date.dt.strftime("%Y-%m-%d")
    m = m[(d >= m.valid_from) & (d <= m.valid_to)]
    assert len(m) == len(ol)                       # exactly one cost row per order line
    assert results["07"].cost_at_sale.sum() == pytest.approx((m.qty_shipped * m.unit_cost).sum(), rel=1e-6)


def test_data_quality_checks_find_only_the_planted_duplicates(results):
    dq = results["17"].set_index("check_name").failing_rows
    assert dq["duplicate order lines in the raw load"] == 40
    assert dq.drop("duplicate order lines in the raw load").sum() == 0
