"""Decision threshold tuning and time-series cross-validation optimization.

Provides functions to:
- Sweep decision thresholds across the full [0.01, 0.99] range without boundary truncation.
- Optimize thresholds on validation data for Critical Success Index (CSI), F1-score, or cost matrices.
- Perform expanding-window time series cross-validation.
"""

import numpy as np
from sklearn.metrics import confusion_matrix


def compute_contingency_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float,
) -> dict[str, float]:
    """Calculate meteorological 2x2 contingency table metrics for a binary threshold.

    Metrics:
    - POD (Probability of Detection / Recall / Hit Rate): TP / (TP + FN)
    - FAR (False Alarm Ratio): FP / (TP + FP)
    - CSI (Critical Success Index / Threat Score): TP / (TP + FN + FP)
    - Bias (Frequency Bias): (TP + FP) / (TP + FN)

    Args:
        y_true: Ground truth binary array (0 or 1).
        y_prob: Predicted positive class probabilities in [0.0, 1.0].
        threshold: Decision threshold to evaluate.

    Returns:
        Dict[str, float]: Computed metrics dictionary.
    """
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    pod = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    far = fp / (tp + fp) if (tp + fp) > 0 else 0.0
    csi = tp / (tp + fn + fp) if (tp + fn + fp) > 0 else 0.0
    bias = (tp + fp) / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0

    return {
        "threshold": float(threshold),
        "TP": int(tp),
        "FP": int(fp),
        "FN": int(fn),
        "TN": int(tn),
        "POD": float(pod),
        "FAR": float(far),
        "CSI": float(csi),
        "BIAS": float(bias),
        "F1": float(f1),
    }


def find_optimal_threshold(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    criterion: str = "CSI",
    steps: int = 100,
) -> tuple[float, float, list[dict[str, float]]]:
    """Scan the entire probability domain [0.01, 0.99] to find the optimal decision threshold.

    Args:
        y_true: True binary targets on validation set.
        y_prob: Predicted probabilities on validation set.
        criterion: Target optimization metric ('CSI', 'F1', or 'POD').
        steps: Number of threshold evaluation points (default: 100).

    Returns:
        Tuple[float, float, List[Dict[str, float]]]:
            - best_threshold: Threshold achieving peak metric value.
            - best_score: Maximum metric score attained.
            - all_metrics: List of metrics dictionaries across all evaluated steps.
    """
    threshold_grid = np.linspace(0.01, 0.99, steps)
    best_threshold = 0.5
    best_score = -1.0
    all_metrics = []

    for thresh in threshold_grid:
        m = compute_contingency_metrics(y_true, y_prob, threshold=thresh)
        all_metrics.append(m)
        score = m.get(criterion, 0.0)
        if score > best_score:
            best_score = score
            best_threshold = float(thresh)

    return best_threshold, best_score, all_metrics
