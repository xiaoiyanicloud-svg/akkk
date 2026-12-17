-- AKKK Production PostgreSQL 16 DDL
-- Strictly aligned with the 5 core SQLAlchemy models in backend/app/models/db_models.py

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Merchant Tenants
CREATE TABLE IF NOT EXISTS merchants (
    id                  VARCHAR(64) PRIMARY KEY,
    name                VARCHAR(128) NOT NULL,
    unit_save_cost      DOUBLE PRECISION NOT NULL DEFAULT 300.0,
    currency            VARCHAR(8) NOT NULL DEFAULT 'CNY',
    cross_border_mode   BOOLEAN NOT NULL DEFAULT FALSE,
    notify_webhook_url  VARCHAR(512),
    contact_wechat      VARCHAR(64),
    deploy_config_json  JSONB
);

-- 2. Merchant Users (Owner & Customer Service Staff)
CREATE TABLE IF NOT EXISTS merchant_users (
    id                  VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    username            VARCHAR(64) UNIQUE NOT NULL,
    password_hash       VARCHAR(255) NOT NULL,
    role                VARCHAR(16) NOT NULL DEFAULT 'cs',
    is_active           BOOLEAN NOT NULL DEFAULT TRUE
);
CREATE INDEX IF NOT EXISTS ix_merchant_users_merchant_id ON merchant_users(merchant_id);

-- 3. Product Models & Versioned Guide Configs (JSONB v1.2)
CREATE TABLE IF NOT EXISTS product_models (
    id                  VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    code                VARCHAR(64) UNIQUE NOT NULL,
    config_json         JSONB NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_product_models_merchant_id ON product_models(merchant_id);

-- 4. Funnel Telemetry Events (Bot-filtered scans, completions, self-fixes, reorders)
CREATE TABLE IF NOT EXISTS telemetry_events (
    id                  BIGSERIAL PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    model_id            VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE CASCADE,
    event_type          VARCHAR(32) NOT NULL,
    fault_id            VARCHAR(64),
    device_fp_hash      VARCHAR(64),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_telemetry_events_model_id ON telemetry_events(model_id);
CREATE INDEX IF NOT EXISTS idx_telemetry_merchant_type ON telemetry_events(merchant_id, event_type, created_at);
CREATE INDEX IF NOT EXISTS idx_telemetry_merchant_fault ON telemetry_events(merchant_id, fault_id);
CREATE INDEX IF NOT EXISTS idx_telemetry_merchant_device ON telemetry_events(merchant_id, device_fp_hash);

-- 5. Spare Claim Tickets & Honest Accounting Ledger
CREATE TABLE IF NOT EXISTS claim_tickets (
    id                  VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    model_id            VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE CASCADE,
    code                VARCHAR(16) UNIQUE NOT NULL,
    part_name           VARCHAR(128) NOT NULL,
    fault_trace         VARCHAR(256),
    photo_url           VARCHAR(512) NOT NULL,
    status              VARCHAR(16) NOT NULL DEFAULT 'PENDING',
    remark              TEXT,
    ai_audit_note       TEXT,
    verified_by         VARCHAR(64),
    verified_at         TIMESTAMPTZ,
    device_fp_hash      VARCHAR(64),
    spare_part_cost     DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    return_loss_avoided DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    outcome             VARCHAR(32) NOT NULL DEFAULT 'UNVERIFIED',
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_claim_tickets_model_id ON claim_tickets(model_id);
CREATE INDEX IF NOT EXISTS idx_claims_merchant_code ON claim_tickets(merchant_id, code);
CREATE INDEX IF NOT EXISTS idx_claims_merchant_status ON claim_tickets(merchant_id, status, created_at);
CREATE INDEX IF NOT EXISTS idx_claims_merchant_device ON claim_tickets(merchant_id, device_fp_hash, created_at);
