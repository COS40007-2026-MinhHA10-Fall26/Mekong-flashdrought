"""Climatology anomalies and atmospheric evaporative demand proxies.

Computes:
- Pentad temperature anomaly relative strictly to the 2000-2014 baseline.
- Vapor Pressure Deficit (VPD) proxy using dewpoint depression (T2M - D2M).
- Cyclical temporal coordinates (sine and cosine transforms of pentad number 1-73).
"""

import numpy as np
import pandas as pd


def compute_temperature_anomalies(
    df: pd.DataFrame,
    baseline_start: int = 2000,
    baseline_end: int = 2014,
) -> pd.Series:
    """Compute pentad temperature anomaly relative to baseline training mean.

    Args:
        df: Pentad DataFrame with 'point_id', 'pentad', 'year', and 't2m_c'.
        baseline_start: Start year of baseline period (default: 2000).
        baseline_end: End year of baseline period (default: 2014).

    Returns:
        pd.Series: Temperature anomaly values in degrees Celsius.
    """
    baseline = df[(df["year"] >= baseline_start) & (df["year"] <= baseline_end)]
    clim_means: dict[tuple[str, int], float] = baseline.groupby(["point_id", "pentad"])["t2m_c"].mean().to_dict()

    anomalies = [
        float(row.t2m_c - clim_means.get((str(row.point_id), int(row.pentad)), row.t2m_c)) for row in df.itertuples()
    ]
    return pd.Series(anomalies, index=df.index, name="t2m_anomaly")


def compute_vpd_proxy(df: pd.DataFrame) -> pd.Series:
    """Compute the dewpoint depression (T2M - D2M) as a proxy for Vapor Pressure Deficit.

    Args:
        df: DataFrame containing 't2m_c' and 'd2m_c'.

    Returns:
        pd.Series: Non-negative dewpoint depression in degrees Celsius.
    """
    vpd = (df["t2m_c"] - df["d2m_c"]).clip(lower=0.0)
    return pd.Series(vpd, index=df.index, name="vpd_proxy")


def compute_cyclical_pentad_encoding(pentad_series: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Encode the annual pentad cycle (1 to 73) into continuous harmonic sine and cosine pairs.

    Args:
        pentad_series: Integer series of pentad numbers from 1 to 73.

    Returns:
        Tuple[pd.Series, pd.Series]: (pentad_sin, pentad_cos).
    """
    angles = 2.0 * np.pi * (pentad_series - 1) / 73.0
    sin_feat = np.sin(angles)
    cos_feat = np.cos(angles)
    return (
        pd.Series(sin_feat, index=pentad_series.index, name="pentad_sin"),
        pd.Series(cos_feat, index=pentad_series.index, name="pentad_cos"),
    )
