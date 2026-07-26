import { useEffect, useState } from "react";
import { fetchAnomalies } from "../api";
import SummaryCards from "../components/SummaryCards";
import CostChart from "../components/CostChart";
import AnomalyTable from "../components/AnomalyTable";

// Shared visual language for the whole app (fade-in + hover lift + row hover).
// Kept here so the three dashboard components can use the same classes.
function AppStyles() {
  return (
    <style>{`
      @keyframes cs-fade { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
      @keyframes cs-spin { to { transform: rotate(360deg); } }
      .cs-card { animation: cs-fade 0.4s ease both; transition: border-color 0.15s ease, transform 0.15s ease, box-shadow 0.15s ease; }
      .cs-card:hover { transform: translateY(-2px); box-shadow: 0 6px 18px rgba(0,0,0,0.35); }
      .cs-row { transition: background 0.15s ease; }
      .cs-row:hover { background: #22223a; }
    `}</style>
  );
}

export default function Dashboard() {
  const [anomalies, setAnomalies] = useState([]);
  const [loading, setLoading]     = useState(true);
  const [error, setError]         = useState(null);

  useEffect(() => {
    fetchAnomalies({ limit: 500 })
      .then(setAnomalies)
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return (
    <div style={{ padding: "5rem 2rem", textAlign: "center" }}>
      <AppStyles />
      <div style={{
        width: "34px", height: "34px", margin: "0 auto 1.1rem",
        border: "3px solid #23233a", borderTopColor: "#6366f1",
        borderRadius: "50%", animation: "cs-spin 0.8s linear infinite"
      }} />
      <div style={{ color: "#64748b", fontSize: "0.85rem" }}>
        Loading anomalies from Render… first load can take 20–30s if the backend is cold.
      </div>
    </div>
  );

  if (error) return (
    <div style={{ padding: "2rem", maxWidth: "1400px", margin: "0 auto" }}>
      <div className="cs-card" style={{
        background: "#1e1216", color: "#fca5a5", border: "1px solid #7f1d1d",
        borderRadius: "10px", padding: "1.1rem 1.25rem", fontSize: "0.88rem"
      }}>
        <strong style={{ color: "#f87171" }}>Backend error.</strong> {error}
        <div style={{ color: "#9a6a6a", fontSize: "0.78rem", marginTop: "0.4rem" }}>
          If this is the first request in a while, the Render service may still be waking — retry in ~30s.
        </div>
      </div>
    </div>
  );

  return (
    <div style={{ padding: "2rem", maxWidth: "1400px", margin: "0 auto" }}>
      <AppStyles />
      <div style={{ marginBottom: "1.5rem" }}>
        <h2 style={{ color: "#e2e8f0", margin: 0, fontSize: "1.5rem" }}>Cost anomaly overview</h2>
        <p style={{ color: "#64748b", fontSize: "0.85rem", margin: "0.25rem 0 0" }}>
          {anomalies.length} detections across 10 Azure services and 3 regions.
        </p>
      </div>
      <SummaryCards anomalies={anomalies} />
      <CostChart anomalies={anomalies} />
      <AnomalyTable anomalies={anomalies} />
    </div>
  );
}
