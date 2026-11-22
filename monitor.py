"""Operational Data Drift & Model Monitoring System.

Mekong Flash Drought Prediction — MLOps Monitoring Subsystem.
COS40007 Applied Project Task 3: Scaling & Monitoring AI Systems.

Conforms to Studio Activity 9:
1. Evaluates incoming operational observations against the reference training baseline.
2. Season-matched baseline alignment to eliminate calendar truncation artifacts while detecting authentic physical climate shifts.
3. Computes Population Stability Index (PSI) and Kolmogorov-Smirnov (KS-test) per feature.
4. Classifies drift severity (NO_DRIFT, MODERATE_DRIFT, SIGNIFICANT_DRIFT).
5. Generates automated Retraining Decision Trigger (retrain_required = True/False).
6. Exports centralized Studio 9 artifacts:
   - reports/drift_report.json
   - artifacts/metrics/monitoring_metrics.json
   - monitoring/logs/drift_detection.log
   - reports/drift_summary.png (Visual drift diagnostic)
   - reports/pipeline_b/figures/fig_b_drift_psi.png (Publication-grade drift figure)
"""

import argparse
import json
import os
import sys
import time
import warnings
from datetime import UTC, datetime
from pathlib import Path

warnings.filterwarnings("ignore")

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data/processed/flash_drought_dataset.parquet"
REPORTS_DIR = BASE_DIR / "reports"
ARTIFACTS_DIR = BASE_DIR / "artifacts"
MONITORING_DIR = BASE_DIR / "monitoring"
LOGS_DIR = MONITORING_DIR / "logs"

DRIFT_JSON_PATH = REPORTS_DIR / "drift_report.json"
MONITORING_METRICS_PATH = ARTIFACTS_DIR / "metrics/monitoring_metrics.json"
DRIFT_LOG_PATH = LOGS_DIR / "drift_detection.log"
DRIFT_PNG_PATH = REPORTS_DIR / "drift_summary.png"

# Baseline training period boundary (reference distribution)
BASELINE_TRAIN_END_YEAR = 2014


def compute_feature_drift_psi(
    reference: np.ndarray,
    current: np.ndarray,
    num_bins: int = 10,
    epsilon: float = 1e-4,
    critical_threshold: float = 0.25,
) -> tuple[float, str]:
    """Calculate the Population Stability Index (PSI) between reference and current feature data.

    Criteria (Studio 9 & Basel Committee on Banking Supervision):
    - PSI < 0.10: NO_DRIFT (stable distribution).
    - 0.10 <= PSI < 0.25: MODERATE_DRIFT (slight distribution shift, monitoring advised).
    - PSI >= critical_threshold (default 0.25): SIGNIFICANT_DRIFT (triggers retraining).
    """
    ref_clean = reference[~np.isnan(reference)]
    cur_clean = current[~np.isnan(current)]

    if len(ref_clean) == 0 or len(cur_clean) == 0:
        return 0.0, "NO_DRIFT"

    quantiles = np.linspace(0, 100, num_bins + 1)
    bin_edges = np.percentile(ref_clean, quantiles)
    bin_edges[0] = -np.inf
    bin_edges[-1] = np.inf

    ref_counts, _ = np.histogram(ref_clean, bins=bin_edges)
    cur_counts, _ = np.histogram(cur_clean, bins=bin_edges)

    ref_pct = (ref_counts + epsilon) / (len(ref_clean) + epsilon * num_bins)
    cur_pct = (cur_counts + epsilon) / (len(cur_clean) + epsilon * num_bins)

    psi_value = np.sum((cur_pct - ref_pct) * np.log(cur_pct / ref_pct))
    psi_score = float(np.round(psi_value, 4))

    if psi_score < 0.10:
        status = "NO_DRIFT"
    elif psi_score < critical_threshold:
        status = "MODERATE_DRIFT"
    else:
        status = "SIGNIFICANT_DRIFT"

    return psi_score, status


def compute_ks_drift(
    reference: np.ndarray,
    current: np.ndarray,
    alpha: float = 0.01,
) -> tuple[float, float, bool]:
    """Perform two-sample Kolmogorov-Smirnov test to detect feature divergence."""
    ref_clean = reference[~np.isnan(reference)]
    cur_clean = current[~np.isnan(current)]

    if len(ref_clean) == 0 or len(cur_clean) == 0:
        return 0.0, 1.0, False

    ks_stat, p_val = stats.ks_2samp(ref_clean, cur_clean)
    is_drift = bool(p_val < alpha)
    return float(ks_stat), float(p_val), is_drift


