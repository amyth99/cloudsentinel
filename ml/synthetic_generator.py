import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import os

# --- Section A: Configuration ---
SERVICES = [
    {"service_id": "vm-compute",    "service_name": "Virtual Machines",      "base_daily_cost": 45.0},
    {"service_id": "sql-db",        "service_name": "Azure SQL Database",    "base_daily_cost": 30.0},
    {"service_id": "blob-storage",  "service_name": "Blob Storage",          "base_daily_cost": 8.0},
    {"service_id": "app-service",   "service_name": "App Service",           "base_daily_cost": 22.0},
    {"service_id": "cosmos-db",     "service_name": "Cosmos DB",             "base_daily_cost": 35.0},
    {"service_id": "aks-cluster",   "service_name": "Kubernetes Service",    "base_daily_cost": 55.0},
    {"service_id": "functions",     "service_name": "Azure Functions",       "base_daily_cost": 5.0},
    {"service_id": "cdn",           "service_name": "Content Delivery Network", "base_daily_cost": 12.0},
    {"service_id": "redis-cache",   "service_name": "Azure Cache for Redis", "base_daily_cost": 18.0},
    {"service_id": "cognitive-svc", "service_name": "Cognitive Services",    "base_daily_cost": 15.0},
]

REGIONS = ["eastus", "westeurope", "southeastasia"]

RESOURCE_GROUPS = {
    "eastus": "rg-prod-eastus",
    "westeurope": "rg-prod-westeurope",
    "southeastasia": "rg-prod-sea",
}


# --- Section B: Normal cost generation ---
def generate_base_costs(n_days: int = 365, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    
    end_date = datetime(2025, 4, 25)
    start_date = end_date - timedelta(days=n_days - 1)
    dates = pd.date_range(start=start_date, periods=n_days, freq='D')
    
    records = []
    
    for service in SERVICES:
        for region in REGIONS:
            for i, date in enumerate(dates):
                base = service["base_daily_cost"]
                
                day_of_week = date.dayofweek
                if day_of_week < 5:
                    weekly_factor = 1.1
                else:
                    weekly_factor = 0.75
                
                if date.day >= 28:
                    monthly_factor = 1.15
                else:
                    monthly_factor = 1.0
                
                growth_factor = 1 + (i * 0.0005)
                
                region_modifier = {"eastus": 1.0, "westeurope": 1.08, "southeastasia": 0.85}[region]
                
                noise = np.random.normal(1.0, 0.10)
                
                actual_cost = base * weekly_factor * monthly_factor * growth_factor * region_modifier * noise
                actual_cost = round(max(0.01, actual_cost), 2)
                
                records.append({
                    "billing_date": date.date(),
                    "provider": "azure",
                    "service_id": service["service_id"],
                    "service_name": service["service_name"],
                    "resource_group": RESOURCE_GROUPS[region],
                    "region": region,
                    "actual_cost": actual_cost,
                    "currency": "USD",
                    "is_anomaly": False,
                    "anomaly_type": None,
                })
    
    return pd.DataFrame(records)


# --- Section C: Anomaly injection ---
def inject_anomalies(df: pd.DataFrame, anomaly_rate: float = 0.05, seed: int = 42) -> pd.DataFrame:
    np.random.seed(seed)
    df = df.copy()
    
    groups = df.groupby(["service_id", "region"])
    n_anomalies_target = int(len(df) * anomaly_rate)
    anomalies_injected = 0
    
    anomaly_types = [
        "sudden_spike",
        "gradual_drift",
        "sustained_elevation",
        "periodic_break",
        "correlated_multi",
    ]
    
    for (service_id, region), group in groups:
        if anomalies_injected >= n_anomalies_target:
            break
            
        group_indices = group.index.tolist()
        n_group_anomalies = max(1, int(len(group_indices) * anomaly_rate))
        
        for _ in range(n_group_anomalies):
            if anomalies_injected >= n_anomalies_target:
                break
                
            anomaly_type = np.random.choice(anomaly_types)
            
            start_idx_pos = np.random.randint(30, len(group_indices) - 30)
            start_idx = group_indices[start_idx_pos]
            
            if anomaly_type == "sudden_spike":
                multiplier = np.random.uniform(3.0, 8.0)
                df.loc[start_idx, "actual_cost"] *= multiplier
                df.loc[start_idx, "is_anomaly"] = True
                df.loc[start_idx, "anomaly_type"] = "sudden_spike"
                anomalies_injected += 1
                
            elif anomaly_type == "gradual_drift":
                for j in range(14):
                    idx = group_indices[min(start_idx_pos + j, len(group_indices) - 1)]
                    df.loc[idx, "actual_cost"] *= (1 + 0.05 * (j + 1))
                    df.loc[idx, "is_anomaly"] = True
                    df.loc[idx, "anomaly_type"] = "gradual_drift"
                    anomalies_injected += 1
                    
            elif anomaly_type == "sustained_elevation":
                multiplier = np.random.uniform(2.0, 3.0)
                for j in range(7):
                    idx = group_indices[min(start_idx_pos + j, len(group_indices) - 1)]
                    df.loc[idx, "actual_cost"] *= multiplier
                    df.loc[idx, "is_anomaly"] = True
                    df.loc[idx, "anomaly_type"] = "sustained_elevation"
                    anomalies_injected += 1
                    
            elif anomaly_type == "periodic_break":
                date_val = df.loc[start_idx, "billing_date"]
                if hasattr(date_val, 'weekday'):
                    days_to_sat = (5 - date_val.weekday()) % 7
                else:
                    days_to_sat = 2
                weekend_pos = min(start_idx_pos + days_to_sat, len(group_indices) - 2)
                for j in range(2):
                    idx = group_indices[min(weekend_pos + j, len(group_indices) - 1)]
                    df.loc[idx, "actual_cost"] *= 1.8
                    df.loc[idx, "is_anomaly"] = True
                    df.loc[idx, "anomaly_type"] = "periodic_break"
                    anomalies_injected += 1
                    
            elif anomaly_type == "correlated_multi":
                multiplier = np.random.uniform(2.5, 5.0)
                df.loc[start_idx, "actual_cost"] *= multiplier
                df.loc[start_idx, "is_anomaly"] = True
                df.loc[start_idx, "anomaly_type"] = "correlated_multi"
                anomalies_injected += 1
    
    df["actual_cost"] = df["actual_cost"].round(2)
    print(f"Injected {anomalies_injected} anomalies ({anomalies_injected/len(df)*100:.1f}%)")
    return df


# --- Section D: Main ---
def generate_dataset(n_days: int = 365, anomaly_rate: float = 0.05, seed: int = 42) -> pd.DataFrame:
    print(f"Generating {n_days} days of billing data...")
    df = generate_base_costs(n_days=n_days, seed=seed)
    print(f"Base records: {len(df)}")
    
    df = inject_anomalies(df, anomaly_rate=anomaly_rate, seed=seed)
    
    print(f"\nTotal records: {len(df)}")
    print(f"Anomalous records: {df['is_anomaly'].sum()}")
    print(f"Anomaly breakdown:")
    print(df[df['is_anomaly']].groupby('anomaly_type').size())
    
    return df


def save_to_csv(df: pd.DataFrame, path: str = "data/synthetic_billing.csv"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    df.to_csv(path, index=False)
    print(f"Saved {len(df)} records to {path}")


if __name__ == "__main__":
    df = generate_dataset()
    save_to_csv(df)
    
    print(f"\nCost stats:")
    print(df.groupby('is_anomaly')['actual_cost'].describe())