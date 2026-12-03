# End-to-end warehouse validation

Tested using the original archive whose SHA-256 is listed in DATA_SOURCE.md, Python 3.12, Psycopg 3.3.9 and PostgreSQL 17.12 on Linux. The whole pipeline completed twice; row counts and monetary totals remained equal to source.

- All 99,441 orders are retained in the fact and the dashboard view, each exactly once; foreign keys enforce date and customer references.
- All 112,650 item rows and 103,886 payment rows are represented in the aggregates. Source and warehouse totals match to the cent: merchandise BRL 13,591,643.70, freight BRL 2,251,909.54, payments BRL 16,008,872.12.
- The 775 orders without items and one order without payment remain in the fact with NULL for missing amounts. 303 out of 98,665 comparable orders differ by more than BRL 0.01, with maximum absolute difference BRL 182.81.
- A separate Python reconstruction from the original CSVs checked every exported order (all 99,441), dates, buyer IDs, states, all amounts, count fields, missing flags and mismatch flags. It also independently checked each monthly and state merchandise total and the aggregate delivered, repeat buyer and mismatch counts.
- Power BI project metadata was validated against official Microsoft PBIP/PBIR JSON schemas (20 definition files) and all visual field references were checked against the model. The report has not been opened in Windows Power BI Desktop; refresh and Save As PBIX are the remaining local checks. Do not claim validation of actual Power BI filter interactions until you run them.

The actual aggregate SQL results are in `docs/results/`. Run `python run_pipeline.py` to recreate them under `reports/`; then `python verify_results.py` independently checks the exported detail and aggregate totals against the exact original archive. The detailed CSV is generated locally and excluded from Git.
