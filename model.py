"""Operational Machine Learning Model Training & Evaluation Pipeline (Pipeline B).

Forecasting Mekong Flash Drought with 7-Day Lead Time.
COS40007 Applied Project Task 3: Scaling & Monitoring AI Systems.

Architecture & Enhancements:
1. Model: Regularized LightGBM with Bagging (depth=3, colsample=0.5, subsample=0.8,
   subsample_freq=1, reg_alpha=0.1, reg_lambda=1.0, importance_type="gain")
   to prevent overfitting on macro teleconnections and prioritize local hydrometeorological drivers.
2. Leakage-Free Preprocessing: Imputation medians computed strictly on the training set (2000-2014)
   and preserved in artifacts/preprocessing/feature_imputers.json.
3. Temporal Validation (2015-2018): Independent period for objective decision threshold tuning
   (maximizing Critical Success Index with asymmetric disaster cost minimization) and
   validation-gated probability calibration (comparing Isotonic Regression vs Platt Scaling).
4. Strict Independent Test Set (2019-2025): Rigorous hold-out evaluation on 7 full dry seasons.
5. Comprehensive Metric Exports:
   - reports/pipeline_b/test_predictions.csv (row-level predictions, scores, and alert tiers)
   - reports/pipeline_b/evaluation_metrics.json & evaluation_metrics.csv
   - reports/pipeline_b/confusion_matrix.csv
   - reports/pipeline_b/alert_tier_metrics.csv
   - reports/pipeline_b/subgroup_metrics.csv
   - reports/pipeline_b/run_manifest.json
6. Standalone Publication-Grade Figures in reports/pipeline_b/figures/:
   - fig_b_pr_curve.png
   - fig_b_roc_curve.png
   - fig_b_reliability.png
   - fig_b_threshold_csi.png
   - fig_b_confusion_matrix.png
   - fig_b_alert_tradeoff.png
7. Standardized Studio 9 Centralized Artifacts:
   - artifacts/models/lightgbm_model.joblib
   - artifacts/preprocessing/feature_columns.json
   - artifacts/preprocessing/feature_imputers.json
   - artifacts/metrics/evaluation_metrics.json
   - artifacts/metadata/model_version.txt & last_retrain.txt
   - metrics.txt & model_results.png (quad-panel diagnostic)
"""

import argparse
import hashlib
import json
import os
import platform
import sys
import time
import warnings
from datetime import UTC, datetime
from pathlib import Path

warnings.filterwarnings("ignore")

import joblib
import lightgbm as lgb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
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

# Centralized reports directories for Pipeline B
REPORTS_DIR = BASE_DIR / "reports"
PIPELINE_B_DIR = REPORTS_DIR / "pipeline_b"
FIGURES_B_DIR = PIPELINE_B_DIR / "figures"

# Centralized Studio 9 artifact directories
ARTIFACTS_DIR = BASE_DIR / "artifacts"
MODELS_DIR = ARTIFACTS_DIR / "models"
PREPROC_DIR = ARTIFACTS_DIR / "preprocessing"
METRICS_DIR = ARTIFACTS_DIR / "metrics"
METADATA_DIR = ARTIFACTS_DIR / "metadata"

# Temporal splits strictly aligned with configs/train.yaml & Pipeline B spec
TRAIN_END_YEAR = 2014
VAL_START_YEAR = 2015
VAL_END_YEAR = 2018
TEST_START_YEAR = 2019
TEST_END_YEAR = 2025


def compute_file_md5(file_path: Path) -> str:
    """Compute the MD5 hexadecimal digest of a file."""
    hash_md5 = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            hash_md5.update(chunk)
    return hash_md5.hexdigest()


