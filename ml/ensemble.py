"""
Ensemble anomaly detector.
Runs Z-score, Prophet, and Isolation Forest independently,
then combines their votes: if >= min_votes detectors agree
a point is anomalous, the ensemble flags it.

This is the core of RQ1 in your dissertation:
"Does an ensemble approach improve detection over individual methods?"
"""
import pandas as pd
import numpy as np
from ml.features import engineer_features
from ml.detectors.zscore import ZScoreDetector
from ml.detectors.prophet_detector import ProphetDetector
from ml.detectors.isolation_forest import IsolationForestDetector


class EnsembleDetector:
    def __init__(
        self,
        min_votes: int = 2,
        zscore_threshold: float = 3.0,
        prophet_interval: float = 0.95,
        iforest_contamination: float = 0.05,
    ):
        self.min_votes = min_votes
        self.zscore = ZScoreDetector(threshold=zscore_threshold)
        self.prophet = ProphetDetector(interval_width=prophet_interval)
        self.iforest = IsolationForestDetector(contamination=iforest_contamination)

    def run(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Full pipeline: raw data → features → 3 detectors → ensemble vote.

        Returns DataFrame with all original + feature + detector columns, plus:
          ensemble_votes   (int)   — count of detectors that flagged it (0-3)
          ensemble_anomaly (bool)  — True if votes >= min_votes
          ensemble_score   (float) — normalized combined score [0, 1]
        """
        print("[1/5] Engineering features...")
        featured = engineer_features(df)

        print("[2/5] Running Z-score detector...")
        featured = self.zscore.detect(featured)

        print("[3/5] Running Prophet detector (takes ~60s)...")
        featured = self.prophet.detect(featured)

        print("[4/5] Running Isolation Forest detector...")
        featured = self.iforest.detect(featured)

        print("[5/5] Computing ensemble votes...")

        # Majority voting
        featured["ensemble_votes"] = (
            featured["zscore_anomaly"].astype(int)
            + featured["prophet_anomaly"].astype(int)
            + featured["iforest_anomaly"].astype(int)
        )
        featured["ensemble_anomaly"] = featured["ensemble_votes"] >= self.min_votes

        # Normalized combined score (each detector's score scaled 0-1, then averaged)
        def _scale(s: pd.Series) -> pd.Series:
            lo, hi = s.min(), s.max()
            return (s - lo) / (hi - lo) if hi > lo else pd.Series(0.0, index=s.index)

        featured["ensemble_score"] = (
            _scale(featured["zscore_score"])
            + _scale(featured["prophet_score"])
            + _scale(featured["iforest_score"])
        ) / 3.0

        return featured