-- TABLE 1: Stores raw billing data from Azure
CREATE TABLE IF NOT EXISTS billing_records (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    billing_date    DATE NOT NULL,
    provider        VARCHAR(50) NOT NULL DEFAULT 'azure',
    service_id      VARCHAR(100) NOT NULL,
    service_name    VARCHAR(200),
    resource_group  VARCHAR(200),
    region          VARCHAR(100) NOT NULL,
    actual_cost     NUMERIC(12, 4) NOT NULL,
    currency        VARCHAR(10) NOT NULL DEFAULT 'USD',
    is_synthetic    BOOLEAN DEFAULT FALSE,
    ingested_at     TIMESTAMPTZ DEFAULT NOW(),

    CONSTRAINT uq_billing UNIQUE (billing_date, provider, service_id, resource_group, region)
);

-- TABLE 2: Stores detected anomalies with AI explanations
CREATE TABLE IF NOT EXISTS anomalies (
    id                      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    billing_record_id       UUID REFERENCES billing_records(id),
    billing_date            DATE NOT NULL,
    service_id              VARCHAR(100) NOT NULL,
    service_name            VARCHAR(200),
    region                  VARCHAR(100) NOT NULL,
    actual_cost             NUMERIC(12, 4) NOT NULL,
    predicted_cost          NUMERIC(12, 4),
    deviation_pct           NUMERIC(8, 2),
    severity                VARCHAR(20) CHECK (severity IN ('LOW','MEDIUM','HIGH','CRITICAL')),
    detector_flags          JSONB DEFAULT '{}',
    confidence_score        NUMERIC(5, 4),
    shap_features           JSONB DEFAULT '{}',
    llm_explanation         TEXT,
    llm_remediation         JSONB DEFAULT '{}',
    projected_30d_cost      NUMERIC(12, 4),
    status                  VARCHAR(20) DEFAULT 'OPEN' CHECK (status IN ('OPEN','ACKNOWLEDGED','RESOLVED')),
    resolution_notes        TEXT,
    detected_at             TIMESTAMPTZ DEFAULT NOW(),
    resolved_at             TIMESTAMPTZ
);

-- Indexes make queries faster
CREATE INDEX idx_billing_date ON billing_records(billing_date);
CREATE INDEX idx_billing_service ON billing_records(service_id);
CREATE INDEX idx_anomaly_severity ON anomalies(severity);
CREATE INDEX idx_anomaly_status ON anomalies(status);
CREATE INDEX idx_anomaly_date ON anomalies(billing_date);