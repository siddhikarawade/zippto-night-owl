# Zippto Night Owl: are late-night orders making or losing money?

Live dashboard: https://zippto-night-owl-s9qhjvvslbstgnyhwf43vu.streamlit.app/ 
Code: https://github.com/siddhikarawade/zippto-night-owl.git

## 1. CFO memo

**Decision:** Do not run nights in their current form. End free night delivery, pause nights in Hyderabad and Gurugram, and keep Bengaluru and Mumbai on an 8-week review.

**Evidence**
1. Night orders lose ₹21.52 each (day orders earn ₹97.17), about ₹6.3 lakh over 8 weeks. Before store cost a night order earns about ₹48.71; 16 night stores cost ₹36,800 a night. Break-even needs about 755 orders a night at this margin, against about 524 now.
2. Hyderabad (-₹52.14 per order) and Gurugram (-₹50.65) cause about 84% of the loss. Bengaluru (-₹1.77) is close to break-even.
3. Free delivery added night orders, but the lift fell from 37% in week 1 to about 0% in week 8. It lowered margin per assigned user.

**Risks**
- Pausing nights may also cost some day orders or loyalty. 85.72% of night customers ordered at night again, so there is demand.
- Eight weeks is too short to rule out a slow-building habit.
- Ending free delivery alone is not enough: at the control group's volume and margin, nights would still lose about ₹13 per order.
- The city actions are based on observed margins and were not tested by the experiment.

**Review after 8 weeks:** keep a city only if its night margin per order is zero or better.

## 2. Data quality

| Issue | Rows affected | Fix |
|---|---|---|
| `legacy_pos` timestamps in UTC | 102,224 | Added 5:30 to get IST, before removing duplicates |
| City spellings (13 variants) | 102,359 | Mapped to 4 cities |
| Duplicate rows (same order id and status) | 3,702 | Kept one copy |
| Test orders | 900 | Removed |
| Refunds as negative rows | 10,005 | Attached to the original order |
| Cancelled orders | 8,661 | Excluded |

| Stage | Rows before | Rows after |
|---|---|---|
| Time and city fixes | 340,249 | 340,249 |
| Remove duplicates | 340,249 | 336,547 |
| Remove test orders | 336,547 | 335,647 |
| Separate refund rows | 335,647 | 325,642 |
| Exclude cancelled | 325,642 | 316,981 |

City names: 13 spellings before, 4 after. Raw data has 18,921 blank delivery times, none on delivered orders.

Rows before cleaning: **340,249**. Delivered orders after cleaning: **316,981**. No delivered order has a blank delivery time.

## 3. Unit economics (since launch)

Margin = 22% × (GMV − discount) + delivery fee − rider − ₹7 packaging − night store cost. Store cost covers every night-enabled store on all 56 nights. Refunds are not in the cost sheet formula; deducting 22% of them gives ₹94.88 day and -₹24.36 night.

| Per order, since launch (₹) | Night | Day |
|---|---|---|
| GMV | 475.08 | 575.30 |
| Less discount | 10.84 | 11.73 |
| 22% margin on the remainder | 102.13 | 123.99 |
| Plus delivery fee | 11.58 | 15.00 |
| Net revenue | 113.71 | 138.99 |
| Less rider | 58.00 | 34.81 |
| Less packaging | 7.00 | 7.00 |
| Less night store cost | 70.23 | 0.00 |
| **Contribution margin** | **-21.52** | **97.17** |

Contribution margin per order (₹):

| City | 00-04 | 04-10 | 10-16 | 16-20 | 20-24 |
|---|---|---|---|---|---|
| Bengaluru | -1.77 | 98.01 | 98.86 | 96.97 | 94.44 |
| Gurugram | -50.65 | 97.75 | 98.79 | 98.29 | 95.43 |
| Hyderabad | -52.14 | 97.38 | 97.53 | 97.89 | 95.72 |
| Mumbai | -9.41 | 97.36 | 98.29 | 97.32 | 95.52 |

**Night orders are not margin-positive** once store cost is included.

## 4. The 12 questions

The queries use the `orders` and `store_cost` views defined at the top of `queries.sql`.

