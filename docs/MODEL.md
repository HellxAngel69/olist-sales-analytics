# Warehouse model and metric definitions

## Sales
Order-grain fact, date and customer dimensions. Item and payment records are aggregated separately before joining to avoid multiplication. Retain orders without items or payments; keep missing amounts NULL. Compare payment and merchandise plus freight only when both are available. Buyer identity uses customer_unique_id. Sales are delivered merchandise value, not platform revenue.

## Catalog
Item-grain fact keyed by (order_id, order_item_id). Product, seller and date dimensions. Preserve seller ZIP prefixes as text, prefer English category translation, fall back to the original category or Unknown. Calendar is continuous over all purchase dates. Use purchase date and delivered status for core period metrics. Distinct orders cannot be summed across categories or sellers.

## Service
Order-grain fact, customer and date dimensions. Use orders, customers and reviews. For multiple reviews, select the last by answer timestamp, creation date and review ID; retain source review count. Valid delivered orders require actual and estimated dates and nonnegative purchase-to-delivery duration. Late delivery compares actual and estimated calendar dates. Carrier duration additionally requires valid carrier chronology. Review comparisons are descriptive, not causal.

## Audit
Sales and service retain 99,441 orders. Catalog has 112,650 items in 98,666 orders. Compare order identities, statuses, purchase dates and per-order item totals with the shared source. See [ingestion](VALIDATION.md), [sales validation](WAREHOUSE_VALIDATION.md) and [service validation](../service/docs/VALIDATION.md).
