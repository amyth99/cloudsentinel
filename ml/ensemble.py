"""
Ensemble anomaly detector.
Runs Z-score, Prophet, and Isolation Forest independently,
then combines results using both majority voting AND weighted scoring.

Supports two modes:
  - vote: flags if >= min_votes detectors agree (simple but limited)
  - weighted: normalizes each detector's score, applies weights,
    and thresholds on the combined score (more flexible)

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
        weights: dict = None,
        score_threshold: float = 0.35,
    ):
        self.min_votes = min_votes
        self.zscore = ZScoreDetector(threshold=zscore_threshold)
        self.prophet = ProphetDetector(interval_width=prophet_interval)
        self.iforest = IsolationForestDetector(contamination=iforest_contamination)

        # Weighted scoring: Z-score gets higher weight (more precise)
        self.weights = weights or {"zscore": 0.5, "prophet": 0.25, "iforest": 0.25}
        self.score_threshold = score_threshold

    def run(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Full pipeline: raw data -> features -> 3 detectors -> ensemble.

        Returns DataFrame with all original + feature + detector columns, plus:
          ensemble_votes   (int)   - count of detectors that flagged it (0-3)
          ensemble_anomaly (bool)  - True if weighted score >= threshold
          ensemble_score   (float) - weighted combined score [0, 1]
        """
        print("[1/5] Engineering features...")
        featured = engineer_features(df)

        print("[2/5] Running Z-score detector...")
        featured = self.zscore.detect(featured)

        print("[3/5] Running Prophet detector...")
        featured = self.prophet.detect(featured)

        print("[4/5] Running Isolation Forest detector...")
        featured = self.iforest.detect(featured)

        print("[5/5] Computing ensemble scores...")

        # --- Majority voting (kept for comparison) ---
        featured["ensemble_votes"] = (
            featured["zscore_anomaly"].astype(int)
            + featured["prophet_anomaly"].astype(int)
            + featured["iforest_anomaly"].astype(int)
        )

        # --- Weighted scoring ---
        def _scale(s: pd.Series) -> pd.Series:
            lo, hi = s.min(), s.max()
            return (s - lo) / (hi - lo) if hi > lo else pd.Series(0.0, index=s.index)

        z_norm = _scale(featured["zscore_score"])
        p_norm = _scale(featured["prophet_score"])
        i_norm = _scale(featured["iforest_score"])

        featured["ensemble_score"] = (
            self.weights["zscore"] * z_norm
            + self.weights["prophet"] * p_norm
            + self.weights["iforest"] * i_norm
        )

        # Use weighted score threshold instead of vote count
        featured["ensemble_anomaly"] = featured["ensemble_score"] >= self.score_threshold

        return featured