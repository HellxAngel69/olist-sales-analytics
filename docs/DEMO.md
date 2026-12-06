# Run and rehearse the Olist demo

The application has three Power BI reports backed by one PostgreSQL warehouse. No report needs to be published online. Open the reports on the Windows presentation computer before the seminar.

## One-time setup

1. Download or clone the **current repository**, then open a terminal in the folder containing `demo.py`. If using a GitHub ZIP, extract the entire ZIP, not individual report files. Do not reuse an old Sales-only download.
2. In Windows Start, make sure these three can open: Python 3.10 or newer, PostgreSQL/pgAdmin, and [Microsoft Power BI Desktop](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop). In pgAdmin, connect to the running local server. If the `olist_dw` database does not exist, create it once using **Databases → Create → Database**, name it `olist_dw`, and save it. Do not recreate an existing database. Use a dedicated local demo database, not a shared production database.
3. Keep the audited `Olist_Brazilian_Ecommerce_Original.zip` unchanged and the separately supplied `Member2_Catalog_Deliverables.zip` or `Member2_Catalog_Deliverables_Fixed_v2.zip` in **Downloads**. If you already have a working `catalog/catalog.pbix`, the script keeps it. If your files are elsewhere, pass `--data` and `--catalog-zip` using quoted paths. For a non-default PostgreSQL connection, copy `config.example.ini` to `config.ini` and set host, port, database and user; never store your password there.
4. Install project libraries once:

```powershell
python -m pip install -r requirements.txt
```

On Windows, if PowerShell does not recognize `python` but recognizes `py`, replace `python` with `py` in both commands.

## Rehearsal

```powershell
python demo.py
```

This checks the source ZIP signature and report packages, asks for a PostgreSQL password once for the command, prepares the local Catalog report if needed, runs the existing combined loader, and independently checks the three PostgreSQL reporting baselines. It does not launch or refresh Power BI. `python demo.py --preflight` checks files without writing or connecting to PostgreSQL.

After the three `PASS` lines, open the reports in this order. Press **Refresh**, use **Database** authentication if asked, and try one slicer on each report. If you use a different host/port or database from the default, match Power BI's data source to the connection printed by the script.

| Report | Filter for the check | Expected result | Demo action |
| --- | --- | --- | --- |
| `powerbi/Sales.pbip` | Clear slicers; headline KPIs use all dates | 96,478 delivered orders with items; BRL 13,221,498.11 merchandise; BRL 137.04 per order | Select a purchase month, then clear the selection |
| `catalog/catalog.pbix` | Jan 2017–Aug 2018; clear category and seller-state filters | 109,880 items; 96,211 distinct orders; BRL 13,181,027.13 merchandise; 14.26% freight share | Select a product category |
| `service/powerbi/Service.pbip` | Set core period to True; clear other filters | 96,203 valid delivered orders; 6.79% late; reviews 4.29/5 on time versus 2.27/5 late | Select a customer state |

Save **local PBIX copies** of Sales and Service using Save As after refreshing; keep a local copy of the refreshed Catalog. Take one screenshot of each baseline. Reopen the copies once to confirm that they show saved data without a second refresh. Do not commit the PBIX files, raw ZIPs, database password, or cached data.

## Seminar run (about 6 minutes, after the 20-minute presentation)

1. **0:00–2:00 Sales:** Show the pipeline audit or three PostgreSQL schemas, then use a slicer on the already refreshed Sales report.
2. **2:00–4:00 Catalog:** Open the saved report and show which product categories and seller locations contribute merchandise value.
3. **4:00–6:00 Service:** Open the saved report, show on-time versus late ratings, and explain what to investigate. Say that the comparison is descriptive, not causal.

Don't install anything, load the complete warehouse or refresh on stage unless required. Use the already saved PBIX files; switch to the screenshots if the report window fails.

## If something stops

- **Original ZIP invalid:** use the group's unchanged file. Do not unzip and recompress it.
- **Catalog missing:** use the group ZIP above, or manually place its `catalog.pbix` in the repository's `catalog` folder. Never send raw or imported records to public destinations.
- **PostgreSQL unreachable:** make sure the database exists and confirm server, port and password in pgAdmin before retrying.
- **Power BI credentials or source error:** match the server and database shown by the script in Data source settings or Power Query. Keep both PBIP companion folders alongside the PBIP. Do not treat a successful SQL check as proof of a successful Power BI refresh.
- **Totals differ:** clear slicers, use the period in the table, and check that each model is pointed at the intended database. Sales is all dates for headline numbers; Catalog and Service use the core period and different eligible populations.

See [dashboard definitions and fallback](DASHBOARDS.md) and the [warehouse model](MODEL.md).
