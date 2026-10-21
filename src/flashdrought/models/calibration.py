"""Probability calibration and reliability curve diagnostics for extreme imbalance.

Addresses the severe probability overestimation caused by class-balancing weights
(e.g., 'class_weight=balanced' or 'scale_pos_weight'). Fits post-hoc isotonic regression
or Platt sigmoid scaling on the independent validation split to restore well-calibrated
posterior probabilities matching real-world low empirical base rates (~3%).
"""

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from sklearn.calibration import calibration_curve
from sklearn.isotonic import IsotonicRegression


class CalibratedModelWrapper:
    """Wrapper that wraps a fitted base estimator with an Isotonic probability calibrator."""

    def __init__(self, base_estimator: Any, method: str = "isotonic") -> None:
        """Initialize the CalibratedModelWrapper.

        Args:
            base_estimator: Fitted classifier providing predict_proba or decision_function.
            method: Calibration method ('isotonic' or 'sigmoid').
        """
        self.base_estimator = base_estimator
        self.method = method
        self.calibrator = IsotonicRegression(out_of_bounds="clip", y_min=0.0, y_max=1.0)
        self.is_fitted = False

    def fit_calibration(self, X_val: np.ndarray, y_val: np.ndarray) -> "CalibratedModelWrapper":
        """Fit the isotonic calibrator on uncalibrated validation probabilities.

        Args:
            X_val: Validation feature array.
            y_val: Binary true labels on validation set.

        Returns:
            CalibratedModelWrapper: Fitted instance.
        """
        raw_probs = self.base_estimator.predict_proba(X_val)[:, 1]
        self.calibrator.fit(raw_probs, y_val)
        self.is_fitted = True
        return self

    def predict_proba(self, X: np.ndarray) -> np.ndarray:
        """Predict calibrated probabilities for input features.

        Args:
            X: Input feature array.

        Returns:
            np.ndarray: Calibrated probability array of shape (N, 2) [P(0), P(1)].
        """
        raw_probs = self.base_estimator.predict_proba(X)[:, 1]
        if self.is_fitted:
            calibrated_p1 = self.calibrator.predict(raw_probs)
        else:
            calibrated_p1 = raw_probs

        calibrated_p1 = np.clip(calibrated_p1, 0.0, 1.0)
        calibrated_p0 = 1.0 - calibrated_p1
        return np.column_stack([calibrated_p0, calibrated_p1])

    def predict(self, X: np.ndarray, threshold: float = 0.5) -> np.ndarray:
        """Predict binary class labels based on calibrated probability threshold.

        Args:
            X: Input feature array.
            threshold: Probability threshold for positive class.

        Returns:
            np.ndarray: Binary integer predictions (0 or 1).
        """
        p1 = self.predict_proba(X)[:, 1]
        return (p1 >= threshold).astype(int)


def compute_brier_skill_score(brier_model: float, brier_reference: float) -> float:
    """Compute Brier Skill Score (BSS) relative to a reference climatology baseline.

    BSS = 1 - (BS_model / BS_ref).
    Positive values indicate superior probabilistic skill over climatology.

    Args:
        brier_model: Brier score of the candidate model.
        brier_reference: Brier score of the reference baseline (e.g. climatology).

    Returns:
        float: Brier Skill Score.
    """
    if brier_reference <= 0.0:
        return 0.0
    return float(1.0 - (brier_model / brier_reference))


def plot_calibration_curves(
    model_predictions: dict[str, tuple[np.ndarray, np.ndarray]],
    output_path: Path,
    n_bins: int = 10,
) -> None:
    """Plot reliability diagrams (observed frequency vs mean predicted probability).

    Args:
        model_predictions: Dictionary mapping model name to tuple of (y_true, y_prob).
        output_path: Path where reliability diagram plot PNG will be saved.
        n_bins: Number of probability bins (default: 10).
    """
    plt.figure(figsize=(8, 6))
    plt.plot([0, 1], [0, 1], "k--", label="Perfect Calibration (y = x)")

    colors = ["#2980b9", "#27ae60", "#e74c3c", "#8e44ad"]
    for idx, (name, (y_true, y_prob)) in enumerate(model_predictions.items()):
        prob_true, prob_pred = calibration_curve(y_true, y_prob, n_bins=n_bins, strategy="quantile")
        plt.plot(
            prob_pred,
            prob_true,
            marker="s",
            lw=2,
            color=colors[idx % len(colors)],
            label=f"{name}",
        )

    plt.xlabel("Mean Predicted Probability", fontsize=11)
    plt.ylabel("Observed Empirical Fraction", fontsize=11)
    plt.title("Reliability Diagram (Quantile Binned Calibration)", fontsize=13)
    plt.legend(loc="lower right", fontsize=10)
    plt.grid(True, linestyle="--", alpha=0.5)
    plt.tight_layout()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path, dpi=200)
    plt.close()
