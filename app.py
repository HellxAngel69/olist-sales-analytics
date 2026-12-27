"""Interactive investigation of late Olist deliveries."""

import configparser
import os
from datetime import date

import pandas as pd
import psycopg
import streamlit as st
from psycopg.rows import dict_row

from demo import ROOT, read_settings


def show_orders(db):
    dates = db.execute("""
        SELECT min(full_date) AS first, max(full_date) AS last FROM service.dim_date
    """).fetchone()
    if dates["first"] is None:
        st.info("Load the warehouse with demo.py to see deliveries.")
        return
    states = db.execute("""
        SELECT DISTINCT customer_state FROM service.dim_customer
        WHERE customer_state IS NOT NULL ORDER BY customer_state
    """).fetchall()
    location, period = st.columns([1, 2])
    state = location.selectbox("Customer state", ["All states"] + [r["customer_state"] for r in states])
    clamp = lambda day: min(max(day, dates["first"]), dates["last"])
    span = period.date_input("Purchase dates", (clamp(date(2017, 1, 1)), clamp(date(2018, 8, 31))),
                             min_value=dates["first"], max_value=dates["last"])
    if len(span) != 2:
        st.info("Choose an end date to see orders.")
        return
    cohort = """
        FROM service.fact_order_service f
        JOIN service.dim_customer c USING (customer_id)
        WHERE f.is_valid_delivery_kpi AND f.purchase_date_key BETWEEN %s AND %s
    """
    params = [int(day.strftime("%Y%m%d")) for day in span]
    if state != "All states":
        cohort += " AND c.customer_state = %s"
        params.append(state)
    counts = db.execute("""
        SELECT count(*) AS eligible, count(*) FILTER (WHERE f.is_late_delivery) AS late
    """ + cohort, params).fetchone()
    eligible, late = counts["eligible"], counts["late"]
    a, b, c = st.columns(3)
    a.metric("Eligible deliveries", f"{eligible:,}")
    b.metric("Late deliveries", f"{late:,}")
    c.metric("Late delivery rate", f"{late / eligible:.2%}" if eligible else "—")
    if not late:
        st.info("No late deliveries for this selection.")
        return

    priority = st.toggle("Prioritize five orders")
    key = f"orders-{state}-{span[0]}-{span[1]}-{priority}"
    if priority:
        delay_col, score_col, rank_col = st.columns(3)
        days = delay_col.number_input("Minimum days late", min_value=1, value=7, step=1)
        score = score_col.selectbox("Maximum review score", [1, 2, 3, 4, 5], index=1)
        rank = rank_col.selectbox("Rank first by", ["Merchandise value", "Days late"])
        key += f"-{days}-{score}-{rank}"
    query = """
        SELECT f.order_id, c.customer_state AS state,
               f.order_estimated_delivery_date::date AS promised,
               f.order_delivered_customer_date::date AS delivered,
               f.order_delivered_customer_date::date - f.order_estimated_delivery_date::date AS days_late,
               f.review_score
    """ + cohort + " AND f.is_late_delivery"
    if priority:
        sort = ("s.merchandise_brl DESC NULLS LAST, q.days_late DESC" if rank == "Merchandise value"
                else "q.days_late DESC, s.merchandise_brl DESC NULLS LAST")
        query = f"""
            SELECT q.*, s.merchandise_brl, count(*) OVER () AS matching
            FROM ({query}) q LEFT JOIN sales.v_dashboard_orders s USING (order_id)
            WHERE q.days_late >= %s AND q.review_score <= %s
            ORDER BY {sort}, q.order_id LIMIT 5
        """
        params.extend([days, score])
    else:
        query += " ORDER BY days_late DESC, f.order_id"
    orders = db.execute(query, params).fetchall()
    if priority:
        total = orders[0]["matching"] if orders else 0
        st.subheader(f"Priority list: {len(orders)} of {total:,} matching orders")
        st.caption("Only reviewed orders qualify. Merchandise excludes freight. Select a row to investigate.")
        if not orders:
            st.info("Try fewer days late, a higher review cutoff, or a wider purchase period.")
            return
    else:
        st.subheader("Late orders")
        st.caption("Select a row to inspect its payment and items. Orders are sorted by days late.")
    selection = st.dataframe(
        pd.DataFrame(orders).drop(columns=["matching"], errors="ignore"), hide_index=True, height=300,
        column_config={"order_id": "Order ID", "state": "State", "promised": "Promised",
                       "delivered": "Delivered", "days_late": "Days late", "review_score": "Review / 5",
                       "merchandise_brl": st.column_config.NumberColumn("Merchandise (BRL)", format="%.2f")},
        key=key, on_select="rerun", selection_mode="single-row",
    )
    selected = selection.selection.rows
    order = orders[selected[0]] if selected and selected[0] < len(orders) else orders[0]
    order_id = order["order_id"]
    st.subheader("Order details")
    st.code(order_id, language=None)
    score = order["review_score"]
    review = f"{score}/5" if score is not None else "No review"
    st.write(f"Promised **{order['promised']}** · Delivered **{order['delivered']}** · "
             f"**{order['days_late']} days late** · {review}")
    buyer = db.execute("""
        SELECT c.customer_unique_id, c.customer_city, c.customer_state, c.customer_zip_code_prefix,
               count(*) AS total_orders,
               count(*) FILTER (WHERE history.is_valid_delivery_kpi AND history.is_late_delivery) AS late_orders
        FROM service.fact_order_service selected
        JOIN service.dim_customer c ON c.customer_id = selected.customer_id
        JOIN service.dim_customer other ON other.customer_unique_id = c.customer_unique_id
        JOIN service.fact_order_service history ON history.customer_id = other.customer_id
        WHERE selected.order_id = %s
        GROUP BY c.customer_id
    """, (order_id,)).fetchone()
    with st.container(border=True):
        st.subheader("Buyer profile")
        st.text(f"Anonymous buyer ID: {buyer['customer_unique_id']}")
        city = buyer["customer_city"] or "—"
        state_name = buyer["customer_state"] or "—"
        prefix = buyer["customer_zip_code_prefix"] or "—"
        st.write(f"Location on this order: {city}, {state_name} · Postal code prefix: {prefix}")
        st.caption("Buyer history covers all dates and states in the warehouse, including this order.")
        left, right = st.columns(2)
        left.metric("Orders placed", buyer["total_orders"])
        right.metric("Late deliveries for this buyer", buyer["late_orders"])
    totals = db.execute("""
        SELECT merchandise_brl, freight_brl, payment_brl FROM sales.v_dashboard_orders WHERE order_id = %s
    """, (order_id,)).fetchone()
    if totals:
        for col, label, field in zip(st.columns(3), ("Merchandise", "Freight", "Recorded payment"),
                                      ("merchandise_brl", "freight_brl", "payment_brl")):
            value = totals[field]
            col.metric(label, f"R$ {value:,.2f}" if value is not None else "—")
    items = db.execute("""
        SELECT i.order_item_id AS "Item", p.product_id AS "Product ID", p.category_name AS "Category",
               s.seller_state AS "Seller state", i.price AS "Price (BRL)", i.freight_value AS "Freight (BRL)"
        FROM catalog.fact_order_items i
        LEFT JOIN catalog.dim_product p USING (product_key)
        LEFT JOIN catalog.dim_seller s USING (seller_key)
        WHERE i.order_id = %s ORDER BY i.order_item_id
    """, (order_id,)).fetchall()
    if items:
        st.dataframe(pd.DataFrame(items), hide_index=True)
    else:
        st.info("No catalog items recorded for this order.")


