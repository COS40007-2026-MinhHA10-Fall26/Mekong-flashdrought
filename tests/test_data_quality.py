"""Data quality test suite for interim datasets."""

import pytest

from flashdrought.config import ProjectConfig
from flashdrought.io import load_parquet


@pytest.fixture(scope="module")
def project_config() -> ProjectConfig:
    """Fixture returning the project configuration."""
    return ProjectConfig()


def test_pentad_data_exists_and_valid(project_config: ProjectConfig) -> None:
    """Verify that interim pentad dataset exists and satisfies physical bounds."""
    pentad_path = project_config.interim_dir / "pentad.parquet"
    assert pentad_path.exists(), "pentad.parquet does not exist."
    df = load_parquet(pentad_path)
    assert not df.empty, "pentad.parquet is empty."

    # Check 34 points
    unique_points = df["point_id"].unique()
    assert len(unique_points) == 34, f"Expected 34 points, found {len(unique_points)}"

    # Check physical soil moisture bounds
    assert (df["rzsm"] >= 0.0).all(), "Negative RZSM detected."
    assert (df["rzsm"] <= 0.70).all(), "Unphysically high RZSM (>0.70 m3/m3) detected."

    # Check non-negative rainfall
    assert (df["precip_mm"] >= 0.0).all(), "Negative precipitation detected in pentad dataset."


def test_daily_data_exists_and_valid(project_config: ProjectConfig) -> None:
    """Verify that interim daily dataset exists and has all 34 points."""
    daily_path = project_config.interim_dir / "daily.parquet"
    assert daily_path.exists(), "daily.parquet does not exist."
    df = load_parquet(daily_path)
    assert not df.empty, "daily.parquet is empty."
    assert len(df["point_id"].unique()) == 34, "Expected 34 points in daily data."
    assert (df["precip_mm"] >= 0.0).all(), "Negative precipitation detected in daily dataset."
