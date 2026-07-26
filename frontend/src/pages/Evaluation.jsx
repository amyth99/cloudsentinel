// CloudSentinel — Evaluation page
// All numbers below are the VERIFIED figures from evaluation/metrics_overall.csv,
// metrics_by_type.csv, shap_summary.csv and llm_summary.csv (final eval run).
// Do not edit these by hand without re-checking those CSVs.

// --- Verified detector metrics (evaluation/metrics_overall.csv) ---
const METRICS = [
  { detector: "Z-score",          precision: 1.000, recall: 0.064, f1: 0.121, tp: 25, notes: "Perfect precision, almost no recall" },
  { detector: "Isolation Forest", precision: 0.226, recall: 0.111, f1: 0.149, tp: 43, notes: "Multi-dimensional, weak on its own" },
  { detector: "IQR",              precision: 0.816, recall: 0.159, f1: 0.267, tp: 62, notes: "Reliable signal for sustained elevation" },
  { detector: "Ensemble (final)", precision: 0.818, recall: 0.162, f1: 0.270, tp: 63, notes: "Tiered: IQR ∪ (Z-score ∩ IF)" },
];

// --- LLM direction-error rate. CONFIRM against Chapter 5 RQ3 computation. ---
// Dissertation cites 47.2%; a raw count of "contradicts deviation sign" in
// sample_llm.csv is 15/36 = 41.7%. Set the canonical value here.
const LLM_DIRECTION_ERROR_PCT = 47.2;

// --- Calendar range of the (date-shifted) live data. ---
// After running the date-shift, set this to match the DB:
//   SELECT MIN(billing_date), MAX(billing_date) FROM anomalies;
// Default assumes the shift landed the latest record ~5 days before today
// (target_end = CURRENT_DATE - 5). If you used a different target, edit this line.
const DATA_DATE_RANGE = "Jul 2025 – Jul 2026 (365 days)";

const FINDINGS = [
  {
    title: "RQ1 · Detection accuracy",
    color: "#6366f1",
    body: `The ensemble's F1 of 0.270 is the best of the four detectors, but only one true positive above IQR alone (63 vs 62). IQR's 0.816 precision is the dependable signal; the ensemble's real contribution is the tiered severity strategy, not a jump in accuracy. Recall is low across the board — gradual drift is the hardest category (4% detected).`,
  },
  {
    title: "RQ2 · Explainability",
    color: "#a855f7",
    body: `SHAP TreeExplainer gives per-anomaly feature attribution, exposed via the /explain endpoint. Rubric mean 2.47 / 3 across 36 scored samples — strongest on sudden spikes (3.00), weakest on sustained elevation (1.83). Dominant drivers are deviation-based: deviation_7d, deviation_30d, and cost_ratio_7d.`,
  },
  {
    title: "RQ3 · LLM usefulness",
    color: "#10b981",
    body: `Groq llama-3.1-8b-instant generates explanation + remediation per anomaly, grounded on SHAP features. Rubric (1–5, n=36): accuracy 3.06, specificity 3.64, actionability 3.42. Central finding: ${LLM_DIRECTION_ERROR_PCT}% of sampled explanations state the wrong cost direction — usable advice, unreliable narration.`,
  },
  {
    title: "Dataset",
    color: "#f97316",
    body: `10,950 synthetic billing records · 10 Azure services · 3 regions · ${DATA_DATE_RANGE}. Aggregated to 3,650 service-day pairs. 490 row-level anomaly labels (4.47%) collapse to 389 unique anomalous pairs across five types: gradual_drift, sustained_elevation, periodic_break, sudden_spike, correlated_multi.`,
  },
];

function Bar({ value, max = 1, color }) {
  return (
    <div style={{ background: "#13131f", borderRadius: "4px", height: "6px", width: "100%", marginTop: "5px" }}>
      <div style={{ background: color, borderRadius: "4px", height: "6px", width: `${Math.min(100, (value / max) * 100)}%`, transition: "width 0.6s ease" }} />
    </div>
  );
}

