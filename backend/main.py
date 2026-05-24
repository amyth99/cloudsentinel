import sys
import os
import uuid
from datetime import datetime

from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import text
from database import get_db, verify_connection

# Add project root to path so ml package is importable
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

app = FastAPI(title="CloudSentinel API", version="0.2.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    verify_connection()


# ── Health ──────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok", "version": "0.2.0"}


# ── Ingestion ───────────────────────────────────────────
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


# ── Detection ──────────────────────────────────────────
@app.post("/detect/run")
def run_detection(db: Session = Depends(get_db)):
    """
    Run the ensemble anomaly detector on synthetic billing data,
    then write detected anomalies to the anomalies table in Neon.
    """
    import pandas as pd
    from ml.ensemble import EnsembleDetector

    try:
        # Load synthetic data (the primary data source for the capstone)
        csv_path = os.path.join(os.path.dirname(__file__), "..", "data", "synthetic_billing.csv")
        df = pd.read_csv(csv_path)

        # Run ensemble
        ensemble = EnsembleDetector(score_threshold=0.20, skip_prophet=True)
        results = ensemble.run(df)

        # Filter to anomalies only
        anomalies = results[results["ensemble_anomaly"]].copy()

        if len(anomalies) == 0:
            return {"status": "success", "anomalies_detected": 0, "anomalies_written": 0}

        # Clear previous detection results
        db.execute(text("DELETE FROM anomalies"))

        # Build detector_flags and write each anomaly
        insert_sql = text("""
            INSERT INTO anomalies (
                id, billing_date, service_id, service_name, region,
                actual_cost, predicted_cost, deviation_pct, severity,
                detector_flags, confidence_score, status, detected_at
            ) VALUES (
                :id, :billing_date, :service_id, :service_name, :region,
                :actual_cost, :predicted_cost, :deviation_pct, :severity,
                :detector_flags, :confidence_score, :status, :detected_at
            )
        """)

        written = 0
        for _, row in anomalies.iterrows():
            # Build detector flags
            flags = {}
            if row.get("zscore_anomaly", False):
                flags["zscore"] = {"score": round(float(row.get("zscore_score", 0)), 4)}
            if row.get("prophet_anomaly", False):
                flags["prophet"] = {"score": round(float(row.get("prophet_score", 0)), 4)}
            if row.get("iforest_anomaly", False):
                flags["iforest"] = {"score": round(float(row.get("iforest_score", 0)), 4)}

            # Calculate deviation percentage
            predicted = float(row.get("rolling_mean_7d", 0)) or 0.01
            actual = float(row["actual_cost"])
            deviation_pct = round(((actual - predicted) / predicted) * 100, 2)

            # Determine severity based on ensemble score
            score = float(row.get("ensemble_score", 0))
            if score >= 0.5:
                severity = "CRITICAL"
            elif score >= 0.3:
                severity = "HIGH"
            elif score >= 0.2:
                severity = "MEDIUM"
            else:
                severity = "LOW"

            import json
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
                "confidence_score": round(score, 4),
                "status": "OPEN",
                "detected_at": datetime.utcnow(),
            })
            written += 1

        db.commit()

        return {
            "status": "success",
            "anomalies_detected": int(len(anomalies)),
            "anomalies_written": written,
            "severity_breakdown": {
                "critical": int((anomalies["ensemble_score"] >= 0.5).sum()),
                "high": int(((anomalies["ensemble_score"] >= 0.3) & (anomalies["ensemble_score"] < 0.5)).sum()),
                "medium": int(((anomalies["ensemble_score"] >= 0.2) & (anomalies["ensemble_score"] < 0.3)).sum()),
                "low": int((anomalies["ensemble_score"] < 0.2).sum()),
            },
        }

    except Exception as e:
        db.rollback()
        import traceback
        return {"status": "error", "detail": str(e), "traceback": traceback.format_exc()}


# ── Anomalies CRUD ─────────────────────────────────────
@app.get("/anomalies")
def list_anomalies(
    severity: str = None,
    status: str = None,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List detected anomalies with optional filters."""
    query = "SELECT * FROM anomalies WHERE 1=1"
    params = {}

    if severity:
        query += " AND severity = :severity"
        params["severity"] = severity
    if status:
        query += " AND status = :status"
        params["status"] = status

    query += " ORDER BY confidence_score DESC LIMIT :limit"
    params["limit"] = limit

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
            COUNT(*) FILTER (WHERE status = 'open') as open_count,
            COALESCE(SUM(actual_cost - predicted_cost) FILTER (WHERE status = 'open'), 0) as exposure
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