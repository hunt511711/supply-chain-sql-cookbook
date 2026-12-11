-- Recipe: Find and remove duplicate rows from a reloaded file
-- Question: The nightly load ran twice for some orders. Which order lines are duplicated, and how do we keep one copy?
-- Technique: ROW_NUMBER() over the business key, keep the first load
SELECT order_id, line_no, COUNT(*) AS copies, MIN(loaded_at) AS first_load, MAX(loaded_at) AS last_load
FROM fact_order_line_raw
GROUP BY order_id, line_no
HAVING COUNT(*) > 1
ORDER BY order_id, line_no
LIMIT 10;
