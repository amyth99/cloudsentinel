# Research Questions — CloudSentinel

These research questions are derived from the project Objectives stated in
the BITS WILP Capstone Outline (Section 3, signed and submitted). They are
not new scope; they are the evaluation questions that fall directly out of
the committed objectives, and they form the spine of Chapter 5 (Evaluation)
of the dissertation.

---

## RQ1 — Ensemble vs. individual detector performance (quantitative)

**Question.** How does the proposed tiered-agreement ensemble
`IQR ∪ (Z-score ∩ Isolation Forest)` compare with individual detectors in
identifying cloud cost anomalies — sudden spikes, sustained elevations,
gradual drifts, and periodic breaks — measured by precision, recall, and
F1-score on a labelled synthetic benchmark?

**Maps to Outline Objectives.**
- Objective 2: Design and implement an ensemble anomaly-detection engine
  combining Z-score, IQR, Prophet, and Isolation Forest.
- Objective 6: Evaluate detection performance quantitatively against a
  labelled ground-truth dataset using precision, recall, and F1-score.

**Evaluation method.** Confusion matrix and precision / recall / F1 per
detector and for the ensemble, computed on the labelled synthetic dataset.
Reported overall and segmented by anomaly type.

**Note on correlated multi-service anomalies.** The outline lists this as a
fifth anomaly category. The current ensemble operates per-service and does
not contain a cross-service correlation detector. This is acknowledged as
a scope limitation in Chapter 5 (Threats to Validity) and Chapter 6
(Future Work) rather than being silently omitted.

---

## RQ2 — Quality of SHAP-based explanations (qualitative)

**Question.** To what extent do SHAP-derived feature attributions for
flagged anomalies align with domain-expected drivers of cloud cost
behaviour?

**Maps to Outline Objective.** Objective 3: Add an explainability layer
using SHAP so that each flagged anomaly is accompanied by the features
that drove the decision.

**Evaluation method.** Stratified sample of 30 anomalies (six per anomaly
type). Each sample is scored against a pre-committed rubric
(`shap_rubric.md`) with three levels — domain-aligned, plausible but
indirect, misleading or unrelated. Mean rubric score and distribution
reported. Single-rater scoring; this is disclosed as a methodological
limitation.

---

## RQ3 — Actionability of LLM-generated remediation (qualitative)

**Question.** Are LLM-generated explanations and remediation suggestions
sufficiently accurate, specific, and actionable to support cloud
operations engineers triaging cost anomalies?

**Maps to Outline Objective.** Objective 4: Generate human-readable
explanations and remediation suggestions for each anomaly using a Large
Language Model.

**Evaluation method.** Stratified sample of 30 LLM outputs, scored on a
1–5 rubric (`llm_rubric.md`) across three axes — accuracy, specificity,
actionability. Mean ± standard deviation per axis reported. Constraints
of the underlying model (`llama-3.1-8b-instant` on Groq free tier) are
disclosed; observed limitations are reported as findings, not failures.

---

## Out-of-scope (declared)

- Multi-cloud generalisation (AWS, GCP) — outline boundary.
- Real-time streaming detection — outline boundary.
- Automated remediation execution against live cloud resources — outline
  boundary.
- Cross-service correlated anomaly detection — implementation gap against
  Objective 2, declared in Limitations.
