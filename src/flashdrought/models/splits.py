"""Temporal and spatial dataset partitioning for evaluation without leakage.

Enforces:
- Temporal chronological splits:
    - Train: 2000-2014 (15 years)
    - Validation: 2015-2018 (4 years, covers 2015-2016 severe El Niño)
    - Test: 2019-2025 (7 years, covers 2019-2020 historic drought)
    - Prospective / Real-Time: 2026
- Filters right-censored targets (NaN) from supervised training/testing partitions.
- Spatial geographic clustering for spatial cross-validation.
"""

import pandas as pd


def get_temporal_splits(
    df: pd.DataFrame,
    target_col: str = "target_7d",
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split the feature dataset into temporal partitions, excluding NaN targets.

    Args:
        df: Master feature DataFrame containing 'year' and target_col.
        target_col: Name of binary prediction target column (default: 'target_7d').

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]: (train_df, val_df, test_df).

    Raises:
        ValueError: If any partition results in an empty DataFrame.
    """
    valid_df = df.dropna(subset=[target_col]).copy()

    train_df = valid_df[(valid_df["year"] >= 2000) & (valid_df["year"] <= 2014)].reset_index(drop=True)
    val_df = valid_df[(valid_df["year"] >= 2015) & (valid_df["year"] <= 2018)].reset_index(drop=True)
    test_df = valid_df[(valid_df["year"] >= 2019) & (valid_df["year"] <= 2026)].reset_index(drop=True)

    if train_df.empty or val_df.empty or test_df.empty:
        raise ValueError("One or more temporal partitions are empty. Check dataset year range.")

    return train_df, val_df, test_df


def get_spatial_clusters(df: pd.DataFrame) -> pd.Series:
    """Assign geographic quadrants (clusters) to each row based on coordinates.

    Clusters:
    - Cluster 0: South-West (lat <= 9.6, lon <= 105.7)
    - Cluster 1: South-East (lat <= 9.6, lon > 105.7)
    - Cluster 2: North-West (lat > 9.6, lon <= 105.7)
    - Cluster 3: North-East (lat > 9.6, lon > 105.7)

    Args:
        df: DataFrame containing 'lat' and 'lon'.

    Returns:
        pd.Series: Integer series of cluster labels (0, 1, 2, 3).
    """
    clusters = pd.Series(0, index=df.index, name="spatial_cluster")
    c1 = (df["lat"] <= 9.6) & (df["lon"] > 105.7)
    c2 = (df["lat"] > 9.6) & (df["lon"] <= 105.7)
    c3 = (df["lat"] > 9.6) & (df["lon"] > 105.7)
    clusters[c1] = 1
    clusters[c2] = 2
    clusters[c3] = 3
    return clusters
