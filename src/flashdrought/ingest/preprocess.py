"""Preprocess raw ERA5-Land point time series from hourly to daily and pentad blocks.

Implements the standard hydrological and meteorological preprocessing pipeline:
- Unpacks multi-variable hourly CSVs from per-point zip archives.
- Converts units: Kelvin -> Celsius, precipitation m/h -> mm, solar radiation J/m2 -> MJ/m2,
  wind vector components -> wind speed magnitude (m/s).
- Computes Depth-Weighted Root-Zone Soil Moisture (RZSM, 0-100 cm) using standard ERA5-Land
  layer depths (0-7 cm, 7-28 cm, 28-100 cm) with weights [0.07, 0.21, 0.72].
- Aggregates hourly data to daily sums/means (requiring 24 valid hours).
- Groups daily series into 73 annual pentads (5-day blocks) using a non-leap calendar convention
  (Feb 29 is merged into pentad 12).
"""

import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

from flashdrought.io import save_parquet

# Default layer thickness weights for ERA5-Land layers 1-3 (7cm, 21cm, 72cm over 100cm)
LAYER_WEIGHTS = np.array([7.0, 21.0, 72.0]) / 100.0


def load_point_hourly(zip_path: Path) -> tuple[pd.DataFrame, float, float]:
    """Extract and combine all hourly variable CSVs from a point's zip archive.

    Args:
        zip_path: Path to the point zip file (e.g. 'pt_9.6_105.4.zip').

    Returns:
        Tuple[pd.DataFrame, float, float]:
            - Hourly DataFrame indexed by valid_time (UTC).
            - Grid cell latitude.
            - Grid cell longitude.

    Raises:
        FileNotFoundError: If the zip archive does not exist.
        zipfile.BadZipFile: If the archive is corrupt.
    """
    if not zip_path.exists():
        raise FileNotFoundError(f"Zip archive not found: {zip_path}")

    with zipfile.ZipFile(zip_path, "r") as archive:
        dataframes = []
        cell_lat, cell_lon = None, None
        for member in archive.namelist():
            with archive.open(member) as entry:
                df_part = pd.read_csv(entry, parse_dates=["valid_time"])
                if cell_lat is None:
                    cell_lat = float(df_part["latitude"].iloc[0])
                    cell_lon = float(df_part["longitude"].iloc[0])
                df_part = df_part.drop(columns=["latitude", "longitude"]).set_index("valid_time")
                dataframes.append(df_part)

    df_combined = pd.concat(dataframes, axis=1).sort_index()
    # Remove duplicate timestamps if any
    df_combined = df_combined[~df_combined.index.duplicated(keep="first")]
    return df_combined, cell_lat, cell_lon


def aggregate_hourly_to_daily(df_hourly: pd.DataFrame) -> pd.DataFrame:
    """Aggregate hourly meteorological and soil variables to calendar daily values.

    Applies the following conversions:
    - total_precipitation: clip(>=0) * 1000.0 (m -> mm) and sum over 24 hours.
    - temperature & dewpoint: Kelvin - 273.15 -> Celsius.
    - solar radiation: clip(>=0) / 1e6 (J/m2 -> MJ/m2) and sum over 24 hours.
    - wind speed: hypot(u10, v10) in m/s.
    - rzsm: depth-weighted combination of swvl1, swvl2, swvl3.

    Args:
        df_hourly: Hourly DataFrame indexed by DateTimeIndex (UTC).

    Returns:
        pd.DataFrame: Daily DataFrame indexed by calendar date.
    """
    h = df_hourly.copy()
    h["tp"] = h["tp"].clip(lower=0) * 1000.0
    h["t2m"] = h["t2m"] - 273.15
    h["d2m"] = h["d2m"] - 273.15
    h["ssrd"] = h["ssrd"].clip(lower=0) / 1e6
    h["wind"] = np.hypot(h["u10"], h["v10"])

    grouped = h.resample("D")
    df_daily = pd.DataFrame(
        {
            "swvl1": grouped["swvl1"].mean(),
            "swvl2": grouped["swvl2"].mean(),
            "swvl3": grouped["swvl3"].mean(),
            "precip_mm": grouped["tp"].sum(min_count=24),
            "t2m_c": grouped["t2m"].mean(),
            "t2m_max_c": grouped["t2m"].max(),
            "d2m_c": grouped["d2m"].mean(),
            "ssrd_mj": grouped["ssrd"].sum(min_count=24),
            "wind_ms": grouped["wind"].mean(),
        }
    )

    soil_layers = df_daily[["swvl1", "swvl2", "swvl3"]].to_numpy()
    df_daily["rzsm"] = soil_layers @ LAYER_WEIGHTS
    return df_daily


