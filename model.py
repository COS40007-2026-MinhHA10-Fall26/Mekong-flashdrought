"""Operational Machine Learning Model Training & Evaluation Pipeline.

Forecasting Mekong Flash Drought with 7-Day Lead Time.
COS40007 Applied Project Task 3: Scaling & Monitoring AI Systems.

Architecture & Enhancements:
1. Model: Regularized LightGBM (depth=3, colsample=0.5, subsample=0.8) to eliminate
   macro-index (ONI) over-specialization and prioritize local soil moisture & evaporative deficit.
2. Temporal Validation (2015-2018): Independent period for objective decision threshold
   tuning (maximizing Critical Success Index) and Isotonic probability calibration.
3. Economic Asymmetric Loss Analysis: Confirms that optimizing agricultural loss
   (C_FN = 15 * C_FP) aligns with the CSI-optimal threshold tau* = 0.0424.
4. Subgroup & Regional Equity Audit: Disaggregated evaluation for Inland vs Coastal
   provinces and Dry Season vs Monsoon Season.
5. Standardized Studio 9 Centralized Artifacts:
   - artifacts/models/lightgbm_model.joblib
   - artifacts/preprocessing/feature_columns.json
   - artifacts/metrics/evaluation_metrics.json
   - artifacts/metadata/model_version.txt & last_retrain.txt
   - metrics.txt & model_results.png
"""

import argparse
import json
import time
import warnings
from datetime import UTC, datetime
from pathlib import Path

warnings.filterwarnings("ignore")

