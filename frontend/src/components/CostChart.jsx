import { LineChart, Line, XAxis, YAxis, Tooltip, Legend, CartesianGrid, ResponsiveContainer } from "recharts";

// Well-separated hues that read cleanly on the dark background
const COLORS = ["#22d3ee", "#a78bfa", "#4ade80", "#fb923c", "#f472b6"];

// Returns the ISO Monday of the week containing `d` as "YYYY-MM-DD"
function weekStart(dateStr) {
  const d = new Date(dateStr);
  if (isNaN(d)) return null;
  const day = d.getUTCDay();               // 0 = Sun, 1 = Mon, ...
  const diff = day === 0 ? -6 : 1 - day;   // shift back to Monday
  d.setUTCDate(d.getUTCDate() + diff);
  return d.toISOString().slice(0, 10);
}

// Formats "2024-10-07" -> "Oct '24"
function fmtMonth(dateStr) {
  const d = new Date(dateStr);
  if (isNaN(d)) return dateStr;
  const month = d.toLocaleString("en-US", { month: "short", timeZone: "UTC" });
  const year  = String(d.getUTCFullYear()).slice(2);
  return `${month} '${year}`;
}

// Formats "2024-10-07" -> "Week of Oct 7, 2024"
function fmtTooltipDate(dateStr) {
  const d = new Date(dateStr);
  if (isNaN(d)) return dateStr;
  return "Week of " + d.toLocaleDateString("en-US", {
    month: "short", day: "numeric", year: "numeric", timeZone: "UTC"
  });
}

export default function CostChart({ anomalies }) {
  // Top 4 services by anomaly count
  const counts = {};
  anomalies.forEach(a => { counts[a.service_name] = (counts[a.service_name] || 0) + 1; });
  const topServices = Object.entries(counts)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4)
    .map(([k]) => k);

  // Aggregate cost by WEEK per service
  const byWeek = {};
  anomalies
    .filter(a => topServices.includes(a.service_name))
    .forEach(a => {
      const wk = weekStart((a.billing_date || "").slice(0, 10));
      if (!wk) return;
      if (!byWeek[wk]) byWeek[wk] = { week: wk };
      byWeek[wk][a.service_name] = (byWeek[wk][a.service_name] || 0) + (a.actual_cost || 0);
    });

  const data = Object.values(byWeek).sort((a, b) => a.week.localeCompare(b.week));

  if (data.length === 0) return null;

  return (
    <div className="cs-card" style={{
      background: "#1e1e2e",
      borderRadius: "10px",
      border: "1px solid #23233a",
      padding: "1.5rem 1.25rem 1rem",
      marginBottom: "1.5rem",
      animationDelay: "0.1s"
    }}>
      <div style={{
        color: "#c7d2fe",
        fontWeight: 600,
        marginBottom: "1.25rem",
        fontSize: "0.9rem"
      }}>
        Anomalous cost over time — top 4 services (weekly)
      </div>

      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={data} margin={{ top: 5, right: 20, left: 0, bottom: 5 }}>
          <CartesianGrid
            stroke="#2a2a3e"
            strokeDasharray="2 4"
            vertical={false}
          />
          <XAxis
            dataKey="week"
            tickFormatter={fmtMonth}
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            axisLine={{ stroke: "#333" }}
            tickLine={{ stroke: "#333" }}
            minTickGap={50}
          />
          <YAxis
            tick={{ fill: "#94a3b8", fontSize: 11 }}
            tickFormatter={v => `$${v}`}
            axisLine={{ stroke: "#333" }}
            tickLine={{ stroke: "#333" }}
            width={60}
          />
          <Tooltip
            contentStyle={{
              background: "#13131f",
              border: "1px solid #333",
              borderRadius: "6px",
              color: "#e2e8f0",
              fontSize: "0.8rem"
            }}
            labelFormatter={fmtTooltipDate}
            formatter={(v) => `$${Number(v).toFixed(2)}`}
          />
          <Legend
            wrapperStyle={{ fontSize: "0.78rem", color: "#888", paddingTop: "10px" }}
            iconType="circle"
          />
          {topServices.map((svc, i) => (
            <Line
              key={svc}
              type="monotone"
              dataKey={svc}
              stroke={COLORS[i]}
              strokeWidth={2}
              dot={false}
              activeDot={{ r: 4, strokeWidth: 0 }}
              connectNulls
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
