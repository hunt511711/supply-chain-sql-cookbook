# Recipes and results

Every query below runs on the synthetic data in `data/`. Results are the first rows of the output.

## 01. Find and remove duplicate rows from a reloaded file

**Question:** The nightly load ran twice for some orders. Which order lines are duplicated, and how do we keep one copy?

**Technique:** ROW_NUMBER() over the business key, keep the first load

```sql
SELECT order_id, line_no, COUNT(*) AS copies, MIN(loaded_at) AS first_load, MAX(loaded_at) AS last_load
FROM fact_order_line_raw
GROUP BY order_id, line_no
HAVING COUNT(*) > 1
ORDER BY order_id, line_no
LIMIT 10;
```

| order_id   | line_no   | copies   | first_load       | last_load        |
|:-----------|:----------|:---------|:-----------------|:-----------------|
| 500056     | 6         | 2        | 2025-07-01 03:15 | 2025-07-02 03:15 |
| 501793     | 2         | 2        | 2025-07-01 03:15 | 2025-07-02 03:15 |
| 502071     | 3         | 2        | 2025-07-01 03:15 | 2025-07-02 03:15 |
| 502251     | 3         | 2        | 2025-07-01 03:15 | 2025-07-02 03:15 |
| 502278     | 1         | 2        | 2025-07-01 03:15 | 2025-07-02 03:15 |
| 503072     | 2         | 2        | 2025-07-01 03:15 | 2025-07-02 03:15 |
| 504138     | 2         | 2        | 2025-07-01 03:15 | 2025-07-02 03:15 |
| 504391     | 14        | 2        | 2025-07-01 03:15 | 2025-07-02 03:15 |
| 504728     | 1         | 2        | 2025-07-01 03:15 | 2025-07-02 03:15 |
| 507568     | 5         | 2        | 2025-07-01 03:15 | 2025-07-02 03:15 |

## 02. Line fill rate and unit fill rate by DC and fiscal period

**Question:** What share of order lines shipped complete, and what share of units shipped, each period?

**Technique:** conditional aggregation, join to a fiscal calendar

```sql
SELECT d.fiscal_period, o.dc_code,
       COUNT(*) AS lines,
       ROUND(AVG(CASE WHEN o.qty_shipped = o.qty_ordered THEN 1.0 ELSE 0 END), 4) AS line_fill_rate,
       ROUND(SUM(o.qty_shipped) * 1.0 / SUM(o.qty_ordered), 4) AS unit_fill_rate
FROM fact_order_line o
JOIN dim_date d ON d.date = o.order_date
GROUP BY d.fiscal_period, o.dc_code
ORDER BY d.fiscal_period, o.dc_code;
```

| fiscal_period   | dc_code   | lines   | line_fill_rate   | unit_fill_rate   |
|:----------------|:----------|:--------|:-----------------|:-----------------|
| 1               | DC01      | 3,935   | 0.957            | 0.973            |
| 1               | DC02      | 4,493   | 0.913            | 0.925            |
| 1               | DC03      | 2,711   | 0.963            | 0.978            |
| 1               | DC04      | 2,169   | 0.946            | 0.966            |
| 2               | DC01      | 3,800   | 0.952            | 0.968            |
| 2               | DC02      | 4,801   | 0.956            | 0.972            |
| 2               | DC03      | 2,832   | 0.926            | 0.954            |
| 2               | DC04      | 2,285   | 0.944            | 0.963            |
| 3               | DC01      | 4,953   | 0.964            | 0.98             |
| 3               | DC02      | 6,171   | 0.956            | 0.975            |
| 3               | DC03      | 3,499   | 0.962            | 0.978            |
| 3               | DC04      | 2,850   | 0.921            | 0.936            |

_36 more rows._

## 03. ABC classification with a running Pareto

**Question:** Which items make up the first 80% of sales (A), the next 15% (B) and the last 5% (C)?

**Technique:** running SUM() OVER (ORDER BY ...), CASE on the share before each item

