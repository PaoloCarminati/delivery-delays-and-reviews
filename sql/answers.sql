-- Answers to the project questions, calculated from the star schema.

CREATE OR REPLACE TABLE score_by_delay AS
SELECT
    delay_id,
    delay_group,
    count(*)                                           AS deliveries,
    count(review_score)                                AS reviews,
    round(avg(review_score), 2)                        AS average_score,
    round(100 * avg((review_score <= 2)::INT), 1)      AS low_score_pct
FROM fact_deliveries JOIN dim_delay USING (delay_id)
GROUP BY ALL;

-- Was the customer still waiting for the parcel when the review was requested?
-- Orders with a similar delay are compared, otherwise longer delays would distort the result.
CREATE OR REPLACE TABLE score_by_review_moment AS
SELECT
    delay_id,
    delay_group,
    CASE WHEN reviewed_before_delivery THEN 'Still waiting'
         ELSE 'Parcel received' END                    AS customer_situation,
    count(*)                                           AS reviews,
    round(avg(review_score), 2)                        AS average_score,
    round(100 * avg((review_score <= 2)::INT), 1)      AS low_score_pct
FROM fact_deliveries JOIN dim_delay USING (delay_id)
WHERE review_score IS NOT NULL
GROUP BY ALL;

CREATE OR REPLACE TABLE late_by_month AS
SELECT
    year_month,
    count(*)                                   AS deliveries,
    round(100 * avg((days_late > 0)::INT), 1)  AS late_pct,
    round(avg(review_score), 2)                AS average_score
FROM fact_deliveries JOIN dim_date ON purchase_date = date
GROUP BY ALL;

CREATE OR REPLACE TABLE late_by_state AS
SELECT
    customer_state,
    count(*)                                                    AS deliveries,
    count(*) FILTER (WHERE days_late > 0)                       AS late_deliveries,
    round(100 * avg((days_late > 0)::INT), 1)                   AS late_pct,
    round(avg(review_score) FILTER (WHERE days_late <= 0), 2)   AS score_on_time,
    round(avg(review_score) FILTER (WHERE days_late > 0), 2)    AS score_late
FROM fact_deliveries JOIN dim_state USING (customer_state)
GROUP BY ALL;