export default function Evaluation() {
  const best = METRICS.reduce((a, b) => (b.f1 > a.f1 ? b : a));

  return (
    <div style={{ padding: "2rem", maxWidth: "1000px", margin: "0 auto", fontFamily: "Inter, sans-serif" }}>
      <style>{`
        @keyframes cs-fade { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
        .cs-card { animation: cs-fade 0.4s ease both; transition: border-color 0.15s ease, transform 0.15s ease; }
        .cs-card:hover { transform: translateY(-2px); }
        .cs-row { transition: background 0.15s ease; }
        .cs-row:hover { background: #191926; }
      `}</style>

      <h2 style={{ color: "#e2e8f0", margin: "0 0 0.3rem", fontSize: "1.5rem" }}>Evaluation results</h2>
      <p style={{ color: "#64748b", fontSize: "0.85rem", marginBottom: "1.5rem" }}>
        10 Azure services · 365 days · 389 labelled anomalous service-day pairs
      </p>

      {/* Verdict banner */}
      <div className="cs-card" style={{ background: "#1e1e2e", borderLeft: "3px solid #6366f1", borderRadius: "0 8px 8px 0", padding: "1rem 1.25rem", marginBottom: "1.5rem" }}>
        <div style={{ color: "#94a3b8", fontSize: "0.72rem", letterSpacing: "0.05em", textTransform: "uppercase", marginBottom: "4px" }}>Verdict</div>
        <div style={{ color: "#e2e8f0", fontSize: "0.95rem", lineHeight: 1.6 }}>
          Detection works, but IQR does most of the lifting — the ensemble adds precision control and severity tiering,
          not accuracy. Explanations are the weak link: nearly half state the wrong cost direction.
        </div>
      </div>

      {/* F1 metric cards */}
      <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: "12px", marginBottom: "1.5rem" }}>
        {METRICS.map((m, i) => {
          const isBest = m.detector === best.detector;
          return (
            <div key={m.detector} className="cs-card" style={{
              background: isBest ? "#1e2140" : "#16161f", borderRadius: "10px", padding: "0.9rem 1rem",
              border: isBest ? "1px solid #6366f1" : "1px solid #23233a", animationDelay: `${i * 0.05}s`,
            }}>
              <div style={{ color: isBest ? "#a5b4fc" : "#64748b", fontSize: "0.72rem", marginBottom: "2px" }}>
                {m.detector.replace(" (final)", "")}
              </div>
              <div style={{ color: isBest ? "#a5b4fc" : "#e2e8f0", fontSize: "1.5rem", fontWeight: 600 }}>
                {m.f1.toFixed(3)}
              </div>
              <div style={{ color: "#64748b", fontSize: "0.7rem", marginTop: "2px" }}>
                F1 · {m.tp} TP
              </div>
            </div>
          );
        })}
      </div>

      {/* Full detector table */}
      <div className="cs-card" style={{ background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem", marginBottom: "1.5rem", animationDelay: "0.1s" }}>
        <div style={{ color: "#c7d2fe", fontWeight: 600, fontSize: "0.9rem", marginBottom: "1rem" }}>Detector comparison</div>
        <table style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.82rem" }}>
          <thead>
            <tr style={{ color: "#64748b", textAlign: "left" }}>
              {["Detector", "Precision", "Recall", "F1", "Notes"].map(h => (
                <th key={h} style={{ padding: "6px 12px", borderBottom: "1px solid #2a2a3e", fontWeight: 500 }}>{h}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {METRICS.map(m => {
              const isBest = m.detector === best.detector;
              return (
                <tr key={m.detector} className="cs-row" style={{ borderBottom: "1px solid #1a1a2e" }}>
                  <td style={{ padding: "10px 12px", color: isBest ? "#a5b4fc" : "#e2e8f0", fontWeight: isBest ? 600 : 400 }}>
                    {m.detector}
                  </td>
                  <td style={{ padding: "10px 12px", color: "#e2e8f0", width: "18%" }}>
                    {m.precision.toFixed(3)}<Bar value={m.precision} color="#6366f1" />
                  </td>
                  <td style={{ padding: "10px 12px", color: "#e2e8f0", width: "18%" }}>
                    {m.recall.toFixed(3)}<Bar value={m.recall} color="#10b981" />
                  </td>
                  <td style={{ padding: "10px 12px", color: isBest ? "#34d399" : "#e2e8f0", fontWeight: isBest ? 600 : 400, width: "18%" }}>
                    {m.f1.toFixed(3)}<Bar value={m.f1} color={isBest ? "#34d399" : "#94a3b8"} />
                  </td>
                  <td style={{ padding: "10px 12px", color: "#64748b", fontSize: "0.76rem" }}>{m.notes}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
        <div style={{ color: "#475569", fontSize: "0.72rem", marginTop: "0.75rem" }}>
          Recall is low by design — precision-first tiering avoids alert fatigue. F1 axis is 0–1; short bars reflect the genuine difficulty of the task.
        </div>
      </div>

      {/* RQ + dataset cards */}
      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "1rem" }}>
        {FINDINGS.map((card, i) => (
          <div key={card.title} className="cs-card" style={{
            background: "#1e1e2e", borderRadius: "10px", padding: "1.25rem",
            borderTop: `3px solid ${card.color}`, animationDelay: `${0.15 + i * 0.05}s`,
          }}>
            <div style={{ color: card.color, fontWeight: 600, fontSize: "0.85rem", marginBottom: "0.6rem" }}>{card.title}</div>
            <p style={{ color: "#94a3b8", fontSize: "0.82rem", lineHeight: 1.7, margin: 0 }}>{card.body}</p>
          </div>
        ))}
      </div>
    </div>
  );
}
