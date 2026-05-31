import sys
import os
import uuid
import json
from datetime import datetime

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from database import get_db, verify_connection

# Add project root to path so ml package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

app = FastAPI(title="CloudSentinel API", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://cloudsentinel-eight.vercel.app/",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    verify_connection()


# ── Health ──────────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok", "version": "0.3.0"}


# ── Ingestion ───────────────────────────────────────────────
from ingestion.azure_collector import fetch_recent_costs
from ingestion.db_writer import upsert_billing_records


@app.post("/ingest/run")
async def run_ingestion():
    try:
        records = fetch_recent_costs(lookback_days=2)
        upsert_billing_records(records)
        return {"status": "success", "records_processed": len(records)}
    except Exception as e:
        return {"status": "error", "detail": str(e)}


# ── Detection ──────────────────────────────────────────────
@app.post("/detect/run")
def run_detection(llm_limit: int = 20, db: Session = Depends(get_db)):
    """
    Run the ensemble anomaly detector on synthetic billing data,
    compute SHAP explanations, and write results to the anomalies table.
    """
    import pandas as pd
    from ml.ensemble import EnsembleDetector
    from ml.explainer import compute_shap_for_anomalies, format_shap_summary
    from ml.llm_explainer import generate_llm_explanation

    try:
        # Load synthetic data
        csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic_billing.csv")
        df = pd.read_csv(csv_path)

        # Run ensemble (tiered strategy: IQR | (Z-score AND IF))
        ensemble = EnsembleDetector(skip_prophet=True)
        results = ensemble.run(df)

        # Filter to anomalies only
        anomalies = results[results["ensemble_anomaly"]].copy()

        if len(anomalies) == 0:
            return {"status": "success", "anomalies_detected": 0, "anomalies_written": 0}

        # Compute SHAP explanations using the fitted IF models
        print("[7] Computing SHAP explanations...")
        anomaly_mask = results["ensemble_anomaly"]
        shap_result = compute_shap_for_anomalies(
            ensemble.iforest, results, anomaly_mask
        )

        # Clear previous detection results
        db.execute(text("DELETE FROM anomalies"))

        insert_sql = text("""
            INSERT INTO anomalies (
                id, billing_date, service_id, service_name, region,
                actual_cost, predicted_cost, deviation_pct, severity,
                detector_flags, confidence_score, shap_features,
                llm_explanation, llm_remediation,
                status, detected_at
            ) VALUES (
                :id, :billing_date, :service_id, :service_name, :region,
                :actual_cost, :predicted_cost, :deviation_pct, :severity,
                :detector_flags, :confidence_score, :shap_features,
                :llm_explanation, :llm_remediation,
                :status, :detected_at
            )
        """)

        written = 0
        for _, row in anomalies.iterrows():
            row_idx = row.name  # original DataFrame index

            # Build detector flags (all 3 detectors)
            flags = {}
            if row.get("zscore_anomaly", False):
                flags["zscore"] = {"score": round(float(row.get("zscore_score", 0)), 4)}
            if row.get("iforest_anomaly", False):
                flags["iforest"] = {"score": round(float(row.get("iforest_score", 0)), 4)}
            if row.get("iqr_anomaly", False):
                flags["iqr"] = {"score": round(float(row.get("iqr_score", 0)), 4)}

            # Deviation percentage
            predicted = float(row.get("rolling_mean_7d", 0)) or 0.01
            actual = float(row["actual_cost"])
            deviation_pct = round(((actual - predicted) / predicted) * 100, 2)

            # Severity from ensemble tiers (critical/high/medium)
            severity = str(row.get("ensemble_severity", "MEDIUM")).upper()

            # SHAP: get summary string for this row
            shap_summary = ""
            top5 = shap_result.at[row_idx, "shap_top5"] if row_idx in shap_result.index else None
            if top5:
                shap_summary = format_shap_summary(top5)

            # SHAP: store full JSON
            shap_json = shap_result.at[row_idx, "shap_json"] if row_idx in shap_result.index else ""

            # Store the SHAP summary + full JSON together
            shap_features_payload = json.dumps({
                "summary": shap_summary,
                "top_features": top5 if top5 else [],
                "full_shap": json.loads(shap_json) if shap_json else {},
            })

            # Call LLM for first llm_limit anomalies only
            if written < llm_limit:
                anomaly_data = {
                    "service_name": row.get("service_name", ""),
                    "region": row["region"],
                    "billing_date": str(row["billing_date"])[:10],
                    "actual_cost": actual,
                    "severity": severity,
                    "anomaly_score": float(row.get("ensemble_score", 0)),
                    "anomaly_type": ",".join(flags.keys()),
                    "shap_values": shap_json if shap_json else None,
                }
                llm_result = generate_llm_explanation(anomaly_data)
                # Ensure both fields are plain strings, not lists/dicts
                if isinstance(llm_result["llm_remediation"], list):
                    llm_result["llm_remediation"] = "\n".join(
                        f"{i+1}. {step}" for i, step in enumerate(llm_result["llm_remediation"])
                    )
                if isinstance(llm_result["llm_explanation"], list):
                    llm_result["llm_explanation"] = " ".join(llm_result["llm_explanation"])
            else:
                llm_result = {"llm_explanation": None, "llm_remediation": None}

            db.execute(insert_sql, {
                "id": str(uuid.uuid4()),
                "billing_date": str(row["billing_date"])[:10],
                "service_id": row["service_id"],
                "service_name": row.get("service_name", ""),
                "region": row["region"],
                "actual_cost": round(actual, 4),
                "predicted_cost": round(predicted, 4),
                "deviation_pct": deviation_pct,
                "severity": severity,
                "detector_flags": json.dumps(flags),
                "confidence_score": round(float(row.get("ensemble_score", 0)), 4),
                "shap_features": shap_features_payload,
                "llm_explanation": llm_result["llm_explanation"],
                "llm_remediation": llm_result["llm_remediation"],
                "status": "OPEN",
                "detected_at": datetime.utcnow(),
            })
            written += 1

        db.commit()

        # Count severity tiers
        sev_col = anomalies["ensemble_severity"].str.upper()
        return {
            "status": "success",
            "anomalies_detected": int(len(anomalies)),
            "anomalies_written": written,
            "shap_computed": int((shap_result["shap_json"] != "").sum()),
            "severity_breakdown": {
                "critical": int((sev_col == "CRITICAL").sum()),
                "high": int((sev_col == "HIGH").sum()),
                "medium": int((sev_col == "MEDIUM").sum()),
            },
        }

    except Exception as e:
        db.rollback()
        import traceback
        return {"status": "error", "detail": str(e), "traceback": traceback.format_exc()}


# ── Explain ────────────────────────────────────────────────
@app.get("/anomalies/{anomaly_id}/explain")
def explain_anomaly(anomaly_id: str, db: Session = Depends(get_db)):
    """Return SHAP-based feature attribution for a single anomaly."""
    row = db.execute(
        text("SELECT id, service_name, billing_date, actual_cost, severity, shap_features FROM anomalies WHERE id = :id"),
        {"id": anomaly_id},
    ).mappings().first()

    if not row:
        return {"error": "Anomaly not found"}

    shap_raw = row.get("shap_features")
    if not shap_raw:
        return {
            "anomaly_id": anomaly_id,
            "shap_available": False,
            "message": "SHAP values not yet computed. Run /detect/run first.",
        }

    shap_data = shap_raw if isinstance(shap_raw, dict) else json.loads(shap_raw)
    return {
        "anomaly_id": anomaly_id,
        "service_name": row["service_name"],
        "billing_date": str(row["billing_date"]),
        "actual_cost": float(row["actual_cost"]),
        "severity": row["severity"],
        "shap_available": True,
        "summary": shap_data.get("summary", ""),
        "top_features": shap_data.get("top_features", []),
        "all_features": shap_data.get("full_shap", {}),
    }
# ── LLM Explanation ────────────────────────────────────────
@app.get("/anomalies/{anomaly_id}/llm")
def get_llm_explanation(anomaly_id: str, db: Session = Depends(get_db)):
    """Return LLM-generated explanation and remediation for a single anomaly."""
    row = db.execute(
        text("SELECT id, service_name, billing_date, severity, llm_explanation, llm_remediation FROM anomalies WHERE id = :id"),
        {"id": anomaly_id},
    ).mappings().first()

    if not row:
        return {"error": "Anomaly not found"}

    return {
        "anomaly_id": anomaly_id,
        "service_name": row["service_name"],
        "billing_date": str(row["billing_date"]),
        "severity": row["severity"],
        "llm_explanation": row["llm_explanation"],
        "llm_remediation": row["llm_remediation"],
        "llm_available": bool(row["llm_explanation"]),
    }

# ── Anomalies CRUD ─────────────────────────────────────────
@app.get("/anomalies")
def list_anomalies(
    severity: str = None,
    status: str = None,
    limit: int = 500,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    """List detected anomalies with optional filters."""
    query = "SELECT * FROM anomalies WHERE 1=1"
    params = {}

    if severity:
        query += " AND UPPER(severity) = UPPER(:severity)"
        params["severity"] = severity
    if status:
        query += " AND status = :status"
        params["status"] = status

    query += " ORDER BY detected_at DESC LIMIT :limit OFFSET :offset"
    params["limit"] = limit
    params["offset"] = offset

    rows = db.execute(text(query), params).mappings().all()
    return {"anomalies": [dict(r) for r in rows], "total": len(rows)}


@app.get("/anomalies/{anomaly_id}")
def get_anomaly(anomaly_id: str, db: Session = Depends(get_db)):
    """Get a single anomaly by ID."""
    row = db.execute(
        text("SELECT * FROM anomalies WHERE id = :id"),
        {"id": anomaly_id},
    ).mappings().first()

    if not row:
        return {"error": "not found"}
    return dict(row)


@app.get("/metrics/summary")
def metrics_summary(db: Session = Depends(get_db)):
    """KPI numbers for dashboard cards."""
    result = db.execute(text("""
        SELECT
            COUNT(*) as total,
            COUNT(*) FILTER (WHERE severity = 'CRITICAL') as critical,
            COUNT(*) FILTER (WHERE status = 'OPEN') as open_count,
            COALESCE(SUM(actual_cost - predicted_cost) FILTER (WHERE status = 'OPEN'), 0) as exposure
        FROM anomalies
    """)).mappings().first()

    total = int(result["total"]) if result["total"] else 0
    resolved = total - int(result["open_count"]) if result["open_count"] else 0

    return {
        "total_anomalies": total,
        "critical_count": int(result["critical"]) if result["critical"] else 0,
        "projected_30d_exposure": round(float(result["exposure"]) * 30, 2) if result["exposure"] else 0.0,
        "resolved_pct": round(resolved / total * 100, 1) if total > 0 else 0.0,
    }