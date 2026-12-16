
-- =====================================================
-- 1. SUIVI DES IMPORTATIONS
-- =====================================================

CREATE TABLE IF NOT EXISTS imports (
    id BIGSERIAL PRIMARY KEY,
    file_name VARCHAR(255) NOT NULL,
    file_hash VARCHAR(64) NOT NULL UNIQUE,
    imported_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    status VARCHAR(30) NOT NULL DEFAULT 'STARTED',
    total_rows INTEGER DEFAULT 0,
    valid_rows INTEGER DEFAULT 0,
    rejected_rows INTEGER DEFAULT 0
);


-- =====================================================
-- 2. CONSERVATION DES DONNEES BRUTES
-- =====================================================

CREATE TABLE IF NOT EXISTS raw_releves (
    id BIGSERIAL PRIMARY KEY,
    import_id BIGINT NOT NULL REFERENCES imports(id),
    line_number INTEGER NOT NULL,
    raw_data JSONB NOT NULL,
    received_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

    UNIQUE (import_id, line_number)
);


-- =====================================================
-- 3. RELEVES VALIDES ET NORMALISES
-- =====================================================

CREATE TABLE IF NOT EXISTS price_observations (
    releve_id VARCHAR(100) PRIMARY KEY,

    date_releve DATE NOT NULL,
    date_saisie TIMESTAMPTZ NOT NULL,

    code_marche VARCHAR(20) NOT NULL,
    produit VARCHAR(100) NOT NULL,

    unite_originale VARCHAR(50) NOT NULL,
    prix_original NUMERIC(18, 4) NOT NULL,
    devise_originale VARCHAR(10),
    devise_normalisee VARCHAR(10) NOT NULL,

    prix_xof NUMERIC(18, 4) NOT NULL,
    prix_normalise NUMERIC(18, 4) NOT NULL,
    unite_reference VARCHAR(10) NOT NULL,

    import_id BIGINT NOT NULL REFERENCES imports(id),

    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- =====================================================
-- 4. QUARANTAINE DES DONNEES REJETEES
-- =====================================================

CREATE TABLE IF NOT EXISTS quarantine_records (
    id BIGSERIAL PRIMARY KEY,

    import_id BIGINT NOT NULL REFERENCES imports(id),

    line_number INTEGER NOT NULL,
    raw_data JSONB NOT NULL,

    rejection_reason VARCHAR(100) NOT NULL,
    rejected_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);


-- =====================================================
-- 5. INDEX POUR LES RECHERCHES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_prices_date
ON price_observations(date_releve);

CREATE INDEX IF NOT EXISTS idx_prices_market
ON price_observations(code_marche);

CREATE INDEX IF NOT EXISTS idx_prices_product
ON price_observations(produit);

CREATE INDEX IF NOT EXISTS idx_quarantine_import
ON quarantine_records(import_id);
