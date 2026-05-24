import pandas as pd
import numpy as np

def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["billing_date"] = pd.to_datetime(df["billing_date"])
    df = df.sort_values(["service_id", "region", "billing_date"]).reset_index(drop=True)

    all_groups = []
    for (sid, reg), grp in df.groupby(["service_id", "region"]):
        g = grp.copy()
        cost = g["actual_cost"]

        # Lagged rolling stats — exclude current point
        shifted = cost.shift(1)
        g["rolling_mean_7d"]  = shifted.rolling(7, min_periods=3).mean()
        g["rolling_std_7d"]   = shifted.rolling(7, min_periods=3).std().fillna(0)
        g["rolling_mean_30d"] = shifted.rolling(30, min_periods=7).mean()
        g["rolling_std_30d"]  = shifted.rolling(30, min_periods=7).std().fillna(0)

        # Z-score deviations using lagged baselines
        g["deviation_7d"]  = (cost - g["rolling_mean_7d"])  / (g["rolling_std_7d"]  + 1e-8)
        g["deviation_30d"] = (cost - g["rolling_mean_30d"]) / (g["rolling_std_30d"] + 1e-8)

        # Cost ratio
        g["cost_ratio_7d"] = cost / (g["rolling_mean_7d"] + 1e-8)

        # Pct change
        g["pct_change"] = cost.pct_change().fillna(0).clip(-10, 10)

        # Temporal
        g["day_of_week"]   = g["billing_date"].dt.dayofweek
        g["is_weekend"]    = (g["day_of_week"] >= 5).astype(int)
        g["day_of_month"]  = g["billing_date"].dt.day
        g["is_month_end"]  = (g["day_of_month"] >= 28).astype(int)

        all_groups.append(g)

    result = pd.concat(all_groups, ignore_index=True)
    return result