def load_dataset(data_path: Path = DATA_PATH) -> pd.DataFrame:
    """Load the processed dataset from disk; fail loudly if it is missing."""
    if not data_path.exists():
        raise FileNotFoundError(
            f"Processed dataset not found at '{data_path}'. "
            "Please ensure the parquet dataset is present locally before training."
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
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    csi = tp / (tp + fn + fp) if (tp + fn + fp) > 0 else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0
    bias = (tp + fp) / (tp + fn) if (tp + fn) > 0 else 0.0
    cost = 15 * fn + fp
    return {
        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,
        "POD": float(pod),
        "FAR": float(far),
        "Precision": float(precision),
        "CSI": float(csi),
        "F1": float(f1),
        "BIAS": float(bias),
        "Cost": int(cost),
    }


def train_and_evaluate(data_path: Path = DATA_PATH) -> None:
    """Execute the end-to-end model training, threshold tuning, and evaluation pipeline."""
    t_start = time.time()
    print("=" * 70, flush=True)
    print("MEKONG FLASH DROUGHT FORECASTING - OPERATIONAL ML MODEL PIPELINE B", flush=True)
    print("=" * 70, flush=True)

    # Ensure output directories exist
    PIPELINE_B_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_B_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    PREPROC_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    METADATA_DIR.mkdir(parents=True, exist_ok=True)

    dataset_md5 = compute_file_md5(data_path)
    print(f"[*] Dataset MD5: {dataset_md5}", flush=True)

    df = load_dataset(data_path)

    # 1. Enforce target_7d explicitly - fail loudly if missing
    target_col = "target_7d"
    if target_col not in df.columns:
        raise KeyError(
            f"Target column '{target_col}' not found in dataset! "
            f"Pipeline B strictly requires '{target_col}' for 7-day lead time forecasting."
        )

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

    # 2. Temporal Splits (Strictly Chronological, Leakage-Free)
    train_mask = df["year"] <= TRAIN_END_YEAR
    val_mask = (df["year"] >= VAL_START_YEAR) & (df["year"] <= VAL_END_YEAR)
    test_mask = (df["year"] >= TEST_START_YEAR) & (df["year"] <= TEST_END_YEAR)

    y_train = df.loc[train_mask, target_col].astype(int)
    y_val = df.loc[val_mask, target_col].astype(int)
    y_test = df.loc[test_mask, target_col].astype(int)

    # Leakage-Free Imputation: Fit medians strictly on X_train
    X_train_raw = df.loc[train_mask, feature_cols]
    X_val_raw = df.loc[val_mask, feature_cols]
    X_test_raw = df.loc[test_mask, feature_cols]

    train_medians = X_train_raw.median().fillna(0.0)
    X_train = X_train_raw.fillna(train_medians)
    X_val = X_val_raw.fillna(train_medians)
    X_test = X_test_raw.fillna(train_medians)

    # Pre-flight data integrity validation
    assert len(X_train) > 0, "Training set is empty!"
    assert len(X_val) > 0, "Validation set is empty!"
    assert len(X_test) > 0, "Test set is empty!"
    assert y_train.nunique() >= 2, "Training set has only 1 class!"
    assert y_val.nunique() >= 2, "Validation set has only 1 class!"
    assert y_test.nunique() >= 2, "Test set has only 1 class!"
    assert not X_train.isna().any().any(), "Training set contains NaNs!"
    assert not X_test.isna().any().any(), "Test set contains NaNs!"

    print(f"[*] Training Split   (2000-{TRAIN_END_YEAR}) : {len(X_train):,} samples | Positives: {y_train.sum()} ({y_train.mean():.3%})", flush=True)
    print(f"[*] Validation Split ({VAL_START_YEAR}-{VAL_END_YEAR}) : {len(X_val):,} samples | Positives: {y_val.sum()} ({y_val.mean():.3%})", flush=True)
    print(f"[*] Test Split       ({TEST_START_YEAR}-{TEST_END_YEAR}) : {len(X_test):,} samples | Positives: {y_test.sum()} ({y_test.mean():.3%})", flush=True)
    print(f"[*] Feature Space    : {len(feature_cols)} features", flush=True)

    # 3. Optimized Regularized LightGBM Training (with Bagging and Regularization)
    clf = lgb.LGBMClassifier(
        n_estimators=150,
        learning_rate=0.04,
        max_depth=3,
        num_leaves=7,
        colsample_bytree=0.5,
        subsample=0.8,
        subsample_freq=1,      # Stochastic row bagging enabled
        reg_alpha=0.1,         # L1 regularization
        reg_lambda=1.0,        # L2 regularization
        random_state=42,
        n_jobs=1,
        importance_type="gain",
        verbose=-1,
    )

    t_train = time.time()
    clf.fit(X_train, y_train)
    train_duration = time.time() - t_train
    print(f"[*] LightGBM model trained successfully in {train_duration:.2f}s", flush=True)

    # 4. Predict Probabilities
    p_val_raw = clf.predict_proba(X_val)[:, 1]
    p_test_raw = clf.predict_proba(X_test)[:, 1]

    # 5. Model-Agnostic Probability Calibration Gated by Validation Brier Score
    brier_val_raw = float(brier_score_loss(y_val, p_val_raw))

    # Candidate A: Isotonic Regression
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
    iso.fit(p_val_raw, y_val.values)
    p_val_iso = np.clip(iso.predict(p_val_raw), 0.0, 1.0)
    brier_val_iso = float(brier_score_loss(y_val, p_val_iso))

    # Candidate B: Platt Scaling (Sigmoid / Logistic Regression)
    platt = LogisticRegression(solver="lbfgs", max_iter=1000)
    platt.fit(p_val_raw.reshape(-1, 1), y_val.values)
    p_val_platt = platt.predict_proba(p_val_raw.reshape(-1, 1))[:, 1]
    brier_val_platt = float(brier_score_loss(y_val, p_val_platt))

    # Select calibrator with minimal validation Brier loss
    cal_candidates = [
        ("isotonic", brier_val_iso, iso),
        ("platt", brier_val_platt, platt),
    ]
    cal_candidates.sort(key=lambda x: x[1])
    best_cal_name, best_val_cal_brier, best_calibrator = cal_candidates[0]

    if best_cal_name == "isotonic":
        p_test_cal = np.clip(iso.predict(p_test_raw), 0.0, 1.0)
    else:
        p_test_cal = platt.predict_proba(p_test_raw.reshape(-1, 1))[:, 1]

    print(f"[*] Calibration Selection on Validation: Raw={brier_val_raw:.6f} | Isotonic={brier_val_iso:.6f} | Platt={brier_val_platt:.6f}", flush=True)
    print(f"    -> Selected: '{best_cal_name}' (Val Brier={best_val_cal_brier:.6f})", flush=True)

    # 6. Discrimination & Probabilistic Skill Metrics
    val_roc = float(roc_auc_score(y_val, p_val_raw))
    test_roc = float(roc_auc_score(y_test, p_test_raw))
    test_pr_auc = float(average_precision_score(y_test, p_test_raw))
    brier_raw = float(brier_score_loss(y_test, p_test_raw))
    brier_cal = float(brier_score_loss(y_test, p_test_cal))

    # Climatology reference Brier score
    p_clim = float(y_train.mean())
    brier_clim = float(brier_score_loss(y_test, np.full_like(y_test, p_clim, dtype=float)))
    bss = float(1.0 - (brier_cal / brier_clim)) if brier_clim > 0 else 0.0

    # 7. Operational Decision Threshold Optimization on Validation Set
    # Maximizes CSI subject to minimizing asymmetric disaster cost: Cost = 15 * FN + 1 * FP
    th_grid = np.linspace(0.005, 0.20, 200)
    val_csi_list, val_f1_list, val_pod_list, val_far_list = [], [], [], []
    best_th = 0.04
    best_val_csi = -1.0
    best_val_cost = 999999
    y_v = y_val.values

    for th in th_grid:
        pred_v = (p_val_raw >= th).astype(int)
        sc = calculate_contingency_fast(y_v, pred_v)
        val_csi_list.append(sc["CSI"])
        val_f1_list.append(sc["F1"])
        val_pod_list.append(sc["POD"])
        val_far_list.append(sc["FAR"])
        # Primary objective: maximize CSI; Secondary tie-breaker: minimize asymmetric disaster cost
        if sc["CSI"] > best_val_csi or (abs(sc["CSI"] - best_val_csi) < 1e-4 and sc["Cost"] < best_val_cost):
            best_val_csi = sc["CSI"]
            best_val_cost = sc["Cost"]
            best_th = float(th)

    print(f"[*] Optimal Decision Threshold (Val CSI={best_val_csi:.4f}, Cost={best_val_cost}): tau* = {best_th:.4f}", flush=True)

    # 8. Evaluate on Test Set
    pred_test_opt = (p_test_raw >= best_th).astype(int)
    m_opt = calculate_contingency_fast(y_test.values, pred_test_opt)

    # Baseline Threshold (th = 0.15)
    pred_test_base = (p_test_raw >= 0.15).astype(int)
    m_base = calculate_contingency_fast(y_test.values, pred_test_base)

    # Multi-Tier Operational Warning System
    alert_tiers = {
        "Advisory (Early Warning)": 0.010,
        "Watch (Elevated Risk)": 0.025,
        "Warning (Imminent Onset)": best_th,
        "Emergency Critical Alert": 0.100,
    }
    tier_results = {}
    for tier_name, tier_th in alert_tiers.items():
        pred_tier = (p_test_raw >= tier_th).astype(int)
        tier_results[tier_name] = calculate_contingency_fast(y_test.values, pred_tier)

    # Subgroup Breakdown (Inland vs Coastal, Dry Season vs Wet Season)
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
    roc_dry = float(roc_auc_score(df_test.loc[dry_mask, "y_true"], df_test.loc[dry_mask, "p_pred"]))
    roc_wet = float(roc_auc_score(df_test.loc[wet_mask, "y_true"], df_test.loc[wet_mask, "p_pred"]))

    # 9. Print Terminal Performance Summary
    print("\n" + "=" * 70, flush=True)
    print("PIPELINE B PERFORMANCE AUDIT - TEST SET (2019-2025)", flush=True)
    print("=" * 70, flush=True)
    print(f"  • ROC-AUC Score (Val / Test) : {val_roc:.4f} / {test_roc:.4f}", flush=True)
    print(f"  • PR-AUC (Average Precision) : {test_pr_auc:.4f} (Base rate: {y_test.mean():.3%})", flush=True)
    print(f"  • Brier Score (Calibrated)   : {brier_cal:.5f} (Raw: {brier_raw:.5f})", flush=True)
    print(f"  • Brier Skill Score (BSS)    : {bss:.4f} (Ref Climatology: {brier_clim:.5f})", flush=True)
    print("-" * 70, flush=True)
    print(f"  [Operational Threshold tau* = {best_th:.4f}]", flush=True)
    print(f"  • POD (Prob. of Detection)   : {m_opt['POD']:.4f} ({m_opt['TP']}/{m_opt['TP']+m_opt['FN']} droughts detected)", flush=True)
    print(f"  • FAR (False Alarm Ratio)    : {m_opt['FAR']:.4f}", flush=True)
    print(f"  • Precision                  : {m_opt['Precision']:.4f}", flush=True)
    print(f"  • CSI (Critical Success Idx) : {m_opt['CSI']:.4f}", flush=True)
    print(f"  • F1-Score                   : {m_opt['F1']:.4f}", flush=True)
    print(f"  • Confusion Matrix           : TP={m_opt['TP']}, FP={m_opt['FP']}, FN={m_opt['FN']}, TN={m_opt['TN']}", flush=True)
    print("-" * 70, flush=True)
    print("  [Multi-Tier Operational Alerts]", flush=True)
    for t_name, t_metrics in tier_results.items():
        print(f"    - {t_name:<30} [th={alert_tiers[t_name]:.3f}]: "
              f"POD={t_metrics['POD']:5.1%} ({t_metrics['TP']:2d}/{m_opt['TP']+m_opt['FN']}) | "
              f"FAR={t_metrics['FAR']:5.1%} | Prec={t_metrics['Precision']:5.2%} | CSI={t_metrics['CSI']:.4f} | FP={t_metrics['FP']}", flush=True)
    print("-" * 70, flush=True)
    print("  [Subgroup & Regional Breakdown]", flush=True)
    print(f"    - Inland Provinces (ROC={roc_inland:.4f}): POD={m_inland['POD']:5.1%} ({m_inland['TP']:2d}/{m_inland['TP']+m_inland['FN']}) | CSI={m_inland['CSI']:.4f}", flush=True)
    print(f"    - Coastal Mangroves (ROC={roc_coastal:.4f}): POD={m_coastal['POD']:5.1%} ({m_coastal['TP']:2d}/{m_coastal['TP']+m_coastal['FN']}) | CSI={m_coastal['CSI']:.4f}", flush=True)
    print(f"    - Dry Season (Nov-Apr)       : POD={m_dry['POD']:5.1%} ({m_dry['TP']:2d}/{m_dry['TP']+m_dry['FN']}) | CSI={m_dry['CSI']:.4f}", flush=True)
    print(f"    - Monsoon Season (May-Oct)   : POD={m_wet['POD']:5.1%} ({m_wet['TP']:2d}/{m_wet['TP']+m_wet['FN']}) | CSI={m_wet['CSI']:.4f}", flush=True)
    print("=" * 70, flush=True)

    # 10. Assign Row-Level Alert Tiers
    assigned_tiers = []
    for p in p_test_raw:
        if p >= alert_tiers["Emergency Critical Alert"]:
            assigned_tiers.append("Emergency Critical Alert")
        elif p >= alert_tiers["Warning (Imminent Onset)"]:
            assigned_tiers.append("Warning (Imminent Onset)")
        elif p >= alert_tiers["Watch (Elevated Risk)"]:
            assigned_tiers.append("Watch (Elevated Risk)")
        elif p >= alert_tiers["Advisory (Early Warning)"]:
            assigned_tiers.append("Advisory (Early Warning)")
        else:
            assigned_tiers.append("None")

    # 11. EXPORT PREDICTIONS-LEVEL CSV
    meta_cols = [c for c in ["point_id", "lat", "lon", "year", "pentad", "month", "start_date", "end_date"] if c in df_test.columns]
    pred_df = df_test[meta_cols].copy()
    pred_df["y_true"] = y_test.values
    pred_df["prob_raw"] = np.round(p_test_raw, 7)
    pred_df["prob_calibrated"] = np.round(p_test_cal, 7)
    pred_df["operational_threshold"] = round(best_th, 4)
    pred_df["predicted_class"] = pred_test_opt
    pred_df["alert_tier"] = assigned_tiers

    pred_csv_path = PIPELINE_B_DIR / "test_predictions.csv"
    pred_df.to_csv(pred_csv_path, index=False)
    print(f"[+] Prediction-level CSV exported: {pred_csv_path} ({len(pred_df):,} rows)", flush=True)

    # 12. EXPORT MACHINE-READABLE EVALUATION METRICS
    # A) evaluation_metrics.json
    eval_json = {
        "timestamp": datetime.now(UTC).isoformat(),
        "model_version": "v2.1.0-bagging-calibrated-leakfree",
        "pipeline": "Pipeline_B_Operational",
        "dataset": {
            "path": str(data_path),
            "md5": dataset_md5,
            "total_rows": len(df),
            "feature_count": len(feature_cols),
            "target": target_col,
            "temporal_splits": {
                "train": {"start_year": 2000, "end_year": TRAIN_END_YEAR, "samples": len(X_train), "positives": int(y_train.sum()), "prevalence": float(y_train.mean())},
                "validation": {"start_year": VAL_START_YEAR, "end_year": VAL_END_YEAR, "samples": len(X_val), "positives": int(y_val.sum()), "prevalence": float(y_val.mean())},
                "test": {"start_year": TEST_START_YEAR, "end_year": TEST_END_YEAR, "samples": len(X_test), "positives": int(y_test.sum()), "prevalence": float(y_test.mean())},
            },
        },
        "validation_tuning": {
            "metric": "CSI",
            "optimal_threshold": best_th,
            "optimal_val_csi": best_val_csi,
            "optimal_val_cost": best_val_cost,
            "val_roc_auc": val_roc,
            "calibration_method": best_cal_name,
        },
        "test_evaluation": {
            "roc_auc": test_roc,
            "pr_auc": test_pr_auc,
            "brier_raw": brier_raw,
            "brier_calibrated": brier_cal,
            "brier_climatology": brier_clim,
            "brier_skill_score": bss,
            "operational_threshold": best_th,
            "pod": m_opt["POD"],
            "far": m_opt["FAR"],
            "precision": m_opt["Precision"],
            "csi": m_opt["CSI"],
            "f1": m_opt["F1"],
            "frequency_bias": m_opt["BIAS"],
            "cost": m_opt["Cost"],
            "tp": m_opt["TP"],
            "fp": m_opt["FP"],
            "fn": m_opt["FN"],
            "tn": m_opt["TN"],
        },
        "multi_tier_alerts": {k: {"threshold": alert_tiers[k], **v} for k, v in tier_results.items()},
        "subgroups": {
            "inland": {"samples": int(inland_mask.sum()), "positives": int(df_test.loc[inland_mask, "y_true"].sum()), "roc_auc": roc_inland, **m_inland},
            "coastal": {"samples": int(coastal_mask.sum()), "positives": int(df_test.loc[coastal_mask, "y_true"].sum()), "roc_auc": roc_coastal, **m_coastal},
            "dry_season": {"samples": int(dry_mask.sum()), "positives": int(df_test.loc[dry_mask, "y_true"].sum()), "roc_auc": roc_dry, **m_dry},
            "monsoon_season": {"samples": int(wet_mask.sum()), "positives": int(df_test.loc[wet_mask, "y_true"].sum()), "roc_auc": roc_wet, **m_wet},
        },
    }
    with open(PIPELINE_B_DIR / "evaluation_metrics.json", "w", encoding="utf-8") as f:
        json.dump(eval_json, f, indent=2)
    # Also save to Studio 9 centralized artifacts
    with open(METRICS_DIR / "evaluation_metrics.json", "w", encoding="utf-8") as f:
        json.dump(eval_json, f, indent=2)
    print(f"[+] Metrics JSON exported to: {PIPELINE_B_DIR / 'evaluation_metrics.json'}", flush=True)

    # B) evaluation_metrics.csv
    summary_metrics_df = pd.DataFrame([
        {"Metric": "Validation ROC-AUC", "Value": round(val_roc, 4)},
        {"Metric": "Validation Optimal CSI", "Value": round(best_val_csi, 4)},
        {"Metric": "Operational Threshold (tau*)", "Value": round(best_th, 4)},
        {"Metric": "Test ROC-AUC", "Value": round(test_roc, 4)},
        {"Metric": "Test PR-AUC (Average Precision)", "Value": round(test_pr_auc, 4)},
        {"Metric": "Test Base Rate Prevalence", "Value": round(float(y_test.mean()), 5)},
        {"Metric": "Probability of Detection (POD / Recall)", "Value": round(m_opt["POD"], 4)},
        {"Metric": "False Alarm Ratio (FAR)", "Value": round(m_opt["FAR"], 4)},
        {"Metric": "Precision (Positive Predictive Value)", "Value": round(m_opt["Precision"], 4)},
        {"Metric": "Critical Success Index (CSI / Threat Score)", "Value": round(m_opt["CSI"], 4)},
        {"Metric": "F1-Score", "Value": round(m_opt["F1"], 4)},
        {"Metric": "Frequency Bias", "Value": round(m_opt["BIAS"], 4)},
        {"Metric": "Asymmetric Operational Cost (15*FN + FP)", "Value": m_opt["Cost"]},
        {"Metric": "Brier Score (Calibrated)", "Value": round(brier_cal, 5)},
        {"Metric": "Brier Score (Raw)", "Value": round(brier_raw, 5)},
        {"Metric": "Brier Score (Climatology Reference)", "Value": round(brier_clim, 5)},
        {"Metric": "Brier Skill Score (BSS)", "Value": round(bss, 4)},
        {"Metric": "True Positives (TP)", "Value": m_opt["TP"]},
        {"Metric": "False Positives (FP)", "Value": m_opt["FP"]},
        {"Metric": "False Negatives (FN)", "Value": m_opt["FN"]},
        {"Metric": "True Negatives (TN)", "Value": m_opt["TN"]},
    ])
    summary_metrics_df.to_csv(PIPELINE_B_DIR / "evaluation_metrics.csv", index=False)

    # C) confusion_matrix.csv
    cm_df = pd.DataFrame([
        {"Threshold": best_th, "Actual": "Positive (1)", "Predicted_Positive (1)": m_opt["TP"], "Predicted_Negative (0)": m_opt["FN"], "Total_Actual": m_opt["TP"] + m_opt["FN"]},
        {"Threshold": best_th, "Actual": "Negative (0)", "Predicted_Positive (1)": m_opt["FP"], "Predicted_Negative (0)": m_opt["TN"], "Total_Actual": m_opt["FP"] + m_opt["TN"]},
    ])
    cm_df.to_csv(PIPELINE_B_DIR / "confusion_matrix.csv", index=False)

    # D) alert_tier_metrics.csv
    tiers_df = pd.DataFrame([
        {"Tier": k, "Threshold": alert_tiers[k], **v} for k, v in tier_results.items()
    ])
    tiers_df.to_csv(PIPELINE_B_DIR / "alert_tier_metrics.csv", index=False)

    # E) subgroup_metrics.csv
    subgroups_df = pd.DataFrame([
        {"Subgroup": "Inland Provinces (Agricultural)", "Samples": int(inland_mask.sum()), "Positives": int(df_test.loc[inland_mask, "y_true"].sum()), "Prevalence": round(float(df_test.loc[inland_mask, "y_true"].mean()), 4), "ROC_AUC": round(roc_inland, 4), **m_inland},
        {"Subgroup": "Coastal Mangroves (Buffer)", "Samples": int(coastal_mask.sum()), "Positives": int(df_test.loc[coastal_mask, "y_true"].sum()), "Prevalence": round(float(df_test.loc[coastal_mask, "y_true"].mean()), 4), "ROC_AUC": round(roc_coastal, 4), **m_coastal},
        {"Subgroup": "Dry Season (Nov - Apr)", "Samples": int(dry_mask.sum()), "Positives": int(df_test.loc[dry_mask, "y_true"].sum()), "Prevalence": round(float(df_test.loc[dry_mask, "y_true"].mean()), 4), "ROC_AUC": round(roc_dry, 4), **m_dry},
        {"Subgroup": "Monsoon Season (May - Oct)", "Samples": int(wet_mask.sum()), "Positives": int(df_test.loc[wet_mask, "y_true"].sum()), "Prevalence": round(float(df_test.loc[wet_mask, "y_true"].mean()), 4), "ROC_AUC": round(roc_wet, 4), **m_wet},
    ])
    subgroups_df.to_csv(PIPELINE_B_DIR / "subgroup_metrics.csv", index=False)

    # F) run_manifest.json
    manifest_data = {
        "execution_utc": datetime.now(UTC).isoformat(),
        "python_version": sys.version,
        "platform": platform.platform(),
        "lightgbm_version": lgb.__version__,
        "dataset_path": str(data_path.resolve()),
        "dataset_md5": dataset_md5,
        "total_rows": len(df),
        "feature_count": len(feature_cols),
        "target_column": target_col,
        "lightgbm_hyperparameters": clf.get_params(),
        "optimal_threshold": best_th,
        "calibration_model": best_cal_name,
        "output_files": [
            "reports/pipeline_b/test_predictions.csv",
            "reports/pipeline_b/evaluation_metrics.json",
            "reports/pipeline_b/evaluation_metrics.csv",
            "reports/pipeline_b/confusion_matrix.csv",
            "reports/pipeline_b/alert_tier_metrics.csv",
            "reports/pipeline_b/subgroup_metrics.csv",
            "reports/pipeline_b/figures/fig_b_pr_curve.png",
            "reports/pipeline_b/figures/fig_b_roc_curve.png",
            "reports/pipeline_b/figures/fig_b_reliability.png",
            "reports/pipeline_b/figures/fig_b_threshold_csi.png",
            "reports/pipeline_b/figures/fig_b_confusion_matrix.png",
            "reports/pipeline_b/figures/fig_b_alert_tradeoff.png",
            "artifacts/models/lightgbm_model.joblib",
            "artifacts/preprocessing/feature_imputers.json",
        ]
    }
    with open(PIPELINE_B_DIR / "run_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest_data, f, indent=2)
    print(f"[+] Run manifest exported to: {PIPELINE_B_DIR / 'run_manifest.json'}", flush=True)

    # 13. EXPORT STANDALONE HIGH-RESOLUTION FIGURES
    # A) Figure: PR Curve alone
    fig, ax = plt.subplots(figsize=(7, 5), dpi=300)
    prec, rec, pr_thresh = precision_recall_curve(y_test, p_test_raw)
    ax.plot(rec, prec, color="#1f77b4", lw=2.2, label=f"LightGBM PR Curve (AP = {test_pr_auc:.4f})")
    ax.axhline(y_test.mean(), color="#d62728", linestyle="--", lw=1.5, label=f"Prevalence Baseline ({y_test.mean():.3%})")
    # Mark the optimal threshold point
    idx_opt = np.argmin(np.abs(pr_thresh - best_th)) if len(pr_thresh) > 0 else 0
    if idx_opt < len(rec) and idx_opt < len(prec):
        ax.plot(rec[idx_opt], prec[idx_opt], "o", color="#ff7f0e", markersize=8,
                label=f"Operational Operating Point (tau* = {best_th:.4f}, POD = {m_opt['POD']:.1%})")
    ax.set_title("Mekong Flash Drought Precision-Recall Curve (Hold-out Test 2019-2025)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Recall (Probability of Detection)", fontsize=10)
    ax.set_ylabel("Precision", fontsize=10)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.01, 0.25)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper right", fontsize=8.5, frameon=True)
    plt.tight_layout()
    plt.savefig(FIGURES_B_DIR / "fig_b_pr_curve.png", dpi=300)
    plt.close()

    # B) Figure: ROC Curve alone
    fig, ax = plt.subplots(figsize=(7, 5), dpi=300)
    fpr, tpr, _ = roc_curve(y_test, p_test_raw)
    ax.plot(fpr, tpr, color="#1f77b4", lw=2.2, label=f"LightGBM (ROC AUC = {test_roc:.4f})")
    ax.plot([0, 1], [0, 1], color="gray", linestyle="--", lw=1.2, label="Random Chance (AUC = 0.5000)")
    ax.set_title("Mekong Flash Drought ROC Curve (Hold-out Test 2019-2025)", fontsize=11, fontweight="bold")
    ax.set_xlabel("False Positive Rate (1 - Specificity)", fontsize=10)
    ax.set_ylabel("True Positive Rate (Sensitivity / POD)", fontsize=10)
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=8.5, frameon=True)
    plt.tight_layout()
    plt.savefig(FIGURES_B_DIR / "fig_b_roc_curve.png", dpi=300)
    plt.close()

    # C) Figure: Reliability Diagram (Calibration Curve)
    fig, ax = plt.subplots(figsize=(7, 5), dpi=300)
    prob_true_raw, prob_pred_raw = calibration_curve(y_test, p_test_raw, n_bins=8, strategy="uniform")
    prob_true_cal, prob_pred_cal = calibration_curve(y_test, p_test_cal, n_bins=8, strategy="uniform")
    ax.plot([0, 0.35], [0, 0.35], "k--", lw=1.2, label="Perfect Calibration (y = x)")
    ax.plot(prob_pred_raw, prob_true_raw, marker="o", lw=1.8, color="#d62728", label=f"Raw Model (Brier = {brier_raw:.5f})")
    ax.plot(prob_pred_cal, prob_true_cal, marker="s", lw=2.0, color="#2ca02c", label=f"Calibrated ({best_cal_name.title()}, Brier = {brier_cal:.5f}, BSS = +{bss:.4f})")
    ax.set_title("Probability Calibration Reliability Diagram (Test 2019-2025)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Mean Predicted Probability", fontsize=10)
    ax.set_ylabel("Observed Empirical Fraction", fontsize=10)
    ax.set_xlim(-0.01, 0.35)
    ax.set_ylim(-0.01, 0.35)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", fontsize=8.5, frameon=True)
    plt.tight_layout()
    plt.savefig(FIGURES_B_DIR / "fig_b_reliability.png", dpi=300)
    plt.close()

    # D) Figure: Validation Threshold Optimization (CSI Curve)
    fig, ax = plt.subplots(figsize=(7, 5), dpi=300)
    ax.plot(th_grid, val_csi_list, color="#2ca02c", lw=2.2, label="Critical Success Index (CSI)")
    ax.plot(th_grid, val_f1_list, color="#1f77b4", lw=1.6, linestyle="--", label="F1-Score")
    ax.plot(th_grid, val_pod_list, color="#ff7f0e", lw=1.4, alpha=0.7, label="POD (Hit Rate)")
    ax.plot(th_grid, val_far_list, color="#d62728", lw=1.4, alpha=0.7, label="FAR (False Alarm Ratio)")
    ax.axvline(best_th, color="black", linestyle=":", lw=2, label=f"Optimal Threshold (tau* = {best_th:.4f}, CSI = {best_val_csi:.4f})")
    ax.set_title("Validation Threshold Optimization Profile (2015-2018)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Decision Threshold (Probability)", fontsize=10)
    ax.set_ylabel("Skill Score Value", fontsize=10)
    ax.set_xlim(0.005, 0.20)
    ax.set_ylim(-0.02, 1.02)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="center right", fontsize=8.5, frameon=True)
    plt.tight_layout()
    plt.savefig(FIGURES_B_DIR / "fig_b_threshold_csi.png", dpi=300)
    plt.close()

    # E) Figure: Confusion Matrix Heatmap
    fig, ax = plt.subplots(figsize=(6, 5), dpi=300)
    cm = np.array([[m_opt["TN"], m_opt["FP"]], [m_opt["FN"], m_opt["TP"]]])
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Blues)
    ax.figure.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    ax.set(xticks=np.arange(cm.shape[1]), yticks=np.arange(cm.shape[0]),
           xticklabels=["No Onset (0)", "Onset (1)"], yticklabels=["No Onset (0)", "Onset (1)"],
           title=f"Confusion Matrix on Test Set (tau* = {best_th:.4f})\nTotal: {len(X_test):,} Pentads",
           ylabel="Actual Observed Label", xlabel="Predicted Forecast Label")
    thresh_val = cm.max() / 2.0
    for i in range(cm.shape[0]):
        for j in range(cm.shape[1]):
            val = cm[i, j]
            pct = val / len(X_test) * 100
            ax.text(j, i, f"{val:,}\n({pct:.2f}%)", ha="center", va="center",
                    color="white" if val > thresh_val else "black", fontsize=11, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_B_DIR / "fig_b_confusion_matrix.png", dpi=300)
    plt.close()

    # F) Figure: Operational Alert Tiers Trade-off (Figure 9 from Report)
    fig, ax1 = plt.subplots(figsize=(7, 5), dpi=300)
    tier_labels = ["Advisory\n(th=0.010)", "Watch\n(th=0.025)", f"Warning\n(tau*={best_th:.3f})", "Emergency\n(th=0.100)"]
    pods = [tier_results[t]["POD"] * 100 for t in alert_tiers.keys()]
    precisions = [tier_results[t]["Precision"] * 100 for t in alert_tiers.keys()]
    x_pos = np.arange(len(tier_labels))
    width = 0.35

    bars1 = ax1.bar(x_pos - width/2, pods, width, label="Detection Rate (POD %)", color="#2b579a", edgecolor="black", alpha=0.9)
    ax2 = ax1.twinx()
    bars2 = ax2.bar(x_pos + width/2, precisions, width, label="Precision (%)", color="#e74c3c", edgecolor="black", alpha=0.9)

    ax1.set_ylabel("Detection Rate / POD (%)", color="#2b579a", fontsize=10, fontweight="bold")
    ax2.set_ylabel("Precision (%)", color="#e74c3c", fontsize=10, fontweight="bold")
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(tier_labels, fontsize=9.5)
    ax1.set_title("Operational Alert Tier Trade-off: Detection Rate vs Precision", fontsize=11, fontweight="bold")
    ax1.set_ylim(0, max(pods) * 1.15)
    ax2.set_ylim(0, max(precisions) * 1.35)
    ax1.grid(True, linestyle="--", alpha=0.3, axis="y")

    # Add data values on bars
    for bar in bars1:
        h = bar.get_height()
        ax1.text(bar.get_x() + bar.get_width()/2, h + 1.0, f"{h:.1f}%", ha="center", va="bottom", fontsize=8.5, color="#2b579a", fontweight="bold")
    for bar in bars2:
        h = bar.get_height()
        ax2.text(bar.get_x() + bar.get_width()/2, h + 0.3, f"{h:.2f}%", ha="center", va="bottom", fontsize=8.5, color="#e74c3c", fontweight="bold")

    lines1, labels1 = ax1.get_legend_handles_labels()
    lines2, labels2 = ax2.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper right", fontsize=8.5, frameon=True)

    plt.tight_layout()
    plt.savefig(FIGURES_B_DIR / "fig_b_alert_tradeoff.png", dpi=300)
    plt.close()

    print(f"[+] All 6 standalone figures exported to: {FIGURES_B_DIR.resolve()}", flush=True)

    # 14. Save Human-Readable metrics.txt
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        f.write("=" * 70 + "\n")
        f.write("MEKONG FLASH DROUGHT FORECASTING - PERFORMANCE AUDIT (PIPELINE B)\n")
        f.write("COS40007 Applied Project Task 3: Scaling & Monitoring AI Systems\n")
        f.write("=" * 70 + "\n\n")

        f.write("1. DATASET & TEMPORAL SPLIT ARCHITECTURE\n")
        f.write("-" * 55 + "\n")
        f.write(f"Dataset Path               : {data_path}\n")
        f.write(f"Dataset MD5 Hash           : {dataset_md5}\n")
        f.write(f"Total Observations         : {len(df):,}\n")
        f.write(f"Training Split (2000-2014) : {len(X_train):,} samples (Positives: {y_train.sum()}, Rate: {y_train.mean():.3%})\n")
        f.write(f"Validation Split (2015-2018): {len(X_val):,} samples (Positives: {y_val.sum()}, Rate: {y_val.mean():.3%})\n")
        f.write(f"Test Split (2019-2025)     : {len(X_test):,} samples (Positives: {y_test.sum()}, Rate: {y_test.mean():.3%})\n")
        f.write(f"Feature Space Dimensions   : {len(feature_cols)} features\n\n")

        f.write("2. DISCRIMINATION & PROBABILISTIC SKILL SCORES\n")
        f.write("-" * 55 + "\n")
        f.write(f"Validation ROC-AUC         : {val_roc:.4f}\n")
        f.write(f"Test ROC-AUC Score         : {test_roc:.4f}\n")
        f.write(f"PR-AUC (Average Precision) : {test_pr_auc:.4f}\n")
        f.write(f"Raw Brier Score Loss       : {brier_raw:.5f}\n")
        f.write(f"Calibrated Brier Score Loss: {brier_cal:.5f} ({best_cal_name})\n")
        f.write(f"Climatology Reference Brier: {brier_clim:.5f}\n")
        f.write(f"Brier Skill Score (BSS)    : {bss:.4f}\n\n")

        f.write("3. OPERATIONAL THRESHOLD PERFORMANCE COMPARISON\n")
        f.write("-" * 55 + "\n")
        f.write(f"Validation-Tuned Threshold : tau* = {best_th:.4f}\n")
        f.write(f"POD (Probability of Detect): {m_opt['POD']:.4f} ({m_opt['TP']}/{m_opt['TP']+m_opt['FN']} events)\n")
        f.write(f"FAR (False Alarm Ratio)    : {m_opt['FAR']:.4f}\n")
        f.write(f"Precision                  : {m_opt['Precision']:.4f}\n")
        f.write(f"CSI (Critical Success Idx) : {m_opt['CSI']:.4f}\n")
        f.write(f"F1-Score (Operational)     : {m_opt['F1']:.4f}\n")
        f.write(f"Frequency Bias             : {m_opt['BIAS']:.4f}\n")
        f.write(f"Asymmetric Disaster Cost   : {m_opt['Cost']}\n")
        f.write(f"Confusion Matrix (Test)    : TP={m_opt['TP']}, FP={m_opt['FP']}, FN={m_opt['FN']}, TN={m_opt['TN']}\n")
        f.write(f"Baseline F1 (th = 0.15)    : {m_base['F1']:.4f}\n")
        f.write(f"Baseline CSI (th = 0.15)   : {m_base['CSI']:.4f}\n\n")

        f.write("4. MULTI-TIER OPERATIONAL ALERT SYSTEM\n")
        f.write("-" * 55 + "\n")
        for t_name, t_metrics in tier_results.items():
            f.write(f"{t_name:<28} [th={alert_tiers[t_name]:.3f}]: "
                    f"POD={t_metrics['POD']:5.1%} ({t_metrics['TP']:2d}/{m_opt['TP']+m_opt['FN']}) | "
                    f"FAR={t_metrics['FAR']:5.1%} | Prec={t_metrics['Precision']:5.2%} | CSI={t_metrics['CSI']:.4f} | False Alarms={t_metrics['FP']}\n")
        f.write("\n")

        f.write("5. SUBGROUP REGIONAL & SEASONAL BREAKDOWN\n")
        f.write("-" * 55 + "\n")
        f.write(f"Inland Provinces (Dong Thap, An Giang, Can Tho): POD={m_inland['POD']:.1%}, CSI={m_inland['CSI']:.4f}, ROC={roc_inland:.4f}\n")
        f.write(f"Coastal Zone (Ca Mau, Bac Lieu, Ben Tre)      : POD={m_coastal['POD']:.1%}, CSI={m_coastal['CSI']:.4f}, ROC={roc_coastal:.4f}\n")
        f.write(f"Dry Season Dominance (Nov-Apr)                : POD={m_dry['POD']:.1%}, CSI={m_dry['CSI']:.4f}, ROC={roc_dry:.4f}\n")
        f.write(f"Monsoon Season (May-Oct)                      : POD={m_wet['POD']:.1%}, CSI={m_wet['CSI']:.4f}, ROC={roc_wet:.4f}\n\n")

        f.write("6. COMPUTATIONAL LATENCY & SYSTEM RESOURCE AUDIT\n")
        f.write("-" * 55 + "\n")
        f.write(f"Model Training Latency     : {train_duration:.2f} seconds\n")
        f.write(f"Total Execution Latency    : {time.time() - t_start:.2f} seconds\n")
        f.write("=" * 70 + "\n")
    print(f"[+] Human-readable metrics saved to: {METRICS_PATH.resolve()}", flush=True)

    # 15. Backward-Compatible Quad-Panel Visualization (model_results.png)
    fig, axes = plt.subplots(2, 2, figsize=(15, 12))
    fpr_q, tpr_q, _ = roc_curve(y_test, p_test_raw)
    prec_q, rec_q, _ = precision_recall_curve(y_test, p_test_raw)
    axes[0, 0].plot(fpr_q, tpr_q, color="#1f77b4", lw=2.5, label=f"ROC Curve (AUC = {test_roc:.3f})")
    axes[0, 0].plot([0, 1], [0, 1], color="gray", linestyle="--", alpha=0.5, label="Random Chance")
    axes[0, 0].plot(rec_q, prec_q, color="#ff7f0e", lw=2.5, label=f"PR Curve (AUC = {test_pr_auc:.3f})")
    axes[0, 0].axhline(y_test.mean(), color="gray", linestyle=":", alpha=0.5, label=f"Base Rate ({y_test.mean():.2%})")
    axes[0, 0].set_title("(A) ROC and Precision-Recall Curves", fontsize=12, fontweight="bold")
    axes[0, 0].set_xlabel("False Positive Rate / Recall", fontsize=10)
    axes[0, 0].set_ylabel("True Positive Rate / Precision", fontsize=10)
    axes[0, 0].grid(True, linestyle="--", alpha=0.4)
    axes[0, 0].legend(loc="lower right", fontsize=9, frameon=True)

    axes[0, 1].plot([0, 0.4], [0, 0.4], "k--", label="Perfect Calibration (y = x)")
    axes[0, 1].plot(prob_pred_raw, prob_true_raw, marker="o", lw=2, color="#d62728", label=f"Raw Model (Brier={brier_raw:.4f})")
    axes[0, 1].plot(prob_pred_cal, prob_true_cal, marker="s", lw=2, color="#2ca02c", label=f"Calibrated ({best_cal_name.title()}, Brier={brier_cal:.4f})")
    axes[0, 1].set_title("(B) Reliability Diagram (Calibration)", fontsize=12, fontweight="bold")
    axes[0, 1].set_xlabel("Mean Predicted Probability", fontsize=10)
    axes[0, 1].set_ylabel("Observed Empirical Fraction", fontsize=10)
    axes[0, 1].set_xlim(-0.01, 0.4)
    axes[0, 1].set_ylim(-0.01, 0.4)
    axes[0, 1].grid(True, linestyle="--", alpha=0.4)
    axes[0, 1].legend(loc="upper left", fontsize=9, frameon=True)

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

    # Feature Importance (Gain)
    importances = clf.feature_importances_
    sorted_idx = np.argsort(importances)[-12:]
    axes[1, 1].barh(range(len(sorted_idx)), importances[sorted_idx], color="#3498db", edgecolor="#2980b9", alpha=0.85)
    axes[1, 1].set_yticks(range(len(sorted_idx)))
    axes[1, 1].set_yticklabels([feature_cols[i] for i in sorted_idx], fontsize=9)
    axes[1, 1].set_title("(D) Top 12 Feature Importances (Regularized Gain)", fontsize=12, fontweight="bold")
    axes[1, 1].set_xlabel("Importance Score (Gain)", fontsize=10)
    axes[1, 1].grid(True, linestyle="--", alpha=0.4)

    plt.suptitle("Mekong Flash Drought Operational Forecasting Model - Performance Audit", fontsize=14, fontweight="bold", y=0.995)
    plt.tight_layout()
    plt.savefig(RESULTS_PNG_PATH, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"[+] Diagnostic quad-panel saved to: {RESULTS_PNG_PATH.resolve()}", flush=True)

    # 16. Centralized Studio 9 Artifact Exports
    model_artifact = {
        "model": clf,
        "calibrator": best_calibrator,
        "calibrator_type": best_cal_name,
        "threshold": best_th,
        "features": feature_cols,
        "medians": train_medians.to_dict(),
        "metrics": {
            "test_roc": test_roc,
            "test_pr_auc": test_pr_auc,
            "pod": m_opt["POD"],
            "far": m_opt["FAR"],
            "precision": m_opt["Precision"],
            "csi": m_opt["CSI"],
            "f1": m_opt["F1"],
            "brier_cal": brier_cal,
        }
    }
    model_save_path = MODELS_DIR / "lightgbm_model.joblib"
    joblib.dump(model_artifact, model_save_path)
    print(f"[+] Studio 9 model serialized successfully: {model_save_path.resolve()}", flush=True)

    with open(PREPROC_DIR / "feature_columns.json", "w", encoding="utf-8") as f:
        json.dump({"feature_columns": feature_cols, "total_features": len(feature_cols)}, f, indent=2)
    print(f"[+] Feature list exported: {(PREPROC_DIR / 'feature_columns.json').resolve()}", flush=True)

    with open(PREPROC_DIR / "feature_imputers.json", "w", encoding="utf-8") as f:
        json.dump(train_medians.to_dict(), f, indent=2)
    print(f"[+] Leak-free imputers exported: {(PREPROC_DIR / 'feature_imputers.json').resolve()}", flush=True)

    with open(METADATA_DIR / "model_version.txt", "w", encoding="utf-8") as f:
        f.write("v2.1.0-bagging-calibrated-leakfree\n")
    with open(METADATA_DIR / "last_retrain.txt", "w", encoding="utf-8") as f:
        f.write(datetime.now(UTC).isoformat() + "\n")
    print(f"[+] Studio 9 metadata exported: {(METADATA_DIR / 'model_version.txt').resolve()}", flush=True)

    print(f"\n[*] Operational Pipeline B execution completed successfully in {time.time() - t_start:.2f}s!", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train the Mekong flash drought model (Pipeline B)")
    parser.add_argument("--data", type=str, default=str(DATA_PATH), help="Path to input parquet dataset")
    train_and_evaluate(Path(parser.parse_args().data))
