# LLM Remediation Rubric — CloudSentinel Qualitative Evaluation (Phase 5)

**Scope.** This rubric is used to score each LLM-generated remediation
suggestion across three independent axes: accuracy, specificity, and
actionability. Each axis is scored on a 1–5 scale.

**Locking rule.** This rubric is finalised *before* any scoring begins.
If after starting scoring you believe the rubric needs revision, you
must discard all scores already produced and re-score from the beginning
against the revised rubric. Mid-flight rubric edits are not permitted.

**Rater.** Single rater (the project author). Disclosed as a
methodological limitation in Chapter 5.

**Underlying model.** `llama-3.1-8b-instant` via Groq. Limitations
observed in the evaluation are reported as findings about model capacity,
not as defects of the CloudSentinel system.

---

## Axis 1 — Accuracy (1–5)

Does the suggestion address the actual root cause or category of the
flagged anomaly?

- **5** — Directly addresses the genuine driver of the anomaly type
  (e.g. for `sudden_spike`, recommends investigating a recent deployment,
  configuration change, or runaway process).
- **4** — Addresses a closely related driver.
- **3** — Addresses a plausible secondary cause; doesn't contradict the
  actual driver.
- **2** — Mentions only weakly related concerns.
- **1** — Incorrect, contradictory, or completely off-topic.

For false positives, score against what the *model* believed the
anomaly to be (since there is no real anomaly to be accurate about).

---

## Axis 2 — Specificity (1–5)

How precisely does the suggestion identify the *what*, *where*, *when*,
and *how* of the action?

- **5** — Names the service, region or scope, time window, and a
  concrete action (e.g. "Review the App Service plan scaling rules in
  the eastus2 region over the past 7 days; consolidate idle instances").
- **4** — Names three of those four.
- **3** — Names two of those four.
- **2** — Names one.
- **1** — Generic advice with no service, scope, or action specifics
  ("review your usage", "check your billing dashboard", "monitor going
  forward").

---

## Axis 3 — Actionability (1–5)

Could a cloud operations engineer execute the suggestion without
further investigation?

- **5** — Engineer reads the suggestion and knows exactly what to do
  next; no additional context required.
- **4** — Engineer can act with minimal lookup (e.g. checking which
  resource group a service lives in).
- **3** — Suggestion is a clear research direction but requires
  follow-up investigation before action.
- **2** — Requires substantial additional investigation to be actionable.
- **1** — Cannot be acted on as written; too vague or too generic.

---

## Tie-breaking

Score each axis independently. Do not let a good score on one axis
influence the others. A common pattern is high accuracy + low
specificity (correctly identifies the category but in vague terms).
That is a legitimate combination, not a contradiction.

---

## Summary statistics for Chapter 5

- Mean and standard deviation per axis across all samples.
- Per-axis mean by `true_anomaly_type`.
- Per-axis mean by TP / FP status.
- One worked example per axis at the high end (5) and one at the
  low end (1) for the chapter body.
