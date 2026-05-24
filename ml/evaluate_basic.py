import pandas as pd
from sklearn.metrics import precision_score, recall_score, f1_score, confusion_matrix
from ml.ensemble import EnsembleDetector


def main():
    billing = pd.read_csv("data/synthetic_billing.csv")
    labels = pd.read_csv("data/ground_truth_labels.csv")

    labels["is_true_anomaly"] = True
    billing = billing.merge(
        labels[["billing_date", "service_id", "region", "is_true_anomaly"]],
        on=["billing_date", "service_id", "region"],
        how="left",
    )
    billing["is_true_anomaly"] = billing["is_true_anomaly"].fillna(False)

    true_count = int(billing["is_true_anomaly"].sum())
    true_rate = billing["is_true_anomaly"].mean() * 100
    print(f"Total records:        {len(billing)}")
    print(f"True anomalies:       {true_count}")
    print(f"True anomaly rate:    {true_rate:.2f}%")
    print()

    ensemble = EnsembleDetector(min_votes=2)
    results = ensemble.run(billing)

    y_true = results["is_true_anomaly"].astype(int)

    print()
    print("=" * 50)

    # Ensemble metrics
    y_pred = results["ensemble_anomaly"].astype(int)
    p = precision_score(y_true, y_pred)
    r = recall_score(y_true, y_pred)
    f = f1_score(y_true, y_pred)
    cm = confusion_matrix(y_true, y_pred)
    print()
    print("         ENSEMBLE (2+ votes)")
    print(f"  Precision: {p:.3f}")
    print(f"  Recall:    {r:.3f}")
    print(f"  F1 Score:  {f:.3f}")
    print(f"  Confusion Matrix:")
    print(f"    TN={cm[0][0]}  FP={cm[0][1]}")
    print(f"    FN={cm[1][0]}  TP={cm[1][1]}")

    # Individual detector metrics
    for name in ["zscore", "prophet", "iforest"]:
        y_pred_s = results[f"{name}_anomaly"].astype(int)
        p2 = precision_score(y_true, y_pred_s)
        r2 = recall_score(y_true, y_pred_s)
        f2 = f1_score(y_true, y_pred_s)
        print()
        print(f"                    {name.upper()}")
        print(f"  Precision: {p2:.3f}")
        print(f"  Recall:    {r2:.3f}")
        print(f"  F1 Score:  {f2:.3f}")

    # Detection by anomaly type
    gt_labels = pd.read_csv("data/ground_truth_labels.csv")
    merged = results.merge(
        gt_labels,
        on=["billing_date", "service_id", "region"],
        how="left",
    )
    at_col = "anomaly_type_y" if "anomaly_type_y" in merged.columns else "anomaly_type"

    print()
    print()
    print("DETECTION BY ANOMALY TYPE:")
    for atype in merged[at_col].dropna().unique():
        mask = merged[at_col] == atype
        caught = int(merged.loc[mask, "ensemble_anomaly"].sum())
        total = int(mask.sum())
        pct = caught / total * 100
        print(f"  {atype:25s}: {caught}/{total} caught ({pct:.0f}%)")


if __name__ == "__main__":
    main()