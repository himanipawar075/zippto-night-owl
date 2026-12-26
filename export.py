"""Builds the dashboard data file. Run after run.py."""
import duckdb
con = duckdb.connect('zippto.duckdb')
con.execute("""
COPY (
WITH x AS (
  SELECT o.*, date_trunc('week', created_ist)::DATE AS week,
    CASE WHEN hr<4 THEN '00-04 night' WHEN hr<12 THEN '04-12' WHEN hr<18 THEN '12-18' ELSE '18-24' END AS hour_band
  FROM order_margin o),
fixed AS (SELECT store_id, date_trunc('week', night)::DATE AS week, sum(cost) cost FROM night_cost GROUP BY 1,2),
share AS (SELECT store_id, week, count(*) n FROM x WHERE period='night' AND since_launch GROUP BY 1,2)
SELECT x.city, x.store_id, x.week, x.hr, x.hour_band, coalesce(e.experiment_group,'unassigned') AS experiment_group,
  x.customer_id, x.gmv, (x.delivered_minutes<=x.promised_minutes) AS on_time,
  x.variable_margin - CASE WHEN x.period='night' AND x.since_launch THEN fixed.cost/share.n ELSE 0 END AS margin
FROM x
LEFT JOIN read_csv('data/experiment_assignment.csv') e USING (customer_id)
LEFT JOIN fixed USING (store_id, week) LEFT JOIN share USING (store_id, week)
) TO 'dashboard_data.parquet' (COMPRESSION zstd)
""")
print(con.execute("""SELECT city, hour_band, count(*) orders, round(avg(margin),2) margin_per_order
  FROM 'dashboard_data.parquet' WHERE week>=DATE '2026-09-28' GROUP BY 1,2 ORDER BY 1,2""").df().to_string(index=False))
