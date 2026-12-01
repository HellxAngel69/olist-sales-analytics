# Changelog

## Stage 1 PostgreSQL — submitted for review

- Prepared Member 1's independent sales and customer module.
- Switched the initial local SQLite draft to PostgreSQL in schema sales.
- Added a single Python entry point and one dependency, Psycopg.
- Added password prompting and an ignored local configuration file.
- Added transactional COPY loads for the four original Olist CSVs.
- Added row-count, key, date-format, exact money and relationship checks.
- Preserved source values and blanks without analytical transformations.
- Added English project documentation and a Vietnamese walkthrough.
- Excluded source ZIPs, local settings and generated files from Git.

Dimensions, FactOrders, analytical SQL and Power BI belong to later stages.
