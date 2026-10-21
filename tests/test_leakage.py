"""Data leakage and temporal split integrity verification tests."""

import numpy as np
import pandas as pd
import pytest

from flashdrought.config import ProjectConfig
from flashdrought.features.windows import compute_soil_moisture_lags
from flashdrought.io import load_parquet
from flashdrought.models.splits import get_temporal_splits
from flashdrought.models.train import TARGET_COL


def test_temporal_splits_disjoint_and_ordered() -> None:
    """Verify that Train, Val, and Test splits have non-overlapping year ranges."""
    cfg = ProjectConfig()
    dataset_path = cfg.processed_dir / "flash_drought_dataset.parquet"
    if not dataset_path.exists():
        pytest.skip("flash_drought_dataset.parquet not yet generated.")

    df = load_parquet(dataset_path)
    train_df, val_df, test_df = get_temporal_splits(df, target_col=TARGET_COL)

    train_years = set(train_df["year"].unique())
    val_years = set(val_df["year"].unique())
    test_years = set(test_df["year"].unique())

    # Check zero overlap
    assert train_years.isdisjoint(val_years), f"Train and Val overlap: {train_years & val_years}"
    assert val_years.isdisjoint(test_years), f"Val and Test overlap: {val_years & test_years}"
    assert train_years.isdisjoint(test_years), f"Train and Test overlap: {train_years & test_years}"

    # Check strict chronological order
    assert max(train_years) < min(val_years), "Train years must precede Val years."
    assert max(val_years) < min(test_years), "Val years must precede Test years."


def test_feature_calculation_future_invariance() -> None:
    """Ensure that modifying future soil moisture observations does not alter features at time t."""
    n = 20
    df = pd.DataFrame(
        {
            "point_id": ["pt_leak"] * n,
            "year": [2010] * n,
            "pentad": list(range(1, n + 1)),
            "rzsm": np.linspace(0.35, 0.20, n),
            "swvl1": np.linspace(0.30, 0.15, n),
        }
    )

    feat_orig = compute_soil_moisture_lags(df)
    val_at_t10_orig = feat_orig.loc[9, "rzsm_diff_1p"]

    # Perturb future observations at t >= 11
    df_perturbed = df.copy()
    df_perturbed.loc[10:, "rzsm"] = 0.99
    df_perturbed.loc[10:, "swvl1"] = 0.99

    feat_perturbed = compute_soil_moisture_lags(df_perturbed)
    val_at_t10_pert = feat_perturbed.loc[9, "rzsm_diff_1p"]

    # Feature at t=10 must be mathematically identical
    assert np.isclose(val_at_t10_orig, val_at_t10_pert), "Future modification altered past feature!"
