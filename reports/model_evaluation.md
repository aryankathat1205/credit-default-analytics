# Logistic Regression Model Evaluation

Input: `data/processed/credit_clients_cleaned.csv` (SHA-256 `9c105b42a0947728ae07b5b5fea3d5c7860d2ef0576979ba7597f0d7ce5f0b10`).
Environment: Python, scikit-learn 1.9.0; random_state=42.

## Method

- 30,000 customers; stratified 80:20 split: 24,000 train (5,309 defaults) and 6,000 test (1,327 defaults).
- 14 numeric and 9 categorical source features; 91 columns after one-hot encoding.
- Excluded `customer_id` and the target. Also excluded `age_group`, `credit_limit_band`, and `any_overdue_payment` because they duplicate information in source predictors; these derived fields are not target leakage.
- Numeric median imputation and scaling, plus categorical most-frequent imputation and one-hot encoding, are fitted inside a Pipeline on training rows only.
- L2-regularized Logistic Regression (C=1.0, lbfgs, no class weighting) uses the fixed 0.50 decision threshold. No threshold tuning or test-set model selection was performed.
- Majority-class DummyClassifier is fitted to the same training rows. Precision and F1 are defined as zero when it predicts no defaults.

## Held-out test results

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---:|---:|---:|---:|---:|
| majority_baseline | 0.7788 | 0.0000 | 0.0000 | 0.0000 | 0.5000 |
| logistic_regression | 0.8168 | 0.6615 | 0.3519 | 0.4594 | 0.7583 |

Confusion matrix for Logistic Regression (rows actual, columns predicted):

| | Predicted no default | Predicted default |
|---|---:|---:|
| Actual no default | 4,434 | 239 |
| Actual default | 860 | 467 |

The model found 467 of 1,327 held-out defaults and missed 860. Accuracy alone is misleading because the non-default class is larger.

## Figures and coefficients

- [Confusion matrix](figures/confusion_matrix.png)
- [ROC curve](figures/roc_curve.png)
- [Largest coefficients](figures/feature_coefficients.png)
- Full coefficients: `model_coefficients.csv`. Positive weights raise modeled log-odds conditional on other encoded inputs; negative weights lower them.
- Numeric predictors are standardized, while one-hot indicators are binary. Their coefficient magnitudes are not directly comparable; correlated monthly values, rare category codes, and regularization further limit interpretation. Coefficients are not causal effects.

## Exploratory demographic error checks

These test-set diagnostics are descriptive, not a fairness certification. The source sex codes do not represent gender identity. Small groups have unstable estimates.

| Group field | Value | Customers | Actual defaults | Recall | False positive rate |
|---|---|---:|---:|---:|---:|
| `sex_code` | `1` | 2,402 | 561 | 0.349 | 0.059 |
| `sex_code` | `2` | 3,598 | 766 | 0.354 | 0.046 |
| `age_group` | `25_34` | 2,518 | 507 | 0.333 | 0.044 |
| `age_group` | `35_44` | 1,855 | 417 | 0.343 | 0.051 |
| `age_group` | `45_54` | 859 | 212 | 0.325 | 0.049 |
| `age_group` | `55_64` | 208 | 50 | 0.360 | 0.082 |
| `age_group` | `65_plus` | 19 | 4 | 0.500 | 0.000 |
| `age_group` | `under_25` | 541 | 137 | 0.482 | 0.082 |

## Limitations

- This is an observational Taiwan 2005 dataset. Test performance on a random split of the same dataset does not establish performance on future customers, new markets, or changing credit conditions.
- Default prevalence is about 22%. The 0.50 threshold and unweighted training can miss defaults; use precision, recall, F1, ROC-AUC, and the confusion matrix alongside accuracy.
- Demographic and financial variables may act as proxies for protected characteristics. Group metrics here are incomplete; deployment would require legal, ethical, calibration, temporal, and fairness reviews.
- Predicted probabilities were not calibrated or externally validated. This portfolio model must not be used for individual credit decisions.