| # | Answer | Query |
|---|---|---|
| 1 | 316,981 | `SELECT count(*) AS delivered_orders FROM orders` |
| 2 | Bengaluru ₹32,123,772; Mumbai ₹29,164,027; Gurugram ₹17,017,373; Hyderabad ₹16,815,853 | `SELECT city, round(sum(gmv - refund), 2) AS net_gmv FROM orders WHERE since_launch GROUP BY city ORDER BY net_gmv DESC` |
| 3 | 16.89% | `SELECT round(100.0 * avg((period = 'night')::INT), 2) AS night_share_pct FROM orders WHERE since_launch` |
| 4 | Night ₹475.08; day ₹575.30 | `SELECT period, round(avg(gmv), 2) AS aov FROM orders WHERE since_launch GROUP BY period` |
| 5 | Night 80.31%; day 66.58% | `SELECT period, round(100.0 * avg((delivered_minutes <= promised_minutes)::INT), 2) AS on_time_pct FROM orders WHERE since_launch GROUP BY period` |
| 6 | Night -₹21.52; day ₹97.17 | `SELECT period, round((sum(net_revenue - rider_cost - packaging) - CASE WHEN period = 'night' THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END) / count(*), 2) AS cm_per_order, round((sum(net_revenue - rider_cost - packaging - 0.22 * refund) - CASE WHEN period = 'night' THEN (SELECT sum(cost) FROM store_cost) ELSE 0 END) / count(*), 2) AS cm_if_refunds_deducted FROM orders WHERE since_launch GROUP BY period` |
| 7 | Hyderabad (-₹52.14) | `SELECT o.city, round((sum(net_revenue - rider_cost - packaging) - any_value(s.cost)) / count(*), 2) AS night_cm_per_order FROM orders o JOIN store_cost s ON s.city = o.city WHERE since_launch AND period = 'night' GROUP BY o.city ORDER BY night_cm_per_order` |
| 8 | 85.72% | `SELECT round(100.0 * avg((n >= 2)::INT), 2) AS night_repeat_pct FROM (SELECT customer_id, count(*) AS n FROM orders WHERE since_launch AND period = 'night' GROUP BY customer_id)` |
| 9 | Night 2.72%; day 1.81% | `SELECT period, round(100.0 * sum(refund) / sum(gmv), 2) AS refund_pct FROM orders WHERE since_launch GROUP BY period` |
| 10 | 3,702 | `SELECT rows FROM read_csv_auto('data/cleaning_log.csv') WHERE step = 'duplicate rows removed'` |
| 11 | 102,224 | `SELECT rows FROM read_csv_auto('data/cleaning_log.csv') WHERE step = 'UTC rows converted to IST'` |
| 12 | Free 0.7467; control 0.6501; lift 14.85% | `WITH g AS ( SELECT e.experiment_group, count(o.order_id) * 1.0 / count(DISTINCT e.customer_id) AS per_user FROM read_csv_auto('data/experiment_assignment.csv') e LEFT JOIN orders o ON o.customer_id = e.customer_id AND o.since_launch AND o.period = 'night' GROUP BY e.experiment_group) SELECT round(f.per_user, 4) AS free_delivery, round(c.per_user, 4) AS control, round(100 * (f.per_user / c.per_user - 1), 2) AS lift_pct FROM g f, g c WHERE f.experiment_group = 'free_delivery' AND c.experiment_group = 'control'` |


## 5. Experiment: free night delivery (₹0) vs control (₹25)

**Randomisation:** 21,098 free vs 20,902 control (p = 0.34). City mix p = 0.49. Pre-launch orders p = 0.83, pre-launch GMV p = 0.53.

| Per assigned user unless noted | Free | Control | Difference (95% CI) | p |
|---|---|---|---|---|
| Night conversion | 21.53% | 21.18% | +0.35 pts (-0.43 to 1.14) | 0.38 |
| Night orders | 0.747 | 0.650 | +0.097 (0.067 to 0.126) | <0.001 |
| Night AOV (per converted user) | ₹473.89 | ₹474.34 | -₹0.45 (-6.45 to 5.56) | 0.88 |
| Night margin before store cost | ₹27.82 | ₹40.30 | -₹12.48 (-14.16 to -10.80) | <0.001 |
| All orders, day and night | 4.20 | 4.07 | +0.129 (0.064 to 0.195) | <0.001 |
| All margin before store cost | ₹364.37 | ₹371.84 | -₹7.47 (-13.77 to -1.16) | 0.020 |

**Novelty:** weekly lift in night orders was 36.6, 27.2, 12.0, 14.4, 10.2, 12.5, 7.5 and 0.0%. The group gap shrank significantly from weeks 1-4 to weeks 5-8 (change -0.048 orders per user, CI -0.064 to -0.032, p < 0.001).

**Could this be wrong?** The 14.85% average overstates where the effect ended. Several metrics were tested without correction, so the all-margin result (p = 0.020) is the weakest.

## 6. Where AI helped and where it was wrong

- **Helped:** I used Claude to draft the cleaning script, SQL, experiment code, dashboard and this report.
- **How I checked:** I ran each script myself. The cleaning step checks that duplicate copies agree on time, amount, city and customer. Filtering the dashboard to night since week 9 gives the same margin (-₹21.52) and repeat rate (85.72%) as the SQL.
- **Where it was wrong:** early on, Claude said blank delivery times would affect on-time %. Cleaning showed no delivered order has a blank delivery time.
