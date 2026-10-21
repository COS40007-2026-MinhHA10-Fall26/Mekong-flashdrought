"""NOAA CPC Oceanic Niño Index (ONI) ingestion and operational lag modeling.

Retrieves and parses the official CPC ONI ASCII dataset, lags values by 1 month to reflect
operational data availability at real-time inference, and derives ENSO phases:
- El Niño: ONI anomaly >= +0.5 degC
- La Niña: ONI anomaly <= -0.5 degC
- Neutral: -0.5 degC < ONI anomaly < +0.5 degC
"""

import urllib.request
from pathlib import Path

import pandas as pd


def get_lagged_oni_series(raw_dir: Path) -> pd.DataFrame:
    """Retrieve and format NOAA ONI table with an operational 1-month reporting lag.

    Args:
        raw_dir: Directory where 'oni_noaa.txt' is cached or will be downloaded.

    Returns:
        pd.DataFrame: DataFrame with columns 'year', 'month', 'oni_lag1', 'oni_phase'.
    """
    cached_file = raw_dir / "oni_noaa.txt"
    if not cached_file.exists():
        url = "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt"
        with urllib.request.urlopen(url, timeout=15) as response:
            cached_file.write_bytes(response.read())

    lines = cached_file.read_text(encoding="utf-8").splitlines()
    season_keys = ["DJF", "JFM", "FMA", "MAM", "AMJ", "MJJ", "JJA", "JAS", "ASO", "SON", "OND", "NDJ"]
    season_to_month = {s: i + 1 for i, s in enumerate(season_keys)}

    records = []
    for line in lines[1:]:
        tokens = line.strip().split()
        if len(tokens) >= 4 and tokens[0] in season_to_month:
            seas, yr, anom = tokens[0], int(tokens[1]), float(tokens[3])
            m = season_to_month[seas]
            records.append({"year": yr, "month": m, "oni_anom": anom})

    df_oni = pd.DataFrame(records).sort_values(["year", "month"]).reset_index(drop=True)
    # 1-month operational publication lag
    df_oni["oni_lag1"] = df_oni["oni_anom"].shift(1)

    # ENSO Phase categorization: 1 = El Nino, -1 = La Nina, 0 = Neutral
    def _phase(val: float) -> int:
        if pd.isna(val):
            return 0
        if val >= 0.5:
            return 1
        if val <= -0.5:
            return -1
        return 0

    df_oni["oni_phase"] = df_oni["oni_lag1"].apply(_phase)
    return df_oni[["year", "month", "oni_lag1", "oni_phase"]]
