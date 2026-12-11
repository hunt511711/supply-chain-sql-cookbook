-- Recipe: ABC classification with a running Pareto
-- Question: Which items make up the first 80% of sales (A), the next 15% (B) and the last 5% (C)?
-- Technique: running SUM() OVER (ORDER BY ...), CASE on the share before each item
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
