"""Climatological percentile computation for soil moisture anomaly detection.

Implements stationary baseline percentile calculations:
- Strictly fits distributions over the training period (2000-2014) to prevent forward data leakage.
- Pentad-specific smoothing with a +/- 2 pentad circular window (representing a 25-day smoothing window).
- Location-specific annual baseline distribution for absolute agricultural dryness thresholds.
"""

import numpy as np
import pandas as pd


def compute_reference_climatologies(
    df: pd.DataFrame,
    ref_start_year: int = 2000,
    ref_end_year: int = 2014,
) -> tuple[dict[tuple[str, int], np.ndarray], dict[str, np.ndarray]]:
    """Compute smoothed pentad-specific and annual reference soil moisture distributions.

    Args:
        df: Pentad DataFrame containing 'point_id', 'year', 'pentad', and 'rzsm'.
        ref_start_year: Start year of the climatology baseline period (default: 2000).
        ref_end_year: End year of the climatology baseline period (default: 2014).

    Returns:
        Tuple[Dict[Tuple[str, int], np.ndarray], Dict[str, np.ndarray]]:
            - pentad_clim: Mapping of (point_id, pentad_number) -> sorted RZSM array.
            - annual_dist: Mapping of point_id -> sorted full-baseline RZSM array.

    Raises:
        ValueError: If the input DataFrame has no rows within the baseline period.
    """
    baseline_df = df[(df["year"] >= ref_start_year) & (df["year"] <= ref_end_year)].copy()
    if baseline_df.empty:
        raise ValueError(f"No data available in baseline window [{ref_start_year}, {ref_end_year}].")

    pentad_clim: dict[tuple[str, int], np.ndarray] = {}
    annual_dist: dict[str, np.ndarray] = {}
    points = baseline_df["point_id"].unique()

    for pid in points:
        pdf = baseline_df[baseline_df["point_id"] == pid]
        annual_dist[pid] = np.sort(pdf["rzsm"].dropna().values)

        pentad_vals = {p: pdf[pdf["pentad"] == p]["rzsm"].dropna().values for p in range(1, 74)}

        for p in range(1, 74):
            # Circular 5-pentad moving window (+/- 2 pentads)
            window_pentads = [(p + offset - 1) % 73 + 1 for offset in [-2, -1, 0, 1, 2]]
            vals = np.concatenate([pentad_vals[wp] for wp in window_pentads])
            pentad_clim[(pid, p)] = np.sort(vals)

    return pentad_clim, annual_dist


def calculate_empirical_percentile(value: float, reference_array: np.ndarray) -> float:
    """Calculate the empirical cumulative percentile of a value against a reference array.

    Args:
        value: Numeric value to evaluate.
        reference_array: Sorted 1D array of reference values.

    Returns:
        float: Cumulative percentile between 0.0 and 100.0, or np.nan if value is NaN.
    """
    if np.isnan(value) or len(reference_array) == 0:
        return float(np.nan)
    pos = np.searchsorted(reference_array, value, side="right")
    return float((pos / len(reference_array)) * 100.0)
