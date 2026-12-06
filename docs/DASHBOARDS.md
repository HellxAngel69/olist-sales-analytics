# Dashboard guide

Run `python demo.py` before opening the reports; see the [Windows walkthrough](../README.md#run-it-on-windows). Use the same PostgreSQL connection in each report; the default is localhost:5432, database olist_dw.

## Sales

Open `powerbi/Sales.pbip`. Refresh and clear slicers to verify BRL 13,221,498.11 delivered merchandise, 96,478 delivered orders with items and BRL 137.04 AOV. The trend uses January 2017–August 2018; headline KPIs use all dates with filters cleared. See [sales refresh instructions](POWER_BI.md).

## Catalog

The demo helper copies the separately supplied original `catalog.pbix` into `catalog/` when needed. If setting up manually, put that file in `catalog/`. Refresh using the PostgreSQL database. Set month to January 2017–August 2018 and clear category/state filters. Check 109,880 delivered items, 96,211 distinct orders, BRL 13,181,027.13 merchandise, BRL 2,192,092.88 freight and 14.26% freight share. Check the Top 10 categories, seller details, seller-state chart and monthly trend. Freight share is freight divided by item value plus freight. See [catalog dashboard setup](../catalog/powerbi/PowerBI_build_guide.md).

## Service

Open `service/powerbi/Service.pbip`. Refresh and select is_core_period=True; clear other filters. Check 99,092 total orders, 96,203 valid delivered, 6.79% late rate, 12.54 days average delivery and 4.09/5 average review across reviewed orders. Compare late vs on-time scores (2.27 vs 4.29 in the core period). Missing/invalid dates are not imputed; late-rate eligibility requires valid delivery and estimated dates. See [service validation](../service/docs/VALIDATION.md).

## Demonstration workflow

1. Show the original data archive and launch the combined pipeline.
2. In pgAdmin show the sales, catalog and service schemas and the reconciliation output.
3. Open the dashboards in business order: sales performance, product/seller drivers, delivery and reviews. Change one filter on each report.
4. Explain the analytical date window, eligibility rules, differences between order and item grain, and why distinct counts cannot be summed across segments.

Save refreshed PBIX copies locally before the presentation. Dashboard rendering and filter interactions must be checked on Windows.
