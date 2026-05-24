"""
ML-based anomaly detector using Isolation Forest (scikit-learn).
Uses multiple engineered features to detect multi-dimensional anomalies —
weird *combinations* of features, not just extreme single values.

Good for: complex/subtle anomalies that statistical methods miss.
Weakness: no built-in explanation of *why* — that's what SHAP (Week 4) adds.
"""
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest as SklearnIF


class IsolationForestDetector:
    def __init__(self, contamination: float = 0.05):
        """
        contamination: expected fraction of anomalies.
        0.05 = expect ~5% anomalous. Matches our synthetic data (~4.5%).
        """
        self.contamination = contamination
        self.name = "isolation_forest"
        self.models = {}

        # Features the model will look at
        self.feature_cols = [
            "actual_cost",
            "rolling_mean_7d",
            "rolling_std_7d",
            "deviation_7d",
            "deviation_30d",
            "pct_change",
            "cost_ratio_7d",
            "day_of_week",
            "is_weekend",
            "is_month_end",
        ]

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Adds columns:
          iforest_score   (float) — anomaly score (higher = more anomalous)
          iforest_anomaly (bool)  — True if model says anomaly
        """
        df = df.copy()
        df["iforest_anomaly"] = False
        df["iforest_score"] = 0.0

        for (sid, reg), grp in df.groupby(["service_id", "region"]):
            if len(grp) < 50:
                continue

            X = grp[self.feature_cols].copy()
            X = X.replace([np.inf, -np.inf], np.nan).fillna(0)

            model = SklearnIF(
                n_estimators=100,
                contamination=self.contamination,
                random_state=42,
                n_jobs=-1,
            )

            predictions = model.fit_predict(X)  # 1 = normal, -1 = anomaly
            scores = model.decision_function(X)  # more negative = more anomalous

            idx = grp.index
            df.loc[idx, "iforest_anomaly"] = predictions == -1
            df.loc[idx, "iforest_score"] = -scores  # flip: higher = more anomalous

            self.models[(sid, reg)] = model

        return df