-- Silver layer: clean tables, one topic per table.
-- Empty dates are kept: a cancelled order really has no delivery date.

CREATE OR REPLACE TABLE orders AS
SELECT
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp::DATE      AS purchase_date,
    order_delivered_carrier_date::DATE  AS shipped_date,
    order_delivered_customer_date::DATE AS delivered_date,
    order_estimated_delivery_date::DATE AS promised_date
FROM bronze_orders;

-- Only the state is kept: city and postcode are not needed.
CREATE OR REPLACE TABLE customers AS
SELECT customer_id, upper(customer_state) AS customer_state
FROM bronze_customers;

-- An order can have more than one review: keep the most recent answer.
-- The text of the reviews is not needed, so it is left out.
CREATE OR REPLACE TABLE reviews AS
SELECT
    order_id,
    review_id,
    review_score,
    review_creation_date::DATE AS review_date
FROM bronze_order_reviews
QUALIFY row_number() OVER (
    PARTITION BY order_id
    ORDER BY review_answer_timestamp DESC, review_creation_date DESC, review_id
) = 1;
