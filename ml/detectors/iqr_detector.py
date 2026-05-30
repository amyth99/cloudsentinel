import pandas as pd
import numpy as np
from typing import Optional


class IQRDetector:
    """
    Inter-Quartile Range detector for sustained cost elevations.
    Flags rows where cost is above Q3 + multiplier * IQR,
    computed over a rolling historical window per service.
    """

    def __init__(self, multiplier: float = 1.5, window: int = 30):
        self.multiplier = multiplier
        self.window = window          # days of history to compute IQR over

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        df = df.copy().sort_values(["service_id", "billing_date"])

        df["iqr_score"] = 0.0
        df["iqr_anomaly"] = False

        for service_id, group in df.groupby("service_id"):
            idx = group.index
            costs = group["actual_cost"].values

            scores = np.zeros(len(costs))

            for i in range(len(costs)):
                start = max(0, i - self.window)
                history = costs[start:i]     # exclude current row

                if len(history) < 8:         # not enough history yet
                    continue

                q1 = np.percentile(history, 25)
                q3 = np.percentile(history, 75)
                iqr = q3 - q1

                if iqr == 0:
                    continue

                upper_fence = q3 + self.multiplier * iqr
                deviation = (costs[i] - upper_fence) / iqr
                scores[i] = max(0.0, deviation)   # 0 if below fence

            df.loc[idx, "iqr_score"] = scores
            df.loc[idx, "iqr_anomaly"] = scores > 0

        return df