"""Machine learning models and training subpackage for Flash Drought prediction.

Provides modules for temporal and spatial data splitting, meteorological baselines,
calibrated probability estimation, hyperparameter and threshold tuning, and model training.
"""

from flashdrought.models.baselines import ClimatologyBaseline, PersistenceBaseline
from flashdrought.models.calibration import CalibratedModelWrapper, compute_brier_skill_score
from flashdrought.models.splits import get_spatial_clusters, get_temporal_splits
from flashdrought.models.train import train_and_evaluate_models

__all__ = [
    "CalibratedModelWrapper",
    "ClimatologyBaseline",
    "PersistenceBaseline",
    "compute_brier_skill_score",
    "get_spatial_clusters",
    "get_temporal_splits",
    "train_and_evaluate_models",
]
