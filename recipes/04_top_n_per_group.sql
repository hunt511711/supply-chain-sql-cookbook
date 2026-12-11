-- Recipe: Top 3 items per DC
-- Question: What are the three best-selling items at each DC?
-- Technique: QUALIFY with ROW_NUMBER() (in T-SQL, wrap in a CTE and filter on rn)
SELECT o.dc_code, o.item_id, i.category, ROUND(SUM(o.net_sales)) AS sales,
       ROW_NUMBER() OVER (PARTITION BY o.dc_code ORDER BY SUM(o.net_sales) DESC) AS rank_in_dc
FROM fact_order_line o
JOIN dim_item i USING (item_id)
GROUP BY o.dc_code, o.item_id, i.category
QUALIFY rank_in_dc <= 3
ORDER BY o.dc_code, rank_in_dc;
