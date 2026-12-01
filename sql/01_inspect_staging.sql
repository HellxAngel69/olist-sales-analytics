-- In pgAdmin, open Query Tool for the olist_dw database.
-- These queries inspect source tables, not the future data warehouse.

-- 1. Confirm the four row counts.
SELECT 'orders' AS table_name, COUNT(*) AS row_count FROM sales.stg_orders
UNION ALL
SELECT 'customers', COUNT(*) FROM sales.stg_customers
UNION ALL
SELECT 'order_items', COUNT(*) FROM sales.stg_order_items
UNION ALL
SELECT 'order_payments', COUNT(*) FROM sales.stg_order_payments;

-- 2. Understand the order populations before defining sales KPIs.
SELECT order_status, COUNT(*) AS orders
FROM sales.stg_orders
GROUP BY order_status
ORDER BY orders DESC;

-- 3. Order-linked customer IDs differ from actual buyer IDs.
SELECT COUNT(DISTINCT customer_id) AS source_customer_ids,
       COUNT(DISTINCT customer_unique_id) AS actual_buyer_ids
FROM sales.stg_customers;

-- 4. Missing child records are retained, not silently dropped by a JOIN.
SELECT COUNT(*) AS orders_without_items
FROM sales.stg_orders AS o
WHERE NOT EXISTS (
    SELECT 1 FROM sales.stg_order_items AS i WHERE i.order_id = o.order_id
);

SELECT COUNT(*) AS orders_without_payments
FROM sales.stg_orders AS o
WHERE NOT EXISTS (
    SELECT 1 FROM sales.stg_order_payments AS p WHERE p.order_id = o.order_id
);
