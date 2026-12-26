CREATE OR REPLACE TABLE rider AS SELECT * FROM read_csv('data/cost_rider_by_hour.csv');
CREATE OR REPLACE TABLE stores AS SELECT * FROM read_csv('data/stores.csv');

-- Variable margin per order (22% margin and Rs 7 packaging are from cost_sheet.json)
CREATE OR REPLACE VIEW order_margin AS
SELECT o.*, 0.22*(gmv-discount) + delivery_fee - rider_cost_per_order - 7 AS variable_margin
FROM orders o JOIN rider r ON o.hr = r.hour;

-- Fixed night cost: every night-enabled store x every night since launch, orders or not
CREATE OR REPLACE TABLE night_cost AS
SELECT s.city, s.store_id, n.night, 2300.0 AS cost
FROM stores s,
  (SELECT unnest(generate_series(DATE '2026-09-28',
          (SELECT max(created_ist)::DATE FROM orders), INTERVAL 1 DAY))::DATE AS night) n
WHERE s.night_enabled;

CREATE OR REPLACE VIEW margin_city AS
WITH v AS (SELECT city, period, count(*) n, sum(variable_margin) vm, sum(refund_amt) refunds
           FROM order_margin WHERE since_launch GROUP BY 1,2),
     f AS (SELECT city, sum(cost) store_cost FROM night_cost GROUP BY 1)
SELECT city, period, n AS orders,
  round(vm/n, 2) AS variable_margin_per_order,
  round(CASE WHEN period='night' THEN store_cost/n ELSE 0 END, 2) AS store_cost_per_order,
  round((vm - CASE WHEN period='night' THEN store_cost ELSE 0 END)/n, 2) AS cm_per_order,
  round((vm - refunds - CASE WHEN period='night' THEN store_cost ELSE 0 END)/n, 2) AS cm_after_full_refunds
FROM v JOIN f USING (city);
