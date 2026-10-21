"""Feature engineering subpackage for Flash Drought prediction.

Provides modules for rolling antecedent windows, climatology anomalies, ENSO index
incorporation, spatial/geographical context, and leakage-free dataset compilation.
"""

from flashdrought.features.build import build_feature_dataset
from flashdrought.features.climatology import compute_temperature_anomalies, compute_vpd_proxy
from flashdrought.features.enso import get_lagged_oni_series
from flashdrought.features.windows import compute_rolling_rainfall, compute_soil_moisture_lags

__all__ = [
    "build_feature_dataset",
    "compute_rolling_rainfall",
    "compute_soil_moisture_lags",
    "compute_temperature_anomalies",
    "compute_vpd_proxy",
    "get_lagged_oni_series",
]
