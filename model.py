"""
Model Training & Evaluation Pipeline for Mekong Flash Drought Prediction.
AI/ML Engineering Subsystem - COS40007 Artificial Intelligence Engineering.

Trains an operational LightGBM forecasting model on the complete Mekong
Delta gridded climate reanalysis dataset (2000-2026, 66,130 observations)
to predict Flash Drought Onset with a 7-day lead time.

Outputs:
    - model_results.png: Dual-panel evaluation figure (ROC/PR curves & Feature Importances)
    - metrics.txt: Model performance audit metrics (POD, FAR, CSI, ROC-AUC, PR-AUC, Brier, F1)

Evaluation uses a year-based temporal split: train <= 2014, test 2019-2025.
"""

import os
import sys
import time
from pathlib import Path
import warnings

warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.metrics import (
    roc_auc_score,
    average_precision_score,
    brier_score_loss,
    roc_curve,
    precision_recall_curve,
    f1_score,
)
import lightgbm as lgb

DATA_PATH = Path("data/processed/flash_drought_dataset.parquet")
METRICS_PATH = Path("metrics.txt")
RESULTS_PNG_PATH = Path("model_results.png")

# Year-based split (configs/train.yaml)
TRAIN_END_YEAR = 2014
TEST_START_YEAR = 2019
TEST_END_YEAR = 2025


def load_dataset() -> pd.DataFrame:
    """Load the processed dataset from disk; fail loudly if it is missing."""
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Processed dataset not found at '{DATA_PATH}'. "
            "Run the data pipeline to generate it before training; "
            "synthetic data is not used."
        )
    print(f"[*] Loading dataset from {DATA_PATH}...")
    df = pd.read_parquet(DATA_PATH)
    print(f"    -> Loaded {len(df):,} observations with {len(df.columns)} columns.")
    return df


