"""
summarize_shap_scores.py - Week 7, Phase 4c

After you fill in the rubric_score column in sample_shap.csv, run this
to compute summary statistics for Chapter 5.

Usage (PowerShell):
    python summarize_shap_scores.py --input sample_shap.csv --output shap_summary.csv

Reports:
    - Overall mean score and distribution
    - Mean score by true_anomaly_type
    - Mean score by TP / FP status
    - Identifies one Score-3 and one Score-1 example for inclusion in the
      dissertation chapter as worked examples
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd


def main():
    parser = argparse.ArgumentParser(description="Phase 4c: summarise SHAP rubric scores")
    parser.add_argument("--input", default="sample_shap.csv")
    parser.add_argument("--output", default="shap_summary.csv")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    df = pd.read_csv(input_path)

    if "rubric_score" not in df.columns:
        print("ERROR: rubric_score column missing", file=sys.stderr)
        sys.exit(1)

    # Coerce to numeric; flag any unfilled rows
    df["rubric_score"] = pd.to_numeric(df["rubric_score"], errors="coerce")
    n_total = len(df)
    n_scored = int(df["rubric_score"].notna().sum())
    n_unscored = n_total - n_scored
    if n_unscored > 0:
        print(f"WARNING: {n_unscored} of {n_total} rows have no rubric_score")
        print("        Fill those in before treating these results as final.")
    print(f"Scored rows: {n_scored} of {n_total}")
    print()

    scored = df.dropna(subset=["rubric_score"]).copy()
    if scored.empty:
        print("ERROR: no scored rows found", file=sys.stderr)
        sys.exit(1)

    # Validate scores are 1, 2, or 3
    invalid = ~scored["rubric_score"].isin([1, 2, 3])
    if invalid.any():
        print(f"WARNING: {int(invalid.sum())} rows have scores outside {{1, 2, 3}}")
        scored = scored[~invalid]

    overall_mean = scored["rubric_score"].mean()
    overall_std = scored["rubric_score"].std()
    dist = scored["rubric_score"].value_counts().sort_index()

    print("=" * 64)
    print("OVERALL")
    print("=" * 64)
    print(f"Mean score:           {overall_mean:.2f}")
    print(f"Std dev:              {overall_std:.2f}")
    print(f"Distribution:")
    for score in [1, 2, 3]:
        count = int(dist.get(score, 0))
        pct = (count / len(scored)) * 100 if len(scored) else 0
        print(f"  Score {score}:            {count}  ({pct:.1f}%)")
    print()

    print("=" * 64)
    print("BY ANOMALY TYPE")
    print("=" * 64)
    by_type = scored.groupby("true_anomaly_type")["rubric_score"].agg(["count", "mean", "std"])
    for t, row in by_type.iterrows():
        print(f"  {t:<22} n={int(row['count']):>2}  mean={row['mean']:.2f}  std={row['std']:.2f}")
    print()

    print("=" * 64)
    print("BY TP / FP STATUS")
    print("=" * 64)
    if "is_true_positive" in scored.columns:
        scored["is_true_positive"] = scored["is_true_positive"].astype(bool)
        by_tpfp = scored.groupby("is_true_positive")["rubric_score"].agg(["count", "mean", "std"])
        for is_tp, row in by_tpfp.iterrows():
            label = "True Positive" if is_tp else "False Positive"
            print(f"  {label:<22} n={int(row['count']):>2}  mean={row['mean']:.2f}  std={row['std']:.2f}")
    print()

    # Worked examples for the chapter
    print("=" * 64)
    print("SUGGESTED WORKED EXAMPLES FOR CHAPTER 5")
    print("=" * 64)
    high = scored[scored["rubric_score"] == 3]
    low = scored[scored["rubric_score"] == 1]
    if not high.empty:
        ex = high.iloc[0]
        print(f"  Score 3 example:")
        print(f"    anomaly_id={ex['anomaly_id']}  service={ex['service']}  "
              f"date={ex['date']}")
        print(f"    type={ex['true_anomaly_type']}  top_feature={ex['top_feature_1']}")
    if not low.empty:
        ex = low.iloc[0]
        print(f"  Score 1 example:")
        print(f"    anomaly_id={ex['anomaly_id']}  service={ex['service']}  "
              f"date={ex['date']}")
        print(f"    type={ex['true_anomaly_type']}  top_feature={ex['top_feature_1']}")
    print()

    # Persist summary CSV
    summary_rows = [
        {"metric": "n_scored", "value": n_scored},
        {"metric": "overall_mean", "value": overall_mean},
        {"metric": "overall_std", "value": overall_std},
    ]
    for score in [1, 2, 3]:
        summary_rows.append({"metric": f"count_score_{score}", "value": int(dist.get(score, 0))})
    for t, row in by_type.iterrows():
        summary_rows.append({"metric": f"mean_{t}", "value": float(row["mean"])})

    pd.DataFrame(summary_rows).to_csv(args.output, index=False)
    print(f"Wrote: {args.output}")


if __name__ == "__main__":
    main()
