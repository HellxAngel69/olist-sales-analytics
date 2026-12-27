"""Prepare the Olist demo locally, then check the three dashboard baselines."""

import argparse
import configparser
import getpass
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import zipfile
from decimal import Decimal
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent
RAW_NAME = "Olist_Brazilian_Ecommerce_Original.zip"
RAW_SHA256 = "967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784"
CATALOG_PACKAGES = (
    "Member2_Catalog_Deliverables_Fixed_v2.zip",
    "Member2_Catalog_Deliverables.zip",
)
REPORTS = ("Dashboards/Sales/01 Sales.pbip", "Dashboards/Catalog/02 Catalog.pbix", "Dashboards/Service/03 Service.pbip")
CATALOG_LIMIT = 100 * 1024 * 1024

CHECKS = (
    (
        "Sales (all dates)",
        """SELECT count(*), round(sum(merchandise_brl), 2), round(avg(merchandise_brl), 2)
           FROM sales.v_dashboard_orders WHERE order_status = 'delivered' AND missing_items = 0""",
        (96478, Decimal("13221498.11"), Decimal("137.04")),
    ),
    (
        "Catalog (Jan 2017–Aug 2018)",
        """SELECT count(*), count(DISTINCT f.order_id),
                  round(sum(f.price), 2), round(sum(f.freight_value), 2),
                  round(100 * sum(f.freight_value) /
                    nullif(sum(f.price + f.freight_value), 0), 2)
           FROM catalog.fact_order_items f JOIN catalog.dim_date d USING (date_key)
           WHERE f.order_status = 'delivered' AND d.year_month BETWEEN '2017-01' AND '2018-08'""",
        (109880, 96211, Decimal("13181027.13"), Decimal("2192092.88"), Decimal("14.26")),
    ),
    (
        "Service (Jan 2017–Aug 2018)",
        """SELECT count(*) FILTER (WHERE f.is_valid_delivery_kpi),
                  round(100.0 * count(*) FILTER (WHERE f.is_late_delivery IS TRUE)
                    / nullif(count(*) FILTER (WHERE f.is_valid_delivery_kpi), 0), 2),
                  round(avg(f.purchase_to_delivery_days) FILTER (WHERE f.is_valid_delivery_kpi), 2),
                  round(avg(f.review_score) FILTER
                    (WHERE f.is_valid_delivery_kpi AND f.has_review AND f.is_late_delivery IS FALSE), 2),
                  round(avg(f.review_score) FILTER
                    (WHERE f.is_valid_delivery_kpi AND f.has_review AND f.is_late_delivery IS TRUE), 2)
           FROM service.fact_order_service f
           JOIN service.dim_date d ON f.purchase_date_key = d.date_key
           WHERE d.is_core_period""",
        (96203, Decimal("6.79"), Decimal("12.54"), Decimal("4.29"), Decimal("2.27")),
    ),
)


def locate(explicit, candidates, message):
    if explicit is not None:
        chosen = explicit.expanduser()
        if not chosen.is_file():
            raise ValueError(f"File not found: {chosen}")
        return chosen.resolve()
    for candidate in candidates:
        if candidate.is_file():
            return candidate.resolve()
    raise ValueError(message)


def check_source(path, expected=RAW_SHA256):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"{path.name} is not the audited Olist ZIP. Use the unchanged group download.")


def validate_pbix(source):
    try:
        with zipfile.ZipFile(source) as report:
            names = set(report.namelist())
            if "DataModel" not in names or not {
                "Report/Layout", "Report/definition/report.json"
            }.intersection(names):
                raise ValueError("Catalog PBIX is missing its report or data model.")
            if report.testzip():
                raise ValueError("Catalog PBIX failed its ZIP integrity check.")
    except zipfile.BadZipFile:
        raise ValueError("Catalog PBIX cannot be read. Use the original group package.") from None


def catalog_inputs(root, downloads, package):
    target = root / REPORTS[1]
    if target.is_file():
        validate_pbix(target)
        return target, None
    direct = downloads / "catalog.pbix"
    if package is None and direct.is_file():
        return target, read_pbix(direct, direct.stat().st_size)
    archive = locate(
        package,
        [base / name for base in (downloads, root) for name in CATALOG_PACKAGES],
        "Catalog not found. Put the Member2 Catalog ZIP in Downloads or use --catalog-zip.",
    )
    with zipfile.ZipFile(archive) as contents:
        candidates = [
            entry for entry in contents.infolist()
            if not entry.is_dir()
            and PurePosixPath(entry.filename.replace(chr(92), "/")).name.casefold() == "catalog.pbix"
        ]
        if len(candidates) != 1:
            raise ValueError(f"{archive.name} must contain exactly one catalog.pbix.")
        with contents.open(candidates[0]) as file:
            return target, read_pbix(file, candidates[0].file_size)


def read_pbix(source, length):
    if not 0 < length <= CATALOG_LIMIT:
        raise ValueError("Catalog PBIX size is outside the supported range.")
    payload = source.read_bytes() if isinstance(source, Path) else source.read(CATALOG_LIMIT + 1)
    if len(payload) != length:
        raise ValueError("Catalog PBIX size did not match the package.")
    validate_pbix(io.BytesIO(payload))
    return payload


