# Service warehouse validation

Tested using the audited Olist ZIP, Python 3.12, pandas 2.2.3, Psycopg 3.3.9
and PostgreSQL 17.12 in an isolated Linux database.

- Service standalone load succeeded before the sales schema existed.
- The earlier sales/service integration succeeded twice. Both order-grain facts retain 99,441 unique orders,
  with zero mismatches by order ID, customer ID, purchase date and status.
- A test record in the unrelated catalog schema remained unchanged.
- Source review count equals 99,224; full late delivery rate equals 6.7731%.
- The independent service verifier passed all 99,441 fact records and 99,441
  customer records, including raw chronology, chosen review, flags, durations
  to four decimal places and text ZIP prefixes.
- All 57 rows of the four service SQL exports (27, 20, 2, 8) matched
  the regenerated query results exactly. The sales independent CSV audit passed.
- The original service PBIX cache contains 99,441 fact rows, 99,441 customers,
  774 dates, three data imports from `olist_dw.service`, two active many-to-one
  relationships and nine DAX measures. Its valid-delivery counts and rate
  agree with the warehouse; its editable report layout and model definitions
  are included without the cache. Visual field references were checked. Six\n  project/page metadata files passed their public JSON schemas; the original\n  Desktop-generated report/visual definitions use schema versions 3.4.0/2.15.0\n  whose public schema URLs returned HTTP 404, so those versions were preserved\n  rather than downgraded. No Desktop rendering claim is made.
- Windows Power BI Desktop rendering, Refresh, slicer interactions and PBIX
  save remain local checks. The original submitted PBIX is a fallback.

The standalone service audit runs automatically before each load commits.
For an independent record-by-record reconciliation, run
`python service/verify_service.py` after loading the service schema.

## Windows rehearsal

The updated Service report and its TMDL semantic model were saved from Power BI Desktop during the group rehearsal. Khoa reported completing the Service and Catalog walkthroughs. Git tracks the report definitions only, not the imported data cache or a local PBIX copy. Use the README to verify Refresh and the saved fallback on any other Windows computer.
