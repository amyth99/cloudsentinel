"""
SHAP explainability for Isolation Forest detections.

Uses TreeExplainer to attribute each anomaly flag to the features
that drove the Isolation Forest's decision. Answers the question:
"WHY was this row flagged?" — which is Week 4's core deliverable
and feeds into the dissertation's explainability narrative.

Works with the per-(service_id, region) model structure in
IsolationForestDetector.models.
"""
import json
import numpy as np
import pandas as pd
import shap


def compute_shap_for_anomalies(
    detector,
    featured_df: pd.DataFrame,
    anomaly_mask: pd.Series,
) -> pd.DataFrame:
    """
    Compute SHAP values for anomaly rows using the fitted IF models.

    Args:
        detector: fitted IsolationForestDetector with .models and .feature_cols
        featured_df: full featured DataFrame (same one passed to detector.detect)
        anomaly_mask: boolean Series indicating which rows are ensemble anomalies

    Returns:
        DataFrame indexed like featured_df, with columns:
          shap_json    – full SHAP values as JSON string
          shap_top5    – list of top 5 contributing features
    """
    feature_cols = detector.feature_cols
    anomaly_rows = featured_df[anomaly_mask].copy()

    shap_json_col = pd.Series("", index=featured_df.index)
    shap_top5_col = pd.Series(None, index=featured_df.index, dtype=object)

    if len(anomaly_rows) == 0 or len(detector.models) == 0:
        return pd.DataFrame({
            "shap_json": shap_json_col,
            "shap_top5": shap_top5_col,
        })

    for (sid, reg), model in detector.models.items():
        # Find anomaly rows belonging to this (service_id, region) group
        group_mask = (
            anomaly_mask
            & (featured_df["service_id"] == sid)
            & (featured_df["region"] == reg)
        )
        group_rows = featured_df[group_mask]

        if len(group_rows) == 0:
            continue

        X = group_rows[feature_cols].replace([np.inf, -np.inf], np.nan).fillna(0).values

        try:
            explainer = shap.TreeExplainer(model)
            shap_values = explainer.shap_values(X)  # shape (n_rows, n_features)
        except Exception as e:
            print(f"  SHAP failed for ({sid}, {reg}): {e}")
            continue

        for i, row_idx in enumerate(group_rows.index):
            row_shap = dict(zip(feature_cols, [round(float(v), 6) for v in shap_values[i]]))
            shap_json_col.at[row_idx] = json.dumps(row_shap)

            # Top 5 by absolute SHAP value
            sorted_feats = sorted(
                row_shap.items(),
                key=lambda x: abs(x[1]),
                reverse=True
            )[:5]
            shap_top5_col.at[row_idx] = [
                {"feature": k, "shap_value": v, "direction": "up" if v > 0 else "down"}
                for k, v in sorted_feats
            ]

    return pd.DataFrame({
        "shap_json": shap_json_col,
        "shap_top5": shap_top5_col,
    })


def format_shap_summary(top5: list) -> str:
    """
    Convert top-5 SHAP features into a plain-English sentence.
    Used for the shap_features column in the anomalies table.
    """
    if not top5:
        return ""

    parts = []
    for item in top5[:3]:  # top 3 for brevity
        feat = item["feature"].replace("_", " ")
        direction = "above normal" if item["direction"] == "up" else "below normal"
        parts.append(f"{feat} ({direction})")

    return "Flagged primarily due to: " + ", ".join(parts) + "."