# Member 3 — Delivery & Customer Reviews

Independent **service** data mart for the shared Olist ISM project. Member 3's original
delivery/review transformation, four analysis queries and dashboard layout are retained.
The integration standardizes input, database settings, repeatable loads and reporting
with Member 1. It does not read from or modify the `sales` or `catalog` schemas.

## Run on Windows

From the repository root, use the same setup as [the main README](../README.md):

1. Create the PostgreSQL database `olist_dw` once (skip if it already exists).
2. Install dependencies: `python -m pip install -r requirements.txt`.
3. Copy `config.example.ini` to `config.ini` if you have not already configured TV1.
4. Put the unchanged original ZIP at `data/raw/Olist_Brazilian_Ecommerce_Original.zip`.
   Do not unzip it into the repository. The original SHA-256 is validated before loading.

Run Member 3 independently:

```powershell
python member_3_service/etl/etl_service.py
```

Or run both installed modules together from the repository root:

```powershell
python run_all.py
```

The script prompts for the PostgreSQL password (input is hidden). For automated
tests, supply `PGPASSWORD` through the environment. Do not commit passwords.
Both commands accept `--data "C:/path/Olist_Brazilian_Ecommerce_Original.zip"`
and `--config "C:/path/config.ini"`.

The ETL creates the service schema and tables when absent; reruns replace only
the three service tables in one transaction, without DROP or CASCADE.
A failed load/audit rolls back. Do not run overlapping ETL sessions.
No TV1 or TV2 files must be executed for the standalone service command.

## Data model

| Table | Grain / role | Expected rows |
| --- | --- | ---: |
| `service.dim_date` | One calendar date, continuous range | 774 |
| `service.dim_customer` | One source customer ID | 99,441 |
| `service.fact_order_service` | One order ID, delivery timestamps and chosen review | 99,441 |

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_ORDER_SERVICE : purchase_date_key
    DIM_CUSTOMER ||--o{ FACT_ORDER_SERVICE : customer_id
```

The only input files used are Olist orders, customers and order reviews.
Among 99,224 source review rows, there are 547 multi-review orders. Sort by
review_answer_timestamp, review_creation_date and review_id; keep the last
review for each order. Retain the source review count. Missing reviews and
invalid delivery events remain in the warehouse; they are not imputed.

- Late delivery: for delivered orders with actual and estimated dates and nonnegative purchase-to-delivery duration, compare calendar dates.
- Purchase-to-delivery: elapsed days from purchase to actual delivery within the valid delivered population.
- Carrier-to-delivery: additionally require a valid carrier timestamp between purchase and delivery.
- Review comparison: valid delivered orders with a representative review. Descriptive association only, not evidence of causation.

## SQL and verified baseline

`sql/schema.sql` defines the star schema. `sql/audit.sql` checks all orders.
`sql/queries.sql` contains the four original analyses. The ETL automatically
exports all results to `reports/service/` at the repository root. Small
[verified baseline CSVs](docs/results/) are tracked for comparison. See the
[integration validation](docs/VALIDATION.md) and optionally run
`python member_3_service/verify_service.py` for a separate raw-CSV reconciliation.

| KPI | Full source (unfiltered) | Jan 2017–Aug 2018 (core) |
| --- | ---: | ---: |
| Total orders | 99,441 | 99,092 |
| Valid delivered orders | 96,470 | 96,203 |
| Late orders | 6,534 | 6,531 |
| Late delivery rate | 6.7731% | 6.7888% |
| Avg purchase-to-delivery days | 12.56 | 12.54 |

- Q1 (state) and Q2 (monthly) use the core date period.
- Q3 (late vs on-time review) and Q4 (quality by status) use the full dataset.
- 8 delivered orders lack an actual date, 768 orders have no review, 23
  deliveries precede the carrier date, and 166 carrier dates precede purchase.
  Chronology flags can overlap.

Within the core window, reviews on valid late deliveries average 2.27/5
(n=6,378), versus 4.29/5 for on-time deliveries (n=89,182). March 2018 has
an 18.96% late rate versus 14.13% in February. These are descriptive outcomes.
Customer state in this module is the buyer's source location, not seller state.

## Dashboard (Power BI Desktop, Windows)

Open [`powerbi/Service.pbip`](powerbi/Service.pbip) and choose **Refresh**.
This editable, data-free project preserves the original TV3 report layout,
filters, three PostgreSQL table imports, two active relationships and nine DAX
measures. Empty rate denominators return blank instead of a misleading 0%.

The default source is `localhost:5432`, database `olist_dw`.
When prompted choose Database authentication and use your PostgreSQL credentials.
If you changed host, port or database, edit the three source queries under
Transform Data. Keep the whole project directory together. A recent Desktop
version that supports Power BI Projects and the enhanced report format is needed.

After refreshing, set `is_core_period = True`, clear the other slicers, and check:
99,092 total orders; 96,203 valid delivered; late rate 6.79%; average delivery
12.54 days; average score across reviewed orders 4.09/5. The fixed text findings
refer to the core baseline; the QA text box describes the full warehouse.

Choose File > Save As > Power BI Desktop file (.pbix) to save a local
`service.pbix`. The original TV3 submission also contains `Olist.pbix`,
which can be used as a fallback after the same refresh check. Neither imported
PBIX caches nor original ZIPs should be committed. The original PBIX's internal
model and cached counts were read programmatically; this source-only PBIP has
not been opened/refreshed in Windows Desktop.

## Demo (2–3 minutes)

1. Show the original ZIP and run the service command or `run_all.py`.
2. Show the three service tables and run `sql/audit.sql` in pgAdmin.
3. Refresh the dashboard; show the late rate and compare review scores.
4. Change month or state, and explain why no data is fabricated for invalid events.

## Handover

Code, SQL, aggregate results, editable dashboard, README and demo guide are
included. Member 3's separate two-page report and four slides were not part of
the supplied ZIP; they remain to be delivered by Member 3.

Source: [Olist Brazilian E-Commerce Public Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce),
CC BY-NC-SA 4.0. No detailed raw or imported data are tracked.