```sql
WITH item_sales AS (
    SELECT item_id, SUM(net_sales) AS sales
    FROM fact_order_line
    GROUP BY item_id
), ranked AS (
    SELECT item_id, sales,
           (SUM(sales) OVER (ORDER BY sales DESC, item_id ROWS UNBOUNDED PRECEDING) - sales)
             / SUM(sales) OVER () AS share_before
    FROM item_sales
), classed AS (
    SELECT *, CASE WHEN share_before < 0.80 THEN 'A' WHEN share_before < 0.95 THEN 'B' ELSE 'C' END AS abc_class
    FROM ranked
)
SELECT abc_class, COUNT(*) AS items, ROUND(SUM(sales)) AS sales,
       ROUND(SUM(sales) / SUM(SUM(sales)) OVER (), 3) AS share_of_sales
FROM classed
GROUP BY abc_class
ORDER BY abc_class;
```

| abc_class   | items   | sales      | share_of_sales   |
|:------------|:--------|:-----------|:-----------------|
| A           | 22      | 63,299,060 | 0.804            |
| B           | 42      | 11,462,252 | 0.146            |
| C           | 86      | 3,932,922  | 0.05             |

## 04. Top 3 items per DC

**Question:** What are the three best-selling items at each DC?

**Technique:** QUALIFY with ROW_NUMBER() (in T-SQL, wrap in a CTE and filter on rn)

```sql
SELECT o.dc_code, o.item_id, i.category, ROUND(SUM(o.net_sales)) AS sales,
       ROW_NUMBER() OVER (PARTITION BY o.dc_code ORDER BY SUM(o.net_sales) DESC) AS rank_in_dc
FROM fact_order_line o
JOIN dim_item i USING (item_id)
GROUP BY o.dc_code, o.item_id, i.category
QUALIFY rank_in_dc <= 3
ORDER BY o.dc_code, rank_in_dc;
```

| dc_code   | item_id   | category   | sales     | rank_in_dc   |
|:----------|:----------|:-----------|:----------|:-------------|
| DC01      | I10041    | Paint      | 4,333,425 | 1            |
| DC01      | I10042    | Fasteners  | 2,834,925 | 2            |
| DC01      | I10090    | Hand Tools | 1,767,554 | 3            |
| DC02      | I10041    | Paint      | 6,245,658 | 1            |
| DC02      | I10042    | Fasteners  | 3,594,509 | 2            |
| DC02      | I10090    | Hand Tools | 2,216,325 | 3            |
| DC03      | I10041    | Paint      | 3,879,411 | 1            |
| DC03      | I10042    | Fasteners  | 2,262,179 | 2            |
| DC03      | I10090    | Hand Tools | 1,366,357 | 3            |
| DC04      | I10041    | Paint      | 2,714,479 | 1            |
| DC04      | I10042    | Fasteners  | 1,676,770 | 2            |
| DC04      | I10090    | Hand Tools | 1,000,567 | 3            |

## 05. Stockout streaks (gaps and islands)

**Question:** Which item-DCs had the longest runs of consecutive days with zero on hand?

**Technique:** date minus ROW_NUMBER() gives the same value for every day in a streak

```sql
WITH outs AS (
    SELECT dc_code, item_id, date,
           date - CAST(ROW_NUMBER() OVER (PARTITION BY dc_code, item_id ORDER BY date) AS INTEGER) AS streak_key
    FROM fact_inventory_daily
    WHERE on_hand_units = 0
)
SELECT dc_code, item_id, MIN(date) AS first_day, MAX(date) AS last_day, COUNT(*) AS days_out
FROM outs
GROUP BY dc_code, item_id, streak_key
ORDER BY days_out DESC, dc_code, item_id
LIMIT 10;
```

| dc_code   | item_id   | first_day   | last_day   | days_out   |
|:----------|:----------|:------------|:-----------|:-----------|
| DC03      | I10039    | 2024-09-28  | 2024-10-12 | 15         |
| DC04      | I10048    | 2025-05-01  | 2025-05-15 | 15         |
| DC04      | I10052    | 2024-12-22  | 2025-01-02 | 12         |
| DC01      | I10077    | 2025-03-10  | 2025-03-19 | 10         |
| DC03      | I10115    | 2025-04-04  | 2025-04-12 | 9          |
| DC03      | I10121    | 2025-01-02  | 2025-01-10 | 9          |
| DC01      | I10006    | 2025-05-09  | 2025-05-16 | 8          |
| DC01      | I10016    | 2025-03-12  | 2025-03-19 | 8          |
| DC01      | I10028    | 2025-06-06  | 2025-06-13 | 8          |
| DC01      | I10035    | 2024-09-29  | 2024-10-06 | 8          |

