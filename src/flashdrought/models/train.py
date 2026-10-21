"""Model training, calibration, and evaluation pipeline for Flash Drought forecasting.

Trains and evaluates:
1. Baselines: Climatology & Persistence
2. Linear: Logistic Regression (L2 regularized, standard scaled)
3. Ensembles: Random Forest & LightGBM
Applies isotonic probability calibration on the validation set to resolve probability inflation.
Logs runs, parameters, and metrics to MLflow, and saves trained artifacts to models/.
"""

from pathlib import Path
from typing import Any

import joblib
import lightgbm as lgb
import matplotlib.pyplot as plt
import mlflow
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    precision_recall_curve,
    roc_auc_score,
)
from sklearn.preprocessing import StandardScaler

from flashdrought.config import ProjectConfig
from flashdrought.io import load_parquet, save_csv
from flashdrought.models.baselines import ClimatologyBaseline, PersistenceBaseline
from flashdrought.models.calibration import (
    CalibratedModelWrapper,
    compute_brier_skill_score,
    plot_calibration_curves,
)
from flashdrought.models.splits import get_temporal_splits
from flashdrought.models.tuning import compute_contingency_metrics, find_optimal_threshold

PREDICTOR_COLS = [
    "rzsm_lag1",
    "rzsm_lag2",
    "rzsm_lag3",
    "rzsm_lag4",
    "rzsm_lag5",
    "rzsm_lag6",
    "swvl1_lag1",
    "swvl1_lag2",
    "swvl1_lag3",
    "rzsm_diff_1p",
    "rzsm_diff_2p",
    "rain_7d",
    "rain_14d",
    "rain_30d",
    "t2m_anomaly",
    "vpd_proxy",
    "ssrd_mj",
    "wind_ms",
    "pentad_sin",
    "pentad_cos",
    "rzsm_spatial_anomaly",
    "oni_lag1",
    "dist_coast_km",
    "is_coastal",
]
TARGET_COL = "target_7d"


