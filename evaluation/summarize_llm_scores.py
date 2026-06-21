r"""
summarize_llm_scores.py - Week 7, Phase 5c

After you fill in accuracy, specificity, and actionability columns
(each 1-5) in sample_llm.csv, run this for the chapter summary stats.

Usage:
    python summarize_llm_scores.py --input sample_llm.csv --output llm_summary.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

AXES = ["accuracy", "specificity", "actionability"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="sample_llm.csv")
    parser.add_argument("--output", default="llm_summary.csv")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    df = pd.read_csv(input_path)
    for ax in AXES:
        if ax not in df.columns:
            print(f"ERROR: missing column: {ax}", file=sys.stderr)
            sys.exit(1)
        df[ax] = pd.to_numeric(df[ax], errors="coerce")

    n_total = len(df)
    scored_mask = df[AXES].notna().all(axis=1)
    n_scored = int(scored_mask.sum())
    n_unscored = n_total - n_scored
    if n_unscored > 0:
        print(f"WARNING: {n_unscored} of {n_total} rows have at least one blank score")

    scored = df[scored_mask].copy()
    if scored.empty:
        print("ERROR: no fully-scored rows", file=sys.stderr)
        sys.exit(1)

    # Reject out-of-range values
    for ax in AXES:
        invalid = ~scored[ax].between(1, 5)
        if invalid.any():
            print(f"WARNING: {int(invalid.sum())} rows have {ax} outside 1-5")
            scored = scored[~invalid]

    print(f"Scored rows: {len(scored)}\n")

    print("=" * 64)
    print("OVERALL")
    print("=" * 64)
    for ax in AXES:
        print(f"  {ax:<14} mean={scored[ax].mean():.2f}  std={scored[ax].std():.2f}")
    print()

    print("=" * 64)
    print("BY ANOMALY TYPE")
    print("=" * 64)
    by_type = scored.groupby("true_anomaly_type")[AXES].agg(["mean", "std"])
    print(by_type.round(2).to_string())
    print()

    print("=" * 64)
    print("BY TP / FP STATUS")
    print("=" * 64)
    if "is_true_positive" in scored.columns:
        scored["is_true_positive"] = scored["is_true_positive"].astype(bool)
        by_tpfp = scored.groupby("is_true_positive")[AXES].agg(["mean", "std"])
        print(by_tpfp.round(2).to_string())
    print()

    print("=" * 64)
    print("SUGGESTED WORKED EXAMPLES FOR CHAPTER 5")
    print("=" * 64)
    # Highest combined and lowest combined
    scored["combined"] = scored[AXES].sum(axis=1)
    top = scored.nlargest(1, "combined").iloc[0]
    bottom = scored.nsmallest(1, "combined").iloc[0]
    print("  Best-rated example (combined score {:.0f}):".format(top["combined"]))
    print(f"    {top['anomaly_id']}  type={top['true_anomaly_type']}")
    print(f"    A={top['accuracy']:.0f} S={top['specificity']:.0f} Act={top['actionability']:.0f}")
    print("  Worst-rated example (combined score {:.0f}):".format(bottom["combined"]))
    print(f"    {bottom['anomaly_id']}  type={bottom['true_anomaly_type']}")
    print(f"    A={bottom['accuracy']:.0f} S={bottom['specificity']:.0f} Act={bottom['actionability']:.0f}")
    print()

    # Persist
    summary_rows = []
    for ax in AXES:
        summary_rows.append({"metric": f"{ax}_mean", "value": float(scored[ax].mean())})
        summary_rows.append({"metric": f"{ax}_std",  "value": float(scored[ax].std())})
    summary_rows.append({"metric": "n_scored", "value": int(len(scored))})
    pd.DataFrame(summary_rows).to_csv(args.output, index=False)
    print(f"Wrote: {args.output}")


if __name__ == "__main__":
    main()