## 06. Sales lost to stockouts

**Question:** How much did lines that shipped zero because the DC was out cost us, by category?

**Technique:** join a fact to a daily snapshot on date, DC and item

```sql
SELECT i.category,
       COUNT(*) AS lines_shorted,
       ROUND(SUM(o.qty_ordered * i.list_price)) AS lost_sales
FROM fact_order_line o
JOIN fact_inventory_daily v ON v.date = o.order_date AND v.dc_code = o.dc_code AND v.item_id = o.item_id
JOIN dim_item i ON i.item_id = o.item_id
WHERE v.on_hand_units = 0 AND o.qty_shipped = 0
GROUP BY i.category
ORDER BY lost_sales DESC;
```

| category        | lines_shorted   | lost_sales   |
|:----------------|:----------------|:-------------|
| Plumbing        | 1,748           | 528,077      |
| Paint           | 292             | 313,032      |
| Electrical      | 932             | 255,597      |
| Fasteners       | 547             | 215,277      |
| Hand Tools      | 613             | 205,344      |
| Lawn and Garden | 103             | 14,145       |

## 07. Gross margin using the cost that was valid on the order date (SCD type 2)

**Question:** What was gross margin by quarter, using each item's cost at the time of sale rather than today's cost?

**Technique:** range join on valid_from / valid_to

```sql
SELECT d.fiscal_quarter,
       ROUND(SUM(o.net_sales)) AS sales,
       ROUND(SUM(o.qty_shipped * c.unit_cost)) AS cost_at_sale,
       ROUND(SUM(o.qty_shipped * cur.unit_cost)) AS cost_if_using_current,
       ROUND(1 - SUM(o.qty_shipped * c.unit_cost) / SUM(o.net_sales), 4) AS gross_margin
FROM fact_order_line o
JOIN dim_date d ON d.date = o.order_date
JOIN dim_item_cost c ON c.item_id = o.item_id AND o.order_date BETWEEN c.valid_from AND c.valid_to
JOIN dim_item_cost cur ON cur.item_id = o.item_id AND cur.is_current
GROUP BY d.fiscal_quarter
ORDER BY d.fiscal_quarter;
```

| fiscal_quarter   | sales      | cost_at_sale   | cost_if_using_current   | gross_margin   |
|:-----------------|:-----------|:---------------|:------------------------|:---------------|
| 1                | 17,255,380 | 10,768,316     | 11,236,435              | 0.376          |
| 2                | 19,321,444 | 12,349,323     | 12,575,148              | 0.361          |
| 3                | 21,117,633 | 13,678,295     | 13,755,127              | 0.352          |
| 4                | 20,999,777 | 13,650,273     | 13,662,821              | 0.35           |

## 08. Dock-to-stock time percentiles

**Question:** How long do receipts take from arrival to put-away at each DC, at the median and the 90th percentile?

**Technique:** interval arithmetic and QUANTILE_CONT (PERCENTILE_CONT ... WITHIN GROUP in T-SQL)

```sql
SELECT dc_code,
       COUNT(*) AS receipts,
       ROUND(QUANTILE_CONT(date_diff('minute', arrived_at, put_away_at) / 60.0, 0.5), 1) AS median_hours,
       ROUND(QUANTILE_CONT(date_diff('minute', arrived_at, put_away_at) / 60.0, 0.9), 1) AS p90_hours,
       ROUND(AVG(CASE WHEN date_diff('minute', arrived_at, put_away_at) <= 24 * 60 THEN 1.0 ELSE 0 END), 3) AS within_24h
FROM fact_receipt
GROUP BY dc_code
ORDER BY dc_code;
```

