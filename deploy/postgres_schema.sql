-- AKKK V5.2 Production PostgreSQL 16 DDL
-- Matches SQLAlchemy models in backend/app/models/db_models.py + 2 analytical views

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS tenants (
    id                  VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    name                VARCHAR(128) NOT NULL,
    login_account       VARCHAR(64) UNIQUE NOT NULL,
    contact_wechat      VARCHAR(64),
    notify_webhook_url  VARCHAR(512),
    region_profile      VARCHAR(16) NOT NULL DEFAULT 'cn',
    plan_tier           VARCHAR(24) NOT NULL DEFAULT 'PILOT_2980',
    sku_limit           INT NOT NULL DEFAULT 2,
    quota_ym            VARCHAR(7) NOT NULL,
    monthly_ai_quota    INT NOT NULL DEFAULT 500,
    used_ai_count       INT NOT NULL DEFAULT 0,
    ai_cost_fen_total   INT NOT NULL DEFAULT 0,
    pilot_valid_days    INT NOT NULL DEFAULT 60,
    pilot_uv_limit      INT NOT NULL DEFAULT 1000,
    first_scanned_at    TIMESTAMPTZ,
    expires_at          TIMESTAMPTZ,
    password_hash       VARCHAR(255) NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS products (
    id                  VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    tenant_id           VARCHAR(36) NOT NULL REFERENCES tenants(id),
    model_code          VARCHAR(64) NOT NULL,
    name_i18n           JSONB NOT NULL,
    brand_name_i18n     JSONB NOT NULL DEFAULT '{}'::jsonb,
    template_type       VARCHAR(32) NOT NULL DEFAULT 'mech_v1',
    currency            VARCHAR(8) NOT NULL DEFAULT 'CNY',
    unit_return_loss    NUMERIC(10, 2) NOT NULL DEFAULT 300.00,
    loss_confirmed_by   VARCHAR(64),
    spares_json         JSONB NOT NULL DEFAULT '[]'::jsonb,
    emergency_contact   JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_products_tenant ON products(tenant_id);

CREATE TABLE IF NOT EXISTS product_guides (
    id                   VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    tenant_id            VARCHAR(36) NOT NULL REFERENCES tenants(id),
    product_id           VARCHAR(36) NOT NULL REFERENCES products(id),
    version_no           INT NOT NULL DEFAULT 1,
    batch_code           VARCHAR(32) NOT NULL DEFAULT 'STD',
    batch_label_i18n     JSONB NOT NULL,
    batch_thumb_url      VARCHAR(512),
    content_json         JSONB NOT NULL,
    offline_zip_key      VARCHAR(512),
    content_confirmed_by VARCHAR(64),
    content_confirmed_at TIMESTAMPTZ,
    is_active            BOOLEAN NOT NULL DEFAULT true,
    published_at         TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_guides_product_active ON product_guides(product_id, is_active);

CREATE TABLE IF NOT EXISTS qr_channels (
    id                         VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    tenant_id                  VARCHAR(36) NOT NULL REFERENCES tenants(id),
    product_id                 VARCHAR(36) NOT NULL REFERENCES products(id),
    short_code                 VARCHAR(16) UNIQUE NOT NULL,
    channel_compliance_profile VARCHAR(32) NOT NULL DEFAULT 'STANDARD_DIRECT',
    sticker_mount_type         VARCHAR(24) NOT NULL DEFAULT 'SINGLE_FLAT_LABEL',
    printed_sticker_qty        INT NOT NULL DEFAULT 500,
    sticker_config_json        JSONB NOT NULL DEFAULT '{}'::jsonb,
    pilot_seed_devices         JSONB NOT NULL DEFAULT '[]'::jsonb,
    pilot_seed_subnets         JSONB NOT NULL DEFAULT '[]'::jsonb,
    unique_device_count        INT NOT NULL DEFAULT 0,
    real_scan_count            INT NOT NULL DEFAULT 0,
    first_scanned_at           TIMESTAMPTZ,
    created_at                 TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS inspect_logs (
    id                VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    tenant_id         VARCHAR(36) NOT NULL REFERENCES tenants(id),
    guide_id          VARCHAR(36) NOT NULL REFERENCES product_guides(id),
    session_id        VARCHAR(64) NOT NULL,
    device_fp_hash    VARCHAR(64) NOT NULL,
    step_id           VARCHAR(64) NOT NULL,
    raw_image_key     VARCHAR(512) NOT NULL,
    verdict           VARCHAR(24) NOT NULL,
    confidence        DOUBLE PRECISION NOT NULL DEFAULT 0,
    ai_reason         TEXT,
    matched_spare_sku VARCHAR(64),
    cost_fen          INT NOT NULL DEFAULT 2,
    bound_to_voucher  BOOLEAN NOT NULL DEFAULT false,
    raw_purged        BOOLEAN NOT NULL DEFAULT false,
    purge_after       TIMESTAMPTZ NOT NULL,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_inspect_purge ON inspect_logs(raw_purged, purge_after);
CREATE INDEX IF NOT EXISTS idx_inspect_device_day ON inspect_logs(device_fp_hash, created_at);

CREATE TABLE IF NOT EXISTS vouchers (
    id                  VARCHAR(36) PRIMARY KEY DEFAULT gen_random_uuid()::text,
    voucher_no          VARCHAR(16) NOT NULL,
    tenant_id           VARCHAR(36) NOT NULL REFERENCES tenants(id),
    product_id          VARCHAR(36) NOT NULL REFERENCES products(id),
    guide_id            VARCHAR(36) NOT NULL REFERENCES product_guides(id),
    inspect_log_id      VARCHAR(36) REFERENCES inspect_logs(id),
    device_fp_hash      VARCHAR(64) NOT NULL,
    dup_claim_count     INT NOT NULL DEFAULT 0,
    voucher_type        VARCHAR(24) NOT NULL DEFAULT 'SPARE_DISPATCH',
    merchant_order_memo VARCHAR(64),
    matched_spare_sku   VARCHAR(64),
    proof_image_key     VARCHAR(512) NOT NULL,
    currency            VARCHAR(8) NOT NULL DEFAULT 'CNY',
    return_loss_avoided NUMERIC(10, 2) NOT NULL DEFAULT 0,
    spare_part_cost     NUMERIC(10, 2) NOT NULL DEFAULT 0,
    net_saved_amount    NUMERIC(10, 2) NOT NULL DEFAULT 0,
    outcome             VARCHAR(24) NOT NULL DEFAULT 'UNVERIFIED',
    hmac_sig            VARCHAR(64) NOT NULL,
    magic_token_hash    VARCHAR(64),
    magic_expires_at    TIMESTAMPTZ,
    confirmed_by        VARCHAR(64),
    confirmed_at        TIMESTAMPTZ,
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_vouchers_tenant_time ON vouchers(tenant_id, outcome, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_vouchers_tenant_code ON vouchers(tenant_id, voucher_no);
CREATE INDEX IF NOT EXISTS idx_vouchers_device_dup ON vouchers(tenant_id, device_fp_hash, created_at);

CREATE TABLE IF NOT EXISTS telemetry_events (
    id             BIGSERIAL PRIMARY KEY,
    tenant_id      VARCHAR(36) NOT NULL,
    product_id     VARCHAR(36) NOT NULL,
    guide_id       VARCHAR(36) NOT NULL,
    session_id     VARCHAR(64) NOT NULL,
    device_fp_hash VARCHAR(64) NOT NULL,
    scene          VARCHAR(32) NOT NULL,
    step_id        VARCHAR(64),
    event_type     VARCHAR(32) NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_events_funnel ON telemetry_events(tenant_id, product_id, event_type, created_at);
CREATE INDEX IF NOT EXISTS idx_events_bottleneck ON telemetry_events(guide_id, step_id, event_type);

-- View 1: Boss 3-in-1 Confirmed ROI Savings Ledger
CREATE OR REPLACE VIEW v_tenant_savings_summary AS
SELECT
    tenant_id,
    COUNT(*) FILTER (WHERE outcome = 'INTERCEPTED_RETURN') AS confirmed_intercept_orders,
    COALESCE(SUM(net_saved_amount) FILTER (WHERE outcome = 'INTERCEPTED_RETURN'), 0) AS confirmed_net_saved,
    COUNT(*) FILTER (WHERE outcome = 'SELF_FIXED_NO_PART') AS confirmed_taught_orders,
    COUNT(*) FILTER (WHERE outcome = 'UNVERIFIED') AS pending_orders
FROM vouchers
GROUP BY tenant_id;

-- View 2: R&D Step Bottleneck Friction Leaderboard
CREATE OR REPLACE VIEW v_step_bottlenecks AS
SELECT
    guide_id,
    step_id,
    COUNT(*) FILTER (WHERE event_type IN ('STEP_ENTER', 'STEP_VIEW')) AS view_count,
    COUNT(*) FILTER (WHERE event_type IN ('STUCK_CLICK', 'PHOTO_CHECK_RETRY', 'PHOTO_INSPECT_FAIL', 'VOUCHER_ISSUE')) AS friction_count
FROM telemetry_events
WHERE step_id IS NOT NULL
GROUP BY guide_id, step_id;
