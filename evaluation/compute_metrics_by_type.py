"""
compute_metrics_by_type.py - Week 7, Phase 3

Per-anomaly-type recall breakdown for each detector. Precision is not
segmentable by type (a false positive has no anomaly_type), so this
script reports recall only.

Outputs:
    metrics_by_type.csv - long format: anomaly_type, detector, n_true,
                          n_detected, recall

    Also prints a wide pivot table to stdout (detectors x types) for
    quick visual inspection - this is the table that becomes the
    "honest" heatmap figure in Phase 6.

Usage (PowerShell):
    python compute_metrics_by_type.py --input eval_dataset.csv --output metrics_by_type.csv
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

DETECTORS = [
    {"name": "Z-score",          "flag_col": "zscore_flagged"},
    {"name": "IQR",              "flag_col": "iqr_flagged"},
    {"name": "Isolation Forest", "flag_col": "if_flagged"},
    {"name": "Ensemble",         "flag_col": "ensemble_flagged"},
]


def main():
    parser = argparse.ArgumentParser(description="Phase 3: per-type recall")
    parser.add_argument("--input", default="eval_dataset.csv")
    parser.add_argument("--output", default="metrics_by_type.csv")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    df = pd.read_csv(input_path)
    print(f"Loaded {len(df)} rows from {input_path}")

    df["is_true_anomaly"] = df["is_true_anomaly"].astype(bool)
    anom_df = df[df["is_true_anomaly"]].copy()

    types = sorted(anom_df["true_anomaly_type"].dropna().unique().tolist())
    if not types:
        print("ERROR: no anomaly types found in ground truth", file=sys.stderr)
        sys.exit(1)

    print(f"Anomaly types: {types}")
    print()

    rows = []
    for t in types:
        mask_type = (df["true_anomaly_type"] == t) & df["is_true_anomaly"]
        n_true = int(mask_type.sum())
        for det in DETECTORS:
            if det["flag_col"] not in df.columns:
                continue
            flagged = df[det["flag_col"]].astype(bool)
            n_detected = int((mask_type & flagged).sum())
            recall = n_detected / n_true if n_true > 0 else 0.0
            rows.append({
                "anomaly_type": t,
                "detector": det["name"],
                "n_true": n_true,
                "n_detected": n_detected,
                "recall": recall,
            })

    out = pd.DataFrame(rows)
    out.to_csv(args.output, index=False)

    # Wide view: detectors as rows, types as columns. This is what Phase 6
    # heatmap will render.
    pivot = out.pivot(index="detector", columns="anomaly_type", values="recall")
    detector_order = [d["name"] for d in DETECTORS]
    pivot = pivot.reindex(detector_order)

    # Per-type totals as a header row
    type_totals = anom_df["true_anomaly_type"].value_counts().reindex(pivot.columns).fillna(0).astype(int)

    print("=" * 88)
    print("RECALL BY DETECTOR x ANOMALY TYPE")
    print("=" * 88)
    print()
    header = f"{'(n true)':<22} " + " ".join(f"{int(c):>8}" for c in type_totals.values)
    print(header)
    print(f"{'Anomaly type ->':<22} " + " ".join(f"{c:>8}" for c in pivot.columns))
    print("-" * 88)
    for det in pivot.index:
        row = pivot.loc[det]
        cells = " ".join(f"{v:>8.3f}" if pd.notna(v) else f"{'-':>8}" for v in row.values)
        print(f"{det:<22} {cells}")
    print("=" * 88)
    print()

    # Detailed counts version
    print("DETAILED COUNTS (n_detected / n_true):")
    print("-" * 88)
    count_pivot = out.pivot_table(
        index="detector", columns="anomaly_type",
        values=["n_detected", "n_true"], aggfunc="first",
    )
    for det in detector_order:
        if det not in pivot.index:
            continue
        parts = []
        for t in pivot.columns:
            n_d = int(out.loc[(out["detector"] == det) & (out["anomaly_type"] == t), "n_detected"].iloc[0])
            n_t = int(out.loc[(out["detector"] == det) & (out["anomaly_type"] == t), "n_true"].iloc[0])
            parts.append(f"{n_d}/{n_t}")
        print(f"  {det:<22} " + "   ".join(f"{p:>8}" for p in parts))
    print()
    print(f"Wrote: {args.output}")
    print()

    # Diagnostics
    print("OBSERVATIONS (for Chapter 5 discussion):")
    for det in detector_order:
        if det not in pivot.index:
            continue
        worst_type = pivot.loc[det].idxmin()
        worst_recall = pivot.loc[det].min()
        best_type = pivot.loc[det].idxmax()
        best_recall = pivot.loc[det].max()
        print(f"  {det}: best on {best_type} ({best_recall:.1%}), "
              f"worst on {worst_type} ({worst_recall:.1%})")


if __name__ == "__main__":
    main()
