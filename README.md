# CloudSentinel

**Explainable anomaly detection for Azure billing data.** CloudSentinel flags unusual cloud spend with a three-detector ensemble, explains each flag with SHAP feature attributions, and drafts remediation steps with an LLM. Results are served through a FastAPI backend and a React dashboard.

Built as a B.Sc. Design & Computing capstone at BITS Pilani (WILP) by Amith Geo Jose.

**Live demo:** https://cloudsentinel-eight.vercel.app
The backend runs on a free Render instance that sleeps when idle, so the first load can be slow. If data fails to load, try a private window, because some ad blockers block the API domain.

![Dashboard](docs/screenshots/dashboard.png)

![Anomaly detail with SHAP feature attribution](docs/screenshots/anomaly-detail.png)

![Evaluation page](docs/screenshots/evaluation.png)

## Architecture

![CloudSentinel architecture](docs/architecture.svg)

| Layer | Implementation |
|---|---|
| Ingestion | Azure Cost Management SDK, service-principal auth, idempotent insert (`ON CONFLICT DO NOTHING`); triggered daily by GitHub Actions |
| Detection | Z-score, IQR and Isolation Forest on lagged rolling-window features; Isolation Forest fitted per service-region pair |
| Ensemble | `IQR ∪ (Z-score ∩ Isolation Forest)`; severity (critical / high / medium) from detector vote count |
| Explainability | SHAP `TreeExplainer` on the Isolation Forest models |
| Remediation | Groq `llama-3.1-8b-instant`; falls back to a generic checklist if the API call fails |
| API | FastAPI + SQLAlchemy on Render |
| Storage | PostgreSQL (Neon); JSONB columns for SHAP values and detector flags |
| Frontend | React 19, Vite, Recharts, React Router on Vercel |

## Results

Evaluated on a labelled synthetic dataset: 10 Azure services × 365 days = 3,650 service-days, 389 of them labelled anomalous. The numbers below come straight from [`evaluation/metrics_overall.csv`](evaluation/metrics_overall.csv).

| Detector | Precision | Recall | F1 |
|---|---|---|---|
| Z-score | 1.000 | 0.064 | 0.121 |
| IQR | 0.816 | 0.159 | 0.267 |
| Isolation Forest | 0.226 | 0.111 | 0.149 |
| **Ensemble** | **0.818** | **0.162** | **0.270** |

**Read this honestly.** The ensemble is precise but misses most anomalies: recall is 16%. Its lead over IQR alone is one extra true positive (63 vs 62). Recall by anomaly type ([`metrics_by_type.csv`](evaluation/metrics_by_type.csv)):

| Anomaly type | True cases | Ensemble recall |
|---|---|---|
| sudden_spike | 13 | 69.2% |
| correlated_multi | 11 | 54.5% |
| sustained_elevation | 159 | 25.2% |
| gradual_drift | 173 | 4.0% |
| periodic_break | 33 | 3.0% |

Point-in-time detectors catch spikes well and slow drifts poorly. That is the main limitation of this system.

**Explanation quality** (36 sampled anomalies, single rater, rubrics committed before scoring: [`shap_rubric.md`](evaluation/shap_rubric.md), [`llm_rubric.md`](evaluation/llm_rubric.md)):

- SHAP attribution aligned with the expected cost driver: mean 2.47 / 3. Perfect on sudden spikes (3.00), weakest on sustained elevation (1.83).
- LLM remediation, scored 1–5: accuracy 3.06, specificity 3.64, actionability 3.42.
- In 15 of the 36 sampled LLM outputs (41.7%), the explanation contradicted the direction of the cost deviation. All 15 were on true anomalies, so the detector was right and the narrative was wrong. LLM text needs a human check; SHAP attributions are computed directly from the fitted detector and do not have this failure mode.

In the deployed run, the ensemble flags 234 anomalies across the 10,950-row dataset: 58 critical, 83 high, 93 medium.

## Design decisions

- **Lagged rolling windows.** Baselines use `shift(1)`, so a day is never compared against a window that contains itself. Without that, a spike inflates its own baseline.
- **Tiered ensemble instead of weighted averaging.** IQR was the strongest single detector, so it gates alone; Z-score and Isolation Forest only count when they agree with each other.
- **Evaluation numbers come from CSVs, not hard-coded UI values.** The dashboard's Evaluation page is meant to match `evaluation/*.csv`; if they ever disagree, the CSVs are the source of truth.
- **Synthetic labelled data for evaluation.** Real billing data has no ground truth, so precision and recall cannot be measured on it.

## Run it locally

Requires Docker, Python 3.12 and a current Node LTS.

```bash
# 1. Postgres 15 with the schema applied
docker compose up -d

# 2. Backend
cd backend
cp .env.example .env          # fill in GROQ_API_KEY to enable LLM remediation
pip install -r requirements.txt
uvicorn main:app --reload     # http://localhost:8000/docs

# 3. Populate anomalies (runs the ensemble + SHAP on data/synthetic_billing.csv)
curl -X POST "http://localhost:8000/detect/run?llm_limit=5"

# 4. Frontend
cd ../frontend
npm install
npm run dev                   # http://localhost:5173
```

## Limitations

- **Evaluation data is synthetic.** Results show how the method behaves on injected anomalies, not on production Azure billing.
- **Detection reads the synthetic CSV, not the database.** `/detect/run` loads `data/synthetic_billing.csv`. The Azure ingestion path writes to `billing_records`, but detection does not consume it yet.
- **Live ingestion is currently dormant.** The Azure subscription behind it is disabled, so the daily job pulls no new data. The anomalies already in the database are unaffected.
- **Prophet is not part of the deployed ensemble.** A Prophet detector exists in `ml/detectors/`, but the deployment runs without it for resource reasons, and it is not in the evaluation table.
- **Single rater** for the SHAP and LLM rubrics; the LLM is a small 8B model on a free tier.
- **No cross-service correlation detector.** Detection runs per service.

## Repository layout

```
backend/      FastAPI app, DB access, Azure ingestion, schema.sql
ml/           feature engineering, detectors, ensemble, SHAP, LLM explainer
frontend/     React dashboard (Dashboard, Anomaly detail, Evaluation)
evaluation/   labelled evaluation data, metric scripts, rubrics, result CSVs, figures
data/         synthetic billing data and ground-truth labels
.github/      daily ingestion workflow
```

## Tech

Python · FastAPI · SQLAlchemy · PostgreSQL · scikit-learn · SHAP · Groq · Azure SDK · React · Vite · Recharts · GitHub Actions · Docker · Vercel · Render · Neon
