r"""
sample_llm_for_rubric.py - Week 7, Phase 5a

Pulls anomalies with LLM remediation suggestions from production
(Neon), joins with synthetic ground truth, samples 6 per anomaly
type, and writes sample_llm.csv for manual 3-axis rubric scoring.

Usage (PowerShell):
    $env:DATABASE_URL = "postgresql://USER:PASS@HOST/DBNAME?sslmode=require"
    python sample_llm_for_rubric.py --ground-truth ../data/synthetic_billing.csv --output sample_llm.csv

Requirements:
    pip install psycopg2-binary pandas
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import pandas as pd

COLUMN_CANDIDATES = {
    "anomaly_id":      ["anomaly_id", "id", "uuid"],
    "service":         ["service_name", "service", "svc_name"],
    "date":            ["anomaly_date", "detection_date", "billing_date", "date"],
    "severity":        ["severity", "severity_tier", "tier"],
    "llm_remediation": ["llm_remediation", "remediation", "llm_suggestion"],
}

OPTIONAL_COLUMNS = {
    "actual_cost":     ["actual_cost", "cost"],
    "predicted_cost":  ["predicted_cost", "expected_cost"],
    "deviation_pct":   ["deviation_pct", "deviation_percent"],
    "llm_explanation": ["llm_explanation", "explanation"],
    "detector_flags":  ["detector_flags", "detectors"],
}

ANOMALIES_TABLE = "anomalies"
COL_GT_SERVICE = "service_name"
COL_GT_DATE = "billing_date"
COL_GT_IS_ANOMALY = "is_anomaly"
COL_GT_ANOMALY_TYPE = "anomaly_type"

SAMPLES_PER_TYPE = 6
RANDOM_SEED = 42


def resolve_columns(actual_cols):
    actual_lower = {c.lower(): c for c in actual_cols}
    required = {}
    missing = []
    for internal, candidates in COLUMN_CANDIDATES.items():
        found = None
        for cand in candidates:
            if cand.lower() in actual_lower:
                found = actual_lower[cand.lower()]
                break
        if found is None:
            missing.append((internal, candidates))
        required[internal] = found

    if missing:
        print("ERROR: could not resolve required columns:", file=sys.stderr)
        for internal, candidates in missing:
            print(f"  '{internal}' (tried: {', '.join(candidates)})", file=sys.stderr)
        print(f"\nActual columns in '{ANOMALIES_TABLE}':", file=sys.stderr)
        for c in actual_cols:
            print(f"  - {c}", file=sys.stderr)
        sys.exit(1)

    optional = {}
    for internal, candidates in OPTIONAL_COLUMNS.items():
        found = None
        for cand in candidates:
            if cand.lower() in actual_lower:
                found = actual_lower[cand.lower()]
                break
        optional[internal] = found
    return required, optional


def fetch_anomalies(db_url):
    try:
        import psycopg2
        import psycopg2.extras
    except ImportError:
        print("ERROR: pip install psycopg2-binary", file=sys.stderr)
        sys.exit(1)

    try:
        conn = psycopg2.connect(db_url)
    except psycopg2.OperationalError as e:
        print(f"ERROR: could not connect: {e}", file=sys.stderr)
        sys.exit(1)

    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_name = %s ORDER BY ordinal_position",
                (ANOMALIES_TABLE,),
            )
            actual_cols = [row["column_name"] for row in cur.fetchall()]
            if not actual_cols:
                print(f"ERROR: table '{ANOMALIES_TABLE}' not found.", file=sys.stderr)
                sys.exit(1)

            required, optional = resolve_columns(actual_cols)
            print("Required column mapping:")
            for k, v in required.items():
                print(f"  {k:<18} -> {v}")
            print("Optional context columns:")
            for k, v in optional.items():
                print(f"  {k:<18} -> {v if v else '(not present, skipped)'}")
            print()

            select_parts = [
                f'"{required["anomaly_id"]}"::text AS anomaly_id',
                f'"{required["service"]}" AS service',
                f'"{required["date"]}" AS date',
                f'"{required["severity"]}" AS severity',
                f'"{required["llm_remediation"]}" AS llm_remediation',
            ]
            for internal, col_name in optional.items():
                if col_name:
                    select_parts.append(f'"{col_name}" AS {internal}')

            query = (
                f'SELECT {", ".join(select_parts)} '
                f'FROM "{ANOMALIES_TABLE}" '
                f'WHERE "{required["llm_remediation"]}" IS NOT NULL'
            )
            cur.execute(query)
            rows = cur.fetchall()
        df = pd.DataFrame(rows)
    finally:
        conn.close()

    print(f"Pulled {len(df)} anomalies with LLM remediation from database")
    return df


def serialize_for_csv(value):
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return json.dumps(value)
    return value


def join_with_ground_truth(detected, gt_csv):
    gt = pd.read_csv(gt_csv)
    gt[COL_GT_DATE] = pd.to_datetime(gt[COL_GT_DATE])
    gt_agg = (
        gt.groupby([COL_GT_SERVICE, COL_GT_DATE], as_index=False)
        .agg({COL_GT_IS_ANOMALY: "max", COL_GT_ANOMALY_TYPE: "first"})
        .rename(columns={
            COL_GT_SERVICE: "service",
            COL_GT_DATE: "date",
            COL_GT_IS_ANOMALY: "is_true_anomaly",
            COL_GT_ANOMALY_TYPE: "true_anomaly_type",
        })
    )
    gt_agg["is_true_anomaly"] = gt_agg["is_true_anomaly"].astype(bool)

    detected = detected.copy()
    detected["date"] = pd.to_datetime(detected["date"])
    merged = detected.merge(gt_agg, on=["service", "date"], how="left")

    n_missing = merged["is_true_anomaly"].isna().sum()
    if n_missing:
        print(f"WARNING: {n_missing} detected anomalies had no ground-truth match")
        merged = merged.dropna(subset=["is_true_anomaly"]).copy()

    merged["is_true_anomaly"] = merged["is_true_anomaly"].astype(bool)
    merged["is_true_positive"] = merged["is_true_anomaly"]
    merged["true_anomaly_type"] = merged["true_anomaly_type"].fillna("(no anomaly)")
    return merged


def flatten_llm_text(value):
    """LLM remediation may come back as a list of strings if Groq returned
    a JSON list. Flatten to a single string for CSV cleanliness."""
    if value is None:
        return ""
    if isinstance(value, list):
        return " | ".join(str(item) for item in value if item)
    if isinstance(value, dict):
        return json.dumps(value)
    return str(value)


def stratified_sample(df, k_per_type=SAMPLES_PER_TYPE):
    samples = []
    for t, group in df.groupby("true_anomaly_type"):
        n = min(len(group), k_per_type)
        print(f"  {t}: sampled {n} of {len(group)}")
        samples.append(group.sample(n=n, random_state=RANDOM_SEED))
    return pd.concat(samples, ignore_index=True)


def build_sample_csv(df, output):
    optional_keys = list(OPTIONAL_COLUMNS.keys())
    rows = []
    for _, row in df.iterrows():
        out_row = {
            "anomaly_id": row["anomaly_id"],
            "service": row["service"],
            "date": row["date"].strftime("%Y-%m-%d") if pd.notna(row["date"]) else None,
            "severity": row.get("severity"),
        }
        for key in optional_keys:
            if key in row.index:
                if key in ("llm_explanation",):
                    out_row[key] = flatten_llm_text(row[key])
                else:
                    out_row[key] = serialize_for_csv(row[key])
        out_row.update({
            "is_true_positive": bool(row["is_true_positive"]),
            "true_anomaly_type": row["true_anomaly_type"],
            "llm_remediation": flatten_llm_text(row["llm_remediation"]),
            "accuracy": "",        # 1-5
            "specificity": "",     # 1-5
            "actionability": "",   # 1-5
            "notes": "",
        })
        rows.append(out_row)

    pd.DataFrame(rows).to_csv(output, index=False)
    print(f"Wrote: {output}  ({len(rows)} rows)")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db-url", default=os.environ.get("DATABASE_URL"))
    parser.add_argument("--ground-truth", required=True)
    parser.add_argument("--output", default="sample_llm.csv")
    args = parser.parse_args()

    if not args.db_url:
        print("ERROR: set DATABASE_URL or pass --db-url", file=sys.stderr)
        sys.exit(1)

    gt_path = Path(args.ground_truth)
    if not gt_path.exists():
        print(f"ERROR: not found: {gt_path}", file=sys.stderr)
        sys.exit(1)

    print("Connecting to database...")
    detected = fetch_anomalies(args.db_url)
    if len(detected) == 0:
        print("ERROR: no anomalies with LLM remediation found.", file=sys.stderr)
        sys.exit(1)

    print(f"Joining with ground truth from {gt_path}...")
    merged = join_with_ground_truth(detected, gt_path)
    print(f"After ground-truth join: {len(merged)} rows")
    tp = int(merged["is_true_positive"].sum())
    fp = int((~merged["is_true_positive"]).sum())
    print(f"TP: {tp}, FP: {fp}")
    print()
    print("Sampling per anomaly type:")
    sample = stratified_sample(merged)
    print()
    print(f"Total samples: {len(sample)}")
    build_sample_csv(sample, Path(args.output))
    print()
    print("Next: open sample_llm.csv, fill the three score columns (accuracy,")
    print("      specificity, actionability) per llm_rubric.md - each 1-5.")
    print("      Then run summarize_llm_scores.py.")


if __name__ == "__main__":
    main()
