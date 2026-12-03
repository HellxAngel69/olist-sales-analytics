-- Member 1 only. One order per fact row; all amounts are integer BRL cents.
CREATE TABLE IF NOT EXISTS sales.dim_date (
    date_key date PRIMARY KEY,
    year integer NOT NULL,
    month integer NOT NULL,
    month_label text NOT NULL
);
CREATE TABLE IF NOT EXISTS sales.dim_customer (
    customer_id text PRIMARY KEY,
    customer_unique_id text NOT NULL,
    zip_prefix text NOT NULL,
    city text NOT NULL,
    state text NOT NULL
);
CREATE TABLE IF NOT EXISTS sales.fact_orders (
    order_id text PRIMARY KEY,
    date_key date NOT NULL REFERENCES sales.dim_date(date_key),
    customer_id text NOT NULL REFERENCES sales.dim_customer(customer_id),
    order_status text NOT NULL,
    item_count integer NOT NULL CHECK (item_count >= 0),
    payment_count integer NOT NULL CHECK (payment_count >= 0),
    merchandise_cents bigint,
    freight_cents bigint,
    payment_cents bigint,
    missing_items boolean NOT NULL,
    missing_payment boolean NOT NULL,
    payment_difference_cents bigint
);

-- Preserve the schema and its views on reruns. Clear child rows first.
DELETE FROM sales.fact_orders;
DELETE FROM sales.dim_customer;
DELETE FROM sales.dim_date;

INSERT INTO sales.dim_date
SELECT d::date, EXTRACT(YEAR FROM d)::integer, EXTRACT(MONTH FROM d)::integer,
       TO_CHAR(d, 'YYYY-MM')
FROM generate_series(
    (SELECT MIN(order_purchase_timestamp::timestamp)::date FROM sales.stg_orders),
    (SELECT MAX(order_purchase_timestamp::timestamp)::date FROM sales.stg_orders),
    interval '1 day'
) AS dates(d);

INSERT INTO sales.dim_customer
SELECT customer_id, customer_unique_id, customer_zip_code_prefix,
       customer_city, customer_state
FROM sales.stg_customers;

-- Aggregate each many-side separately. A direct item-payment JOIN multiplies money.
WITH item_totals AS (
    SELECT order_id, COUNT(*)::integer AS item_count,
           SUM((price::numeric * 100)::bigint) AS merchandise_cents,
           SUM((freight_value::numeric * 100)::bigint) AS freight_cents
    FROM sales.stg_order_items GROUP BY order_id
), payment_totals AS (
    SELECT order_id, COUNT(*)::integer AS payment_count,
           SUM((payment_value::numeric * 100)::bigint) AS payment_cents
    FROM sales.stg_order_payments GROUP BY order_id
)
INSERT INTO sales.fact_orders
SELECT o.order_id, o.order_purchase_timestamp::timestamp::date,
       o.customer_id, o.order_status,
       COALESCE(i.item_count, 0), COALESCE(p.payment_count, 0),
       i.merchandise_cents, i.freight_cents, p.payment_cents,
       i.order_id IS NULL, p.order_id IS NULL,
       p.payment_cents - i.merchandise_cents - i.freight_cents
FROM sales.stg_orders AS o
LEFT JOIN item_totals AS i ON o.order_id = i.order_id
LEFT JOIN payment_totals AS p ON o.order_id = p.order_id;

CREATE INDEX IF NOT EXISTS idx_fact_orders_date ON sales.fact_orders(date_key);
CREATE INDEX IF NOT EXISTS idx_fact_orders_customer ON sales.fact_orders(customer_id);

-- Power BI import view: exactly one row per order, with human-readable BRL amounts.
CREATE OR REPLACE VIEW sales.v_dashboard_orders AS
SELECT f.order_id, f.date_key AS purchase_date, d.month_label AS purchase_month,
       c.customer_unique_id, c.state, f.order_status,
       f.item_count, f.payment_count,
       f.merchandise_cents / 100.0 AS merchandise_brl,
       f.freight_cents / 100.0 AS freight_brl,
       f.payment_cents / 100.0 AS payment_brl,
       f.payment_difference_cents / 100.0 AS payment_difference_brl,
       f.missing_items::integer AS missing_items,
       f.missing_payment::integer AS missing_payment,
       CASE WHEN ABS(f.payment_difference_cents) > 1 THEN 1 ELSE 0 END AS payment_mismatch
FROM sales.fact_orders f
JOIN sales.dim_date d ON d.date_key = f.date_key
JOIN sales.dim_customer c ON c.customer_id = f.customer_id;
