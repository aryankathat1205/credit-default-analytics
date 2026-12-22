# Credit Card Default & Risk Analysis

An end-to-end data analytics portfolio project built with the UCI **Default of Credit Card Clients** dataset. It examines next-month default patterns through reproducible data preparation, 16 SQL analyses, a two-page Power BI report, and a Logistic Regression baseline.

## Business question

How do repayment history, credit limits, and customer characteristics relate to next-month credit card default in this historical dataset? The analysis is descriptive; group differences do not establish causation or support individual lending decisions.

## Verified findings

| Measure | Result |
|---|---:|
| Customers | 30,000 |
| Next-month defaults | 6,636 (22.12%) |
| Customers with at least one positive repayment-delay status, Apr–Sep | 10,069 |
| Mean credit limit | NT$167,484.32 |
| Duplicate customer IDs | 0 |
| Default rate with positive delay history | 42.73% |
| Default rate without positive delay history | 11.71% |

Customers with positive delay history had a 31.02 percentage-point higher observed default rate. The highest observed rate among credit-limit bands was 36.07% for `under_50k` (4,311 customers); the lowest was 11.21% for `500k_plus` (928 customers). Full measured findings and limitations are in [SQL business insights](reports/sql_business_insights.md).

## Dashboard

The supplied captures show the Executive Risk Overview and Customer Risk Analysis pages. They are static screenshots and do not demonstrate current report interaction or data-source status.

### Executive Risk Overview

![Executive Risk Overview](screenshots/executive-risk-overview.jpg)

### Customer Risk Analysis

![Customer Risk Analysis](screenshots/customer-risk-analysis.jpg)

## Methods and results

### Data preparation

The source workbook contains 30,000 rows and 25 original fields. The cleaning script renames source fields, validates positive unique IDs and the binary target, reports missing and unusual categorical values, and derives `age_group`, `credit_limit_band`, and `any_overdue_payment`. It retains the original target and all customer rows. The overdue indicator is 1 when any repayment-status code from April through September 2005 is positive. See the [data quality report](reports/data_quality_report.md) and [data dictionary](docs/data_dictionary.md).

### SQL analysis

