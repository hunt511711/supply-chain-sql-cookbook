-- Recipe: Days of supply and inventory turns at period end
-- Question: At the end of the last period, how many days of demand does each DC hold, and how fast does stock turn?
-- Technique: CTEs to combine a snapshot (last day) with a flow (average daily shipments)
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
