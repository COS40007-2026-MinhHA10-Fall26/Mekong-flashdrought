"""Subgroup stratification and diagnostic error analysis.

Analyzes performance across meteorological and geographical strata:
- Coastal (<= 35 km) vs Inland (> 35 km)
- Dry season (Pentads 67-73 and 1-24) vs Monsoon season (Pentads 25-66)
- ENSO Teleconnection phases: El Niño vs Neutral / La Niña
Outputs 'reports/subgroup_evaluation_metrics.csv' and detailed error diagnostics.
"""

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from flashdrought.evaluation.metrics import compute_all_metrics
from flashdrought.io import save_csv


def run_subgroup_error_analysis(
    test_df: pd.DataFrame,
    y_prob: np.ndarray,
    threshold: float,
    output_csv: Path,
) -> pd.DataFrame:
    """Evaluate model performance across distinct hydrological and geographic subgroups.

    Args:
        test_df: Held-out test DataFrame containing 'target_7d', 'is_coastal', 'pentad', 'oni_phase'.
        y_prob: Calibrated model probabilities for the test partition.
        threshold: Chosen decision threshold.
        output_csv: Destination path for subgroup evaluation metrics CSV.

    Returns:
        pd.DataFrame: Subgroup metrics comparison table.
    """
    df = test_df.copy().reset_index(drop=True)
    df["y_prob"] = y_prob
    y_true = df["target_7d"].to_numpy(dtype=int)

    # Subgroup masks
    is_coastal_mask = df["is_coastal"] == 1
    is_inland_mask = df["is_coastal"] == 0

    is_dry_season_mask = (df["pentad"] >= 67) | (df["pentad"] <= 24)
    is_monsoon_mask = ~is_dry_season_mask

    is_el_nino_mask = df["oni_phase"] == 1
    is_neutral_lanina_mask = df["oni_phase"] <= 0

    subgroups = [
        ("Overall Test (2019-2026)", np.ones(len(df), dtype=bool)),
        ("Coastal Zone (<= 35km)", is_coastal_mask.to_numpy()),
        ("Inland Zone (> 35km)", is_inland_mask.to_numpy()),
        ("Dry Season (Dec - Apr)", is_dry_season_mask.to_numpy()),
        ("Monsoon Season (May - Nov)", is_monsoon_mask.to_numpy()),
        ("El Nino Phases (Positive ONI)", is_el_nino_mask.to_numpy()),
        ("Neutral / La Nina Phases", is_neutral_lanina_mask.to_numpy()),
    ]

    records: list[dict[str, Any]] = []

    for name, mask in subgroups:
        sub_yt = y_true[mask]
        sub_yp = y_prob[mask]

        if len(sub_yt) == 0:
            continue

        m = compute_all_metrics(sub_yt, sub_yp, threshold=threshold)
        records.append(
            {
                "Subgroup": name,
                "Sample_Size": len(sub_yt),
                "Observed_Positives": int(sub_yt.sum()),
                "Observed_Prevalence": round(float(sub_yt.mean()), 4),
                "POD": round(m["POD"], 4),
                "FAR": round(m["FAR"], 4),
                "CSI": round(m["CSI"], 4),
                "PR_AUC": round(m["PR_AUC"], 4),
                "ROC_AUC": round(m["ROC_AUC"], 4),
                "Brier": round(m["Brier"], 5),
            }
        )

    sub_df = pd.DataFrame(records)
    output_csv.parent.mkdir(parents=True, exist_ok=True)
    save_csv(sub_df, output_csv)
    return sub_df
