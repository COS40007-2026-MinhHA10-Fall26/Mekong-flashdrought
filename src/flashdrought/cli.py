"""Master Command Line Interface for the Flash Drought AI/ML Pipeline.

Provides commands to execute each phase of the project:
- download: Retrieve raw ERA5-Land time series from CDS.
- preprocess: Aggregate hourly raw zips to daily and pentad interim parquet.
- quality: Run automated data completeness and sanity audit.
- label: Generate flash drought onset labels with right-censoring and diagnostics.
- features: Construct leak-free feature matrix with rolling windows and teleconnections.
- train: Train, calibrate, and tune machine learning models; log runs to MLflow.
- evaluate: Run CV, block bootstrap confidence intervals, and subgroup error analysis.
- explain: Run TreeSHAP global and local attribution diagnostics.
- export: Generate prediction tables for GIS mapping and drift monitoring files.
- all: Execute complete end-to-end pipeline.
"""

import argparse
import sys

from flashdrought.config import ProjectConfig
from flashdrought.evaluation.bootstrap import compute_block_bootstrap_ci
from flashdrought.evaluation.cv import run_expanding_window_cv, run_spatial_cv
from flashdrought.evaluation.error_analysis import run_subgroup_error_analysis
from flashdrought.explain.shap_analysis import run_shap_analysis
from flashdrought.features.build import build_feature_dataset
from flashdrought.handoff.folium_example import generate_folium_reference_map
from flashdrought.handoff.reference_distributions import export_reference_distributions
from flashdrought.ingest.download import download_points
from flashdrought.ingest.preprocess import preprocess_raw_data
from flashdrought.ingest.quality import run_data_quality_audit
from flashdrought.io import load_parquet, save_csv
from flashdrought.labels.diagnostics import run_label_sensitivity_audit
from flashdrought.labels.flash_drought import generate_flash_drought_labels
from flashdrought.models.splits import get_temporal_splits
from flashdrought.models.train import TARGET_COL, train_and_evaluate_models


