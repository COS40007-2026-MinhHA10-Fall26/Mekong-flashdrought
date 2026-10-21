"""Unit tests for MLOps drift detection algorithms."""

import numpy as np

from flashdrought.handoff.drift import compute_feature_drift_psi, compute_ks_drift


def test_psi_identical_distribution_is_zero() -> None:
    """Identical distributions should produce PSI very close to 0 (< 0.05)."""
    np.random.seed(42)
    dist1 = np.random.normal(loc=0.25, scale=0.05, size=2000)
    dist2 = np.random.normal(loc=0.25, scale=0.05, size=2000)

    psi, status = compute_feature_drift_psi(dist1, dist2)
    assert psi < 0.05, f"Expected near zero PSI, got {psi}"
    assert status == "NO_DRIFT"


def test_psi_significant_shift_detection() -> None:
    """Significantly shifted distribution should trigger SIGNIFICANT_DRIFT (PSI >= 0.25)."""
    dist_ref = np.random.normal(loc=0.35, scale=0.05, size=2000)
    dist_shifted = np.random.normal(loc=0.15, scale=0.05, size=2000)

    psi, status = compute_feature_drift_psi(dist_ref, dist_shifted)
    assert psi >= 0.25, f"Expected PSI >= 0.25 for severe shift, got {psi}"
    assert status == "SIGNIFICANT_DRIFT"


def test_ks_drift_detection() -> None:
    """KS test should detect significant divergence between differing distributions."""
    dist_a = np.random.uniform(0.1, 0.4, size=1000)
    dist_b = np.random.uniform(0.3, 0.6, size=1000)

    ks_stat, p_val, is_drift = compute_ks_drift(dist_a, dist_b)
    assert is_drift is True, "KS test failed to detect divergent distributions."
    assert p_val < 0.01, f"Expected p-value < 0.01, got {p_val}"
