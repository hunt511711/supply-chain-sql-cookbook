"""Synthetic distribution data warehouse for the SQL recipes.

A small star schema for one fiscal year (FY25, July 2024 to June 2025, 4-4-5 calendar):
4 DCs, 150 items, 240 customer stores. Tables are written to data/ as Parquet.

    python generator/generate_data.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 2025
ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
START, DAYS = pd.Timestamp("2024-06-30"), 364          # FY25 starts Sunday 2024-06-30
DCS = ["DC01", "DC02", "DC03", "DC04"]
CATEGORIES = ["Fasteners", "Paint", "Plumbing", "Electrical", "Lawn and Garden", "Hand Tools"]


def dim_date() -> pd.DataFrame:
    d = pd.DataFrame({"date": pd.date_range(START, periods=DAYS)})
    d["date_key"] = d.date.dt.strftime("%Y%m%d").astype(int)
    d["fiscal_week"] = np.arange(DAYS) // 7 + 1
    weeks_in_period = [4, 4, 5] * 4
    period_of_week = np.repeat(np.arange(1, 13), weeks_in_period)
    d["fiscal_period"] = period_of_week[d.fiscal_week - 1]
    d["fiscal_quarter"] = (d.fiscal_period - 1) // 3 + 1
    d["fiscal_year"] = 2025
    d["day_name"] = d.date.dt.day_name()
    d["is_weekday"] = d.date.dt.dayofweek < 5
    return d


def main() -> None:
    rng = np.random.default_rng(SEED)
    DATA.mkdir(exist_ok=True)
    dates = dim_date()

    n_items = 150
    items = pd.DataFrame({
        "item_id": [f"I{10000 + i}" for i in range(n_items)],
        "category": rng.choice(CATEGORIES, n_items),
        "case_pack": rng.choice([6, 12, 24, 48], n_items),
    })
    items["item_name"] = items.category.str.split().str[0] + " item " + items.item_id.str[1:]
    base_cost = rng.lognormal(np.log(6), 0.7, n_items).round(2)
    items["list_price"] = (base_cost * rng.uniform(1.35, 1.8, n_items)).round(2)
    popularity = rng.pareto(1.3, n_items) + 0.05
    popularity /= popularity.sum()

    # SCD type 2 cost history: each item gets 1 to 3 cost changes during the year
    cost_rows = []
    for item, c in zip(items.item_id, base_cost):
        changes = np.sort(rng.choice(np.arange(30, DAYS - 30), rng.integers(0, 3), replace=False))
        starts = [START - pd.Timedelta(days=200), *[START + pd.Timedelta(days=int(x)) for x in changes]]
        for k, s in enumerate(starts):
            end = starts[k + 1] - pd.Timedelta(days=1) if k + 1 < len(starts) else pd.Timestamp("9999-12-31")
            cost_rows.append({"item_id": item, "unit_cost": round(c * (1 + 0.04 * k), 2), "valid_from": s.date(),
                              "valid_to": end.date(), "is_current": k == len(starts) - 1})
    item_cost = pd.DataFrame(cost_rows)

    n_cust = 240
    first_order = START + pd.to_timedelta(np.where(rng.random(n_cust) < 0.7, 0, rng.integers(20, 300, n_cust)), unit="D")
    customers = pd.DataFrame({
        "customer_id": [f"S{3000 + i}" for i in range(n_cust)],
        "dc_code": rng.choice(DCS, n_cust, p=[0.32, 0.28, 0.22, 0.18]),
        "region": rng.choice(["Midwest", "South", "Northeast", "West"], n_cust),
        "opened_date": first_order.date,
    })
    churn = rng.random(n_cust) < 0.15
    last_day = np.where(churn, rng.integers(120, DAYS, n_cust), DAYS)

    # order lines: each store orders on 2 weekdays a week
    lines = []
    order_no = 500000
    weekday_dates = dates[dates.is_weekday].date
    for ci, c in enumerate(customers.itertuples(index=False)):
        order_days = rng.choice([0, 1, 2, 3, 4], 2, replace=False)
        for d in weekday_dates:
            if d < pd.Timestamp(c.opened_date) or (d - START).days > last_day[ci] or d.dayofweek not in order_days:
                continue
            order_no += 1
            n = rng.integers(4, 16)
            its = rng.choice(n_items, n, replace=False, p=popularity)
            qty = rng.integers(1, 6, n) * items.case_pack.to_numpy()[its] // np.where(items.case_pack.to_numpy()[its] > 12, 4, 1)
            lines.append(pd.DataFrame({"order_id": order_no, "line_no": np.arange(1, n + 1), "customer_id": c.customer_id,
                                       "dc_code": c.dc_code, "order_date": d, "item_id": items.item_id.to_numpy()[its],
                                       "qty_ordered": qty}))
    ol = pd.concat(lines, ignore_index=True)

    # inventory and stockouts: some item-DCs run out for streaks of days
    inv_rows = []
    for dc in DCS:
        for i, item in enumerate(items.item_id):
            on_hand = np.full(DAYS, rng.integers(200, 2000))
            for _ in range(rng.poisson(1.2 + 6 * popularity[i])):
                s = rng.integers(0, DAYS - 3)
                on_hand[s:s + rng.integers(1, 9)] = 0
            noise = rng.normal(1, 0.15, DAYS).clip(0.5)
            inv_rows.append(pd.DataFrame({"date": dates.date, "dc_code": dc, "item_id": item,
                                          "on_hand_units": np.where(on_hand == 0, 0, (on_hand * noise).round())}))
    inv = pd.concat(inv_rows, ignore_index=True)

    # shipments: short when the item is out at the DC that day, plus random shorts
    oh = inv.set_index(["date", "dc_code", "item_id"]).on_hand_units
    key = pd.MultiIndex.from_arrays([ol.order_date, ol.dc_code, ol.item_id])
    out = oh.reindex(key).to_numpy() == 0
    short = rng.random(len(ol)) < 0.03
    ol["qty_shipped"] = np.where(out, 0, np.where(short, (ol.qty_ordered * rng.uniform(0.3, 0.9, len(ol))).astype(int), ol.qty_ordered))
    ol["ship_date"] = ol.order_date + pd.to_timedelta(np.where(rng.random(len(ol)) < 0.85, 1, 2), unit="D")
    ol.loc[ol.qty_shipped == 0, "ship_date"] = pd.NaT
    price = ol.item_id.map(items.set_index("item_id").list_price)
    ol["net_sales"] = (ol.qty_shipped * price).round(2)
    # a few duplicate loads, for the dedup recipe
    dupes = ol.sample(40, random_state=1).assign(loaded_at=pd.Timestamp("2025-07-02 03:15"))
    ol["loaded_at"] = pd.Timestamp("2025-07-01 03:15")
    ol = pd.concat([ol, dupes], ignore_index=True)

    # receipts: purchase order lines arriving at each DC, with dock-to-stock times
    n_rec = 9000
    rec = pd.DataFrame({
        "receipt_id": np.arange(1, n_rec + 1),
        "dc_code": rng.choice(DCS, n_rec),
        "item_id": rng.choice(items.item_id, n_rec, p=popularity),
        "arrived_at": START + pd.to_timedelta(rng.integers(0, DAYS, n_rec), unit="D") + pd.to_timedelta(rng.integers(5 * 60, 17 * 60, n_rec), unit="min"),
    })
    hours = rng.gamma(2.0, 4.5, n_rec) * np.where(rec.dc_code == "DC03", 1.8, 1.0)
    rec["put_away_at"] = (rec.arrived_at + pd.to_timedelta((hours * 60).round(), unit="min"))
    rec["units"] = rng.integers(1, 40, n_rec) * 12

    # labor: picker hours by DC, day and shift, sized from the lines each DC shipped that day
    rate = {"DC01": 62, "DC02": 84, "DC03": 74, "DC04": 79}      # lines a picker hour, DC01 is the slow one
    daily = ol.drop_duplicates(["order_id", "line_no"]).query("qty_shipped > 0").groupby(["ship_date", "dc_code"]).size()
    shifts = []
    for (d, dc), n in daily.items():
        hours = n / rate[dc] * rng.normal(1, 0.06)
        for shift, share in [("Day", 0.6), ("Night", 0.4)]:
            shifts.append({"date": d, "dc_code": dc, "shift": shift, "picker_hours": round(hours * share, 1)})
    labor = pd.DataFrame(shifts)

    tables = {"dim_date": dates, "dim_item": items, "dim_item_cost": item_cost, "dim_customer": customers,
              "fact_order_line": ol, "fact_inventory_daily": inv, "fact_receipt": rec, "fact_labor": labor}
    for name, df in tables.items():
        df.to_parquet(DATA / f"{name}.parquet", index=False)
    print({k: len(v) for k, v in tables.items()})


if __name__ == "__main__":
    main()
