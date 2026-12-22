"""Run the portfolio SQL and export its results.

Default: execute against credit_risk_db using .env.
--sqlite-preview: execute the same read-only queries against an in-memory copy
of the cleaned CSV. Preview output is explicitly labeled and is not a MySQL test.
"""

from __future__ import annotations

import argparse
import sqlite3
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine

from load_to_mysql import CSV_PATH, PROJECT_DIR, TABLE_NAME, database_url


SQL_PATH = PROJECT_DIR / "sql/analysis.sql"
EXPORT_DIR = PROJECT_DIR / "reports/exports"
INSIGHTS_PATH = PROJECT_DIR / "reports/sql_business_insights.md"

DASHBOARD_SQL = """
SELECT *,
       ROUND((bill_amount_apr_ntd + bill_amount_may_ntd + bill_amount_jun_ntd +
              bill_amount_jul_ntd + bill_amount_aug_ntd + bill_amount_sep_ntd) / 6.0, 2)
           AS avg_monthly_bill_ntd,
       ROUND((payment_amount_apr_ntd + payment_amount_may_ntd + payment_amount_jun_ntd +
              payment_amount_jul_ntd + payment_amount_aug_ntd + payment_amount_sep_ntd) / 6.0, 2)
           AS avg_monthly_payment_ntd
FROM credit_clients
ORDER BY customer_id
"""


def parse_queries(path: Path) -> list[tuple[str, str]]:
    """Parse named SELECT statements; comments label outputs but are not executed."""
    queries = []
    name = None
    parts = []
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if line.startswith("-- name: "):
            if name is not None or parts:
                raise ValueError("Each query must end with a semicolon before the next name.")
            name = line.removeprefix("-- name: ").strip()
        elif line.startswith("--") or not line:
            continue
        else:
            parts.append(raw_line)
            if line.endswith(";"):
                if name is None:
                    raise ValueError("SQL statement has no -- name: label.")
                sql = "\n".join(parts).removesuffix(";")
                if not sql.lstrip().upper().startswith(("SELECT", "WITH")):
                    raise ValueError(f"Only read-only SELECT or WITH queries are allowed: {name}")
                queries.append((name, sql))
                name, parts = None, []
    if name is not None or parts:
        raise ValueError("Last SQL query is incomplete.")
    if len(queries) < 15 or len({name for name, _ in queries}) != len(queries):
        raise ValueError("Expected at least 15 uniquely named queries.")
    return queries


def verify_database(connection) -> dict[str, int]:
    row = pd.read_sql_query(
        "SELECT COUNT(*) AS customers, COUNT(DISTINCT customer_id) AS unique_ids, "
        "SUM(default_payment_next_month) AS defaults, "
        "SUM(any_overdue_payment) AS overdue_customers, "
        "SUM(CASE WHEN any_overdue_payment = CASE WHEN "
        "payment_status_apr > 0 OR payment_status_may > 0 OR payment_status_jun > 0 OR "
        "payment_status_jul > 0 OR payment_status_aug > 0 OR payment_status_sep > 0 "
        "THEN 1 ELSE 0 END THEN 0 ELSE 1 END) AS overdue_flag_mismatches, "
        "SUM(CASE WHEN credit_limit_band = '100k_199k' THEN 1 ELSE 0 END) AS band_customers, "
        "SUM(CASE WHEN credit_limit_band = '100k_199k' THEN default_payment_next_month ELSE 0 END) AS band_defaults "
        "FROM credit_clients",
        connection,
    ).iloc[0]
    metrics = {key: int(value) for key, value in row.items()}
    expected = {"customers": 30_000, "unique_ids": 30_000, "defaults": 6_636,
                "overdue_customers": 10_069, "overdue_flag_mismatches": 0,
                "band_customers": 7_400, "band_defaults": 1_537}
    if metrics != expected:
        raise RuntimeError(f"Database metrics {metrics} differ from verified CSV metrics {expected}.")
    return metrics


