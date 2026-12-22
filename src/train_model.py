"""Train and evaluate a reproducible credit-default Logistic Regression model.

Run from the project root with ../.venv/bin/python src/train_model.py.
Only the training split is used to fit preprocessing and the classifier.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
    roc_curve,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


PROJECT_DIR = Path(__file__).resolve().parents[1]
DATA_PATH = PROJECT_DIR / "data/processed/credit_clients_cleaned.csv"
REPORT_DIR = PROJECT_DIR / "reports"
FIGURE_DIR = REPORT_DIR / "figures"
MODEL_DIR = PROJECT_DIR / "models"
TARGET = "default_payment_next_month"
RANDOM_STATE = 42
TEST_SIZE = 0.20
THRESHOLD = 0.50
MONTHS = ("sep", "aug", "jul", "jun", "may", "apr")

NUMERIC_FEATURES = [
    "credit_limit_ntd",
    "age_years",
    *(f"bill_amount_{month}_ntd" for month in MONTHS),
    *(f"payment_amount_{month}_ntd" for month in MONTHS),
]
CATEGORICAL_FEATURES = [
    "sex_code",
    "education_code",
    "marital_status_code",
    *(f"payment_status_{month}" for month in MONTHS),
]
EXCLUDED_COLUMNS = [
    "customer_id",
    TARGET,
    "age_group",
    "credit_limit_band",
    "any_overdue_payment",
]


def load_data() -> tuple[pd.DataFrame, pd.Series, pd.DataFrame]:
    """Check source integrity and select predictors available before default."""
    frame = pd.read_csv(DATA_PATH)
    expected = set(NUMERIC_FEATURES + CATEGORICAL_FEATURES + EXCLUDED_COLUMNS)
    if len(frame) != 30_000 or set(frame.columns) != expected or len(frame.columns) != len(expected):
        raise ValueError("Expected the verified 30,000-row, 28-column cleaned dataset.")
    if frame.isna().any().any() or frame["customer_id"].duplicated().any():
        raise ValueError("The cleaned dataset has missing values or duplicate IDs.")
    if not frame[TARGET].isin([0, 1]).all() or int(frame[TARGET].sum()) != 6_636:
        raise ValueError("Target values differ from the verified source.")
    features = frame[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    target = frame[TARGET].astype(int)
    return features, target, frame


def make_pipeline() -> Pipeline:
    """Create a pipeline whose preprocessing is fitted with training rows only."""
    numeric = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler()),
    ])
    categorical = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore")),
    ])
    preprocess = ColumnTransformer([
        ("numeric", numeric, NUMERIC_FEATURES),
        ("categorical", categorical, CATEGORICAL_FEATURES),
    ])
    classifier = LogisticRegression(
        solver="lbfgs",
        max_iter=2_000,
        C=1.0,
        class_weight=None,
        random_state=RANDOM_STATE,
    )
    return Pipeline([("preprocess", preprocess), ("classifier", classifier)])


def evaluate(name: str, y_true: pd.Series, predictions: np.ndarray, probabilities: np.ndarray) -> dict:
    """Return positive-class metrics and confusion counts on the held-out split."""
    tn, fp, fn, tp = (int(value) for value in confusion_matrix(y_true, predictions, labels=[0, 1]).ravel())
    return {
        "model": name,
        "accuracy": float(accuracy_score(y_true, predictions)),
        "precision": float(precision_score(y_true, predictions, zero_division=0)),
        "recall": float(recall_score(y_true, predictions, zero_division=0)),
        "f1_score": float(f1_score(y_true, predictions, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_true, probabilities)),
        "true_negative": tn,
        "false_positive": fp,
        "false_negative": fn,
        "true_positive": tp,
    }


def plot_confusion(metrics: dict) -> None:
    matrix = np.array([
        [metrics["true_negative"], metrics["false_positive"]],
        [metrics["false_negative"], metrics["true_positive"]],
    ])
    fig, ax = plt.subplots(figsize=(6.2, 5.3))
    sns.heatmap(matrix, annot=True, fmt=",d", cmap="Blues", cbar=False,
                xticklabels=["No default", "Default"],
                yticklabels=["No default", "Default"], ax=ax)
    ax.set(xlabel="Predicted", ylabel="Actual", title="Logistic Regression · Test Confusion Matrix")
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "confusion_matrix.png", dpi=180)
    plt.close(fig)


def plot_roc(y_true: pd.Series, probabilities: np.ndarray, auc: float) -> None:
    false_positive_rate, true_positive_rate, _ = roc_curve(y_true, probabilities)
    fig, ax = plt.subplots(figsize=(6.2, 5.3))
    ax.plot(false_positive_rate, true_positive_rate, color="#1769aa", linewidth=2.2,
            label=f"Logistic Regression (AUC = {auc:.3f})")
    ax.plot([0, 1], [0, 1], linestyle="--", color="#777777", label="No-skill baseline")
    ax.set(xlim=(0, 1), ylim=(0, 1), xlabel="False positive rate",
           ylabel="True positive rate", title="Test ROC Curve")
    ax.legend(loc="lower right")
    ax.grid(alpha=0.18)
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "roc_curve.png", dpi=180)
    plt.close(fig)


def coefficient_table(pipeline: Pipeline) -> pd.DataFrame:
    names = pipeline.named_steps["preprocess"].get_feature_names_out()
    values = pipeline.named_steps["classifier"].coef_[0]
    if len(names) != len(values):
        raise AssertionError("Coefficient and encoded-feature counts differ.")
    return pd.DataFrame({"feature": names, "coefficient": values}).assign(
        absolute_coefficient=lambda table: table["coefficient"].abs()
    ).sort_values("absolute_coefficient", ascending=False)


def plot_coefficients(table: pd.DataFrame) -> None:
    strongest = table.head(20).iloc[::-1].copy()
    labels = strongest["feature"].str.replace("numeric__", "", regex=False).str.replace(
        "categorical__", "", regex=False
    )
    colors = np.where(strongest["coefficient"] >= 0, "#bf4d3f", "#2878a7")
    fig, ax = plt.subplots(figsize=(9.5, 7.5))
    ax.barh(labels, strongest["coefficient"], color=colors)
    ax.axvline(0, color="#444444", linewidth=0.9)
    ax.set(xlabel="Regularized coefficient (model log-odds scale)",
           title="20 Largest Absolute Coefficients")
    ax.text(0, -0.14,
            "Numeric fields are standardized; category indicators are 0/1. Magnitudes are not directly comparable.",
            transform=ax.transAxes, fontsize=8, color="#555555")
    fig.tight_layout()
    fig.savefig(FIGURE_DIR / "feature_coefficients.png", dpi=180, bbox_inches="tight")
    plt.close(fig)


def group_diagnostics(frame: pd.DataFrame, test_index: pd.Index,
                      y_true: pd.Series, predictions: np.ndarray) -> pd.DataFrame:
    """Descriptive error rates by source sex code and analyst-defined age group."""
    test = frame.loc[test_index, ["sex_code", "age_group"]].copy()
    test["actual"] = y_true.to_numpy()
    test["predicted"] = predictions
    records = []
    for field in ("sex_code", "age_group"):
        for value, group in test.groupby(field, observed=True):
            matrix = confusion_matrix(group["actual"], group["predicted"], labels=[0, 1])
            tn, fp, fn, tp = (int(item) for item in matrix.ravel())
            records.append({
                "group_field": field,
                "group_value": str(value),
                "customers": len(group),
                "actual_defaults": int(group["actual"].sum()),
                "default_rate": float(group["actual"].mean()),
                "recall": tp / (tp + fn) if tp + fn else None,
                "false_positive_rate": fp / (fp + tn) if fp + tn else None,
            })
    return pd.DataFrame(records)


def write_report(metrics: list[dict], train_count: int, test_count: int,
                 train_defaults: int, test_defaults: int, encoded_count: int,
                 diagnostics: pd.DataFrame, digest: str) -> None:
    baseline, model = metrics
    lines = [
        "# Logistic Regression Model Evaluation",
        "",
        f"Input: `data/processed/credit_clients_cleaned.csv` (SHA-256 `{digest}`).",
        f"Environment: Python, scikit-learn {sklearn.__version__}; random_state={RANDOM_STATE}.",
        "",
        "## Method",
        "",
        f"- 30,000 customers; stratified 80:20 split: {train_count:,} train ({train_defaults:,} defaults) and {test_count:,} test ({test_defaults:,} defaults).",
        f"- {len(NUMERIC_FEATURES)} numeric and {len(CATEGORICAL_FEATURES)} categorical source features; {encoded_count} columns after one-hot encoding.",
        "- Excluded `customer_id` and the target. Also excluded `age_group`, `credit_limit_band`, and `any_overdue_payment` because they duplicate information in source predictors; these derived fields are not target leakage.",
        "- Numeric median imputation and scaling, plus categorical most-frequent imputation and one-hot encoding, are fitted inside a Pipeline on training rows only.",
        "- L2-regularized Logistic Regression (C=1.0, lbfgs, no class weighting) uses the fixed 0.50 decision threshold. No threshold tuning or test-set model selection was performed.",
        "- Majority-class DummyClassifier is fitted to the same training rows. Precision and F1 are defined as zero when it predicts no defaults.",
        "",
        "## Held-out test results",
        "",
        "| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for item in metrics:
        lines.append(
            f"| {item['model']} | {item['accuracy']:.4f} | {item['precision']:.4f} | "
            f"{item['recall']:.4f} | {item['f1_score']:.4f} | {item['roc_auc']:.4f} |"
        )
    lines += [
        "",
        "Confusion matrix for Logistic Regression (rows actual, columns predicted):",
        "",
        "| | Predicted no default | Predicted default |",
        "|---|---:|---:|",
        f"| Actual no default | {model['true_negative']:,} | {model['false_positive']:,} |",
        f"| Actual default | {model['false_negative']:,} | {model['true_positive']:,} |",
        "",
        f"The model found {model['true_positive']:,} of {test_defaults:,} held-out defaults and missed {model['false_negative']:,}. "
        "Accuracy alone is misleading because the non-default class is larger.",
        "",
        "## Figures and coefficients",
        "",
        "- [Confusion matrix](figures/confusion_matrix.png)",
        "- [ROC curve](figures/roc_curve.png)",
        "- [Largest coefficients](figures/feature_coefficients.png)",
        "- Full coefficients: `model_coefficients.csv`. Positive weights raise modeled log-odds conditional on other encoded inputs; negative weights lower them.",
        "- Numeric predictors are standardized, while one-hot indicators are binary. Their coefficient magnitudes are not directly comparable; correlated monthly values, rare category codes, and regularization further limit interpretation. Coefficients are not causal effects.",
        "",
        "## Exploratory demographic error checks",
        "",
        "These test-set diagnostics are descriptive, not a fairness certification. The source sex codes do not represent gender identity. Small groups have unstable estimates.",
        "",
        "| Group field | Value | Customers | Actual defaults | Recall | False positive rate |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for _, row in diagnostics.iterrows():
        recall = "n/a" if pd.isna(row["recall"]) else f"{row['recall']:.3f}"
        fpr = "n/a" if pd.isna(row["false_positive_rate"]) else f"{row['false_positive_rate']:.3f}"
        lines.append(
            f"| `{row['group_field']}` | `{row['group_value']}` | {row['customers']:,} | "
            f"{row['actual_defaults']:,} | {recall} | {fpr} |"
        )
    lines += [
        "",
        "## Limitations",
        "",
        "- This is an observational Taiwan 2005 dataset. Test performance on a random split of the same dataset does not establish performance on future customers, new markets, or changing credit conditions.",
        "- Default prevalence is about 22%. The 0.50 threshold and unweighted training can miss defaults; use precision, recall, F1, ROC-AUC, and the confusion matrix alongside accuracy.",
        "- Demographic and financial variables may act as proxies for protected characteristics. Group metrics here are incomplete; deployment would require legal, ethical, calibration, temporal, and fairness reviews.",
        "- Predicted probabilities were not calibrated or externally validated. This portfolio model must not be used for individual credit decisions.",
    ]
    (REPORT_DIR / "model_evaluation.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    features, target, frame = load_data()
    x_train, x_test, y_train, y_test = train_test_split(
        features, target, test_size=TEST_SIZE, stratify=target, random_state=RANDOM_STATE
    )
    pipeline = make_pipeline()
    pipeline.fit(x_train, y_train)
    probabilities = pipeline.predict_proba(x_test)[:, 1]
    predictions = (probabilities >= THRESHOLD).astype(int)

    baseline = DummyClassifier(strategy="most_frequent")
    baseline.fit(x_train, y_train)
    baseline_predictions = baseline.predict(x_test)
    baseline_probabilities = baseline.predict_proba(x_test)[:, list(baseline.classes_).index(1)]
    metrics = [
        evaluate("majority_baseline", y_test, baseline_predictions, baseline_probabilities),
        evaluate("logistic_regression", y_test, predictions, probabilities),
    ]
    coefficients = coefficient_table(pipeline)
    diagnostics = group_diagnostics(frame, x_test.index, y_test, predictions)

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid", context="notebook")
    plot_confusion(metrics[1])
    plot_roc(y_test, probabilities, metrics[1]["roc_auc"])
    plot_coefficients(coefficients)
    coefficients.to_csv(REPORT_DIR / "model_coefficients.csv", index=False)
    diagnostics.to_csv(REPORT_DIR / "fairness_diagnostics.csv", index=False)
    pd.DataFrame(metrics).to_csv(REPORT_DIR / "model_metrics.csv", index=False)

    digest = hashlib.sha256(DATA_PATH.read_bytes()).hexdigest()
    metadata = {
        "data_sha256": digest,
        "scikit_learn_version": sklearn.__version__,
        "random_state": RANDOM_STATE,
        "test_size": TEST_SIZE,
        "decision_threshold": THRESHOLD,
        "train_customers": len(x_train),
        "test_customers": len(x_test),
        "train_defaults": int(y_train.sum()),
        "test_defaults": int(y_test.sum()),
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "excluded_columns": EXCLUDED_COLUMNS,
        "metrics": metrics,
    }
    (REPORT_DIR / "model_metrics.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    joblib.dump(pipeline, MODEL_DIR / "credit_default_logistic_pipeline.joblib", compress=3)
    write_report(metrics, len(x_train), len(x_test), int(y_train.sum()), int(y_test.sum()),
                 len(coefficients), diagnostics, digest)

    print(f"Train: {len(x_train):,}; test: {len(x_test):,}; test defaults: {int(y_test.sum()):,}")
    for item in metrics:
        print(f"{item['model']}: accuracy={item['accuracy']:.4f}, precision={item['precision']:.4f}, "
              f"recall={item['recall']:.4f}, f1={item['f1_score']:.4f}, roc_auc={item['roc_auc']:.4f}")
    print(f"Confusion matrix: TN={metrics[1]['true_negative']}, FP={metrics[1]['false_positive']}, "
          f"FN={metrics[1]['false_negative']}, TP={metrics[1]['true_positive']}")
    print("Saved metrics, figures, report, and model pipeline.")


if __name__ == "__main__":
    main()
