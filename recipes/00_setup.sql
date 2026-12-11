-- Setup: expose each Parquet file as a view with the table's name, with dates typed as DATE.
-- Run once per connection.
CREATE OR REPLACE VIEW dim_date AS SELECT * REPLACE (CAST(date AS DATE) AS date) FROM 'data/dim_date.parquet';
CREATE OR REPLACE VIEW dim_item AS SELECT * FROM 'data/dim_item.parquet';
CREATE OR REPLACE VIEW dim_item_cost AS SELECT * FROM 'data/dim_item_cost.parquet';
CREATE OR REPLACE VIEW dim_customer AS SELECT * FROM 'data/dim_customer.parquet';
CREATE OR REPLACE VIEW fact_order_line_raw AS
SELECT * REPLACE (CAST(order_date AS DATE) AS order_date, CAST(ship_date AS DATE) AS ship_date)
FROM 'data/fact_order_line.parquet';
CREATE OR REPLACE VIEW fact_inventory_daily AS SELECT * REPLACE (CAST(date AS DATE) AS date) FROM 'data/fact_inventory_daily.parquet';
CREATE OR REPLACE VIEW fact_receipt AS SELECT * FROM 'data/fact_receipt.parquet';
CREATE OR REPLACE VIEW fact_labor AS SELECT * REPLACE (CAST(date AS DATE) AS date) FROM 'data/fact_labor.parquet';
-- Clean order lines: the raw load has duplicates (see recipe 01); everything else reads this view.
CREATE OR REPLACE VIEW fact_order_line AS
SELECT * EXCLUDE (rn) FROM (
    SELECT *, ROW_NUMBER() OVER (PARTITION BY order_id, line_no ORDER BY loaded_at) AS rn
    FROM fact_order_line_raw)
WHERE rn = 1;
