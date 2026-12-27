# Open the sales dashboard in Power BI Desktop

The editable project is `Dashboards/Sales/01 Sales.pbip`. Its report layout and semantic model are versioned as text, so no imported customer records need to be stored in Git. Power BI Desktop is a Windows application. The project definitions were checked against Microsoft PBIP/PBIR schemas and field references; the first interactive Desktop open, refresh and PBIX save must be verified on the owner's Windows installation.

## First run

1. Keep the entire `Dashboards/Sales` folder together. From the project directory, run `python demo.py` and wait for the Sales, Catalog and Service checks to pass.
2. Double-click `Dashboards/Sales/01 Sales.pbip` (or open it from a current Power BI Desktop). If project/enhanced-report support is not enabled, use File > Options and settings > Options > Preview features and enable the relevant Power BI Project/PBIR features if available; restart Desktop.
3. Select **Refresh**. The import model reads `sales.v_dashboard_orders` from `localhost:5432`, database `olist_dw`. When Power BI asks for PostgreSQL credentials, choose Database authentication and enter your local PostgreSQL username/password. Use the same database settings as `config.ini`. If your server or port differs, change the `Source` step in Transform Data > Orders > Advanced Editor.
4. Confirm all the cards and charts populate and clear all slicers. Cross-check against `docs/results/sales_kpis.csv`, `repeat_buyers.csv` and `payment_checks.csv`.
5. Choose File > Save As > Power BI Desktop file (.pbix) and save as `sales.pbix` outside the project folder. This imported-data file is ignored by Git; send it to your group separately if required.

## Dashboard

- Three slicers: purchase month, customer state, order status.
- Delivered merchandise, delivered orders, merchandise AOV, delivered buyers, repeat purchase rate.
- Monthly trend (Jan 2017 through Aug 2018) and delivered merchandise by customer state.
- All orders, repeat buyers and order-level payment discrepancies.
- All statuses remain in the warehouse. Delivered metrics intersect the status slicer with `delivered`; they become blank for other statuses. The all-orders card and payment discrepancy card still reflect the selected status. A repeat buyer is counted only if they have at least two delivered orders in the selected population; it is not a lifetime customer label.

## Check against PostgreSQL

Open Query Tool on `olist_dw` in pgAdmin. For example, run:

```sql
SELECT COUNT(*) AS delivered_orders,
       ROUND(SUM(merchandise_brl),2) AS merchandise_brl,
       ROUND(AVG(merchandise_brl),2) AS aov_brl
FROM sales.v_dashboard_orders
WHERE order_status = 'delivered' AND missing_items = 0;
```

With slicers cleared: 96,478 orders, BRL 13,221,498.11 and AOV BRL 137.04. The date filter on the trend chart is narrower than the headline KPIs. Choose the same selection in SQL when comparing filtered results.

## Offline CSV fallback

`data/processed/dashboard_orders.csv` is written by the pipeline. If PostgreSQL credentials or the connector fail during a demo, keep a previously refreshed PBIX ready. Alternatively open Transform Data > Orders > Advanced Editor; replace the M query with the following, changing the absolute path to the CSV on your machine. This retains the same field names and lets you refresh the project from the SQL export.

```powerquery
let
    Source = Csv.Document(File.Contents("D:\your-folder\dashboard_orders.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Types = Table.TransformColumnTypes(Headers, {{"order_id", type text}, {"purchase_date", type date}, {"purchase_month", type text}, {"customer_unique_id", type text}, {"state", type text}, {"order_status", type text}, {"item_count", Int64.Type}, {"payment_count", Int64.Type}, {"merchandise_brl", Currency.Type}, {"freight_brl", Currency.Type}, {"payment_brl", Currency.Type}, {"payment_difference_brl", Currency.Type}, {"missing_items", Int64.Type}, {"missing_payment", Int64.Type}, {"payment_mismatch", Int64.Type}}, "en-US")
in
    Types
```

If Desktop does not recognize the project format, create a blank PBIX and import the same PostgreSQL view or CSV. Rename the model table to `Orders`; rename the fields as in `Dashboards/Sales/Sales.SemanticModel/model.bim`. Use the measure expressions in `model.bim`, add the three slicers, cards, line chart and bar chart described above. Do not aggregate distinct buyer counts from monthly or state CSV totals.

References: [Microsoft Power BI Projects](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview), [PBIR](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report), [semantic models](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset).
