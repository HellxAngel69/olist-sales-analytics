-- 1. Delivered merchandise by purchase month. Core trend Jan 2017-Aug 2018.
SELECT purchase_month, COUNT(*) AS delivered_orders,
       ROUND(SUM(merchandise_brl), 2) AS merchandise_brl
FROM sales.v_dashboard_orders
WHERE order_status = 'delivered' AND missing_items = 0
  AND purchase_month BETWEEN '2017-01' AND '2018-08'
GROUP BY purchase_month ORDER BY purchase_month;

-- 2. Average delivered merchandise value per delivered order with items.
SELECT COUNT(*) AS delivered_orders,
       ROUND(SUM(merchandise_brl), 2) AS merchandise_brl,
       ROUND(AVG(merchandise_brl), 2) AS aov_brl
FROM sales.v_dashboard_orders
WHERE order_status = 'delivered' AND missing_items = 0;

-- 3. Repeat customers: distinct buyers with at least two delivered orders.
WITH buyers AS (
    SELECT customer_unique_id, COUNT(*) AS orders
    FROM sales.v_dashboard_orders
    WHERE order_status = 'delivered' AND missing_items = 0
    GROUP BY customer_unique_id
)
SELECT COUNT(*) AS buyers,
       COUNT(*) FILTER (WHERE orders >= 2) AS repeat_buyers,
       ROUND(100.0 * COUNT(*) FILTER (WHERE orders >= 2) / NULLIF(COUNT(*), 0), 2) AS repeat_rate_pct
FROM buyers;

-- 4. Reconcile each order's payments against merchandise plus freight.
SELECT COUNT(*) FILTER (WHERE payment_difference_brl IS NOT NULL) AS comparable_orders,
       SUM(payment_mismatch) AS mismatches_over_one_cent,
       SUM(missing_items) AS orders_without_items,
       SUM(missing_payment) AS orders_without_payment,
       MAX(ABS(payment_difference_brl)) AS largest_difference_brl
FROM sales.v_dashboard_orders;

-- 5. Delivered merchandise by customer state (optional regional comparison).
SELECT state, COUNT(*) AS delivered_orders,
       ROUND(SUM(merchandise_brl), 2) AS merchandise_brl
FROM sales.v_dashboard_orders
WHERE order_status = 'delivered' AND missing_items = 0
GROUP BY state ORDER BY merchandise_brl DESC;
