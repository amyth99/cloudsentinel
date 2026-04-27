import { useEffect, useState } from "react";
import axios from "axios";
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from "recharts";

// Read the API URL from .env file
const API = import.meta.env.VITE_API_URL || "http://localhost:8000";

// Fake data so the chart renders even before real data exists
const FAKE_DATA = Array.from({ length: 14 }, (_, i) => ({
  date: `Apr ${i + 1}`,
  actual: Math.round(80 + Math.random() * 60),
  predicted: Math.round(85 + Math.random() * 15),
}));

export default function Dashboard() {
  const [health, setHealth] = useState(null);
  const [summary, setSummary] = useState(null);

  useEffect(() => {
    // Call /health endpoint when page loads
    axios.get(`${API}/health`)
      .then(r => setHealth(r.data))
      .catch(() => setHealth({ status: "unreachable ❌" }));

    // Call /metrics/summary endpoint
    axios.get(`${API}/metrics/summary`)
      .then(r => setSummary(r.data))
      .catch(() => {});
  }, []);

  return (
    <div style={{ padding: "2rem", fontFamily: "sans-serif", maxWidth: "1100px", margin: "0 auto" }}>
      
      {/* API Status */}
      <p style={{ color: "#6b7280", marginBottom: "1.5rem" }}>
        API: <strong>{health?.status ?? "connecting..."}</strong>
      </p>

      {/* KPI Cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "1rem", marginBottom: "2rem" }}>
        {[
          { label: "Total Anomalies", value: summary?.total_anomalies ?? 0 },
          { label: "Critical", value: summary?.critical_count ?? 0 },
          { label: "30d Exposure ($)", value: summary?.projected_30d_exposure ?? 0 },
          { label: "Resolved %", value: summary?.resolved_pct ?? "0%" },
        ].map(card => (
          <div key={card.label} style={{
            background: "#f9fafb", border: "1px solid #e5e7eb",
            borderRadius: "8px", padding: "1rem"
          }}>
            <p style={{ margin: 0, color: "#6b7280", fontSize: "0.85rem" }}>{card.label}</p>
            <p style={{ margin: "0.25rem 0 0", fontSize: "1.5rem", fontWeight: "bold" }}>{card.value}</p>
          </div>
        ))}
      </div>

      {/* Cost Timeline Chart */}
      <div style={{ background: "#f9fafb", border: "1px solid #e5e7eb", borderRadius: "8px", padding: "1.5rem" }}>
        <h2 style={{ marginTop: 0 }}>Cost Timeline (Placeholder Data)</h2>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={FAKE_DATA}>
            <XAxis dataKey="date" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="actual" stroke="#2563eb" dot={false} name="Actual Cost ($)" />
            <Line type="monotone" dataKey="predicted" stroke="#9ca3af" strokeDasharray="5 5" dot={false} name="Predicted ($)" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}