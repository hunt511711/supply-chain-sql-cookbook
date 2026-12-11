# Supply Chain SQL Cookbook

17 SQL recipes for the questions distribution and supply chain teams ask every week: fill rate, ABC, stockout streaks, dock-to-stock time, cost as of the order date, cohorts and data quality checks. Each recipe states the question, names the technique and runs against a synthetic data warehouse, with its result saved in [docs/recipes.md](docs/recipes.md).

![ABC Pareto](images/abc_pareto.png)

## The data

A small star schema for one fiscal year on a 4-4-5 calendar (July 2024 to June 2025), built by `generator/generate_data.py` (seed 2025) and saved as Parquet in `data/`:

| Table | Rows | What it holds |
|:--|--:|:--|
| dim_date | 364 | Fiscal week, period (4-4-5) and quarter |
| dim_item | 150 | Category, case pack, list price |
| dim_item_cost | 307 | Item cost history as SCD type 2 (valid_from, valid_to, is_current) |
| dim_customer | 240 | Stores, their DC and opening date |
| fact_order_line | 203,337 | Order lines with ordered and shipped quantity and ship date, including 40 duplicate rows from a double load |
| fact_inventory_daily | 218,400 | Daily on hand by DC and item, with stockout streaks |
| fact_receipt | 9,000 | Arrival and put-away times |
| fact_labor | 2,496 | Picker hours by DC, day and shift |

## Recipes

| # | Recipe | Technique |
|:--|:--|:--|
| [01](recipes/01_deduplicate_loads.sql) | Find and remove duplicate rows from a reloaded file | ROW_NUMBER() over the business key |
| [02](recipes/02_fill_rate.sql) | Line and unit fill rate by DC and fiscal period | Conditional aggregation, fiscal calendar join |
| [03](recipes/03_abc_pareto.sql) | ABC classification with a running Pareto | Running SUM() OVER |
| [04](recipes/04_top_n_per_group.sql) | Top 3 items per DC | QUALIFY with ROW_NUMBER() |
| [05](recipes/05_stockout_streaks.sql) | Stockout streaks | Gaps and islands |
| [06](recipes/06_lost_sales_from_stockouts.sql) | Sales lost to stockouts | Fact-to-snapshot join |
| [07](recipes/07_cost_as_of_date.sql) | Gross margin at the cost valid on the order date | SCD type 2 range join |
| [08](recipes/08_dock_to_stock_percentiles.sql) | Dock-to-stock time percentiles | Interval math, QUANTILE_CONT |
| [09](recipes/09_order_cycle_time.sql) | Order-to-ship cycle time distribution | Histogram with share of total |
| [10](recipes/10_ytd_running_total.sql) | Fiscal year-to-date sales and period-over-period change | SUM() OVER, LAG(), per-week normalizing |
| [11](recipes/11_customer_cohorts.sql) | Customer cohorts and retention | First-order cohort by quarter |
| [12](recipes/12_inactive_customers.sql) | Stores that stopped ordering | NOT EXISTS anti-join |
| [13](recipes/13_days_of_supply.sql) | Days of supply and inventory turns | Snapshot plus flow in CTEs |
| [14](recipes/14_picks_per_labor_hour.sql) | Lines picked per labor hour | Pre-aggregating two facts to avoid fan-out |
| [15](recipes/15_date_spine.sql) | Fill missing days with zeros | Date spine with LEFT JOIN |
| [16](recipes/16_pivot_category_by_dc.sql) | Category sales with one column per DC | Pivot with SUM(CASE WHEN) |
| [17](recipes/17_data_quality_checks.sql) | Data quality checks before a refresh | UNION ALL of named checks |

## What the recipes find in this data

- **22 of 150 items make up 80% of sales** (recipe 03).
- **DC03 is slow to put receipts away:** a median of 13.9 hours against about 7.6 at the other DCs, and only 80% within 24 hours (recipe 08).
- **DC04 holds the most days of supply** at 54 days and turns 6.8 times a year, against 25.5 days and 14.6 turns at DC02 (recipe 13).
- **DC01 picks the fewest lines per labor hour**, about 61 against 74 to 84 elsewhere (recipe 14).
- **Plumbing lost the most sales to stockouts**, $528k over the year (recipe 06).
- **Using today's cost overstates cost of goods** in the first quarter by $468k, because costs rose during the year (recipe 07).

![Dock to stock](images/dock_to_stock.png)

## Run it

```bash
pip install -r requirements.txt
python generator/generate_data.py   # data/*.parquet
python -m cookbook.run              # runs every recipe, writes docs/recipes.md
python -m cookbook.run 05 08        # runs selected recipes and prints row counts
python -m cookbook.charts           # images/
pytest
```

Each recipe is plain SQL. To run one by hand, open DuckDB in the repository folder, run `recipes/00_setup.sql`, then the recipe.

## Tests

`tests/test_recipes.py` runs all 17 recipes and checks the key answers against an independent pandas calculation: the dedup count, fill rate, the A-item count, the longest stockout streak, cost at the time of sale and the data quality results.

## Moving a recipe to SQL Server or Fabric

The recipes are written for DuckDB. The main changes for T-SQL (SQL Server, Azure SQL, Fabric warehouse) are:

| DuckDB | T-SQL |
|:--|:--|
| `QUALIFY rn <= 3` | Wrap in a CTE and filter `WHERE rn <= 3` |
| `QUANTILE_CONT(x, 0.9)` | `PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY x) OVER (PARTITION BY ...)` |
| `date_diff('minute', a, b)` | `DATEDIFF(minute, a, b)` |
| `date - INTEGER` | `DATEADD(day, -n, date)` |
| `date_trunc('month', d)` | `DATETRUNC(month, d)` (SQL Server 2022) or `DATEFROMPARTS(YEAR(d), MONTH(d), 1)` |
| `SELECT * EXCLUDE (rn)` | List the columns |
| `LIMIT 10` | `TOP 10` |
| `COUNT(DISTINCT (a, b))` | `COUNT(DISTINCT CONCAT(a, '|', b))` |

## Repository layout

```
generator/   synthetic star schema
recipes/     00_setup.sql and the 17 recipes
cookbook/    recipe runner and charts
data/        Parquet tables
docs/        every recipe with its result
tests/       recipe checks against pandas
```

## Notes

All items, stores, DCs and numbers are made up.

## License

MIT
