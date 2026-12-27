from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BACKEND = ROOT / "backend"
sys.path.insert(0, str(BACKEND))

OUT_DIR = Path(__file__).resolve().parent
OUT_DIR.mkdir(parents=True, exist_ok=True)
DB_FILE = OUT_DIR / "repro_before.db"
if DB_FILE.exists():
    DB_FILE.unlink()

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{DB_FILE.as_posix()}"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402


def _login(client: TestClient, username: str, password: str = "akkk2026") -> dict[str, str]:
    r = client.post("/api/merchant/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _upload_and_bind(client: TestClient, owner: dict[str, str], product_id: str, tag: str) -> str:
    up = client.post(
        "/api/v1/merchant/sources",
        headers=owner,
        data={
            "receipt_key": f"rec_{tag}",
            "pasted_name": f"{tag}.txt",
            "pasted_text": f"Official source for {tag}.",
            "product_id": product_id,
            "purpose_tags": "manual,evidence",
        },
    )
    assert up.status_code == 200, up.text
    sv = up.json()["receipt"]
    bd = client.post(
        f"/api/v1/merchant/sources/{sv['source_id']}/bindings",
        headers=owner,
        json={
            "request_key": f"bind_{tag}",
            "version_no": sv["version_no"],
            "decision": "grant",
            "product_id": product_id,
            "context_key": f"ctx_{tag}",
            "purpose_tags": ["manual", "evidence"],
            "redaction_state": "cleared",
            "ai_allowed": False,
            "rights": ["internal_read"],
            "allowed_channels": ["STANDARD_DIRECT", "AMAZON_PURE_SUPPORT"],
            "allowed_locales": ["zh", "en"],
        },
    )
    assert bd.status_code == 200, bd.text
    return bd.json()["binding"]["binding_id"]


def main() -> None:
    evidence: dict = {}
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")

        # -----------------------------------------------------------------
        # P0-01a: New product published ONLY via V1 -> GET /api/h5/models/{id}
        # -----------------------------------------------------------------
        p_new = client.post(
            "/api/v1/merchant/products",
            headers=owner,
            json={
                "model_code": "REPRO-V1ONLY",
                "name_i18n": {"zh": "新机型复现", "en": "Repro V1 Only"},
                "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"},
                "short_code": "repro-v1only",
                "template_type": "water_v1",
                "region_profile": "cn",
            },
        )
        assert p_new.status_code == 200, p_new.text
        new_pid = p_new.json()["product_id"]
        _upload_and_bind(client, owner, new_pid, "v1only")

        chg = client.post(
            f"/api/v1/merchant/products/{new_pid}/changes",
            headers=owner,
            json={
                "request_key": "chg_v1only",
                "operations": [
                    {
                        "item_id": "itm_step_1",
                        "item_kind": "step",
                        "expected_rev": 0,
                        "payload": {"title": "步骤一", "instruction": "插上电源"},
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "确认"}],
                    },
                    {
                        "item_id": "itm_exit_1",
                        "item_kind": "service",
                        "expected_rev": 0,
                        "payload": {"title": "人工客服", "message": "联系客服"},
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "确认"}],
                    },
                    {
                        "item_id": "itm_task_1",
                        "item_kind": "task",
                        "expected_rev": 0,
                        "payload": {"title": "首次安装", "goal": "完成通电", "scene": "install"},
                        "refs": [
                            {"slot": "steps", "target_id": "itm_step_1", "role": "dependency", "position": 0},
                            {"slot": "failure_exit", "target_id": "itm_exit_1", "role": "navigation", "position": 0},
                        ],
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "确认"}],
                    },
                ],
            },
        )
        assert chg.status_code == 200, chg.text
        evs = {a["item_id"]: a["evidence_ids"] for a in chg.json()["applied"]}
        dec = client.post(
            f"/api/v1/merchant/products/{new_pid}/decisions",
            headers=owner,
            json={
                "request_key": "dec_v1only",
                "decisions": [
                    {"item_id": "itm_step_1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": evs["itm_step_1"]},
                    {"item_id": "itm_exit_1", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "赵", "evidence_set": evs["itm_exit_1"]},
                    {"item_id": "itm_task_1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": evs["itm_task_1"]},
                    {"item_id": "itm_task_1", "rev": 1, "duty": "ops", "action": "approve", "business_person": "陈", "evidence_set": []},
                ],
            },
        )
        assert dec.status_code == 200, dec.text

        cand = client.post(
            f"/api/v1/merchant/products/{new_pid}/candidates",
            headers=owner,
            json={
                "request_key": "cand_v1only",
                "selected_items": [{"item_id": "itm_task_1", "rev": 1}],
                "audience_keys": ["STANDARD_DIRECT|zh|std"],
            },
        )
        assert cand.status_code == 200, cand.text
        snap = cand.json()["snapshot"]
        chk = client.post(
            f"/api/v1/merchant/products/{new_pid}/candidates/{snap['snapshot_id']}/checks",
            headers=owner,
            json={
                "request_key": "chk_v1only",
                "manifest_digest": snap["manifest_digest"],
                "audience_key": "WRONG_SLICE_NAME",
                "case_key": "happy",
                "executor_kind": "human_trial",
                "result": "pass",
                "observed": {},
            },
        )
        pub = client.post(
            f"/api/v1/merchant/products/{new_pid}/publications",
            headers=owner,
            json={
                "request_key": "pub_v1only",
                "snapshot_id": snap["snapshot_id"],
                "manifest_digest": snap["manifest_digest"],
                "authorized_name": "老板",
                "agreed": True,
            },
        )
        r_pub_new = client.get(f"/api/h5/models/{new_pid}/published")
        r_old_new = client.get(f"/api/h5/models/{new_pid}")
        evidence["P0-01a_v1_only_product"] = {
            "fake_check_status": chk.status_code,
            "publish_status": pub.status_code,
            "h5_published_status": r_pub_new.status_code,
            "h5_legacy_model_status": r_old_new.status_code,
            "h5_legacy_model_detail": r_old_new.json() if r_old_new.content else None,
        }

        # -----------------------------------------------------------------
        # P0-01b: RO-600G suspended in V1 -> legacy endpoints & old event write
        # -----------------------------------------------------------------
        _upload_and_bind(client, owner, "ro600", "ro_sus")
        chg_ro = client.post(
            "/api/v1/merchant/products/ro600/changes",
            headers=owner,
            json={
                "request_key": "chg_ro_sus",
                "operations": [
                    {
                        "item_id": "ro_step_1",
                        "item_kind": "step",
                        "expected_rev": 0,
                        "payload": {"title": "长按复位", "instruction": "3 秒"},
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "王工", "statement": "确认"}],
                    },
                    {
                        "item_id": "ro_exit_1",
                        "item_kind": "service",
                        "expected_rev": 0,
                        "payload": {"title": "联系客服", "message": "人工协助"},
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "王工", "statement": "确认"}],
                    },
                    {
                        "item_id": "ro_task_1",
                        "item_kind": "task",
                        "expected_rev": 0,
                        "payload": {"title": "排障复位", "goal": "清除报错", "scene": "fault"},
                        "refs": [
                            {"slot": "steps", "target_id": "ro_step_1", "role": "dependency", "position": 0},
                            {"slot": "failure_exit", "target_id": "ro_exit_1", "role": "navigation", "position": 0},
                        ],
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "王工", "statement": "确认"}],
                    },
                ],
            },
        )
        assert chg_ro.status_code == 200, chg_ro.text
        evs_ro = {a["item_id"]: a["evidence_ids"] for a in chg_ro.json()["applied"]}
        client.post(
            "/api/v1/merchant/products/ro600/decisions",
            headers=owner,
            json={
                "request_key": "dec_ro_sus",
                "decisions": [
                    {"item_id": "ro_step_1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": evs_ro["ro_step_1"]},
                    {"item_id": "ro_exit_1", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "赵", "evidence_set": evs_ro["ro_exit_1"]},
                    {"item_id": "ro_task_1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": evs_ro["ro_task_1"]},
                    {"item_id": "ro_task_1", "rev": 1, "duty": "ops", "action": "approve", "business_person": "陈", "evidence_set": []},
                ],
            },
        )
        cand_ro = client.post(
            "/api/v1/merchant/products/ro600/candidates",
            headers=owner,
            json={"request_key": "cand_ro_sus", "selected_items": [{"item_id": "ro_task_1", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|A"]},
        ).json()["snapshot"]
        client.post(
            f"/api/v1/merchant/products/ro600/candidates/{cand_ro['snapshot_id']}/checks",
            headers=owner,
            json={"request_key": "chk_ro_sus", "manifest_digest": cand_ro["manifest_digest"], "audience_key": "default", "case_key": "happy", "executor_kind": "human_trial", "result": "pass", "observed": {}},
        )
        pub_ro = client.post(
            "/api/v1/merchant/products/ro600/publications",
            headers=owner,
            json={"request_key": "pub_ro_sus", "snapshot_id": cand_ro["snapshot_id"], "manifest_digest": cand_ro["manifest_digest"], "authorized_name": "老板", "agreed": True},
        )
        assert pub_ro.status_code == 200, pub_ro.text
        ro_event_id = pub_ro.json()["publication"]["event_id"]
        sus_ro = client.post(
            "/api/v1/merchant/products/ro600/suspensions",
            headers=owner,
            json={"request_key": "sus_ro_1", "expected_event_id": ro_event_id, "reason": "紧急暂停复现"},
        )
        assert sus_ro.status_code == 200, sus_ro.text
        r_ro_pub = client.get("/api/h5/models/ro600/published")
        r_ro_legacy = client.get("/api/h5/models/ro600")
        r_ro_ai = client.post("/api/h5/ai-assist", json={"model_id": "ro600", "question": "怎么换滤芯"})
        r_ro_ev = client.post(
            "/api/h5/events",
            json={
                "model_id": "ro600",
                "event_type": "FAULT_SOLVED",
                "publication_id": ro_event_id,
                "audience_key": "STANDARD_DIRECT|zh|A",
                "task_ref": "ro_task_1",
                "client_event_id": "repro_evt_1",
            },
        )
        evidence["P0-01b_suspended_product"] = {
            "h5_published_status": r_ro_pub.status_code,
            "h5_legacy_model_status": r_ro_legacy.status_code,
            "h5_ai_assist_status": r_ro_ai.status_code,
            "h5_old_event_write_status": r_ro_ev.status_code,
        }

        # -----------------------------------------------------------------
        # P0-02 & P0-03 & P0-04: Dual-channel leak, fake trial / stale cand, revoked approval
        # -----------------------------------------------------------------
        p2 = client.post(
            "/api/v1/merchant/products",
            headers=owner,
            json={
                "model_code": "REPRO-DUAL",
                "name_i18n": {"zh": "双渠道复现", "en": "Repro Dual"},
                "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"},
                "short_code": "repro-dual",
                "template_type": "water_v1",
                "region_profile": "cn",
            },
        )
        assert p2.status_code == 200, p2.text
        pid2 = p2.json()["product_id"]
        _upload_and_bind(client, owner, pid2, "dual")
        chg2 = client.post(
            f"/api/v1/merchant/products/{pid2}/changes",
            headers=owner,
            json={
                "request_key": "chg_dual",
                "operations": [
                    {
                        "item_id": "d_step_1",
                        "item_kind": "step",
                        "expected_rev": 0,
                        "payload": {"title": "步骤A", "instruction": "操作步骤", "internal_note": "INTERNAL_SECRET_DO_NOT_LEAK"},
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "王工", "statement": "确认"}],
                    },
                    {
                        "item_id": "d_exit_1",
                        "item_kind": "service",
                        "expected_rev": 0,
                        "payload": {"title": "人工客服", "message": "联系客服"},
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "王工", "statement": "确认"}],
                    },
                    {
                        "item_id": "d_task_1",
                        "item_kind": "task",
                        "expected_rev": 0,
                        "payload": {"title": "双渠道任务", "goal": "复现泄露", "scene": "install"},
                        "refs": [
                            {"slot": "steps", "target_id": "d_step_1", "role": "dependency", "position": 0},
                            {"slot": "failure_exit", "target_id": "d_exit_1", "role": "navigation", "position": 0},
                        ],
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "王工", "statement": "确认"}],
                    },
                ],
            },
        )
        evs2 = {a["item_id"]: a["evidence_ids"] for a in chg2.json()["applied"]}
        dec2 = client.post(
            f"/api/v1/merchant/products/{pid2}/decisions",
            headers=owner,
            json={
                "request_key": "dec_dual",
                "decisions": [
                    {"item_id": "d_step_1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": evs2["d_step_1"]},
                    {"item_id": "d_exit_1", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "赵", "evidence_set": evs2["d_exit_1"]},
                    {"item_id": "d_task_1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "王工", "evidence_set": evs2["d_task_1"]},
                    {"item_id": "d_task_1", "rev": 1, "duty": "ops", "action": "approve", "business_person": "陈", "evidence_set": []},
                ],
            },
        )
        step_dec_id = dec2.json()["decisions"][0]["decision_id"]

        cand2 = client.post(
            f"/api/v1/merchant/products/{pid2}/candidates",
            headers=owner,
            json={
                "request_key": "cand_dual",
                "selected_items": [{"item_id": "d_task_1", "rev": 1}],
                "audience_keys": ["STANDARD_DIRECT|zh|A", "AMAZON_PURE_SUPPORT|en|B"],
            },
        ).json()["snapshot"]
        # One slice PASS, other slice FAIL
        client.post(
            f"/api/v1/merchant/products/{pid2}/candidates/{cand2['snapshot_id']}/checks",
            headers=owner,
            json={"request_key": "chk_d_a", "manifest_digest": cand2["manifest_digest"], "audience_key": "STANDARD_DIRECT|zh|A", "case_key": "happy", "executor_kind": "human_trial", "result": "pass", "observed": {}},
        )
        client.post(
            f"/api/v1/merchant/products/{pid2}/candidates/{cand2['snapshot_id']}/checks",
            headers=owner,
            json={"request_key": "chk_d_b", "manifest_digest": cand2["manifest_digest"], "audience_key": "AMAZON_PURE_SUPPORT|en|B", "case_key": "happy", "executor_kind": "human_trial", "result": "fail", "observed": {}},
        )
        # Mutate key step AFTER trial (r1 -> r2)
        chg_drift = client.post(
            f"/api/v1/merchant/products/{pid2}/changes",
            headers=owner,
            json={
                "request_key": "chg_dual_drift",
                "operations": [
                    {
                        "item_id": "d_step_1",
                        "item_kind": "step",
                        "expected_rev": 1,
                        "payload": {"title": "步骤A新版", "instruction": "已修改关键步骤"},
                        "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "王工", "statement": "修订"}],
                    }
                ],
            },
        )
        assert chg_drift.status_code == 200, chg_drift.text

        pub2 = client.post(
            f"/api/v1/merchant/products/{pid2}/publications",
            headers=owner,
            json={"request_key": "pub_dual", "snapshot_id": cand2["snapshot_id"], "manifest_digest": cand2["manifest_digest"], "authorized_name": "老板", "agreed": True},
        )
        r_dual = client.get(f"/api/h5/models/{pid2}/published")
        raw_dual_text = r_dual.text
        slices_returned = list(((r_dual.json().get("public_bundle") or {}).get("slices") or {}).keys()) if r_dual.status_code == 200 else []

        evidence["P0-02_channel_and_field_leak"] = {
            "h5_published_status": r_dual.status_code,
            "slices_returned_in_single_response": slices_returned,
            "leaked_internal_note": "INTERNAL_SECRET_DO_NOT_LEAK" in raw_dual_text,
            "exposed_routing_bundle": "routing_bundle" in r_dual.json() if r_dual.status_code == 200 else False,
            "exposed_media_manifest": "media_manifest" in r_dual.json() if r_dual.status_code == 200 else False,
            "cache_control": r_dual.headers.get("cache-control"),
        }
        evidence["P0-03_fake_trial_and_stale_candidate"] = {
            "publish_with_one_pass_one_fail_and_drifted_step_status": pub2.status_code,
            "drifted_step_rev_before_publish": 2,
            "published_member_still_served": "d_step_1" in raw_dual_text,
        }

        # P0-04: Withdraw tech approval AFTER publish
        wd = client.post(
            f"/api/v1/merchant/products/{pid2}/decisions",
            headers=owner,
            json={
                "request_key": "wd_dual_step",
                "decisions": [
                    {
                        "item_id": "d_step_1",
                        "rev": 1,
                        "duty": "tech",
                        "action": "withdraw",
                        "supersedes_id": step_dec_id,
                        "business_person": "王工",
                        "reason": "发现技术错误",
                    }
                ],
            },
        )
        r_after_wd = client.get(f"/api/h5/models/{pid2}/published")
        evidence["P0-04_revoked_approval_still_public"] = {
            "withdraw_status": wd.status_code,
            "h5_published_status_after_withdraw": r_after_wd.status_code,
            "withdrawn_step_still_in_response": "d_step_1" in r_after_wd.text,
        }

    out_path = OUT_DIR / "pre_fix_repro.json"
    out_path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(evidence, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
