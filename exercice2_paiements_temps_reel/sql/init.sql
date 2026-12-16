-- ============================================================
-- EXERCICE 2 : SUIVI DES PAIEMENTS DES E-SERVICES
-- Initialisation du schema PostgreSQL
-- ============================================================

CREATE TABLE IF NOT EXISTS raw_events (
    id BIGSERIAL PRIMARY KEY,
    raw_payload TEXT NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    event_id TEXT,
    transaction_id TEXT,
    processing_status TEXT NOT NULL DEFAULT 'PENDING'
        CHECK (processing_status IN (
            'PENDING', 'PROCESSED', 'DUPLICATE', 'QUARANTINED'
        )),
    error_reason TEXT,
    processed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_raw_events_pending
    ON raw_events (id)
    WHERE processing_status = 'PENDING';

CREATE INDEX IF NOT EXISTS idx_raw_events_event_id
    ON raw_events (event_id);

CREATE TABLE IF NOT EXISTS canonical_events (
    id BIGSERIAL PRIMARY KEY,
    event_id TEXT NOT NULL UNIQUE,
    raw_event_id BIGINT NOT NULL REFERENCES raw_events(id),
    transaction_id TEXT NOT NULL,
    event_type TEXT NOT NULL
        CHECK (event_type IN ('INITIE', 'REUSSI', 'ECHOUE', 'REMBOURSE')),
    event_timestamp TIMESTAMPTZ NOT NULL,
    amount_xof BIGINT NOT NULL CHECK (amount_xof >= 0),
    service_code TEXT NOT NULL,
    channel TEXT NOT NULL
        CHECK (channel IN ('TMONEY', 'FLOOZ', 'CARTE')),
    region TEXT,
    failure_reason TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_canonical_transaction
    ON canonical_events (transaction_id, event_timestamp);

CREATE INDEX IF NOT EXISTS idx_canonical_time_channel_service
    ON canonical_events (event_timestamp, channel, service_code);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id TEXT PRIMARY KEY,
    current_state TEXT NOT NULL
        CHECK (current_state IN ('INITIE', 'REUSSI', 'ECHOUE', 'REMBOURSE')),
    initiated_amount_xof BIGINT,
    successful_amount_xof BIGINT,
    service_code TEXT,
    channel TEXT,
    region TEXT,
    initiated_at TIMESTAMPTZ,
    successful_at TIMESTAMPTZ,
    refunded_at TIMESTAMPTZ,
    amount_mismatch BOOLEAN NOT NULL DEFAULT FALSE,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_transactions_state
    ON transactions (current_state);

CREATE INDEX IF NOT EXISTS idx_transactions_service_channel
    ON transactions (service_code, channel);

CREATE TABLE IF NOT EXISTS quarantine (
    id BIGSERIAL PRIMARY KEY,
    raw_event_id BIGINT NOT NULL UNIQUE REFERENCES raw_events(id),
    raw_payload TEXT NOT NULL,
    rejection_reason TEXT NOT NULL,
    quarantined_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS payment_windows (
    window_start TIMESTAMPTZ NOT NULL,
    window_end TIMESTAMPTZ NOT NULL,
    service_code TEXT NOT NULL,
    channel TEXT NOT NULL,
    successful_count INTEGER NOT NULL DEFAULT 0,
    failed_count INTEGER NOT NULL DEFAULT 0,
    total_completed INTEGER NOT NULL DEFAULT 0,
    failure_rate NUMERIC(8,5) NOT NULL DEFAULT 0,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (window_start, service_code, channel)
);

CREATE TABLE IF NOT EXISTS alerts (
    id BIGSERIAL PRIMARY KEY,
    window_start TIMESTAMPTZ NOT NULL,
    window_end TIMESTAMPTZ NOT NULL,
    service_code TEXT NOT NULL,
    channel TEXT NOT NULL,
    total_completed INTEGER NOT NULL,
    failed_count INTEGER NOT NULL,
    failure_rate NUMERIC(8,5) NOT NULL,
    alert_message TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (window_start, service_code, channel)
);

CREATE TABLE IF NOT EXISTS services (
    service_code TEXT PRIMARY KEY,
    service_label TEXT NOT NULL,
    reference_amount_xof BIGINT NOT NULL
        CHECK (reference_amount_xof >= 0)
);

CREATE TABLE IF NOT EXISTS reconciliation (
    transaction_id TEXT PRIMARY KEY,
    operator_reference TEXT,
    platform_amount_xof BIGINT,
    operator_amount_xof BIGINT,
    reconciliation_status TEXT NOT NULL
        CHECK (reconciliation_status IN (
            'CONFORME',
            'ABSENTE_OPERATEUR',
            'ABSENTE_PLATEFORME',
            'MONTANT_DIFFERENT'
        )),
    reconciled_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
