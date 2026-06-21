r"""
backfill_llm.py - One-time backfill for anomalies missing LLM output

Pulls all rows from the anomalies table where llm_remediation IS NULL,
calls Groq (llama-3.1-8b-instant) for each, and UPDATEs the row with
explanation + remediation. Idempotent: won't touch rows that already
have llm_remediation populated.

Requirements:
    pip install psycopg2-binary groq

Usage (PowerShell):
    $env:DATABASE_URL = "postgresql://...?sslmode=require"
    $env:GROQ_API_KEY = "gsk_..."
    python backfill_llm.py --limit 250
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time

PROMPT_TEMPLATE = """You are a cloud FinOps expert reviewing a cost anomaly detected in Azure billing data.

Anomaly:
- Service: {service}
- Date: {date}
- Actual cost: ${actual_cost:.2f}
- Predicted/baseline cost: ${predicted_cost:.2f}
- Deviation: {deviation_pct:.1f}%
- Severity: {severity}
- Detectors that fired: {detector_flags}

Respond with valid JSON only - no preamble, no markdown fences. The JSON
must have EXACTLY these two top-level keys, and BOTH values must be plain
strings (not objects, not arrays, not nested JSON):

{{
  "explanation": "one sentence stating why this looks anomalous",
  "remediation": "a single string of 2-3 sentences describing concrete actions. Name the service, the scope (region or resource group), and a time window where relevant. Write it as flowing prose, NOT as a list or array."
}}

Do not nest objects inside "remediation". It must be one plain string.

JSON:"""


def build_prompt(row):
    return PROMPT_TEMPLATE.format(
        service=row["service_name"],
        date=row["billing_date"],
        actual_cost=float(row["actual_cost"] or 0),
        predicted_cost=float(row["predicted_cost"] or 0),
        deviation_pct=float(row["deviation_pct"] or 0),
        severity=row["severity"],
        detector_flags=json.dumps(row["detector_flags"]) if row["detector_flags"] else "{}",
    )


def flatten_to_text(value) -> str:
    """Coerce any value (str, dict, list) into a single readable string.
    Handles the case where the model ignores the flat-string instruction
    and returns a nested structure like {"actions": [...]}."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        parts = [flatten_to_text(item) for item in value]
        return " ".join(p for p in parts if p)
    if isinstance(value, dict):
        # Common shapes: {"actions": [...]}, {"action": "...", "service": "...", ...}
        if "actions" in value and isinstance(value["actions"], list):
            return flatten_to_text(value["actions"])
        if "action" in value:
            # Single action dict - stitch service/scope/time_window/action into a sentence
            bits = []
            if value.get("service"):
                bits.append(f"[{value['service']}]")
            if value.get("scope"):
                bits.append(f"({value['scope']})")
            if value.get("time_window"):
                bits.append(f"<{value['time_window']}>")
            bits.append(str(value.get("action", "")))
            return " ".join(b for b in bits if b)
        # Fallback: just join all values
        return " ".join(flatten_to_text(v) for v in value.values())
    return str(value)


def call_groq(client, prompt: str) -> tuple[str, str]:
    resp = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=500,
        temperature=0.2,
    )
    text = resp.choices[0].message.content.strip()

    if text.startswith("```"):
        text = text.split("```")[1] if "```" in text[3:] else text[3:]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    if text.endswith("```"):
        text = text[:-3].strip()

    try:
        parsed = json.loads(text)
        explanation = flatten_to_text(parsed.get("explanation", ""))
        remediation = flatten_to_text(parsed.get("remediation", ""))
        if not remediation:
            remediation = text
        return explanation, remediation
    except json.JSONDecodeError:
        return "", text


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=250)
    parser.add_argument("--throttle", type=float, default=1.0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    db_url = os.environ.get("DATABASE_URL")
    if not db_url:
        print("ERROR: DATABASE_URL not set", file=sys.stderr)
        sys.exit(1)

    groq_key = os.environ.get("GROQ_API_KEY")
    if not groq_key:
        print("ERROR: GROQ_API_KEY not set", file=sys.stderr)
        sys.exit(1)

    try:
        import psycopg2
        import psycopg2.extras
    except ImportError:
        print("ERROR: pip install psycopg2-binary", file=sys.stderr)
        sys.exit(1)

    try:
        from groq import Groq
    except ImportError:
        print("ERROR: pip install groq", file=sys.stderr)
        sys.exit(1)

    conn = psycopg2.connect(db_url)
    client = Groq(api_key=groq_key)

    try:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT id, service_name, billing_date, severity,
                       actual_cost, predicted_cost, deviation_pct, detector_flags
                FROM anomalies
                WHERE llm_remediation IS NULL
                ORDER BY severity DESC, deviation_pct DESC
                LIMIT %s
            """, (args.limit,))
            rows = cur.fetchall()

            # Also report the total count for visibility on the 134-vs-229 question
            cur.execute("SELECT COUNT(*) AS n FROM anomalies")
            total = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM anomalies WHERE llm_remediation IS NOT NULL")
            already_done = cur.fetchone()["n"]
            cur.execute("SELECT COUNT(*) AS n FROM anomalies WHERE llm_remediation IS NULL")
            still_null = cur.fetchone()["n"]

        print(f"Table totals: {total} anomalies total, {already_done} already have LLM output, "
              f"{still_null} still NULL")

        if not rows:
            print("No rows need backfilling. Done.")
            return

        print(f"Backfilling {len(rows)} rows this run (limit={args.limit}, "
              f"throttle={args.throttle}s/req)")

        if args.dry_run:
            row = rows[0]
            prompt = build_prompt(row)
            print("=" * 60)
            print("DRY RUN - prompt for first row:")
            print("=" * 60)
            print(prompt)
            print("=" * 60)
            print("Calling Groq...")
            exp, rem = call_groq(client, prompt)
            print(f"explanation: {exp}")
            print(f"remediation: {rem}")
            return

        success = 0
        failed = 0
        start = time.time()
        for i, row in enumerate(rows, 1):
            try:
                prompt = build_prompt(row)
                exp, rem = call_groq(client, prompt)
                with conn.cursor() as cur:
                    cur.execute("""
                        UPDATE anomalies
                        SET llm_explanation = %s,
                            llm_remediation = %s
                        WHERE id = %s
                    """, (exp, rem, row["id"]))
                conn.commit()
                success += 1
                elapsed = time.time() - start
                rate = i / elapsed if elapsed > 0 else 0
                eta = (len(rows) - i) / rate if rate > 0 else 0
                print(f"  [{i:>3}/{len(rows)}] {row['service_name'][:20]:<20} "
                      f"{row['billing_date']}  ok  (eta {eta:.0f}s)")
            except Exception as e:
                failed += 1
                print(f"  [{i:>3}/{len(rows)}] FAILED: {e}")
                conn.rollback()

            time.sleep(args.throttle)

        print()
        print(f"Done. Success: {success}, Failed: {failed}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
