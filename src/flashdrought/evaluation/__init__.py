"""Evaluation, cross-validation, and error analysis subpackage.

Provides modules for meteorological metrics, expanding window and spatial CV,
block bootstrap confidence intervals, and subgroup error analysis.
"""

from flashdrought.evaluation.bootstrap import compute_block_bootstrap_ci
from flashdrought.evaluation.cv import run_expanding_window_cv, run_spatial_cv
from flashdrought.evaluation.error_analysis import run_subgroup_error_analysis
from flashdrought.evaluation.metrics import compute_all_metrics

__all__ = [
    "compute_all_metrics",
    "compute_block_bootstrap_ci",
    "run_expanding_window_cv",
    "run_spatial_cv",
    "run_subgroup_error_analysis",
]
