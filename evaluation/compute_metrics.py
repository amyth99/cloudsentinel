"""
compute_metrics.py - Week 7, Phase 2

Computes overall metrics per detector and the ensemble against ground truth
in eval_dataset.csv (produced by Phase 1).

Outputs:
    metrics_overall.csv - one row per detector with TP/FP/FN/TN, precision,
                          recall, F1, ROC-AUC, PR-AUC.

Usage (PowerShell):
    python compute_metrics.py --input eval_dataset.csv --output metrics_overall.csv

Notes:
    - ROC-AUC and PR-AUC computed only for detectors that produce a
      continuous score (Z-score, Isolation Forest). For IQR and the
      Ensemble, these columns are NaN by design.
    - For Z-score, |z| is used as the anomaly score. For Isolation
      Forest, -score is used (sklearn convention: lower score = more
      anomalous, so we negate to make higher = more anomalous).
    - Rows where the score column is NaN (warmup window) are dropped
      from AUC computation but NOT from precision/recall/F1, since the
      flag column has already been filled to False for those rows.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    precision_recall_fscore_support,
    roc_auc_score,
)

# ---------------------------------------------------------------------------
# Detector registry. Add a new detector by extending this list.
#   name:      display name
#   flag_col:  bool column in eval_dataset.csv
#   score_col: optional continuous score column (None if detector is binary-only)
#   score_sign: how to transform the score so higher = more anomalous
#               "abs" -> use |score|   (Z-score)
#               "neg" -> use -score    (Isolation Forest)
#               None  -> skip AUC
# ---------------------------------------------------------------------------
DETECTORS = [
    {"name": "Z-score",          "flag_col": "zscore_flagged",   "score_col": "zscore",   "score_sign": "abs"},
    {"name": "IQR",              "flag_col": "iqr_flagged",      "score_col": None,       "score_sign": None},
    {"name": "Isolation Forest", "flag_col": "if_flagged",       "score_col": "if_score", "score_sign": "neg"},
    {"name": "Ensemble",         "flag_col": "ensemble_flagged", "score_col": None,       "score_sign": None},
]


def compute_one_detector(y_true: pd.Series, y_pred: pd.Series,
                         scores: pd.Series | None = None) -> dict:
    """Compute metrics for a single detector."""
    cm = confusion_matrix(y_true, y_pred, labels=[False, True])
    tn, fp, fn, tp = cm.ravel()

    precision, recall, f1, _ = precision_recall_fscore_support(
        y_true, y_pred, average="binary", zero_division=0
    )

    roc_auc = np.nan
    pr_auc = np.nan
    if scores is not None:
        mask = ~scores.isna()
        if mask.sum() > 0 and y_true[mask].nunique() > 1:
            roc_auc = roc_auc_score(y_true[mask], scores[mask])
            pr_auc = average_precision_score(y_true[mask], scores[mask])

    return {
        "tp": int(tp),
        "fp": int(fp),
        "fn": int(fn),
        "tn": int(tn),
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "roc_auc": float(roc_auc) if not np.isnan(roc_auc) else np.nan,
        "pr_auc": float(pr_auc) if not np.isnan(pr_auc) else np.nan,
    }


def transform_score(series: pd.Series, sign: str) -> pd.Series:
    if sign == "abs":
        return series.abs()
    if sign == "neg":
        return -series
    return series


def main():
    parser = argparse.ArgumentParser(description="Phase 2: overall metrics")
    parser.add_argument("--input", default="eval_dataset.csv")
    parser.add_argument("--output", default="metrics_overall.csv")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    df = pd.read_csv(input_path)
    print(f"Loaded {len(df)} rows from {input_path}")

    if "is_true_anomaly" not in df.columns:
        print("ERROR: is_true_anomaly column missing. Did Phase 1 complete?", file=sys.stderr)
        sys.exit(1)

    y_true = df["is_true_anomaly"].astype(bool)
    n_pos = int(y_true.sum())
    n_neg = int((~y_true).sum())
    print(f"Ground truth: {n_pos} anomalies, {n_neg} normal rows")
    print()

    rows = []
    for det in DETECTORS:
        if det["flag_col"] not in df.columns:
            print(f"SKIP {det['name']}: missing column {det['flag_col']}")
            continue
        y_pred = df[det["flag_col"]].astype(bool)

        scores = None
        if det["score_col"] and det["score_col"] in df.columns:
            scores = transform_score(df[det["score_col"]].astype(float), det["score_sign"])

        result = compute_one_detector(y_true, y_pred, scores)
        result["detector"] = det["name"]
        rows.append(result)

    out = pd.DataFrame(rows)[[
        "detector", "tp", "fp", "fn", "tn",
        "precision", "recall", "f1", "roc_auc", "pr_auc",
    ]]

    print("=" * 78)
    print("OVERALL METRICS")
    print("=" * 78)
    for _, row in out.iterrows():
        print(f"\n{row['detector']}:")
        print(f"  TP={row['tp']:>4}  FP={row['fp']:>4}  FN={row['fn']:>4}  TN={row['tn']:>4}")
        print(f"  Precision={row['precision']:.3f}  "
              f"Recall={row['recall']:.3f}  F1={row['f1']:.3f}")
        if not np.isnan(row["roc_auc"]):
            print(f"  ROC-AUC={row['roc_auc']:.3f}  PR-AUC={row['pr_auc']:.3f}")
    print("=" * 78)

    out.to_csv(args.output, index=False)
    print(f"\nWrote: {args.output}")

    # Ensemble vs best individual diagnostic
    ensemble_row = out[out["detector"] == "Ensemble"]
    if not ensemble_row.empty:
        ensemble_f1 = ensemble_row["f1"].iloc[0]
        individual = out[out["detector"] != "Ensemble"]
        best = individual.loc[individual["f1"].idxmax()]
        print()
        if ensemble_f1 >= best["f1"]:
            print(f"Ensemble F1 ({ensemble_f1:.3f}) >= best individual "
                  f"({best['detector']} at {best['f1']:.3f}). Good.")
        else:
            print(f"NOTE: Ensemble F1 ({ensemble_f1:.3f}) < best individual "
                  f"({best['detector']} at {best['f1']:.3f}).")
            print("This is a finding: ensemble trades recall for precision via")
            print("the AND-clause on Z-score AND IF. Document in Chapter 5.")


if __name__ == "__main__":
    main()
