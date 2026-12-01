# PostgreSQL Stage 1 validation

The staging loader was tested on the complete original Olist archive identified
in `DATA_SOURCE.md`, using a real isolated PostgreSQL server.

Environment: Python 3.12.14, PostgreSQL 17.12 on Linux, Psycopg 3.3.9.
The code targets Python 3.10+. The Windows installer and the owner's local
PostgreSQL installation and password have not been tested in this environment.

| Check | Observed result |
| --- | --- |
| Initial PostgreSQL load | Four sales staging tables, 415,418 total rows |
| Rerun | Identical row counts and JSON; no appended duplicates |
| Source keys | No blank keys or duplicate key groups in four tables |
| Relationships | Zero orphan rows across three relationships used by Member 1 |
| Merchandise total | BRL 13,591,643.70, unchanged between CSV and PostgreSQL |
| Freight total | BRL 2,251,909.54, unchanged between CSV and PostgreSQL |
| Payment total | BRL 16,008,872.12, unchanged between CSV and PostgreSQL |
| Source formatting | Leading zeros and blank optional dates preserved |
| Buyer identity | 99,441 customer IDs and 96,096 distinct buyer IDs preserved |
| Column types | All staging columns remain PostgreSQL text |
| Failed validation after loading | Previous test marker value restored by rollback; prior JSON unchanged |
| Wrong original archive | Rejected before loading; prior table counts preserved |
| Isolation from another member | A sentinel table and its row in schema catalog remained unchanged |
| Inspection SQL | All five statements executed with expected counts |
| Command line | Script succeeded from another working directory with an explicit config path |

`stage1_checks_example.json` contains the generated report from the verified
PostgreSQL run. Local runs write their own file under `reports/`.

These results cover source loading and structural validation. They do not mean
business anomalies were cleaned, dimensions and FactOrders were implemented,
or the Power BI dashboard was completed. See `DATA_SOURCE.md` for the known
business issues and the next stage's handling rules.
