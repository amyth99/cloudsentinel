import { useState } from "react";
import { useNavigate } from "react-router-dom";
import SeverityBadge from "./SeverityBadge";

const PAGE = 25;

export default function AnomalyTable({ anomalies }) {
  const [page, setPage]       = useState(0);
  const [severity, setSev]    = useState("all");
  const [sortCol, setSortCol] = useState("billing_date");
  const [sortDir, setSortDir] = useState("desc");
  const navigate = useNavigate();

  const filtered = severity === "all" ? anomalies : anomalies.filter(a => (a.severity || "").toLowerCase() === severity);

  const sorted = [...filtered].sort((a, b) => {
    let av = a[sortCol], bv = b[sortCol];
    if (typeof av === "string") av = av.toLowerCase(), bv = bv.toLowerCase();
    return sortDir === "asc" ? (av > bv ? 1 : -1) : (av < bv ? 1 : -1);
  });

  const total = sorted.length;
  const rows  = sorted.slice(page * PAGE, (page + 1) * PAGE);
  const pages = Math.ceil(total / PAGE);

  function toggleSort(col) {
    if (col === sortCol) setSortDir(d => d === "asc" ? "desc" : "asc");
    else { setSortCol(col); setSortDir("desc"); }
    setPage(0);
  }

  const th = (label, col) => (
    <th onClick={() => toggleSort(col)} style={{
      padding: "8px 12px", color: "#888", fontWeight: 500, fontSize: "0.78rem",
      textAlign: "left", borderBottom: "1px solid #2a2a3e", cursor: "pointer",
      userSelect: "none", whiteSpace: "nowrap"
    }}>
      {label} {sortCol === col ? (sortDir === "asc" ? "↑" : "↓") : ""}
    </th>
  );

  return (
    <div style={{ background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem" }}>
      {/* toolbar */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: "1rem" }}>
        <span style={{ color: "#c7d2fe", fontWeight: 600, fontSize: "0.9rem" }}>
          Anomalies <span style={{ color: "#555", fontWeight: 400 }}>({total})</span>
        </span>
        <select value={severity} onChange={e => { setSev(e.target.value); setPage(0); }}
          style={{ background: "#13131f", color: "#ccc", border: "1px solid #333", borderRadius: "6px", padding: "4px 10px", fontSize: "0.8rem" }}>
          <option value="all">All Severity</option>
          <option value="critical">Critical</option>
          <option value="high">High</option>
          <option value="medium">Medium</option>
        </select>
      </div>

      {/* table */}
      <div style={{ overflowX: "auto" }}>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.82rem" }}>
          <thead>
            <tr>
              {th("Date", "billing_date")}
              {th("Service", "service_name")}
              {th("Region", "region")}
              {th("Actual Cost", "actual_cost")}
              {th("Deviation %", "deviation_pct")}
              {th("Severity", "severity")}
              {th("Confidence", "confidence_score")}
            </tr>
          </thead>
          <tbody>
            {rows.map(a => (
              <tr key={a.id}
                onClick={() => navigate(`/anomalies/${a.id}`)}
                style={{ cursor: "pointer", borderBottom: "1px solid #1a1a2e" }}
                onMouseEnter={e => e.currentTarget.style.background = "#2a2a3e"}
                onMouseLeave={e => e.currentTarget.style.background = "transparent"}>
                <td style={{ padding: "9px 12px", color: "#94a3b8" }}>{(a.billing_date || "").slice(0, 10)}</td>
                <td style={{ padding: "9px 12px", color: "#a5b4fc", fontWeight: 500 }}>{a.service_name}</td>
                <td style={{ padding: "9px 12px", color: "#94a3b8" }}>{a.region}</td>
                <td style={{ padding: "9px 12px", color: "#e2e8f0" }}>${(a.actual_cost || 0).toFixed(2)}</td>
                <td style={{ padding: "9px 12px", color: (a.deviation_pct || 0) > 50 ? "#ef4444" : "#94a3b8" }}>
                  {(a.deviation_pct || 0).toFixed(1)}%
                </td>
                <td style={{ padding: "9px 12px" }}><SeverityBadge severity={a.severity} /></td>
                <td style={{ padding: "9px 12px", color: "#94a3b8" }}>{((a.confidence_score || 0) * 100).toFixed(0)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* pagination */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginTop: "1rem", color: "#555", fontSize: "0.78rem" }}>
        <span>Page {page + 1} of {pages || 1} · {total} total</span>
        <div style={{ display: "flex", gap: "6px" }}>
          <button onClick={() => setPage(0)} disabled={page === 0} style={btnStyle}>«</button>
          <button onClick={() => setPage(p => p - 1)} disabled={page === 0} style={btnStyle}>‹ Prev</button>
          <button onClick={() => setPage(p => p + 1)} disabled={page >= pages - 1} style={btnStyle}>Next ›</button>
          <button onClick={() => setPage(pages - 1)} disabled={page >= pages - 1} style={btnStyle}>»</button>
        </div>
      </div>
    </div>
  );
}

const btnStyle = {
  background: "#13131f", color: "#888", border: "1px solid #333",
  borderRadius: "4px", padding: "3px 10px", cursor: "pointer", fontSize: "0.78rem"
};