| dc_code   | receipts   | median_hours   | p90_hours   | within_24h   |
|:----------|:-----------|:---------------|:------------|:-------------|
| DC01      | 2,228      | 7.7            | 17.7        | 0.966        |
| DC02      | 2,201      | 7.7            | 17.1        | 0.973        |
| DC03      | 2,306      | 13.9           | 31.1        | 0.801        |
| DC04      | 2,265      | 7.4            | 17.8        | 0.968        |

## 09. Order-to-ship cycle time distribution

**Question:** What share of shipped lines left the DC the next day versus two days later?

**Technique:** DATEDIFF, a histogram with GROUP BY, share of total with a window

```sql
SELECT dc_code,
       date_diff('day', order_date, ship_date) AS days_to_ship,
       COUNT(*) AS lines,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY dc_code), 3) AS share
FROM fact_order_line
WHERE ship_date IS NOT NULL
GROUP BY dc_code, days_to_ship
ORDER BY dc_code, days_to_ship;
```

| dc_code   | days_to_ship   | lines   | share   |
|:----------|:---------------|:--------|:--------|
| DC01      | 1              | 46,109  | 0.851   |
| DC01      | 2              | 8,085   | 0.149   |
| DC02      | 1              | 60,114  | 0.852   |
| DC02      | 2              | 10,433  | 0.148   |
| DC03      | 1              | 35,969  | 0.85    |
| DC03      | 2              | 6,348   | 0.15    |
| DC04      | 1              | 27,190  | 0.85    |
| DC04      | 2              | 4,814   | 0.15    |

## 10. Period sales with a fiscal year-to-date running total and period-over-period change

**Question:** How are sales building through the fiscal year, and how does each period compare with the one before?

**Technique:** SUM() OVER for YTD, LAG() for prior period; 5-week periods need per-week normalizing

```sql
WITH p AS (
    SELECT d.fiscal_period, COUNT(DISTINCT d.fiscal_week) AS weeks, SUM(o.net_sales) AS sales
    FROM fact_order_line o JOIN dim_date d ON d.date = o.order_date
    GROUP BY d.fiscal_period
)
SELECT fiscal_period, weeks,
       ROUND(sales) AS sales,
       ROUND(SUM(sales) OVER (ORDER BY fiscal_period)) AS ytd_sales,
       ROUND(sales / weeks) AS sales_per_week,
       ROUND((sales / weeks) / LAG(sales / weeks) OVER (ORDER BY fiscal_period) - 1, 3) AS change_per_week_vs_prior
FROM p
ORDER BY fiscal_period;
```

| fiscal_period   | weeks   | sales     | ytd_sales   | sales_per_week   | change_per_week_vs_prior   |
|:----------------|:--------|:----------|:------------|:-----------------|:---------------------------|
| 1               | 4       | 5,157,551 | 5,157,551   | 1,289,388        |                            |
| 2               | 4       | 5,301,864 | 10,459,415  | 1,325,466        | 0.028                      |
| 3               | 5       | 6,795,965 | 17,255,380  | 1,359,193        | 0.025                      |
| 4               | 4       | 5,755,848 | 23,011,228  | 1,438,962        | 0.059                      |
| 5               | 4       | 5,929,850 | 28,941,078  | 1,482,462        | 0.03                       |
| 6               | 5       | 7,635,747 | 36,576,825  | 1,527,149        | 0.03                       |
| 7               | 4       | 6,350,909 | 42,927,734  | 1,587,727        | 0.04                       |
| 8               | 4       | 6,538,142 | 49,465,876  | 1,634,536        | 0.029                      |
| 9               | 5       | 8,228,581 | 57,694,457  | 1,645,716        | 0.007                      |
| 10              | 4       | 6,585,771 | 64,280,228  | 1,646,443        | 0                          |
| 11              | 4       | 6,538,111 | 70,818,339  | 1,634,528        | -0.007                     |
| 12              | 5       | 7,875,895 | 78,694,234  | 1,575,179        | -0.036                     |

## 11. Customer cohorts and retention

**Question:** Of the stores that started ordering in each quarter, how many were still ordering in each later quarter?

**Technique:** first-order date per customer, then a cohort-by-period count

