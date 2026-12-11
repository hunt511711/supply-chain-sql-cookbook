-- Recipe: Dock-to-stock time percentiles
-- Question: How long do receipts take from arrival to put-away at each DC, at the median and the 90th percentile?
-- Technique: interval arithmetic and QUANTILE_CONT (PERCENTILE_CONT ... WITHIN GROUP in T-SQL)
SELECT dc_code,
       COUNT(*) AS receipts,
       ROUND(QUANTILE_CONT(date_diff('minute', arrived_at, put_away_at) / 60.0, 0.5), 1) AS median_hours,
       ROUND(QUANTILE_CONT(date_diff('minute', arrived_at, put_away_at) / 60.0, 0.9), 1) AS p90_hours,
       ROUND(AVG(CASE WHEN date_diff('minute', arrived_at, put_away_at) <= 24 * 60 THEN 1.0 ELSE 0 END), 3) AS within_24h
FROM fact_receipt
GROUP BY dc_code
ORDER BY dc_code;
