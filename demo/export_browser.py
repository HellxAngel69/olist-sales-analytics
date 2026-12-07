"""Rebuild Olist.html from the local warehouse using a read-only connection."""

import configparser
import json
import os
from datetime import date
from decimal import Decimal
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent


def encode(value):
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    raise TypeError(type(value).__name__)


def main():
    config = configparser.ConfigParser(interpolation=None)
    config.read([ROOT / "config.example.ini", ROOT / "config.ini"], encoding="utf-8-sig")
    settings = dict(config["postgresql"])
    settings["user"] = os.getenv("OLIST_APP_USER", settings["user"])
    with psycopg.connect(**settings, row_factory=dict_row) as db:
        db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
        daily = db.execute("""
            SELECT d.full_date AS day, c.customer_state AS state, count(*) AS eligible
            FROM service.fact_order_service f JOIN service.dim_customer c USING (customer_id)
            JOIN service.dim_date d ON d.date_key = f.purchase_date_key
            WHERE f.is_valid_delivery_kpi GROUP BY d.full_date, c.customer_state
            ORDER BY d.full_date, c.customer_state
        """).fetchall()
        orders = db.execute("""
            WITH buyers AS (
                SELECT customer_unique_id, count(*) AS purchases,
                       count(*) FILTER (WHERE is_valid_delivery_kpi AND is_late_delivery) AS late
                FROM service.fact_order_service JOIN service.dim_customer USING (customer_id)
                GROUP BY customer_unique_id
            )
            SELECT f.order_id AS id, s.purchase_date AS day, c.customer_state AS state,
                   c.customer_city AS city, c.customer_zip_code_prefix AS zip, c.customer_unique_id AS buyer,
                   b.purchases, b.late, f.order_estimated_delivery_date::date AS promised,
                   f.order_delivered_customer_date::date AS delivered,
                   f.order_delivered_customer_date::date - f.order_estimated_delivery_date::date AS delay,
                   f.review_score AS score, s.merchandise_brl AS merchandise, s.freight_brl AS freight,
                   s.payment_brl AS payment
            FROM service.fact_order_service f JOIN service.dim_customer c USING (customer_id)
            JOIN buyers b USING (customer_unique_id) JOIN sales.v_dashboard_orders s USING (order_id)
            WHERE f.is_valid_delivery_kpi AND f.is_late_delivery ORDER BY delay DESC, f.order_id
        """).fetchall()
        items = db.execute("""
            SELECT i.order_id, i.order_item_id AS item, p.product_id AS product, p.category_name AS category,
                   s.seller_state AS state, i.price, i.freight_value AS freight
            FROM catalog.fact_order_items i JOIN service.fact_order_service f USING (order_id)
            LEFT JOIN catalog.dim_product p USING (product_key) LEFT JOIN catalog.dim_seller s USING (seller_key)
            WHERE f.is_valid_delivery_kpi AND f.is_late_delivery ORDER BY i.order_id, i.order_item_id
        """)
        by_order = {order["id"]: order for order in orders}
        for item in items:
            by_order[item.pop("order_id")].setdefault("items", []).append(item)
    payload = json.dumps({"daily": daily, "orders": orders}, ensure_ascii=False,
                         separators=(",", ":"), default=encode).replace("<", r"\u003c")
    template = (HERE / "browser.template.html").read_text(encoding="utf-8")
    (HERE / "Olist.html").write_text(template.replace("{{WAREHOUSE_DATA}}", payload), encoding="utf-8")


if __name__ == "__main__":
    main()
