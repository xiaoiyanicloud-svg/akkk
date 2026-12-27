from __future__ import annotations

from datetime import datetime, timezone
import uuid
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, ForeignKeyConstraint, Index, Integer, JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Merchant(Base):
    __tablename__ = "merchants"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    unit_save_cost: Mapped[float] = mapped_column(Float, nullable=False, default=300.0)
    currency: Mapped[str] = mapped_column(String(8), nullable=False, default="CNY")
    cross_border_mode: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    notify_webhook_url: Mapped[str | None] = mapped_column(String(512))
    contact_wechat: Mapped[str | None] = mapped_column(String(64))
    deploy_config_json: Mapped[dict | None] = mapped_column(JSON)
    policy_epoch: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class MerchantUser(Base):
    __tablename__ = "merchant_users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    username: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(16), nullable=False, default="cs")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class ProductModel(Base):
    __tablename__ = "product_models"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    config_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    draft_revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    row_revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    state_event_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    read_mode: Mapped[str] = mapped_column(String(16), nullable=False, default="legacy")


class TelemetryEvent(Base):
    __tablename__ = "telemetry_events"
    __table_args__ = (
        Index("idx_telemetry_merchant_type", "merchant_id", "event_type", "created_at"),
        Index("idx_telemetry_merchant_fault", "merchant_id", "fault_id"),
        Index("idx_telemetry_merchant_device", "merchant_id", "device_fp_hash"),
        Index("idx_telemetry_pub", "merchant_id", "model_id", "publication_id", "created_at"),
        UniqueConstraint("merchant_id", "model_id", "client_event_id", name="uq_telemetry_client_event"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    fault_id: Mapped[str | None] = mapped_column(String(64))
    device_fp_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    publication_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    audience_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    task_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    result_basis: Mapped[str | None] = mapped_column(String(64), nullable=True)
    client_event_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class ClaimTicket(Base):
    __tablename__ = "claim_tickets"
    __table_args__ = (
        Index("idx_claims_merchant_code", "merchant_id", "code"),
        Index("idx_claims_merchant_status", "merchant_id", "status", "created_at"),
        Index("idx_claims_merchant_device", "merchant_id", "device_fp_hash", "created_at"),
        Index("idx_claims_merchant_verified_outcome", "merchant_id", "model_id", "verified_at", "outcome"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False, index=True)
    part_name: Mapped[str] = mapped_column(String(128), nullable=False)
    fault_trace: Mapped[str | None] = mapped_column(String(256))
    photo_url: Mapped[str] = mapped_column(String(512), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="PENDING")
    remark: Mapped[str | None] = mapped_column(Text)
    ai_audit_note: Mapped[str | None] = mapped_column(Text)
    verified_by: Mapped[str | None] = mapped_column(String(64))
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    device_fp_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    spare_part_cost: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    return_loss_avoided: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    outcome: Mapped[str] = mapped_column(String(32), nullable=False, default="UNVERIFIED")
    outcome_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    publication_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    audience_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    part_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    bundle_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    policy_ref: Mapped[str | None] = mapped_column(String(64), nullable=True)
    handoff_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    consent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    financial_basis: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


# --- E1 Business Tables (5 -> 8): T06 Product Entries, T07 Source Versions, T08 Source Bindings ---


class ProductEntry(Base):
    """T06: Permanent QR / short-code / legacy alias entry bound to a single merchant product."""

    __tablename__ = "product_entries"
    __table_args__ = (
        Index("idx_product_entries_lookup", "merchant_id", "product_id", "status"),
    )

    entry_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    token_key: Mapped[str] = mapped_column(String(96), unique=True, nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(24), nullable=False, default="primary")  # primary|legacy_alias|channel
    channel_limit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    legacy_batch_map: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="reserved")  # reserved|active|retired
    activated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    retired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class SourceVersion(Base):
    """T07: Immutable private source file version (can exist prior to product assignment)."""

    __tablename__ = "source_versions"
    __table_args__ = (
        UniqueConstraint("merchant_id", "source_id", "version_no", name="uq_source_versions_family_ver"),
        UniqueConstraint("merchant_id", "receipt_key", name="uq_source_versions_receipt"),
        Index("idx_source_versions_digest", "merchant_id", "digest", "bytes"),
        Index("idx_source_versions_state", "merchant_id", "ingest_state", "created_at"),
    )

    source_version_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    source_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    version_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    parent_source_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    parent_version_no: Mapped[int | None] = mapped_column(Integer, nullable=True)
    blob_ref: Mapped[str] = mapped_column(String(512), nullable=False)
    digest: Mapped[str] = mapped_column(String(64), nullable=False)
    bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    mime: Mapped[str] = mapped_column(String(128), nullable=False)
    original_name: Mapped[str] = mapped_column(String(255), nullable=False)
    origin: Mapped[str] = mapped_column(String(24), nullable=False, default="upload")  # upload|paste|derived|migration
    uploaded_by: Mapped[str] = mapped_column(String(64), nullable=False)
    receipt_key: Mapped[str] = mapped_column(String(128), nullable=False)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    ingest_state: Mapped[str] = mapped_column(String(24), nullable=False, default="staging")  # staging|ready|quarantined|purged
    access_epoch: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    blocked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    purge_after: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class SourceBinding(Base):
    """T08: Append-only product assignment and per-purpose usage grant/revoke revisions."""

    __tablename__ = "source_bindings"
    __table_args__ = (
        UniqueConstraint("merchant_id", "binding_id", "grant_rev", name="uq_source_bindings_rev"),
        UniqueConstraint("merchant_id", "product_id", "binding_id", "grant_rev", name="uq_source_bindings_product_rev"),
        UniqueConstraint("merchant_id", "request_key", name="uq_source_bindings_request_key"),
        ForeignKeyConstraint(
            ["merchant_id", "source_id", "version_no"],
            ["source_versions.merchant_id", "source_versions.source_id", "source_versions.version_no"],
            name="fk_source_bindings_version",
            ondelete="RESTRICT",
        ),
        Index("idx_source_bindings_source", "merchant_id", "source_id", "version_no", "product_id"),
        Index("idx_source_bindings_ctx", "merchant_id", "product_id", "context_key", "grant_rev"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    binding_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    grant_rev: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    source_id: Mapped[str] = mapped_column(String(64), nullable=False)
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    product_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    context_key: Mapped[str] = mapped_column(String(64), nullable=False, default="inbox")
    purpose_tags: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    redaction_state: Mapped[str] = mapped_column(String(24), nullable=False, default="not_applicable")
    ai_allowed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    rights: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    allowed_channels: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    allowed_locales: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    valid_from: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    valid_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    grantor_account: Mapped[str | None] = mapped_column(String(64), nullable=True)
    decision: Mapped[str] = mapped_column(String(24), nullable=False, default="grant")  # grant|restrict|revoke
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_key: Mapped[str] = mapped_column(String(128), nullable=False)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    permitted_ranges: Mapped[dict | list | None] = mapped_column(JSON, nullable=True)
    allowed_run_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


# --- E5 Business Table (17 -> 18): T09 Extraction Chunks & Guided Onboarding ---


class ExtractionChunk(Base):
    """T09: Persisted extraction chunk progress, coverage, usage, and bounded candidate results."""

    __tablename__ = "extraction_chunks"
    __table_args__ = (
        UniqueConstraint("merchant_id", "run_id", "chunk_key", name="uq_extraction_chunks_key"),
        ForeignKeyConstraint(
            ["merchant_id", "binding_id", "grant_rev"],
            ["source_bindings.merchant_id", "source_bindings.binding_id", "source_bindings.grant_rev"],
            name="fk_extraction_chunks_binding",
            ondelete="RESTRICT",
        ),
        Index("idx_extraction_chunks_lease", "merchant_id", "state", "lease_until"),
        Index("idx_extraction_chunks_binding", "merchant_id", "binding_id", "grant_rev", "run_id"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    run_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    chunk_key: Mapped[str] = mapped_column(String(64), nullable=False)
    stage: Mapped[str] = mapped_column(String(24), nullable=False, default="extract")  # probe|extract|organize
    binding_id: Mapped[str] = mapped_column(String(64), nullable=False)
    grant_rev: Mapped[int] = mapped_column(Integer, nullable=False)
    product_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    origin_unit: Mapped[str] = mapped_column(String(16), nullable=False, default="char")  # char|page|image|row|ms
    planned_range: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    actual_ranges: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    source_extent: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    extractor_version: Mapped[str] = mapped_column(String(32), nullable=False, default="e5-rule-v1")
    prompt_version: Mapped[str] = mapped_column(String(32), nullable=False, default="e5-prompt-v1")
    schema_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1.0")
    policy_version: Mapped[str] = mapped_column(String(16), nullable=False, default="1.0")
    provider: Mapped[str] = mapped_column(String(32), nullable=False, default="local_rule")
    requested_model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    resolved_model: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mode: Mapped[str] = mapped_column(String(24), nullable=False, default="offline_rule")  # offline_rule|mock_llm|live_llm
    base_heads: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    input_refs: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    input_manifest: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    state: Mapped[str] = mapped_column(String(24), nullable=False, default="pending")  # pending|leased|succeeded|partial|failed|cancelled|revoked
    attempt: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    lease_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    result_payload: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    result_ref: Mapped[str | None] = mapped_column(String(256), nullable=True)
    result_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    usage: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    attempt_log: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    trace_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


# --- E2 Business Tables (8 -> 13): T10-T14 Private Knowledge Archive, Evidence & Decisions ---


class ProfileItem(Base):
    """T10: Stable business object identity and mutable head_rev pointer to T11."""

    __tablename__ = "profile_items"
    __table_args__ = (
        UniqueConstraint("merchant_id", "product_id", "item_id", name="uq_profile_items_scope"),
        UniqueConstraint("merchant_id", "product_id", "item_kind", "stable_key", name="uq_profile_items_stable"),
        Index("idx_profile_items_kind", "merchant_id", "product_id", "item_kind", "archived_at"),
        Index("idx_profile_items_owner", "merchant_id", "product_id", "owner_item_id"),
    )

    item_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    item_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    owner_item_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    stable_key: Mapped[str] = mapped_column(String(96), nullable=False)
    head_rev: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class ItemRevision(Base):
    """T11: Immutable append-only revision of a T10 profile item."""

    __tablename__ = "item_revisions"
    __table_args__ = (
        UniqueConstraint("merchant_id", "product_id", "item_id", "rev", name="uq_item_revisions_ver"),
        UniqueConstraint("merchant_id", "product_id", "request_key", name="uq_item_revisions_request_key"),
        ForeignKeyConstraint(
            ["merchant_id", "product_id", "item_id"],
            ["profile_items.merchant_id", "profile_items.product_id", "profile_items.item_id"],
            name="fk_item_revisions_item",
            ondelete="RESTRICT",
        ),
        Index("idx_item_revisions_draft", "merchant_id", "product_id", "draft_revision"),
        Index("idx_item_revisions_change", "merchant_id", "product_id", "change_id"),
        Index("idx_item_revisions_origin_bnd", "merchant_id", "product_id", "origin_binding_id", "origin_grant_rev"),
        Index("idx_item_revisions_copy_bnd", "merchant_id", "product_id", "copy_binding_id", "copy_grant_rev"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=False
    )
    item_id: Mapped[str] = mapped_column(String(64), nullable=False)
    rev: Mapped[int] = mapped_column(Integer, nullable=False)
    prev_rev: Mapped[int | None] = mapped_column(Integer, nullable=True)
    schema_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    field_state: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    changed_paths: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    source_locale: Mapped[str] = mapped_column(String(16), nullable=False, default="zh")
    change_id: Mapped[str] = mapped_column(String(64), nullable=False)
    request_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    edited_by: Mapped[str] = mapped_column(String(64), nullable=False)
    origin: Mapped[str] = mapped_column(String(24), nullable=False, default="manual")
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    draft_revision: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    origin_binding_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    origin_grant_rev: Mapped[int | None] = mapped_column(Integer, nullable=True)
    copy_binding_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    copy_grant_rev: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class RevisionRef(Base):
    """T12: Versioned dependency and navigation edges between T11 revisions / T10 items."""

    __tablename__ = "revision_refs"
    __table_args__ = (
        UniqueConstraint("merchant_id", "product_id", "from_id", "from_rev", "slot", "edge_id", name="uq_revision_refs_edge"),
        UniqueConstraint("merchant_id", "product_id", "from_id", "from_rev", "slot", "position", name="uq_revision_refs_pos"),
        ForeignKeyConstraint(
            ["merchant_id", "product_id", "from_id", "from_rev"],
            ["item_revisions.merchant_id", "item_revisions.product_id", "item_revisions.item_id", "item_revisions.rev"],
            name="fk_revision_refs_from",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "product_id", "target_id"],
            ["profile_items.merchant_id", "profile_items.product_id", "profile_items.item_id"],
            name="fk_revision_refs_target_item",
            ondelete="RESTRICT",
        ),
        Index("idx_revision_refs_target", "merchant_id", "product_id", "target_id", "target_rev", "role"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=False
    )
    from_id: Mapped[str] = mapped_column(String(64), nullable=False)
    from_rev: Mapped[int] = mapped_column(Integer, nullable=False)
    slot: Mapped[str] = mapped_column(String(48), nullable=False)
    edge_id: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[str] = mapped_column(String(64), nullable=False)
    target_rev: Mapped[int | None] = mapped_column(Integer, nullable=True)
    role: Mapped[str] = mapped_column(String(24), nullable=False, default="dependency")  # dependency|navigation
    position: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    attrs: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    used_fields: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class EvidenceLink(Base):
    """T13: Field/member-level immutable evidence anchored to a specific T11 revision."""

    __tablename__ = "evidence_links"
    __table_args__ = (
        UniqueConstraint("merchant_id", "product_id", "evidence_id", name="uq_evidence_links_scope"),
        ForeignKeyConstraint(
            ["merchant_id", "product_id", "item_id", "rev"],
            ["item_revisions.merchant_id", "item_revisions.product_id", "item_revisions.item_id", "item_revisions.rev"],
            name="fk_evidence_links_rev",
            ondelete="RESTRICT",
        ),
        Index("idx_evidence_links_target", "merchant_id", "product_id", "item_id", "rev", "field_code", "member_key"),
        Index("idx_evidence_links_binding", "merchant_id", "binding_id", "grant_rev"),
    )

    evidence_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=False
    )
    item_id: Mapped[str] = mapped_column(String(64), nullable=False)
    rev: Mapped[int] = mapped_column(Integer, nullable=False)
    field_code: Mapped[str] = mapped_column(String(32), nullable=False)
    member_key: Mapped[str] = mapped_column(String(96), nullable=False, default="root")
    binding_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    grant_rev: Mapped[int | None] = mapped_column(Integer, nullable=True)
    locator: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    statement: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_role: Mapped[str] = mapped_column(String(32), nullable=False, default="manufacturer_doc")
    originator: Mapped[str | None] = mapped_column(String(128), nullable=True)
    recorded_by: Mapped[str] = mapped_column(String(64), nullable=False)
    provided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    run_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    chunk_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    stance: Mapped[str] = mapped_column(String(16), nullable=False, default="support")  # support|challenge
    scope_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


class ReviewDecision(Base):
    """T14: Append-only per-field, per-member, per-duty manufacturer review decisions."""

    __tablename__ = "review_decisions"
    __table_args__ = (
        UniqueConstraint(
            "merchant_id", "product_id", "item_id", "rev", "field_code", "member_key", "duty", "round_no",
            name="uq_review_decisions_round",
        ),
        UniqueConstraint("merchant_id", "product_id", "request_key", name="uq_review_decisions_request_key"),
        ForeignKeyConstraint(
            ["merchant_id", "product_id", "item_id", "rev"],
            ["item_revisions.merchant_id", "item_revisions.product_id", "item_revisions.item_id", "item_revisions.rev"],
            name="fk_review_decisions_rev",
            ondelete="RESTRICT",
        ),
        Index(
            "idx_review_decisions_lookup",
            "merchant_id", "product_id", "item_id", "rev", "field_code", "member_key", "duty", "round_no",
        ),
        Index("idx_review_decisions_supersedes", "merchant_id", "product_id", "supersedes_id"),
        Index("idx_review_decisions_carried", "merchant_id", "product_id", "carried_from_id"),
        Index("idx_review_decisions_group", "merchant_id", "product_id", "group_id"),
    )

    decision_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=False
    )
    item_id: Mapped[str] = mapped_column(String(64), nullable=False)
    rev: Mapped[int] = mapped_column(Integer, nullable=False)
    field_code: Mapped[str] = mapped_column(String(32), nullable=False)
    member_key: Mapped[str] = mapped_column(String(96), nullable=False, default="root")
    duty: Mapped[str] = mapped_column(String(24), nullable=False)  # tech|warehouse|after_sales|ops|owner_auth
    round_no: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    action: Mapped[str] = mapped_column(String(24), nullable=False)  # pending|approve|reject|conflict|withdraw
    basis_key: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_set: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    business_person: Mapped[str] = mapped_column(String(128), nullable=False)
    authority_ref: Mapped[str | None] = mapped_column(String(256), nullable=True)
    recorded_by: Mapped[str] = mapped_column(String(64), nullable=False)
    decision_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    supersedes_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    carried_from_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    request_key: Mapped[str | None] = mapped_column(String(128), nullable=True)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    group_id: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)


# --- E3 Business Tables (13 -> 17): T15-T18 Release Snapshots, Members, Checks & Publications ---


class ReleaseSnapshot(Base):
    """T15: Frozen, non-public candidate snapshot built from exact revisions and rules."""

    __tablename__ = "release_snapshots"
    __table_args__ = (
        UniqueConstraint("merchant_id", "product_id", "snapshot_id", name="uq_release_snapshots_scope"),
        UniqueConstraint("merchant_id", "product_id", "request_key", name="uq_release_snapshots_request_key"),
        Index("idx_release_snapshots_base", "merchant_id", "product_id", "base_event_id", "created_at"),
    )

    snapshot_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=False
    )
    base_event_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    base_release_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    built_at_revision: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    scope_plan: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    expected_heads: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    policy_epoch: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    rules_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    renderer_version: Mapped[str] = mapped_column(String(32), nullable=False, default="v1")
    manifest_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    public_bundle: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    routing_bundle: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    media_manifest: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    permit_manifest: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_by: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    request_key: Mapped[str] = mapped_column(String(128), nullable=False)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)


class ReleaseMember(Base):
    """T16: Frozen per-audience object member list for impact reverse lookup."""

    __tablename__ = "release_members"
    __table_args__ = (
        UniqueConstraint(
            "merchant_id", "product_id", "snapshot_id", "audience_key", "item_id",
            name="uq_release_members_slice_item",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "product_id", "snapshot_id"],
            ["release_snapshots.merchant_id", "release_snapshots.product_id", "release_snapshots.snapshot_id"],
            name="fk_release_members_snapshot",
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["merchant_id", "product_id", "item_id", "rev"],
            ["item_revisions.merchant_id", "item_revisions.product_id", "item_revisions.item_id", "item_revisions.rev"],
            name="fk_release_members_item_rev",
            ondelete="RESTRICT",
        ),
        Index("idx_release_members_item", "merchant_id", "product_id", "item_id", "rev", "snapshot_id"),
        Index("idx_release_members_interaction", "merchant_id", "product_id", "snapshot_id", "audience_key", "interaction_key"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=False
    )
    snapshot_id: Mapped[str] = mapped_column(String(64), nullable=False)
    audience_key: Mapped[str] = mapped_column(String(128), nullable=False)
    item_id: Mapped[str] = mapped_column(String(64), nullable=False)
    rev: Mapped[int] = mapped_column(Integer, nullable=False)
    use_mask: Mapped[str] = mapped_column(String(64), nullable=False, default="public_view")
    origin: Mapped[str] = mapped_column(String(24), nullable=False, default="new")  # new|updated|retained
    decision_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    binding_refs: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    basis_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    interaction_key: Mapped[str | None] = mapped_column(String(96), nullable=True)


class ReleaseCheck(Base):
    """T17: System automatic checks, human trial walks, and sample sticker checks."""

    __tablename__ = "release_checks"
    __table_args__ = (
        UniqueConstraint("merchant_id", "product_id", "snapshot_id", "request_key", name="uq_release_checks_request_key"),
        ForeignKeyConstraint(
            ["merchant_id", "product_id", "snapshot_id"],
            ["release_snapshots.merchant_id", "release_snapshots.product_id", "release_snapshots.snapshot_id"],
            name="fk_release_checks_snapshot",
            ondelete="RESTRICT",
        ),
        Index("idx_release_checks_lookup", "merchant_id", "product_id", "snapshot_id", "audience_key", "case_key", "checked_at"),
    )

    check_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=False
    )
    snapshot_id: Mapped[str] = mapped_column(String(64), nullable=False)
    manifest_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    audience_key: Mapped[str] = mapped_column(String(128), nullable=False)
    case_key: Mapped[str] = mapped_column(String(96), nullable=False)
    executor_kind: Mapped[str] = mapped_column(String(24), nullable=False)  # system_auto|human_trial|sample_sticker
    actor_id: Mapped[str] = mapped_column(String(64), nullable=False)
    result: Mapped[str] = mapped_column(String(16), nullable=False)  # pass|fail|blocked
    observed: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    rules_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    request_key: Mapped[str] = mapped_column(String(128), nullable=False)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    reused_check_id: Mapped[str | None] = mapped_column(String(64), nullable=True)


class Publication(Base):
    """T18: Immutable append-only publish authorization and emergency suspend ledger."""

    __tablename__ = "publications"
    __table_args__ = (
        UniqueConstraint("merchant_id", "product_id", "request_key", name="uq_publications_request_key"),
        UniqueConstraint("merchant_id", "product_id", "release_no", name="uq_publications_release_no"),
        Index("idx_publications_snapshot", "merchant_id", "product_id", "snapshot_id"),
    )

    event_id: Mapped[str] = mapped_column(String(64), primary_key=True, default=_uuid)
    merchant_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("merchants.id", ondelete="CASCADE"), nullable=False
    )
    product_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("product_models.id", ondelete="RESTRICT"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(24), nullable=False)  # publish|suspend
    release_no: Mapped[int | None] = mapped_column(Integer, nullable=True)
    snapshot_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    previous_event_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    previous_release_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    operator_id: Mapped[str] = mapped_column(String(64), nullable=False)
    authorized_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    authorization_ref: Mapped[str | None] = mapped_column(String(256), nullable=True)
    statement_version: Mapped[str | None] = mapped_column(String(64), nullable=True)
    agreed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    manifest_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    check_ids: Mapped[list] = mapped_column(JSON, nullable=False, default=list)
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=_now)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    request_key: Mapped[str] = mapped_column(String(128), nullable=False)
    request_digest: Mapped[str] = mapped_column(String(64), nullable=False)