def main() -> None:
    """Parse command line arguments and execute the corresponding pipeline stage."""
    parser = argparse.ArgumentParser(
        prog="flashdrought",
        description="Flash Drought Prediction Engine for Mekong Delta (COS40007)",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available pipeline commands")

    # Subcommands
    subparsers.add_parser("download", help="Download raw ERA5-Land point time series from CDS")
    subparsers.add_parser("preprocess", help="Preprocess hourly raw data to daily and pentad blocks")
    subparsers.add_parser("quality", help="Run automated data quality audit")
    subparsers.add_parser("label", help="Generate flash drought onset labels and sensitivity audit")
    subparsers.add_parser("features", help="Build master feature matrix")
    subparsers.add_parser("train", help="Train, calibrate, and tune models; log to MLflow")
    subparsers.add_parser("evaluate", help="Run cross-validation and block bootstrap CI")
    subparsers.add_parser("explain", help="Run TreeSHAP explainability diagnostics")
    subparsers.add_parser("handoff", help="Export prediction tables and drift monitoring files")

    all_cmd = subparsers.add_parser("all", help="Execute complete end-to-end pipeline")
    all_cmd.add_argument("--sample", action="store_true", help="Run fast smoke test on sample data")

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)

    cfg = ProjectConfig()

    if args.command == "download":
        print("Starting CDS download...")
        download_points(cfg.points_file, cfg.raw_dir)
        print("Download completed.")

    elif args.command == "preprocess":
        print("Running hourly -> daily -> pentad preprocessing...")
        preprocess_raw_data(cfg.raw_dir, cfg.interim_dir, cfg.points_file)
        print("Preprocessing completed.")

    elif args.command == "quality":
        print("Running data quality audit...")
        run_data_quality_audit(cfg.raw_dir, cfg.points_file, cfg.root / "data" / "data_inventory.csv")
        print("Data quality audit completed.")

    elif args.command == "label":
        print("Generating flash drought labels and sensitivity diagnostics...")
        generate_flash_drought_labels(
            pentad_path=cfg.interim_dir / "pentad.parquet",
            output_path=cfg.processed_dir / "pentad_labeled.parquet",
            ref_start_year=2000,
            ref_end_year=2014,
            max_decline_pentads=4,
            min_persistence_pentads=1,
            annual_dryness_threshold=40.0,
        )
        run_label_sensitivity_audit(
            pentad_path=cfg.interim_dir / "pentad.parquet",
            reports_dir=cfg.reports_dir,
            figures_dir=cfg.figures_dir,
        )
        print("Label generation and audit completed.")

    elif args.command == "features":
        print("Building leak-free feature dataset...")
        build_feature_dataset(
            labeled_pentad_path=cfg.processed_dir / "pentad_labeled.parquet",
            daily_path=cfg.interim_dir / "daily.parquet",
            raw_dir=cfg.raw_dir,
            output_path=cfg.processed_dir / "flash_drought_dataset.parquet",
        )
        print("Feature building completed.")

    elif args.command == "train":
        print("Training calibrated machine learning models...")
        train_and_evaluate_models(
            dataset_path=cfg.processed_dir / "flash_drought_dataset.parquet",
            models_dir=cfg.models_dir,
            reports_dir=cfg.reports_dir,
            figures_dir=cfg.figures_dir,
        )
        print("Training completed.")

    elif args.command == "evaluate":
        print("Running CV, block bootstrap CI, and subgroup error analysis...")
        df = load_parquet(cfg.processed_dir / "flash_drought_dataset.parquet")
        df_train, df_val, df_test = get_temporal_splits(df, target_col=TARGET_COL)

        # 1. Temporal CV
        print(" - Running Expanding Window Temporal CV...")
        temp_cv_df = run_expanding_window_cv(df)
        save_csv(temp_cv_df, cfg.reports_dir / "temporal_cv_metrics.csv")

        # 2. Spatial CV
        print(" - Running Spatial Leave-Cluster-Out CV...")
        spatial_cv_df = run_spatial_cv(df)
        save_csv(spatial_cv_df, cfg.reports_dir / "spatial_cv_metrics.csv")

        # 3. Subgroup error analysis & Bootstrap
        pred_csv = cfg.reports_dir / "risk_map_predictions_test.csv"
        if pred_csv.exists():
            import pandas as pd

            p_df = pd.read_csv(pred_csv)
            y_prob = p_df["prob_flash_drought"].to_numpy()
            eval_metrics_file = cfg.reports_dir / "model_evaluation_metrics.csv"
            opt_thresh = 0.0199
            if eval_metrics_file.exists():
                m_df = pd.read_csv(eval_metrics_file)
                lgb_row = m_df[m_df["Model"].str.contains("LightGBM")]
                if not lgb_row.empty:
                    opt_thresh = float(lgb_row["Threshold"].iloc[0])

            run_subgroup_error_analysis(
                test_df=df_test,
                y_prob=y_prob,
                threshold=opt_thresh,
                output_csv=cfg.reports_dir / "subgroup_evaluation_metrics.csv",
            )
            print(" - Computing Block Bootstrap 95% Confidence Intervals...")
            ci_results = compute_block_bootstrap_ci(
                test_df=df_test,
                y_prob=y_prob,
                threshold=opt_thresh,
                n_bootstraps=500,
            )
            ci_df = pd.DataFrame([{"metric": k, **v} for k, v in ci_results.items()])
            save_csv(ci_df, cfg.reports_dir / "bootstrap_confidence_intervals.csv")

        print("Evaluation completed.")

    elif args.command == "explain":
        print("Running TreeSHAP explainability...")
        run_shap_analysis(
            dataset_path=cfg.processed_dir / "flash_drought_dataset.parquet",
            model_path=cfg.models_dir / "lightgbm_best.txt",
            reports_dir=cfg.reports_dir,
            figures_dir=cfg.figures_dir,
        )
        print("Explainability analysis completed.")

    elif args.command == "handoff":
        print("Exporting prediction maps and drift reference distributions...")
        df = load_parquet(cfg.processed_dir / "flash_drought_dataset.parquet")
        df_train, _, df_test = get_temporal_splits(df, target_col=TARGET_COL)

        # Baseline drift reference distributions
        ref_dir = cfg.reports_dir / "reference_distributions"
        ref_dir.mkdir(parents=True, exist_ok=True)
        export_reference_distributions(df_train, ref_dir)

        # Spatial GIS mapping
        maps_dir = cfg.reports_dir / "maps"
        maps_dir.mkdir(parents=True, exist_ok=True)
        pred_csv = cfg.reports_dir / "risk_map_predictions_test.csv"
        if pred_csv.exists():
            import shutil

            shutil.copy(pred_csv, maps_dir / "risk_map_predictions_test.csv")
            generate_folium_reference_map(
                maps_dir / "risk_map_predictions_test.csv",
                maps_dir / "risk_map_reference.html",
            )

        print("Handoff artifacts exported.")

    elif args.command == "all":
        print("Executing full end-to-end pipeline...")
        # 1. Quality
        run_data_quality_audit(cfg.raw_dir, cfg.points_file, cfg.root / "data" / "data_inventory.csv")
        # 2. Preprocess (already done for raw, but callable)
        preprocess_raw_data(cfg.raw_dir, cfg.interim_dir, cfg.points_file)
        # 3. Label
        generate_flash_drought_labels(
            pentad_path=cfg.interim_dir / "pentad.parquet",
            output_path=cfg.processed_dir / "pentad_labeled.parquet",
        )
        run_label_sensitivity_audit(cfg.interim_dir / "pentad.parquet", cfg.reports_dir, cfg.figures_dir)
        # 4. Features
        build_feature_dataset(
            labeled_pentad_path=cfg.processed_dir / "pentad_labeled.parquet",
            daily_path=cfg.interim_dir / "daily.parquet",
            raw_dir=cfg.raw_dir,
            output_path=cfg.processed_dir / "flash_drought_dataset.parquet",
        )
        # 5. Train
        train_and_evaluate_models(
            dataset_path=cfg.processed_dir / "flash_drought_dataset.parquet",
            models_dir=cfg.models_dir,
            reports_dir=cfg.reports_dir,
            figures_dir=cfg.figures_dir,
        )
        # 6. Explain
        run_shap_analysis(
            dataset_path=cfg.processed_dir / "flash_drought_dataset.parquet",
            model_path=cfg.models_dir / "lightgbm_best.txt",
            reports_dir=cfg.reports_dir,
            figures_dir=cfg.figures_dir,
        )
        # 7. Evaluate
        df = load_parquet(cfg.processed_dir / "flash_drought_dataset.parquet")
        temp_cv_df = run_expanding_window_cv(df)
        save_csv(temp_cv_df, cfg.reports_dir / "temporal_cv_metrics.csv")
        spatial_cv_df = run_spatial_cv(df)
        save_csv(spatial_cv_df, cfg.reports_dir / "spatial_cv_metrics.csv")
        # 8. Handoff
        df_train, _, df_test = get_temporal_splits(df, target_col=TARGET_COL)
        export_reference_distributions(df_train, cfg.reports_dir / "reference_distributions")
        pred_csv = cfg.reports_dir / "risk_map_predictions_test.csv"
        if pred_csv.exists():
            import shutil

            maps_dir = cfg.reports_dir / "maps"
            maps_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy(pred_csv, maps_dir / "risk_map_predictions_test.csv")
            generate_folium_reference_map(
                maps_dir / "risk_map_predictions_test.csv", maps_dir / "risk_map_reference.html"
            )
        print("End-to-end pipeline execution complete!")


if __name__ == "__main__":
    main()
