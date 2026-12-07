# Power BI Desktop — Catalog refresh

Use `Dashboards/02 Catalog.pbix` from the complete demo ZIP linked in the root README. Open in Desktop; set PostgreSQL server/database in Data source settings to match config.ini and refresh. Set Month slicer to 2017-01 through 2018-08 and save. Verify the saved default date range after refresh.

Model: catalog.fact_order_items, dim_date, dim_product and dim_seller. Dimensions filter fact via date_key, product_key and seller_key respectively. Mark dim_date using full_date. No cross-schema relationships.

Measures: SUM(price), SUM(freight_value), COUNTROWS(fact_order_items), DISTINCTCOUNT(order_id); delivered variants filter order_status = "delivered". Freight share = delivered freight / (delivered item value + delivered freight). Use DIVIDE for zero denominators.

Check four KPI cards (delivered item value, item rows, distinct orders, freight share), top 10 categories, seller-state chart, monthly trend, seller table and all three month/category/state slicers. Clear category/state filters and reconcile to README totals. CSV summaries in the dashboard package are preview only.

Before approval: run root pipeline twice, verify stable totals and sales/service reconciliation, refresh PBIX, save intended filter state, and record screenshot.
