"""Clean the UCI Default of Credit Card Clients workbook.

Run with the portfolio virtual environment:
    ../.venv/bin/python src/data_cleaning.py

The source columns and target are preserved in meaning. Unusual category codes are
reported, not guessed or silently replaced.
"""

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parents[1]
DEFAULT_INPUT = PROJECT_DIR / "data/raw/default of credit card clients.xls"
DEFAULT_OUTPUT = PROJECT_DIR / "data/processed/credit_clients_cleaned.csv"
DEFAULT_REPORT = PROJECT_DIR / "reports/data_quality_report.md"
SOURCE_URL = "https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients"

MONTHS = ("sep", "aug", "jul", "jun", "may", "apr")
PAYMENT_SOURCE = ("PAY_0", "PAY_2", "PAY_3", "PAY_4", "PAY_5", "PAY_6")
TARGET = "default_payment_next_month"

COLUMN_NAMES = {
    "ID": "customer_id",
    "LIMIT_BAL": "credit_limit_ntd",
    "SEX": "sex_code",
    "EDUCATION": "education_code",
    "MARRIAGE": "marital_status_code",
    "AGE": "age_years",
    "default payment next month": TARGET,
}
for source, month in zip(PAYMENT_SOURCE, MONTHS, strict=True):
    COLUMN_NAMES[source] = f"payment_status_{month}"
for index, month in enumerate(MONTHS, start=1):
    COLUMN_NAMES[f"BILL_AMT{index}"] = f"bill_amount_{month}_ntd"
    COLUMN_NAMES[f"PAY_AMT{index}"] = f"payment_amount_{month}_ntd"

DESCRIPTIONS = {
    "customer_id": "Customer identifier in the source workbook.",
    "credit_limit_ntd": "Granted credit limit in New Taiwan dollars (NTD).",
    "sex_code": "Source sex code: 1 = male, 2 = female.",
    "education_code": "Source education code: 1 = graduate school, 2 = university, 3 = high school, 4 = other; additional codes are reported.",
    "marital_status_code": "Source marital status code: 1 = married, 2 = single, 3 = other; additional codes are reported.",
    "age_years": "Customer age in years.",
    TARGET: "Original binary target: 1 = default next month, 0 = no default next month.",
    "age_group": "Derived age band: under 25, 25–34, 35–44, 45–54, 55–64, or 65+.",
    "credit_limit_band": "Derived NTD credit limit band: under 50k, 50k–99k, 100k–199k, 200k–499k, or 500k+.",
    "any_overdue_payment": "Derived indicator: 1 if any April–September repayment status is greater than zero (observed codes 1–8); -2, -1, and 0 do not count. Otherwise 0.",
}
for month in MONTHS:
    DESCRIPTIONS[f"payment_status_{month}"] = (
        f"Source repayment status for {month.title()} 2005; positive codes indicate delay."
    )
    DESCRIPTIONS[f"bill_amount_{month}_ntd"] = (
        f"Bill statement amount for {month.title()} 2005 in NTD."
    )
    DESCRIPTIONS[f"payment_amount_{month}_ntd"] = (
        f"Previous payment amount for {month.title()} 2005 in NTD."
    )

DOCUMENTED_CODES = {
    "sex_code": {1, 2},
    "education_code": {1, 2, 3, 4},
    "marital_status_code": {1, 2, 3},
}
for month in MONTHS:
    DOCUMENTED_CODES[f"payment_status_{month}"] = {-1, *range(1, 10)}


def read_workbook(path: Path) -> pd.DataFrame:
    """Read the second Excel row, which contains the actual source column names."""
    if not path.is_file():
        raise FileNotFoundError(f"Original workbook not found: {path}")
    frame = pd.read_excel(path, header=1, engine="xlrd")
    actual, expected = set(frame.columns), set(COLUMN_NAMES)
    if actual != expected or len(frame.columns) != len(COLUMN_NAMES):
        raise ValueError(
            "Unexpected workbook columns. "
            f"Missing: {sorted(expected - actual)}; extra: {sorted(actual - expected)}"
        )
    return frame


