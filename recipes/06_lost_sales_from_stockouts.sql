-- Recipe: Sales lost to stockouts
-- Question: How much did lines that shipped zero because the DC was out cost us, by category?
-- Technique: join a fact to a daily snapshot on date, DC and item
SELECT i.category,
       COUNT(*) AS lines_shorted,
       ROUND(SUM(o.qty_ordered * i.list_price)) AS lost_sales
FROM fact_order_line o
JOIN fact_inventory_daily v ON v.date = o.order_date AND v.dc_code = o.dc_code AND v.item_id = o.item_id
JOIN dim_item i ON i.item_id = o.item_id
WHERE v.on_hand_units = 0 AND o.qty_shipped = 0
GROUP BY i.category
ORDER BY lost_sales DESC;
