-- setup: clean delivered orders with flags and per-order costs
CREATE VIEW orders AS
SELECT o.*,
  CASE WHEN hour(o.created_ist) < 4 THEN 'night' ELSE 'day' END AS period,
  CASE WHEN hour(o.created_ist) < 4 THEN '1) 00-04 night'
       WHEN hour(o.created_ist) < 10 THEN '2) 04-10'
       WHEN hour(o.created_ist) < 16 THEN '3) 10-16'
       WHEN hour(o.created_ist) < 20 THEN '4) 16-20'
       ELSE '5) 20-24' END AS hour_band,
  o.created_ist >= TIMESTAMP '2026-09-28' AS since_launch,
  0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
  r.rider_cost_per_order AS rider_cost,
  7.0 AS packaging
FROM read_csv_auto('data/orders_clean.csv') o
JOIN read_csv_auto('data/cost_rider_by_hour.csv') r ON r.hour = hour(o.created_ist);

-- setup: fixed night store cost by city, every enabled store for every night since launch
CREATE VIEW store_cost AS
SELECT city, count(*) * 2300.0 *
  (SELECT date_diff('day', DATE '2026-09-28', max(CAST(created_ist AS DATE))) + 1 FROM orders) AS cost
FROM read_csv_auto('data/stores.csv')
WHERE night_enabled
GROUP BY city;

-- Q1 delivered orders
SELECT count(*) AS delivered_orders FROM orders;

-- Q2 net GMV by city since launch
SELECT city, round(sum(gmv - refund), 2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC;

-- Q3 night share of orders since launch
SELECT round(100.0 * avg((period = 'night')::INT), 2) AS night_share_pct FROM orders WHERE since_launch;

-- Q4 AOV since launch
SELECT period, round(avg(gmv), 2) AS aov FROM orders WHERE since_launch GROUP BY period;

-- Q5 on-time pct since launch
SELECT period, round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct FROM orders WHERE since_launch GROUP BY period;

-- Q6 contribution margin per order since launch
SELECT period,
  round((sum(net_revenue - rider_cost - packaging)
    - CASE WHEN period = 'night' THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END) / count(*), 2) AS cm_per_order,
  round((sum(net_revenue - rider_cost - packaging - 0.22 * refund)
    - CASE WHEN period = 'night' THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END) / count(*), 2) AS cm_if_refunds_deducted
FROM orders WHERE since_launch GROUP BY period;

-- Q7 night margin per order by city, worst first
SELECT o.city, round((sum(net_revenue - rider_cost - packaging) - any_value(s.cost)) / count(*), 2) AS night_cm_per_order
FROM orders o JOIN store_cost s ON s.city = o.city
WHERE since_launch AND period = 'night' GROUP BY o.city ORDER BY night_cm_per_order;

-- Q8 night repeat rate
SELECT round(100.0 * avg((n >= 2)::INT), 2) AS night_repeat_pct
FROM (SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND period = 'night' GROUP BY customer_id);

-- Q9 refund rate since launch
SELECT period, round(100.0 * sum(refund) / sum(gmv), 2) AS refund_pct FROM orders WHERE since_launch GROUP BY period;

-- Q10 duplicate rows removed
SELECT rows FROM read_csv_auto('data/cleaning_log.csv') WHERE step = 'duplicate rows removed';

-- Q11 raw rows stamped in UTC
SELECT rows FROM read_csv_auto('data/cleaning_log.csv') WHERE step = 'UTC rows converted to IST';

-- Q12 night orders per assigned user since launch
WITH g AS (
  SELECT e.experiment_group, count(o.order_id) * 1.0 / count(DISTINCT e.customer_id) AS per_user
  FROM read_csv_auto('data/experiment_assignment.csv') e
  LEFT JOIN orders o ON o.customer_id = e.customer_id AND o.since_launch AND o.period = 'night'
  GROUP BY e.experiment_group)
SELECT round(f.per_user, 4) AS free_delivery, round(c.per_user, 4) AS control,
  round(100 * (f.per_user / c.per_user - 1), 2) AS lift_pct
FROM g f, g c WHERE f.experiment_group = 'free_delivery' AND c.experiment_group = 'control';

-- M2 margin by city and hour band since launch
SELECT o.city, hour_band, count(*) AS orders,
  round((sum(net_revenue - rider_cost - packaging)
    - CASE WHEN hour_band = '1) 00-04 night' THEN any_value(s.cost) ELSE 0 END) / count(*), 2) AS cm_per_order
FROM orders o JOIN store_cost s ON s.city = o.city
WHERE since_launch GROUP BY o.city, hour_band ORDER BY o.city, hour_band;