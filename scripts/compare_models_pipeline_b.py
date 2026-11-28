"""Unified 5-Model Comparison Benchmark for Pipeline B (Mekong Flash Drought).

Trains and evaluates Climatology Baseline, Persistence Baseline, Logistic Regression,
Random Forest, and Regularized LightGBM (exact model.py configuration) on the identical
Pipeline B dataset, 36 numeric predictors, chronological partitions (2000-2014 Train,
2015-2018 Validation, 2019-2025 Test with 118 onset targets), and training-only
median imputation.

Outputs:
    reports/pipeline_b/model_comparison_metrics.csv
"""

import argparse
import sys
from pathlib import Path

import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.preprocessing import StandardScaler

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR / "src"))

from flashdrought.models.baselines import ClimatologyBaseline, PersistenceBaseline  # noqa: E402

DEFAULT_DATA_PATH = BASE_DIR / "data/processed/training_dataset.parquet"
OUT_CSV_PATH = BASE_DIR / "reports/pipeline_b/model_comparison_metrics.csv"

TRAIN_END_YEAR = 2014
VAL_START_YEAR = 2015
VAL_END_YEAR = 2018
TEST_START_YEAR = 2019
TEST_END_YEAR = 2025


def calculate_contingency(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float | int]:
    """Compute meteorological 2x2 contingency skill metrics."""
    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    pod = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    far = fp / (tp + fp) if (tp + fp) > 0 else 0.0
    csi = tp / (tp + fn + fp) if (tp + fn + fp) > 0 else 0.0
    cost = 15 * fn + fp
    return {"TP": tp, "FP": fp, "FN": fn, "POD": float(pod), "FAR": float(far), "CSI": float(csi), "Cost": cost}


def find_best_threshold(y_val: np.ndarray, p_val: np.ndarray, low: float, high: float) -> float:
    """Tune decision threshold on validation CSI with asymmetric cost tie-breaker."""
    best_th = (low + high) / 2.0
    best_csi = -1.0
    best_cost = 999999
    for th in np.linspace(low, high, 200):
        sc = calculate_contingency(y_val, (p_val >= th).astype(int))
        if sc["CSI"] > best_csi or (abs(sc["CSI"] - best_csi) < 1e-4 and sc["Cost"] < best_cost):
            best_csi = float(sc["CSI"])
            best_cost = int(sc["Cost"])
            best_th = float(th)
    return best_th


def fit_best_calibrator(p_val_raw: np.ndarray, y_val: np.ndarray, p_test_raw: np.ndarray) -> np.ndarray:
    """Select validation-Brier-optimal calibrator (Isotonic Regression vs Platt Scaling)."""
    iso = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
    iso.fit(p_val_raw, y_val)
    p_val_iso = np.clip(iso.predict(p_val_raw), 0.0, 1.0)
    brier_iso = float(brier_score_loss(y_val, p_val_iso))

    platt = LogisticRegression(solver="lbfgs", max_iter=1000)
    platt.fit(p_val_raw.reshape(-1, 1), y_val)
    p_val_platt = platt.predict_proba(p_val_raw.reshape(-1, 1))[:, 1]
    brier_platt = float(brier_score_loss(y_val, p_val_platt))

    if brier_iso <= brier_platt:
        return np.clip(iso.predict(p_test_raw), 0.0, 1.0)
    return platt.predict_proba(p_test_raw.reshape(-1, 1))[:, 1]


def evaluate_entry(
    name: str,
    threshold: float,
    y_test: np.ndarray,
    p_test_score: np.ndarray,
    p_test_brier: np.ndarray,
    brier_prior: float,
) -> dict[str, object]:
    """Assemble standardized benchmark record for a single candidate model."""
    metrics = calculate_contingency(y_test, (p_test_score >= threshold).astype(int))
    brier = float(brier_score_loss(y_test, p_test_brier))
    return {
        "Model": name,
        "Threshold": round(threshold, 4),
        "ROC_AUC": round(float(roc_auc_score(y_test, p_test_score)), 4),
        "PR_AUC": round(float(average_precision_score(y_test, p_test_score)), 4),
        "CSI": round(metrics["CSI"], 4),
        "POD": round(metrics["POD"], 4),
        "FAR": round(metrics["FAR"], 4),
        "Brier": round(brier, 6),
        "BSS_vs_prior": round(float(1.0 - (brier / brier_prior)), 4),
        "TP": metrics["TP"],
        "FP": metrics["FP"],
        "FN": metrics["FN"],
    }


