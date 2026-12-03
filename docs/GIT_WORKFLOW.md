# Git workflow

Repository: `HellxAngel69/olist-sales-analytics`.

Stage 1 was reviewed and merged through pull request #1. The remaining TV1
milestones (warehouse, analytical queries, Power BI project and seminar
materials) are submitted together on `tv1-complete-sales` for owner review.

The project owner reviews the code, results and local Power BI refresh before
merging into `main`. Other members should use separate schemas and branches.

Commit source code, SQL, documentation and small aggregate results. Do not
commit raw data, detailed exports, generated reports, `config.ini`, imported
Power BI caches or passwords. The repository's .gitignore covers these files.
