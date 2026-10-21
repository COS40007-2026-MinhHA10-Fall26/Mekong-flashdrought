"""Unit test suite for flash drought labeling and right-censoring logic."""

import numpy as np
import pandas as pd

from flashdrought.labels.flash_drought import label_point_series


def test_right_censoring_nan_at_series_end() -> None:
    """Verify that unobservable future targets at series end are np.nan, NOT 0."""
    n = 20
    df = pd.DataFrame(
        {
            "point_id": ["pt_test"] * n,
            "year": [2020] * n,
            "pentad": list(range(1, n + 1)),
            "rzsm": np.linspace(0.40, 0.10, n),
        }
    )

    pentad_clim = {("pt_test", p): np.linspace(0.10, 0.50, 50) for p in range(1, 74)}
    annual_dist = {"pt_test": np.linspace(0.10, 0.50, 100)}

    labeled = label_point_series(
        pdf=df,
        pentad_clim=pentad_clim,
        annual_dist=annual_dist,
        max_decline_pentads=4,
        min_persistence_pentads=1,
    )

    # Last element must be NaN (strictly right-censored)
    assert np.isnan(labeled["target_7d"].iloc[-1]), "End-of-series target must be NaN."
    # Penultimate element without onset must be NaN because t+2 is missing
    if labeled["is_onset"].iloc[-1] == 0:
        assert np.isnan(labeled["target_7d"].iloc[-2]), "Penultimate element must be NaN."


def test_rapid_decline_onset_identification() -> None:
    """Verify that a synthetic rapid decline event is properly identified."""
    n = 15
    rzsm_values = [0.45] * 5 + [0.35, 0.25, 0.15, 0.14, 0.13] + [0.30] * 5
    df = pd.DataFrame(
        {
            "point_id": ["pt_synth"] * n,
            "year": [2020] * n,
            "pentad": list(range(1, n + 1)),
            "rzsm": rzsm_values,
        }
    )

    ref = np.linspace(0.10, 0.50, 100)
    pentad_clim = {("pt_synth", p): ref for p in range(1, 74)}
    annual_dist = {"pt_synth": ref}

    labeled = label_point_series(
        pdf=df,
        pentad_clim=pentad_clim,
        annual_dist=annual_dist,
        max_decline_pentads=4,
        min_persistence_pentads=1,
        annual_dryness_threshold=50.0,
    )

    # Should detect exactly 1 onset
    assert labeled["is_onset"].sum() == 1, f"Expected 1 onset, got {labeled['is_onset'].sum()}"
    onset_idx = int(np.where(labeled["is_onset"] == 1)[0][0])
    # Target 7d at t-1 and t-2 relative to onset must be 1.0
    if onset_idx - 1 >= 0:
        assert labeled["target_7d"].iloc[onset_idx - 1] == 1.0
