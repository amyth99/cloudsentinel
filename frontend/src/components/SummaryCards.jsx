export default function SummaryCards({ anomalies }) {
  const critical = anomalies.filter(a => (a.severity || "").toLowerCase() === "critical").length;
  const high     = anomalies.filter(a => (a.severity || "").toLowerCase() === "high").length;
  const medium   = anomalies.filter(a => (a.severity || "").toLowerCase() === "medium").length;
  const totalCost = anomalies.reduce((s, a) => s + (a.actual_cost || 0), 0);

  const cards = [
    { label: "Critical",           value: critical,                  color: "#ef4444", dot: true },
    { label: "High",               value: high,                      color: "#f97316", dot: true },
    { label: "Medium",             value: medium,                    color: "#eab308", dot: true },
    { label: "Total anomaly cost", value: `$${totalCost.toFixed(2)}`, color: "#6366f1", dot: false },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "1rem", marginBottom: "1.5rem" }}>
      {cards.map((c, i) => (
        <div key={c.label} className="cs-card" style={{
          background: "#1e1e2e", borderRadius: "10px", padding: "1.15rem 1.25rem",
          borderLeft: `3px solid ${c.color}`, border: "1px solid #23233a",
          borderLeftWidth: "3px", borderLeftColor: c.color,
          animationDelay: `${i * 0.05}s`,
        }}>
          <div style={{ color: "#94a3b8", fontSize: "0.76rem", marginBottom: "0.5rem", display: "flex", alignItems: "center", gap: "6px" }}>
            {c.dot && <span style={{ width: "7px", height: "7px", borderRadius: "50%", background: c.color, display: "inline-block" }} />}
            {c.label}
          </div>
          <div style={{ color: c.color, fontSize: "1.9rem", fontWeight: 700, lineHeight: 1 }}>{c.value}</div>
        </div>
      ))}
    </div>
  );
}
