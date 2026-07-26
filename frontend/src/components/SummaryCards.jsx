import { useEffect, useState } from "react";

// Animates a number from 0 to `target` with an ease-out curve.
function useCountUp(target, duration = 900) {
  const [val, setVal] = useState(0);
  useEffect(() => {
    let raf;
    const start = performance.now();
    const tick = (now) => {
      const p = Math.min(1, (now - start) / duration);
      const eased = 1 - Math.pow(1 - p, 3); // easeOutCubic
      setVal(target * eased);
      if (p < 1) raf = requestAnimationFrame(tick);
      else setVal(target);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target, duration]);
  return val;
}

function Card({ label, target, color, dot, format, delay }) {
  const val = useCountUp(target);
  return (
    <div className="cs-card" style={{
      background: "#1e1e2e", borderRadius: "10px", padding: "1.15rem 1.25rem",
      border: "1px solid #23233a", borderLeftWidth: "3px", borderLeftColor: color,
      animationDelay: `${delay}s`,
    }}>
      <div style={{ color: "#94a3b8", fontSize: "0.76rem", marginBottom: "0.5rem", display: "flex", alignItems: "center", gap: "6px" }}>
        {dot && <span style={{ width: "7px", height: "7px", borderRadius: "50%", background: color, display: "inline-block" }} />}
        {label}
      </div>
      <div style={{ color, fontSize: "1.9rem", fontWeight: 700, lineHeight: 1 }}>{format(val)}</div>
    </div>
  );
}

export default function SummaryCards({ anomalies }) {
  const critical = anomalies.filter(a => (a.severity || "").toLowerCase() === "critical").length;
  const high     = anomalies.filter(a => (a.severity || "").toLowerCase() === "high").length;
  const medium   = anomalies.filter(a => (a.severity || "").toLowerCase() === "medium").length;
  const totalCost = anomalies.reduce((s, a) => s + (a.actual_cost || 0), 0);

  const intFmt = v => Math.round(v).toLocaleString();
  const usdFmt = v => `$${v.toFixed(2)}`;

  const cards = [
    { label: "Critical",           target: critical,  color: "#ef4444", dot: true,  format: intFmt },
    { label: "High",               target: high,      color: "#f97316", dot: true,  format: intFmt },
    { label: "Medium",             target: medium,    color: "#eab308", dot: true,  format: intFmt },
    { label: "Total anomaly cost", target: totalCost, color: "#6366f1", dot: false, format: usdFmt },
  ];

  return (
    <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "1rem", marginBottom: "1.5rem" }}>
      {cards.map((c, i) => (
        <Card key={c.label} {...c} delay={i * 0.05} />
      ))}
    </div>
  );
}
