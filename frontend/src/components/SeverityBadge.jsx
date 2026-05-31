const STYLES = {
  critical: { background: "#450a0a", color: "#fca5a5", border: "1px solid #ef4444" },
  high:     { background: "#431407", color: "#fdba74", border: "1px solid #f97316" },
  medium:   { background: "#422006", color: "#fcd34d", border: "1px solid #eab308" },
};

export default function SeverityBadge({ severity }) {
  const key = (severity || "").toLowerCase();
  const s = STYLES[key] || { background: "#1e293b", color: "#94a3b8", border: "1px solid #475569" };
  return (
    <span style={{
      ...s, borderRadius: "4px", padding: "2px 8px",
      fontSize: "0.7rem", fontWeight: 700, textTransform: "uppercase", letterSpacing: "0.05em"
    }}>
      {key || "unknown"}
    </span>
  );
}