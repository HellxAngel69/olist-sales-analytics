-- 1. Top product categories by delivered item value (BRL)
SELECT p.category_name,
       COUNT(*) AS item_rows,
       COUNT(DISTINCT f.order_id) AS distinct_orders,
       SUM(f.price) AS item_value_brl,
       SUM(f.freight_value) AS freight_brl
FROM catalog.fact_order_items f
JOIN catalog.dim_product p USING (product_key)
JOIN catalog.dim_date d USING (date_key)
WHERE f.order_status = 'delivered'
  AND d.year_month BETWEEN '2017-01' AND '2018-08'
GROUP BY p.category_name
ORDER BY item_value_brl DESC
LIMIT 10;

-- 2. Top sellers by delivered item value
SELECT s.seller_id, s.seller_city, s.seller_state,
       COUNT(*) AS item_rows,
       COUNT(DISTINCT f.order_id) AS distinct_orders,
       SUM(f.price) AS item_value_brl,
       SUM(f.freight_value) AS freight_brl
FROM catalog.fact_order_items f
JOIN catalog.dim_seller s USING (seller_key)
JOIN catalog.dim_date d USING (date_key)
WHERE f.order_status = 'delivered'
  AND d.year_month BETWEEN '2017-01' AND '2018-08'
GROUP BY s.seller_id, s.seller_city, s.seller_state
ORDER BY item_value_brl DESC
LIMIT 10;

-- 3. Monthly delivered item value, order count and item rows
SELECT d.year_month,
       SUM(f.price) AS item_value_brl,
       COUNT(*) AS item_rows,
       COUNT(DISTINCT f.order_id) AS distinct_orders,
       SUM(f.freight_value) AS freight_brl
FROM catalog.fact_order_items f
JOIN catalog.dim_date d USING (date_key)
WHERE f.order_status = 'delivered'
  AND d.year_month BETWEEN '2017-01' AND '2018-08'
GROUP BY d.year_month
ORDER BY d.year_month;

-- 4. Freight as a share of item value plus freight (not a platform fee)
SELECT
    SUM(f.freight_value) AS freight_brl,
    SUM(f.price) AS item_value_brl,
    SUM(f.freight_value) / NULLIF(SUM(f.price) + SUM(f.freight_value), 0) AS freight_share_of_item_plus_freight
FROM catalog.fact_order_items f
JOIN catalog.dim_date d USING (date_key)
WHERE f.order_status = 'delivered'
  AND d.year_month BETWEEN '2017-01' AND '2018-08';

-- Helpful validation: fact grain and totals
SELECT COUNT(*) AS fact_rows,
       COUNT(DISTINCT order_id) AS distinct_orders,
       SUM(price) AS item_value_brl,
       SUM(freight_value) AS freight_brl
FROM catalog.fact_order_items;
