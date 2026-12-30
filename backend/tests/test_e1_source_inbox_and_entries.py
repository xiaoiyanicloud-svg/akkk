from __future__ import annotations

import asyncio
import io
from pathlib import Path
import sqlite3

from fastapi.testclient import TestClient
from PIL import Image
import pytest
from sqlalchemy import delete, select

from app.core.database import AsyncSessionLocal, init_db_tables
from app.core.soft_limiter import soft_limiter
from app.main import app
from tests.legacy_sample import authorization, save_sample_content
from app.models.db_models import (
    ClaimTicket,
    EvidenceLink,
    ExtractionChunk,
    ItemRevision,
    Merchant,
    MerchantUser,
    ProductEntry,
    ProductModel,
    ProfileItem,
    Publication,
    ReleaseCheck,
    ReleaseMember,
    ReleaseSnapshot,
    ReviewDecision,
    RevisionRef,
    SourceBinding,
    SourceVersion,
    TelemetryEvent,
)
from app.services import guide_materials, source_inbox_svc
from app.services.seed_svc import seed_default_merchants_if_empty


async def _reset_db() -> None:
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        await db.execute(delete(Publication))
        await db.execute(delete(ReleaseCheck))
        await db.execute(delete(ReleaseMember))
        await db.execute(delete(ReleaseSnapshot))
        await db.execute(delete(ReviewDecision))
        await db.execute(delete(EvidenceLink))
        await db.execute(delete(ExtractionChunk))
        await db.execute(delete(RevisionRef))
        await db.execute(delete(ItemRevision))
        await db.execute(delete(ProfileItem))
        await db.execute(delete(SourceBinding))
        await db.execute(delete(SourceVersion))
        await db.execute(delete(ProductEntry))
        await db.execute(delete(ClaimTicket))
        await db.execute(delete(TelemetryEvent))
        await db.execute(delete(ProductModel))
        await db.execute(delete(MerchantUser))
        await db.execute(delete(Merchant))
        await db.commit()
        await seed_default_merchants_if_empty(db)
        await source_inbox_svc.sync_all_legacy_product_entries(db)


@pytest.fixture(autouse=True)
def clean_e1_env(tmp_path, monkeypatch):
    monkeypatch.setattr(guide_materials, "MATERIAL_ROOT", tmp_path / "guide-materials")
    monkeypatch.setattr(source_inbox_svc, "PRIVATE_SOURCES_DIR", tmp_path / "private-sources")
    soft_limiter.reset()
    asyncio.run(_reset_db())
    yield
    soft_limiter.reset()


def _login(client: TestClient, username: str, password: str = "akkk2026") -> dict[str, str]:
    res = client.post("/api/merchant/login", json={"username": username, "password": password})
    assert res.status_code == 200, res.text
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def _make_pdf_bytes(target_size: int = 128) -> bytes:
    head = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n"
    tail = b"\n%%EOF\n"
    pad = max(0, target_size - len(head) - len(tail))
    return head + (b"%" * pad) + tail


def _make_jpg_bytes() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), "#111827").save(buf, format="JPEG")
    return buf.getvalue()


def test_e1_schema_has_exact_8_tables():
    db_file = Path(__file__).resolve().parent / ".test_akkk.db"
    conn = sqlite3.connect(db_file)
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }
    conn.close()
    assert tables == {
        "merchants",
        "merchant_users",
        "product_models",
        "telemetry_events",
        "claim_tickets",
        "product_entries",
        "source_versions",
        "source_bindings",
        "profile_items",
        "item_revisions",
        "revision_refs",
        "evidence_links",
        "review_decisions",
        "release_snapshots",
        "release_members",
        "release_checks",
        "publications",
        "extraction_chunks",
    }


