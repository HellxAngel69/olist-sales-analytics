# Olist Retail Analytics

An application built on a data warehouse for Topic 8. Python loads and validates the Brazilian Olist CSV files, PostgreSQL stores the analytical data, and three interactive Power BI reports let users explore sales, products and sellers, and delivery and reviews. The application runs locally in Power BI Desktop; no Power BI Service publishing is required.

```mermaid
flowchart LR
  A[Original Olist ZIP] --> B[Python ETL and validation]
  B --> C[(PostgreSQL: olist_dw)]
  C --> D[Sales report]
  C --> E[Catalog report]
  C --> F[Service report]
```

| Warehouse area | One row represents | What the report answers |
| --- | --- | --- |
| `sales` | One order | What sold, what buyers spent, and who returned |
| `catalog` | One item within an order | Which categories and sellers contributed, and how much went to freight |
| `service` | One order | How orders were delivered and how customers rated them |

## Run it on Windows

### 1. Download the project and gather the two ZIPs

Open the repository's **main** branch, choose **Code → Download ZIP**, and use **Extract All**. Open the extracted folder that contains `demo.py`, `requirements.txt`, `powerbi`, `catalog`, and `service`. Keep the whole folder together; a standalone `.pbip` file is not a complete report. A short path like `D:\OlistDemo` is easiest.

Keep these two files unchanged in **Downloads**:

- `Olist_Brazilian_Ecommerce_Original.zip`, the group's audited data. Don't extract or recompress it. The script checks its fingerprint.
- `Member2_Catalog_Deliverables.zip` (or `Member2_Catalog_Deliverables_Fixed_v2.zip`), the group's Catalog report package. The script puts its `catalog.pbix` in the right place if it is not already there. It does not overwrite an existing file.

If you don't have either ZIP, ask the group for the matching copy. Neither is included in Git.

### 2. Check Python, PostgreSQL and Power BI

- Install **Python 3.10 or newer**, **PostgreSQL with pgAdmin**, and a current [Power BI Desktop for Windows](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop). You don't need Power BI Pro to run the local demo.
- Open **pgAdmin → Servers → PostgreSQL → Databases**. If `olist_dw` is missing, right-click **Databases → Create → Database**, enter `olist_dw`, and save. If it already exists, leave it alone. Use a dedicated local demo database.
- The default settings are **localhost:5432**, database **olist_dw**, username **postgres**. For a different login, server or port, copy `config.example.ini` to `config.ini` and edit the matching values. Don't put a password in that file. For a different server/port or database, also change the Power BI data source to match.

### 3. Install the libraries once, then load the warehouse

In File Explorer, go to the folder with `demo.py`. Type **powershell** in the address bar and press Enter. Run these lines:

```powershell
python -m pip install -r requirements.txt
python demo.py
```

Use `py` in place of `python` if that is your Windows launcher. Enter your **PostgreSQL password** when prompted. No characters will appear while typing; that's normal. Wait for **PASS Sales**, **PASS Catalog**, and **PASS Service**. The command verifies the files, prepares Catalog, loads the three schemas, and compares their SQL baselines. It does not open or refresh Power BI.

If a file is elsewhere, see `python demo.py --help` for explicit paths. For a read-only file check, run `python demo.py --preflight`. The lower-level loader is still `python run_all.py`; the individual loaders remain available.

### 4. Open, refresh and test the reports

Open one report at a time. Select **Home → Refresh**. If Power BI prompts for credentials, choose **Database** and use the same PostgreSQL username and password from step 2. This is not your Microsoft login. If you're unsure of the username, check **pgAdmin → server Properties → Connection → Username**.

