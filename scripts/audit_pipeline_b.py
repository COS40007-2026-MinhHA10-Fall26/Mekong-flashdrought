"""Independent Verification and Audit Script for Pipeline B Outputs.

Validates that metrics in reports/pipeline_b/evaluation_metrics.json and CSVs
match exactly (within 1e-4) with values recomputed directly from test_predictions.csv.
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score

BASE_DIR = Path(__file__).resolve().parent.parent
REPORTS_DIR = BASE_DIR / "reports/pipeline_b"
PRED_PATH = REPORTS_DIR / "test_predictions.csv"
METRICS_JSON_PATH = REPORTS_DIR / "evaluation_metrics.json"


def audit_pipeline_b() -> None:
    print("=" * 70, flush=True)
    print("INDEPENDENT AUDIT & VERIFICATION OF PIPELINE B OUTPUTS", flush=True)
    print("=" * 70, flush=True)

    if not PRED_PATH.exists():
        raise FileNotFoundError(f"Prediction CSV not found at {PRED_PATH}!")
    if not METRICS_JSON_PATH.exists():
        raise FileNotFoundError(f"Metrics JSON not found at {METRICS_JSON_PATH}!")

    # 1. Load predictions
    p_df = pd.read_csv(PRED_PATH)
    with open(METRICS_JSON_PATH, "r", encoding="utf-8") as f:
        m_json = json.load(f)

    print(f"[*] Loaded {len(p_df):,} test predictions.", flush=True)

    # 2. Check year boundaries (Strictly 2019-2025)
    test_years = sorted(p_df["year"].unique())
    print(f"[*] Test Set Calendar Years Present: {test_years}", flush=True)
    assert min(test_years) >= 2019, f"Found year {min(test_years)} < 2019 in test predictions!"
    assert max(test_years) <= 2025, f"Found year {max(test_years)} > 2025 in test predictions! Year 2026 must be reserved for demo drift stream."

    # 3. Check for duplicates and NaNs
    if "point_id" in p_df.columns and "pentad" in p_df.columns:
        n_dups = p_df.duplicated(subset=["point_id", "year", "pentad"]).sum()
        assert n_dups == 0, f"Found {n_dups} duplicate observations in test_predictions.csv!"
        print(f"[*] Duplicate check passed: 0 duplicate keys on (point_id, year, pentad).", flush=True)

    assert not p_df["prob_raw"].isna().any(), "prob_raw contains NaNs!"
    assert not p_df["prob_calibrated"].isna().any(), "prob_calibrated contains NaNs!"
    assert (p_df["prob_raw"] >= 0.0).all() and (p_df["prob_raw"] <= 1.0).all(), "prob_raw outside [0, 1]!"
    assert (p_df["prob_calibrated"] >= 0.0).all() and (p_df["prob_calibrated"] <= 1.0).all(), "prob_calibrated outside [0, 1]!"

    # 4. Check target labels and counts
    y_true = p_df["y_true"].to_numpy().astype(int)
    p_raw = p_df["prob_raw"].to_numpy()
    p_cal = p_df["prob_calibrated"].to_numpy()
    thresh = float(p_df["operational_threshold"].iloc[0])

    n_samples = len(y_true)
    n_positives = int(y_true.sum())
    base_rate = n_positives / n_samples
    print(f"[*] Test Samples: {n_samples:,} | Onset Events: {n_positives:,} | Base Rate: {base_rate:.4%}", flush=True)

    # 5. Recompute Contingency Skill Scores
    y_pred = (p_raw >= thresh).astype(int)
    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())

    pod = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    far = fp / (tp + fp) if (tp + fp) > 0 else 0.0
    csi = tp / (tp + fn + fp) if (tp + fn + fp) > 0 else 0.0
    f1 = 2 * tp / (2 * tp + fp + fn) if (2 * tp + fp + fn) > 0 else 0.0

    # Recompute AUC & Brier
    recomputed_roc = float(roc_auc_score(y_true, p_raw))
    recomputed_pr_auc = float(average_precision_score(y_true, p_raw))
    recomputed_brier_raw = float(brier_score_loss(y_true, p_raw))
    recomputed_brier_cal = float(brier_score_loss(y_true, p_cal))

    # 6. Compare with JSON
    test_meta = m_json["test_evaluation"]
    print("\n" + "=" * 70, flush=True)
    print("METRIC RECONCILIATION TABLE (Predictions vs JSON Audit)", flush=True)
    print("=" * 70, flush=True)
    print(f"{'Metric':<25} | {'Recomputed':<12} | {'JSON Recorded':<12} | {'Diff':<10} | {'Status'}", flush=True)
    print("-" * 70, flush=True)

    checks = [
        ("ROC-AUC", recomputed_roc, test_meta["roc_auc"]),
        ("PR-AUC", recomputed_pr_auc, test_meta["pr_auc"]),
        ("Brier (Raw)", recomputed_brier_raw, test_meta["brier_raw"]),
        ("Brier (Calibrated)", recomputed_brier_cal, test_meta["brier_calibrated"]),
        ("POD (Recall)", pod, test_meta["pod"]),
        ("FAR", far, test_meta["far"]),
        ("CSI", csi, test_meta["csi"]),
        ("F1", f1, test_meta["f1"]),
        ("TP", tp, test_meta["tp"]),
        ("FP", fp, test_meta["fp"]),
        ("FN", fn, test_meta["fn"]),
        ("TN", tn, test_meta["tn"]),
    ]

    for name, recomp, recorded in checks:
        diff = abs(recomp - recorded)
        status = "PASS " if diff < 1e-4 else "FAIL "
        print(f"{name:<25} | {recomp:<12.5f} | {recorded:<12.5f} | {diff:<10.6f} | {status}", flush=True)
        assert diff < 1e-4, f"Mismatch in {name}: Recomputed {recomp} != Recorded {recorded}"

    # 7. Check Alert Tiers
    print("\n[*] Auditing Alert Tiers...", flush=True)
    tier_meta = m_json["multi_tier_alerts"]
    for tier_name, tier_info in tier_meta.items():
        t_th = tier_info["threshold"]
        t_pred = (p_raw >= t_th).astype(int)
        t_tp = int(((t_pred == 1) & (y_true == 1)).sum())
        t_fp = int(((t_pred == 1) & (y_true == 0)).sum())
        t_fn = int(((t_pred == 0) & (y_true == 1)).sum())
        t_pod = t_tp / (t_tp + t_fn) if (t_tp + t_fn) > 0 else 0.0
        assert abs(t_tp - tier_info["TP"]) == 0, f"TP mismatch in tier {tier_name}"
        assert abs(t_fp - tier_info["FP"]) == 0, f"FP mismatch in tier {tier_name}"
        assert abs(t_pod - tier_info["POD"]) < 1e-4, f"POD mismatch in tier {tier_name}"
        print(f"    - {tier_name:<30} [th={t_th:.3f}]: TP={t_tp}, FP={t_fp}, POD={t_pod:.1%} -> PASS", flush=True)

    print("\n" + "=" * 70, flush=True)
    print("===> ALL ACCEPTANCE CRITERIA PASSED 100%! Pipeline B results verified.", flush=True)
    print("=" * 70 + "\n", flush=True)


if __name__ == "__main__":
    audit_pipeline_b()
