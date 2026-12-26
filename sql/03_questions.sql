-- Q1 delivered orders after cleaning
SELECT count(*) FROM orders;
-- Q2 net GMV by city since launch
SELECT city, round(sum(gmv - refund_amt),2) AS net_gmv FROM orders WHERE since_launch GROUP BY 1 ORDER BY 2 DESC;
-- Q3 night share %
SELECT round(100.0*avg((period='night')::INT),2) FROM orders WHERE since_launch;
-- Q4 AOV, Q5 on-time %, Q9 refund rate %
SELECT period, round(avg(gmv),2) AS aov,
  round(100.0*avg((delivered_minutes <= promised_minutes)::INT),2) AS on_time_pct,
  round(100.0*sum(refund_amt)/sum(gmv),3) AS refund_rate_pct
FROM orders WHERE since_launch GROUP BY 1 ORDER BY 1;
-- Q6 contribution margin per order
SELECT period,
  round((sum(variable_margin) - CASE WHEN period='night' THEN (SELECT sum(cost) FROM night_cost) ELSE 0 END)/count(*),2) AS cm_per_order
FROM order_margin WHERE since_launch GROUP BY period ORDER BY period;
-- Q7 most negative city per night order
SELECT city, cm_per_order FROM margin_city WHERE period='night' ORDER BY cm_per_order;
-- Q8 night repeat rate %
SELECT round(100.0*avg((n>=2)::INT),2) FROM
 (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1);
-- Q10 duplicate rows removed
SELECT (SELECT count(*) FROM raw) - (SELECT count(*) FROM dedup);
-- Q11 raw UTC rows
SELECT count(*) FROM raw WHERE created_at LIKE '%Z';
-- Q12 night orders per assigned user, and lift
WITH e AS (SELECT * FROM read_csv('data/experiment_assignment.csv')),
c AS (SELECT customer_id, count(*) n FROM orders WHERE since_launch AND period='night' GROUP BY 1),
g AS (SELECT experiment_group, count(*) users, sum(coalesce(n,0))::DOUBLE/count(*) per_user
      FROM e LEFT JOIN c USING (customer_id) GROUP BY 1)
SELECT *, round(100*(per_user/(SELECT per_user FROM g WHERE experiment_group='control')-1),2) AS lift_pct FROM g;
