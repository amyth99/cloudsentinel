const METRICS = [
  { detector: "Z-score",          precision: 0.156, recall: 0.551, f1: 0.244, notes: "High recall, many false positives" },
  { detector: "Isolation Forest", precision: 0.161, recall: 0.345, f1: 0.219, notes: "Multi-dimensional, low precision solo" },
  { detector: "IQR",              precision: 0.816, recall: 0.345, f1: 0.485, notes: "Best precision, sustained elevations" },
  { detector: "Ensemble (final)", precision: 0.735, recall: 0.351, f1: 0.475, notes: "Tiered: IQR | (Z-score ∩ IF)" },
];

function Bar({ value, max = 1, color }) {
  return (
    <div style={{ background: "#13131f", borderRadius: "4px", height: "8px", width: "100%", marginTop: "4px" }}>
      <div style={{ background: color, borderRadius: "4px", height: "8px", width: `${(value / max) * 100}%`, transition: "width 0.5s" }} />
    </div>
  );
}

export default function Evaluation() {
  return (
    <div style={{ padding: "2rem", maxWidth: "1000px", margin: "0 auto", fontFamily: "Inter, sans-serif" }}>
      <h2 style={{ color: "#e2e8f0", margin: "0 0 0.4rem" }}>Evaluation Results</h2>
      <p style={{ color: "#666", fontSize: "0.85rem", marginBottom: "2rem" }}>
        Detection performance against 490 labelled ground-truth anomalies in 10,950 synthetic billing records.
      </p>

      {/* Metrics table */}
      <div style={{ background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem", marginBottom: "1.5rem" }}>
        <div style={{ color: "#c7d2fe", fontWeight: 600, fontSize: "0.9rem", marginBottom: "1rem" }}>Detector Comparison</div>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.83rem" }}>
          <thead>
            <tr style={{ color: "#666", textAlign: "left" }}>
              {["Detector", "Precision", "Recall", "F1 Score", "Notes"].map(h => (
                <th key={h} style={{ padding: "6px 12px", borderBottom: "1px solid #2a2a3e", fontWeight: 500 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {METRICS.map(m => (
              <tr key={m.detector} style={{ borderBottom: "1px solid #1a1a2e" }}>
                <td style={{ padding: "10px 12px", color: m.detector.includes("Ensemble") ? "#a5b4fc" : "#e2e8f0", fontWeight: m.detector.includes("Ensemble") ? 700 : 400 }}>
                  {m.detector}
                </td>
                <td style={{ padding: "10px 12px" }}>
                  <span style={{ color: "#e2e8f0" }}>{m.precision.toFixed(3)}</span>
                  <Bar value={m.precision} color="#6366f1" />
                </td>
                <td style={{ padding: "10px 12px" }}>
                  <span style={{ color: "#e2e8f0" }}>{m.recall.toFixed(3)}</span>
                  <Bar value={m.recall} color="#10b981" />
                </td>
                <td style={{ padding: "10px 12px" }}>
                  <span style={{ color: m.f1 >= 0.47 ? "#34d399" : "#e2e8f0", fontWeight: m.f1 >= 0.47 ? 700 : 400 }}>{m.f1.toFixed(3)}</span>
                  <Bar value={m.f1} color={m.f1 >= 0.47 ? "#34d399" : "#94a3b8"} />
                </td>
                <td style={{ padding: "10px 12px", color: "#666", fontSize: "0.78rem" }}>{m.notes}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Key findings */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
        {[
          { title: "RQ1: Detection Accuracy", color: "#6366f1",
            body: "The tiered ensemble achieves F1=0.475, more than doubling the baseline weighted-score approach (F1=0.222). IQR alone gives best precision (0.816), confirming sustained cost elevation is the most reliable anomaly signal." },
          { title: "RQ2: Explainability", color: "#a855f7",
            body: "SHAP TreeExplainer provides per-anomaly feature attribution. Top drivers are rolling_mean_7d, cost_zscore, and day_of_week. SHAP values stored in DB and exposed via /explain endpoint for every flagged record." },
          { title: "RQ3: LLM Usefulness", color: "#10b981",
            body: "Claude Haiku generates structured explanation + remediation per anomaly using SHAP features as grounding context. Output stored as plain text in anomalies table. Qualitative assessment pending evaluator review." },
          { title: "Dataset", color: "#f97316",
            body: "10,950 synthetic billing records across 5 Azure services, 3 regions, Jan 2023–Dec 2024. 490 labelled anomalies (4.47%): cost spikes, seasonal anomalies, and multi-service correlated events." },
        ].map(card => (
          <div key={card.title} style={{ background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem", borderTop: `3px solid ${card.color}` }}>
            <div style={{ color: card.color, fontWeight: 600, fontSize: "0.85rem", marginBottom: "0.6rem" }}>{card.title}</div>
            <p style={{ color: "#94a3b8", fontSize: "0.82rem", lineHeight: 1.7, margin: 0 }}>{card.body}</p>
          </div>
        ))}
      </div>
    </div>
  );
}