-- made by murari ambati
-- PostgreSQL initialization script for ScreenRoute
-- Runs on first container startup

-- Enable TimescaleDB extension
CREATE EXTENSION IF NOT EXISTS timescaledb;

-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create screening_episodes as hypertable for time-series queries
CREATE TABLE IF NOT EXISTS screening_episodes (
    id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    patient_id UUID NOT NULL,
    episode_date TIMESTAMPTZ NOT NULL,
    modality VARCHAR(50) NOT NULL,
    birads_assessment VARCHAR(10),
    breast_density VARCHAR(5),
    recall BOOLEAN DEFAULT FALSE,
    biopsy_performed BOOLEAN DEFAULT FALSE,
    cancer_detected BOOLEAN DEFAULT FALSE,
    interval_cancer BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

SELECT create_hypertable('screening_episodes', 'episode_date', if_not_exists => TRUE);

-- Create simulation_runs table
CREATE TABLE IF NOT EXISTS simulation_runs (
    id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    patient_id UUID NOT NULL,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ,
    status VARCHAR(20) DEFAULT 'pending',
    n_trajectories INTEGER NOT NULL DEFAULT 10000,
    horizon_years INTEGER NOT NULL DEFAULT 30,
    config JSONB,
    results JSONB
);

-- Create risk_assessments hypertable
CREATE TABLE IF NOT EXISTS risk_assessments (
    id UUID DEFAULT uuid_generate_v4() PRIMARY KEY,
    patient_id UUID NOT NULL,
    assessed_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    model_name VARCHAR(50) NOT NULL,
    five_year_risk FLOAT NOT NULL,
    lifetime_risk FLOAT,
    risk_category VARCHAR(30),
    confidence_lower FLOAT,
    confidence_upper FLOAT,
    features JSONB
);

SELECT create_hypertable('risk_assessments', 'assessed_at', if_not_exists => TRUE);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_episodes_patient ON screening_episodes (patient_id, episode_date DESC);
CREATE INDEX IF NOT EXISTS idx_risk_patient ON risk_assessments (patient_id, assessed_at DESC);
CREATE INDEX IF NOT EXISTS idx_sim_patient ON simulation_runs (patient_id, started_at DESC);

-- Continuous aggregate for screening statistics
CREATE MATERIALIZED VIEW IF NOT EXISTS monthly_screening_stats
WITH (timescaledb.continuous) AS
SELECT
    time_bucket('1 month', episode_date) AS month,
    COUNT(*) AS total_screens,
    COUNT(*) FILTER (WHERE recall = TRUE) AS recalls,
    COUNT(*) FILTER (WHERE cancer_detected = TRUE) AS cancers_detected,
    COUNT(*) FILTER (WHERE interval_cancer = TRUE) AS interval_cancers,
    AVG(CASE WHEN recall THEN 1.0 ELSE 0.0 END) AS recall_rate
FROM screening_episodes
GROUP BY month
WITH NO DATA;