def train_and_evaluate_models(
    dataset_path: Path,
    models_dir: Path,
    reports_dir: Path,
    figures_dir: Path,
    random_state: int = 42,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Execute training, probability calibration, threshold selection, and test evaluation.

    Args:
        dataset_path: Path to compiled 'flash_drought_dataset.parquet'.
        models_dir: Path to directory where model artifacts are saved.
        reports_dir: Path to directory where evaluation metrics CSV is written.
        figures_dir: Path to directory where evaluation plots are written.
        random_state: Random seed for reproducibility.

    Returns:
        Tuple[pd.DataFrame, Dict[str, Any]]:
            - Evaluation metrics summary DataFrame.
            - Dictionary of fitted, calibrated model objects.
    """
    df = load_parquet(dataset_path)
    df_train, df_val, df_test = get_temporal_splits(df, target_col=TARGET_COL)

    X_train = df_train[PREDICTOR_COLS].to_numpy()
    y_train = df_train[TARGET_COL].to_numpy(dtype=int)

    X_val = df_val[PREDICTOR_COLS].to_numpy()
    y_val = df_val[TARGET_COL].to_numpy(dtype=int)

    X_test = df_test[PREDICTOR_COLS].to_numpy()
    y_test = df_test[TARGET_COL].to_numpy(dtype=int)

    # Scaler for Logistic Regression (fit strictly on train)
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_val_scaled = scaler.transform(X_val)
    X_test_scaled = scaler.transform(X_test)

    # Setup MLflow tracking (SQLite backend for MLflow 3.x)
    mlflow.set_tracking_uri("sqlite:///mlflow.db")
    mlflow.set_experiment("flash_drought_mekong")

    models_dict: dict[str, Any] = {}
    eval_records: list[dict[str, Any]] = []
    test_prob_dict: dict[str, tuple[np.ndarray, np.ndarray]] = {}

    # -------------------------------------------------------------
    # 1. Climatology Baseline
    # -------------------------------------------------------------
    with mlflow.start_run(run_name="Climatology_Baseline"):
        clim_model = ClimatologyBaseline().fit(df_train, target_col=TARGET_COL)
        val_prob_clim = clim_model.predict_proba(df_val)[:, 1]
        best_thresh_clim, _, _ = find_optimal_threshold(y_val, val_prob_clim, criterion="CSI")
        test_prob_clim = clim_model.predict_proba(df_test)[:, 1]

        m_clim = compute_contingency_metrics(y_test, test_prob_clim, threshold=best_thresh_clim)
        brier_clim = float(brier_score_loss(y_test, test_prob_clim))
        pr_auc_clim = float(average_precision_score(y_test, test_prob_clim))
        roc_auc_clim = float(roc_auc_score(y_test, test_prob_clim))

        eval_records.append(
            {
                "Model": "Climatology Baseline",
                "Threshold": round(best_thresh_clim, 4),
                "POD": round(m_clim["POD"], 4),
                "FAR": round(m_clim["FAR"], 4),
                "CSI": round(m_clim["CSI"], 4),
                "PR_AUC": round(pr_auc_clim, 4),
                "ROC_AUC": round(roc_auc_clim, 4),
                "Brier": round(brier_clim, 5),
                "BSS": 0.0,
            }
        )
        test_prob_dict["Climatology Baseline"] = (y_test, test_prob_clim)
        models_dict["climatology"] = clim_model
        mlflow.log_metrics({"CSI": m_clim["CSI"], "PR_AUC": pr_auc_clim, "Brier": brier_clim})

    ref_brier = brier_clim

    # -------------------------------------------------------------
    # 2. Persistence Baseline
    # -------------------------------------------------------------
    with mlflow.start_run(run_name="Persistence_Baseline"):
        pers_model = PersistenceBaseline().fit(df_train, target_col=TARGET_COL)
        val_prob_pers = pers_model.predict_proba(df_val)[:, 1]
        best_thresh_pers, _, _ = find_optimal_threshold(y_val, val_prob_pers, criterion="CSI")
        test_prob_pers = pers_model.predict_proba(df_test)[:, 1]

        m_pers = compute_contingency_metrics(y_test, test_prob_pers, threshold=best_thresh_pers)
        brier_pers = float(brier_score_loss(y_test, test_prob_pers))
        pr_auc_pers = float(average_precision_score(y_test, test_prob_pers))
        roc_auc_pers = float(roc_auc_score(y_test, test_prob_pers))
        bss_pers = compute_brier_skill_score(brier_pers, ref_brier)

        eval_records.append(
            {
                "Model": "Persistence Baseline",
                "Threshold": round(best_thresh_pers, 4),
                "POD": round(m_pers["POD"], 4),
                "FAR": round(m_pers["FAR"], 4),
                "CSI": round(m_pers["CSI"], 4),
                "PR_AUC": round(pr_auc_pers, 4),
                "ROC_AUC": round(roc_auc_pers, 4),
                "Brier": round(brier_pers, 5),
                "BSS": round(bss_pers, 4),
            }
        )
        test_prob_dict["Persistence Baseline"] = (y_test, test_prob_pers)
        models_dict["persistence"] = pers_model
        mlflow.log_metrics({"CSI": m_pers["CSI"], "PR_AUC": pr_auc_pers, "Brier": brier_pers, "BSS": bss_pers})

    # -------------------------------------------------------------
    # 3. Logistic Regression (Calibrated)
    # -------------------------------------------------------------
    with mlflow.start_run(run_name="Logistic_Regression_Calibrated"):
        lr_base = LogisticRegression(
            C=0.1, penalty="l2", solver="lbfgs", max_iter=1000, class_weight="balanced", random_state=random_state
        )
        lr_base.fit(X_train_scaled, y_train)
        lr_calibrated = CalibratedModelWrapper(lr_base).fit_calibration(X_val_scaled, y_val)

        val_prob_lr = lr_calibrated.predict_proba(X_val_scaled)[:, 1]
        best_thresh_lr, _, _ = find_optimal_threshold(y_val, val_prob_lr, criterion="CSI")
        test_prob_lr = lr_calibrated.predict_proba(X_test_scaled)[:, 1]

        m_lr = compute_contingency_metrics(y_test, test_prob_lr, threshold=best_thresh_lr)
        brier_lr = float(brier_score_loss(y_test, test_prob_lr))
        pr_auc_lr = float(average_precision_score(y_test, test_prob_lr))
        roc_auc_lr = float(roc_auc_score(y_test, test_prob_lr))
        bss_lr = compute_brier_skill_score(brier_lr, ref_brier)

        eval_records.append(
            {
                "Model": "Logistic Regression (Calibrated)",
                "Threshold": round(best_thresh_lr, 4),
                "POD": round(m_lr["POD"], 4),
                "FAR": round(m_lr["FAR"], 4),
                "CSI": round(m_lr["CSI"], 4),
                "PR_AUC": round(pr_auc_lr, 4),
                "ROC_AUC": round(roc_auc_lr, 4),
                "Brier": round(brier_lr, 5),
                "BSS": round(bss_lr, 4),
            }
        )
        test_prob_dict["Logistic Regression"] = (y_test, test_prob_lr)
        models_dict["logistic_regression"] = lr_calibrated
        mlflow.log_metrics({"CSI": m_lr["CSI"], "PR_AUC": pr_auc_lr, "Brier": brier_lr, "BSS": bss_lr})

    # -------------------------------------------------------------
    # 4. Random Forest (Calibrated)
    # -------------------------------------------------------------
    with mlflow.start_run(run_name="Random_Forest_Calibrated"):
        rf_base = RandomForestClassifier(
            n_estimators=250,
            max_depth=10,
            min_samples_leaf=5,
            class_weight="balanced_subsample",
            n_jobs=-1,
            random_state=random_state,
        )
        rf_base.fit(X_train, y_train)
        rf_calibrated = CalibratedModelWrapper(rf_base).fit_calibration(X_val, y_val)

        val_prob_rf = rf_calibrated.predict_proba(X_val)[:, 1]
        best_thresh_rf, _, _ = find_optimal_threshold(y_val, val_prob_rf, criterion="CSI")
        test_prob_rf = rf_calibrated.predict_proba(X_test)[:, 1]

        m_rf = compute_contingency_metrics(y_test, test_prob_rf, threshold=best_thresh_rf)
        brier_rf = float(brier_score_loss(y_test, test_prob_rf))
        pr_auc_rf = float(average_precision_score(y_test, test_prob_rf))
        roc_auc_rf = float(roc_auc_score(y_test, test_prob_rf))
        bss_rf = compute_brier_skill_score(brier_rf, ref_brier)

        eval_records.append(
            {
                "Model": "Random Forest (Calibrated)",
                "Threshold": round(best_thresh_rf, 4),
                "POD": round(m_rf["POD"], 4),
                "FAR": round(m_rf["FAR"], 4),
                "CSI": round(m_rf["CSI"], 4),
                "PR_AUC": round(pr_auc_rf, 4),
                "ROC_AUC": round(roc_auc_rf, 4),
                "Brier": round(brier_rf, 5),
                "BSS": round(bss_rf, 4),
            }
        )
        test_prob_dict["Random Forest"] = (y_test, test_prob_rf)
        models_dict["random_forest"] = rf_calibrated
        mlflow.log_metrics({"CSI": m_rf["CSI"], "PR_AUC": pr_auc_rf, "Brier": brier_rf, "BSS": bss_rf})

    # -------------------------------------------------------------
    # 5. LightGBM (Calibrated)
    # -------------------------------------------------------------
    with mlflow.start_run(run_name="LightGBM_Calibrated"):
        lgb_base = lgb.LGBMClassifier(
            n_estimators=300,
            learning_rate=0.03,
            max_depth=6,
            num_leaves=31,
            min_child_samples=20,
            subsample=0.8,
            colsample_bytree=0.8,
            scale_pos_weight=5.0,
            n_jobs=-1,
            random_state=random_state,
            verbose=-1,
        )
        lgb_base.fit(X_train, y_train)
        lgb_calibrated = CalibratedModelWrapper(lgb_base).fit_calibration(X_val, y_val)

        val_prob_lgb = lgb_calibrated.predict_proba(X_val)[:, 1]
        best_thresh_lgb, _, _ = find_optimal_threshold(y_val, val_prob_lgb, criterion="CSI")
        test_prob_lgb = lgb_calibrated.predict_proba(X_test)[:, 1]

        m_lgb = compute_contingency_metrics(y_test, test_prob_lgb, threshold=best_thresh_lgb)
        brier_lgb = float(brier_score_loss(y_test, test_prob_lgb))
        pr_auc_lgb = float(average_precision_score(y_test, test_prob_lgb))
        roc_auc_lgb = float(roc_auc_score(y_test, test_prob_lgb))
        bss_lgb = compute_brier_skill_score(brier_lgb, ref_brier)

        eval_records.append(
            {
                "Model": "LightGBM (Calibrated)",
                "Threshold": round(best_thresh_lgb, 4),
                "POD": round(m_lgb["POD"], 4),
                "FAR": round(m_lgb["FAR"], 4),
                "CSI": round(m_lgb["CSI"], 4),
                "PR_AUC": round(pr_auc_lgb, 4),
                "ROC_AUC": round(roc_auc_lgb, 4),
                "Brier": round(brier_lgb, 5),
                "BSS": round(bss_lgb, 4),
            }
        )
        test_prob_dict["LightGBM"] = (y_test, test_prob_lgb)
        models_dict["lightgbm"] = lgb_calibrated
        mlflow.log_metrics({"CSI": m_lgb["CSI"], "PR_AUC": pr_auc_lgb, "Brier": brier_lgb, "BSS": bss_lgb})

    # Save summary table
    eval_df = pd.DataFrame(eval_records)
    save_csv(eval_df, reports_dir / "model_evaluation_metrics.csv")

    # Save model artifacts
    models_dir.mkdir(parents=True, exist_ok=True)
    lgb_base.booster_.save_model(str(models_dir / "lightgbm_best.txt"))
    joblib.dump(lgb_calibrated, models_dir / "calibrated_lightgbm.joblib")
    joblib.dump(rf_base, models_dir / "rf_model.joblib")
    joblib.dump(lr_base, models_dir / "lr_model.joblib")
    joblib.dump(scaler, models_dir / "scaler.joblib")

    # Generate Evaluation Figures
    figures_dir.mkdir(parents=True, exist_ok=True)
    plot_calibration_curves(test_prob_dict, figures_dir / "model_calibration_curve.png")

    # Plot Precision-Recall Curves
    plt.figure(figsize=(8, 6))
    for name, (yt, yp) in test_prob_dict.items():
        p, r, _ = precision_recall_curve(yt, yp)
        ap = average_precision_score(yt, yp)
        plt.plot(r, p, lw=2, label=f"{name} (PR-AUC = {ap:.3f})")
    no_skill = float(np.mean(y_test))
    plt.axhline(no_skill, color="gray", linestyle="--", label=f"No Skill ({no_skill:.3f})")
    plt.xlabel("Recall (Probability of Detection)", fontsize=11)
    plt.ylabel("Precision (1 - False Alarm Ratio)", fontsize=11)
    plt.title("Precision-Recall Curves on Test Set (2019-2026)", fontsize=13)
    plt.legend(loc="upper right", fontsize=9)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig(figures_dir / "model_pr_curves.png", dpi=200)
    plt.close()

    # Also save test risk predictions table for spatial mapping (covering 2019-2026)
    df_test_preds = df_test[["point_id", "lat", "lon", "year", "pentad", "start_date", "end_date", "target_7d"]].copy()
    df_test_preds["prob_flash_drought"] = test_prob_lgb
    df_test_preds["pred_flash_drought"] = (test_prob_lgb >= best_thresh_lgb).astype(int)
    save_csv(df_test_preds, reports_dir / "risk_map_predictions_test.csv")

    cfg = ProjectConfig()
    maps_dir = cfg.reports_dir / "maps"
    maps_dir.mkdir(parents=True, exist_ok=True)
    save_csv(df_test_preds, maps_dir / "risk_map_predictions.csv")

    return eval_df, models_dict


if __name__ == "__main__":
    cfg = ProjectConfig()
    train_and_evaluate_models(
        dataset_path=cfg.processed_dir / "flash_drought_dataset.parquet",
        models_dir=cfg.models_dir,
        reports_dir=cfg.reports_dir,
        figures_dir=cfg.figures_dir,
    )