def test_e1_t06_permanent_entries_lifecycle_and_retired_410():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        other = _login(client, "nordheat_boss")

        # Seeded legacy products synced as active
        r_entries = client.get("/api/v1/merchant/entries", headers=owner)
        assert r_entries.status_code == 200
        tokens = {e["token_key"]: e for e in r_entries.json()["items"]}
        assert tokens["ro600"]["status"] == "active"
        assert tokens["ro-600g"]["status"] == "active"
        assert "h1heat" not in tokens

        other_tokens = {e["token_key"] for e in client.get("/api/v1/merchant/entries", headers=other).json()["items"]}
        assert "h1heat" in other_tokens and "ro600" not in other_tokens

        # New product starts reserved & hidden from public H5 (403 unpublished guard)
        created = client.post(
            "/api/v1/merchant/products",
            headers=owner,
            json={
                "short_code": "ro900",
                "model_code": "RO-900",
                "name_i18n": {"zh": "RO900"},
                "brand_name_i18n": {"zh": "净泉"},
            },
        )
        assert created.status_code == 200, created.text
        gid = created.json()["guide_id"]
        assert client.get("/api/h5/models/ro900").status_code == 403

        new_entries = {
            e["token_key"]: e
            for e in client.get("/api/v1/merchant/entries?product_id=ro900", headers=owner).json()["items"]
        }
        assert new_entries["ro900"]["status"] == "reserved"

        # 空稿的授权请求不得激活永久入口。
        assert client.post(f"/api/v1/merchant/guides/{gid}/authorize", headers=owner,
                           json={"confirmed_by": "王总"}).status_code == 422
        assert client.get("/api/h5/models/ro900").status_code == 403
        save_sample_content(client, owner, "ro900", gid)
        # Authorizing guide activates T06 entry
        auth_res = client.post(
            f"/api/v1/merchant/guides/{gid}/authorize",
            headers=owner,
            json=authorization(client, owner, gid, "王总"),
        )
        assert auth_res.status_code == 200, auth_res.text
        active_entries = {
            e["token_key"]: e
            for e in client.get("/api/v1/merchant/entries?product_id=ro900", headers=owner).json()["items"]
        }
        assert active_entries["ro900"]["status"] == "active"
        assert client.get("/api/h5/models/ro900").status_code == 200

        # Ensure cross-merchant cannot hijack existing token_key via sync helper
        async def _check_no_hijack_and_retire():
            async with AsyncSessionLocal() as db:
                await source_inbox_svc.ensure_product_entries(
                    db,
                    merchant_id="merchant_nordheat",
                    product_id="h1heat",
                    short_code="ro900",
                    is_published=True,
                )
                row = (
                    await db.execute(select(ProductEntry).where(ProductEntry.token_key == "ro900"))
                ).scalar_one()
                assert row.merchant_id == "merchant_purespring"
                row.status = "retired"
                await db.commit()

        asyncio.run(_check_no_hijack_and_retire())
        assert client.get("/api/h5/models/ro900").status_code == 410


