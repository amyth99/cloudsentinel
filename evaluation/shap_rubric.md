# SHAP Rubric — CloudSentinel Qualitative Evaluation (Phase 4)

**Scope.** This rubric is used to score how well the SHAP-derived feature
attribution for a flagged anomaly aligns with the domain-expected drivers
of cloud cost behaviour for that anomaly type.

**Locking rule.** This rubric is finalised *before* any scoring begins.
If after starting scoring you believe the rubric needs revision, you
must discard all scores already produced and re-score from the beginning
against the revised rubric. Mid-flight rubric edits are not permitted.

**Rater.** Single rater (the project author). This is disclosed as a
methodological limitation in Chapter 5; inter-rater reliability would be
required for peer-reviewed publication but is out of scope for this
master's dissertation.

---

## Scoring scale

Each sampled flag is assigned a single integer score from {1, 2, 3}.

### Score 3 — Domain-aligned

The top SHAP feature is the most natural explainer for the observed
anomaly type. The attribution would make immediate sense to a cloud
operations engineer triaging the flag.

Examples by anomaly type:

- **sudden_spike**: top feature is current cost magnitude, deviation
  from rolling mean, or day-on-day delta
- **sustained_elevation**: top feature is the moving average over a
  recent window or a level-shift indicator
- **gradual_drift**: top feature is a trend / slope-related feature
  or a long-window average
- **periodic_break**: top feature is a seasonality / day-of-week
  feature or a residual against a seasonal baseline
- **correlated_multi**: top feature is the cost level itself in a
  context where a corresponding excursion exists in other services

### Score 2 — Plausible but indirect

The top SHAP feature is related to the cause but is not the most direct
explainer. The attribution is defensible but not optimal.

Examples:

- For a sudden_spike, top feature is day-of-week or service category
  rather than magnitude — plausible context, but not the cause
- For a sustained_elevation, top feature is rolling standard deviation
  rather than the rolling mean — captures variability but not the
  elevation itself
- For a gradual_drift, top feature is current cost rather than trend

### Score 1 — Misleading or unrelated

The top SHAP feature has no clear connection to the underlying anomaly
type. An engineer reading the attribution would be misdirected.

Examples:

- A feature dominated by a static metadata field (region, currency)
  when the anomaly is a clear cost deviation
- A negative-direction feature when the anomaly is a positive
  excursion (or vice versa)
- A feature that contradicts the actual driver

---

## Treatment of false positives in the sample

The sample includes both true positives (TP) and false positives (FP).
The scoring criterion remains the same: does the SHAP attribution
correctly explain *why the model flagged this row*?

- For a TP, a Score 3 means SHAP correctly identifies the genuine
  anomaly driver.
- For an FP, a Score 3 means SHAP correctly identifies what the model
  *thought* was anomalous — even if the model was wrong. This still
  passes because SHAP is doing its job (explaining the model), the
  detector is doing its job poorly.
- An FP with Score 1 means both the detector AND its explanation are
  unreliable, which is the worst case for operator trust.

The TP/FP status of each row is captured separately in the sample CSV
to allow stratified analysis at summarisation time.

---

## Tie-breaking

If two SHAP features have nearly identical absolute SHAP values
(within 10%), use the highest-scoring of them. The intent is to credit
SHAP when *any* of the top features is domain-aligned, not to penalise
ties.

---

## Summary statistics reported in Chapter 5

For the sample as a whole:

- Mean score (1.0 – 3.0)
- Score distribution (count at 1, 2, 3)
- Mean score split by true_anomaly_type
- Mean score split by TP / FP status
- Worked examples: one Score-3 and one Score-1 case in the chapter
  body for illustrative purposes