def write_insights(results: dict[str, pd.DataFrame], source_label: str) -> None:
    """Write descriptive insights using numbers returned by the SQL queries."""
    overall = results["01_overall_metrics"].iloc[0]
    overdue = results["08_default_by_overdue_indicator"].set_index("overdue_group")
    age = results["04_default_by_age_group"]
    bands = results["05_default_by_credit_band"]
    bills = results["10_average_bill_and_payment"].set_index("outcome")
    trend = results["13_six_month_repayment_trends"].set_index("month_2005")
    high_age, low_age = age.iloc[0], age.iloc[-1]
    high_band, low_band = bands.iloc[0], bands.iloc[-1]
    overdue_yes, overdue_no = overdue.loc["any_overdue"], overdue.loc["none_overdue"]
    defaulted, not_defaulted = bills.loc["defaulted"], bills.loc["not_defaulted"]
    apr, sep = trend.loc["Apr"], trend.loc["Sep"]
    text = f"""# SQL Business Insights

Source of measurements: **{source_label}**. All values below came from executing `sql/analysis.sql`.

1. **Overall default:** {int(overall['defaults']):,} of {int(overall['customers']):,} customers defaulted, a rate of {overall['default_rate_pct']:.2f}%.
2. **Overdue history:** {int(overdue_yes['customers']):,} customers had at least one positive repayment status; their default rate was {overdue_yes['default_rate_pct']:.2f}%, versus {overdue_no['default_rate_pct']:.2f}% among {int(overdue_no['customers']):,} without one. The difference is {overdue_yes['default_rate_pct'] - overdue_no['default_rate_pct']:.2f} percentage points.
3. **Credit limit bands:** The highest observed default rate was {high_band['default_rate_pct']:.2f}% in `{high_band['credit_limit_band']}` ({int(high_band['customers']):,} customers). The lowest was {low_band['default_rate_pct']:.2f}% in `{low_band['credit_limit_band']}` ({int(low_band['customers']):,} customers).
4. **Age groups:** The highest observed rate was {high_age['default_rate_pct']:.2f}% for `{high_age['age_group']}` ({int(high_age['customers']):,} customers); the lowest was {low_age['default_rate_pct']:.2f}% for `{low_age['age_group']}` ({int(low_age['customers']):,} customers).
5. **Payments and outcomes:** Defaulted customers had an average monthly payment of {defaulted['avg_monthly_payment_ntd']:,.2f} NTD across the six recorded months, compared with {not_defaulted['avg_monthly_payment_ntd']:,.2f} NTD for non-defaulted customers. Average monthly bills were {defaulted['avg_monthly_bill_ntd']:,.2f} and {not_defaulted['avg_monthly_bill_ntd']:,.2f} NTD, respectively.
6. **Monthly overdue share:** {apr['overdue_share_pct']:.2f}% of customer-month records had a positive repayment status in April 2005, compared with {sep['overdue_share_pct']:.2f}% in September 2005. These are monthly cross-sections of the same 30,000 customers.

## Limitations

- This is an observational dataset of credit card clients in Taiwan in 2005; the results are not representative of current populations or other markets.
- The target is next-month default, and the six repayment-status columns cover April–September 2005. Associations do not establish causation or justify individual lending decisions.
- Demographic group comparisons can reflect confounding and unequal group sizes. Small category codes and undocumented values should not be given invented meanings.
- Age and credit limit bands are analyst-defined. Changing boundaries can change segment rates.
"""
    INSIGHTS_PATH.write_text(text, encoding="utf-8")


def run(connection, source_label: str, subdirectory: str) -> None:
    metrics = verify_database(connection)
    results = {}
    for name, query in parse_queries(SQL_PATH):
        frame = pd.read_sql_query(query, connection)
        if frame.empty:
            raise RuntimeError(f"Query {name} returned no rows; no exports were written.")
        results[name] = frame
    dashboard = pd.read_sql_query(DASHBOARD_SQL, connection)
    if len(dashboard) != metrics["customers"] or dashboard["customer_id"].duplicated().any():
        raise RuntimeError("Customer dashboard export failed its row or ID check.")

    destination = EXPORT_DIR / subdirectory
    destination.mkdir(parents=True, exist_ok=True)
    for name, frame in results.items():
        frame.to_csv(destination / f"{name}.csv", index=False)
    dashboard.to_csv(destination / "customer_dashboard.csv", index=False)
    write_insights(results, source_label)
    print(f"Validation passed: {metrics}")
    print(f"Executed {len(results)} SQL queries; exported results to {destination}")
    print(f"Customer dashboard rows: {len(dashboard):,}")
    print(f"Insights: {INSIGHTS_PATH}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sqlite-preview", action="store_true", help="Run against an in-memory CSV copy, not MySQL")
    args = parser.parse_args()
    if args.sqlite_preview:
        if not CSV_PATH.is_file():
            raise FileNotFoundError(CSV_PATH)
        with sqlite3.connect(":memory:") as connection:
            pd.read_csv(CSV_PATH).to_sql(TABLE_NAME, connection, index=False)
            run(connection, "SQLite preview loaded from the cleaned CSV; MySQL execution pending", "sqlite_preview")
    else:
        engine = create_engine(database_url(), pool_pre_ping=True, connect_args={"connect_timeout": 5})
        try:
            with engine.connect() as connection:
                run(connection, "MySQL credit_risk_db.credit_clients", "mysql")
        finally:
            engine.dispose()


if __name__ == "__main__":
    main()
