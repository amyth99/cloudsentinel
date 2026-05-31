import { LineChart, Line, XAxis, YAxis, Tooltip, Legend, ResponsiveContainer } from "recharts";

const COLORS = ["#ef4444", "#f97316", "#6366f1", "#10b981", "#a855f7"];

export default function CostChart({ anomalies }) {
  // find top 4 services by anomaly count
  const counts = {};
  anomalies.forEach(a => { counts[a.service_name] = (counts[a.service_name] || 0) + 1; });
  const topServices = Object.entries(counts).sort((a, b) => b[1] - a[1]).slice(0, 4).map(([k]) => k);

  // aggregate cost by date per service
  const byDate = {};
  anomalies.filter(a => topServices.includes(a.service_name)).forEach(a => {
    const date = (a.billing_date || "").slice(0, 10);
    if (!date) return;
    if (!byDate[date]) byDate[date] = { date };
    byDate[date][a.service_name] = (byDate[date][a.service_name] || 0) + (a.actual_cost || 0);
  });

  const data = Object.values(byDate).sort((a, b) => a.date.localeCompare(b.date));

  if (data.length === 0) return null;

  return (
    <div style={{ background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem", marginBottom: "1.5rem" }}>
      <div style={{ color: "#c7d2fe", fontWeight: 600, marginBottom: "1rem", fontSize: "0.9rem" }}>
        Anomalous Cost Over Time — Top 4 Services
      </div>
      <ResponsiveContainer width="100%" height={240}>
        <LineChart data={data}>
          <XAxis dataKey="date" tick={{ fill: "#666", fontSize: 10 }} interval="preserveStartEnd" />
          <YAxis tick={{ fill: "#666", fontSize: 10 }} tickFormatter={v => `$${v}`} />
          <Tooltip
            contentStyle={{ background: "#13131f", border: "1px solid #333", color: "#e2e8f0", fontSize: "0.8rem" }}
            formatter={(v) => [`$${v.toFixed(2)}`]}
          />
          <Legend wrapperStyle={{ fontSize: "0.78rem", color: "#888" }} />
          {topServices.map((svc, i) => (
            <Line key={svc} type="monotone" dataKey={svc} stroke={COLORS[i]} dot={false} strokeWidth={2} />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}