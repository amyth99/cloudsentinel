import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { fetchSHAP, fetchLLM, fetchAnomalies } from "../api";
import SeverityBadge from "../components/SeverityBadge";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell
} from "recharts";

export default function AnomalyDetail() {
  const { id } = useParams();
  const [shap, setShap]       = useState(null);
  const [llm, setLlm]         = useState(null);
  const [full, setFull]       = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError]     = useState(null);

  // The SHAP endpoint returns the full anomaly record too
  useEffect(() => {
    setLoading(true);
    Promise.all([
      fetchSHAP(id),
      fetchLLM(id),
      fetch(`${import.meta.env.VITE_API_URL || "http://localhost:8000"}/anomalies/${id}`)
        .then(r => r.json())
    ])
      .then(([s, l, full]) => { setShap(s); setLlm(l); setFull(full); })
      .catch(e => setError(e.message))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) return <div style={{ padding: "3rem", color: "#555", textAlign: "center" }}>Loading…</div>;
  if (error)   return <div style={{ padding: "2rem", color: "#fca5a5" }}>Error: {error}</div>;

  // shap response shape: { anomaly_id, service_name, region, billing_date, actual_cost, ... , top_features: [...] }
  const a = { ...(shap || {}), ...(full || {}) };
  const shapData = (a.top_features || []).map(f => ({
    name: (f.feature || "").replace(/_/g, " "),
    value: Math.abs(f.shap_value || 0),
    raw: f.shap_value || 0,
  }));

  return (
    <div style={{ padding: "2rem", maxWidth: "900px", margin: "0 auto", fontFamily: "Inter, sans-serif" }}>
      {/* Back link */}
      <Link to="/" style={{ color: "#6366f1", textDecoration: "none", fontSize: "0.85rem" }}>
        ← Back to Dashboard
      </Link>

      {/* Header */}
      <div style={{ marginTop: "1.25rem", marginBottom: "1.5rem", display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <h2 style={{ margin: 0, color: "#e2e8f0", fontSize: "1.3rem" }}>{a.service_name}</h2>
          <div style={{ color: "#666", fontSize: "0.82rem", marginTop: "4px" }}>
            {a.region} · {(a.billing_date || "").slice(0, 10)}
          </div>
        </div>
        <SeverityBadge severity={a.severity} />
      </div>

      {/* Metadata grid */}
      <div style={{
        background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem",
        display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "1rem", marginBottom: "1.5rem"
      }}>
        {[
          ["Actual Cost",    `$${(a.actual_cost || 0).toFixed(2)}`],
          ["Predicted Cost", `$${(a.predicted_cost || 0).toFixed(2)}`],
          ["Deviation",      `${(a.deviation_pct || 0).toFixed(1)}%`],
          ["Confidence",     `${((a.confidence_score || 0) * 100).toFixed(0)}%`],
          ["Status",         a.status || "—"],
          ["Anomaly ID",     (id || "").slice(0, 8) + "…"],
        ].map(([label, val]) => (
          <div key={label}>
            <div style={{ color: "#666", fontSize: "0.75rem", marginBottom: "4px" }}>{label}</div>
            <div style={{ color: "#e2e8f0", fontWeight: 600, fontSize: "1rem" }}>{val}</div>
          </div>
        ))}
      </div>

      {/* SHAP chart */}
      {shapData.length > 0 && (
        <div style={{ background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem", marginBottom: "1.5rem" }}>
          <div style={{ color: "#c7d2fe", fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.8rem" }}>
            SHAP Feature Attribution
          </div>
          <div style={{ color: "#555", fontSize: "0.72rem", marginBottom: "0.8rem" }}>
            Red = pushed cost anomaly score up · Green = pushed it down
          </div>
          <ResponsiveContainer width="100%" height={Math.max(160, shapData.length * 36)}>
            <BarChart data={shapData} layout="vertical" margin={{ left: 20, right: 20 }}>
              <XAxis type="number" tick={{ fill: "#666", fontSize: 10 }} />
              <YAxis dataKey="name" type="category" tick={{ fill: "#ccc", fontSize: 11 }} width={140} />
              <Tooltip
                contentStyle={{ background: "#13131f", border: "1px solid #333", color: "#e2e8f0", fontSize: "0.8rem" }}
                formatter={(v, _, props) => [`${props.payload.raw >= 0 ? "+" : ""}${props.payload.raw.toFixed(4)}`]}
              />
              <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                {shapData.map((d, i) => (
                  <Cell key={i} fill={d.raw >= 0 ? "#ef4444" : "#10b981"} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* LLM explanation */}
      <div style={{ background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem", marginBottom: "1.5rem" }}>
        <div style={{ color: "#a5b4fc", fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.75rem" }}>
          Why Flagged
        </div>
        <p style={{ color: "#cbd5e1", fontSize: "0.85rem", lineHeight: 1.7, margin: 0 }}>
          {llm?.llm_explanation || "No LLM explanation available for this anomaly."}
        </p>
      </div>

      <div style={{ background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem" }}>
        <div style={{ color: "#34d399", fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.75rem" }}>
          Recommended Actions
        </div>
        <p style={{ color: "#cbd5e1", fontSize: "0.85rem", lineHeight: 1.8, margin: 0, whiteSpace: "pre-line" }}>
          {llm?.llm_remediation || "No remediation available."}
        </p>
      </div>
    </div>
  );
}