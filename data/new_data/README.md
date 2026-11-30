# New data batches

Drop each new monthly batch here as a CSV file. It must have **the same columns** as
`data/processed/flash_drought_dataset.parquet` (one row per `point_id` + `year` + `pentad`).

`preprocess_new_data.py` reads every CSV in this folder (in filename order, so name files
`batch_YYYY_MM*.csv`), validates them, merges them into the base dataset and treats the last
file as the "latest batch" that `monitor.py` checks for drift.

Pushing a change to this folder on `main` triggers the retraining workflow
(`.github/workflows/train.yml`).

## Baseline & Demo Progression

- `batch_2025_12_baseline.csv`: Real rows from Dec 2025 (pentads 68–73, end of 2025 study period). Serves as the pre-demo baseline (`0 High` alerts) so pushing the 2026 dry-season batch (`demo/batch_2026_z_flashdrought_demo.csv`) moves chronologically forward from **Dec 2025 -> Apr 2026**.
