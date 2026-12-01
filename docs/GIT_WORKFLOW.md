# Git workflow

Repository: `HellxAngel69/olist-sales-analytics` (private).

## Review one milestone at a time

| Stage | Branch | Proposed commit |
| --- | --- | --- |
| 1 | `stage-1-postgresql` | `feat: add PostgreSQL staging load and validation` |
| 2 | `stage-2-warehouse` | `feat: build sales dimensions and order fact` |
| 3 | `stage-3-analysis` | `feat: add sales analysis queries and BI exports` |
| 4 | `stage-4-presentation` | `docs: add dashboard findings and seminar materials` |

Each implementation stage is committed on its own branch and submitted as a
draft pull request. The project owner reviews the code, checks and instructions
before it is merged into `main`. Connecting GitHub does not approve a merge.

Only the minimal project introduction is bootstrapped directly on `main`
so an initially empty repository has a base for reviewing Stage 1.

Commit code, SQL, documentation and small aggregate examples. Do not commit raw
data, database exports, generated reports, local config.ini or passwords.
The included .gitignore covers these files. No API token is needed in project code.