| Open in Power BI Desktop | Set filters before checking | Expected numbers | Try one interaction |
| --- | --- | --- | --- |
| [Sales.pbip](powerbi/Sales.pbip) | Clear Purchase month, Customer state and Order status; headline numbers use all dates | **96,478** delivered orders with items; **BRL 13,221,498.11** merchandise; **BRL 137.04** per order; **3.00%** repeat buyers | Select a purchase month and clear it |
| `catalog/catalog.pbix` | Jan 2017–Aug 2018; clear category and seller state | **109,880** delivered item rows; **96,211** distinct orders; **BRL 13,181,027.13** merchandise; **14.26%** freight share | Select a category and clear it |
| [Service.pbip](service/powerbi/Service.pbip) | `is_core_period = True`; clear other filters | **96,203** valid deliveries; **6.79%** late; average review **4.29/5** on time vs **2.27/5** late | Select a customer state and clear it |

**Sales filter tips.** Choose the slicer's clear-selection eraser to restore **All**. With `approved`, `shipped` or `canceled` selected, delivered-only cards can be blank by design. Use **All orders in selected status** instead. `shipped` is the recorded status of those orders, not a count of every order ever shipped. **Payment Mismatches** flags orders whose recorded payment differs from items plus freight by more than BRL 0.01, when both sides are available. It does not establish why an order was canceled or whether a refund was issued.

**If a card cuts off the number.** Select the card, expand **Visualizations** on the right if collapsed, and click **Format visual** (paintbrush). Under **Callout value** reduce the text size or widen the card. This is different from the **Format** tab on the top ribbon.

### 5. Save and rehearse the actual demo

- Clear temporary filters and return Catalog and Service to their comparison period. **Ctrl+S** saves formatting in the project on your machine; it does not push to GitHub.
- Use **File → Save As → Power BI Desktop file (.pbix)**. Keep local copies named `Sales-demo.pbix`, `Catalog-demo.pbix`, and `Service-demo.pbix`. Reopen each copy to confirm the imported data displays without another refresh. Take one screenshot per report as a fallback.
- For the six-minute walkthrough, show **Sales → Catalog → Service**, about two minutes each. Show one filter per report and explain the business question it answers. Use the already-refreshed copies on stage; don't install, reload or refresh live unless required.

## If a step fails

| What you see | What to check |
| --- | --- |
| `demo.py` or `requirements.txt` not found | PowerShell must be in the extracted project folder, not the ZIP or its parent. |
| Original ZIP invalid or Catalog missing | Use the supplied ZIP names in Downloads or the explicit paths shown by `python demo.py --help`. Do not recompress the source. |
| Cannot connect to PostgreSQL | Test the same server and credentials in pgAdmin and check that `olist_dw` exists. |
| Report opens without data | After all three SQL checks pass, run **Home → Refresh**. If all visuals are missing, reopen from the complete extracted folder with the report and semantic model companion folders intact. |
| Power BI asks for credentials again | Choose **Database** and make sure the report's PostgreSQL source matches the demonstrated database. |
| Totals don't match | Clear slicers and check the reporting period and eligible population. Sales headline totals are all dates; Catalog and Service use the core period. |

## Data quality and reproducibility

The original source reconciles to **99,441 orders and 112,650 item rows**. Sales aggregates item and payment rows separately before joining, so an order with two items and two payments doesn't turn into four rows. Catalog keeps item detail; distinct order counts must not be added across categories. Service compares actual and promised dates, excludes ineligible orders, and uses one representative review per order. Lower ratings on late deliveries are an association, not evidence that delay caused the score. Merchandise value excludes freight and doesn't represent platform revenue or profit.

The core reporting period is **January 2017 through August 2018**; the warehouse retains all source dates. See [model and metric definitions](docs/MODEL.md), [dashboard details](docs/DASHBOARDS.md), [warehouse validation](docs/WAREHOUSE_VALIDATION.md), and [source and fingerprint](docs/DATA_SOURCE.md). Run `python -m unittest discover -s tests` for the demo helper tests. Raw data ZIPs, passwords, imported PBIX files and Power BI caches stay local.

Source: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0.
