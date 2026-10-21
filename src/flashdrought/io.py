"""I/O and file utility functions for the Flash Drought prediction pipeline.

Provides functions for computing file hashes, saving and loading DataFrames
in Parquet or CSV format, and verifying data file schemas and checksums.
"""

import hashlib
from pathlib import Path

import pandas as pd


def compute_sha256(file_path: str | Path) -> str:
    """Compute the hexadecimal SHA-256 digest of a local file.

    Args:
        file_path: Absolute or relative path to the target file.

    Returns:
        str: Hexadecimal SHA-256 checksum string.

    Raises:
        FileNotFoundError: If the specified file does not exist.
    """
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"File not found for hash calculation: {path}")

    hasher = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def save_parquet(df: pd.DataFrame, file_path: str | Path) -> Path:
    """Save a pandas DataFrame to a Parquet file, ensuring parent directory exists.

    Args:
        df: The pandas DataFrame to serialize.
        file_path: Destination path for the Parquet file.

    Returns:
        Path: Resolved absolute path where the file was saved.
    """
    dest = Path(file_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    df.to_parquet(dest, index=False, engine="pyarrow")
    return dest


def load_parquet(file_path: str | Path) -> pd.DataFrame:
    """Load a Parquet file into a pandas DataFrame.

    Args:
        file_path: Path to the Parquet file.

    Returns:
        pd.DataFrame: Loaded DataFrame.

    Raises:
        FileNotFoundError: If the specified Parquet file does not exist.
    """
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Parquet file does not exist: {path}")
    return pd.read_parquet(path, engine="pyarrow")


def save_csv(df: pd.DataFrame, file_path: str | Path, index: bool = False) -> Path:
    """Save a pandas DataFrame to a CSV file.

    Args:
        df: The pandas DataFrame to write.
        file_path: Destination path for the CSV file.
        index: Whether to write row index. Defaults to False.

    Returns:
        Path: Resolved absolute path where the CSV was written.
    """
    dest = Path(file_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(dest, index=index, encoding="utf-8")
    return dest


def load_csv(file_path: str | Path) -> pd.DataFrame:
    """Load a CSV file into a pandas DataFrame.

    Args:
        file_path: Path to the CSV file.

    Returns:
        pd.DataFrame: Loaded DataFrame.

    Raises:
        FileNotFoundError: If the CSV file does not exist.
    """
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"CSV file does not exist: {path}")
    return pd.read_csv(path, encoding="utf-8")
