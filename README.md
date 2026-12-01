# Olist Sales Analytics

Retail sales and customer analytics using **Python, PostgreSQL and Power BI**.
This repository contains Member 1's independent module for the ISM data warehouse project.

**Current milestone:** Stage 1 loads the original data into PostgreSQL staging
and validates it. Dimensions, the order fact and the dashboard are the next stages.

## Business questions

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

### 2. Install the Python driver

Use Python 3.10 or newer. In a terminal opened inside this repository:

```bash
python -m pip install -r requirements.txt
```

This installs one dependency, Psycopg. PostgreSQL itself must already be running.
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

### 5. Run Stage 1

```bash
python run_stage1.py
```

You can also use a data ZIP elsewhere:

```bash
python run_stage1.py --data "C:/your-folder/Olist_Brazilian_Ecommerce_Original.zip"
```

Both the default ZIP path and `config.ini` are resolved relative to this
repository, even when the terminal is opened elsewhere. An alternative
connection file can be supplied with `--config "C:/your-folder/config.ini"`.

## What gets created

| Output | Contents |
| --- | --- |
| `olist_dw`, schema `sales` | Four staging tables containing original source values |
| `reports/stage1_checks.json` | Row counts, missing fields, key checks, exact money totals and relationship checks |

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
| `run_stage1.py` | One readable Python entry point |
| `config.example.ini` | Connection settings template without a password |
| `sql/` | Database setup and simple inspection queries |
| `docs/` | Source guide, Vietnamese walkthrough and verification results |
| `data/raw/` | Original ZIP, excluded from Git |
| `reports/` | Generated validation report, excluded from Git |

## Milestones and review

| Stage | Deliverable | Status |
| --- | --- | --- |
| 1 | PostgreSQL staging load and validation | Submitted for owner review |
| 2 | DimDate, DimCustomer and FactOrders | Awaiting review of Stage 1 |
| 3 | Four analytical SQL queries and Power BI exports | Planned |
| 4 | Dashboard, findings, report, four slides and demo | Planned |

Changes are developed on a stage branch and submitted through a draft pull
request. The owner reviews each stage before it is merged into `main`.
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
