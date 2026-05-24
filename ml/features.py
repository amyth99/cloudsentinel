"""
Feature engineering for anomaly detection.
Takes raw billing records and adds rolling statistics,
temporal features, and deviation metrics that the
detectors use as input signals.
"""
import pandas as pd
import numpy as np


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Input:  Raw billing DataFrame with columns:
            billing_date, service_id, service_name, region, actual_cost
    Output: Same DataFrame with ~12 new feature columns added.
    """
    df = df.copy()
    df["billing_date"] = pd.to_datetime(df["billing_date"])
    df = df.sort_values(["service_id", "region", "billing_date"]).reset_index(drop=True)

    all_groups = []

    for (sid, reg), grp in df.groupby(["service_id", "region"]):
        g = grp.copy()

        # --- Rolling statistics (7-day and 30-day) ---
        g["rolling_mean_7d"] = g["actual_cost"].rolling(7, min_periods=1).mean()
        g["rolling_std_7d"] = g["actual_cost"].rolling(7, min_periods=1).std().fillna(0)
        g["rolling_mean_30d"] = g["actual_cost"].rolling(30, min_periods=1).mean()
        g["rolling_std_30d"] = g["actual_cost"].rolling(30, min_periods=1).std().fillna(0)

        # --- Z-score style deviations ---
        g["deviation_7d"] = (g["actual_cost"] - g["rolling_mean_7d"]) / (g["rolling_std_7d"] + 1e-8)
        g["deviation_30d"] = (g["actual_cost"] - g["rolling_mean_30d"]) / (g["rolling_std_30d"] + 1e-8)

        # --- Cost ratio (actual / rolling mean) ---
        g["cost_ratio_7d"] = g["actual_cost"] / (g["rolling_mean_7d"] + 1e-8)

        # --- Percentage change from previous day ---
        g["pct_change"] = g["actual_cost"].pct_change().fillna(0).clip(-10, 10)

        # --- Temporal features ---
        g["day_of_week"] = g["billing_date"].dt.dayofweek  # 0=Mon 6=Sun
        g["is_weekend"] = (g["day_of_week"] >= 5).astype(int)
        g["day_of_month"] = g["billing_date"].dt.day
        g["is_month_end"] = (g["day_of_month"] >= 28).astype(int)

        all_groups.append(g)

    result = pd.concat(all_groups, ignore_index=True)
    return result