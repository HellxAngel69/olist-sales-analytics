# Olist Retail Analytics

A data warehouse application for the Brazilian Olist marketplace. It brings fragmented order, item, payment, delivery and review records together in PostgreSQL so users can explore marketplace performance in three Power BI reports.

Across **96,203 eligible deliveries** from January 2017 through August 2018, **6.79% arrived late**. Among reviewed orders in this group, on-time deliveries averaged **4.29/5**, compared with **2.27/5** for late deliveries. The Service dashboard lets you explore how this gap varies by customer state.

[Quick start](#quick-start-on-windows) · [Reports](#reports-and-demo-checks) · [How it works](#how-it-works) · [Troubleshooting](#troubleshooting)

![Sales dashboard showing delivered merchandise value, order volume and sales by state](docs/images/sales.png)

## Quick start on Windows

### 1. Download and extract main

On the repository's **main** branch, choose **Code → Download ZIP** (or [download main directly](https://github.com/HellxAngel69/olist-sales-analytics/archive/refs/heads/main.zip)). Extract the outer ZIP to a short path, for example `C:\Olist`. It contains the original data ZIP, all three reports and the code. No Git, Kaggle login or separate Release download is required. Leave the inner ZIP in `data/raw/` unchanged.

### 2. Set up PostgreSQL

Install **Python 3.10+**, **PostgreSQL with pgAdmin** and [Power BI Desktop for Windows](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop). In pgAdmin, connect to your local PostgreSQL server. Under **Databases**, create `olist_dw` if it doesn't exist. Use a dedicated local demo database: the pipeline rebuilds its project tables.

The defaults are `localhost:5432`, database `olist_dw`, username `postgres`. If these differ, copy `config.example.ini` to `config.ini` and edit the connection settings without adding a password. If the server or database differs, update the Power BI sources as well.

### 3. Build the warehouse

Open the extracted folder containing `demo.py`. Type **powershell** in File Explorer's address bar and press Enter. Run:

```powershell
python -m pip install -r requirements.txt
python demo.py
```

If Windows uses the Python launcher, substitute `py` for `python` in both commands. Enter the **PostgreSQL password** when prompted; the characters are hidden. Wait for **PASS Sales**, **PASS Catalog** and **PASS Service**. Those lines verify the warehouse outputs; they do not refresh Power BI.

### 4. Open the reports

Under `Dashboards/`, open the matching subfolder in the table below. Open its numbered file in Power BI Desktop and choose **Home → Refresh**. If asked, select **Database** authentication and enter your PostgreSQL username and password, not your Microsoft account. Keep Sales and Service with their companion folders.

## Reports and demo checks

| Open in Power BI Desktop | Business question | Expected after Refresh |
| --- | --- | --- |
| [Sales / 01 Sales.pbip](Dashboards/Sales/01%20Sales.pbip) | How much merchandise was sold, and who bought again? | With slicers cleared: **96,478** delivered orders with items, **BRL 13,221,498.11** merchandise, **BRL 137.04** per order. |
| [Catalog / 02 Catalog.pbix](Dashboards/Catalog/02%20Catalog.pbix) | Which categories and sellers contribute, and how much goes to freight? | Jan 2017–Aug 2018, category and seller filters cleared: **109,880** delivered item rows, **96,211** distinct orders, **14.26%** freight share. |
| [Service / 03 Service.pbip](Dashboards/Service/03%20Service.pbip) | Which orders arrived late, and how did customers rate them? | `is_core_period = True`, other filters cleared: **96,203** valid deliveries, **6.79%** late, **4.29/5** on-time vs **2.27/5** late reviews. |

Try one filter per report: a purchase month in Sales, a category in Catalog, or a customer state in Service. Clear it before comparing numbers. See the [dashboard guide](docs/DASHBOARDS.md) for additional checks.

## Dashboard previews

Previews show saved filter selections. Use the settings above when checking the exact demo totals.

<details>
<summary>Products &amp; Sellers · Month = All</summary>

![Catalog dashboard with delivered item value, top categories and seller metrics](docs/images/catalog.png)
</details>

<details>
<summary>Delivery &amp; Reviews · Jan 2017–Aug 2018</summary>

![Service dashboard comparing late delivery rates and on-time versus late review scores](docs/images/service.png)
</details>

## How it works

```mermaid
flowchart LR
    A["Original Olist ZIP"] --> B["Python ETL and validation"]
    B --> C[("PostgreSQL · olist_dw")]
    C --> D["Sales · orders and customers"]
    C --> E["Catalog · items and sellers"]
    C --> F["Service · delivery and reviews"]
```

- **Sales** aggregates items and payments before joining them at the order level, avoiding double-counting. Merchandise subtotal excludes freight and is not profit or platform revenue.
- **Catalog** keeps one row per item within an order. A multi-category order can appear in more than one category, so distinct order counts are not additive.
- **Service** compares promised and actual delivery dates. Orders missing a required valid date are excluded from the late rate; one representative review is used per order. The rating gap is an association, not evidence that lateness caused the score.

The original files reconcile to **99,441 orders** and **112,650 item rows**. The warehouse retains all dates; the core reporting window is **Jan 2017–Aug 2018**. Sales headline totals use all dates unless filtered.

| Location | Contents |
| --- | --- |
| [Dashboards/](Dashboards/) | Three report folders and their Power BI entry files |
| [data/raw/](data/raw/) | Original, unchanged Olist ZIP |
| [sql/](sql/), [catalog/](catalog/), [service/](service/) | Warehouse SQL and subject-area pipelines |
| [docs/](docs/) | Model, data source and validation notes |
| [tests/](tests/) | Report packaging, delivery-date boundaries and order aggregation tests |

The [validation workflow](.github/workflows/validate.yml) runs the tests, builds all three schemas in a fresh PostgreSQL database and verifies Sales and Service against the source CSVs. To run the tests locally after installing dependencies, use `python -m unittest discover -s tests -v`. Set `OLIST_TEST_DSN` to a PostgreSQL connection string to include the Sales aggregation test. It builds a temporary schema inside a transaction that rolls back.

## Troubleshooting

| What you see | What to check |
| --- | --- |
| Missing ZIP, report or `demo.py` | Re-extract the **main** download. Open PowerShell at the folder containing `demo.py`. Run `python demo.py --preflight` to check files without touching PostgreSQL. |
| Cannot connect to PostgreSQL | Verify the server, database and login in pgAdmin. Server **Properties → Connection** shows the host, port and username. |
| Blank report or credential prompt | Run ETL first and refresh. For PBIP, make sure both companion folders are alongside the launch file. Use **Database** credentials and point the report to the same PostgreSQL source used for ETL. |
| Sales cards are blank for `approved`, `shipped` or `canceled` | Delivered-only cards can be blank for these filters. Use **All orders in selected status**. `shipped` is a recorded status, not every order ever shipped. |
| Payment mismatches appear | The check flags differences over BRL 0.01 between payment and item value plus freight where both are known. It does not determine why an order was canceled or whether it was refunded. |

[Warehouse model](docs/MODEL.md) · [Validation](docs/WAREHOUSE_VALIDATION.md) · [Data provenance and checksum](docs/DATA_SOURCE.md)

Source: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licensed under [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Local credentials, Power BI caches and generated exports are excluded from Git.
