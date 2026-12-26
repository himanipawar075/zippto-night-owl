-- Raw rows exactly as delivered
CREATE OR REPLACE TABLE raw AS
SELECT * FROM read_csv('data/orders.csv', header=true, types={'created_at':'VARCHAR'});

-- One timezone (IST) and one spelling per city
CREATE OR REPLACE TABLE std AS
SELECT * EXCLUDE (city, created_at),
  CASE lower(trim(city))
    WHEN 'bangalore' THEN 'Bengaluru' WHEN 'blr' THEN 'Bengaluru' WHEN 'bengaluru' THEN 'Bengaluru'
    WHEN 'bombay' THEN 'Mumbai'       WHEN 'mumbai' THEN 'Mumbai'
    WHEN 'gurgaon' THEN 'Gurugram'    WHEN 'gurugram' THEN 'Gurugram'
    WHEN 'hyd' THEN 'Hyderabad'       WHEN 'hyderabad' THEN 'Hyderabad' END AS city,
  CASE WHEN created_at LIKE '%Z'   -- UTC rows end in Z
       THEN strptime(created_at, '%Y-%m-%dT%H:%M:%SZ') + INTERVAL '5 hours 30 minutes'
       ELSE strptime(created_at, '%Y-%m-%d %H:%M:%S') END AS created_ist
FROM raw;

-- order_id is unique per order (refunds carry a -R suffix), so keep one row per id
CREATE OR REPLACE TABLE dedup AS
SELECT * FROM std
QUALIFY row_number() OVER (PARTITION BY order_id ORDER BY source_system) = 1;

CREATE OR REPLACE TABLE refunds AS
SELECT regexp_replace(order_id, '-R$', '') AS order_id, -sum(gmv) AS refund_amt
FROM dedup WHERE status = 'REFUNDED' AND NOT is_test
GROUP BY 1;

-- Delivered, non-test orders with their refund attached
CREATE OR REPLACE TABLE orders AS
SELECT d.*, coalesce(r.refund_amt, 0) AS refund_amt,
  hour(created_ist) AS hr,
  CASE WHEN hour(created_ist) < 4 THEN 'night' ELSE 'day' END AS period,
  created_ist >= TIMESTAMP '2026-09-28' AS since_launch
FROM dedup d LEFT JOIN refunds r USING (order_id)
WHERE d.status = 'DELIVERED' AND NOT d.is_test;
