# Data Dictionary

This dictionary reflects the actual `data/processed/credit_clients_cleaned.csv` fields. The file has 30,000 customer rows and 28 columns. Units and category codes are preserved from the UCI Default of Credit Card Clients data unless the field is explicitly marked derived. The target is `default_payment_next_month`.

| Field | Type | Meaning / values |
|---|---|---|
| `customer_id` | Integer | Source customer identifier; positive and unique in this dataset. Excluded from model predictors. |
| `credit_limit_ntd` | Integer, NTD | Granted credit limit in New Taiwan dollars. |
| `sex_code` | Integer category | Source code 1 = male, 2 = female. It records the dataset’s sex category, not gender identity. |
| `education_code` | Integer category | Documented source codes: 1 graduate school, 2 university, 3 high school, 4 other. Codes 0, 5, and 6 occur and are retained without inferred meaning. |
| `marital_status_code` | Integer category | Documented source codes: 1 married, 2 single, 3 other. Code 0 occurs and is retained without inferred meaning. |
| `age_years` | Integer, years | Customer age. |
| `payment_status_sep` | Integer category | September 2005 repayment status. Positive codes indicate delay; original category codes are kept. |
| `payment_status_aug` | Integer category | August 2005 repayment status. Positive codes indicate delay; original category codes are kept. |
| `payment_status_jul` | Integer category | July 2005 repayment status. Positive codes indicate delay; original category codes are kept. |
| `payment_status_jun` | Integer category | June 2005 repayment status. Positive codes indicate delay; original category codes are kept. |
| `payment_status_may` | Integer category | May 2005 repayment status. Positive codes indicate delay; original category codes are kept. |
| `payment_status_apr` | Integer category | April 2005 repayment status. Positive codes indicate delay; original category codes are kept. |
| `bill_amount_sep_ntd` | Integer, NTD | September 2005 bill statement amount. |
| `bill_amount_aug_ntd` | Integer, NTD | August 2005 bill statement amount. |
| `bill_amount_jul_ntd` | Integer, NTD | July 2005 bill statement amount. |
| `bill_amount_jun_ntd` | Integer, NTD | June 2005 bill statement amount. |
| `bill_amount_may_ntd` | Integer, NTD | May 2005 bill statement amount. |
| `bill_amount_apr_ntd` | Integer, NTD | April 2005 bill statement amount. |
| `payment_amount_sep_ntd` | Integer, NTD | September 2005 previous payment amount. |
| `payment_amount_aug_ntd` | Integer, NTD | August 2005 previous payment amount. |
| `payment_amount_jul_ntd` | Integer, NTD | July 2005 previous payment amount. |
| `payment_amount_jun_ntd` | Integer, NTD | June 2005 previous payment amount. |
| `payment_amount_may_ntd` | Integer, NTD | May 2005 previous payment amount. |
| `payment_amount_apr_ntd` | Integer, NTD | April 2005 previous payment amount. |
| `default_payment_next_month` | Binary integer | Original target: 1 = default next month, 0 = no default next month. |
| `age_group` | Category, derived | `under_25`, `25_34`, `35_44`, `45_54`, `55_64`, `65_plus`; boundaries are 25, 35, 45, 55, and 65 years. |
| `credit_limit_band` | Category, derived | `under_50k`, `50k_99k`, `100k_199k`, `200k_499k`, `500k_plus`; boundaries are NT$50k, 100k, 200k, and 500k. |
| `any_overdue_payment` | Binary integer, derived | 1 if at least one April–September 2005 status (`payment_status_apr`, `payment_status_may`, `payment_status_jun`, `payment_status_jul`, `payment_status_aug`, or `payment_status_sep`) is greater than zero. Observed positive codes are `1`–`8`; `9` would count but is absent. Codes `-2`, `-1`, and `0` do not count. Otherwise 0. This is a historical flag, not a count, severity measure, or the next-month target. |

The source has some category codes not explained in its field notes. Those values remain unchanged; see [the data quality report](../reports/data_quality_report.md) for measured frequencies. In particular, repayment status values of `-2`, `-1`, and `0` should be displayed as codes unless a source definition is explicitly included.
