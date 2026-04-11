-- ============================================================
-- Handoff AI — Database Schema
-- ============================================================

-- 1. Aliados (stores)
CREATE TABLE IF NOT EXISTS stores (
    store_id                   VARCHAR(20) PRIMARY KEY,
    store_name                 VARCHAR(255) NOT NULL,
    owner_name                 VARCHAR(255),
    phone                      VARCHAR(50),
    email                      VARCHAR(255),
    city                       VARCHAR(100),
    address                    TEXT,
    lat                        DECIMAL(10, 7),
    lng                        DECIMAL(10, 7),
    category                   VARCHAR(100),
    years_operating            DECIMAL(5, 2),
    monthly_orders_avg         INTEGER,
    average_ticket_usd         DECIMAL(10, 2),
    payment_methods            JSONB,
    schedule_open              TIME,
    schedule_close             TIME,
    schedule_days              JSONB,
    menu_items_count           INTEGER,
    has_rappialiados_access    BOOLEAN DEFAULT FALSE,
    has_portal_partners_access BOOLEAN DEFAULT FALSE,
    onboarding_status          VARCHAR(50),
    is_ready_for_handoff       BOOLEAN DEFAULT FALSE,
    commission_rate_pct        DECIMAL(5, 2),
    support_channel            VARCHAR(50),
    notes                      TEXT,
    created_at                 TIMESTAMPTZ DEFAULT NOW(),
    updated_at                 TIMESTAMPTZ DEFAULT NOW()
);

-- 2. Reuniones
CREATE TABLE IF NOT EXISTS meetings (
    meeting_id       SERIAL PRIMARY KEY,
    store_id         VARCHAR(20) REFERENCES stores(store_id),
    scheduled_at     TIMESTAMPTZ,
    meeting_link     TEXT,
    status           VARCHAR(50) DEFAULT 'scheduled',
    agent_id         VARCHAR(100),
    started_at       TIMESTAMPTZ,
    ended_at         TIMESTAMPTZ,
    duration_minutes INTEGER,
    created_at       TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT meetings_store_schedule_uq UNIQUE (store_id, scheduled_at)
);

-- 3. Sesiones del agente AI
CREATE TABLE IF NOT EXISTS handoff_sessions (
    session_id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    meeting_id         INTEGER REFERENCES meetings(meeting_id),
    store_id           VARCHAR(20) REFERENCES stores(store_id),
    started_at         TIMESTAMPTZ DEFAULT NOW(),
    ended_at           TIMESTAMPTZ,
    checklist_progress JSONB,
    transcript_s3_key  TEXT,
    recording_s3_key   TEXT,
    outcome            VARCHAR(50)
);

-- 4. Log de ejecuciones ETL
CREATE TABLE IF NOT EXISTS etl_runs (
    run_id           SERIAL PRIMARY KEY,
    dag_run_id       VARCHAR(255),
    started_at       TIMESTAMPTZ DEFAULT NOW(),
    ended_at         TIMESTAMPTZ,
    rows_extracted   INTEGER,
    rows_loaded      INTEGER,
    rows_with_errors INTEGER,
    status           VARCHAR(50)
);

-- 5. Log de errores ETL
CREATE TABLE IF NOT EXISTS etl_error_log (
    error_id   SERIAL PRIMARY KEY,
    store_id   VARCHAR(20),
    field      VARCHAR(100),
    reason     TEXT,
    raw_value  TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);
