-- Recipe: Fill missing days with a date spine
-- Question: Show daily shipped lines for one store for its first two weeks, including days with no orders as zero.
-- Technique: LEFT JOIN from a calendar, COALESCE for the gaps
WITH store_days AS (
    SELECT ship_date AS date, COUNT(*) AS lines
    FROM fact_order_line
    WHERE customer_id = 'S3002' AND ship_date IS NOT NULL
    GROUP BY ship_date
)
SELECT d.date, d.day_name, COALESCE(s.lines, 0) AS lines_shipped
FROM dim_date d LEFT JOIN store_days s USING (date)
WHERE d.date BETWEEN DATE '2024-07-01' AND DATE '2024-07-14'
ORDER BY d.date;