def validate_source(frame: pd.DataFrame) -> None:
    """Fail on invalid identity, target, or numeric values rather than altering them."""
    if frame.empty:
        raise ValueError("The workbook has no customer rows.")
    for column in frame:
        if frame[column].isna().any():
            # Missing feature values are reported; missing identity or target is fatal.
            if column in {"ID", "default payment next month"}:
                raise ValueError(f"Required column {column!r} contains missing values.")
        non_null = frame[column].dropna()
        numeric = pd.to_numeric(non_null, errors="raise")
        if (numeric % 1 != 0).any():
            raise ValueError(f"Column {column!r} contains non-integer values.")
    if (frame["ID"] <= 0).any() or frame["ID"].duplicated().any():
        raise ValueError("Customer IDs must be positive and unique.")
    if not frame["default payment next month"].isin([0, 1]).all():
        raise ValueError("The target must contain only 0 and 1.")
    if (frame["AGE"].dropna() <= 0).any():
        raise ValueError("Age must be positive where present.")
    if (frame["LIMIT_BAL"].dropna() < 0).any():
        raise ValueError("Credit limit cannot be negative.")


def clean(frame: pd.DataFrame) -> pd.DataFrame:
    """Rename source fields and add three transparent analytical features."""
    cleaned = frame.rename(columns=COLUMN_NAMES).copy()
    cleaned["age_group"] = pd.cut(
        cleaned["age_years"],
        bins=[0, 24, 34, 44, 54, 64, float("inf")],
        labels=["under_25", "25_34", "35_44", "45_54", "55_64", "65_plus"],
    )
    cleaned["credit_limit_band"] = pd.cut(
        cleaned["credit_limit_ntd"],
        bins=[-1, 49_999, 99_999, 199_999, 499_999, float("inf")],
        labels=["under_50k", "50k_99k", "100k_199k", "200k_499k", "500k_plus"],
    )
    status_columns = [f"payment_status_{month}" for month in MONTHS]
    cleaned["any_overdue_payment"] = cleaned[status_columns].gt(0).any(axis=1).astype(int)
    if not cleaned[TARGET].equals(frame["default payment next month"]):
        raise AssertionError("The original target changed during cleaning.")
    return cleaned


def unusual_category_counts(frame: pd.DataFrame) -> dict[str, dict[int, int]]:
    """Count observed codes outside UCI's documented categories."""
    results = {}
    for column, documented in DOCUMENTED_CODES.items():
        counts = frame.loc[~frame[column].isin(documented) & frame[column].notna(), column]
        if not counts.empty:
            results[column] = {int(code): int(count) for code, count in counts.value_counts().sort_index().items()}
    return results


