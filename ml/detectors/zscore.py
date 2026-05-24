"""
Statistical anomaly detector using Z-scores.
Flags points where cost deviates more than `threshold`
standard deviations from the 7-day rolling mean.

Simple, fast, interpretable. Good for sudden spikes.
Weakness: misses slow drifts and seasonal patterns.
"""
import pandas as pd


class ZScoreDetector:
    def __init__(self, threshold: float = 3.0):
        self.threshold = threshold
        self.name = "zscore"

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Adds columns:
          zscore_score  (float) — absolute deviation value
          zscore_anomaly (bool) — True if score > threshold
        """
        df = df.copy()
        df["zscore_score"] = df["deviation_7d"].abs()
        df["zscore_anomaly"] = df["zscore_score"] > self.threshold
        return df