def test_e1_source_inbox_permissions_limits_receipts_and_cross_tenant_isolation():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        other = _login(client, "nordheat_boss")

        # Create a cs user to verify 403 enforcement
        cs_create = client.post(
            "/api/v1/merchant/users",
            headers=owner,
            json={"username": "e1_cs_user", "password": "password123"},
        )
        assert cs_create.status_code == 200, cs_create.text
        cs_headers = _login(client, "e1_cs_user", "password123")

        # Anonymous 401 & CS 403
        assert client.get("/api/v1/merchant/sources").status_code == 401
        assert client.get("/api/v1/merchant/sources", headers=cs_headers).status_code == 403
        assert client.get("/api/v1/merchant/entries", headers=cs_headers).status_code == 403

        # Unsupported format -> 415
        r_415 = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_bad_ext"},
            files={"file": ("malware.exe", b"MZ\x90\x00")},
        )
        assert r_415.status_code == 415

        # Document cap upgraded to 30 MiB: 19,925,346 bytes (C.pdf size) succeeds!
        large_pdf = _make_pdf_bytes(19_925_346)
        r_large = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_cpdf"},
            files={"file": ("C.pdf", large_pdf)},
        )
        assert r_large.status_code == 200, r_large.text
        sv_large = r_large.json()["receipt"]
        assert sv_large["bytes"] == 19_925_346
        assert sv_large["ingest_state"] == "ready"
        assert sv_large["bindings"][0]["product_id"] is None
        assert sv_large["bindings"][0]["ai_allowed"] is False
        assert sv_large["bindings"][0]["rights"] == ["internal_read"]

        # Over 30 MiB doc -> 413; over 10 MiB image -> 413; over 15 MiB video -> 413
        assert client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_doc_over"},
            files={"file": ("huge.pdf", b"x" * (30 * 1024 * 1024 + 1))},
        ).status_code == 413
        assert client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_img_over"},
            files={"file": ("huge.jpg", b"x" * (10 * 1024 * 1024 + 1))},
        ).status_code == 413
        assert client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_vid_over"},
            files={"file": ("huge.mp4", b"x" * (15 * 1024 * 1024 + 1))},
        ).status_code == 413

        # Unfiled upload + idempotent replay + conflicting replay 409
        small_pdf = _make_pdf_bytes(2048)
        r1 = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_same_1", "purpose_tags": "manual,installation"},
            files={"file": ("manual.pdf", small_pdf)},
        )
        assert r1.status_code == 200 and r1.json()["idempotent_replay"] is False
        sv1 = r1.json()["receipt"]

        r1_replay = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_same_1", "purpose_tags": "manual,installation"},
            files={"file": ("manual.pdf", small_pdf)},
        )
        assert r1_replay.status_code == 200
        assert r1_replay.json()["idempotent_replay"] is True
        assert r1_replay.json()["receipt"]["source_version_id"] == sv1["source_version_id"]

        r1_conflict = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_same_1", "purpose_tags": "manual"},
            files={"file": ("manual.pdf", _make_pdf_bytes(4096))},
        )
        assert r1_conflict.status_code == 409

        # Same-merchant duplicate candidate detected; cross-merchant sees zero leak
        r_dup_same = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_same_2"},
            files={"file": ("manual_copy.pdf", small_pdf)},
        )
        assert r_dup_same.status_code == 200
        assert len(r_dup_same.json()["receipt"]["duplicate_candidates"]) == 1

        r_dup_other = client.post(
            "/api/v1/merchant/sources",
            headers=other,
            data={"receipt_key": "rcpt_other_1"},
            files={"file": ("manual_other.pdf", small_pdf)},
        )
        assert r_dup_other.status_code == 200
        assert r_dup_other.json()["receipt"]["duplicate_candidates"] == []

        # Cross-merchant cannot read receipt, download, or bind owner's source
        assert client.get("/api/v1/merchant/sources/receipts/rcpt_same_1", headers=other).status_code == 404
        assert client.get(f"/api/v1/merchant/sources/{sv1['source_version_id']}/download", headers=other).status_code == 404
        assert client.post(
            f"/api/v1/merchant/sources/{sv1['source_id']}/bindings",
            headers=other,
            json={"version_no": 1, "request_key": "b_steal", "decision": "grant", "product_id": "h1heat"},
        ).status_code == 404

        # Paste text upload
        r_paste = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_paste_1", "pasted_name": "客服FAQ", "pasted_text": "红灯闪烁请先复位"},
        )
        assert r_paste.status_code == 200
        assert r_paste.json()["receipt"]["origin"] == "paste"

        # New version requires matching expected_version_no
        assert client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_v2_stale", "source_id": sv1["source_id"], "expected_version_no": 9},
            files={"file": ("manual_v2.pdf", _make_pdf_bytes(3072))},
        ).status_code == 409

        r_v2 = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_v2_ok", "source_id": sv1["source_id"], "expected_version_no": 1},
            files={"file": ("manual_v2.pdf", _make_pdf_bytes(3072))},
        )
        assert r_v2.status_code == 200
        assert r_v2.json()["receipt"]["version_no"] == 2

        # Filter unfiled
        unfiled_ids = {s["source_version_id"] for s in client.get("/api/v1/merchant/sources?unfiled=1", headers=owner).json()["items"]}
        assert sv1["source_version_id"] in unfiled_ids


