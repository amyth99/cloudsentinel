"""
Ensemble anomaly detector.
Runs Z-score, Prophet, and Isolation Forest independently,
then combines results using both majority voting AND weighted scoring.

Supports two modes:
  - vote: flags if >= min_votes detectors agree (simple but limited)
  - weighted: normalizes each detector's score, applies weights,
    and thresholds on the combined score (more flexible)

skip_prophet=True runs a lightweight 2-detector ensemble for deployment
on resource-constrained platforms (e.g. Render free tier) where Prophet's
C++ compilation requirements are not available.

This is the core of RQ1 in your dissertation:
"Does an ensemble approach improve detection over individual methods?"
"""
import pandas as pd
import numpy as np
from ml.features import engineer_features
from ml.detectors.zscore import ZScoreDetector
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
        skip_prophet: bool = False,
    ):
        self.min_votes = min_votes
        self.skip_prophet = skip_prophet
        self.zscore = ZScoreDetector(threshold=zscore_threshold)
        self.iforest = IsolationForestDetector(contamination=iforest_contamination)

        if not skip_prophet:
            from ml.detectors.prophet_detector import ProphetDetector
            self.prophet = ProphetDetector(interval_width=prophet_interval)
        else:
            self.prophet = None

        # Weighted scoring: adjust weights based on available detectors
        if skip_prophet:
            self.weights = weights or {"zscore": 0.6, "iforest": 0.4}
        else:
            self.weights = weights or {"zscore": 0.5, "prophet": 0.25, "iforest": 0.25}

        self.score_threshold = score_threshold

    def run(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Full pipeline: raw data -> features -> detectors -> ensemble.

        Returns DataFrame with all original + feature + detector columns, plus:
          ensemble_votes   (int)   - count of detectors that flagged it (0-3)
          ensemble_anomaly (bool)  - True if weighted score >= threshold
          ensemble_score   (float) - weighted combined score [0, 1]
        """
        print("[1] Engineering features...")
        featured = engineer_features(df)

        print("[2] Running Z-score detector...")
        featured = self.zscore.detect(featured)

        if not self.skip_prophet:
            print("[3] Running Prophet detector...")
            featured = self.prophet.detect(featured)
        else:
            print("[3] Skipping Prophet (deploy mode)...")
            featured["prophet_anomaly"] = False
            featured["prophet_score"] = 0.0
            featured["prophet_predicted"] = 0.0

        print("[4] Running Isolation Forest detector...")
        featured = self.iforest.detect(featured)

        print("[5] Computing ensemble scores...")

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
        i_norm = _scale(featured["iforest_score"])

        if not self.skip_prophet:
            p_norm = _scale(featured["prophet_score"])
            featured["ensemble_score"] = (
                self.weights["zscore"] * z_norm
                + self.weights["prophet"] * p_norm
                + self.weights["iforest"] * i_norm
            )
        else:
            featured["ensemble_score"] = (
                self.weights["zscore"] * z_norm
                + self.weights["iforest"] * i_norm
            )

        # Use weighted score threshold instead of vote count
        featured["ensemble_anomaly"] = featured["ensemble_score"] >= self.score_threshold

        return featured