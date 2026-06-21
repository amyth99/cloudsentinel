r"""
build_eval_dataset.py - Week 7, Phase 1

Produces eval_dataset.csv: one row per (service, date) over the full
synthetic horizon, joining ground-truth labels with offline-recomputed
per-detector flags. This file is the source for every downstream metric
in Phases 2-6.

Why offline recomputation:
    The production Neon table holds the *output* of detection (anomalies
    only), not per-detector flags on every row. Re-running the detectors
    offline against the same raw billing data lets us reconstruct the
    full per-row matrix without touching prod. This is faster and safer
    than backfilling Neon.

Usage (PowerShell):
    python build_eval_dataset.py --input ../data/synthetic_billing.csv --output eval_dataset.csv

Expected input columns (rename CONSTANTS below if your CSV differs):
    service_name, billing_date, actual_cost, is_anomaly, anomaly_type

Output columns:
    service, date, cost,
    is_true_anomaly (bool), true_anomaly_type (nullable),
    zscore, zscore_flagged,
    iqr_low, iqr_high, iqr_flagged,
    if_score, if_flagged,
    ensemble_flagged
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

# ---------------------------------------------------------------------------
# Tunable parameters - adjust these to match your production detectors.
# If your production detectors use different windows or thresholds, set them
# here exactly. Divergence between offline eval and prod is the #1 cause of
# misleading metrics.
# ---------------------------------------------------------------------------
ROLLING_WINDOW = 30          # days, must match production
MIN_PERIODS = 7              # min rows before detector emits a value
ZSCORE_THRESHOLD = 3.0
IQR_MULTIPLIER = 1.5
IF_CONTAMINATION = 0.05
IF_RANDOM_STATE = 42
IF_N_ESTIMATORS = 100

# ---------------------------------------------------------------------------
# Column names in YOUR input CSV. These are mapped to canonical internal
# names (service, date, cost) inside the script.
# ---------------------------------------------------------------------------
COL_SERVICE = "service_name"
COL_DATE = "billing_date"
COL_COST = "actual_cost"
COL_IS_ANOMALY = "is_anomaly"
COL_ANOMALY_TYPE = "anomaly_type"

# Expected dataset shape (from project memory). Mismatch triggers warnings.
EXPECTED_ROWS = 10_950
EXPECTED_ANOMALIES = 490
EXPECTED_SERVICES = 15


def detect_zscore(series: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Rolling Z-score with shift(1) so the current point is excluded
    from its own baseline. This shift is critical: without it the
    detector returns ~0 anomalies on synthetic data (a real bug seen
    earlier in this project)."""
    rolling_mean = series.rolling(window=ROLLING_WINDOW, min_periods=MIN_PERIODS).mean().shift(1)
    rolling_std = series.rolling(window=ROLLING_WINDOW, min_periods=MIN_PERIODS).std().shift(1)
    z = (series - rolling_mean) / rolling_std.replace(0, np.nan)
    flagged = z.abs() > ZSCORE_THRESHOLD
    return z, flagged.fillna(False).astype(bool)


def detect_iqr(series: pd.Series) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Rolling IQR. shift(1) for the same reason as Z-score."""
    rolling = series.rolling(window=ROLLING_WINDOW, min_periods=MIN_PERIODS)
    q1 = rolling.quantile(0.25).shift(1)
    q3 = rolling.quantile(0.75).shift(1)
    iqr = q3 - q1
    low = q1 - IQR_MULTIPLIER * iqr
    high = q3 + IQR_MULTIPLIER * iqr
    flagged = (series < low) | (series > high)
    return low, high, flagged.fillna(False).astype(bool)


def detect_isolation_forest(series: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Per-service Isolation Forest on the full history of the series.
    Uses score_samples for the continuous anomaly score and predict for
    the flag. Lower scores = more anomalous (sklearn convention)."""
    X = series.values.reshape(-1, 1)
    model = IsolationForest(
        contamination=IF_CONTAMINATION,
        random_state=IF_RANDOM_STATE,
        n_estimators=IF_N_ESTIMATORS,
    )
    model.fit(X)
    scores = pd.Series(model.score_samples(X), index=series.index)
    preds = pd.Series(model.predict(X), index=series.index)
    flagged = (preds == -1).astype(bool)
    return scores, flagged


