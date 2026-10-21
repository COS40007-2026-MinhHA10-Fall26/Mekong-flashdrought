"""Master feature matrix construction module for Flash Drought prediction.

Integrates antecedent soil moisture lags, rolling precipitation, atmospheric evaporative
demand proxies, NOAA ONI teleconnections, and spatial/topographical descriptors into a
unified, leak-free tabular dataset.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from flashdrought.config import ProjectConfig
from flashdrought.features.climatology import (
    compute_cyclical_pentad_encoding,
    compute_temperature_anomalies,
    compute_vpd_proxy,
)
from flashdrought.features.enso import get_lagged_oni_series
from flashdrought.features.windows import compute_rolling_rainfall, compute_soil_moisture_lags
from flashdrought.io import load_parquet, save_parquet

# Coastal reference line coordinates approximating Mekong Delta coastline
COASTLINE_REF_POINTS = np.array(
    [
        [8.6, 104.8],
        [9.2, 105.7],
        [9.6, 106.6],
        [10.2, 106.9],
        [10.4, 107.1],
    ]
)


def compute_distance_to_coast_km(lat: float, lon: float) -> float:
    """Compute approximate minimum distance in kilometers from a coordinate to the Mekong coast.

    Args:
        lat: Latitude in decimal degrees.
        lon: Longitude in decimal degrees.

    Returns:
        float: Minimum distance to the coast in kilometers.
    """
    # Simple equirectangular distance approximation (accurate within ~1 km for local delta domain)
    dlat = (COASTLINE_REF_POINTS[:, 0] - lat) * 111.0
    dlon = (COASTLINE_REF_POINTS[:, 1] - lon) * 111.0 * np.cos(np.radians(lat))
    distances = np.hypot(dlat, dlon)
    return float(np.min(distances))


def build_feature_dataset(
    labeled_pentad_path: Path,
    daily_path: Path,
    raw_dir: Path,
    output_path: Path,
    coastal_thresh_km: float = 35.0,
) -> pd.DataFrame:
    """Compile the full feature matrix from interim daily and labeled pentad datasets.

    Args:
        labeled_pentad_path: Path to 'pentad_labeled.parquet'.
        daily_path: Path to 'daily.parquet'.
        raw_dir: Path to raw directory containing ONI data.
        output_path: Path where compiled 'flash_drought_dataset.parquet' will be written.
        coastal_thresh_km: Distance threshold in km to designate coastal zones (default: 35.0).

    Returns:
        pd.DataFrame: Completed feature DataFrame ready for model splitting and training.
    """
    pentad_df = load_parquet(labeled_pentad_path)
    daily_df = load_parquet(daily_path)

    # 1. Rolling Rainfall
    rolling_rain = compute_rolling_rainfall(daily_df)
    rolling_rain = rolling_rain.rename(columns={"date_str": "end_date_str"})
    pentad_df["end_date_str"] = pd.to_datetime(pentad_df["end_date"]).dt.strftime("%Y-%m-%d")
    df = pd.merge(pentad_df, rolling_rain, on=["point_id", "end_date_str"], how="left")

    # 2. Antecedent Soil Moisture Lags and Depletion Rates
    df = compute_soil_moisture_lags(df)

    # 3. Atmospheric demand proxies and Climatology Anomalies
    df["t2m_anomaly"] = compute_temperature_anomalies(df, baseline_start=2000, baseline_end=2014)
    df["vpd_proxy"] = compute_vpd_proxy(df)
    sin_feat, cos_feat = compute_cyclical_pentad_encoding(df["pentad"])
    df["pentad_sin"] = sin_feat
    df["pentad_cos"] = cos_feat

    # 4. Regional Domain Spatial Context (local RZSM - regional mean RZSM at same pentad)
    domain_mean = df.groupby(["year", "pentad"])["rzsm"].transform("mean")
    df["rzsm_spatial_anomaly"] = df["rzsm"] - domain_mean

    # 5. NOAA ONI Teleconnection Features
    df["month"] = pd.to_datetime(df["start_date"]).dt.month
    oni_df = get_lagged_oni_series(raw_dir)
    df = pd.merge(df, oni_df, on=["year", "month"], how="left")
    df["oni_lag1"] = df["oni_lag1"].fillna(0.0)
    df["oni_phase"] = df["oni_phase"].fillna(0)

    # 6. Geographical & Coastal Features
    point_coords = df[["point_id", "lat", "lon"]].drop_duplicates()
    coast_map = {row.point_id: compute_distance_to_coast_km(row.lat, row.lon) for row in point_coords.itertuples()}
    df["dist_coast_km"] = df["point_id"].map(coast_map)
    df["is_coastal"] = (df["dist_coast_km"] <= coastal_thresh_km).astype(int)

    # Clean warmup rows (where lag features are NaN during first 6 pentads of year 2000)
    # Note: target_7d can be NaN at the end of the series due to right-censoring, which is preserved.
    feature_columns = [
        "rzsm_lag1",
        "rzsm_lag2",
        "rzsm_lag3",
        "rzsm_lag4",
        "rzsm_lag5",
        "rzsm_lag6",
        "swvl1_lag1",
        "swvl1_lag2",
        "swvl1_lag3",
        "rzsm_diff_1p",
        "rzsm_diff_2p",
        "rain_7d",
        "rain_14d",
        "rain_30d",
        "t2m_anomaly",
        "vpd_proxy",
        "ssrd_mj",
        "wind_ms",
        "pentad_sin",
        "pentad_cos",
        "rzsm_spatial_anomaly",
        "oni_lag1",
        "dist_coast_km",
        "is_coastal",
    ]
    df_clean = df.dropna(subset=feature_columns).copy().reset_index(drop=True)

    save_parquet(df_clean, output_path)
    return df_clean


if __name__ == "__main__":
    cfg = ProjectConfig()
    build_feature_dataset(
        labeled_pentad_path=cfg.processed_dir / "pentad_labeled.parquet",
        daily_path=cfg.interim_dir / "daily.parquet",
        raw_dir=cfg.raw_dir,
        output_path=cfg.processed_dir / "flash_drought_dataset.parquet",
    )
