import { useEffect, useState } from "react";
import { fetchAnomalies } from "../api";
import SummaryCards from "../components/SummaryCards";
import CostChart from "../components/CostChart";
import AnomalyTable from "../components/AnomalyTable";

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
    <div style={{ padding: "4rem", textAlign: "center", color: "#555" }}>
      Loading anomalies from Render… (may take 20–30s on first load if backend is cold)
    </div>
  );

  if (error) return (
    <div style={{ padding: "2rem" }}>
      <div style={{ background: "#450a0a", color: "#fca5a5", borderRadius: "8px", padding: "1rem", fontSize: "0.9rem" }}>
        ⚠ Backend error: {error}
      </div>
    </div>
  );

  return (
    <div style={{ padding: "2rem", maxWidth: "1400px", margin: "0 auto" }}>
      <SummaryCards anomalies={anomalies} />
      <CostChart anomalies={anomalies} />
      <AnomalyTable anomalies={anomalies} />
    </div>
  );
}