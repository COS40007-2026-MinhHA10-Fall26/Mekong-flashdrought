"""Data ingestion and preprocessing subpackage for ERA5-Land time series.

Provides tools for CDS API client management, multi-point concurrent download,
hourly-to-daily-to-pentad aggregation, and data quality validation.
"""

from flashdrought.ingest.cds_client import get_cds_client
from flashdrought.ingest.preprocess import preprocess_raw_data
from flashdrought.ingest.quality import run_data_quality_audit

__all__ = ["get_cds_client", "preprocess_raw_data", "run_data_quality_audit"]
