-- AKKK Production PostgreSQL 16 DDL
-- Aligned with the V1.0 E5 SQLAlchemy models (18 business tables: T01-T18) in backend/app/models/db_models.py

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
    deploy_config_json  JSONB,
    policy_epoch        INTEGER NOT NULL DEFAULT 1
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
    code                VARCHAR(64) NOT NULL,
    config_json         JSONB NOT NULL,
    draft_revision      INTEGER NOT NULL DEFAULT 0,
    row_revision        INTEGER NOT NULL DEFAULT 0,
    state_event_id      VARCHAR(64),
    read_mode           VARCHAR(16) NOT NULL DEFAULT 'legacy'
);
CREATE INDEX IF NOT EXISTS ix_product_models_merchant_id ON product_models(merchant_id);
CREATE UNIQUE INDEX IF NOT EXISTS uq_product_merchant_code ON product_models(merchant_id, lower(code));

-- 4. Funnel Telemetry Events (Bot-filtered scans, completions, self-fixes, reorders)
CREATE TABLE IF NOT EXISTS telemetry_events (
    id                  BIGSERIAL PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    model_id            VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE CASCADE,
    event_type          VARCHAR(32) NOT NULL,
    fault_id            VARCHAR(64),
    device_fp_hash      VARCHAR(64),
    publication_id      VARCHAR(64),
    audience_key        VARCHAR(128),
    task_ref            VARCHAR(64),
    result_basis        VARCHAR(64),
    client_event_id     VARCHAR(128),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_telemetry_client_event UNIQUE (merchant_id, model_id, client_event_id)
);
CREATE INDEX IF NOT EXISTS ix_telemetry_events_model_id ON telemetry_events(model_id);
CREATE INDEX IF NOT EXISTS idx_telemetry_merchant_type ON telemetry_events(merchant_id, event_type, created_at);
CREATE INDEX IF NOT EXISTS idx_telemetry_merchant_fault ON telemetry_events(merchant_id, fault_id);
CREATE INDEX IF NOT EXISTS idx_telemetry_merchant_device ON telemetry_events(merchant_id, device_fp_hash);
CREATE INDEX IF NOT EXISTS idx_telemetry_pub ON telemetry_events(merchant_id, model_id, publication_id, created_at);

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
    outcome_at          TIMESTAMPTZ,
    publication_id      VARCHAR(64),
    audience_key        VARCHAR(128),
    part_ref            VARCHAR(64),
    bundle_ref          VARCHAR(64),
    policy_ref          VARCHAR(64),
    handoff_summary     TEXT,
    consent_at          TIMESTAMPTZ,
    financial_basis     JSONB,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_claim_tickets_model_id ON claim_tickets(model_id);
CREATE INDEX IF NOT EXISTS idx_claims_merchant_code ON claim_tickets(merchant_id, code);
CREATE INDEX IF NOT EXISTS idx_claims_merchant_status ON claim_tickets(merchant_id, status, created_at);
CREATE INDEX IF NOT EXISTS idx_claims_merchant_device ON claim_tickets(merchant_id, device_fp_hash, created_at);
CREATE INDEX IF NOT EXISTS idx_claims_merchant_verified_outcome ON claim_tickets(merchant_id, model_id, verified_at, outcome);

