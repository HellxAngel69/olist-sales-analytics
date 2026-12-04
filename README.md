# Olist Retail Data Warehouse & BI

Retail analytics using **Python, PostgreSQL and Power BI**. One original Olist ZIP, one PostgreSQL database, independent dimensional modules.

| Member | Schema | Dashboard | Status |
| --- | --- | --- | --- |
| TV1 — Sales & customers | `sales` | [Sales PBIP](powerbi/Sales.pbip) | Backend verified |
| TV3 — Delivery & reviews | `service` | [Service PBIP](member_3_service/powerbi/Service.pbip) | Backend integrated and verified |
| TV2 — Products & sellers | `catalog` | Not integrated yet | Pending separate review |

See [TV3 setup, results and demo](member_3_service/README.md). Each module runs independently.

**Current milestone:** TV1 and TV3 share input and connection settings, with a one-command combined pipeline. Refresh both Power BI reports in Windows before saving local PBIX files.

## TV1 business questions

1. How does delivered merchandise value change over time?
2. What is the average merchandise value per delivered order?
3. Which buyers return to make another purchase?
4. Which payments differ from merchandise plus freight, and by how much?

The module reads four CSVs directly from the original Olist ZIP. It does not
need code, cleaned files or database tables produced by the other group members.

## Quick start on Windows

### 1. Prepare PostgreSQL

Install PostgreSQL with pgAdmin. In pgAdmin, open **Query Tool** for the
`postgres` database and run this statement **once**, outside a transaction:

```sql
CREATE DATABASE olist_dw;
```

Skip this if `olist_dw` already exists. The same statement is provided in
[sql/00_create_database.sql](sql/00_create_database.sql).

### 2. Install Python dependencies

Use Python 3.10 or newer. In a terminal opened inside this repository:

```bash
python -m pip install -r requirements.txt
```

This installs Psycopg for PostgreSQL and pandas/NumPy for the service transformations. PostgreSQL itself must already be running.
If Windows uses the Python launcher, replace `python` with `py` in these commands.

### 3. Add local connection settings

Duplicate `config.example.ini` and rename the copy to **`config.ini`**.
The defaults match a typical local installation:

```ini
[postgresql]
host = localhost
port = 5432
dbname = olist_dw
user = postgres
```

Change the port or user only if your installation uses something different.
Do not add a password to this file. The script asks for it when it runs;
characters are hidden while you type. `config.ini` is ignored by Git.
For automated runs, the driver password may be supplied using `PGPASSWORD`.

### 4. Place the original ZIP

Put the unchanged file here, without extracting it:

`data/raw/Olist_Brazilian_Ecommerce_Original.zip`

Use the ZIP supplied to the group or follow [the source guide](docs/DATA_SOURCE.md).
Source data are not included in Git.

### 5. Run the installed modules

From the repository root, run both TV1 and TV3 with one password prompt:

```bash
python run_all.py
```

To run Member 1 alone, use `python run_pipeline.py`. To run Member 3 alone, use
`python member_3_service/etl/etl_service.py`. The combined command checks that both
order-grain fact tables reconcile by order ID, customer, purchase date and status.
The modular loaders do not depend on one another.

You can also use a data ZIP elsewhere:

```bash
python run_all.py --data "C:/your-folder/Olist_Brazilian_Ecommerce_Original.zip"
```

Both the default ZIP path and `config.ini` are resolved relative to this
repository, even when the terminal is opened elsewhere. An alternative
connection file can be supplied with `--config "C:/your-folder/config.ini"`.

### 6. Open the dashboards

Open `powerbi/Sales.pbip` using Power BI Desktop, choose **Refresh**, then save as `sales.pbix` once the report is verified. See [Power BI setup](docs/POWER_BI.md). Use [the 2–3 minute demo script](docs/DEMO_VI.md) for TV1. For TV3, open
`member_3_service/powerbi/Service.pbip`, Refresh and save a local `service.pbix`.
Follow the [service README](member_3_service/README.md) for its KPI checks and original PBIX fallback.

## Combined architecture

```mermaid
flowchart TD
    A["Original Olist ZIP"] --> B["TV1 Python + SQL"]
    A --> C["TV3 Python ETL"]
    B --> D["sales schema"]
    C --> E["service schema"]
    D --> F["Sales dashboard"]
    E --> G["Service dashboard"]
```

## TV1 pipeline overview

```mermaid
flowchart TD
    A["Original Olist ZIP"] --> B["Python ETL"]
    B --> C["PostgreSQL staging"]
    C --> D["Sales star schema"]
    D --> E["SQL analytical view"]
    E --> F["Power BI dashboard"]
```

## TV1 verified results

| Metric | Value |
| --- | ---: |
| Orders in the warehouse | 99,441 |
| Delivered orders with items | 96,478 |
| Delivered merchandise value | BRL 13,221,498.11 |
| Average order value | BRL 137.04 |
| Delivered buyers | 93,358 |
| Repeat buyers | 2,801 (3.00%) |

