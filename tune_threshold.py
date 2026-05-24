"""Find the optimal weighted score threshold for the ensemble."""
import pandas as pd
from sklearn.metrics import precision_score, recall_score, f1_score
from ml.ensemble import EnsembleDetector

# Load and prep data
billing = pd.read_csv("data/synthetic_billing.csv")
labels = pd.read_csv("data/ground_truth_labels.csv")
labels["is_true_anomaly"] = True
billing = billing.merge(
    labels[["billing_date", "service_id", "region", "is_true_anomaly"]],
    on=["billing_date", "service_id", "region"],
    how="left",
)
billing["is_true_anomaly"] = billing["is_true_anomaly"].fillna(False)

# Run ensemble once
ensemble = EnsembleDetector()
results = ensemble.run(billing)
y_true = results["is_true_anomaly"].astype(int)

# Test different score thresholds
print("\nThreshold sweep (weighted: zscore=0.5, prophet=0.25, iforest=0.25):")
print(f"{'Threshold':>10} {'Precision':>10} {'Recall':>10} {'F1':>10} {'Flagged':>10}")
print("-" * 55)

best_f1 = 0
best_t = 0

for t in [0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50, 0.55, 0.60]:
    pred = (results["ensemble_score"] >= t).astype(int)
    if pred.sum() == 0:
        continue
    p = precision_score(y_true, pred)
    r = recall_score(y_true, pred)
    f = f1_score(y_true, pred)
    flagged = int(pred.sum())
    marker = ""
    if f > best_f1:
        best_f1 = f
        best_t = t
        marker = " <-- best"
    print(f"{t:>10.2f} {p:>10.3f} {r:>10.3f} {f:>10.3f} {flagged:>10}{marker}")

print(f"\nBest threshold: {best_t} with F1={best_f1:.3f}")

# Compare with individual detectors
print("\nIndividual detector baselines:")
for name in ["zscore", "prophet", "iforest"]:
    y_pred_s = results[f"{name}_anomaly"].astype(int)
    p = precision_score(y_true, y_pred_s)
    r = recall_score(y_true, y_pred_s)
    f = f1_score(y_true, y_pred_s)
    print(f"  {name:>10}: P={p:.3f} R={r:.3f} F1={f:.3f}")