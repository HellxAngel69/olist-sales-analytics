# Source data

Use the unchanged **Brazilian E-Commerce Public Dataset by Olist**:

https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

The source contains nine CSV files. The warehouse uses orders, customers, order items, payments, products, sellers, category translations and reviews; geolocation is not required. The four sales inputs are:

| CSV | Key | Reason |
| --- | --- | --- |
| `olist_orders_dataset.csv` | `order_id` | Purchase time and order status |
| `olist_customers_dataset.csv` | `customer_id` | Buyer identifier and location |
| `olist_order_items_dataset.csv` | `order_id`, `order_item_id` | Merchandise and freight values |
| `olist_order_payments_dataset.csv` | `order_id`, `payment_sequential` | Payment records |

The original archive is included unchanged at `data/raw/Olist_Brazilian_Ecommerce_Original.zip` in the [complete demo ZIP](../README.md#1-download-and-extract-the-complete-demo). Do not extract or re-compress the inner archive. It is not tracked in the source-code download.

## Original file verification

- Size: 44,717,580 bytes.
- SHA-256: `967e41e04fc306fe604e2a693f488995a8b41e5047418f8a5c8e4abd6deca784`.

The script requires this exact ZIP so all data marts use the audited source.
Renaming the ZIP does not change the hash. Extracting and recompressing it does.
If Kaggle provides a different archive version, stop and review its contents
before changing the expected fingerprint. Do not remove the check just to bypass it.

## Findings already known from the project audit

| Finding | Warehouse handling |
| --- | --- |
| 775 orders have no item rows | Keep the order, leave unknown money missing and add a flag |
| 1 order has no payment rows | Keep it and flag the missing payment |
| 303 of 98,665 eligible orders differ by more than BRL 0.01 between payment and items plus freight | Report the difference; do not force totals to agree |
| 99,441 customer IDs represent 96,096 distinct buyer IDs | Count buyers using `customer_unique_id` |
| 252 buyers have multiple source locations | Keep source customer records; do not arbitrarily choose one latest address |
| Item and payment tables can both contain multiple rows per order | Aggregate each table by order before joining them |
| Early and late months are sparse | Use January 2017–August 2018 for the main trend view |

The pipeline implements these data-quality rules and preserves all original order dates.

The dataset is historical (2016–2018) and does not include cost of goods, inventory
levels or platform commission. Do not claim to calculate profit, inventory
requirements or the platform's actual revenue from these files.

## License

Credit Olist and the original source. Data license: [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/).
Check the original dataset page for the complete attribution and license terms.
