-- Gold layer: a star schema. One fact table in the centre, three dimensions around it.

CREATE OR REPLACE TABLE dim_delay AS
SELECT * FROM (VALUES
    (1, 'On time',        NULL, 0),
    (2, '1-3 days late',  1,    3),
    (3, '4-7 days late',  4,    7),
    (4, '8+ days late',   8,    NULL)
) AS t(delay_id, delay_group, min_days, max_days);

CREATE OR REPLACE TABLE dim_state AS
SELECT DISTINCT customer_state FROM customers;

CREATE OR REPLACE TABLE dim_date AS
SELECT
    day::DATE               AS date,
    year(day)               AS year,
    month(day)              AS month,
    strftime(day, '%Y-%m')  AS year_month
FROM range(
    (SELECT min(purchase_date) FROM orders)::TIMESTAMP,
    (SELECT max(purchase_date) FROM orders)::TIMESTAMP + INTERVAL 1 DAY,
    INTERVAL 1 DAY
) AS t(day);

-- One row per delivered order.
CREATE OR REPLACE TABLE fact_deliveries AS
WITH delivered AS (
    SELECT *, date_diff('day', promised_date, delivered_date) AS days_late
    FROM orders
    WHERE order_status = 'delivered' AND delivered_date IS NOT NULL
)
SELECT
    d.order_id,
    d.purchase_date,
    c.customer_state,
    CASE WHEN days_late <= 0 THEN 1
         WHEN days_late <= 3 THEN 2
         WHEN days_late <= 7 THEN 3
         ELSE 4 END                    AS delay_id,
    d.days_late,
    r.review_score,
    r.review_date < d.delivered_date   AS reviewed_before_delivery
FROM delivered d
LEFT JOIN customers c USING (customer_id)
LEFT JOIN reviews r USING (order_id);
