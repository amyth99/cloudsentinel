import { useParams, Link } from "react-router-dom";

export default function AnomalyDetail() {
  const { id } = useParams();
  return (
    <div style={{ padding: "2rem", fontFamily: "sans-serif" }}>
      <Link to="/">← Back to Dashboard</Link>
      <h1>Anomaly Detail</h1>
      <p>ID: <code>{id}</code></p>
      <p style={{ color: "#6b7280" }}>Full detail view coming in Week 6.</p>
    </div>
  );
}