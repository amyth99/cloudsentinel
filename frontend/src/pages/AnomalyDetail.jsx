import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { fetchSHAP, fetchLLM } from "../api";
import SeverityBadge from "../components/SeverityBadge";
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell
} from "recharts";

function Styles() {
  return (
    <style>{`
      @keyframes cs-fade { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
      @keyframes cs-spin { to { transform: rotate(360deg); } }
      .cs-card { animation: cs-fade 0.4s ease both; transition: transform 0.15s ease, box-shadow 0.15s ease; }
      .cs-card:hover { transform: translateY(-2px); box-shadow: 0 6px 18px rgba(0,0,0,0.35); }
      .cs-back { color: #6366f1; text-decoration: none; font-size: 0.85rem; transition: color 0.15s ease; }
      .cs-back:hover { color: #a5b4fc; }
    `}</style>
  );
}

const cardBase = {
  background: "#1e1e2e", borderRadius: "10px", border: "1px solid #23233a", padding: "1.25rem",
};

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

  if (loading) return (
    <div style={{ padding: "5rem 2rem", textAlign: "center" }}>
      <Styles />
      <div style={{
        width: "30px", height: "30px", margin: "0 auto 1rem",
        border: "3px solid #23233a", borderTopColor: "#6366f1",
        borderRadius: "50%", animation: "cs-spin 0.8s linear infinite"
      }} />
      <div style={{ color: "#64748b", fontSize: "0.85rem" }}>Loading anomaly detail…</div>
    </div>
  );

  if (error) return (
    <div style={{ padding: "2rem", maxWidth: "900px", margin: "0 auto" }}>
      <Styles />
      <Link to="/" className="cs-back">← Back to dashboard</Link>
      <div className="cs-card" style={{ ...cardBase, marginTop: "1.25rem", color: "#fca5a5", border: "1px solid #7f1d1d", background: "#1e1216" }}>
        <strong style={{ color: "#f87171" }}>Error.</strong> {error}
      </div>
    </div>
  );

  // shap response shape: { anomaly_id, service_name, region, billing_date, actual_cost, ..., top_features: [...] }
  const a = { ...(shap || {}), ...(full || {}) };
  const shapData = (a.top_features || []).map(f => ({
    name: (f.feature || "").replace(/_/g, " "),
    value: Math.abs(f.shap_value || 0),
    raw: f.shap_value || 0,
  }));

  return (
    <div style={{ padding: "2rem", maxWidth: "900px", margin: "0 auto", fontFamily: "Inter, sans-serif" }}>
      <Styles />

      <Link to="/" className="cs-back">← Back to dashboard</Link>

      {/* Header */}
      <div style={{ marginTop: "1.25rem", marginBottom: "1.5rem", display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
        <div>
          <h2 style={{ margin: 0, color: "#e2e8f0", fontSize: "1.35rem" }}>{a.service_name}</h2>
          <div style={{ color: "#64748b", fontSize: "0.82rem", marginTop: "4px" }}>
            {a.region} · {(a.billing_date || "").slice(0, 10)}
          </div>
        </div>
        <SeverityBadge severity={a.severity} />
      </div>

      {/* Metadata grid */}
      <div className="cs-card" style={{
        ...cardBase, display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "1.1rem", marginBottom: "1.5rem"
      }}>
        {[
          ["Actual cost",    `$${(a.actual_cost || 0).toFixed(2)}`],
          ["Predicted cost", `$${(a.predicted_cost || 0).toFixed(2)}`],
          ["Deviation",      `${(a.deviation_pct || 0).toFixed(1)}%`],
          ["Confidence",     `${((a.confidence_score || 0) * 100).toFixed(0)}%`],
          ["Status",         a.status || "—"],
          ["Anomaly ID",     (id || "").slice(0, 8) + "…"],
        ].map(([label, val]) => (
          <div key={label}>
            <div style={{ color: "#64748b", fontSize: "0.74rem", marginBottom: "4px" }}>{label}</div>
            <div style={{ color: "#e2e8f0", fontWeight: 600, fontSize: "1rem" }}>{val}</div>
          </div>
        ))}
      </div>

      {/* SHAP chart */}
      {shapData.length > 0 && (
        <div className="cs-card" style={{ ...cardBase, marginBottom: "1.5rem", animationDelay: "0.05s" }}>
          <div style={{ color: "#c7d2fe", fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.4rem" }}>
            SHAP feature attribution
          </div>
          <div style={{ color: "#64748b", fontSize: "0.74rem", marginBottom: "1rem", display: "flex", gap: "1.25rem" }}>
            <span><span style={{ color: "#ef4444" }}>●</span> pushed anomaly score up</span>
            <span><span style={{ color: "#10b981" }}>●</span> pushed it down</span>
          </div>
          <ResponsiveContainer width="100%" height={Math.max(160, shapData.length * 38)}>
            <BarChart data={shapData} layout="vertical" margin={{ left: 10, right: 24, top: 4, bottom: 4 }}>
              <XAxis type="number" tick={{ fill: "#64748b", fontSize: 10 }} axisLine={{ stroke: "#2a2a3e" }} tickLine={false} />
              <YAxis dataKey="name" type="category" tick={{ fill: "#cbd5e1", fontSize: 11 }} width={150} axisLine={false} tickLine={false} />
              <Tooltip
                cursor={{ fill: "rgba(99,102,241,0.08)" }}
                contentStyle={{ background: "#13131f", border: "1px solid #333", borderRadius: "6px", color: "#e2e8f0", fontSize: "0.8rem" }}
                formatter={(v, _, props) => [`${props.payload.raw >= 0 ? "+" : ""}${props.payload.raw.toFixed(4)}`, "SHAP value"]}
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
      <div className="cs-card" style={{ ...cardBase, borderTop: "3px solid #6366f1", marginBottom: "1.5rem", animationDelay: "0.1s" }}>
        <div style={{ color: "#a5b4fc", fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.75rem" }}>
          Why flagged
        </div>
        <p style={{ color: "#cbd5e1", fontSize: "0.85rem", lineHeight: 1.7, margin: 0 }}>
          {llm?.llm_explanation || "No LLM explanation available for this anomaly."}
        </p>
      </div>

      {/* LLM remediation */}
      <div className="cs-card" style={{ ...cardBase, borderTop: "3px solid #10b981", animationDelay: "0.15s" }}>
        <div style={{ color: "#34d399", fontWeight: 600, fontSize: "0.9rem", marginBottom: "0.75rem" }}>
          Recommended actions
        </div>
        <p style={{ color: "#cbd5e1", fontSize: "0.85rem", lineHeight: 1.8, margin: 0, whiteSpace: "pre-line" }}>
          {llm?.llm_remediation || "No remediation available."}
        </p>
      </div>
    </div>
  );
}
