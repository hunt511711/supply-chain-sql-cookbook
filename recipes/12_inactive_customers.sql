-- Recipe: Stores that stopped ordering
-- Question: Which stores have not ordered in the last 8 weeks of the year, and what did they buy before?
-- Technique: anti-join with NOT EXISTS, MAX() for last activity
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
