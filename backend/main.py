from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from database import get_db, verify_connection

# Create the FastAPI application
app = FastAPI(title="CloudSentinel API", version="0.1.0")

# CORS = Cross-Origin Resource Sharing
# This allows your React app (running on port 5173) to call your 
# FastAPI (running on port 8000). Without this, the browser blocks it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# This runs once when the server starts
@app.on_event("startup")
def startup():
    verify_connection()

# Each @app.get / @app.post below defines one API endpoint

@app.get("/health")
def health():
    """Simple check to confirm API is running"""
    return {"status": "ok", "version": "0.1.0"}

@app.get("/anomalies")
def list_anomalies(db: Session = Depends(get_db)):
    """Returns list of anomalies — placeholder for now"""
    return {"anomalies": [], "total": 0}

@app.get("/anomalies/{anomaly_id}")
def get_anomaly(anomaly_id: str):
    """Returns single anomaly by ID — placeholder for now"""
    return {"id": anomaly_id, "status": "placeholder"}

@app.get("/metrics/summary")
def metrics_summary():
    """KPI numbers for dashboard cards — placeholder for now"""
    return {
        "total_anomalies": 0,
        "critical_count": 0,
        "projected_30d_exposure": 0.0,
        "resolved_pct": 0.0
    }

from backend.ingestion.azure_collector import fetch_recent_costs
from backend.ingestion.db_writer import upsert_billing_records

@app.post("/ingest/run")
async def run_ingestion():
    try:
        records = fetch_recent_costs(lookback_days=2)
        upsert_billing_records(records)
        return {"status": "success", "records_processed": len(records)}
    except Exception as e:
        return {"status": "error", "detail": str(e)}