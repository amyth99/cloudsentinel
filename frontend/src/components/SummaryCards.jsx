export default function SummaryCards({ anomalies }) {
  const critical = anomalies.filter(a => (a.severity || "").toLowerCase() === "critical").length;
  const high     = anomalies.filter(a => (a.severity || "").toLowerCase() === "high").length;
  const medium   = anomalies.filter(a => (a.severity || "").toLowerCase() === "medium").length;
  const totalCost = anomalies.reduce((s, a) => s + (a.actual_cost || 0), 0);

  const cards = [
    { label: "Critical",           value: critical,              color: "#ef4444", icon: "🔴" },
    { label: "High",               value: high,                  color: "#f97316", icon: "🟠" },
    { label: "Medium",             value: medium,                color: "#eab308", icon: "🟡" },
    { label: "Total Anomaly Cost", value: `$${totalCost.toFixed(2)}`, color: "#6366f1", icon: "💰" },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "1rem", marginBottom: "1.5rem" }}>
      {cards.map(c => (
        <div key={c.label} style={{
          background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem",
          borderLeft: `4px solid ${c.color}`, boxShadow: "0 2px 8px rgba(0,0,0,0.3)"
        }}>
          <div style={{ color: "#888", fontSize: "0.78rem", marginBottom: "0.4rem" }}>{c.icon} {c.label}</div>
          <div style={{ color: c.color, fontSize: "2rem", fontWeight: 700, lineHeight: 1 }}>{c.value}</div>
        </div>
      ))}
    </div>
  );
}