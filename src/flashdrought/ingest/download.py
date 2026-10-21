"""Download ERA5-Land point time series from Copernicus Climate Data Store.

Performs concurrent, multi-point queries against the 'reanalysis-era5-land-timeseries'
dataset, saves uncompressed/raw zip archives, verifies SHA-256 hashes, and records a manifest.
"""

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import pandas as pd

from flashdrought.config import ProjectConfig
from flashdrought.ingest.cds_client import get_cds_client
from flashdrought.io import compute_sha256

DATASET_NAME = "reanalysis-era5-land-timeseries"
DEFAULT_VARIABLES = [
    "volumetric_soil_water_level_1",
    "volumetric_soil_water_level_2",
    "volumetric_soil_water_level_3",
    "total_precipitation",
    "2m_temperature",
    "2m_dewpoint_temperature",
    "surface_solar_radiation_downwards",
    "10m_u_component_of_wind",
    "10m_v_component_of_wind",
]


def download_single_point(
    point_id: str,
    lat: float,
    lon: float,
    output_dir: Path,
    date_range: str = "2000-01-01/2025-12-31",
    max_retries: int = 5,
) -> dict[str, Any]:
    """Download ERA5-Land time series data for a single geographic coordinate.

    Args:
        point_id: Unique string identifier for the point (e.g. 'pt_9.6_105.4').
        lat: Latitude in decimal degrees.
        lon: Longitude in decimal degrees.
        output_dir: Directory where the target zip file should be stored.
        date_range: CDS date range string (e.g. '2000-01-01/2025-12-31').
        max_retries: Maximum number of retry attempts upon failure.

    Returns:
        dict[str, Any]: Manifest dictionary containing point_id, coordinates, file name,
            byte size, SHA-256 checksum, and error message (if any).
    """
    output_path = output_dir / f"{point_id}.zip"
    if output_path.exists() and output_path.stat().st_size > 0:
        return {
            "point_id": point_id,
            "lat": lat,
            "lon": lon,
            "file": output_path.name,
            "bytes": output_path.stat().st_size,
            "sha256": compute_sha256(output_path),
            "error": "",
        }

    last_error = ""
    client = get_cds_client(quiet=True)
    temp_path = output_path.with_suffix(".part")

    for attempt in range(max_retries):
        try:
            client.retrieve(
                DATASET_NAME,
                {
                    "variable": DEFAULT_VARIABLES,
                    "location": {"longitude": lon, "latitude": lat},
                    "date": [date_range],
                    "data_format": "csv",
                },
                str(temp_path),
            )
            temp_path.rename(output_path)
            break
        except Exception as exc:  # noqa: BLE001
            last_error = f"{type(exc).__name__}: {str(exc)[:150]}"
            time.sleep(15 * (attempt + 1))

    if not output_path.exists():
        return {
            "point_id": point_id,
            "lat": lat,
            "lon": lon,
            "file": "",
            "bytes": 0,
            "sha256": "",
            "error": last_error,
        }

    return {
        "point_id": point_id,
        "lat": lat,
        "lon": lon,
        "file": output_path.name,
        "bytes": output_path.stat().st_size,
        "sha256": compute_sha256(output_path),
        "error": "",
    }


def download_points(
    points_csv: Path,
    output_dir: Path,
    date_range: str = "2000-01-01/2025-12-31",
    max_workers: int = 3,
) -> pd.DataFrame:
    """Download data for all points defined in a coordinates CSV file.

    Args:
        points_csv: Path to CSV containing columns 'point_id', 'lat', 'lon'.
        output_dir: Path to directory where raw zip files will be written.
        date_range: Date range string formatted for CDS API.
        max_workers: Concurrency level for parallel downloading.

    Returns:
        pd.DataFrame: Completed manifest DataFrame recording all downloads.
    """
    df_pts = pd.read_csv(points_csv)
    output_dir.mkdir(parents=True, exist_ok=True)

    def _worker(row: Any) -> dict[str, Any]:
        return download_single_point(
            point_id=str(row.point_id),
            lat=float(row.lat),
            lon=float(row.lon),
            output_dir=output_dir,
            date_range=date_range,
        )

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        results = list(executor.map(_worker, df_pts.itertuples()))

    manifest_df = pd.DataFrame(results)
    manifest_path = output_dir / "manifest.csv"
    manifest_df.to_csv(manifest_path, index=False)
    return manifest_df


if __name__ == "__main__":
    cfg = ProjectConfig()
    download_points(cfg.points_file, cfg.raw_dir)
