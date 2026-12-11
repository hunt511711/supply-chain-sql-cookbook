-- Recipe: Data quality checks before a refresh
-- Question: Are there orphan keys, impossible quantities or missing dates that would break the report?
-- Technique: one UNION ALL of named checks, each returning a count of failing rows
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
