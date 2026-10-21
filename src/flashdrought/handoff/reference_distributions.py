"""Export reference baseline distributions for MLOps drift monitoring.

Computes summary statistics (mean, std, 5th, 25th, 50th, 75th, 95th percentiles)
on the reference training set (2000-2014) and exports them in JSON and CSV formats.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from flashdrought.io import save_csv
from flashdrought.models.train import PREDICTOR_COLS


def export_reference_distributions(
    train_df: pd.DataFrame,
    output_dir: Path,
) -> dict[str, dict[str, float]]:
    """Compute and serialize reference distributions for all input features.

    Args:
        train_df: Training set DataFrame containing PREDICTOR_COLS.
        output_dir: Directory where reference_feature_distributions.json and .csv will be saved.

    Returns:
        Dict[str, Dict[str, float]]: Feature summary statistics dictionary.
    """
    stats_dict: dict[str, dict[str, float]] = {}
    csv_rows = []

    for col in PREDICTOR_COLS:
        vals = train_df[col].dropna().to_numpy()
        col_stats = {
            "mean": float(vals.mean()),
            "std": float(vals.std()),
            "p05": float(np.percentile(vals, 5)),
            "p25": float(np.percentile(vals, 25)),
            "p50": float(np.percentile(vals, 50)),
            "p75": float(np.percentile(vals, 75)),
            "p95": float(np.percentile(vals, 95)),
        }
        stats_dict[col] = col_stats
        csv_rows.append({"feature": col, **col_stats})

    output_dir.mkdir(parents=True, exist_ok=True)

    json_path = output_dir / "reference_feature_distributions.json"
    with json_path.open("w", encoding="utf-8") as f:
        json.dump(stats_dict, f, indent=2)

    df_csv = pd.DataFrame(csv_rows)
    save_csv(df_csv, output_dir / "reference_feature_distributions.csv")

    return stats_dict
