"""Block bootstrap confidence interval estimation for meteorological verification metrics.

Resamples observations in blocks (year x spatial cluster) to preserve temporal and spatial
autocorrelation, providing realistic 95% confidence intervals on POD, FAR, CSI, PR-AUC, and Brier.
"""

import numpy as np
import pandas as pd

from flashdrought.evaluation.metrics import compute_all_metrics


def compute_block_bootstrap_ci(
    test_df: pd.DataFrame,
    y_prob: np.ndarray,
    threshold: float,
    n_bootstraps: int = 1000,
    confidence_level: float = 0.95,
    random_state: int = 42,
) -> dict[str, dict[str, float]]:
    """Estimate empirical block bootstrap confidence intervals for all metrics.

    Args:
        test_df: Test DataFrame containing 'year' and 'point_id'.
        y_prob: Model predicted probabilities on test set.
        threshold: Selected decision threshold.
        n_bootstraps: Number of bootstrap resamples (default: 1000).
        confidence_level: Nominal confidence level (default: 0.95).
        random_state: Random state for deterministic resampling.

    Returns:
        Dict[str, Dict[str, float]]: Mapping of metric_name -> {'mean': float, 'ci_lower': float, 'ci_upper': float}.
    """
    rng = np.random.RandomState(random_state)
    df = test_df.copy().reset_index(drop=True)
    df["y_prob"] = y_prob
    y_true_col = "target_7d"

    # Define unique block identifiers: (year, point_id)
    df["block_id"] = df["year"].astype(str) + "_" + df["point_id"].astype(str)
    unique_blocks = df["block_id"].unique()
    n_blocks = len(unique_blocks)

    bootstrap_metrics: dict[str, list] = {
        "POD": [],
        "FAR": [],
        "CSI": [],
        "PR_AUC": [],
        "Brier": [],
    }

    # Group index by block for fast vectorized assembly
    block_indices = df.groupby("block_id").indices

    for _ in range(n_bootstraps):
        sampled_blocks = rng.choice(unique_blocks, size=n_blocks, replace=True)
        sampled_idx = np.concatenate([block_indices[b] for b in sampled_blocks])

        y_t = df.iloc[sampled_idx][y_true_col].to_numpy(dtype=int)
        y_p = df.iloc[sampled_idx]["y_prob"].to_numpy(dtype=float)

        # Skip degenerate samples with no positive events
        if y_t.sum() == 0:
            continue

        m = compute_all_metrics(y_t, y_p, threshold=threshold)
        for k in bootstrap_metrics:
            bootstrap_metrics[k].append(m[k])

    alpha_lower = (1.0 - confidence_level) / 2.0 * 100.0
    alpha_upper = (1.0 + confidence_level) / 2.0 * 100.0

    results: dict[str, dict[str, float]] = {}
    for k, values in bootstrap_metrics.items():
        if len(values) > 0:
            arr = np.array(values)
            results[k] = {
                "mean": round(float(np.mean(arr)), 4),
                "ci_lower": round(float(np.percentile(arr, alpha_lower)), 4),
                "ci_upper": round(float(np.percentile(arr, alpha_upper)), 4),
            }
        else:
            results[k] = {"mean": 0.0, "ci_lower": 0.0, "ci_upper": 0.0}

    return results
