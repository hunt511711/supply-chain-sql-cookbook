-- Recipe: Pivot sales by category into DC columns
-- Question: Show each category's sales with one column per DC.
-- Technique: PIVOT (or SUM(CASE WHEN ...) in any SQL dialect)
SELECT i.category,
       ROUND(SUM(CASE WHEN o.dc_code = 'DC01' THEN o.net_sales ELSE 0 END)) AS dc01,
       ROUND(SUM(CASE WHEN o.dc_code = 'DC02' THEN o.net_sales ELSE 0 END)) AS dc02,
       ROUND(SUM(CASE WHEN o.dc_code = 'DC03' THEN o.net_sales ELSE 0 END)) AS dc03,
       ROUND(SUM(CASE WHEN o.dc_code = 'DC04' THEN o.net_sales ELSE 0 END)) AS dc04,
       ROUND(SUM(o.net_sales)) AS total
FROM fact_order_line o JOIN dim_item i USING (item_id)
GROUP BY i.category
ORDER BY total DESC;
