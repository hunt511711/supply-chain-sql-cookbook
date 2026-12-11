-- Recipe: Customer cohorts and retention
-- Question: Of the stores that started ordering in each quarter, how many were still ordering in each later quarter?
-- Technique: first-order date per customer, then a cohort-by-period count
WITH first_q AS (
    SELECT o.customer_id, MIN(d.fiscal_quarter) AS cohort_q
    FROM fact_order_line o JOIN dim_date d ON d.date = o.order_date
    GROUP BY o.customer_id
), active AS (
    SELECT DISTINCT o.customer_id, d.fiscal_quarter AS q
    FROM fact_order_line o JOIN dim_date d ON d.date = o.order_date
)
SELECT f.cohort_q,
       COUNT(DISTINCT f.customer_id) AS stores,
       COUNT(DISTINCT CASE WHEN a.q = 1 THEN a.customer_id END) AS active_q1,
       COUNT(DISTINCT CASE WHEN a.q = 2 THEN a.customer_id END) AS active_q2,
       COUNT(DISTINCT CASE WHEN a.q = 3 THEN a.customer_id END) AS active_q3,
       COUNT(DISTINCT CASE WHEN a.q = 4 THEN a.customer_id END) AS active_q4
FROM first_q f JOIN active a USING (customer_id)
GROUP BY f.cohort_q
ORDER BY f.cohort_q;