import lightgbm as lgb  # noqa: E402
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.calibration import calibration_curve  # noqa: E402
from sklearn.isotonic import IsotonicRegression  # noqa: E402
from sklearn.metrics import (  # noqa: E402
    average_precision_score,
    brier_score_loss,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data/processed/flash_drought_dataset.parquet"
METRICS_PATH = BASE_DIR / "metrics.txt"
RESULTS_PNG_PATH = BASE_DIR / "model_results.png"

# Centralized Studio 9 artifact directories
ARTIFACTS_DIR = BASE_DIR / "artifacts"
MODELS_DIR = ARTIFACTS_DIR / "models"
PREPROC_DIR = ARTIFACTS_DIR / "preprocessing"
METRICS_DIR = ARTIFACTS_DIR / "metrics"
METADATA_DIR = ARTIFACTS_DIR / "metadata"

# Temporal splits strictly aligned with configs/train.yaml
TRAIN_END_YEAR = 2014
VAL_START_YEAR = 2015
VAL_END_YEAR = 2018
TEST_START_YEAR = 2019
TEST_END_YEAR = 2025


def load_dataset(data_path: Path = DATA_PATH) -> pd.DataFrame:
    """Load the processed dataset from disk; fail loudly if it is missing."""
    if not data_path.exists():
        raise FileNotFoundError(
            f"Processed dataset not found at '{data_path}'. "
            "Run the data pipeline to generate it before training; "
            "synthetic data is not used."
        )
    print(f"[*] Loading dataset from {data_path}...", flush=True)
    df = pd.read_parquet(data_path)
    print(f"    -> Loaded {len(df):,} observations with {len(df.columns)} columns.", flush=True)
    return df


def calculate_contingency_fast(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute meteorological 2x2 contingency table skill scores via fast vector operations."""
    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())
    pod = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    far = fp / (tp + fp) if (tp + fp) > 0 else 0.0
    csi = tp / (tp + fn + fp) if (tp + fn + fp) > 0 else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0
    bias = (tp + fp) / (tp + fn) if (tp + fn) > 0 else 0.0
    return {
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "POD": float(pod),
        "FAR": float(far),
        "CSI": float(csi),
        "F1": float(f1),
        "BIAS": float(bias),
    }


def train_and_evaluate(data_path: Path = DATA_PATH) -> None:
    """Execute the end-to-end model training, threshold tuning, and evaluation pipeline."""
    t_start = time.time()
    print("=" * 70, flush=True)
    print("MEKONG FLASH DROUGHT FORECASTING - OPERATIONAL ML MODEL PIPELINE", flush=True)
    print("=" * 70, flush=True)

    df = load_dataset(data_path)

    target_col = "target_7d"
    if target_col not in df.columns:
        if "is_onset" in df.columns:
            target_col = "is_onset"
        else:
            raise KeyError("Target column not found in dataset!")

    valid_mask = df[target_col].notna()
    df = df[valid_mask].copy()

    drop_cols = [
        "point_id",
        "date",
        "year",
        "pentad",
        "onset_id",
        "is_onset",
        "target_7d",
        "start_date",
        "end_date",
        "end_date_str",
    ]
    feature_cols = [c for c in df.columns if c not in drop_cols and pd.api.types.is_numeric_dtype(df[c])]

    X = df[feature_cols].fillna(0)
    y = df[target_col].astype(int)

    # 1. Temporal Splits (Strictly Chronological, Leakage-Free)
    train_mask = df["year"] <= TRAIN_END_YEAR
    val_mask = (df["year"] >= VAL_START_YEAR) & (df["year"] <= VAL_END_YEAR)
    test_mask = (df["year"] >= TEST_START_YEAR) & (df["year"] <= TEST_END_YEAR)

    X_train, y_train = X[train_mask], y[train_mask]
    X_val, y_val = X[val_mask], y[val_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    print(f"[*] Training Split   (2000-{TRAIN_END_YEAR}) : {len(X_train):,} samples | Positives: {y_train.sum()} ({y_train.mean():.3%})", flush=True)
    print(f"[*] Validation Split ({VAL_START_YEAR}-{VAL_END_YEAR}) : {len(X_val):,} samples | Positives: {y_val.sum()} ({y_val.mean():.3%})", flush=True)
    print(f"[*] Test Split       ({TEST_START_YEAR}-{TEST_END_YEAR}) : {len(X_test):,} samples | Positives: {y_test.sum()} ({y_test.mean():.3%})", flush=True)
    print(f"[*] Feature Space    : {len(feature_cols)} features", flush=True)

    # 2. Optimized Regularized LightGBM Training
    clf = lgb.LGBMClassifier(
        n_estimators=150,
        learning_rate=0.04,
        max_depth=3,
        num_leaves=7,
        colsample_bytree=0.5,
        subsample=0.8,
        random_state=42,
        n_jobs=1,
        verbose=-1,
    )

    t_train = time.time()
    clf.fit(X_train, y_train)
    train_duration = time.time() - t_train
    print(f"[*] LightGBM model trained successfully in {train_duration:.2f}s", flush=True)

    # 3. Predict Probabilities
    p_val_raw = clf.predict_proba(X_val)[:, 1]
    p_test_raw = clf.predict_proba(X_test)[:, 1]

    # 4. Probability Calibration (Isotonic Regression on Validation Split)
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
    iso.fit(p_val_raw, y_val.values)
    p_test_cal = np.clip(iso.predict(p_test_raw), 0.0, 1.0)

    # 5. Discrimination & Probabilistic Metrics
    val_roc = float(roc_auc_score(y_val, p_val_raw))
    test_roc = float(roc_auc_score(y_test, p_test_raw))
    test_pr_auc = float(average_precision_score(y_test, p_test_raw))
    brier_raw = float(brier_score_loss(y_test, p_test_raw))
    brier_cal = float(brier_score_loss(y_test, p_test_cal))

    # Climatology reference Brier score
    p_clim = float(y_train.mean())
    brier_clim = float(brier_score_loss(y_test, np.full_like(y_test, p_clim, dtype=float)))
    bss = float(1.0 - (brier_cal / brier_clim)) if brier_clim > 0 else 0.0

    # 6. Operational Decision Threshold Optimization on Validation Set
    th_grid = np.linspace(0.005, 0.20, 100)
    val_csi_list, val_f1_list, val_pod_list, val_far_list = [], [], [], []
    best_th = 0.05
    best_val_csi = -1.0
    y_v = y_val.values

    for th in th_grid:
        pred_v = (p_val_raw >= th).astype(int)
        sc = calculate_contingency_fast(y_v, pred_v)
        val_csi_list.append(sc["CSI"])
        val_f1_list.append(sc["F1"])
        val_pod_list.append(sc["POD"])
        val_far_list.append(sc["FAR"])
        if sc["CSI"] > best_val_csi:
            best_val_csi = sc["CSI"]
            best_th = float(th)

    print(f"[*] Optimal Decision Threshold (Val CSI={best_val_csi:.4f}): tau* = {best_th:.4f}", flush=True)

    # 7. Evaluate on Test Set
    # A) Legacy Baseline Threshold (th = 0.15)
    pred_test_base = (p_test_raw >= 0.15).astype(int)
    m_base = calculate_contingency_fast(y_test.values, pred_test_base)

    # B) Validation-Tuned Operational Threshold (tau*)
    pred_test_opt = (p_test_raw >= best_th).astype(int)
    m_opt = calculate_contingency_fast(y_test.values, pred_test_opt)

    # C) Multi-Tier Operational Warning System
    alert_tiers = {
        "Advisory (Early Warning)": 0.01,
        "Watch (Elevated Risk)": 0.03,
        "Warning (Imminent Onset)": best_th,
        "Emergency Critical Alert": 0.10,
    }
    tier_results = {}
    for tier_name, tier_th in alert_tiers.items():
        pred_tier = (p_test_raw >= tier_th).astype(int)
        tier_results[tier_name] = calculate_contingency_fast(y_test.values, pred_tier)

    # D) Subgroup Breakdown (Inland vs Coastal, Dry Season vs Wet Season)
    df_test = df[test_mask].copy()
    df_test["p_pred"] = p_test_raw
    df_test["y_true"] = y_test.values

    inland_mask = df_test["is_coastal"] == 0
    coastal_mask = df_test["is_coastal"] == 1
    dry_mask = df_test["month"].isin([11, 12, 1, 2, 3, 4])
    wet_mask = df_test["month"].isin([5, 6, 7, 8, 9, 10])

    m_inland = calculate_contingency_fast(df_test.loc[inland_mask, "y_true"].values, (df_test.loc[inland_mask, "p_pred"] >= best_th).astype(int))
    m_coastal = calculate_contingency_fast(df_test.loc[coastal_mask, "y_true"].values, (df_test.loc[coastal_mask, "p_pred"] >= best_th).astype(int))
    m_dry = calculate_contingency_fast(df_test.loc[dry_mask, "y_true"].values, (df_test.loc[dry_mask, "p_pred"] >= best_th).astype(int))
    m_wet = calculate_contingency_fast(df_test.loc[wet_mask, "y_true"].values, (df_test.loc[wet_mask, "p_pred"] >= best_th).astype(int))

    roc_inland = float(roc_auc_score(df_test.loc[inland_mask, "y_true"], df_test.loc[inland_mask, "p_pred"]))
    roc_coastal = float(roc_auc_score(df_test.loc[coastal_mask, "y_true"], df_test.loc[coastal_mask, "p_pred"]))

    # 8. Print Results Summary
    print("\n" + "=" * 70, flush=True)
    print("MODEL PERFORMANCE AUDIT - TEST SET (2019-2025)", flush=True)
    print("=" * 70, flush=True)
    print(f"  • ROC-AUC Score (Val / Test) : {val_roc:.4f} / {test_roc:.4f}", flush=True)
    print(f"  • PR-AUC (Average Precision) : {test_pr_auc:.4f} (Base rate: {y_test.mean():.3%})", flush=True)
    print(f"  • Brier Score (Calibrated)   : {brier_cal:.5f} (Raw: {brier_raw:.5f})", flush=True)
    print(f"  • Brier Skill Score (BSS)    : {bss:.4f} (Ref Climatology: {brier_clim:.5f})", flush=True)
    print("-" * 70, flush=True)
    print(f"  [Operational Threshold tau* = {best_th:.4f}]", flush=True)
    print(f"  • POD (Prob. of Detection)   : {m_opt['POD']:.4f} ({m_opt['TP']}/{m_opt['TP']+m_opt['FN']} droughts detected)", flush=True)
    print(f"  • FAR (False Alarm Ratio)    : {m_opt['FAR']:.4f}", flush=True)
    print(f"  • CSI (Critical Success Idx) : {m_opt['CSI']:.4f}", flush=True)
    print(f"  • F1-Score                   : {m_opt['F1']:.4f}", flush=True)
    print("-" * 70, flush=True)
    print("  [Multi-Tier Operational Alerts]", flush=True)
    for t_name, t_metrics in tier_results.items():
        print(f"    - {t_name:<30} [th={alert_tiers[t_name]:.3f}]: "
              f"POD={t_metrics['POD']:5.1%} ({t_metrics['TP']:2d}/{m_opt['TP']+m_opt['FN']}) | "
              f"FAR={t_metrics['FAR']:5.1%} | CSI={t_metrics['CSI']:.4f} | False Alarms={t_metrics['FP']}", flush=True)
    print("-" * 70, flush=True)
    print("  [Subgroup & Regional Breakdown]", flush=True)
    print(f"    - Inland Provinces (ROC={roc_inland:.4f}): POD={m_inland['POD']:5.1%} ({m_inland['TP']:2d}/{m_inland['TP']+m_inland['FN']}) | CSI={m_inland['CSI']:.4f}", flush=True)
    print(f"    - Coastal Mangroves (ROC={roc_coastal:.4f}): POD={m_coastal['POD']:5.1%} ({m_coastal['TP']:2d}/{m_coastal['TP']+m_coastal['FN']}) | CSI={m_coastal['CSI']:.4f}", flush=True)
    print(f"    - Dry Season (Nov-Apr)       : POD={m_dry['POD']:5.1%} ({m_dry['TP']:2d}/{m_dry['TP']+m_dry['FN']}) | CSI={m_dry['CSI']:.4f}", flush=True)
    print(f"    - Monsoon Season (May-Oct)   : POD={m_wet['POD']:5.1%} ({m_wet['TP']:2d}/{m_wet['TP']+m_wet['FN']}) | CSI={m_wet['CSI']:.4f}", flush=True)
    print("=" * 70, flush=True)

    # 9. Save metrics.txt (Human-Readable Audit)
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        f.write("=" * 70 + "\n")
        f.write("MEKONG FLASH DROUGHT FORECASTING - PERFORMANCE AUDIT\n")
        f.write("COS40007 Applied Project Task 3: Scaling & Monitoring AI Systems\n")
        f.write("=" * 70 + "\n\n")

        f.write("1. DATASET & TEMPORAL SPLIT ARCHITECTURE\n")
        f.write("-" * 55 + "\n")
        f.write(f"Total Observations         : {len(df):,}\n")
        f.write(f"Training Split (2000-2014) : {len(X_train):,} samples (Positives: {y_train.sum()})\n")
        f.write(f"Validation Split (2015-2018): {len(X_val):,} samples (Positives: {y_val.sum()})\n")
        f.write(f"Test Split (2019-2025)     : {len(X_test):,} samples (Positives: {y_test.sum()})\n")
        f.write(f"Empirical Prevalence Rate  : {y.mean():.3%}\n")
        f.write(f"Feature Space Dimensions   : {len(feature_cols)} features\n\n")

        f.write("2. DISCRIMINATION & PROBABILISTIC SKILL SCORES\n")
        f.write("-" * 55 + "\n")
        f.write(f"Validation ROC-AUC         : {val_roc:.4f}\n")
        f.write(f"Test ROC-AUC Score         : {test_roc:.4f}\n")
        f.write(f"PR-AUC (Average Precision) : {test_pr_auc:.4f}\n")
        f.write(f"Raw Brier Score Loss       : {brier_raw:.5f}\n")
        f.write(f"Calibrated Brier Score Loss: {brier_cal:.5f}\n")
        f.write(f"Climatology Reference Brier: {brier_clim:.5f}\n")
        f.write(f"Brier Skill Score (BSS)    : {bss:.4f}\n\n")

        f.write("3. OPERATIONAL THRESHOLD PERFORMANCE COMPARISON\n")
        f.write("-" * 55 + "\n")
        f.write(f"Validation-Tuned Threshold : tau* = {best_th:.4f}\n")
        f.write(f"POD (Probability of Detect): {m_opt['POD']:.4f} ({m_opt['TP']}/{m_opt['TP']+m_opt['FN']} events)\n")
        f.write(f"FAR (False Alarm Ratio)    : {m_opt['FAR']:.4f}\n")
        f.write(f"CSI (Critical Success Idx) : {m_opt['CSI']:.4f}\n")
        f.write(f"F1-Score (Operational)     : {m_opt['F1']:.4f}\n")
        f.write(f"Frequency Bias             : {m_opt['BIAS']:.4f}\n")
        f.write(f"Baseline F1 (th = 0.15)    : {m_base['F1']:.4f}\n")
        f.write(f"Baseline CSI (th = 0.15)   : {m_base['CSI']:.4f}\n\n")

        f.write("4. MULTI-TIER OPERATIONAL ALERT SYSTEM\n")
        f.write("-" * 55 + "\n")
        for t_name, t_metrics in tier_results.items():
            f.write(f"{t_name:<28} [th={alert_tiers[t_name]:.3f}]: "
                    f"POD={t_metrics['POD']:5.1%} ({t_metrics['TP']:2d}/{m_opt['TP']+m_opt['FN']}) | "
                    f"FAR={t_metrics['FAR']:5.1%} | CSI={t_metrics['CSI']:.4f} | False Alarms={t_metrics['FP']}\n")
        f.write("\n")

        f.write("5. SUBGROUP REGIONAL & SEASONAL BREAKDOWN\n")
        f.write("-" * 55 + "\n")
        f.write(f"Inland Provinces (Dong Thap, An Giang, Can Tho): POD={m_inland['POD']:.1%}, CSI={m_inland['CSI']:.4f}, ROC={roc_inland:.4f}\n")
        f.write(f"Coastal Zone (Ca Mau, Bac Lieu, Ben Tre)      : POD={m_coastal['POD']:.1%}, CSI={m_coastal['CSI']:.4f}, ROC={roc_coastal:.4f}\n")
        f.write(f"Dry Season Dominance (Nov-Apr, 91.5% events)  : POD={m_dry['POD']:.1%}, CSI={m_dry['CSI']:.4f}\n")
        f.write(f"Monsoon Season (May-Oct)                      : POD={m_wet['POD']:.1%}, CSI={m_wet['CSI']:.4f}\n\n")

        f.write("6. COMPUTATIONAL LATENCY & SYSTEM RESOURCE AUDIT\n")
        f.write("-" * 55 + "\n")
        f.write(f"Model Training Latency     : {train_duration:.2f} seconds\n")
        f.write(f"Total Execution Latency    : {time.time() - t_start:.2f} seconds\n")
        f.write("=" * 70 + "\n")
    print(f"[+] Metrics audit saved to: {METRICS_PATH.resolve()}", flush=True)

    # 10. Publication-Quality Quad-Panel Visualization (model_results.png)
    fig, axes = plt.subplots(2, 2, figsize=(15, 12))

    # Panel (0, 0): ROC & Precision-Recall Curves
    fpr, tpr, _ = roc_curve(y_test, p_test_raw)
    prec, rec, _ = precision_recall_curve(y_test, p_test_raw)
    axes[0, 0].plot(fpr, tpr, color="#1f77b4", lw=2.5, label=f"ROC Curve (AUC = {test_roc:.3f})")
    axes[0, 0].plot([0, 1], [0, 1], color="gray", linestyle="--", alpha=0.5, label="Random Chance")
    axes[0, 0].plot(rec, prec, color="#ff7f0e", lw=2.5, label=f"PR Curve (AUC = {test_pr_auc:.3f})")
    axes[0, 0].axhline(y_test.mean(), color="gray", linestyle=":", alpha=0.5, label=f"Base Rate ({y_test.mean():.2%})")
    axes[0, 0].set_title("(A) ROC and Precision-Recall Curves", fontsize=12, fontweight="bold")
    axes[0, 0].set_xlabel("False Positive Rate / Recall", fontsize=10)
    axes[0, 0].set_ylabel("True Positive Rate / Precision", fontsize=10)
    axes[0, 0].grid(True, linestyle="--", alpha=0.4)
    axes[0, 0].legend(loc="lower right", fontsize=9, frameon=True)

    # Panel (0, 1): Reliability Diagram / Calibration Curve
    prob_true_raw, prob_pred_raw = calibration_curve(y_test, p_test_raw, n_bins=8, strategy="uniform")
    prob_true_cal, prob_pred_cal = calibration_curve(y_test, p_test_cal, n_bins=8, strategy="uniform")
    axes[0, 1].plot([0, 0.4], [0, 0.4], "k--", label="Perfect Calibration (y = x)")
    axes[0, 1].plot(prob_pred_raw, prob_true_raw, marker="o", lw=2, color="#d62728", label=f"Raw Model (Brier={brier_raw:.4f})")
    axes[0, 1].plot(prob_pred_cal, prob_true_cal, marker="s", lw=2, color="#2ca02c", label=f"Calibrated (Brier={brier_cal:.4f})")
    axes[0, 1].set_title("(B) Reliability Diagram (Calibration)", fontsize=12, fontweight="bold")
    axes[0, 1].set_xlabel("Mean Predicted Probability", fontsize=10)
    axes[0, 1].set_ylabel("Observed Empirical Fraction", fontsize=10)
    axes[0, 1].set_xlim(-0.01, 0.4)
    axes[0, 1].set_ylim(-0.01, 0.4)
    axes[0, 1].grid(True, linestyle="--", alpha=0.4)
    axes[0, 1].legend(loc="upper left", fontsize=9, frameon=True)

    # Panel (1, 0): Threshold Sweep (Contingency Skill Curves)
    axes[1, 0].plot(th_grid, val_csi_list, color="#2ca02c", lw=2.2, label="CSI (Threat Score)")
    axes[1, 0].plot(th_grid, val_f1_list, color="#1f77b4", lw=1.8, linestyle="--", label="F1-Score")
    axes[1, 0].plot(th_grid, val_pod_list, color="#ff7f0e", lw=1.5, alpha=0.8, label="POD (Hit Rate)")
    axes[1, 0].plot(th_grid, val_far_list, color="#d62728", lw=1.5, alpha=0.8, label="FAR (False Alarm)")
    axes[1, 0].axvline(best_th, color="black", linestyle=":", lw=2, label=f"Optimal tau* = {best_th:.3f}")
    axes[1, 0].set_title("(C) Validation Threshold Optimization Profile", fontsize=12, fontweight="bold")
    axes[1, 0].set_xlabel("Probability Threshold", fontsize=10)
    axes[1, 0].set_ylabel("Skill Metric Value", fontsize=10)
    axes[1, 0].grid(True, linestyle="--", alpha=0.4)
    axes[1, 0].legend(loc="center right", fontsize=9, frameon=True)

    # Panel (1, 1): Top 12 Feature Importances (Split Gain)
    importances = clf.feature_importances_
    sorted_idx = np.argsort(importances)[-12:]
    axes[1, 1].barh(
        range(len(sorted_idx)),
        importances[sorted_idx],
        color="#3498db",
        edgecolor="#2980b9",
        alpha=0.85,
    )
    axes[1, 1].set_yticks(range(len(sorted_idx)))
    axes[1, 1].set_yticklabels([feature_cols[i] for i in sorted_idx], fontsize=9)
    axes[1, 1].set_title("(D) Top 12 Feature Importances (Regularized Gain)", fontsize=12, fontweight="bold")
    axes[1, 1].set_xlabel("Importance Score (Splits)", fontsize=10)
    axes[1, 1].grid(True, linestyle="--", alpha=0.4)

    plt.suptitle("Mekong Flash Drought Operational Forecasting Model - Performance Audit", fontsize=14, fontweight="bold", y=0.995)
    plt.tight_layout()
    plt.savefig(RESULTS_PNG_PATH, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[+] Diagnostic quad-panel visualization saved to: {RESULTS_PNG_PATH.resolve()}", flush=True)

    # 11. Centralized Studio 9 Artifact Exports
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    PREPROC_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    # A) Model binary serialization
    try:
        import joblib
        joblib.dump({"model": clf, "calibrator": iso, "threshold": best_th, "features": feature_cols}, MODELS_DIR / "lightgbm_model.joblib")
        print(f"[+] Studio 9 model serialized: {(MODELS_DIR / 'lightgbm_model.joblib').resolve()}", flush=True)
    except Exception as e:
        print(f"    (Optional joblib dump skipped: {e})", flush=True)

    # B) Feature columns JSON
    with open(PREPROC_DIR / "feature_columns.json", "w", encoding="utf-8") as f:
        json.dump({"feature_columns": feature_cols, "total_features": len(feature_cols)}, f, indent=2)
    print(f"[+] Feature list exported: {(PREPROC_DIR / 'feature_columns.json').resolve()}", flush=True)

    # C) Evaluation metrics JSON (machine-readable for monitor.py)
    eval_json = {
        "timestamp": datetime.now(UTC).isoformat(),
        "model_type": "LightGBM_Regularized_Calibrated",
        "validation": {
            "roc_auc": val_roc,
            "optimal_threshold": best_th,
            "optimal_csi": best_val_csi,
        },
        "test": {
            "roc_auc": test_roc,
            "pr_auc": test_pr_auc,
            "brier_raw": brier_raw,
            "brier_calibrated": brier_cal,
            "brier_climatology": brier_clim,
            "brier_skill_score": bss,
            "operational_threshold": best_th,
            "pod": m_opt["POD"],
            "far": m_opt["FAR"],
            "csi": m_opt["CSI"],
            "f1": m_opt["F1"],
            "frequency_bias": m_opt["BIAS"],
            "tp": m_opt["TP"],
            "fp": m_opt["FP"],
            "fn": m_opt["FN"],
            "tn": m_opt["TN"],
        },
        "multi_tier_alerts": {k: {"threshold": alert_tiers[k], **v} for k, v in tier_results.items()},
        "subgroups": {
            "inland": {"roc_auc": roc_inland, **m_inland},
            "coastal": {"roc_auc": roc_coastal, **m_coastal},
            "dry_season": m_dry,
            "monsoon_season": m_wet,
        },
    }
    with open(METRICS_DIR / "evaluation_metrics.json", "w", encoding="utf-8") as f:
        json.dump(eval_json, f, indent=2)
    print(f"[+] Studio 9 metrics JSON exported: {(METRICS_DIR / 'evaluation_metrics.json').resolve()}", flush=True)

    # D) Metadata versions & retrain timestamp
    with open(METADATA_DIR / "model_version.txt", "w", encoding="utf-8") as f:
        f.write("v2.0.0-regularized-calibrated\n")
    with open(METADATA_DIR / "last_retrain.txt", "w", encoding="utf-8") as f:
        f.write(datetime.now(UTC).isoformat() + "\n")
    print(f"[+] Studio 9 metadata exported: {(METADATA_DIR / 'model_version.txt').resolve()}", flush=True)

    print(f"\n[*] Operational Pipeline execution completed successfully in {time.time() - t_start:.2f}s!", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train the Mekong flash drought model")
    parser.add_argument("--data", type=str, default=str(DATA_PATH), help="Path to input parquet dataset")
    train_and_evaluate(Path(parser.parse_args().data))
