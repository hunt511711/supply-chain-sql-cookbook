-- Recipe: Stockout streaks (gaps and islands)
-- Question: Which item-DCs had the longest runs of consecutive days with zero on hand?
-- Technique: date minus ROW_NUMBER() gives the same value for every day in a streak
WITH outs AS (
    SELECT dc_code, item_id, date,
           date - CAST(ROW_NUMBER() OVER (PARTITION BY dc_code, item_id ORDER BY date) AS INTEGER) AS streak_key
    FROM fact_inventory_daily
    WHERE on_hand_units = 0
)
SELECT dc_code, item_id, MIN(date) AS first_day, MAX(date) AS last_day, COUNT(*) AS days_out
FROM outs
GROUP BY dc_code, item_id, streak_key
ORDER BY days_out DESC, dc_code, item_id
LIMIT 10;
