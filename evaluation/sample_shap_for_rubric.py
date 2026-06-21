r"""
sample_shap_for_rubric.py - Week 7, Phase 4a

Pulls anomalies with SHAP attribution from the production database
(Neon), joins them with synthetic ground truth, and writes a
stratified sample (6 per anomaly type) into sample_shap.csv for
manual rubric scoring (Phase 4b).

Usage (PowerShell):
    $env:DATABASE_URL = "postgresql://USER:PASS@HOST/DBNAME?sslmode=require"
    python sample_shap_for_rubric.py --ground-truth ../data/synthetic_billing.csv --output sample_shap.csv

Requirements:
    pip install psycopg2-binary pandas

Handles the production shap_features structure:
    {
      "summary": "...",
      "full_shap": {"feature_a": 0.3, ...},
      "top_features": [{"feature": "x", "shap_value": -0.9, "direction": "down"}, ...]
    }
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import pandas as pd

COLUMN_CANDIDATES = {
    "anomaly_id": ["anomaly_id", "id", "uuid"],
    "service":    ["service_name", "service", "svc_name"],
    "date":       ["anomaly_date", "detection_date", "billing_date", "date", "occurred_at"],
    "severity":   ["severity", "severity_tier", "tier"],
    "shap":       ["shap_features", "shap_values", "shap_explanation", "shap", "feature_importance"],
}

OPTIONAL_COLUMNS = {
    "actual_cost":    ["actual_cost", "cost", "observed_cost"],
    "predicted_cost": ["predicted_cost", "expected_cost", "baseline_cost"],
    "deviation_pct":  ["deviation_pct", "deviation_percent", "delta_pct"],
    "detector_flags": ["detector_flags", "detectors", "triggered_by"],
    "confidence":     ["confidence_score", "confidence", "score"],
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

            print(f"Anomalies table columns: {actual_cols}")
            required, optional = resolve_columns(actual_cols)
            print("Required column mapping:")
            for k, v in required.items():
                print(f"  {k:<14} -> {v}")
            print("Optional context columns:")
            for k, v in optional.items():
                print(f"  {k:<14} -> {v if v else '(not present, skipped)'}")
            print()

            select_parts = [
                f'"{required["anomaly_id"]}"::text AS anomaly_id',
                f'"{required["service"]}" AS service',
                f'"{required["date"]}" AS date',
                f'"{required["severity"]}" AS severity',
                f'"{required["shap"]}" AS shap_values',
            ]
            for internal, col_name in optional.items():
                if col_name:
                    select_parts.append(f'"{col_name}" AS {internal}')

            query = (
                f'SELECT {", ".join(select_parts)} '
                f'FROM "{ANOMALIES_TABLE}" '
                f'WHERE "{required["shap"]}" IS NOT NULL'
            )
            cur.execute(query)
            rows = cur.fetchall()
        df = pd.DataFrame(rows)
    finally:
        conn.close()

    print(f"Pulled {len(df)} anomalies with SHAP from database")
    return df


def diagnose_shap_structure(sample_value):
    print()
    print("DIAGNOSTIC - first SHAP entry structure:")
    print(f"  type: {type(sample_value).__name__}")
    if isinstance(sample_value, dict):
        print(f"  keys ({len(sample_value)}): {list(sample_value.keys())[:15]}")
        for k, v in list(sample_value.items())[:6]:
            preview = repr(v)
            if len(preview) > 90:
                preview = preview[:87] + "..."
            print(f"    {k!r:<25} -> {type(v).__name__:<8} {preview}")
    elif isinstance(sample_value, str):
        print(f"  first 200 chars: {sample_value[:200]}")
    elif isinstance(sample_value, list):
        print(f"  length: {len(sample_value)}")
        if sample_value:
            print(f"  first item: {sample_value[0]}")
    print()


def _parse_feature_dict(d, k):
    """Parse {feature_name: numeric_shap_value} dict."""
    numeric = []
    for key, val in d.items():
        try:
            numeric.append((key, float(val)))
        except (ValueError, TypeError):
            continue
    if not numeric:
        return None
    items = sorted(numeric, key=lambda kv: abs(kv[1]), reverse=True)[:k]
    while len(items) < k:
        items.append((None, None))
    return items


def _parse_feature_list(lst, k):
    """Parse [{feature: name, shap_value/value: num, ...}, ...] list."""
    numeric = []
    for item in lst:
        if not isinstance(item, dict):
            continue
        feature = item.get("feature") or item.get("name") or item.get("key")
        # Try multiple value-key names in order of specificity
        value = None
        for vk in ("shap_value", "value", "attribution", "importance"):
            if vk in item:
                value = item[vk]
                break
        if feature is None or value is None:
            continue
        try:
            numeric.append((feature, float(value)))
        except (ValueError, TypeError):
            continue
    if not numeric:
        return None
    items = sorted(numeric, key=lambda kv: abs(kv[1]), reverse=True)[:k]
    while len(items) < k:
        items.append((None, None))
    return items


def parse_shap_top_features(shap_value, k=3):
    """Tolerant SHAP parser supporting:
       - production format: {summary, full_shap, top_features}
       - dict {feature: value}
       - list-of-dicts [{feature, value/shap_value}]
       - JSON string variants of all of the above
    """
    if shap_value is None:
        return [(None, None)] * k

    if isinstance(shap_value, str):
        try:
            d = json.loads(shap_value)
        except json.JSONDecodeError:
            return [(None, None)] * k
    else:
        d = shap_value

    # If it's already a flat list of feature-dicts
    if isinstance(d, list):
        parsed = _parse_feature_list(d, k)
        return parsed if parsed is not None else [(None, None)] * k

    if not isinstance(d, dict) or not d:
        return [(None, None)] * k

    # Preferred: pre-sorted top_features list (production format)
    if "top_features" in d and isinstance(d["top_features"], list):
        parsed = _parse_feature_list(d["top_features"], k)
        if parsed is not None:
            return parsed

    # Next: full_shap dict (production fallback)
    if "full_shap" in d and isinstance(d["full_shap"], dict):
        parsed = _parse_feature_dict(d["full_shap"], k)
        if parsed is not None:
            return parsed

    # Legacy / alternate nested keys
    for nested_key in ("features", "shap_values", "values", "attributions", "feature_importances"):
        nested = d.get(nested_key)
        if isinstance(nested, dict):
            parsed = _parse_feature_dict(nested, k)
            if parsed is not None:
                return parsed
        elif isinstance(nested, list):
            parsed = _parse_feature_list(nested, k)
            if parsed is not None:
                return parsed

    # Last resort: treat the whole dict as {feature: value}
    parsed = _parse_feature_dict(d, k)
    return parsed if parsed is not None else [(None, None)] * k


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


def stratified_sample(df, k_per_type=SAMPLES_PER_TYPE):
    samples = []
    for t, group in df.groupby("true_anomaly_type"):
        n = min(len(group), k_per_type)
        print(f"  {t}: sampled {n} of {len(group)}")
        samples.append(group.sample(n=n, random_state=RANDOM_SEED))
    return pd.concat(samples, ignore_index=True)


def build_sample_csv(df, output):
    if len(df) > 0:
        diagnose_shap_structure(df.iloc[0]["shap_values"])

    optional_keys = list(OPTIONAL_COLUMNS.keys())
    rows = []
    parse_failures = 0
    for _, row in df.iterrows():
        top_feats = parse_shap_top_features(row["shap_values"], k=3)
        if all(f[0] is None for f in top_feats):
            parse_failures += 1
        out_row = {
            "anomaly_id": row["anomaly_id"],
            "service": row["service"],
            "date": row["date"].strftime("%Y-%m-%d") if pd.notna(row["date"]) else None,
            "severity": row.get("severity"),
        }
        for key in optional_keys:
            if key in row.index:
                out_row[key] = serialize_for_csv(row[key])
        out_row.update({
            "is_true_positive": bool(row["is_true_positive"]),
            "true_anomaly_type": row["true_anomaly_type"],
            "top_feature_1": top_feats[0][0],
            "top_value_1": top_feats[0][1],
            "top_feature_2": top_feats[1][0],
            "top_value_2": top_feats[1][1],
            "top_feature_3": top_feats[2][0],
            "top_value_3": top_feats[2][1],
            "rubric_score": "",
            "notes": "",
        })
        rows.append(out_row)

    pd.DataFrame(rows).to_csv(output, index=False)
    print(f"Wrote: {output}  ({len(rows)} rows)")
    if parse_failures:
        print(f"WARNING: {parse_failures} of {len(rows)} rows had no parseable SHAP features.")
    else:
        print("All rows have parseable SHAP features. Ready for manual scoring.")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db-url", default=os.environ.get("DATABASE_URL"))
    parser.add_argument("--ground-truth", required=True)
    parser.add_argument("--output", default="sample_shap.csv")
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
    print("Next: fill rubric_score column in sample_shap.csv per shap_rubric.md,")
    print("      then run summarize_shap_scores.py")


if __name__ == "__main__":
    main()
