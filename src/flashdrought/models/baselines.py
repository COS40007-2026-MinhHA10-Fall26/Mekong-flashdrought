"""Meteorological baseline models for flash drought onset benchmark comparisons.

Implements two standard climatological baselines:
1. Climatology Baseline: Forecasts the historical empirical probability of flash drought onset
   for each calendar pentad (1-73), fitted exclusively on the training period (2000-2014) with
   circular smoothing (+/- 2 pentads).
2. Persistence Baseline: Forecasts onset continuation based on current antecedent soil moisture
   stress (predicting 1 if the current pentad is already below the 20th percentile, 0 otherwise).
"""

import numpy as np
import pandas as pd


class ClimatologyBaseline:
    """Climatological empirical frequency forecast model."""

    def __init__(self) -> None:
        """Initialize ClimatologyBaseline."""
        self.pentad_probs: dict[int, float] = {}
        self.overall_prob: float = 0.0

    def fit(self, df_train: pd.DataFrame, target_col: str = "target_7d") -> "ClimatologyBaseline":
        """Fit empirical pentad onset frequencies strictly on training observations.

        Args:
            df_train: Training DataFrame with 'pentad' and target_col.
            target_col: Target column name.

        Returns:
            ClimatologyBaseline: Self instance.
        """
        self.overall_prob = float(df_train[target_col].mean())
        raw_rates = df_train.groupby("pentad")[target_col].mean().to_dict()

        # Circular smoothing across +/- 2 pentads to avoid noisy small sample zero bins
        for p in range(1, 74):
            window = [(p + offset - 1) % 73 + 1 for offset in [-2, -1, 0, 1, 2]]
            rates = [raw_rates.get(wp, self.overall_prob) for wp in window]
            self.pentad_probs[p] = float(np.mean(rates))

        return self

    def predict_proba(self, df: pd.DataFrame) -> np.ndarray:
        """Predict onset probabilities based on calendar pentad.

        Args:
            df: DataFrame containing 'pentad' column.

        Returns:
            np.ndarray: 2D array of shape (N, 2) matching scikit-learn format [P(0), P(1)].
        """
        p1 = np.array([self.pentad_probs.get(int(p), self.overall_prob) for p in df["pentad"]])
        p0 = 1.0 - p1
        return np.column_stack([p0, p1])

    def predict(self, df: pd.DataFrame, threshold: float = 0.5) -> np.ndarray:
        """Predict binary onset labels given a decision threshold.

        Args:
            df: DataFrame containing 'pentad'.
            threshold: Probability threshold.

        Returns:
            np.ndarray: Binary integer predictions (0 or 1).
        """
        probs = self.predict_proba(df)[:, 1]
        return (probs >= threshold).astype(int)


class PersistenceBaseline:
    """Persistence model based on current antecedent soil moisture stress."""

    def __init__(self, percentile_threshold: float = 20.0) -> None:
        """Initialize PersistenceBaseline.

        Args:
            percentile_threshold: Upper soil moisture percentile defining current drought stress.
        """
        self.threshold: float = percentile_threshold
        self.prior_p1: float = 0.05

    def fit(self, df_train: pd.DataFrame, target_col: str = "target_7d") -> "PersistenceBaseline":
        """Fit prior probability for non-stressed state from training set.

        Args:
            df_train: Training DataFrame with target_col.
            target_col: Target column name.

        Returns:
            PersistenceBaseline: Self instance.
        """
        self.prior_p1 = float(df_train[target_col].mean())
        return self

    def predict_proba(self, df: pd.DataFrame) -> np.ndarray:
        """Predict probability: elevated probability if already in stress (RZSM <= P20).

        Args:
            df: DataFrame containing 'rzsm_pentad_percentile'.

        Returns:
            np.ndarray: 2D array of shape (N, 2) [P(0), P(1)].
        """
        in_stress = (df["rzsm_pentad_percentile"] <= self.threshold).to_numpy()
        p1 = np.where(in_stress, 0.40, self.prior_p1)
        p0 = 1.0 - p1
        return np.column_stack([p0, p1])

    def predict(self, df: pd.DataFrame, threshold: float = 0.5) -> np.ndarray:
        """Predict binary onset labels based on whether current state is in drought.

        Args:
            df: DataFrame containing 'rzsm_pentad_percentile'.
            threshold: Threshold (unused for direct binary persistence).

        Returns:
            np.ndarray: Binary integer predictions (0 or 1).
        """
        probs = self.predict_proba(df)[:, 1]
        return (probs >= threshold).astype(int)
