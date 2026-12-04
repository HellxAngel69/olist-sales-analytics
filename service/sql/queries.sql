SELECT
    c.customer_state,
    COUNT(f.order_id)                                           AS valid_delivered_orders,
    COUNT(f.order_id) FILTER (WHERE f.is_late_delivery IS TRUE) AS late_orders,
    ROUND(
        (
            100.0 * COUNT(f.order_id) FILTER (WHERE f.is_late_delivery IS TRUE)
            / NULLIF(COUNT(f.order_id), 0)
        )::NUMERIC,
        2
    )                                                           AS late_rate_pct,
    ROUND(AVG(f.purchase_to_delivery_days)::NUMERIC, 2)         AS avg_delivery_days
FROM service.fact_order_service AS f
JOIN service.dim_customer AS c
    ON f.customer_id = c.customer_id
JOIN service.dim_date AS d
    ON f.purchase_date_key = d.date_key
WHERE f.is_valid_delivery_kpi = TRUE
  AND d.is_core_period = TRUE
GROUP BY c.customer_state
ORDER BY valid_delivered_orders DESC;

SELECT
    d.year_month,
    COUNT(f.order_id)                                                   AS valid_delivered_orders,
    ROUND(
        (
            100.0 * COUNT(f.order_id) FILTER (WHERE f.is_late_delivery IS TRUE)
            / NULLIF(COUNT(f.order_id), 0)
        )::NUMERIC,
        2
    )                                                                   AS late_rate_pct,
    ROUND(AVG(f.purchase_to_delivery_days)::NUMERIC, 2)                 AS avg_purchase_to_delivery_days,
    ROUND(
        (PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY f.purchase_to_delivery_days))::NUMERIC,
        2
    )                                                                   AS median_purchase_to_delivery_days,
    COUNT(f.order_id) FILTER (WHERE f.is_valid_carrier_kpi)             AS valid_carrier_orders,
    ROUND(AVG(f.carrier_to_delivery_days)::NUMERIC, 2)                  AS avg_carrier_to_delivery_days
FROM service.fact_order_service AS f
JOIN service.dim_date AS d
    ON f.purchase_date_key = d.date_key
WHERE f.is_valid_delivery_kpi = TRUE
  AND d.is_core_period = TRUE
GROUP BY d.year_month
ORDER BY d.year_month;

SELECT
    CASE
        WHEN f.is_late_delivery IS TRUE THEN 'Late Delivery'
        ELSE 'On-Time Delivery'
    END                                                                 AS delivery_status,
    COUNT(f.order_id)                                                   AS reviewed_delivered_orders,
    ROUND(AVG(f.review_score)::NUMERIC, 2)                              AS avg_review_score,
    COUNT(f.order_id) FILTER (WHERE f.review_score = 5)                 AS five_star_orders,
    ROUND(
        (
            100.0 * COUNT(f.order_id) FILTER (WHERE f.review_score = 5)
            / NULLIF(COUNT(f.order_id), 0)
        )::NUMERIC,
        2
    )                                                                   AS five_star_pct,
    COUNT(f.order_id) FILTER (WHERE f.review_score = 1)                 AS one_star_orders,
    ROUND(
        (
            100.0 * COUNT(f.order_id) FILTER (WHERE f.review_score = 1)
            / NULLIF(COUNT(f.order_id), 0)
        )::NUMERIC,
        2
    )                                                                   AS one_star_pct
FROM service.fact_order_service AS f
WHERE f.is_valid_delivery_kpi = TRUE
  AND f.has_review = TRUE
GROUP BY f.is_late_delivery
ORDER BY f.is_late_delivery;


SELECT
    order_status,
    COUNT(order_id)                                             AS total_orders,
    COUNT(order_id) FILTER (WHERE order_approved_at IS NULL)    AS missing_approved_at,
    COUNT(order_id) FILTER (WHERE order_delivered_carrier_date IS NULL)
                                                                AS missing_carrier_date,
    COUNT(order_id) FILTER (WHERE order_delivered_customer_date IS NULL)
                                                                AS missing_customer_date,
    COUNT(order_id) FILTER (WHERE is_carrier_before_purchase)   AS anomaly_carrier_before_purchase,
    COUNT(order_id) FILTER (WHERE is_delivered_before_carrier)  AS anomaly_delivered_before_carrier,
    COUNT(order_id) FILTER (WHERE NOT has_review)               AS missing_review
FROM service.fact_order_service
GROUP BY order_status
ORDER BY total_orders DESC;