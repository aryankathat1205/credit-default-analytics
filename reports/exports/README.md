# SQL exports

`mysql/` contains aggregate result CSVs from the 16 queries in [`sql/analysis.sql`](../../sql/analysis.sql). The query definitions and business purposes are documented in the [project README](../../README.md#sql-query-catalog).

Customer-level data is generated locally as `mysql/customer_dashboard.csv` for Power BI and is excluded from Git. It contains no credentials, but it is not included because it has one row per customer. Raw and processed datasets are also kept outside the public repository.
