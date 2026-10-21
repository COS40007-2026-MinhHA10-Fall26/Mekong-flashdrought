"""Antecedent window and lag calculations for soil moisture and rainfall.

Implements backward-looking rolling statistics strictly anchored at the current time t:
- Daily rolling rainfall sums for 7-day, 14-day, and 30-day antecedent windows.
- Pentad lagged root-zone and surface soil moisture (lags 1 through 6 pentads).
- Short-term soil moisture depletion rates (1-pentad and 2-pentad backward differences).
"""

import pandas as pd


def compute_rolling_rainfall(daily_df: pd.DataFrame) -> pd.DataFrame:
    """Compute backward-looking 7-day, 14-day, and 30-day cumulative rainfall from daily series.

    Args:
        daily_df: Daily DataFrame containing 'point_id', 'date', and 'precip_mm'.

    Returns:
        pd.DataFrame: DataFrame containing 'point_id', 'date_str', 'rain_7d', 'rain_14d', 'rain_30d'.
    """
    results = []
    for pid in daily_df["point_id"].unique():
        pdf = daily_df[daily_df["point_id"] == pid].sort_values("date").copy()
        pdf = pdf.set_index("date")
        pdf["rain_7d"] = pdf["precip_mm"].rolling(7, min_periods=7).sum()
        pdf["rain_14d"] = pdf["precip_mm"].rolling(14, min_periods=14).sum()
        pdf["rain_30d"] = pdf["precip_mm"].rolling(30, min_periods=30).sum()
        pdf["date_str"] = pd.to_datetime(pdf.index).strftime("%Y-%m-%d")
        results.append(pdf[["point_id", "date_str", "rain_7d", "rain_14d", "rain_30d"]].reset_index(drop=True))

    return pd.concat(results, ignore_index=True)


def compute_soil_moisture_lags(pentad_df: pd.DataFrame) -> pd.DataFrame:
    """Compute antecedent lags and differences of soil moisture for each point.

    Args:
        pentad_df: Pentad DataFrame sorted by point_id, year, and pentad.

    Returns:
        pd.DataFrame: Augmented DataFrame with columns 'rzsm_lag1' to 'rzsm_lag6',
            'swvl1_lag1' to 'swvl1_lag3', and depletion rates 'rzsm_diff_1p', 'rzsm_diff_2p'.
    """
    df = pentad_df.sort_values(["point_id", "year", "pentad"]).copy()
    grouped = df.groupby("point_id")

    # Lagged RZSM
    for lag in range(1, 7):
        df[f"rzsm_lag{lag}"] = grouped["rzsm"].shift(lag)

    # Lagged Surface SM (swvl1)
    for lag in range(1, 4):
        df[f"swvl1_lag{lag}"] = grouped["swvl1"].shift(lag)

    # Short-term rates of depletion (t minus t-k)
    df["rzsm_diff_1p"] = df["rzsm"] - df["rzsm_lag1"]
    df["rzsm_diff_2p"] = df["rzsm"] - df["rzsm_lag2"]

    return df