These results were independently reconciled against the original CSVs. See
[warehouse validation](docs/WAREHOUSE_VALIDATION.md), [aggregate outputs](docs/results/),
and [seminar materials](seminar/). To reproduce the independent audit after
running the pipeline, run `python verify_results.py`.

## TV1 outputs

| Output | Contents |
| --- | --- |
| `olist_dw`, schema `sales` | Four staging tables containing original source values |
| `reports/stage1_checks.json` | Row counts, missing fields, key checks, exact money totals and relationship checks |
| `sales.dim_date`, `sales.dim_customer`, `sales.fact_orders` | Star schema with one fact row per order |
| `sales.v_dashboard_orders` | Order-grain view for Power BI |
| `reports/warehouse_checks.json` and analytical CSVs | Validation totals and query results |
| `data/processed/dashboard_orders.csv` | Local backup export for the report |

| PostgreSQL table | Expected rows |
| --- | ---: |
| `sales.stg_orders` | 99,441 |
| `sales.stg_customers` | 99,441 |
| `sales.stg_order_items` | 112,650 |
| `sales.stg_order_payments` | 103,886 |

In pgAdmin, refresh **olist_dw → Schemas → sales → Tables** after the run.
Open Query Tool for `olist_dw` and run
[sql/01_inspect_staging.sql](sql/01_inspect_staging.sql) to inspect the load.

The script replaces the contents of its four staging tables in one transaction;
it does not append duplicate rows. It does not delete the database, other
schemas or unrelated tables. Do not run two loaders against the same staging
tables at once. A failed load rolls back, preserving the last successful load.
The JSON report is only written after a successful commit; an old report is not
proof that a later failed run passed.

## How Stage 1 works

The script checks the original ZIP fingerprint, copies four CSVs with PostgreSQL
`COPY`, and checks row counts, keys, nonblank date formats and three relationships.
Python Decimal and PostgreSQL numeric arithmetic reconcile monetary totals
without floating point rounding.

All staging columns are deliberately **TEXT**. Leading zeros in postal codes,
source IDs and blank strings are preserved. Cleaning, analytical data types,
missing-value flags and monetary cents belong to Stage 2.

See [the Vietnamese walkthrough](docs/STAGE_1_VI.md) for an explanation of the
functions, configuration and expected results. See
[validation evidence](docs/VALIDATION.md) for the checks actually run.

## Repository layout

| Path | Purpose |
| --- | --- |
| `run_all.py` | Run installed modules and reconcile order identity |
| `member_3_service/` | TV3 ETL, SQL, Power BI project and documentation |
| `run_pipeline.py` | TV1 ETL, warehouse, validation and export |
| `run_stage1.py` | Original source-loading step |
| `powerbi/` | Editable project definition; refresh in Power BI Desktop |
| `seminar/` | Member 1 report and slides |
| `config.example.ini` | Connection settings template without a password |
| `sql/` | Database setup and simple inspection queries |
| `docs/` | Source guide, Vietnamese walkthrough and verification results |
| `data/raw/` | Original ZIP, excluded from Git |
| `reports/` | Generated validation report, excluded from Git |

## Milestones and review

| Stage | Deliverable | Status |
| --- | --- | --- |
| 1 | PostgreSQL staging load and validation | Approved and merged |
| 2 | DimDate, DimCustomer and FactOrders | Implemented and tested |
| 3 | Analytical SQL and Power BI export | Implemented and reconciled |
| 4 | TV1 visualization and seminar materials | Merged; Windows dashboard refresh remains a user-side check |
| Integration | TV3 service module | Backend tested with TV1; TV3 report/slides pending, PBIP refresh pending |

The group deadline is **9 December 2026**; target a completed module by
6 December and reserve 7–8 December for integration and rehearsal.

## Business definitions

- Merchandise value is item `price`, not the platform's revenue or profit.
- Sales KPIs use orders with `order_status = 'delivered'`.
- AOV is delivered merchandise value divided by the distinct delivered orders
  with items. Freight and payment value remain separate measures.
- `customer_unique_id` identifies a buyer; `customer_id` links an order to its
  source customer record and location.
- Keep orders without items or payments, with missing-value flags. Unknown
  money is not automatically a zero-value transaction.
- Aggregate items and payments separately by order before joining them.

## Source and attribution

[Original Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce).
Credit Olist and the source dataset contributors. Data license: **CC BY-NC-SA 4.0**.
This repository does not include or relicense the source data. Observe the
original license when sharing data or derived datasets. The owner has not yet
selected a license for the project code.

Implementation references: [Psycopg installation](https://www.psycopg.org/psycopg3/docs/basic/install.html)
and [PostgreSQL COPY with Psycopg](https://www.psycopg.org/psycopg3/docs/basic/copy.html).