def compute_pentad_index(dates: pd.DatetimeIndex) -> np.ndarray:
    """Map calendar dates to annual pentad indices (1 through 73) on a non-leap basis.

    In leap years, Feb 29 (day of year 60) is merged into pentad 12 along with Feb 28.
    All subsequent days are shifted back by one day so that day-of-year mapping remains
    stationary across all years.

    Args:
        dates: DatetimeIndex of daily timestamps.

    Returns:
        np.ndarray: Array of integer pentad numbers from 1 to 73.
    """
    doy = dates.dayofyear.to_numpy().copy()
    leap_after_feb = dates.is_leap_year & (doy > 59)
    doy_noleap = np.where(leap_after_feb, doy - 1, doy)
    doy_noleap = np.where(dates.is_leap_year & (doy == 60), 59, doy_noleap)
    pentads = (doy_noleap - 1) // 5 + 1
    return np.minimum(pentads, 73)


def aggregate_daily_to_pentad(df_daily: pd.DataFrame) -> pd.DataFrame:
    """Aggregate a single point daily series into 73 annual pentad blocks.

    Args:
        df_daily: Daily DataFrame indexed by calendar date, containing 'rzsm',
            'swvl1', 'precip_mm', 't2m_c', 'd2m_c', 'ssrd_mj', 'wind_ms'.

    Returns:
        pd.DataFrame: Aggregated pentad DataFrame with columns 'year', 'pentad',
            'start_date', 'end_date', 'n_days', 'rzsm', etc.
    """
    d = df_daily.copy()
    d["year"] = d.index.year
    d["pentad"] = compute_pentad_index(d.index)

    df_pentad = (
        d.groupby(["year", "pentad"])
        .agg(
            start_date=("rzsm", lambda s: s.index.min()),
            end_date=("rzsm", lambda s: s.index.max()),
            n_days=("rzsm", "size"),
            rzsm=("rzsm", "mean"),
            swvl1=("swvl1", "mean"),
            precip_mm=("precip_mm", "sum"),
            t2m_c=("t2m_c", "mean"),
            d2m_c=("d2m_c", "mean"),
            ssrd_mj=("ssrd_mj", "sum"),
            wind_ms=("wind_ms", "mean"),
        )
        .reset_index()
    )
    return df_pentad


def preprocess_raw_data(
    raw_dir: Path,
    interim_dir: Path,
    points_csv: Path,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run end-to-end preprocessing across all point archives and save interim datasets.

    Args:
        raw_dir: Directory containing raw point zip files and manifest.csv.
        interim_dir: Directory where daily.parquet and pentad.parquet will be written.
        points_csv: Path to coordinates CSV defining points to process.

    Returns:
        Tuple[pd.DataFrame, pd.DataFrame]: Tuple containing (daily_df, pentad_df).
    """
    points_df = pd.read_csv(points_csv)
    all_daily_list = []
    all_pentad_list = []

    for row in points_df.itertuples():
        pid = str(row.point_id)
        zip_file = raw_dir / f"{pid}.zip"
        if not zip_file.exists():
            continue

        hourly_df, cell_lat, cell_lon = load_point_hourly(zip_file)
        daily_df = aggregate_hourly_to_daily(hourly_df)
        daily_df["point_id"] = pid
        daily_df["lat"] = cell_lat
        daily_df["lon"] = cell_lon
        daily_df["date"] = daily_df.index
        all_daily_list.append(daily_df.reset_index(drop=True))

        pentad_df = aggregate_daily_to_pentad(daily_df)
        pentad_df["point_id"] = pid
        pentad_df["lat"] = cell_lat
        pentad_df["lon"] = cell_lon
        all_pentad_list.append(pentad_df)

    combined_daily = pd.concat(all_daily_list, ignore_index=True)
    combined_pentad = pd.concat(all_pentad_list, ignore_index=True)

    interim_dir.mkdir(parents=True, exist_ok=True)
    save_parquet(combined_daily, interim_dir / "daily.parquet")
    save_parquet(combined_pentad, interim_dir / "pentad.parquet")

    return combined_daily, combined_pentad
