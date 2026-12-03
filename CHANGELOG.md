# Changelog

## Stage 1 PostgreSQL — merged

- Prepared Member 1's independent sales and customer module.
- Switched the initial local SQLite draft to PostgreSQL in schema sales.
- Added a single Python entry point and one dependency, Psycopg.
- Added password prompting and an ignored local configuration file.
- Added transactional COPY loads for the four original Olist CSVs.
- Added row-count, key, date-format, exact money and relationship checks.
- Preserved source values and blanks without analytical transformations.
- Added English project documentation and a Vietnamese walkthrough.
- Excluded source ZIPs, local settings and generated files from Git.

## Stages 2–4 — sales and customer module

- Added the order-grain star schema, separate item/payment aggregates and missing-data flags.
- Added a single-command pipeline, five queries, reconciliation checks and local report exports.
- Added a version-controlled Power BI Project and a Windows refresh/Save As guide.
- Added actual query results and seminar slides/report; Desktop rendering and PBIX save remain to be verified on Windows.