def train_and_evaluate():
    t_start = time.time()
    print("=" * 65)
    print("MEKONG FLASH DROUGHT FORECASTING - CI/CD MODEL TRAINING")
    print("=" * 65)

    df = load_dataset()

    # Data curation
    target_col = "target_7d"
    if target_col not in df.columns:
        if "is_onset" in df.columns:
            target_col = "is_onset"
        else:
            raise KeyError("Target column not found in dataset!")

    valid_mask = df[target_col].notna()
    df = df[valid_mask].copy()

    drop_cols = ["point_id", "date", "year", "pentad", "onset_id", "is_onset", "target_7d"]
    feature_cols = [c for c in df.columns if c not in drop_cols and pd.api.types.is_numeric_dtype(df[c])]

    X = df[feature_cols].fillna(df[feature_cols].median())
    y = df[target_col].astype(int)

    # Year-based temporal split (matches configs/train.yaml and Task 1 report)
    train_mask = df["year"] <= TRAIN_END_YEAR
    test_mask = (df["year"] >= TEST_START_YEAR) & (df["year"] <= TEST_END_YEAR)
    X_train, X_test = X[train_mask], X[test_mask]
    y_train, y_test = y[train_mask], y[test_mask]

    print(f"[*] Training set : years {int(df.loc[train_mask, 'year'].min())}-{int(df.loc[train_mask, 'year'].max())} | "
          f"{len(X_train):,} rows | Prevalence: {y_train.mean():.2%}")
    print(f"[*] Testing set  : years {int(df.loc[test_mask, 'year'].min())}-{int(df.loc[test_mask, 'year'].max())} | "
          f"{len(X_test):,} rows | Prevalence: {y_test.mean():.2%}")
    print(f"[*] Features ({len(feature_cols)}): {feature_cols[:5]} ...")

    # Model training (LightGBM)
    clf = lgb.LGBMClassifier(
        n_estimators=100,
        learning_rate=0.05,
        max_depth=6,
        num_leaves=31,
        random_state=42,
        n_jobs=2,
        verbose=-1,
    )
    t_train = time.time()
    clf.fit(X_train, y_train)
    train_duration = time.time() - t_train
    print(f"[*] LightGBM successfully trained in {train_duration:.2f}s!")

    # Evaluation
    y_prob = clf.predict_proba(X_test)[:, 1]
    y_pred = (y_prob >= 0.15).astype(int)

    roc_auc = float(roc_auc_score(y_test, y_prob))
    pr_auc = float(average_precision_score(y_test, y_prob))
    brier = float(brier_score_loss(y_test, y_prob))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))

    # Categorical skill scores (hits / misses / false alarms)
    tp = int(((y_pred == 1) & (y_test.values == 1)).sum())
    fn = int(((y_pred == 0) & (y_test.values == 1)).sum())
    fp = int(((y_pred == 1) & (y_test.values == 0)).sum())
    pod = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    far = fp / (tp + fp) if (tp + fp) > 0 else 0.0
    csi = tp / (tp + fn + fp) if (tp + fn + fp) > 0 else 0.0

    print("\n" + "=" * 65)
    print("MODEL EVALUATION METRICS")
    print("=" * 65)
    print(f"  • ROC-AUC Score               : {roc_auc:.4f}")
    print(f"  • PR-AUC (Average Precision)  : {pr_auc:.4f}")
    print(f"  • Brier Score Loss            : {brier:.4f}")
    print(f"  • POD (Prob. of Detection)    : {pod:.4f}")
    print(f"  • FAR (False Alarm Ratio)     : {far:.4f}")
    print(f"  • CSI (Critical Success Idx)  : {csi:.4f}")
    print(f"  • F1-Score (Threshold 0.15)   : {f1:.4f}")
    print("=" * 65)

    # 1. Save metrics.txt
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        f.write("=" * 55 + "\n")
        f.write("MEKONG FLASH DROUGHT FORECASTING - PERFORMANCE AUDIT\n")
        f.write("=" * 55 + "\n")
        f.write(f"Total Observations   : {len(df):,}\n")
        f.write(f"Training Set Size    : {len(X_train):,}\n")
        f.write(f"Test Set Size        : {len(X_test):,}\n")
        f.write(f"Positive Prevalence  : {y.mean():.2%}\n")
        f.write("-" * 55 + "\n")
        f.write(f"POD (Prob. of Detection) : {pod:.4f}\n")
        f.write(f"FAR (False Alarm Ratio)  : {far:.4f}\n")
        f.write(f"CSI (Critical Success)   : {csi:.4f}\n")
        f.write(f"ROC-AUC Score            : {roc_auc:.4f}\n")
        f.write(f"PR-AUC (Avg Precision)   : {pr_auc:.4f}\n")
        f.write(f"Brier Score Loss         : {brier:.4f}\n")
        f.write(f"F1-Score                 : {f1:.4f}\n")
        f.write("-" * 55 + "\n")
        f.write(f"Training Duration        : {train_duration:.2f} seconds\n")
        f.write(f"Total Pipeline Latency   : {time.time() - t_start:.2f} seconds\n")
        f.write("=" * 55 + "\n")
    print(f"[+] Metrics saved to: {METRICS_PATH.resolve()}")

    # 2. Save model_results.png (ROC-PR Curve & Top Feature Importances)
    fig, axes = plt.subplots(1, 2, figsize=(14, 6))

    # Panel 1: ROC & PR Curves
    fpr, tpr, _ = roc_curve(y_test, y_prob)
    prec, rec, _ = precision_recall_curve(y_test, y_prob)

    axes[0].plot(fpr, tpr, color="#1f77b4", lw=2, label=f"ROC Curve (AUC = {roc_auc:.3f})")
    axes[0].plot([0, 1], [0, 1], color="gray", linestyle="--", alpha=0.6)
    axes[0].plot(rec, prec, color="#ff7f0e", lw=2, label=f"PR Curve (AUC = {pr_auc:.3f})")
    axes[0].set_title("ROC & Precision-Recall Curves (7-Day Lead Time)", fontsize=12, fontweight="bold")
    axes[0].set_xlabel("False Positive Rate / Recall", fontsize=11)
    axes[0].set_ylabel("True Positive Rate / Precision", fontsize=11)
    axes[0].grid(True, linestyle="--", alpha=0.4)
    axes[0].legend(loc="lower right", frameon=True)

    # Panel 2: Top 10 Feature Importances
    importances = clf.feature_importances_
    sorted_idx = np.argsort(importances)[-10:]
    axes[1].barh(
        range(len(sorted_idx)),
        importances[sorted_idx],
        color="#2ca02c",
        edgecolor="black",
        alpha=0.85,
    )
    axes[1].set_yticks(range(len(sorted_idx)))
    axes[1].set_yticklabels([feature_cols[i] for i in sorted_idx], fontsize=10)
    axes[1].set_title("Top 10 Feature Importances (LightGBM Split Gain)", fontsize=12, fontweight="bold")
    axes[1].set_xlabel("Importance Score", fontsize=11)
    axes[1].grid(True, linestyle="--", alpha=0.4)

    plt.suptitle("Mekong Flash Drought Prediction - Model Training Results", fontsize=14, fontweight="bold", y=1.02)
    plt.tight_layout()
    plt.savefig(RESULTS_PNG_PATH, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[+] Results visualization saved to: {RESULTS_PNG_PATH.resolve()}")

    # 3. Save model artifact
    try:
        import joblib
        joblib.dump(clf, "models/lightgbm_ci_model.joblib")
    except Exception as e:
        print(f"    (Optional joblib dump skipped: {e})")

    print("\n[*] CI/CD Pipeline execution completed successfully in {:.2f}s!".format(time.time() - t_start))


if __name__ == "__main__":
    train_and_evaluate()
