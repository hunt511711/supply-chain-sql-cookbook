-- Recipe: Lines picked per labor hour by DC and month
-- Question: Which DC picks the most lines per labor hour, and is it getting better?
-- Technique: aggregate two facts to the same grain before joining, to avoid fan-out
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
