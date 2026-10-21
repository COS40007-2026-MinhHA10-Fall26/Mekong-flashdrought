"""Risk map prediction exporter for GIS map visualization and deployment.

Formats model inference outputs with validated probability bounds [0.0, 1.0], discrete
risk alerts, ISO date strings, coordinates, and strict JSON schema metadata for interactive GIS risk mapping.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from flashdrought.io import save_csv


def export_risk_map_predictions(
    test_df: pd.DataFrame,
    calibrated_probs: np.ndarray,
    threshold: float,
    output_path: Path,
) -> pd.DataFrame:
    """Format and export prediction tables for geographic visualization.

    Args:
        test_df: DataFrame containing point metadata ('point_id', 'lat', 'lon', 'year', 'pentad', etc.).
        calibrated_probs: Array of calibrated flash drought probabilities in [0.0, 1.0].
        threshold: Decision threshold for discrete alert triggering.
        output_path: Destination path for exported predictions CSV or Parquet.

    Returns:
        pd.DataFrame: Exported prediction table.

    Raises:
        ValueError: If predicted probabilities fall outside [0.0, 1.0].
    """
    if np.any(calibrated_probs < 0.0) or np.any(calibrated_probs > 1.0):
        raise ValueError("Calibrated probabilities must reside strictly within [0.0, 1.0].")

    cols = ["point_id", "lat", "lon", "year", "pentad", "start_date", "end_date"]
    if "rzsm" in test_df.columns:
        cols.append("rzsm")
    df_out = test_df[cols].copy()
    df_out["prob_flash_drought"] = np.round(calibrated_probs, 4)
    df_out["pred_flash_drought"] = (calibrated_probs >= threshold).astype(int)

    # Qualitative risk category for intuitive stakeholder display
    def _risk_level(p: float) -> str:
        if p >= threshold:
            return "HIGH"
        if p >= threshold * 0.5:
            return "MEDIUM"
        return "LOW"

    df_out["risk_category"] = df_out["prob_flash_drought"].apply(_risk_level)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    save_csv(df_out, output_path)
    return df_out