def report_pages_complete(report):
    pages = report / "definition" / "pages"
    metadata = json.loads((pages / "pages.json").read_text(encoding="utf-8-sig"))
    order = metadata["pageOrder"]
    if not isinstance(order, list) or not order or len(set(order)) != len(order):
        return False
    for name in order:
        if not isinstance(name, str) or not name or name in {".", ".."} or Path(name).name != name:
            return False
        page = pages / name
        definition = json.loads((page / "page.json").read_text(encoding="utf-8-sig"))
        if definition["name"] != name:
            return False
        visuals = [folder for folder in (page / "visuals").iterdir() if folder.is_dir()]
        if not visuals:
            return False
        for folder in visuals:
            visual = json.loads((folder / "visual.json").read_text(encoding="utf-8-sig"))
            if visual["name"] != folder.name:
                return False
    return True


def project_complete(path):
    """Follow the PBIP to its report, then follow PBIR to the local model."""
    if not path.is_file():
        return False
    try:
        project = json.loads(path.read_text(encoding="utf-8-sig"))
        report_path = project["artifacts"][0]["report"]["path"]
        if not isinstance(report_path, str) or not report_path or Path(report_path).is_absolute():
            return False
        report = (path.parent / report_path).resolve()
        if not report.is_relative_to(path.parent.resolve()):
            return False
        descriptor = json.loads((report / "definition.pbir").read_text(encoding="utf-8-sig"))
        model_path = descriptor["datasetReference"]["byPath"]["path"]
        if not isinstance(model_path, str) or not model_path or Path(model_path).is_absolute():
            return False
        model = (report / model_path).resolve()
        if not model.is_relative_to(path.parent.resolve()):
            return False
        definition = model / "definition"
        legacy = (model / "model.bim").is_file()
        tmdl = (
            (definition / "database.tmdl").is_file()
            and (definition / "model.tmdl").is_file()
            and any((definition / "tables").glob("*.tmdl"))
        )
        return (model / "definition.pbism").is_file() and legacy != tmdl and report_pages_complete(report)
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return False


def install_catalog(path, payload):
    if payload is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("xb") as file:
            file.write(payload)


def read_settings(path):
    parser = configparser.ConfigParser(interpolation=None)
    try:
        parser.read(path, encoding="utf-8-sig")
    except configparser.Error:
        raise ValueError(f"Invalid INI syntax in {path.name}. Compare it with config.example.ini.") from None
    if "postgresql" not in parser:
        raise ValueError(f"{path.name} must include a [postgresql] section.")
    supplied = dict(parser["postgresql"])
    for key in ("host", "dbname", "user"):
        if not supplied.get(key):
            raise ValueError(f"{path.name} is missing PostgreSQL {key}.")
    if any(key in supplied for key in ("password", "connect_timeout")):
        raise ValueError("Do not put password or connect_timeout in config.ini; use the demo defaults.")
    return supplied


def check_baselines(connection):
    for name, query, expected in CHECKS:
        actual = connection.execute(query).fetchone()
        if actual != expected:
            raise ValueError(f"{name}: got {actual}, expected {expected}. Do not refresh yet.")
        print(f"PASS {name}: " + " | ".join(f"{x:,}" for x in actual), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, help="override the original Olist ZIP")
    parser.add_argument("--catalog-zip", type=Path, help="override the Catalog delivery ZIP")
    parser.add_argument("--config", type=Path, help="override the PostgreSQL configuration")
    parser.add_argument("--preflight", action="store_true", help="check files only, without loading")
    args = parser.parse_args()
    if sys.version_info < (3, 10):
        raise ValueError("Use Python 3.10 or newer.")
    if not args.preflight and any(importlib.util.find_spec(p) is None for p in ("psycopg", "numpy", "pandas")):
        raise ValueError("Install dependencies first: python -m pip install -r requirements.txt")
    downloads = Path.home() / "Downloads"
    raw = locate(args.data, [ROOT / "data/raw" / RAW_NAME, downloads / RAW_NAME],
                 f"Put {RAW_NAME} in Downloads or data/raw, or pass --data.")
    check_source(raw)
    config = locate(args.config, [ROOT / "config.ini", ROOT / "config.example.ini"],
                    "PostgreSQL configuration is missing.")
    settings = read_settings(config)
    for report in (REPORTS[0], REPORTS[2]):
        path = ROOT / report
        if not project_complete(path):
            raise ValueError(f"{report} is incomplete. Extract the whole latest GitHub ZIP.")
    target, payload = catalog_inputs(ROOT, downloads, args.catalog_zip)
    print(f"Files OK. Database: {settings['dbname']} at {settings['host']}:{settings.get('port', '5432')}.", flush=True)
    if args.preflight:
        print("No files changed. PostgreSQL and Power BI were not tested.")
        return
    import psycopg

    password = os.environ.get("PGPASSWORD")
    if password is None:
        password = getpass.getpass("PostgreSQL password (typing is hidden): ")
    connect = dict(settings, password=password, connect_timeout=5)
    try:
        with psycopg.connect(**connect):
            pass
    except psycopg.OperationalError as error:
        raise ValueError(
            "Cannot connect to PostgreSQL. Start PostgreSQL, confirm the password, "
            f"and check that database {settings['dbname']} exists. Details: {error}"
        ) from None
    install_catalog(target, payload)
    subprocess.run(
        [sys.executable, str(ROOT / "run_all.py"), "--data", str(raw), "--config", str(config)],
        cwd=ROOT,
        env=dict(os.environ, PGPASSWORD=password),
        check=True,
    )
    with psycopg.connect(**connect) as connection:
        check_baselines(connection)
    print("\nWarehouse ready. Open and Refresh in Power BI Desktop, in this order:")
    for number, report in enumerate(REPORTS, 1):
        print(f"{number}. {ROOT / report}")
    print("SQL checks passed. Power BI Refresh and filters still need checking on this computer.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.CalledProcessError) as error:
        raise SystemExit(f"Demo stopped: {error}") from None