def make_report(source: pd.DataFrame, cleaned: pd.DataFrame, input_path: Path) -> str:
    """Build a Markdown report from measured values only."""
    digest = hashlib.sha256(input_path.read_bytes()).hexdigest()
    default_count = int(cleaned[TARGET].sum())
    default_rate = default_count / len(cleaned)
    unusual = unusual_category_counts(cleaned)
    lines = [
        "# Credit Clients Data Quality Report",
        "",
        f"Source: [UCI Default of Credit Card Clients]({SOURCE_URL})",
        f"Original workbook: `{input_path.relative_to(PROJECT_DIR)}`",
        f"Workbook SHA-256: `{digest}`",
        "Citation: Yeh, I. (2009). *Default of Credit Card Clients* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C55S3H",
        "License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).",
        "",
        "## Row counts and validation",
        "",
        f"- Original rows: **{len(source):,}**",
        f"- Cleaned rows: **{len(cleaned):,}**",
        f"- Original columns: **{len(source.columns)}**; cleaned columns: **{len(cleaned.columns)}**",
        f"- Duplicate full records in source: **{int(source.duplicated().sum()):,}**",
        f"- Duplicate customer IDs in source: **{int(source['ID'].duplicated().sum()):,}**",
        f"- Duplicate full records in cleaned data: **{int(cleaned.duplicated().sum()):,}**",
        f"- Customer ID range: **{int(cleaned['customer_id'].min()):,}–{int(cleaned['customer_id'].max()):,}**",
        f"- Default count: **{default_count:,}**; non-default count: **{len(cleaned) - default_count:,}**",
        f"- Default rate: **{default_rate:.2%}**",
        "- Validation: IDs are positive and unique; target contains only 0 and 1; source target values are unchanged.",
        "",
        "## Missing values",
        "",
        "| Cleaned column | Original missing | Cleaned missing |",
        "|---|---:|---:|",
    ]
    for source_name, cleaned_name in COLUMN_NAMES.items():
        lines.append(
            f"| `{cleaned_name}` | {int(source[source_name].isna().sum()):,} | {int(cleaned[cleaned_name].isna().sum()):,} |"
        )
    for derived in ("age_group", "credit_limit_band", "any_overdue_payment"):
        lines.append(f"| `{derived}` | — | {int(cleaned[derived].isna().sum()):,} |")
    lines += [
        "",
        "## Unusual categorical values",
        "",
        "Codes outside the categories documented on the UCI page are listed below. They were retained as source values; their meaning was not guessed.",
        "",
        "| Column | Code | Rows |",
        "|---|---:|---:|",
    ]
    if unusual:
        for column, counts in unusual.items():
            for code, count in counts.items():
                lines.append(f"| `{column}` | {code} | {count:,} |")
    else:
        lines.append("| None | — | 0 |")
    lines += [
        "",
        "## Cleaning decisions",
        "",
        "1. Read the workbook's second row as column headers; the first row contains X/Y labels.",
        "2. Rename all original fields to descriptive snake_case names. No original source field or customer row is removed.",
        "3. Stop with an error if IDs, target values, or numeric fields fail validation. Do not silently coerce or impute values.",
        "4. Retain unusual categorical codes unchanged and report their frequencies.",
        "5. Create age groups using boundaries 25, 35, 45, 55, and 65 years.",
        "6. Create credit limit bands using boundaries 50k, 100k, 200k, and 500k NTD.",
        "7. Set `any_overdue_payment` to 1 when any April–September repayment status is greater than zero (observed codes 1–8); codes -2, -1, and 0 do not count.",
        "8. Preserve the original binary target as `default_payment_next_month`; do not derive or recode it.",
        "",
        "## Column descriptions",
        "",
        "| Column | Description |",
        "|---|---|",
    ]
    for column in cleaned:
        lines.append(f"| `{column}` | {DESCRIPTIONS[column]} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT, help="Original UCI .xls workbook")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT, help="Cleaned CSV destination")
    parser.add_argument("--report", type=Path, default=DEFAULT_REPORT, help="Markdown quality report")
    args = parser.parse_args()

    source = read_workbook(args.input)
    validate_source(source)
    cleaned = clean(source)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    cleaned.to_csv(args.output, index=False)

    # Reopen the deliverable to catch write or parsing mistakes before reporting success.
    exported = pd.read_csv(args.output)
    if exported.shape != cleaned.shape or not exported[TARGET].equals(cleaned[TARGET]):
        raise AssertionError("Exported CSV failed row, column, or target verification.")
    if exported["customer_id"].duplicated().any():
        raise AssertionError("Exported CSV contains duplicate customer IDs.")

    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(make_report(source, cleaned, args.input), encoding="utf-8")
    print(f"Original: {len(source):,} rows, {len(source.columns)} columns")
    print(f"Cleaned:  {len(cleaned):,} rows, {len(cleaned.columns)} columns")
    print(f"Default rate: {cleaned[TARGET].mean():.2%}")
    print(f"Cleaned CSV: {args.output}")
    print(f"Quality report: {args.report}")


if __name__ == "__main__":
    main()
