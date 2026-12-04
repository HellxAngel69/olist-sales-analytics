CREATE SCHEMA IF NOT EXISTS service;


CREATE TABLE IF NOT EXISTS service.dim_date (
    date_key        INTEGER PRIMARY KEY,
    full_date       DATE NOT NULL,
    year            SMALLINT NOT NULL,
    quarter         SMALLINT NOT NULL,
    month           SMALLINT NOT NULL,
    year_month      CHAR(7) NOT NULL,
    day_of_week     SMALLINT NOT NULL,
    is_core_period  BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS service.dim_customer (
    customer_id              TEXT PRIMARY KEY,
    customer_unique_id       TEXT NOT NULL,
    customer_zip_code_prefix TEXT,
    customer_city            TEXT,
    customer_state           CHAR(2)
);

CREATE TABLE IF NOT EXISTS service.fact_order_service (
    order_id                        TEXT PRIMARY KEY,
    purchase_date_key               INTEGER NOT NULL REFERENCES service.dim_date(date_key),
    customer_id                     TEXT NOT NULL REFERENCES service.dim_customer(customer_id),
    order_status                    TEXT NOT NULL,
    order_purchase_timestamp        TIMESTAMP NOT NULL,
    order_approved_at               TIMESTAMP,
    order_delivered_carrier_date    TIMESTAMP,
    order_delivered_customer_date   TIMESTAMP,
    order_estimated_delivery_date   TIMESTAMP,
    review_id                       TEXT,
    review_score                    SMALLINT,
    review_creation_date            TIMESTAMP,
    review_answer_timestamp         TIMESTAMP,
    source_review_count             INTEGER NOT NULL DEFAULT 0,
    has_review                      BOOLEAN NOT NULL,
    is_missing_delivered_date       BOOLEAN NOT NULL,
    is_delivered_before_purchase    BOOLEAN NOT NULL,
    is_delivered_before_carrier     BOOLEAN NOT NULL,
    is_carrier_before_purchase      BOOLEAN NOT NULL,
    is_valid_delivery_kpi           BOOLEAN NOT NULL,
    is_late_delivery                BOOLEAN,
    purchase_to_delivery_days       NUMERIC(10, 4),
    is_valid_carrier_kpi            BOOLEAN NOT NULL,
    carrier_to_delivery_days        NUMERIC(10, 4)
);

CREATE INDEX IF NOT EXISTS idx_fact_service_date ON service.fact_order_service (purchase_date_key);
CREATE INDEX IF NOT EXISTS idx_fact_service_customer ON service.fact_order_service (customer_id);
CREATE INDEX IF NOT EXISTS idx_fact_service_status ON service.fact_order_service (order_status);