-- 6. T06 Permanent Product Entries (QR short codes, legacy aliases, channel entries)
CREATE TABLE IF NOT EXISTS product_entries (
    entry_id            VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    product_id          VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE RESTRICT,
    token_key           VARCHAR(96) UNIQUE NOT NULL,
    kind                VARCHAR(24) NOT NULL DEFAULT 'primary',
    channel_limit       VARCHAR(32),
    legacy_batch_map    JSONB,
    status              VARCHAR(16) NOT NULL DEFAULT 'reserved',
    activated_at        TIMESTAMPTZ,
    retired_at          TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_product_entries_lookup ON product_entries(merchant_id, product_id, status);

-- 7. T07 Private Immutable Source Versions
CREATE TABLE IF NOT EXISTS source_versions (
    source_version_id   VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    source_id           VARCHAR(64) NOT NULL,
    version_no          INTEGER NOT NULL DEFAULT 1,
    parent_source_id    VARCHAR(64),
    parent_version_no   INTEGER,
    blob_ref            VARCHAR(512) NOT NULL,
    digest              VARCHAR(64) NOT NULL,
    bytes               INTEGER NOT NULL,
    mime                VARCHAR(128) NOT NULL,
    original_name       VARCHAR(255) NOT NULL,
    origin              VARCHAR(24) NOT NULL DEFAULT 'upload',
    uploaded_by         VARCHAR(64) NOT NULL,
    receipt_key         VARCHAR(128) NOT NULL,
    request_digest      VARCHAR(64) NOT NULL,
    ingest_state        VARCHAR(24) NOT NULL DEFAULT 'staging',
    access_epoch        INTEGER NOT NULL DEFAULT 1,
    blocked_at          TIMESTAMPTZ,
    purge_after         TIMESTAMPTZ,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_source_versions_family_ver UNIQUE (merchant_id, source_id, version_no),
    CONSTRAINT uq_source_versions_receipt UNIQUE (merchant_id, receipt_key)
);
CREATE INDEX IF NOT EXISTS idx_source_versions_digest ON source_versions(merchant_id, digest, bytes);
CREATE INDEX IF NOT EXISTS idx_source_versions_state ON source_versions(merchant_id, ingest_state, created_at);

-- 8. T08 Source Bindings & Append-Only Purpose Grant/Revoke Revisions
CREATE TABLE IF NOT EXISTS source_bindings (
    id                  VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    binding_id          VARCHAR(64) NOT NULL,
    grant_rev           INTEGER NOT NULL DEFAULT 1,
    source_id           VARCHAR(64) NOT NULL,
    version_no          INTEGER NOT NULL,
    product_id          VARCHAR(64) REFERENCES product_models(id) ON DELETE RESTRICT,
    context_key         VARCHAR(64) NOT NULL DEFAULT 'inbox',
    purpose_tags        JSONB NOT NULL DEFAULT '[]'::jsonb,
    redaction_state     VARCHAR(24) NOT NULL DEFAULT 'not_applicable',
    ai_allowed          BOOLEAN NOT NULL DEFAULT FALSE,
    rights              JSONB NOT NULL DEFAULT '[]'::jsonb,
    allowed_channels    JSONB NOT NULL DEFAULT '[]'::jsonb,
    allowed_locales     JSONB NOT NULL DEFAULT '[]'::jsonb,
    valid_from          TIMESTAMPTZ,
    valid_until         TIMESTAMPTZ,
    grantor_account     VARCHAR(64),
    decision            VARCHAR(24) NOT NULL DEFAULT 'grant',
    reason              TEXT,
    request_key         VARCHAR(128) NOT NULL,
    request_digest      VARCHAR(64) NOT NULL,
    permitted_ranges    JSONB,
    allowed_run_id      VARCHAR(64),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_source_bindings_rev UNIQUE (merchant_id, binding_id, grant_rev),
    CONSTRAINT uq_source_bindings_product_rev UNIQUE (merchant_id, product_id, binding_id, grant_rev),
    CONSTRAINT uq_source_bindings_request_key UNIQUE (merchant_id, request_key),
    CONSTRAINT fk_source_bindings_version FOREIGN KEY (merchant_id, source_id, version_no)
        REFERENCES source_versions(merchant_id, source_id, version_no) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_source_bindings_source ON source_bindings(merchant_id, source_id, version_no, product_id);
CREATE INDEX IF NOT EXISTS idx_source_bindings_ctx ON source_bindings(merchant_id, product_id, context_key, grant_rev);

-- 9. T10 Profile Items (Stable Object Identity & Draft Head Pointer)
CREATE TABLE IF NOT EXISTS profile_items (
    item_id             VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    product_id          VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE RESTRICT,
    item_kind           VARCHAR(32) NOT NULL,
    owner_item_id       VARCHAR(64),
    stable_key          VARCHAR(96) NOT NULL,
    head_rev            INTEGER NOT NULL DEFAULT 0,
    archived_at         TIMESTAMPTZ,
    created_by          VARCHAR(64) NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_profile_items_scope UNIQUE (merchant_id, product_id, item_id),
    CONSTRAINT uq_profile_items_stable UNIQUE (merchant_id, product_id, item_kind, stable_key)
);
CREATE INDEX IF NOT EXISTS idx_profile_items_kind ON profile_items(merchant_id, product_id, item_kind, archived_at);
CREATE INDEX IF NOT EXISTS idx_profile_items_owner ON profile_items(merchant_id, product_id, owner_item_id);

-- 10. T11 Immutable Item Revisions
CREATE TABLE IF NOT EXISTS item_revisions (
    id                  VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    product_id          VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE RESTRICT,
    item_id             VARCHAR(64) NOT NULL,
    rev                 INTEGER NOT NULL,
    prev_rev            INTEGER,
    schema_version      INTEGER NOT NULL DEFAULT 1,
    payload             JSONB NOT NULL DEFAULT '{}'::jsonb,
    field_state         JSONB NOT NULL DEFAULT '{}'::jsonb,
    changed_paths       JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_locale       VARCHAR(16) NOT NULL DEFAULT 'zh',
    change_id           VARCHAR(64) NOT NULL,
    request_key         VARCHAR(128),
    request_digest      VARCHAR(64) NOT NULL,
    edited_by           VARCHAR(64) NOT NULL,
    origin              VARCHAR(24) NOT NULL DEFAULT 'manual',
    reason              TEXT,
    draft_revision      INTEGER NOT NULL DEFAULT 1,
    origin_binding_id   VARCHAR(64),
    origin_grant_rev    INTEGER,
    copy_binding_id     VARCHAR(64),
    copy_grant_rev      INTEGER,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_item_revisions_ver UNIQUE (merchant_id, product_id, item_id, rev),
    CONSTRAINT uq_item_revisions_request_key UNIQUE (merchant_id, product_id, request_key),
    CONSTRAINT fk_item_revisions_item FOREIGN KEY (merchant_id, product_id, item_id)
        REFERENCES profile_items(merchant_id, product_id, item_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_item_revisions_draft ON item_revisions(merchant_id, product_id, draft_revision);
CREATE INDEX IF NOT EXISTS idx_item_revisions_change ON item_revisions(merchant_id, product_id, change_id);
CREATE INDEX IF NOT EXISTS idx_item_revisions_origin_bnd ON item_revisions(merchant_id, product_id, origin_binding_id, origin_grant_rev);
CREATE INDEX IF NOT EXISTS idx_item_revisions_copy_bnd ON item_revisions(merchant_id, product_id, copy_binding_id, copy_grant_rev);

-- 11. T12 Versioned Revision Refs (Dependencies & Navigation)
CREATE TABLE IF NOT EXISTS revision_refs (
    id                  VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    product_id          VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE RESTRICT,
    from_id             VARCHAR(64) NOT NULL,
    from_rev            INTEGER NOT NULL,
    slot                VARCHAR(48) NOT NULL,
    edge_id             VARCHAR(64) NOT NULL,
    target_id           VARCHAR(64) NOT NULL,
    target_rev          INTEGER,
    role                VARCHAR(24) NOT NULL DEFAULT 'dependency',
    position            INTEGER NOT NULL DEFAULT 0,
    attrs               JSONB NOT NULL DEFAULT '{}'::jsonb,
    used_fields         JSONB NOT NULL DEFAULT '[]'::jsonb,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_revision_refs_edge UNIQUE (merchant_id, product_id, from_id, from_rev, slot, edge_id),
    CONSTRAINT uq_revision_refs_pos UNIQUE (merchant_id, product_id, from_id, from_rev, slot, position),
    CONSTRAINT fk_revision_refs_from FOREIGN KEY (merchant_id, product_id, from_id, from_rev)
        REFERENCES item_revisions(merchant_id, product_id, item_id, rev) ON DELETE RESTRICT,
    CONSTRAINT fk_revision_refs_target_item FOREIGN KEY (merchant_id, product_id, target_id)
        REFERENCES profile_items(merchant_id, product_id, item_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_revision_refs_target ON revision_refs(merchant_id, product_id, target_id, target_rev, role);

-- 12. T13 Evidence Links (Field/Member-Level Immutable Provenance)
CREATE TABLE IF NOT EXISTS evidence_links (
    evidence_id         VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    product_id          VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE RESTRICT,
    item_id             VARCHAR(64) NOT NULL,
    rev                 INTEGER NOT NULL,
    field_code          VARCHAR(32) NOT NULL,
    member_key          VARCHAR(96) NOT NULL DEFAULT 'root',
    binding_id          VARCHAR(64),
    grant_rev           INTEGER,
    locator             JSONB,
    excerpt             TEXT,
    statement           TEXT,
    source_role         VARCHAR(32) NOT NULL DEFAULT 'manufacturer_doc',
    originator          VARCHAR(128),
    recorded_by         VARCHAR(64) NOT NULL,
    provided_at         TIMESTAMPTZ,
    run_id              VARCHAR(64),
    chunk_key           VARCHAR(64),
    stance              VARCHAR(16) NOT NULL DEFAULT 'support',
    scope_note          TEXT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_evidence_links_scope UNIQUE (merchant_id, product_id, evidence_id),
    CONSTRAINT fk_evidence_links_rev FOREIGN KEY (merchant_id, product_id, item_id, rev)
        REFERENCES item_revisions(merchant_id, product_id, item_id, rev) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_evidence_links_target ON evidence_links(merchant_id, product_id, item_id, rev, field_code, member_key);
CREATE INDEX IF NOT EXISTS idx_evidence_links_binding ON evidence_links(merchant_id, binding_id, grant_rev);

-- 13. T14 Review Decisions (Per-Field, Per-Member, Per-Duty Approvals)
CREATE TABLE IF NOT EXISTS review_decisions (
    decision_id         VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    product_id          VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE RESTRICT,
    item_id             VARCHAR(64) NOT NULL,
    rev                 INTEGER NOT NULL,
    field_code          VARCHAR(32) NOT NULL,
    member_key          VARCHAR(96) NOT NULL DEFAULT 'root',
    duty                VARCHAR(24) NOT NULL,
    round_no            INTEGER NOT NULL DEFAULT 1,
    action              VARCHAR(24) NOT NULL,
    basis_key           VARCHAR(64) NOT NULL,
    evidence_set        JSONB NOT NULL DEFAULT '[]'::jsonb,
    business_person     VARCHAR(128) NOT NULL,
    authority_ref       VARCHAR(256),
    recorded_by         VARCHAR(64) NOT NULL,
    decision_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    recorded_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reason              TEXT,
    supersedes_id       VARCHAR(64),
    carried_from_id     VARCHAR(64),
    request_key         VARCHAR(128),
    request_digest      VARCHAR(64) NOT NULL,
    group_id            VARCHAR(64) NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_review_decisions_round UNIQUE (merchant_id, product_id, item_id, rev, field_code, member_key, duty, round_no),
    CONSTRAINT uq_review_decisions_request_key UNIQUE (merchant_id, product_id, request_key),
    CONSTRAINT fk_review_decisions_rev FOREIGN KEY (merchant_id, product_id, item_id, rev)
        REFERENCES item_revisions(merchant_id, product_id, item_id, rev) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_review_decisions_lookup ON review_decisions(merchant_id, product_id, item_id, rev, field_code, member_key, duty, round_no);
CREATE INDEX IF NOT EXISTS idx_review_decisions_supersedes ON review_decisions(merchant_id, product_id, supersedes_id);
CREATE INDEX IF NOT EXISTS idx_review_decisions_carried ON review_decisions(merchant_id, product_id, carried_from_id);
CREATE INDEX IF NOT EXISTS idx_review_decisions_group ON review_decisions(merchant_id, product_id, group_id);

-- 14. T15 Frozen Release Snapshots (Non-Public Candidate)
CREATE TABLE IF NOT EXISTS release_snapshots (
    snapshot_id         VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    product_id          VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE RESTRICT,
    base_event_id       VARCHAR(64),
    base_release_id     VARCHAR(64),
    built_at_revision   INTEGER NOT NULL DEFAULT 0,
    scope_plan          JSONB NOT NULL DEFAULT '{}'::jsonb,
    expected_heads      JSONB NOT NULL DEFAULT '{}'::jsonb,
    policy_epoch        INTEGER NOT NULL DEFAULT 1,
    rules_version       INTEGER NOT NULL DEFAULT 1,
    renderer_version    VARCHAR(32) NOT NULL DEFAULT 'v1',
    manifest_digest     VARCHAR(64) NOT NULL,
    public_bundle       JSONB NOT NULL DEFAULT '{}'::jsonb,
    routing_bundle      JSONB NOT NULL DEFAULT '{}'::jsonb,
    media_manifest      JSONB NOT NULL DEFAULT '{}'::jsonb,
    permit_manifest     JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_by          VARCHAR(64) NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at          TIMESTAMPTZ NOT NULL,
    request_key         VARCHAR(128) NOT NULL,
    request_digest      VARCHAR(64) NOT NULL,
    CONSTRAINT uq_release_snapshots_scope UNIQUE (merchant_id, product_id, snapshot_id),
    CONSTRAINT uq_release_snapshots_request_key UNIQUE (merchant_id, product_id, request_key)
);
CREATE INDEX IF NOT EXISTS idx_release_snapshots_base ON release_snapshots(merchant_id, product_id, base_event_id, created_at);

-- 15. T16 Frozen Release Members (Per-Audience Object Version Lock)
CREATE TABLE IF NOT EXISTS release_members (
    id                  VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    product_id          VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE RESTRICT,
    snapshot_id         VARCHAR(64) NOT NULL,
    audience_key        VARCHAR(128) NOT NULL,
    item_id             VARCHAR(64) NOT NULL,
    rev                 INTEGER NOT NULL,
    use_mask            VARCHAR(64) NOT NULL DEFAULT 'public_view',
    origin              VARCHAR(24) NOT NULL DEFAULT 'new',
    decision_ids        JSONB NOT NULL DEFAULT '[]'::jsonb,
    binding_refs        JSONB NOT NULL DEFAULT '[]'::jsonb,
    basis_digest        VARCHAR(64) NOT NULL,
    interaction_key     VARCHAR(96),
    CONSTRAINT uq_release_members_slice_item UNIQUE (merchant_id, product_id, snapshot_id, audience_key, item_id),
    CONSTRAINT fk_release_members_snapshot FOREIGN KEY (merchant_id, product_id, snapshot_id)
        REFERENCES release_snapshots(merchant_id, product_id, snapshot_id) ON DELETE RESTRICT,
    CONSTRAINT fk_release_members_item_rev FOREIGN KEY (merchant_id, product_id, item_id, rev)
        REFERENCES item_revisions(merchant_id, product_id, item_id, rev) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_release_members_item ON release_members(merchant_id, product_id, item_id, rev, snapshot_id);
CREATE INDEX IF NOT EXISTS idx_release_members_interaction ON release_members(merchant_id, product_id, snapshot_id, audience_key, interaction_key);

-- 16. T17 Release Checks (Auto, Human Trial & Sample Sticker)
CREATE TABLE IF NOT EXISTS release_checks (
    check_id            VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    product_id          VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE RESTRICT,
    snapshot_id         VARCHAR(64) NOT NULL,
    manifest_digest     VARCHAR(64) NOT NULL,
    audience_key        VARCHAR(128) NOT NULL,
    case_key            VARCHAR(96) NOT NULL,
    executor_kind       VARCHAR(24) NOT NULL,
    actor_id            VARCHAR(64) NOT NULL,
    result              VARCHAR(16) NOT NULL,
    observed            JSONB NOT NULL DEFAULT '{}'::jsonb,
    checked_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    rules_version       INTEGER NOT NULL DEFAULT 1,
    request_key         VARCHAR(128) NOT NULL,
    request_digest      VARCHAR(64) NOT NULL,
    reused_check_id     VARCHAR(64),
    CONSTRAINT uq_release_checks_request_key UNIQUE (merchant_id, product_id, snapshot_id, request_key),
    CONSTRAINT fk_release_checks_snapshot FOREIGN KEY (merchant_id, product_id, snapshot_id)
        REFERENCES release_snapshots(merchant_id, product_id, snapshot_id) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_release_checks_lookup ON release_checks(merchant_id, product_id, snapshot_id, audience_key, case_key, checked_at);

-- 17. T18 Publications (Append-Only Authorize & Emergency Suspend Ledger)
CREATE TABLE IF NOT EXISTS publications (
    event_id            VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    product_id          VARCHAR(64) NOT NULL REFERENCES product_models(id) ON DELETE RESTRICT,
    action              VARCHAR(24) NOT NULL,
    release_no          INTEGER,
    snapshot_id         VARCHAR(64),
    previous_event_id   VARCHAR(64),
    previous_release_id VARCHAR(64),
    operator_id         VARCHAR(64) NOT NULL,
    authorized_name     VARCHAR(128),
    authorization_ref   VARCHAR(256),
    statement_version   VARCHAR(64),
    agreed              BOOLEAN NOT NULL DEFAULT FALSE,
    manifest_digest     VARCHAR(64),
    check_ids           JSONB NOT NULL DEFAULT '[]'::jsonb,
    occurred_at         TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    reason              TEXT,
    request_key         VARCHAR(128) NOT NULL,
    request_digest      VARCHAR(64) NOT NULL,
    CONSTRAINT uq_publications_request_key UNIQUE (merchant_id, product_id, request_key),
    CONSTRAINT uq_publications_release_no UNIQUE (merchant_id, product_id, release_no)
);
CREATE INDEX IF NOT EXISTS idx_publications_snapshot ON publications(merchant_id, product_id, snapshot_id);

-- 18. T09 Extraction Chunks (Segmented AI Extraction, Coverage, Budget & Coach State)
CREATE TABLE IF NOT EXISTS extraction_chunks (
    id                  VARCHAR(64) PRIMARY KEY,
    merchant_id         VARCHAR(64) NOT NULL REFERENCES merchants(id) ON DELETE CASCADE,
    run_id              VARCHAR(64) NOT NULL,
    chunk_key           VARCHAR(64) NOT NULL,
    stage               VARCHAR(24) NOT NULL DEFAULT 'extract',
    binding_id          VARCHAR(64) NOT NULL,
    grant_rev           INTEGER NOT NULL,
    product_id          VARCHAR(64),
    origin_unit         VARCHAR(16) NOT NULL DEFAULT 'char',
    planned_range       JSONB NOT NULL DEFAULT '{}'::jsonb,
    actual_ranges       JSONB NOT NULL DEFAULT '[]'::jsonb,
    source_extent       JSONB NOT NULL DEFAULT '{}'::jsonb,
    extractor_version   VARCHAR(32) NOT NULL DEFAULT 'e5-rule-v1',
    prompt_version      VARCHAR(32) NOT NULL DEFAULT 'e5-prompt-v1',
    schema_version      VARCHAR(16) NOT NULL DEFAULT '1.0',
    policy_version      VARCHAR(16) NOT NULL DEFAULT '1.0',
    provider            VARCHAR(32) NOT NULL DEFAULT 'local_rule',
    requested_model     VARCHAR(64),
    resolved_model      VARCHAR(64),
    mode                VARCHAR(24) NOT NULL DEFAULT 'offline_rule',
    base_heads          JSONB NOT NULL DEFAULT '{}'::jsonb,
    input_refs          JSONB NOT NULL DEFAULT '[]'::jsonb,
    input_manifest      JSONB,
    request_digest      VARCHAR(64) NOT NULL,
    state               VARCHAR(24) NOT NULL DEFAULT 'pending',
    attempt             INTEGER NOT NULL DEFAULT 0,
    lease_until         TIMESTAMPTZ,
    error_code          VARCHAR(64),
    result_payload      JSONB,
    result_ref          VARCHAR(256),
    result_digest       VARCHAR(64),
    usage               JSONB NOT NULL DEFAULT '{}'::jsonb,
    attempt_log         JSONB NOT NULL DEFAULT '[]'::jsonb,
    trace_id            VARCHAR(64),
    created_by          VARCHAR(64) NOT NULL,
    expires_at          TIMESTAMPTZ NOT NULL,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_extraction_chunks_key UNIQUE (merchant_id, run_id, chunk_key),
    CONSTRAINT fk_extraction_chunks_binding FOREIGN KEY (merchant_id, binding_id, grant_rev)
        REFERENCES source_bindings(merchant_id, binding_id, grant_rev) ON DELETE RESTRICT
);
CREATE INDEX IF NOT EXISTS idx_extraction_chunks_lease ON extraction_chunks(merchant_id, state, lease_until);
CREATE INDEX IF NOT EXISTS idx_extraction_chunks_binding ON extraction_chunks(merchant_id, binding_id, grant_rev, run_id);
