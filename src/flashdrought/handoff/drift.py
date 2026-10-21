"""Automated data drift detection algorithms for MLOps monitoring.

Implements:
1. Population Stability Index (PSI):
   - PSI < 0.10: No significant distribution drift.
   - 0.10 <= PSI < 0.25: Moderate drift, monitoring advised.
   - PSI >= 0.25: Significant drift, model retraining triggered.
2. Two-sample Kolmogorov-Smirnov (KS) test for continuous feature distributions.
"""

import numpy as np
from scipy import stats


def compute_feature_drift_psi(
    reference: np.ndarray,
    current: np.ndarray,
    num_bins: int = 10,
    epsilon: float = 1e-4,
) -> tuple[float, str]:
    """Calculate the Population Stability Index (PSI) between reference and current feature data.

    Args:
        reference: 1D array of reference baseline observations (e.g. training set).
        current: 1D array of new operational observations.
        num_bins: Number of quantile bins for discretization (default: 10).
        epsilon: Small smoothing constant to avoid division by zero or log of zero.

    Returns:
        Tuple[float, str]:
            - psi_score: Computed Population Stability Index.
            - drift_status: 'NO_DRIFT', 'MODERATE_DRIFT', or 'SIGNIFICANT_DRIFT'.
    """
    ref_clean = reference[~np.isnan(reference)]
    cur_clean = current[~np.isnan(current)]

    if len(ref_clean) == 0 or len(cur_clean) == 0:
        return 0.0, "NO_DRIFT"

    # Define quantile bin breakpoints based on the reference baseline
    quantiles = np.linspace(0, 100, num_bins + 1)
    bin_edges = np.percentile(ref_clean, quantiles)
    bin_edges[0] = -np.inf
    bin_edges[-1] = np.inf

    # Bin frequencies
    ref_counts, _ = np.histogram(ref_clean, bins=bin_edges)
    cur_counts, _ = np.histogram(cur_clean, bins=bin_edges)

    # Fractions with smoothing
    ref_pct = (ref_counts + epsilon) / (len(ref_clean) + epsilon * num_bins)
    cur_pct = (cur_counts + epsilon) / (len(cur_clean) + epsilon * num_bins)

    psi_value = np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct))
    psi_score = float(np.round(psi_value, 4))

    if psi_score < 0.10:
        status = "NO_DRIFT"
    elif psi_score < 0.25:
        status = "MODERATE_DRIFT"
    else:
        status = "SIGNIFICANT_DRIFT"

    return psi_score, status


def compute_ks_drift(
    reference: np.ndarray,
    current: np.ndarray,
    alpha: float = 0.01,
) -> tuple[float, float, bool]:
    """Perform two-sample Kolmogorov-Smirnov test to detect distribution divergence.

    Args:
        reference: Reference baseline array.
        current: Operational current sample array.
        alpha: Significance level threshold (default: 0.01).

    Returns:
        Tuple[float, float, bool]: (ks_statistic, p_value, is_drift_detected).
    """
    ref_clean = reference[~np.isnan(reference)]
    cur_clean = current[~np.isnan(current)]

    if len(ref_clean) == 0 or len(cur_clean) == 0:
        return 0.0, 1.0, False

    ks_stat, p_val = stats.ks_2samp(ref_clean, cur_clean)
    is_drift = bool(p_val < alpha)
    return float(ks_stat), float(p_val), is_drift
