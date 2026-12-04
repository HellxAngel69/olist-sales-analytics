CREATE SCHEMA IF NOT EXISTS catalog;

CREATE TABLE IF NOT EXISTS catalog.dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year SMALLINT NOT NULL,
    quarter SMALLINT NOT NULL,
    month SMALLINT NOT NULL,
    month_name VARCHAR(12) NOT NULL,
    year_month CHAR(7) NOT NULL,
    day_of_month SMALLINT NOT NULL,
    day_of_week SMALLINT NOT NULL
);

CREATE TABLE IF NOT EXISTS catalog.dim_product (
    product_key BIGSERIAL PRIMARY KEY,
    product_id VARCHAR(32) NOT NULL UNIQUE,
    category_original VARCHAR(100),
    category_name VARCHAR(100) NOT NULL,
    product_name_length INTEGER,
    product_description_length INTEGER,
    product_photos_qty NUMERIC(8,2),
    product_weight_g NUMERIC(12,2),
    product_length_cm NUMERIC(12,2),
    product_height_cm NUMERIC(12,2),
    product_width_cm NUMERIC(12,2)
);

CREATE TABLE IF NOT EXISTS catalog.dim_seller (
    seller_key BIGSERIAL PRIMARY KEY,
    seller_id VARCHAR(32) NOT NULL UNIQUE,
    seller_zip_code_prefix VARCHAR(10),
    seller_city VARCHAR(100),
    seller_state CHAR(2)
);

CREATE TABLE IF NOT EXISTS catalog.fact_order_items (
    order_id VARCHAR(32) NOT NULL,
    order_item_id INTEGER NOT NULL,
    date_key INTEGER REFERENCES catalog.dim_date(date_key),
    product_key BIGINT REFERENCES catalog.dim_product(product_key),
    seller_key BIGINT REFERENCES catalog.dim_seller(seller_key),
    order_status VARCHAR(20),
    shipping_limit_date TIMESTAMP,
    price NUMERIC(12,2) NOT NULL,
    freight_value NUMERIC(12,2) NOT NULL,
    PRIMARY KEY (order_id, order_item_id)
);

CREATE INDEX IF NOT EXISTS ix_catalog_fact_date ON catalog.fact_order_items(date_key);
CREATE INDEX IF NOT EXISTS ix_catalog_fact_product ON catalog.fact_order_items(product_key);
CREATE INDEX IF NOT EXISTS ix_catalog_fact_seller ON catalog.fact_order_items(seller_key);
CREATE INDEX IF NOT EXISTS ix_catalog_fact_status ON catalog.fact_order_items(order_status);
