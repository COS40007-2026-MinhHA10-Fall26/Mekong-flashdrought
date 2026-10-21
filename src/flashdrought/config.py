"""Configuration management module for the Flash Drought pipeline.

Loads YAML configuration files from the project configs directory, provides
default parameters, and exposes strongly typed paths and configuration objects.
"""

from pathlib import Path
from typing import Any

import yaml


def get_project_root() -> Path:
    """Return the absolute path to the project root directory.

    Returns:
        Path: Absolute path pointing to the project root.
    """
    # Assuming config.py is located at src/flashdrought/config.py
    return Path(__file__).resolve().parents[2]


def load_yaml(config_filename: str) -> dict[str, Any]:
    """Load and parse a YAML configuration file from the configs directory.

    Args:
        config_filename: Name of the YAML file (e.g. 'data.yaml', 'train.yaml').

    Returns:
        dict[str, Any]: Parsed configuration dictionary.

    Raises:
        FileNotFoundError: If the specified configuration file does not exist.
        yaml.YAMLError: If the file contents cannot be parsed as valid YAML.
    """
    root = get_project_root()
    path = root / "configs" / config_filename
    if not path.exists():
        raise FileNotFoundError(f"Configuration file not found: {path}")

    with path.open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data or {}


class ProjectConfig:
    """Unified configuration container providing access to all pipeline parameters."""

    def __init__(self) -> None:
        """Initialize and load all configuration files from the configs directory."""
        self.root: Path = get_project_root()
        self.data_cfg: dict[str, Any] = load_yaml("data.yaml")
        self.label_cfg: dict[str, Any] = load_yaml("label.yaml")
        self.features_cfg: dict[str, Any] = load_yaml("features.yaml")
        self.train_cfg: dict[str, Any] = load_yaml("train.yaml")

        # Key Directory Paths
        self.raw_dir: Path = self.root / self.data_cfg.get("raw_dir", "data/raw")
        self.interim_dir: Path = self.root / self.data_cfg.get("interim_dir", "data/interim")
        self.processed_dir: Path = self.root / self.data_cfg.get("processed_dir", "data/processed")
        self.models_dir: Path = self.root / "models"
        self.reports_dir: Path = self.root / "reports"
        self.figures_dir: Path = self.reports_dir / "figures"
        self.maps_dir: Path = self.reports_dir / "maps"
        self.points_file: Path = self.root / self.data_cfg.get("points_file", "configs/points.csv")

        # Ensure necessary directories exist
        for d in [
            self.raw_dir,
            self.interim_dir,
            self.processed_dir,
            self.models_dir,
            self.reports_dir,
            self.figures_dir,
            self.maps_dir,
        ]:
            d.mkdir(parents=True, exist_ok=True)
