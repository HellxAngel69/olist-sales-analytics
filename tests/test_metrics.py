import os
import unittest
from pathlib import Path
from uuid import uuid4

import pandas as pd
import psycopg

from service.etl.etl_service import transform


class ServiceMetricsTest(unittest.TestCase):
    def test_delivery_uses_the_promised_calendar_date(self):
        orders = pd.DataFrame({
            "order_id": ["same-day", "next-day", "missing"],
            "customer_id": ["buyer"] * 3,
            "order_status": ["delivered"] * 3,
            "order_purchase_timestamp": ["2018-01-01"] * 3,
            "order_approved_at": ["2018-01-01"] * 3,
            "order_delivered_carrier_date": ["2018-01-02"] * 3,
            "order_estimated_delivery_date": ["2018-01-03"] * 3,
            "order_delivered_customer_date": ["2018-01-03 23:59", "2018-01-04 00:00", None],
        })
        customers = pd.DataFrame([{
            "customer_id": "buyer", "customer_unique_id": "person",
            "customer_zip_code_prefix": "01000", "customer_city": "Sao Paulo",
            "customer_state": "SP",
        }])
        reviews = pd.DataFrame(columns=[
            "order_id", "review_id", "review_score", "review_creation_date", "review_answer_timestamp",
        ])
        _, _, fact = transform(orders, customers, reviews)
        fact = fact.set_index("order_id")
        self.assertFalse(fact.loc["same-day", "is_late_delivery"])
        self.assertTrue(fact.loc["next-day", "is_late_delivery"])
        self.assertFalse(fact.loc["missing", "is_valid_delivery_kpi"])
        self.assertTrue(pd.isna(fact.loc["missing", "is_late_delivery"]))


class SalesMetricsTest(unittest.TestCase):
    @unittest.skipUnless(os.getenv("OLIST_TEST_DSN"), "set OLIST_TEST_DSN for the PostgreSQL fixture")
    def test_two_items_and_two_payments_remain_one_order(self):
        warehouse_sql = Path(__file__).resolve().parents[1] / "sql" / "02_build_warehouse.sql"
        schema = "sales_test_" + uuid4().hex
        with psycopg.connect(os.environ["OLIST_TEST_DSN"]) as connection:
            with connection.transaction(force_rollback=True):
                connection.execute(f"CREATE SCHEMA {schema}")
                connection.execute(f"SET LOCAL search_path TO {schema}")
                connection.execute("""
                    CREATE TABLE stg_orders AS SELECT 'o' AS order_id, 'c' AS customer_id,
                        'delivered' AS order_status, '2018-01-01' AS order_purchase_timestamp;
                    CREATE TABLE stg_customers AS SELECT 'c' AS customer_id, 'buyer' AS customer_unique_id,
                        '01000' AS customer_zip_code_prefix, 'Sao Paulo' AS customer_city, 'SP' AS customer_state;
                    CREATE TABLE stg_order_items AS SELECT * FROM
                        (VALUES ('o', 10, 1), ('o', 20, 2)) AS items(order_id, price, freight_value);
                    CREATE TABLE stg_order_payments AS SELECT * FROM
                        (VALUES ('o', 15), ('o', 18)) AS payments(order_id, payment_value);
                """)
                connection.execute(warehouse_sql.read_text(encoding="utf-8").replace("sales.", schema + "."))
                rows = connection.execute("""
                    SELECT item_count, payment_count, merchandise_cents, freight_cents, payment_cents
                    FROM fact_orders
                """).fetchall()
                self.assertEqual(rows, [(2, 2, 3000, 300, 3300)])
