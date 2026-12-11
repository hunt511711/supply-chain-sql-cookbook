-- Recipe: Gross margin using the cost that was valid on the order date (SCD type 2)
-- Question: What was gross margin by quarter, using each item's cost at the time of sale rather than today's cost?
-- Technique: range join on valid_from / valid_to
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
