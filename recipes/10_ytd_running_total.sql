-- Recipe: Period sales with a fiscal year-to-date running total and period-over-period change
-- Question: How are sales building through the fiscal year, and how does each period compare with the one before?
-- Technique: SUM() OVER for YTD, LAG() for prior period; 5-week periods need per-week normalizing
WITH p AS (
    SELECT d.fiscal_period, COUNT(DISTINCT d.fiscal_week) AS weeks, SUM(o.net_sales) AS sales
    FROM fact_order_line o JOIN dim_date d ON d.date = o.order_date
    GROUP BY d.fiscal_period
)
SELECT fiscal_period, weeks,
       ROUND(sales) AS sales,
       ROUND(SUM(sales) OVER (ORDER BY fiscal_period)) AS ytd_sales,
       ROUND(sales / weeks) AS sales_per_week,
       ROUND((sales / weeks) / LAG(sales / weeks) OVER (ORDER BY fiscal_period) - 1, 3) AS change_per_week_vs_prior
FROM p
ORDER BY fiscal_period;
