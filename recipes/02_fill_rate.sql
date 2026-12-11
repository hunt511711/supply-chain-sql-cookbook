-- Recipe: Line fill rate and unit fill rate by DC and fiscal period
-- Question: What share of order lines shipped complete, and what share of units shipped, each period?
-- Technique: conditional aggregation, join to a fiscal calendar
SELECT d.fiscal_period, o.dc_code,
       COUNT(*) AS lines,
       ROUND(AVG(CASE WHEN o.qty_shipped = o.qty_ordered THEN 1.0 ELSE 0 END), 4) AS line_fill_rate,
       ROUND(SUM(o.qty_shipped) * 1.0 / SUM(o.qty_ordered), 4) AS unit_fill_rate
FROM fact_order_line o
JOIN dim_date d ON d.date = o.order_date
GROUP BY d.fiscal_period, o.dc_code
ORDER BY d.fiscal_period, o.dc_code;