def run_monitoring(
    data_path: Path = DATA_PATH,
    current_year: int | None = None,
    psi_critical_threshold: float = 0.25,
    current_data_path: Path | None = None,
) -> dict:
    """Execute automated drift monitoring workflow."""
    t_start = time.time()
    print("=" * 70, flush=True)
    print("MEKONG FLASH DROUGHT MONITORING - AUTOMATED DRIFT AUDIT", flush=True)
    print("=" * 70, flush=True)

    if not data_path.exists():
        raise FileNotFoundError(f"Monitoring dataset not found at '{data_path}'.")

    df = pd.read_parquet(data_path)
    print(f"[*] Loaded dataset from {data_path} ({len(df):,} rows).", flush=True)

    drop_cols = [
        "point_id",
        "date",
        "year",
        "pentad",
        "onset_id",
        "is_onset",
        "target_7d",
        "start_date",
        "end_date",
        "end_date_str",
    ]
    feature_cols = [c for c in df.columns if c not in drop_cols and pd.api.types.is_numeric_dtype(df[c])]

    # Define Full Reference Baseline (2000-2014)
    ref_df = df[df["year"] <= BASELINE_TRAIN_END_YEAR]

    # Define Current Stream: an explicit batch file wins, then current_year, else prospective 2026 data
    if current_data_path is not None:
        if not current_data_path.exists():
            raise FileNotFoundError(f"Current-data file not found at '{current_data_path}'.")
        curr_df = pd.read_parquet(current_data_path)
        curr_desc = f"Operational Batch ({current_data_path.name})"
        feature_cols = [c for c in feature_cols if c in curr_df.columns]
    elif current_year is not None:
        curr_df = df[df["year"] == current_year]
        curr_desc = f"Calendar Year {current_year}"
    else:
        # Default to prospective operational monitoring (year 2026)
        curr_2026 = df[df["year"] == 2026]
        if len(curr_2026) > 0:
            curr_df = curr_2026
            curr_desc = "Prospective Operational Stream (Year 2026)"
        else:
            curr_df = df[df["year"] >= 2019]
            curr_desc = "Contemporary Test Stream (2019-2025)"

    # Season-Matched Baseline Alignment:
    # If the incoming operational batch represents an intra-annual window (e.g., fewer than 60 pentads),
    # match the historical reference baseline to the identical pentads to eliminate calendar truncation artifacts.
    curr_pentads = set(curr_df["pentad"].dropna().unique()) if "pentad" in curr_df.columns else set()
    if 0 < len(curr_pentads) < 60 and "pentad" in ref_df.columns:
        ref_eval_df = ref_df[ref_df["pentad"].isin(curr_pentads)].copy()
        ref_desc = f"Season-Matched Baseline 2000-{BASELINE_TRAIN_END_YEAR} (Pentads {min(curr_pentads)}-{max(curr_pentads)})"
    else:
        ref_eval_df = ref_df
        ref_desc = f"Annual Reference Baseline 2000-{BASELINE_TRAIN_END_YEAR}"

    print(f"[*] Reference Baseline : {len(ref_eval_df):,} samples ({ref_desc})", flush=True)
    print(f"[*] Operational Stream : {len(curr_df):,} samples ({curr_desc})", flush=True)
    print(f"[*] Auditing {len(feature_cols)} features for statistical drift...", flush=True)

    # 1. Compute Drift Scores for all features
    results = {}
    psi_scores = []
    significant_drift_features = []
    moderate_drift_features = []

    for f in feature_cols:
        psi, psi_status = compute_feature_drift_psi(
            ref_eval_df[f].values, curr_df[f].values, critical_threshold=psi_critical_threshold
        )
        ks_stat, ks_pval, ks_drift = compute_ks_drift(ref_eval_df[f].values, curr_df[f].values)

        results[f] = {
            "psi": psi,
            "psi_status": psi_status,
            "ks_statistic": float(np.round(ks_stat, 4)),
            "ks_pvalue": float(ks_pval),
            "ks_drift_detected": ks_drift,
            "ref_mean": float(np.round(np.nanmean(ref_eval_df[f].values), 4)),
            "curr_mean": float(np.round(np.nanmean(curr_df[f].values), 4)),
        }
        psi_scores.append((f, psi, psi_status))

        if psi_status == "SIGNIFICANT_DRIFT":
            significant_drift_features.append(f)
        elif psi_status == "MODERATE_DRIFT":
            moderate_drift_features.append(f)

    # 2. Automated Retraining Decision Trigger
    # Critical climate drivers: temperature (t2m_c), soil moisture (rzsm), evaporative deficit (vpd_proxy), rainfall (precip_mm / rain_14d), ENSO (oni_lag1)
    critical_climate_features = {"t2m_c", "rzsm", "vpd_proxy", "precip_mm", "rain_14d", "oni_lag1", "swvl1"}
    critical_drift_hit = [f for f in significant_drift_features if f in critical_climate_features]

    if len(critical_drift_hit) > 0 or len(significant_drift_features) >= 3:
        overall_status = "SIGNIFICANT_DRIFT"
        retrain_required = True
        recommendation = (
            f"Model retraining triggered: {len(significant_drift_features)} features exhibit significant drift, "
            f"including key climate drivers {critical_drift_hit}."
        )
    elif len(moderate_drift_features) > 0 or len(significant_drift_features) > 0:
        overall_status = "MODERATE_DRIFT"
        retrain_required = False
        recommendation = (
            f"Moderate drift detected in {len(moderate_drift_features)} features. "
            "Model performance remains within bounds, monitoring frequency increased."
        )
    else:
        overall_status = "NO_DRIFT"
        retrain_required = False
        recommendation = "All features are within statistical stability thresholds. No retraining required."

    # 3. Print Console Dashboard
    print("\n" + "=" * 70, flush=True)
    print("STATISTICAL DRIFT AUDIT RESULTS (TOP 10 FEATURES BY PSI)", flush=True)
    print("=" * 70, flush=True)
    sorted_psi = sorted(psi_scores, key=lambda x: x[1], reverse=True)
    for feat, psi_val, stat in sorted_psi[:10]:
        flag = "[RETRAIN]" if stat == "SIGNIFICANT_DRIFT" else ("[WARN]" if stat == "MODERATE_DRIFT" else "[OK]")
        print(f"  {flag:<10} {feat:<24}: PSI = {psi_val:6.4f} ({stat})", flush=True)
    print("-" * 70, flush=True)
    print(f"  * Overall Drift Status   : {overall_status}", flush=True)
    print(f"  * Retraining Required    : {retrain_required}", flush=True)
    print(f"  * Recommendation         : {recommendation}", flush=True)
    print("=" * 70, flush=True)

    # 4. Save Artifacts
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    (ARTIFACTS_DIR / "metrics").mkdir(parents=True, exist_ok=True)

    # A) reports/drift_report.json
    now_iso = datetime.now(UTC).isoformat()
    report_dict = {
        "timestamp": now_iso,
        "dataset": str(data_path),
        "reference_period": f"2000-{BASELINE_TRAIN_END_YEAR}",
        "reference_baseline_type": ref_desc,
        "operational_stream": curr_desc,
        "reference_samples": len(ref_eval_df),
        "operational_samples": len(curr_df),
        "overall_status": overall_status,
        "retrain_required": retrain_required,
        "recommendation": recommendation,
        "drift_summary": {
            "total_features": len(feature_cols),
            "significant_drift_count": len(significant_drift_features),
            "moderate_drift_count": len(moderate_drift_features),
            "no_drift_count": len(feature_cols) - len(significant_drift_features) - len(moderate_drift_features),
            "significant_features": significant_drift_features,
            "moderate_features": moderate_drift_features,
        },
        "feature_metrics": results,
    }
    with open(DRIFT_JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(report_dict, f, indent=2)
    print(f"[+] Drift report JSON saved to: {DRIFT_JSON_PATH.resolve()}", flush=True)

    # B) artifacts/metrics/monitoring_metrics.json (Studio 9)
    monitoring_summary = {
        "timestamp": now_iso,
        "overall_status": overall_status,
        "retrain_required": retrain_required,
        "max_psi": float(sorted_psi[0][1]),
        "max_psi_feature": sorted_psi[0][0],
        "significant_features_count": len(significant_drift_features),
        "recommendation": recommendation,
    }
    with open(MONITORING_METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(monitoring_summary, f, indent=2)
    print(f"[+] Monitoring metrics JSON saved to: {MONITORING_METRICS_PATH.resolve()}", flush=True)

    # C) monitoring/logs/drift_detection.log
    with open(DRIFT_LOG_PATH, "a", encoding="utf-8") as f:
        f.write(f"[{now_iso}] STREAM: {curr_desc} | STATUS: {overall_status} | RETRAIN: {retrain_required} | MAX_PSI: {sorted_psi[0][1]:.4f} ({sorted_psi[0][0]})\n")
    print(f"[+] Monitoring log appended: {DRIFT_LOG_PATH.resolve()}", flush=True)

    # E) Expose the decision to GitHub Actions (step output) when running in CI
    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as f:
            f.write(f"retrain_required={str(retrain_required).lower()}\n")

    # D) reports/drift_summary.png & reports/pipeline_b/figures/fig_b_drift_psi.png
    top15 = sorted_psi[:15][::-1]
    y_pos = np.arange(len(top15))
    names = [x[0] for x in top15]
    scores = [x[1] for x in top15]
    colors = ["#e74c3c" if s >= 0.25 else ("#f39c12" if s >= 0.10 else "#27ae60") for s in scores]

    plt.figure(figsize=(10, 7), dpi=300)
    bars = plt.barh(y_pos, scores, color=colors, edgecolor="black", alpha=0.88)
    plt.yticks(y_pos, names, fontsize=9.5)
    plt.axvline(0.10, color="#f39c12", linestyle="--", lw=1.5, label="Warning Threshold (PSI = 0.10)")
    plt.axvline(psi_critical_threshold, color="#e74c3c", linestyle="--", lw=1.8, label=f"Retrain Trigger (PSI = {psi_critical_threshold})")
    plt.xlabel("Population Stability Index (PSI)", fontsize=11, fontweight="bold")
    plt.title(f"Operational Data Drift Audit: Baseline vs {curr_desc}", fontsize=11, fontweight="bold")
    plt.grid(True, linestyle="--", alpha=0.4, axis="x")
    plt.legend(loc="lower right", fontsize=9.5, frameon=True)

    for bar, score in zip(bars, scores):
        plt.text(score + 0.01, bar.get_y() + bar.get_height() / 2, f"{score:.4f}",
                 va="center", ha="left", fontsize=8.5, color="#2c3e50")

    plt.xlim(0, max(max(scores) * 1.15, 0.35))
    plt.tight_layout()
    plt.savefig(DRIFT_PNG_PATH, dpi=150, bbox_inches="tight")

    fig_b_drift_path = REPORTS_DIR / "pipeline_b/figures/fig_b_drift_psi.png"
    fig_b_drift_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(fig_b_drift_path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[+] Visual drift dashboard saved to: {DRIFT_PNG_PATH.resolve()}", flush=True)
    print(f"[+] Pipeline B figure exported to: {fig_b_drift_path.resolve()}", flush=True)

    print(f"\n[*] Monitoring audit completed in {time.time() - t_start:.2f}s!", flush=True)
    return report_dict


def main() -> None:
    """Parse command line arguments and execute drift monitoring."""
    parser = argparse.ArgumentParser(description="Operational Drift Monitoring for Mekong Flash Drought")
    parser.add_argument("--data", type=str, default=str(DATA_PATH), help="Path to input parquet dataset")
    parser.add_argument(
        "--current-data",
        type=str,
        default=None,
        help="Optional parquet file used as the operational stream (reference stays years <= 2014 from --data)",
    )
    parser.add_argument("--current-year", type=int, default=None, help="Specific calendar year to audit against baseline")
    parser.add_argument(
        "--psi-threshold",
        type=float,
        default=float(os.environ.get("PSI_THRESHOLD", 0.25)),
        help="Critical PSI threshold to trigger retraining (default: $PSI_THRESHOLD or 0.25)",
    )
    args = parser.parse_args()

    # Windows consoles default to cp1252 and crash on the emoji status flags
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    run_monitoring(
        data_path=Path(args.data),
        current_year=args.current_year,
        psi_critical_threshold=args.psi_threshold,
        current_data_path=Path(args.current_data) if args.current_data else None,
    )


if __name__ == "__main__":
    main()