def aggregate_to_service_day(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate the input to one row per (service_name, billing_date).
    If your generator already emits one row per (service, day), this
    is a no-op. If it emits multiple rows (per region / resource_group),
    this collapses them by summing cost and OR-ing anomaly labels."""
    grouped = (
        df.groupby([COL_SERVICE, COL_DATE], as_index=False)
        .agg({
            COL_COST: "sum",
            COL_IS_ANOMALY: "max",         # any flagged row -> day flagged
            COL_ANOMALY_TYPE: "first",     # take the first non-null type
        })
    )
    return grouped


def build_eval_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all detectors per service, then return one combined frame."""
    df = df.copy()
    df[COL_DATE] = pd.to_datetime(df[COL_DATE])

    # Defensive collapse to (service, day). Idempotent if already 1:1.
    df = aggregate_to_service_day(df)
    df = df.sort_values([COL_SERVICE, COL_DATE]).reset_index(drop=True)

    out_groups = []
    for svc, group in df.groupby(COL_SERVICE, sort=False):
        g = group.sort_values(COL_DATE).reset_index(drop=True)
        cost = g[COL_COST].astype(float)

        z, z_flag = detect_zscore(cost)
        iqr_low, iqr_high, iqr_flag = detect_iqr(cost)
        if_score, if_flag = detect_isolation_forest(cost)

        g["zscore"] = z
        g["zscore_flagged"] = z_flag
        g["iqr_low"] = iqr_low
        g["iqr_high"] = iqr_high
        g["iqr_flagged"] = iqr_flag
        g["if_score"] = if_score
        g["if_flagged"] = if_flag
        # Tiered ensemble: IQR is the strong signal; Z-score + IF together
        # vote in. This matches the production logic in /detect/run.
        g["ensemble_flagged"] = iqr_flag | (z_flag & if_flag)

        out_groups.append(g)

    result = pd.concat(out_groups, ignore_index=True)

    # Rename to canonical names for downstream phases.
    result = result.rename(columns={
        COL_SERVICE: "service",
        COL_DATE: "date",
        COL_COST: "cost",
        COL_IS_ANOMALY: "is_true_anomaly",
        COL_ANOMALY_TYPE: "true_anomaly_type",
    })

    result["is_true_anomaly"] = result["is_true_anomaly"].astype(bool)
    return result


def sanity_checks(df: pd.DataFrame) -> bool:
    """Print all critical counts. Return False if any expectation fails."""
    ok = True
    total = len(df)
    n_true = int(df["is_true_anomaly"].sum())
    n_services = df["service"].nunique()

    # Per-service row counts (should be tight if 1 row per service-day)
    per_svc_rows = df.groupby("service").size()

    print("=" * 64)
    print("SANITY CHECKS")
    print("=" * 64)
    print(f"Total rows:               {total}  (expected {EXPECTED_ROWS})")
    print(f"True anomalies:           {n_true}  (expected {EXPECTED_ANOMALIES})")
    print(f"Distinct services:        {n_services}  (expected {EXPECTED_SERVICES})")
    print(f"Date range:               {df['date'].min().date()} to {df['date'].max().date()}")
    print(f"Rows per service:         min={per_svc_rows.min()} "
          f"max={per_svc_rows.max()} mean={per_svc_rows.mean():.1f}")
    print()
    print("Ground-truth distribution by type:")
    type_counts = df.loc[df["is_true_anomaly"], "true_anomaly_type"].value_counts()
    if len(type_counts) == 0:
        print("  (none - is_true_anomaly column may be wrong type)")
        ok = False
    else:
        for t, c in type_counts.items():
            print(f"  {t:<28} {c}")
    print()
    print("Per-detector flag counts (entire dataset):")
    print(f"  Z-score flagged:        {int(df['zscore_flagged'].sum())}")
    print(f"  IQR flagged:            {int(df['iqr_flagged'].sum())}")
    print(f"  Isolation Forest:       {int(df['if_flagged'].sum())}")
    print(f"  Ensemble:               {int(df['ensemble_flagged'].sum())}")
    print("=" * 64)

    if total != EXPECTED_ROWS:
        print(f"WARNING: row count {total} != expected {EXPECTED_ROWS}")
        ok = False
    if n_true != EXPECTED_ANOMALIES:
        print(f"WARNING: anomaly count {n_true} != expected {EXPECTED_ANOMALIES}")
        ok = False
    if n_services != EXPECTED_SERVICES:
        print(f"WARNING: service count {n_services} != expected {EXPECTED_SERVICES}")
        ok = False
    if per_svc_rows.min() != per_svc_rows.max():
        print(f"WARNING: uneven rows per service ({per_svc_rows.min()}..{per_svc_rows.max()})")
        ok = False

    print()
    if ok:
        print("All sanity checks passed. Proceed to Phase 2 (compute_metrics.py).")
    else:
        print("One or more sanity checks failed. Inspect input before running Phase 2.")
    return ok


def main():
    parser = argparse.ArgumentParser(description="Phase 1: build evaluation dataset")
    parser.add_argument("--input", required=True, help="Path to synthetic ground-truth CSV")
    parser.add_argument("--output", default="eval_dataset.csv", help="Output CSV path")
    parser.add_argument("--strict", action="store_true",
                        help="Exit non-zero if sanity checks fail")
    args = parser.parse_args()

    input_path = Path(args.input)
    if not input_path.exists():
        print(f"ERROR: input file not found: {input_path}", file=sys.stderr)
        sys.exit(1)

    print(f"Loading: {input_path}")
    df = pd.read_csv(input_path)

    required = {COL_SERVICE, COL_DATE, COL_COST, COL_IS_ANOMALY, COL_ANOMALY_TYPE}
    missing = required - set(df.columns)
    if missing:
        print(f"ERROR: missing columns: {missing}", file=sys.stderr)
        print(f"       found columns:   {list(df.columns)}", file=sys.stderr)
        print(f"       Update the COL_* constants at the top of this script.", file=sys.stderr)
        sys.exit(1)

    print(f"Loaded {len(df)} rows across {df[COL_SERVICE].nunique()} services. "
          f"Running detectors...")
    result = build_eval_dataset(df)

    output_path = Path(args.output)
    result.to_csv(output_path, index=False)
    print(f"Wrote: {output_path}  ({len(result)} rows)")
    print()

    ok = sanity_checks(result)
    if args.strict and not ok:
        sys.exit(2)


if __name__ == "__main__":
    main()
