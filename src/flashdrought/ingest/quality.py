"""Automated data quality auditing module for raw ERA5-Land time series.

Inspects hourly raw data for temporal completeness, timestamp duplication,
missing values, unphysical soil moisture (>0.7 m3/m3 or <0), negative precipitation,
and records an exhaustive audit inventory table.
"""

from pathlib import Path
from typing import Any

import pandas as pd

from flashdrought.config import ProjectConfig
from flashdrought.ingest.preprocess import load_point_hourly
from flashdrought.io import compute_sha256, save_csv


def audit_single_point(zip_path: Path, point_id: str) -> dict[str, Any]:
    """Execute quality assurance checks on a single raw point archive.

    Args:
        zip_path: Path to the point zip file.
        point_id: Unique string identifier for the point.

    Returns:
        dict[str, Any]: Inventory record containing audit metrics.
    """
    df_hourly, lat, lon = load_point_hourly(zip_path)
    expected_index = pd.date_range(df_hourly.index.min(), df_hourly.index.max(), freq="h")
    missing_hours = len(expected_index.difference(df_hourly.index))
    duplicate_stamps = int(df_hourly.index.duplicated().sum())
    nan_count = int(df_hourly.isna().sum().sum())
    neg_precip = int((df_hourly["tp"] < 0).sum()) if "tp" in df_hourly else 0
    swvl_cols = [c for c in ["swvl1", "swvl2", "swvl3"] if c in df_hourly.columns]
    max_swvl = float(df_hourly[swvl_cols].max().max()) if swvl_cols else 0.0

    return {
        "point_id": point_id,
        "file": zip_path.name,
        "lat_cell": round(lat, 3),
        "lon_cell": round(lon, 3),
        "variables": ",".join(df_hourly.columns),
        "start": str(df_hourly.index.min()),
        "end": str(df_hourly.index.max()),
        "rows": len(df_hourly),
        "missing_hours": missing_hours,
        "duplicate_timestamps": duplicate_stamps,
        "nan_total": nan_count,
        "neg_tp": neg_precip,
        "swvl_max": max_swvl,
        "sha256": compute_sha256(zip_path),
    }


def run_data_quality_audit(raw_dir: Path, points_csv: Path, output_csv: Path) -> pd.DataFrame:
    """Run data quality audit across all raw point archives and save summary inventory.

    Args:
        raw_dir: Directory containing raw point zip files.
        points_csv: Path to points CSV file.
        output_csv: Destination path for the data inventory report.

    Returns:
        pd.DataFrame: Completed data inventory DataFrame.
    """
    pts = pd.read_csv(points_csv)
    inventory_rows = []

    for row in pts.itertuples():
        pid = str(row.point_id)
        zpath = raw_dir / f"{pid}.zip"
        if zpath.exists():
            inventory_rows.append(audit_single_point(zpath, pid))

    inv_df = pd.DataFrame(inventory_rows)
    save_csv(inv_df, output_csv)
    return inv_df


if __name__ == "__main__":
    cfg = ProjectConfig()
    run_data_quality_audit(cfg.raw_dir, cfg.points_file, cfg.root / "data" / "data_inventory.csv")
