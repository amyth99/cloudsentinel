"""
Ensemble anomaly detector – tiered-agreement strategy.

Runs Z-score, IQR, and Isolation Forest independently, then combines:
  - Primary gate : IQR (highest individual F1)
  - Secondary gate: Z-score AND Isolation Forest agreement
  - Final flag   : primary OR secondary

Severity tiers (based on detector agreement count):
  critical : 3 detectors agree
  high     : 2 detectors agree
  medium   : 1 detector (IQR alone, or Z+IF agreement counted as one)

skip_prophet=True omits Prophet for resource-constrained deployments.
"""
import pandas as pd
import numpy as np
from ml.features import engineer_features
from ml.detectors.zscore import ZScoreDetector
from ml.detectors.isolation_forest import IsolationForestDetector
from ml.detectors.iqr_detector import IQRDetector


class EnsembleDetector:
    def __init__(
        self,
        zscore_threshold: float = 3.0,
        prophet_interval: float = 0.95,
        iforest_contamination: float = 0.05,
        iqr_multiplier: float = 1.5,
        iqr_window: int = 30,
        skip_prophet: bool = False,
    ):
        self.skip_prophet = skip_prophet
        self.zscore = ZScoreDetector(threshold=zscore_threshold)
        self.iforest = IsolationForestDetector(contamination=iforest_contamination)
        self.iqr = IQRDetector(multiplier=iqr_multiplier, window=iqr_window)

        if not skip_prophet:
            from ml.detectors.prophet_detector import ProphetDetector
            self.prophet = ProphetDetector(interval_width=prophet_interval)
        else:
            self.prophet = None

    def run(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Full pipeline: raw data -> features -> detectors -> ensemble.

        Returns DataFrame with all original + feature + detector columns, plus:
          ensemble_votes    (int)   – count of detectors that flagged (0–4 or 0–3)
          ensemble_anomaly  (bool)  – True if IQR flagged OR (Z-score AND IF both flagged)
          ensemble_score    (float) – confidence score [0, 1]
          ensemble_severity (str)   – 'critical' / 'high' / 'medium' / None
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

        print("[5] Running IQR detector...")
        featured = self.iqr.detect(featured)

        print("[6] Computing ensemble decision...")

        # --- Vote count (for severity + dissertation analysis) ---
        featured["ensemble_votes"] = (
            featured["zscore_anomaly"].astype(int)
            + featured["prophet_anomaly"].astype(int)
            + featured["iforest_anomaly"].astype(int)
            + featured["iqr_anomaly"].astype(int)
        )

        # --- Ensemble decision: IQR | (Z-score AND IF) ---
        zs_and_if = featured["zscore_anomaly"] & featured["iforest_anomaly"]
        featured["ensemble_anomaly"] = featured["iqr_anomaly"] | zs_and_if

        # --- Confidence score for ranking anomalies ---
        def _scale(s: pd.Series) -> pd.Series:
            lo, hi = s.min(), s.max()
            return (s - lo) / (hi - lo) if hi > lo else pd.Series(0.0, index=s.index)

        # Weighted confidence (only for flagged rows)
        z_conf = _scale(featured["zscore_score"])
        i_conf = _scale(featured["iforest_score"])
        q_conf = _scale(featured["iqr_score"])

        featured["ensemble_score"] = (
            0.30 * z_conf + 0.30 * i_conf + 0.40 * q_conf
        )
        # Zero out score for non-anomalies
        featured.loc[~featured["ensemble_anomaly"], "ensemble_score"] = 0.0

        # --- Severity tiers ---
        featured["ensemble_severity"] = None
        is_anom = featured["ensemble_anomaly"]
        votes = featured["ensemble_votes"]
        featured.loc[is_anom & (votes >= 3), "ensemble_severity"] = "critical"
        featured.loc[is_anom & (votes == 2), "ensemble_severity"] = "high"
        featured.loc[is_anom & (votes <= 1), "ensemble_severity"] = "medium"

        return featured