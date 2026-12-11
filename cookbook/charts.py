"""Two README charts drawn from recipe results.

    python -m cookbook.charts
"""
from __future__ import annotations

import os
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

from cookbook.run import connect

ROOT = Path(__file__).resolve().parents[1]
INK, INK2, GRID, GRAY, BLUE, ORANGE = "#191919", "#666666", "#e6e6e6", "#9c9c9c", "#257de0", "#f47230"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False, "text.parse_math": False})


def pareto(con) -> None:
    df = con.execute("""
        SELECT item_id, SUM(net_sales) AS sales FROM fact_order_line GROUP BY item_id ORDER BY sales DESC""").df()
    df["cum"] = df.sales.cumsum() / df.sales.sum()
    df["rank"] = range(1, len(df) + 1)
    a = int(((df.cum - df.sales / df.sales.sum()) < 0.80).sum())
    b = int(((df.cum - df.sales / df.sales.sum()) < 0.95).sum())
    fig, ax = plt.subplots(figsize=(9, 4.4))
    ax.axvspan(0.5, a + 0.5, color=BLUE, alpha=0.08)
    ax.axvspan(a + 0.5, b + 0.5, color=ORANGE, alpha=0.08)
    ax.plot(df["rank"], df.cum, color=BLUE, lw=2)
    for x, label in [(a / 2, f"A: {a} items"), ((a + b) / 2, f"B: {b - a} items"), ((b + len(df)) / 2, f"C: {len(df) - b} items")]:
        ax.text(x, 0.22, label, ha="center", color=INK, fontsize=9)
    ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
    ax.set_ylim(0, 1.02)
    ax.set_xlim(0.5, len(df) + 0.5)
    ax.set_xlabel("Items ranked by sales")
    ax.set_ylabel("Cumulative share of sales")
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_title(f"Recipe 03: {a} of {len(df)} items make up 80% of sales", loc="left", color=INK)
    fig.tight_layout()
    fig.savefig(ROOT / "images" / "abc_pareto.png", dpi=150)
    plt.close(fig)


def dock_to_stock(con) -> None:
    df = con.execute("""
        SELECT dc_code, date_diff('minute', arrived_at, put_away_at) / 60.0 AS hours FROM fact_receipt""").df()
    fig, ax = plt.subplots(figsize=(9, 4.2))
    dcs = sorted(df.dc_code.unique())
    data = [df[df.dc_code == d].hours.clip(upper=72) for d in dcs]
    bp = ax.boxplot(data, orientation="horizontal", tick_labels=dcs, widths=0.5, showfliers=False, patch_artist=True,
                    medianprops={"color": INK, "lw": 1.5}, whiskerprops={"color": GRAY}, capprops={"color": GRAY})
    for patch, d in zip(bp["boxes"], dcs):
        patch.set(facecolor=ORANGE if d == "DC03" else BLUE, edgecolor="white", alpha=0.9)
    ax.axvline(24, color=GRAY, ls="--", lw=1.2)
    ax.text(24.4, 4.35, "24-hour goal", color=INK2, fontsize=9)
    ax.invert_yaxis()
    ax.set_xlabel("Hours from arrival to put-away (whiskers at 1.5 IQR)")
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_title("Recipe 08: DC03 takes about twice as long to put receipts away", loc="left", color=INK)
    fig.tight_layout()
    fig.savefig(ROOT / "images" / "dock_to_stock.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    cwd = os.getcwd()
    con = connect()
    (ROOT / "images").mkdir(exist_ok=True)
    pareto(con); dock_to_stock(con)
    os.chdir(cwd)
    print("charts written to images/")
