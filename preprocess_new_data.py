"""Ingest and validate new monthly data batches.

Reads every CSV in data/new_data/, validates it against the base dataset schema,
appends it to the base dataset (duplicates dropped) and writes:
  - data/processed/training_dataset.parquet   merged base + new data
  - data/processed/latest_batch.parquet       the newest batch on its own
  - artifacts/metadata/data_version.txt       md5 + row count + UTC time of the merged file

Rows are keyed by point_id + year + pentad (the dataset has no single `date` column;
start_date/end_date describe the pentad). Exits non-zero if validation fails.
"""

import hashlib
import shutil
import sys
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
BASE_PATH = BASE_DIR / "data/processed/flash_drought_dataset.parquet"
NEW_DATA_DIR = BASE_DIR / "data/new_data"
TRAINING_PATH = BASE_DIR / "data/processed/training_dataset.parquet"
LATEST_PATH = BASE_DIR / "data/processed/latest_batch.parquet"
VERSION_PATH = BASE_DIR / "artifacts/metadata/data_version.txt"

KEY_COLS = ["point_id", "year", "pentad"]
NOT_NULL_COLS = ["point_id", "year", "pentad"]

# Inclusive (min, max) sanity ranges for physical / calendar columns
VALID_RANGES = {
    "year": (2000, 2100),
    "pentad": (1, 73),
    "month": (1, 12),
    "rzsm": (0.0, 1.0),
    "swvl1": (0.0, 1.0),
    "precip_mm": (0.0, 1000.0),
    "t2m_c": (-10.0, 60.0),
    "d2m_c": (-30.0, 50.0),
    "wind_ms": (0.0, 60.0),
    "lat": (5.0, 25.0),
    "lon": (100.0, 112.0),
    "is_onset": (0, 1),
    "target_7d": (0, 1),
    "is_coastal": (0, 1),
}


def validate_batch(df: pd.DataFrame, name: str, required: list[str]) -> list[str]:
    """Return a list of human-readable validation errors for one batch."""
    errors = []
    missing = [c for c in required if c not in df.columns]
    if missing:
        return [f"{name}: missing required columns {missing}"]
    if df.empty:
        return [f"{name}: file has no rows"]

    for col in NOT_NULL_COLS:
        n_null = int(df[col].isna().sum())
        if n_null:
            errors.append(f"{name}: {n_null} null values in '{col}'")

    n_dup = int(df.duplicated(subset=KEY_COLS).sum())
    if n_dup:
        errors.append(f"{name}: {n_dup} duplicate rows on {KEY_COLS}")

    for col, (lo, hi) in VALID_RANGES.items():
        if col not in df.columns:
            continue
        values = pd.to_numeric(df[col], errors="coerce")
        bad = int((values.notna() & ((values < lo) | (values > hi))).sum())
        if bad:
            errors.append(f"{name}: {bad} values of '{col}' outside [{lo}, {hi}]")
    return errors


def load_batches(base: pd.DataFrame) -> tuple[list[tuple[str, pd.DataFrame]], list[str]]:
    """Read and validate all CSV batches (sorted by filename, so the last one is the latest)."""
    batches, errors = [], []
    for csv_path in sorted(NEW_DATA_DIR.glob("*.csv")):
        df = pd.read_csv(csv_path)
        errors += validate_batch(df, csv_path.name, list(base.columns))
        if not errors:
            for col in ("start_date", "end_date"):
                df[col] = pd.to_datetime(df[col])
            # Match base dtypes so concat/parquet keep the same schema
            df = df[list(base.columns)].astype(base.dtypes.to_dict())
        batches.append((csv_path.name, df))
    return batches, errors


def write_version_file(path: Path) -> None:
    """Write the MD5 hash, row count and UTC timestamp of a dataset to data_version.txt."""
    md5 = hashlib.md5(path.read_bytes()).hexdigest()
    rows = len(pd.read_parquet(path))
    VERSION_PATH.parent.mkdir(parents=True, exist_ok=True)
    VERSION_PATH.write_text(
        f"md5: {md5}\nrows: {rows}\nupdated_utc: {datetime.now(UTC).isoformat()}\n", encoding="utf-8"
    )
    print(f"[+] Data version: md5={md5} rows={rows:,} -> {VERSION_PATH}")


def main() -> int:
    """Validate new batches, merge them into the training dataset and return an exit code."""
    if not BASE_PATH.exists():
        print(f"[!] Base dataset not found at {BASE_PATH}. Run `dvc pull` to restore it.")
        return 1
    base = pd.read_parquet(BASE_PATH)
    print(f"[*] Base dataset: {len(base):,} rows")

    batches, errors = load_batches(base)
    if errors:
        print("[!] Validation FAILED:")
        for e in errors:
            print(f"    - {e}")
        return 1

    TRAINING_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not batches:
        print("[*] No batch found in data/new_data/ - copying the base dataset unchanged.")
        shutil.copyfile(BASE_PATH, TRAINING_PATH)
        # With no new batch, the "latest" stream is the most recent year of the base data
        latest = base[base["year"] == base["year"].max()]
    else:
        for name, df in batches:
            print(f"[*] Validated {name}: {len(df):,} rows")
        merged = pd.concat([base] + [df for _, df in batches], ignore_index=True)
        # keep="last": a re-delivered batch row replaces the older copy
        merged = merged.drop_duplicates(subset=KEY_COLS, keep="last").reset_index(drop=True)
        print(f"[*] Merged dataset: {len(merged):,} rows ({len(merged) - len(base):+,} vs base)")
        merged.to_parquet(TRAINING_PATH, index=False)
        latest = batches[-1][1]
        print(f"[*] Latest batch: {batches[-1][0]}")

    latest.reset_index(drop=True).to_parquet(LATEST_PATH, index=False)
    print(f"[+] Wrote {TRAINING_PATH.name} and {LATEST_PATH.name} ({len(latest):,} rows)")
    write_version_file(TRAINING_PATH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
