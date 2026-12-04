# Git workflow

Repository: `HellxAngel69/olist-sales-analytics`.

TV1 stages were reviewed and merged through pull requests #1 and #2.
TV3 integration is submitted separately on `integrate-tv3-service`. The owner
reviews the result and refreshes the Power BI project before merging into
`main`. TV2 is not included in this integration.

Each module owns its schema. Commit source code, SQL, documentation, editable
Power BI project definitions and small aggregate results. Do not commit raw
data, detailed exports, generated reports, `config.ini`, `.env`, passwords,
virtual environments, imported Power BI caches or PBIX files.
