# Olist Retail Analytics

An end-to-end retail data warehouse and business intelligence system built with Python, PostgreSQL and Power BI. It transforms the Brazilian Olist e-commerce dataset into three complementary analytical views of the same business: sales and customers, products and sellers, and delivery and customer satisfaction.

## Architecture

```mermaid
flowchart LR
    A[Original Olist ZIP] --> B[Python ETL and validation]
    B --> C[(PostgreSQL: olist_dw)]
    C --> D[Sales]
    C --> E[Catalog]
    C --> F[Service]
    D --> G[Power BI dashboards]
    E --> G
    F --> G
```

| Data mart | Fact grain | Business questions |
| --- | --- | --- |
| Sales | One order | Merchandise value, average order value, repeat buyers, payment reconciliation |
| Catalog | One order item | Product categories, seller performance, freight contribution |
| Service | One order | Delivery time, late delivery, review scores and data quality |

The three schemas share the original source and connection settings. Each loader owns its own tables. Order identities, dates, statuses, item counts and merchandise/freight amounts are reconciled across schemas by the combined runner.

## Quick start (Windows)

1. Install Python 3.10+, PostgreSQL and Power BI Desktop.
2. Create the database `olist_dw` once in pgAdmin using `CREATE DATABASE olist_dw;`. Skip if it exists.
3. Install dependencies: `python -m pip install -r requirements.txt`.
4. Copy `config.example.ini` to `config.ini` and set host, port, database and username. Passwords are entered interactively or provided through the PGPASSWORD environment variable.
5. Place the unchanged source archive at `data/raw/Olist_Brazilian_Ecommerce_Original.zip`. See [source and fingerprint](docs/DATA_SOURCE.md).
6. Run the full pipeline from the repository root:

```bash
python run_all.py
```

Use `--data` and `--config` to specify alternative paths. Each module can also run independently: `python run_pipeline.py`, `python catalog/etl_catalog.py`, or `python service/etl/etl_service.py`. Loads are transactional within each data mart, not one distributed transaction. If any stage fails, investigate the error before refreshing the reports.

## Dashboards

| Dashboard | Open in Power BI Desktop |
| --- | --- |
| Sales and customers | [Sales.pbip](powerbi/Sales.pbip) |
| Products and sellers | `catalog/catalog.pbix` (copy the separately supplied PBIX locally) |
| Delivery and reviews | [Service.pbip](service/powerbi/Service.pbip) |

Choose Refresh, provide the PostgreSQL database credentials, and adjust the server/database in Power Query if necessary. Keep the PBIP project folders together. See [dashboard and validation guide](docs/DASHBOARDS.md). Imported PBIX files, database settings and raw data stay local.

## Baseline results

| Metric | Value |
| --- | ---: |
| Source orders | 99,441 |
| Order items | 112,650 |
| Delivered orders with items (all dates) | 96,478 |
| Delivered merchandise value (all dates) | BRL 13,221,498.11 |
| Average delivered order value (all dates) | BRL 137.04 |
| Repeat buyer rate (all dates) | 3.00% |
| Delivered catalog orders with items (core period) | 96,211 |
| Delivered catalog merchandise (core period) | BRL 13,181,027.13 |
| Delivered freight (core period) | BRL 2,192,092.88 |
| Freight share (core period) | 14.26% |
| Valid delivered service orders (core period) | 96,203 |
| Late delivery rate (core period) | 6.79% |
| Mean purchase-to-delivery time (core period) | 12.54 days |

Core period: January 2017 through August 2018, inclusive (20 months). The warehouse retains all source dates. Headline sales metrics use all dates unless filtered. Catalog and service metrics use their stated eligibility rules; they should not be equated without aligning filters and populations. Merchandise value is not profit or platform revenue. Distinct orders and buyers are not additive across segments.

## Repository

- `run_all.py` — full ETL and cross-schema reconciliation
- `run_pipeline.py`, `load_sales_source.py`, `sql/` — sales ingestion, model and analysis
- `catalog/` — product/seller ETL and SQL
- `service/` — delivery/review ETL, SQL and Power BI project
- `powerbi/` — sales Power BI project
- `docs/` — data source, model definitions, dashboard instructions and verified aggregate baselines
- `data/`, `reports/` — local inputs and generated outputs (excluded from Git)

## Verification and release checks

The sales and service baselines were previously tested in PostgreSQL; the catalog source counts and monetary totals have been independently recalculated from CSVs. Run the combined pipeline twice and confirm the cross-schema audit passes. Run `python verify_results.py` and `python service/verify_service.py` for independent sales and service checks. Refresh all three reports in Power BI Desktop and compare the same filter selections. The current combined catalog integration and Desktop refresh have not yet been verified in the target environment.

## Source

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licensed CC BY-NC-SA 4.0. Original data is not distributed by this repository. The dataset does not contain costs, inventory quantities or platform commissions.
