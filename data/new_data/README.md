# New data batches

Drop each new monthly batch here as a CSV file. It must have **the same columns** as
`data/processed/flash_drought_dataset.parquet` (one row per `point_id` + `year` + `pentad`).

`preprocess_new_data.py` reads every CSV in this folder (in filename order, so name files
`batch_YYYY_MM*.csv`), validates them, merges them into the base dataset and treats the last
file as the "latest batch" that `monitor.py` checks for drift.

Pushing a change to this folder on `main` triggers the retraining workflow
(`.github/workflows/train.yml`).

## Demo batch

`batch_2026_demo.csv` is a **replayed batch for the live demo**. It contains the real rows from
the base dataset for pentads 44-55 of 2026 (about Aug-Sep 2026). No values were invented. Because
these rows already exist in the base dataset, merging them adds no new rows; they are used as the
operational stream for drift monitoring.
