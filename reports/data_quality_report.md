# Credit Clients Data Quality Report

Source: [UCI Default of Credit Card Clients](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients)
Original workbook: `data/raw/default of credit card clients.xls`
Workbook SHA-256: `30c6be3abd8dcfd3e6096c828bad8c2f011238620f5369220bd60cfc82700933`
Citation: Yeh, I. (2009). *Default of Credit Card Clients* [Dataset]. UCI Machine Learning Repository. https://doi.org/10.24432/C55S3H
License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

## Row counts and validation

- Original rows: **30,000**
- Cleaned rows: **30,000**
- Original columns: **25**; cleaned columns: **28**
- Duplicate full records in source: **0**
- Duplicate customer IDs in source: **0**
- Duplicate full records in cleaned data: **0**
- Customer ID range: **1–30,000**
- Default count: **6,636**; non-default count: **23,364**
- Default rate: **22.12%**
- Validation: IDs are positive and unique; target contains only 0 and 1; source target values are unchanged.

## Missing values

| Cleaned column | Original missing | Cleaned missing |
|---|---:|---:|
| `customer_id` | 0 | 0 |
| `credit_limit_ntd` | 0 | 0 |
| `sex_code` | 0 | 0 |
| `education_code` | 0 | 0 |
| `marital_status_code` | 0 | 0 |
| `age_years` | 0 | 0 |
| `default_payment_next_month` | 0 | 0 |
| `payment_status_sep` | 0 | 0 |
| `payment_status_aug` | 0 | 0 |
| `payment_status_jul` | 0 | 0 |
| `payment_status_jun` | 0 | 0 |
| `payment_status_may` | 0 | 0 |
| `payment_status_apr` | 0 | 0 |
| `bill_amount_sep_ntd` | 0 | 0 |
| `payment_amount_sep_ntd` | 0 | 0 |
| `bill_amount_aug_ntd` | 0 | 0 |
| `payment_amount_aug_ntd` | 0 | 0 |
| `bill_amount_jul_ntd` | 0 | 0 |
| `payment_amount_jul_ntd` | 0 | 0 |
| `bill_amount_jun_ntd` | 0 | 0 |
| `payment_amount_jun_ntd` | 0 | 0 |
| `bill_amount_may_ntd` | 0 | 0 |
| `payment_amount_may_ntd` | 0 | 0 |
| `bill_amount_apr_ntd` | 0 | 0 |
| `payment_amount_apr_ntd` | 0 | 0 |
| `age_group` | — | 0 |
| `credit_limit_band` | — | 0 |
| `any_overdue_payment` | — | 0 |

## Unusual categorical values

Codes outside the categories documented on the UCI page are listed below. They were retained as source values; their meaning was not guessed.

| Column | Code | Rows |
|---|---:|---:|
| `education_code` | 0 | 14 |
| `education_code` | 5 | 280 |
| `education_code` | 6 | 51 |
| `marital_status_code` | 0 | 54 |
| `payment_status_sep` | -2 | 2,759 |
| `payment_status_sep` | 0 | 14,737 |
| `payment_status_aug` | -2 | 3,782 |
| `payment_status_aug` | 0 | 15,730 |
| `payment_status_jul` | -2 | 4,085 |
| `payment_status_jul` | 0 | 15,764 |
| `payment_status_jun` | -2 | 4,348 |
| `payment_status_jun` | 0 | 16,455 |
| `payment_status_may` | -2 | 4,546 |
| `payment_status_may` | 0 | 16,947 |
| `payment_status_apr` | -2 | 4,895 |
| `payment_status_apr` | 0 | 16,286 |

## Cleaning decisions

1. Read the workbook's second row as column headers; the first row contains X/Y labels.
2. Rename all original fields to descriptive snake_case names. No original source field or customer row is removed.
3. Stop with an error if IDs, target values, or numeric fields fail validation. Do not silently coerce or impute values.
4. Retain unusual categorical codes unchanged and report their frequencies.
5. Create age groups using boundaries 25, 35, 45, 55, and 65 years.
6. Create credit limit bands using boundaries 50k, 100k, 200k, and 500k NTD.
7. Set `any_overdue_payment` to 1 when any April–September repayment status is greater than zero (observed codes 1–8); codes -2, -1, and 0 do not count.
8. Preserve the original binary target as `default_payment_next_month`; do not derive or recode it.

## Column descriptions

| Column | Description |
|---|---|
| `customer_id` | Customer identifier in the source workbook. |
| `credit_limit_ntd` | Granted credit limit in New Taiwan dollars (NTD). |
| `sex_code` | Source sex code: 1 = male, 2 = female. |
| `education_code` | Source education code: 1 = graduate school, 2 = university, 3 = high school, 4 = other; additional codes are reported. |
| `marital_status_code` | Source marital status code: 1 = married, 2 = single, 3 = other; additional codes are reported. |
| `age_years` | Customer age in years. |
| `payment_status_sep` | Source repayment status for Sep 2005; positive codes indicate delay. |
| `payment_status_aug` | Source repayment status for Aug 2005; positive codes indicate delay. |
| `payment_status_jul` | Source repayment status for Jul 2005; positive codes indicate delay. |
| `payment_status_jun` | Source repayment status for Jun 2005; positive codes indicate delay. |
| `payment_status_may` | Source repayment status for May 2005; positive codes indicate delay. |
| `payment_status_apr` | Source repayment status for Apr 2005; positive codes indicate delay. |
| `bill_amount_sep_ntd` | Bill statement amount for Sep 2005 in NTD. |
| `bill_amount_aug_ntd` | Bill statement amount for Aug 2005 in NTD. |
| `bill_amount_jul_ntd` | Bill statement amount for Jul 2005 in NTD. |
| `bill_amount_jun_ntd` | Bill statement amount for Jun 2005 in NTD. |
| `bill_amount_may_ntd` | Bill statement amount for May 2005 in NTD. |
| `bill_amount_apr_ntd` | Bill statement amount for Apr 2005 in NTD. |
| `payment_amount_sep_ntd` | Previous payment amount for Sep 2005 in NTD. |
| `payment_amount_aug_ntd` | Previous payment amount for Aug 2005 in NTD. |
| `payment_amount_jul_ntd` | Previous payment amount for Jul 2005 in NTD. |
| `payment_amount_jun_ntd` | Previous payment amount for Jun 2005 in NTD. |
| `payment_amount_may_ntd` | Previous payment amount for May 2005 in NTD. |
| `payment_amount_apr_ntd` | Previous payment amount for Apr 2005 in NTD. |
| `default_payment_next_month` | Original binary target: 1 = default next month, 0 = no default next month. |
| `age_group` | Derived age band: under 25, 25–34, 35–44, 45–54, 55–64, or 65+. |
| `credit_limit_band` | Derived NTD credit limit band: under 50k, 50k–99k, 100k–199k, 200k–499k, or 500k+. |
| `any_overdue_payment` | Derived indicator: 1 if any April–September repayment status is greater than zero (observed codes 1–8); -2, -1, and 0 do not count. Otherwise 0. |