The MySQL schema and 16 business queries cover portfolio totals, default rates by age, credit limit, education and marital-status codes, repayment status, overdue history, bill and payment averages, monthly trends, segment rankings, and combined risk groups. The queries use aggregation, conditional logic, CTEs, and window functions. No unsupported joins or causal interpretations are used. See [sql/analysis.sql](sql/analysis.sql), [schema](sql/schema.sql), and the [query catalog](#sql-query-catalog).

The project owner reported that the SQL script was executed locally on 2026-12-23: 30,000 customers, 30,000 unique IDs, 6,636 defaults, 10,069 customers with overdue history, and all 16 queries completed. Aggregate exports and the insights report were regenerated in that run. This repository publication did not rerun MySQL.

### Logistic Regression

The model uses a stratified 80:20 train/test split (`random_state=42`) and a scikit-learn Pipeline that fits preprocessing on the training rows only. Customer IDs, the target, and derived duplicate fields are excluded. A majority-class baseline is evaluated on the same split.

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| Majority-class baseline | 0.7788 | 0.0000 | 0.0000 | 0.0000 | 0.5000 |
| Logistic Regression | 0.8168 | 0.6615 | 0.3519 | 0.4594 | 0.7583 |

At the 0.50 threshold, the model found 467 of 1,327 test-set defaults and missed 860. Class imbalance makes accuracy alone incomplete. The data represents Taiwan in 2005; validation is a random split within that dataset, not temporal or external validation. Predicted probabilities are not calibrated, demographic checks are exploratory, and this educational model is not suitable for lending decisions. See [model evaluation](reports/model_evaluation.md) and the [saved evaluation figures](reports/figures/).

## SQL query catalog

| # | Analysis | Business purpose |
|---:|---|---|
| 1 | Overall metrics | Establish customer count, default count, and overall rate. |
| 2 | Default counts | Compare defaulted and non-defaulted customer volumes and shares. |
| 3 | Average credit limit | Compare mean limits by next-month outcome. |
| 4 | Default by age group | Compare observed rates across analyst-defined age bands. |
| 5 | Default by credit band | Compare observed rates across NTD limit bands. |
| 6 | Default by education code | Compare outcomes while retaining source codes. |
| 7 | Default by marital-status code | Compare outcomes while retaining source codes. |
| 8 | Default by overdue indicator | Compare customers with and without positive delay history. |
| 9 | September status and default | Relate the latest repayment-status code to next-month outcome. |
| 10 | Average bills and payments | Compare six-month monthly means by outcome. |
| 11 | Highest-risk segments | Identify age/credit-band groups above the overall rate with a minimum size. |
| 12 | Credit-limit distribution | Show counts and shares across credit bands. |
| 13 | Six-month repayment trends | Compare monthly mean bills, payments, and positive-status share. |
| 14 | Segment ranking | Rank credit bands within age groups using a window function. |
| 15 | Combined risk segmentation | Summarize observed outcomes by overdue history and credit band using CTEs. |
| 16 | Overdue-month count | Compare outcomes by number of positive-status months with a minimum size. |

## Reproducibility

### Requirements

Use Python 3.14.7 for the recorded environment. Install the pinned dependencies from the project root:

```sh
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
```

Download the [UCI dataset](https://archive.ics.uci.edu/dataset/350/default+of+credit+card+clients), cited by Yeh (2009), DOI [10.24432/C55S3H](https://doi.org/10.24432/C55S3H), under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Place the workbook at `data/raw/default of credit card clients.xls`, then run:

```sh
python src/data_cleaning.py
```

### Environment configuration

Copy `.env.example` to `.env`, set local database values, and keep `.env` private. The checked-in example has no password. Raw and processed customer data, the virtual environment, and customer-level exports are excluded by `.gitignore`.

```sh
cp .env.example .env
chmod 600 .env
# Edit .env locally; do not paste credentials into commands or commit them.
```

### MySQL initialization and permissions

The schema creates `credit_clients` only if that table does not already exist; it does not create the database, alter an existing table, or drop data. Run the following with an authorized local MySQL administrator. The socket matches `.env.example` for Homebrew MySQL:

```sh
mysql --protocol=socket --socket=/tmp/mysql.sock -uroot -p \
  -e "CREATE DATABASE IF NOT EXISTS credit_risk_db CHARACTER SET utf8mb4;"
mysql --protocol=socket --socket=/tmp/mysql.sock -uroot -p credit_risk_db \
  < sql/schema.sql
```

If a project account is needed, connect interactively as an administrator and create a dedicated local account. Replace the placeholder privately; do not commit the password. The application account needs only `SELECT`, `INSERT`, and `UPDATE` on this table. Schema creation is performed separately by the administrator above.

```sql
CREATE USER 'credit_portfolio'@'localhost' IDENTIFIED BY '<unique password set locally>';
GRANT SELECT, INSERT, UPDATE
ON credit_risk_db.credit_clients
TO 'credit_portfolio'@'localhost';
```

Set the same account name and password in the ignored `.env` file. `src/run_sql_analysis.py` uses `SELECT`; `src/load_to_mysql.py` uses `SELECT`, `INSERT`, and `UPDATE` for validation and customer-ID upserts. Existing unrelated databases and tables are not touched.

With the database and permissions configured, run the loader and SQL analyses:

```sh
python src/load_to_mysql.py
python src/run_sql_analysis.py
```

The loader uses a transaction and customer-ID upserts; it does not drop or truncate existing tables. Aggregate outputs are stored in `reports/exports/`. The customer-level dashboard CSV is local and ignored. To regenerate model metrics, figures, and the saved pipeline, run:

```sh
python src/train_model.py
```

The source dataset is unchanged and is not redistributed in this repository.

## Project structure

```text
credit-default-analytics/
├── docs/data_dictionary.md
├── models/credit_default_logistic_pipeline.joblib
├── reports/
│   ├── exports/                 # Aggregate SQL results
│   ├── figures/                 # Confusion matrix, ROC, coefficients
│   ├── data_quality_report.md
│   ├── model_evaluation.md
│   └── sql_business_insights.md
├── screenshots/                 # Static Power BI page captures
├── sql/                         # MySQL schema and 16 analyses
├── src/                          # Cleaning, load, SQL export, model scripts
├── requirements.txt
└── .env.example
```

## Architecture

```mermaid
flowchart LR
    A[UCI workbook] --> B[src/data_cleaning.py]
    B --> C[Cleaned local CSV]
    B --> D[Data quality report]
    C --> E[src/load_to_mysql.py]
    E --> F[(credit_risk_db.credit_clients)]
    F --> G[sql/analysis.sql · 16 queries]
    G --> H[Aggregate CSV exports]
    G --> I[Measured business insights]
    C --> J[src/train_model.py]
    J --> K[Train-only preprocessing Pipeline]
    K --> L[Metrics, figures, saved model]
    F --> M[Customer-level local export]
    M -. static captures .-> N[Power BI dashboard]
```
