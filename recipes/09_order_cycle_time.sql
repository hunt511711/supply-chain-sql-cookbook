-- Recipe: Order-to-ship cycle time distribution
-- Question: What share of shipped lines left the DC the next day versus two days later?
-- Technique: DATEDIFF, a histogram with GROUP BY, share of total with a window
SELECT dc_code,
       date_diff('day', order_date, ship_date) AS days_to_ship,
       COUNT(*) AS lines,
       ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY dc_code), 3) AS share
FROM fact_order_line
WHERE ship_date IS NOT NULL
GROUP BY dc_code, days_to_ship
ORDER BY dc_code, days_to_ship;