def main():
    st.set_page_config(page_title="Olist | Delivery investigation", layout="wide")
    st.title("Delivery investigation")
    st.caption("Olist marketplace · Explore late deliveries by purchase date and customer state.")
    config = ROOT / "config.ini"
    try:
        settings = read_settings(config if config.exists() else ROOT / "config.example.ini")
    except (configparser.Error, OSError, ValueError):
        st.error("Check the [postgresql] section in config.ini against config.example.ini, then reload.")
        return
    settings["user"] = os.getenv("OLIST_APP_USER", settings["user"])
    password = os.getenv("PGPASSWORD")
    if not password:
        password = st.sidebar.text_input(f"PostgreSQL password for {settings['user']}", type="password")
        if not password:
            st.info("Enter your database password in the sidebar to open the warehouse.")
            return
    try:
        with psycopg.connect(**settings, password=password, connect_timeout=5, row_factory=dict_row) as db:
            db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            show_orders(db)
    except psycopg.OperationalError:
        st.error("Could not connect to PostgreSQL. Check the server, config.ini and database credentials.")
    except (psycopg.errors.UndefinedTable, psycopg.errors.InsufficientPrivilege):
        st.error("The warehouse tables are unavailable. Run demo.py and check the account's read permissions.")


if __name__ == "__main__":
    main()
