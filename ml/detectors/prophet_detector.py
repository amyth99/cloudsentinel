"""
Time-series anomaly detector using Facebook Prophet.
Learns seasonal patterns (weekday/weekend, month-end) and trend,
then flags actuals that fall outside the prediction interval.

Good for: seasonal anomalies, gradual drifts.
Weakness: needs history, slow, can't react to sudden one-off spikes as well as Z-score.
"""
import pandas as pd
import numpy as np
from prophet import Prophet
import logging

# Prophet and cmdstanpy are extremely chatty — shut them up
logging.getLogger("prophet").setLevel(logging.WARNING)
logging.getLogger("cmdstanpy").setLevel(logging.WARNING)


class ProphetDetector:
    def __init__(self, interval_width: float = 0.95):
        """
        interval_width: prediction interval width.
        0.95 = points outside the 95% band are anomalies.
        """
        self.interval_width = interval_width
        self.name = "prophet"
        self.models = {}

    def detect(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Adds columns:
          prophet_predicted (float) — Prophet's expected cost
          prophet_score     (float) — how far outside the prediction band
          prophet_anomaly   (bool)  — True if outside the interval
        """
        df = df.copy()
        df["prophet_anomaly"] = False
        df["prophet_score"] = 0.0
        df["prophet_predicted"] = 0.0

        groups = df.groupby(["service_id", "region"])
        total_groups = len(groups)

        for i, ((sid, reg), grp) in enumerate(groups, 1):
            if len(grp) < 30:
                continue

            print(f"    Prophet: training {sid}/{reg} ({i}/{total_groups})")

            # Prophet requires columns named 'ds' and 'y'
            prophet_input = grp[["billing_date", "actual_cost"]].rename(
                columns={"billing_date": "ds", "actual_cost": "y"}
            )
            prophet_input["ds"] = pd.to_datetime(prophet_input["ds"])

            model = Prophet(
                interval_width=self.interval_width,
                daily_seasonality=False,
                weekly_seasonality=True,
                yearly_seasonality=False,
                changepoint_prior_scale=0.05,
            )
            model.fit(prophet_input)

            forecast = model.predict(prophet_input)

            idx = grp.index
            df.loc[idx, "prophet_predicted"] = forecast["yhat"].values

            residual = grp["actual_cost"].values - forecast["yhat"].values
            band_half = (forecast["yhat_upper"].values - forecast["yhat_lower"].values) / 2
            band_half = np.maximum(band_half, 1e-8)

            score = np.abs(residual) / band_half
            df.loc[idx, "prophet_score"] = score
            df.loc[idx, "prophet_anomaly"] = (
                (grp["actual_cost"].values < forecast["yhat_lower"].values)
                | (grp["actual_cost"].values > forecast["yhat_upper"].values)
            )

            self.models[(sid, reg)] = model

        return df