"""Comprehensive meteorological and classification metric calculations.

Computes:
- Contingency scores: POD, FAR, CSI, Frequency Bias, F1-Score.
- Probabilistic scores: Brier Score Loss, Brier Skill Score (BSS).
- Threshold-independent scores: Area Under Precision-Recall Curve (PR-AUC), ROC-AUC.
"""

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    roc_auc_score,
)


def compute_all_metrics(
    y_true: np.ndarray,
    y_prob: np.ndarray,
    threshold: float = 0.5,
    ref_brier: float = 0.0053,
) -> dict[str, float]:
    """Compute all standard verification metrics for probabilistic flash drought forecasts.

    Args:
        y_true: Ground truth binary array (0 or 1).
        y_prob: Predicted positive class probabilities in [0.0, 1.0].
        threshold: Decision threshold for discrete classification.
        ref_brier: Reference Brier score of climatology baseline for BSS calculation.

    Returns:
        Dict[str, float]: Verification scores dictionary.
    """
    y_pred = (y_prob >= threshold).astype(int)
    cm = confusion_matrix(y_true, y_pred, labels=[0, 1])
    tn, fp, fn, tp = cm.ravel()

    pod = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    far = fp / (tp + fp) if (tp + fp) > 0 else 0.0
    csi = tp / (tp + fn + fp) if (tp + fn + fp) > 0 else 0.0
    bias = (tp + fp) / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0

    brier = float(brier_score_loss(y_true, y_prob))
    bss = float(1.0 - (brier / ref_brier)) if ref_brier > 0 else 0.0
    pr_auc = float(average_precision_score(y_true, y_prob))

    try:
        roc_auc = float(roc_auc_score(y_true, y_prob))
    except Exception:
        roc_auc = 0.5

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
        "PR_AUC": float(pr_auc),
        "ROC_AUC": float(roc_auc),
        "Brier": float(brier),
        "BSS": float(bss),
    }