```sql
WITH first_q AS (
    SELECT o.customer_id, MIN(d.fiscal_quarter) AS cohort_q
    FROM fact_order_line o JOIN dim_date d ON d.date = o.order_date
    GROUP BY o.customer_id
), active AS (
    SELECT DISTINCT o.customer_id, d.fiscal_quarter AS q
    FROM fact_order_line o JOIN dim_date d ON d.date = o.order_date
)
SELECT f.cohort_q,
       COUNT(DISTINCT f.customer_id) AS stores,
       COUNT(DISTINCT CASE WHEN a.q = 1 THEN a.customer_id END) AS active_q1,
       COUNT(DISTINCT CASE WHEN a.q = 2 THEN a.customer_id END) AS active_q2,
       COUNT(DISTINCT CASE WHEN a.q = 3 THEN a.customer_id END) AS active_q3,
       COUNT(DISTINCT CASE WHEN a.q = 4 THEN a.customer_id END) AS active_q4
FROM first_q f JOIN active a USING (customer_id)
GROUP BY f.cohort_q
ORDER BY f.cohort_q;
```

| cohort_q   | stores   | active_q1   | active_q2   | active_q3   | active_q4   |
|:-----------|:---------|:------------|:------------|:------------|:------------|
| 1          | 191      | 191         | 191         | 187         | 181         |
| 2          | 23       | 0           | 23          | 23          | 23          |
| 3          | 18       | 0           | 0           | 18          | 18          |
| 4          | 4        | 0           | 0           | 0           | 4           |

## 12. Stores that stopped ordering

**Question:** Which stores have not ordered in the last 8 weeks of the year, and what did they buy before?

**Technique:** anti-join with NOT EXISTS, MAX() for last activity

```sql
SELECT c.customer_id, c.dc_code, MAX(o.order_date) AS last_order,
       ROUND(SUM(o.net_sales)) AS sales_this_year
FROM dim_customer c
JOIN fact_order_line o USING (customer_id)
WHERE NOT EXISTS (
    SELECT 1 FROM fact_order_line r
    WHERE r.customer_id = c.customer_id
      AND r.order_date > (SELECT MAX(date) FROM dim_date) - INTERVAL 56 DAY)
GROUP BY c.customer_id, c.dc_code
ORDER BY sales_this_year DESC
LIMIT 10;
```

| customer_id   | dc_code   | last_order   | sales_this_year   |
|:--------------|:----------|:-------------|:------------------|
| S3216         | DC04      | 2025-05-02   | 307,763           |
| S3027         | DC03      | 2025-03-28   | 303,333           |
| S3031         | DC03      | 2025-04-17   | 292,537           |
| S3131         | DC02      | 2025-03-19   | 286,132           |
| S3132         | DC01      | 2025-03-03   | 265,194           |
| S3138         | DC01      | 2025-03-11   | 251,114           |
| S3055         | DC04      | 2025-01-15   | 222,017           |
| S3134         | DC04      | 2025-04-04   | 202,781           |
| S3195         | DC03      | 2024-12-13   | 167,005           |
| S3098         | DC02      | 2024-11-22   | 161,810           |

## 13. Days of supply and inventory turns at period end

**Question:** At the end of the last period, how many days of demand does each DC hold, and how fast does stock turn?

**Technique:** CTEs to combine a snapshot (last day) with a flow (average daily shipments)

```sql
WITH last_day AS (SELECT MAX(date) AS d FROM dim_date),
on_hand AS (
    SELECT v.dc_code, SUM(v.on_hand_units * i.list_price) AS on_hand_value
    FROM fact_inventory_daily v JOIN dim_item i USING (item_id), last_day
    WHERE v.date = last_day.d
    GROUP BY v.dc_code
), avg_inv AS (
    SELECT v.dc_code, SUM(v.on_hand_units * i.list_price) / COUNT(DISTINCT v.date) AS avg_value
    FROM fact_inventory_daily v JOIN dim_item i USING (item_id)
    GROUP BY v.dc_code
), demand AS (
    SELECT dc_code, SUM(net_sales) / 364 AS daily_sales, SUM(net_sales) AS annual_sales
    FROM fact_order_line GROUP BY dc_code
)
SELECT h.dc_code, ROUND(h.on_hand_value) AS on_hand_value, ROUND(d.daily_sales) AS daily_sales,
       ROUND(h.on_hand_value / d.daily_sales, 1) AS days_of_supply,
       ROUND(d.annual_sales / a.avg_value, 1) AS turns
FROM on_hand h JOIN demand d USING (dc_code) JOIN avg_inv a USING (dc_code)
ORDER BY h.dc_code;
```

