"""Run the installed independent ISM modules using one ZIP and one PostgreSQL password."""

import argparse
import configparser
import getpass
import os
import subprocess
import sys
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=ROOT / "data/raw/Olist_Brazilian_Ecommerce_Original.zip")
    parser.add_argument("--config", type=Path, default=ROOT / "config.ini")
    args = parser.parse_args()
    if not args.config.is_file():
        raise FileNotFoundError("Copy config.example.ini to config.ini first.")
    config = configparser.ConfigParser(interpolation=None)
    config.read(args.config, encoding="utf-8-sig")
    settings = dict(config["postgresql"])
    password = os.environ.get("PGPASSWORD")
    if password is None:
        password = getpass.getpass("PostgreSQL password: ")
    env = dict(os.environ, PGPASSWORD=password)
    for script in ("run_pipeline.py", "member_3_service/etl/etl_service.py"):
        print(f"\n=== {script} ===", flush=True)
        subprocess.run([sys.executable, str(ROOT / script), "--data", str(args.data.resolve()),
                        "--config", str(args.config.resolve())], env=env, check=True)

    # Integration audit only; neither module depends on the other's tables.
    with psycopg.connect(**settings, password=password, connect_timeout=5) as connection:
        mismatch, orders = connection.execute("""
            SELECT COUNT(*) FILTER (WHERE s.order_id IS NULL OR t.order_id IS NULL
                OR s.customer_id IS DISTINCT FROM t.customer_id
                OR s.order_status IS DISTINCT FROM t.order_status
                OR s.date_key IS DISTINCT FROM d.full_date),
                COUNT(*)
            FROM sales.fact_orders s
            FULL JOIN service.fact_order_service t ON s.order_id = t.order_id
            LEFT JOIN service.dim_date d ON t.purchase_date_key = d.date_key
        """).fetchone()
        if mismatch or orders != 99441:
            raise ValueError(f"Cross-module order audit failed: {mismatch} mismatches, {orders} orders.")
    print(f"\nAll installed modules passed. TV1 and TV3 reconcile across {orders:,} orders.")
    print("TV1: powerbi/Sales.pbip | TV3: member_3_service/powerbi/Service.pbip")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, psycopg.Error, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Combined pipeline stopped: {error}")
