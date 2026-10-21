"""Cross-validation schemes: Expanding Window Temporal CV and Spatial Leave-Cluster-Out CV.

Ensures that model performance is not an artifact of a single arbitrary train/test split.
"""

from typing import Any

import lightgbm as lgb
import pandas as pd

from flashdrought.evaluation.metrics import compute_all_metrics
from flashdrought.models.calibration import CalibratedModelWrapper
from flashdrought.models.splits import get_spatial_clusters
from flashdrought.models.train import PREDICTOR_COLS, TARGET_COL
from flashdrought.models.tuning import find_optimal_threshold


def run_expanding_window_cv(
    df: pd.DataFrame,
    n_splits: int = 4,
    random_state: int = 42,
) -> pd.DataFrame:
    """Execute expanding-window time-series cross-validation.

    Folds:
    - Fold 1: Train 2000-2008, Test 2009-2012
    - Fold 2: Train 2000-2012, Test 2013-2016
    - Fold 3: Train 2000-2016, Test 2017-2020
    - Fold 4: Train 2000-2020, Test 2021-2025

    Args:
        df: Master dataset containing 'year' and features.
        n_splits: Number of temporal slices.
        random_state: Random state for model initialization.

    Returns:
        pd.DataFrame: Summary table of metrics across all temporal folds.
    """
    valid_df = df.dropna(subset=[TARGET_COL]).copy().reset_index(drop=True)
    splits = [
        ((2000, 2008), (2009, 2012)),
        ((2000, 2012), (2013, 2016)),
        ((2000, 2016), (2017, 2020)),
        ((2000, 2020), (2021, 2026)),
    ]

    fold_records: list[dict[str, Any]] = []

    for fold_idx, ((train_s, train_e), (test_s, test_e)) in enumerate(splits[:n_splits]):
        train_mask = (valid_df["year"] >= train_s) & (valid_df["year"] <= train_e)
        test_mask = (valid_df["year"] >= test_s) & (valid_df["year"] <= test_e)

        df_tr = valid_df[train_mask]
        df_te = valid_df[test_mask]

        # Use last 2 years of train as internal calibration/tuning set
        cal_s = train_e - 1
        sub_tr = df_tr[df_tr["year"] < cal_s]
        sub_val = df_tr[df_tr["year"] >= cal_s]

        X_tr = sub_tr[PREDICTOR_COLS].to_numpy()
        y_tr = sub_tr[TARGET_COL].to_numpy(dtype=int)

        X_val = sub_val[PREDICTOR_COLS].to_numpy()
        y_val = sub_val[TARGET_COL].to_numpy(dtype=int)

        X_te = df_te[PREDICTOR_COLS].to_numpy()
        y_te = df_te[TARGET_COL].to_numpy(dtype=int)

        model = lgb.LGBMClassifier(
            n_estimators=200,
            learning_rate=0.03,
            max_depth=6,
            scale_pos_weight=5.0,
            random_state=random_state,
            verbose=-1,
        )
        model.fit(X_tr, y_tr)
        calibrated = CalibratedModelWrapper(model).fit_calibration(X_val, y_val)

        val_probs = calibrated.predict_proba(X_val)[:, 1]
        best_thresh, _, _ = find_optimal_threshold(y_val, val_probs, criterion="CSI")

        test_probs = calibrated.predict_proba(X_te)[:, 1]
        m = compute_all_metrics(y_te, test_probs, threshold=best_thresh)

        fold_records.append(
            {
                "Fold": f"Fold {fold_idx + 1} ({train_s}-{train_e} -> {test_s}-{test_e})",
                "Train_Samples": len(X_tr),
                "Test_Samples": len(X_te),
                "Test_Positives": int(y_te.sum()),
                "Threshold": round(best_thresh, 4),
                "POD": round(m["POD"], 4),
                "FAR": round(m["FAR"], 4),
                "CSI": round(m["CSI"], 4),
                "PR_AUC": round(m["PR_AUC"], 4),
                "Brier": round(m["Brier"], 5),
            }
        )

    return pd.DataFrame(fold_records)


def run_spatial_cv(
    df: pd.DataFrame,
    random_state: int = 42,
) -> pd.DataFrame:
    """Execute Spatial Leave-Cluster-Out Cross-Validation across 4 quadrants.

    Args:
        df: Master dataset.
        random_state: Random state for models.

    Returns:
        pd.DataFrame: Performance metrics per held-out geographic quadrant.
    """
    valid_df = df.dropna(subset=[TARGET_COL]).copy().reset_index(drop=True)
    valid_df["cluster"] = get_spatial_clusters(valid_df)

    cluster_names = {
        0: "South-West (Coastal/Mangrove)",
        1: "South-East (Coastal/Estuary)",
        2: "North-West (Inland/Upper Delta)",
        3: "North-East (Inland/Tien River)",
    }

    records: list[dict[str, Any]] = []

    for c in sorted(cluster_names.keys()):
        train_df = valid_df[valid_df["cluster"] != c]
        test_df = valid_df[valid_df["cluster"] == c]

        # Use 2015-2018 in train clusters for validation/calibration
        sub_tr = train_df[(train_df["year"] < 2015) | (train_df["year"] > 2018)]
        sub_val = train_df[(train_df["year"] >= 2015) & (train_df["year"] <= 2018)]

        X_tr = sub_tr[PREDICTOR_COLS].to_numpy()
        y_tr = sub_tr[TARGET_COL].to_numpy(dtype=int)

        X_val = sub_val[PREDICTOR_COLS].to_numpy()
        y_val = sub_val[TARGET_COL].to_numpy(dtype=int)

        X_te = test_df[PREDICTOR_COLS].to_numpy()
        y_te = test_df[TARGET_COL].to_numpy(dtype=int)

        model = lgb.LGBMClassifier(
            n_estimators=200,
            learning_rate=0.03,
            max_depth=6,
            scale_pos_weight=5.0,
            random_state=random_state,
            verbose=-1,
        )
        model.fit(X_tr, y_tr)
        calibrated = CalibratedModelWrapper(model).fit_calibration(X_val, y_val)

        val_probs = calibrated.predict_proba(X_val)[:, 1]
        best_thresh, _, _ = find_optimal_threshold(y_val, val_probs, criterion="CSI")

        test_probs = calibrated.predict_proba(X_te)[:, 1]
        m = compute_all_metrics(y_te, test_probs, threshold=best_thresh)

        records.append(
            {
                "Held_Out_Cluster": cluster_names[c],
                "Test_Samples": len(X_te),
                "Test_Positives": int(y_te.sum()),
                "Threshold": round(best_thresh, 4),
                "POD": round(m["POD"], 4),
                "FAR": round(m["FAR"], 4),
                "CSI": round(m["CSI"], 4),
                "PR_AUC": round(m["PR_AUC"], 4),
                "Brier": round(m["Brier"], 5),
            }
        )

    return pd.DataFrame(records)