| dc_code   | on_hand_value   | daily_sales   | days_of_supply   | turns   |
|:----------|:----------------|:--------------|:-----------------|:--------|
| DC01      | 1,923,981       | 58,067        | 33.1             | 11      |
| DC02      | 1,954,679       | 76,712        | 25.5             | 14.6    |
| DC03      | 2,160,804       | 46,787        | 46.2             | 8       |
| DC04      | 1,874,297       | 34,627        | 54.1             | 6.8     |

## 14. Lines picked per labor hour by DC and month

**Question:** Which DC picks the most lines per labor hour, and is it getting better?

**Technique:** aggregate two facts to the same grain before joining, to avoid fan-out

```sql
WITH picks AS (
    SELECT dc_code, date_trunc('month', ship_date) AS month, COUNT(*) AS lines_picked
    FROM fact_order_line WHERE ship_date IS NOT NULL
    GROUP BY dc_code, month
), hours AS (
    SELECT dc_code, date_trunc('month', date) AS month, SUM(picker_hours) AS picker_hours
    FROM fact_labor GROUP BY dc_code, month
)
SELECT p.dc_code, strftime(p.month, '%Y-%m') AS month, p.lines_picked, ROUND(h.picker_hours) AS picker_hours,
       ROUND(p.lines_picked / h.picker_hours, 2) AS lines_per_hour
FROM picks p JOIN hours h USING (dc_code, month)
WHERE p.month >= DATE '2025-03-01'
ORDER BY p.dc_code, month;
```

| dc_code   | month   | lines_picked   | picker_hours   | lines_per_hour   |
|:----------|:--------|:---------------|:---------------|:-----------------|
| DC01      | 2025-03 | 4,635          | 76             | 60.7             |
| DC01      | 2025-04 | 4,860          | 80             | 60.8             |
| DC01      | 2025-05 | 5,020          | 81             | 62               |
| DC01      | 2025-06 | 4,171          | 67             | 62               |
| DC02      | 2025-03 | 6,269          | 74             | 85.3             |
| DC02      | 2025-04 | 6,798          | 82             | 82.6             |
| DC02      | 2025-05 | 6,812          | 81             | 83.8             |
| DC02      | 2025-06 | 5,949          | 72             | 82.4             |
| DC03      | 2025-03 | 4,084          | 56             | 72.9             |
| DC03      | 2025-04 | 3,754          | 51             | 74.3             |
| DC03      | 2025-05 | 4,150          | 55             | 75.2             |
| DC03      | 2025-06 | 3,461          | 47             | 73.5             |

_4 more rows._

## 15. Fill missing days with a date spine

**Question:** Show daily shipped lines for one store for its first two weeks, including days with no orders as zero.

**Technique:** LEFT JOIN from a calendar, COALESCE for the gaps

```sql
WITH store_days AS (
    SELECT ship_date AS date, COUNT(*) AS lines
    FROM fact_order_line
    WHERE customer_id = 'S3002' AND ship_date IS NOT NULL
    GROUP BY ship_date
)
SELECT d.date, d.day_name, COALESCE(s.lines, 0) AS lines_shipped
FROM dim_date d LEFT JOIN store_days s USING (date)
WHERE d.date BETWEEN DATE '2024-07-01' AND DATE '2024-07-14'
ORDER BY d.date;
```

| date       | day_name   | lines_shipped   |
|:-----------|:-----------|:----------------|
| 2024-07-01 | Monday     | 0               |
| 2024-07-02 | Tuesday    | 13              |
| 2024-07-03 | Wednesday  | 0               |
| 2024-07-04 | Thursday   | 0               |
| 2024-07-05 | Friday     | 0               |
| 2024-07-06 | Saturday   | 7               |
| 2024-07-07 | Sunday     | 1               |
| 2024-07-08 | Monday     | 0               |
| 2024-07-09 | Tuesday    | 5               |
| 2024-07-10 | Wednesday  | 1               |
| 2024-07-11 | Thursday   | 0               |
| 2024-07-12 | Friday     | 0               |