def test_e1_bindings_redaction_gate_revoke_and_auto_quarantine():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        r_up = client.post(
            "/api/v1/merchant/sources",
            headers=owner,
            data={"receipt_key": "rcpt_q_1"},
            files={"file": ("photo.jpg", _make_jpg_bytes())},
        )
        assert r_up.status_code == 200
        sv = r_up.json()["receipt"]
        sid = sv["source_id"]
        sv_id = sv["source_version_id"]

        # redaction_state=pending blocks ai_allowed & public_display with 422
        r_block_ai = client.post(
            f"/api/v1/merchant/sources/{sid}/bindings",
            headers=owner,
            json={
                "version_no": 1,
                "request_key": "bk_pending_ai",
                "decision": "grant",
                "product_id": "ro600",
                "redaction_state": "pending",
                "ai_allowed": True,
                "rights": ["internal_read", "ai_extract"],
            },
        )
        assert r_block_ai.status_code == 422

        # Bind cleanly to ro600 with explicit AI + display_copy grant
        r_bind = client.post(
            f"/api/v1/merchant/sources/{sid}/bindings",
            headers=owner,
            json={
                "version_no": 1,
                "request_key": "bk_ok_1",
                "decision": "grant",
                "product_id": "ro600",
                "purpose_tags": ["installation"],
                "redaction_state": "redacted",
                "ai_allowed": True,
                "rights": ["internal_read", "ai_extract", "display_copy"],
            },
        )
        assert r_bind.status_code == 200, r_bind.text
        bnd = r_bind.json()["binding"]
        assert bnd["grant_rev"] == 1
        assert bnd["ai_allowed"] is True

        # Idempotent replay on binding
        r_bind_rep = client.post(
            f"/api/v1/merchant/sources/{sid}/bindings",
            headers=owner,
            json={
                "version_no": 1,
                "request_key": "bk_ok_1",
                "decision": "grant",
                "product_id": "ro600",
                "purpose_tags": ["installation"],
                "redaction_state": "redacted",
                "ai_allowed": True,
                "rights": ["internal_read", "ai_extract", "display_copy"],
            },
        )
        assert r_bind_rep.status_code == 200 and r_bind_rep.json()["idempotent_replay"] is True

        # Stale expected_grant_rev -> 409
        r_stale = client.post(
            f"/api/v1/merchant/sources/{sid}/bindings",
            headers=owner,
            json={
                "version_no": 1,
                "request_key": "bk_stale",
                "decision": "revoke",
                "binding_id": bnd["binding_id"],
                "expected_grant_rev": 9,
            },
        )
        assert r_stale.status_code == 409

        # Revoke bumps access_epoch and clears rights
        r_rev = client.post(
            f"/api/v1/merchant/sources/{sid}/bindings",
            headers=owner,
            json={
                "version_no": 1,
                "request_key": "bk_rev_1",
                "decision": "revoke",
                "binding_id": bnd["binding_id"],
                "expected_grant_rev": 1,
                "reason": "内容需重新核对",
            },
        )
        assert r_rev.status_code == 200, r_rev.text
        assert r_rev.json()["access_epoch"] == 2
        assert r_rev.json()["binding"]["ai_allowed"] is False
        assert r_rev.json()["binding"]["rights"] == []

        # Valid download works while file intact
        dl_ok = client.get(f"/api/v1/merchant/sources/{sv_id}/download", headers=owner)
        assert dl_ok.status_code == 200
        assert dl_ok.headers["cache-control"] == "private, no-store"

        # Tamper blob bytes -> A18 auto-quarantine + bump access_epoch + 409
        blob_path = source_inbox_svc.PRIVATE_SOURCES_DIR / "merchant_purespring" / f"{sv_id}.bin"
        assert blob_path.is_file()
        blob_path.write_bytes(b"corrupted-bytes")

        dl_bad = client.get(f"/api/v1/merchant/sources/{sv_id}/download", headers=owner)
        assert dl_bad.status_code == 409

        receipt_after = client.get("/api/v1/merchant/sources/receipts/rcpt_q_1", headers=owner).json()
        assert receipt_after["ingest_state"] == "quarantined"
        assert receipt_after["access_epoch"] == 3
        assert receipt_after["blocked_at"] is not None

        # Product referenced by a SourceBinding cannot be hard-deleted (409 audit trail guard)
        del_blocked = client.delete("/api/v1/merchant/products/ro600", headers=owner)
        assert del_blocked.status_code == 409
        assert "授权记录" in del_blocked.json()["detail"]
