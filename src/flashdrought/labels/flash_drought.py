"""Flash Drought Onset identification and binary target generation.

Implements the peer-reviewed flash drought framework adapted for the tropical Mekong Delta:
1. Rapid Intensification: Pentad percentile drops from >= 40th percentile to <= 20th percentile
   within at most ``max_decline_pentads`` (default: 4 pentads / 20 days).
2. Agricultural Deficit / Dryness Criterion: At threshold crossing, soil moisture must also be
   at or below the 40th annual percentile (preventing monsoon break false positives).
3. Persistence Criterion: Soil moisture remains <= 20th pentad percentile for at least
   ``min_persistence_pentads`` (default: 1 or 2 pentads).
4. Cooldown Period: Minimum ``cooldown_pentads`` (default: 6 pentads / 30 days) between distinct events.
5. Target Horizon: target_7d = 1 if an onset occurs at t+1 or t+2.
   Crucially, at the end of the time series where t+1 or t+2 is unobservable, target_7d is assigned
   np.nan (right-censoring) rather than 0.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from flashdrought.io import load_parquet, save_parquet
from flashdrought.labels.percentiles import (
    calculate_empirical_percentile,
    compute_reference_climatologies,
)


def label_point_series(
    pdf: pd.DataFrame,
    pentad_clim: dict[tuple[str, int], np.ndarray],
    annual_dist: dict[str, np.ndarray],
    max_decline_pentads: int = 4,
    min_persistence_pentads: int = 1,
    cooldown_pentads: int = 6,
    annual_dryness_threshold: float = 40.0,
    onset_point: str = "decline_start",
) -> pd.DataFrame:
    """Identify flash drought onsets for a single point's pentad time series.

    Args:
        pdf: Pentad DataFrame for a single location, sorted chronologically.
        pentad_clim: Climatology dictionary mapping (point_id, pentad) to reference values.
        annual_dist: Climatology dictionary mapping point_id to sorted baseline values.
        max_decline_pentads: Maximum allowable pentads for drop from >=40% to <=20%.
        min_persistence_pentads: Minimum consecutive pentads soil moisture must stay <=20%.
        cooldown_pentads: Minimum pentads required between distinct onset events.
        annual_dryness_threshold: Upper percentile bound on annual baseline for dryness.
        onset_point: Either 'decline_start' (start of drop) or 'crossing' (pentad hitting <=20%).

    Returns:
        pd.DataFrame: Augmented DataFrame with columns 'rzsm_pentad_percentile',
            'rzsm_annual_percentile', 'is_onset', 'onset_id', 'target_7d'.

    Raises:
        ValueError: If the input series is empty or missing required columns.
    """
    if pdf.empty or "rzsm" not in pdf.columns:
        raise ValueError("Input series is empty or missing 'rzsm' column.")

    df = pdf.sort_values(["year", "pentad"]).copy().reset_index(drop=True)
    n = len(df)
    pid = str(df.at[0, "point_id"])

    # 1. Compute empirical pentad and annual percentiles
    pentad_pcts = np.zeros(n, dtype=float)
    annual_pcts = np.zeros(n, dtype=float)
    ann_ref = annual_dist.get(pid, np.array([]))

    for i in range(n):
        p = int(df.at[i, "pentad"])
        rzsm = float(df.at[i, "rzsm"])
        p_ref = pentad_clim.get((pid, p), np.array([]))
        pentad_pcts[i] = calculate_empirical_percentile(rzsm, p_ref)
        annual_pcts[i] = calculate_empirical_percentile(rzsm, ann_ref)

    df["rzsm_pentad_percentile"] = pentad_pcts
    df["rzsm_annual_percentile"] = annual_pcts

    # 2. Identify flash drought onsets
    is_onset = np.zeros(n, dtype=int)
    onset_id = np.zeros(n, dtype=int)
    current_event_id = 0
    last_onset_idx = -999

    for i in range(n):
        if i - last_onset_idx < cooldown_pentads:
            continue

        # Condition A: Start of decline must be at or above 40th percentile
        if pentad_pcts[i] < 40.0:
            continue

        # Condition B: Rapid decline to <= 20th percentile within max_decline_pentads
        crossing_found = False
        crossing_idx = -1
        for k in range(1, max_decline_pentads + 1):
            if i + k >= n:
                break
            if pentad_pcts[i + k] <= 20.0:
                crossing_found = True
                crossing_idx = i + k
                break

        if not crossing_found:
            continue

        # Condition C: Hydrological / Agricultural Deficit (Dryness Criterion)
        if annual_pcts[crossing_idx] > annual_dryness_threshold:
            continue

        # Condition D: Persistence Condition
        persisted = True
        for m in range(min_persistence_pentads):
            check_idx = crossing_idx + m
            if check_idx >= n or pentad_pcts[check_idx] > 20.0:
                persisted = False
                break

        if persisted:
            current_event_id += 1
            marked_idx = i if onset_point == "decline_start" else crossing_idx
            is_onset[marked_idx] = 1
            onset_id[marked_idx] = current_event_id
            last_onset_idx = marked_idx

    df["is_onset"] = is_onset
    df["onset_id"] = onset_id

    # 3. Target creation (t+1 or t+2) with proper right-censoring NaN
    target_7d = np.full(n, np.nan, dtype=float)
    # Observable interior range: 0 to n-3 inclusive
    for i in range(n - 2):
        if is_onset[i + 1] == 1 or is_onset[i + 2] == 1:
            target_7d[i] = 1.0
        else:
            target_7d[i] = 0.0

    # For the penultimate point (n-2), we can check i+1, but i+2 is unobservable
    if n >= 2:
        if is_onset[n - 1] == 1:
            target_7d[n - 2] = 1.0
        else:
            # Cannot confirm negative because t+2 is missing
            target_7d[n - 2] = np.nan

    # Last point (n-1) is strictly right-censored (no future observations)
    if n >= 1:
        target_7d[n - 1] = np.nan

    df["target_7d"] = target_7d
    return df


def generate_flash_drought_labels(
    pentad_path: Path,
    output_path: Path,
    ref_start_year: int = 2000,
    ref_end_year: int = 2014,
    max_decline_pentads: int = 4,
    min_persistence_pentads: int = 1,
    cooldown_pentads: int = 6,
    annual_dryness_threshold: float = 40.0,
    onset_point: str = "decline_start",
) -> pd.DataFrame:
    """Process all points in pentad dataset and output labeled dataset.

    Args:
        pentad_path: Path to interim pentad parquet dataset.
        output_path: Destination path for processed labeled parquet file.
        ref_start_year: Baseline start year (default: 2000).
        ref_end_year: Baseline end year (default: 2014).
        max_decline_pentads: Maximum allowable drop pentads (default: 4).
        min_persistence_pentads: Minimum persistence pentads (default: 1).
        cooldown_pentads: Cooldown pentads between events (default: 6).
        annual_dryness_threshold: Upper bound percentile on annual baseline (default: 40.0).
        onset_point: 'decline_start' or 'crossing'.

    Returns:
        pd.DataFrame: Concatenated DataFrame of all labeled point series.
    """
    df = load_parquet(pentad_path)
    pentad_clim, annual_dist = compute_reference_climatologies(
        df, ref_start_year=ref_start_year, ref_end_year=ref_end_year
    )

    labeled_series = []
    points = df["point_id"].unique()

    for pid in points:
        pdf = df[df["point_id"] == pid].copy()
        labeled_df = label_point_series(
            pdf=pdf,
            pentad_clim=pentad_clim,
            annual_dist=annual_dist,
            max_decline_pentads=max_decline_pentads,
            min_persistence_pentads=min_persistence_pentads,
            cooldown_pentads=cooldown_pentads,
            annual_dryness_threshold=annual_dryness_threshold,
            onset_point=onset_point,
        )
        labeled_series.append(labeled_df)

    full_labeled = pd.concat(labeled_series, ignore_index=True)
    save_parquet(full_labeled, output_path)
    return full_labeled