_2 more rows._

## 16. Pivot sales by category into DC columns

**Question:** Show each category's sales with one column per DC.

**Technique:** PIVOT (or SUM(CASE WHEN ...) in any SQL dialect)

```sql
SELECT i.category,
       ROUND(SUM(CASE WHEN o.dc_code = 'DC01' THEN o.net_sales ELSE 0 END)) AS dc01,
       ROUND(SUM(CASE WHEN o.dc_code = 'DC02' THEN o.net_sales ELSE 0 END)) AS dc02,
       ROUND(SUM(CASE WHEN o.dc_code = 'DC03' THEN o.net_sales ELSE 0 END)) AS dc03,
       ROUND(SUM(CASE WHEN o.dc_code = 'DC04' THEN o.net_sales ELSE 0 END)) AS dc04,
       ROUND(SUM(o.net_sales)) AS total
FROM fact_order_line o JOIN dim_item i USING (item_id)
GROUP BY i.category
ORDER BY total DESC;
```

| category        | dc01      | dc02      | dc03      | dc04      | total      |
|:----------------|:----------|:----------|:----------|:----------|:-----------|
| Paint           | 6,299,599 | 8,935,941 | 5,470,528 | 3,945,115 | 24,651,184 |
| Plumbing        | 4,493,295 | 5,693,795 | 3,386,380 | 2,521,957 | 16,095,427 |
| Fasteners       | 3,861,883 | 4,911,607 | 3,076,527 | 2,284,989 | 14,135,006 |
| Hand Tools      | 3,339,899 | 4,251,002 | 2,584,232 | 1,935,298 | 12,110,431 |
| Electrical      | 2,886,145 | 3,768,126 | 2,299,576 | 1,753,571 | 10,707,418 |
| Lawn and Garden | 255,469   | 362,864   | 213,087   | 163,348   | 994,768    |

## 17. Data quality checks before a refresh

**Question:** Are there orphan keys, impossible quantities or missing dates that would break the report?

**Technique:** one UNION ALL of named checks, each returning a count of failing rows

```sql
SELECT 'order lines with unknown item' AS check_name, COUNT(*) AS failing_rows
FROM fact_order_line o WHERE NOT EXISTS (SELECT 1 FROM dim_item i WHERE i.item_id = o.item_id)
UNION ALL
SELECT 'order lines with unknown store', COUNT(*)
FROM fact_order_line o WHERE NOT EXISTS (SELECT 1 FROM dim_customer c WHERE c.customer_id = o.customer_id)
UNION ALL
SELECT 'shipped more than ordered', COUNT(*) FROM fact_order_line WHERE qty_shipped > qty_ordered
UNION ALL
SELECT 'shipped lines with no ship date', COUNT(*) FROM fact_order_line WHERE qty_shipped > 0 AND ship_date IS NULL
UNION ALL
SELECT 'order dates outside the calendar', COUNT(*)
FROM fact_order_line o WHERE NOT EXISTS (SELECT 1 FROM dim_date d WHERE d.date = o.order_date)
UNION ALL
SELECT 'items with overlapping cost rows', COUNT(*)
FROM dim_item_cost a JOIN dim_item_cost b ON a.item_id = b.item_id AND a.valid_from < b.valid_from AND a.valid_to >= b.valid_from
UNION ALL
SELECT 'duplicate order lines in the raw load', COUNT(*) - COUNT(DISTINCT (order_id, line_no)) FROM fact_order_line_raw;
```

| check_name                            | failing_rows   |
|:--------------------------------------|:---------------|
| order lines with unknown item         | 0              |
| order lines with unknown store        | 0              |
| shipped more than ordered             | 0              |
| shipped lines with no ship date       | 0              |
| order dates outside the calendar      | 0              |
| items with overlapping cost rows      | 0              |
| duplicate order lines in the raw load | 40             |