def run_comparison(data_path: Path = DEFAULT_DATA_PATH) -> pd.DataFrame:
    """Execute unified 5-model chronological benchmark and export comparison CSV."""
    df = pd.read_parquet(data_path)
    df = df[df["target_7d"].notna()].copy()

    drop_cols = {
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
    }
    feature_cols = [c for c in df.columns if c not in drop_cols and pd.api.types.is_numeric_dtype(df[c])]

    df_train = df[df["year"] <= TRAIN_END_YEAR].copy()
    df_val = df[(df["year"] >= VAL_START_YEAR) & (df["year"] <= VAL_END_YEAR)].copy()
    df_test = df[(df["year"] >= TEST_START_YEAR) & (df["year"] <= TEST_END_YEAR)].copy()

    y_train = df_train["target_7d"].astype(int).to_numpy()
    y_val = df_val["target_7d"].astype(int).to_numpy()
    y_test = df_test["target_7d"].astype(int).to_numpy()

    train_medians = df_train[feature_cols].median().fillna(0.0)
    X_train = df_train[feature_cols].fillna(train_medians)
    X_val = df_val[feature_cols].fillna(train_medians)
    X_test = df_test[feature_cols].fillna(train_medians)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_val_scaled = scaler.transform(X_val)
    X_test_scaled = scaler.transform(X_test)

    brier_prior = float(brier_score_loss(y_test, np.full_like(y_test, float(y_train.mean()), dtype=float)))
    records: list[dict[str, object]] = []

    # 1. Climatology Baseline
    clim = ClimatologyBaseline().fit(df_train, target_col="target_7d")
    p_val_clim, p_test_clim = clim.predict_proba(df_val)[:, 1], clim.predict_proba(df_test)[:, 1]
    th_clim = find_best_threshold(y_val, p_val_clim, 0.005, 0.20)
    records.append(evaluate_entry("Climatology Baseline", th_clim, y_test, p_test_clim, p_test_clim, brier_prior))

    # 2. Persistence Baseline
    pers = PersistenceBaseline().fit(df_train, target_col="target_7d")
    p_val_pers, p_test_pers = pers.predict_proba(df_val)[:, 1], pers.predict_proba(df_test)[:, 1]
    th_pers = find_best_threshold(y_val, p_val_pers, 0.005, 0.50)
    records.append(evaluate_entry("Persistence Baseline", th_pers, y_test, p_test_pers, p_test_pers, brier_prior))

    # 3. Logistic Regression
    lr = LogisticRegression(C=0.1, l1_ratio=0.0, solver="lbfgs", max_iter=1000, class_weight="balanced", random_state=42)
    lr.fit(X_train_scaled, y_train)
    p_val_lr, p_test_lr = lr.predict_proba(X_val_scaled)[:, 1], lr.predict_proba(X_test_scaled)[:, 1]
    p_test_lr_cal = fit_best_calibrator(p_val_lr, y_val, p_test_lr)
    th_lr = find_best_threshold(y_val, p_val_lr, 0.01, 0.99)
    records.append(evaluate_entry("Logistic Regression", th_lr, y_test, p_test_lr, p_test_lr_cal, brier_prior))

    # 4. Random Forest
    rf = RandomForestClassifier(
        n_estimators=250,
        max_depth=10,
        min_samples_leaf=5,
        class_weight="balanced_subsample",
        n_jobs=-1,
        random_state=42,
    )
    rf.fit(X_train, y_train)
    p_val_rf, p_test_rf = rf.predict_proba(X_val)[:, 1], rf.predict_proba(X_test)[:, 1]
    p_test_rf_cal = fit_best_calibrator(p_val_rf, y_val, p_test_rf)
    th_rf = find_best_threshold(y_val, p_val_rf, 0.01, 0.99)
    records.append(evaluate_entry("Random Forest", th_rf, y_test, p_test_rf, p_test_rf_cal, brier_prior))

    # 5. LightGBM (exact model.py configuration)
    clf = lgb.LGBMClassifier(
        n_estimators=150,
        learning_rate=0.04,
        max_depth=3,
        num_leaves=7,
        colsample_bytree=0.5,
        subsample=0.8,
        subsample_freq=1,
        reg_alpha=0.1,
        reg_lambda=1.0,
        random_state=42,
        n_jobs=1,
        importance_type="gain",
        verbose=-1,
    )
    clf.fit(X_train, y_train)
    p_val_lgb, p_test_lgb = clf.predict_proba(X_val)[:, 1], clf.predict_proba(X_test)[:, 1]
    p_test_lgb_cal = fit_best_calibrator(p_val_lgb, y_val, p_test_lgb)
    th_lgb = find_best_threshold(y_val, p_val_lgb, 0.005, 0.20)
    records.append(evaluate_entry("LightGBM (Final)", th_lgb, y_test, p_test_lgb, p_test_lgb_cal, brier_prior))

    res_df = pd.DataFrame(records)
    OUT_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
    res_df.to_csv(OUT_CSV_PATH, index=False)
    print(res_df.to_string(index=False))
    print(f"[+] Exported unified model comparison CSV: {OUT_CSV_PATH}")
    return res_df


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run unified 5-model benchmark on Pipeline B dataset")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH, help="Path to Pipeline B parquet dataset")
    run_comparison(parser.parse_args().data)
