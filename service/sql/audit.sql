SELECT
    COUNT(*)                                                AS total_orders,
    COUNT(DISTINCT order_id)                                AS distinct_orders,
    COUNT(*) FILTER (WHERE source_review_count > 1)         AS multi_review_orders,
    COUNT(*) FILTER (WHERE NOT has_review)                  AS missing_review_orders,
    COUNT(*) FILTER (WHERE order_status = 'delivered')      AS delivered_orders,
    COUNT(*) FILTER (WHERE is_missing_delivered_date)       AS delivered_missing_date,
    COUNT(*) FILTER (WHERE is_valid_delivery_kpi)           AS valid_delivery_orders,
    COUNT(*) FILTER (WHERE is_late_delivery IS TRUE)        AS late_orders,
    ROUND(
        (
            100.0 * COUNT(*) FILTER (WHERE is_late_delivery IS TRUE)
            / NULLIF(COUNT(*) FILTER (WHERE is_valid_delivery_kpi), 0)
        )::NUMERIC,
        4
    )                                                       AS late_rate_pct,
    COUNT(*) FILTER (WHERE is_delivered_before_purchase)    AS delivered_before_purchase,
    COUNT(*) FILTER (WHERE is_delivered_before_carrier)     AS delivered_before_carrier,
    COUNT(*) FILTER (WHERE is_carrier_before_purchase)      AS carrier_before_purchase
FROM service.fact_order_service;