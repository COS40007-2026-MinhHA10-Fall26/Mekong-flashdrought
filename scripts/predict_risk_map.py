"""Generate calibrated 7-day flash drought predictions and optional GIS risk map.

Loads the trained LightGBM pipeline artifact (model, calibrator, threshold, features, medians),
scores the operational dataset from ``--min-year`` onward (including any newly ingested
batches in ``training_dataset.parquet``), and exports ``reports/maps/risk_map_predictions.csv``
together with ``reports/maps/risk_map_meta.json``. With ``--build-map``, also rebuilds
``reports/maps/region_risk_map.html`` and the aggregated province/district CSVs.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from flashdrought.config import get_project_root  # noqa: E402
from flashdrought.gis.boundaries import BOUNDARIES_DIR  # noqa: E402
from flashdrought.gis.regions import aggregate_all_levels  # noqa: E402
from flashdrought.gis.risk_map import generate_region_risk_map  # noqa: E402
from flashdrought.handoff.predictions import export_risk_map_predictions  # noqa: E402

PROJECT_ROOT = get_project_root()
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "training_dataset.parquet"
DEFAULT_LATEST_PATH = PROJECT_ROOT / "data" / "processed" / "latest_batch.parquet"
DEFAULT_MODEL_PATH = PROJECT_ROOT / "artifacts" / "models" / "lightgbm_model.joblib"
DEFAULT_OUTPUT_PATH = PROJECT_ROOT / "reports" / "maps" / "risk_map_predictions.csv"


def _calibrate_probs(p_raw: np.ndarray, calibrator, calibrator_type: str) -> np.ndarray:
    """Apply the fitted isotonic or Platt calibrator cleanly."""
    if calibrator is None:
        return np.clip(p_raw, 0.0, 1.0)
    if calibrator_type == "isotonic":
        return np.clip(calibrator.predict(p_raw), 0.0, 1.0)
    return np.clip(calibrator.predict_proba(p_raw.reshape(-1, 1))[:, 1], 0.0, 1.0)


def generate_map_predictions(
    data_path: Path = DEFAULT_DATA_PATH,
    latest_path: Path = DEFAULT_LATEST_PATH,
    model_path: Path = DEFAULT_MODEL_PATH,
    output_path: Path = DEFAULT_OUTPUT_PATH,
    min_year: int = 2019,
    build_map: bool = False,
    focus: str = "latest",
) -> Path:
    """Score dataset rows from ``min_year`` onward and export GIS risk map CSV + metadata."""
    if not data_path.exists():
        raise FileNotFoundError(f"Dataset not found: {data_path}")
    if not model_path.exists():
        raise FileNotFoundError(f"Model artifact not found: {model_path}")

    artifact = joblib.load(model_path)
    model = artifact["model"]
    calibrator = artifact.get("calibrator")
    calibrator_type = str(artifact.get("calibrator_type", "isotonic"))
    threshold = float(artifact["threshold"])
    features = list(artifact["features"])
    medians = artifact["medians"]

    df = pd.read_parquet(data_path)
    df_sub = df[df["year"] >= min_year].sort_values(["year", "pentad", "point_id"]).reset_index(drop=True)

    lb = None
    if latest_path.exists():
        lb_tmp = pd.read_parquet(latest_path)
        if not lb_tmp.empty and {"year", "pentad"}.issubset(lb_tmp.columns):
            lb = lb_tmp
            end_row = lb.sort_values(["year", "pentad"]).iloc[-1]
            max_y, max_p = int(end_row["year"]), int(end_row["pentad"])
            df_sub = df_sub[
                (df_sub["year"] < max_y) | ((df_sub["year"] == max_y) & (df_sub["pentad"] <= max_p))
            ].reset_index(drop=True)

    if df_sub.empty:
        raise ValueError(f"No records found with year >= {min_year} in {data_path}")

    X = df_sub[features].fillna(pd.Series(medians))
    p_raw = model.predict_proba(X)[:, 1]
    p_cal = _calibrate_probs(p_raw, calibrator, calibrator_type)

    exported = export_risk_map_predictions(
        test_df=df_sub,
        calibrated_probs=p_cal,
        threshold=threshold,
        output_path=output_path,
    )

    latest_row = exported.sort_values(["year", "pentad"]).iloc[-1]
    batch_peak_year = int(latest_row["year"])
    batch_peak_pentad = int(latest_row["pentad"])

    if lb is not None:
        lb_keys = lb[["year", "pentad"]].drop_duplicates()
        lb_preds = exported.merge(lb_keys, on=["year", "pentad"], how="inner")
        if not lb_preds.empty:
            by_pentad = (
                lb_preds.groupby(["year", "pentad"], as_index=False)["prob_flash_drought"]
                .agg(["max", "mean"])
                .sort_values(["max", "mean", "year", "pentad"], ascending=[False, False, False, False])
            )
            top = by_pentad.iloc[0]
            batch_peak_year = int(top["year"])
            batch_peak_pentad = int(top["pentad"])

    meta = {
        "generated_utc": datetime.now(UTC).isoformat(),
        "threshold": threshold,
        "calibrator_type": calibrator_type,
        "rows": int(len(exported)),
        "latest_year": int(latest_row["year"]),
        "latest_pentad": int(latest_row["pentad"]),
        "latest_start_date": str(latest_row["start_date"])[:10],
        "latest_end_date": str(latest_row["end_date"])[:10],
        "batch_peak_year": batch_peak_year,
        "batch_peak_pentad": batch_peak_pentad,
    }
    meta_path = output_path.parent / "risk_map_meta.json"
    meta_path.write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(
        f"[+] Exported {len(exported):,} predictions to {output_path} "
        f"(tau*={threshold:.4f}, latest={meta['latest_year']} P{meta['latest_pentad']}, "
        f"batch_focus={batch_peak_year} P{batch_peak_pentad})",
        flush=True,
    )

    if build_map:
        out_dir = output_path.parent
        html_path = generate_region_risk_map(output_path, out_dir / "region_risk_map.html", BOUNDARIES_DIR, focus=focus)
        aggregate_all_levels(output_path, out_dir, BOUNDARIES_DIR)
        print(f"[+] Rebuilt interactive risk map: {html_path}", flush=True)

    return output_path


def main() -> None:
    """Parse CLI arguments and run map prediction export."""
    parser = argparse.ArgumentParser(description="Export calibrated predictions for GIS risk map.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_PATH)
    parser.add_argument("--latest", type=Path, default=DEFAULT_LATEST_PATH)
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--min-year", type=int, default=2019)
    parser.add_argument("--build-map", action="store_true")
    parser.add_argument("--focus", choices=["latest", "2020_peak"], default="latest")
    args = parser.parse_args()
    generate_map_predictions(
        data_path=args.data,
        latest_path=args.latest,
        model_path=args.model,
        output_path=args.out,
        min_year=args.min_year,
        build_map=args.build_map,
        focus=args.focus,
    )


if __name__ == "__main__":
    main()
