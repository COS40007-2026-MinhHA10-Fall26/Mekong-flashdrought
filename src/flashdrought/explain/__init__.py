"""Model explainability and TreeSHAP interpretation subpackage.

Provides modules for calculating global SHAP feature attributions, beeswarm summaries,
local waterfall event explanations, and dynamic report generation from empirical numbers.
"""

from flashdrought.explain.shap_analysis import run_shap_analysis

__all__ = ["run_shap_analysis"]
