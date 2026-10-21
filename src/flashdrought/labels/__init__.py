"""Flash drought labeling subpackage for the Mekong Delta.

Provides functions for baseline climatology percentile estimation, physical flash drought
onset identification with proper right-censoring, and parameter sensitivity diagnostics.
"""

from flashdrought.labels.diagnostics import run_label_sensitivity_audit
from flashdrought.labels.flash_drought import generate_flash_drought_labels, label_point_series
from flashdrought.labels.percentiles import compute_reference_climatologies

__all__ = [
    "compute_reference_climatologies",
    "generate_flash_drought_labels",
    "label_point_series",
    "run_label_sensitivity_audit",
]
