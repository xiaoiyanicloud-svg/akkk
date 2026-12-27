from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "backend"))

DB_FILE = HERE / "repro_r2_before.db"
if DB_FILE.exists():
    DB_FILE.unlink()
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{DB_FILE.as_posix()}"

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402
from app.services import source_inbox_svc  # noqa: E402

source_inbox_svc.PRIVATE_SOURCES_DIR = HERE / "private_sources"
source_inbox_svc.PRIVATE_SOURCES_DIR.mkdir(parents=True, exist_ok=True)

TINY_PNG = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde"
    b"\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
)


def _login(client: TestClient, u: str = "purespring_boss", p: str = "akkk2026") -> dict[str, str]:
    r = client.post("/api/merchant/login", json={"username": u, "password": p})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _create_prod(client: TestClient, auth: dict[str, str], code: str, short_code: str) -> str:
    r = client.post(
        "/api/v1/merchant/products",
        headers=auth,
        json={
            "model_code": code,
            "name_i18n": {"zh": code, "en": code},
            "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"},
            "short_code": short_code,
            "template_type": "water_v1",
            "region_profile": "cn",
        },
    )
    assert r.status_code == 200, r.text
    return r.json()["product_id"]


def _upload_bind(
    client: TestClient,
    auth: dict[str, str],
    pid: str,
    tag: str,
    *,
    content: bytes = b"official manual",
    filename: str = "m.txt",
    rights: list[str] | None = None,
    channels: list[str] | None = None,
    valid_until: str | None = None,
) -> dict[str, str]:
    up = client.post(
        "/api/v1/merchant/sources",
        headers=auth,
        data={"receipt_key": f"r_{tag}", "product_id": pid, "purpose_tags": "manual,operation"},
        files={"file": (filename, content)},
    )
    assert up.status_code == 200, up.text
    sv = up.json()["receipt"]
    bd = client.post(
        f"/api/v1/merchant/sources/{sv['source_id']}/bindings",
        headers=auth,
        json={
            "request_key": f"b_{tag}",
            "version_no": sv["version_no"],
            "decision": "grant",
            "product_id": pid,
            "context_key": f"c_{tag}",
            "purpose_tags": ["manual", "operation"],
            "redaction_state": "redacted",
            "rights": rights or ["internal_read"],
            "allowed_channels": channels or ["STANDARD_DIRECT", "AMAZON_PURE_SUPPORT"],
            "allowed_locales": ["zh", "en"],
            "valid_until": valid_until,
        },
    )
    assert bd.status_code == 200, bd.text
    return {"source_id": sv["source_id"], "binding_id": bd.json()["binding"]["binding_id"]}


def _fake_trial_all(client: TestClient, auth: dict[str, str], pid: str, snap: dict, prefix: str) -> None:
    for i, rc in enumerate(snap["scope_plan"]["required_trials"]):
        obs = {"trial_mode": "private_interactive", "terminal_state": rc["expected_terminal"]}
        if rc["path_kind"] == "success":
            obs["visited_steps"] = list(rc.get("required_step_ids") or [])
            obs["safety_acknowledged"] = True
            obs["result_choice"] = "completed"
        elif rc["path_kind"] == "handoff":
            obs["visited_steps"] = list((rc.get("required_step_ids") or [])[:1])
            obs["handoff_checked"] = True
            obs["external_links_count"] = 0
        else:
            obs["variant_picker_shown"] = True
            obs["unselected_tasks_hidden"] = True
        r = client.post(
            f"/api/v1/merchant/products/{pid}/candidates/{snap['snapshot_id']}/checks",
            headers=auth,
            json={
                "request_key": f"{prefix}_{i}",
                "manifest_digest": snap["manifest_digest"],
                "audience_key": rc["audience_key"],
                "case_key": rc["case_key"],
                "executor_kind": "human_trial",
                "result": "pass",
                "observed": obs,
            },
        )
        assert r.status_code == 200, r.text


def main() -> None:
    ev: dict = {}
    with TestClient(app) as client:
        auth = _login(client)

        # P0-R1: verify-action endpoint missing
        ev["P0-R1_verify_action_endpoint"] = {
            "status": client.post("/api/h5/models/ro600/verify-action", json={"action": "next_step"}).status_code,
        }

        # P0-R2 & P0-R3(media): media readable across unauthorized channel & auto-revives after re-grant
        p2 = _create_prod(client, auth, "RR2-211", "rr2-211")
        mb = _upload_bind(client, auth, p2, "img211", content=TINY_PNG, filename="p.png", rights=["internal_read", "display_copy", "public_display"])
        client.post(f"/api/v1/merchant/products/{p2}/entries", headers=auth, json={"token_key": "rr2-dir", "channel_limit": "STANDARD_DIRECT"})
        client.post(f"/api/v1/merchant/products/{p2}/entries", headers=auth, json={"token_key": "rr2-amz", "channel_limit": "AMAZON_PURE_SUPPORT"})
        c2 = client.post(f"/api/v1/merchant/products/{p2}/changes", headers=auth, json={"request_key": "c2", "operations": [
            {"item_id": "m_img", "item_kind": "media", "expected_rev": 0, "payload": {"title": "图"}, "copy_binding_id": mb["binding_id"], "copy_grant_rev": 1, "evidence": [{"field_code": "ROOT", "binding_id": mb["binding_id"], "grant_rev": 1, "source_role": "physical_photo", "originator": "工", "statement": "s"}]},
            {"item_id": "m_s1", "item_kind": "step", "expected_rev": 0, "payload": {"title": "步", "instruction": "做", "media_ids": ["m_img"]}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "m_s2", "item_kind": "step", "expected_rev": 0, "payload": {"title": "步B", "instruction": "做B"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "m_svc", "item_kind": "service", "expected_rev": 0, "payload": {"title": "客服", "message": "联系"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "m_ta", "item_kind": "task", "expected_rev": 0, "payload": {"title": "直销任务", "goal": "g", "scene": "install"}, "refs": [{"slot": "steps", "target_id": "m_s1", "role": "dependency", "position": 0}, {"slot": "failure_exit", "target_id": "m_svc", "role": "navigation", "position": 0}], "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "m_tb", "item_kind": "task", "expected_rev": 0, "payload": {"title": "亚马逊任务", "goal": "g", "scene": "fault"}, "refs": [{"slot": "steps", "target_id": "m_s2", "role": "dependency", "position": 0}, {"slot": "failure_exit", "target_id": "m_svc", "role": "navigation", "position": 0}], "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
        ]}).json()
        e2 = {a["item_id"]: a["evidence_ids"] for a in c2["applied"]}
        client.post(f"/api/v1/merchant/products/{p2}/decisions", headers=auth, json={"request_key": "d2", "decisions": [
            {"item_id": "m_img", "rev": 1, "duty": "ops", "action": "approve", "business_person": "运", "evidence_set": []},
            {"item_id": "m_s1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e2["m_s1"]},
            {"item_id": "m_s2", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e2["m_s2"]},
            {"item_id": "m_svc", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "售", "evidence_set": e2["m_svc"]},
            {"item_id": "m_ta", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e2["m_ta"]},
            {"item_id": "m_ta", "rev": 1, "duty": "ops", "action": "approve", "business_person": "运", "evidence_set": []},
            {"item_id": "m_tb", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e2["m_tb"]},
            {"item_id": "m_tb", "rev": 1, "duty": "ops", "action": "approve", "business_person": "运", "evidence_set": []},
        ]})
        sn2 = client.post(f"/api/v1/merchant/products/{p2}/candidates", headers=auth, json={"request_key": "sn2", "selected_items": [
            {"item_id": "m_ta", "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|default|default"]},
            {"item_id": "m_img", "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|default|default"]},
            {"item_id": "m_tb", "rev": 1, "audience_keys": ["AMAZON_PURE_SUPPORT|en|B|default|default"]},
        ], "audience_keys": ["STANDARD_DIRECT|zh|A|default|default", "AMAZON_PURE_SUPPORT|en|B|default|default"]}).json()["snapshot"]
        _fake_trial_all(client, auth, p2, sn2, "f2")
        pub2 = client.post(f"/api/v1/merchant/products/{p2}/publications", headers=auth, json={"request_key": "p2", "snapshot_id": sn2["snapshot_id"], "manifest_digest": sn2["manifest_digest"], "authorized_name": "老板", "agreed": True}).json()["publication"]
        dir_img = client.get(f"/api/h5/models/{p2}/media/m_img?entry=rr2-dir")
        amz_img = client.get(f"/api/h5/models/{p2}/media/m_img?entry=rr2-amz")
        ev["P0-R2_cross_channel_media"] = {"direct_status": dir_img.status_code, "amazon_status": amz_img.status_code, "same_bytes": dir_img.content == amz_img.content}
        # P0-R3 media revoke -> re-grant without republish
        client.post(f"/api/v1/merchant/sources/{mb['source_id']}/bindings", headers=auth, json={"request_key": "mr1", "version_no": 1, "decision": "restrict", "binding_id": mb["binding_id"], "expected_grant_rev": 1, "rights": ["internal_read"]})
        after_rev = client.get(f"/api/h5/models/{p2}/media/m_img?entry=rr2-dir").status_code
        client.post(f"/api/v1/merchant/sources/{mb['source_id']}/bindings", headers=auth, json={"request_key": "mr2", "version_no": 1, "decision": "grant", "binding_id": mb["binding_id"], "expected_grant_rev": 2, "rights": ["internal_read", "display_copy", "public_display"]})
        after_regrant = client.get(f"/api/h5/models/{p2}/media/m_img?entry=rr2-dir").status_code
        # P0-R3 approval withdraw -> re-approve without republish
        client.post(f"/api/v1/merchant/products/{p2}/decisions", headers=auth, json={"request_key": "wd2", "decisions": [{"item_id": "m_s1", "rev": 1, "duty": "tech", "action": "withdraw", "business_person": "工", "evidence_set": []}]})
        wd_st = client.get(f"/api/h5/models/{p2}/published?entry=rr2-dir").status_code
        client.post(f"/api/v1/merchant/products/{p2}/decisions", headers=auth, json={"request_key": "ra2", "decisions": [{"item_id": "m_s1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e2["m_s1"]}]})
        reapprove_st = client.get(f"/api/h5/models/{p2}/published?entry=rr2-dir").status_code
        # P0-R5 synthetic check passed without session
        ev["P0-R3_auto_resurrection"] = {"media_after_revoke": after_rev, "media_after_regrant_no_republish": after_regrant, "after_withdraw": wd_st, "after_reapprove_no_republish": reapprove_st}
        ev["P0-R5_synthetic_trial_published_without_session"] = {"publish_status": 200 if pub2 else 0}
        # P0-R6 amazon event without entry_code
        ev["P0-R6_amazon_event_no_entry"] = {"status": client.post("/api/h5/events", json={"model_id": p2, "event_type": "FAULT_SOLVED", "publication_id": pub2["event_id"], "audience_key": "AMAZON_PURE_SUPPORT|en|B|default|default", "task_ref": "m_tb"}).status_code}

        # P0-R4: two packages small & large guessed as large
        p4 = _create_prod(client, auth, "RR2-203", "rr2-203")
        c4 = client.post(f"/api/v1/merchant/products/{p4}/changes", headers=auth, json={"request_key": "c4", "operations": [
            {"item_id": "pk_s1", "item_kind": "step", "expected_rev": 0, "payload": {"title": "小包步骤", "instruction": "s"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "pk_s2", "item_kind": "step", "expected_rev": 0, "payload": {"title": "大包步骤", "instruction": "l"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "pk_svc", "item_kind": "service", "expected_rev": 0, "payload": {"title": "客服", "message": "联系"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "pk_ts", "item_kind": "task", "expected_rev": 0, "payload": {"title": "小包装任务", "goal": "small", "scene": "install"}, "refs": [{"slot": "steps", "target_id": "pk_s1", "role": "dependency", "position": 0}, {"slot": "failure_exit", "target_id": "pk_svc", "role": "navigation", "position": 0}], "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "pk_tl", "item_kind": "task", "expected_rev": 0, "payload": {"title": "大包装任务", "goal": "large", "scene": "install"}, "refs": [{"slot": "steps", "target_id": "pk_s2", "role": "dependency", "position": 0}, {"slot": "failure_exit", "target_id": "pk_svc", "role": "navigation", "position": 0}], "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
        ]}).json()
        e4 = {a["item_id"]: a["evidence_ids"] for a in c4["applied"]}
        client.post(f"/api/v1/merchant/products/{p4}/decisions", headers=auth, json={"request_key": "d4", "decisions": [
            {"item_id": "pk_s1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e4["pk_s1"]},
            {"item_id": "pk_s2", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e4["pk_s2"]},
            {"item_id": "pk_svc", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "售", "evidence_set": e4["pk_svc"]},
            {"item_id": "pk_ts", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e4["pk_ts"]},
            {"item_id": "pk_ts", "rev": 1, "duty": "ops", "action": "approve", "business_person": "运", "evidence_set": []},
            {"item_id": "pk_tl", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e4["pk_tl"]},
            {"item_id": "pk_tl", "rev": 1, "duty": "ops", "action": "approve", "business_person": "运", "evidence_set": []},
        ]})
        sn4 = client.post(f"/api/v1/merchant/products/{p4}/candidates", headers=auth, json={"request_key": "sn4", "selected_items": [
            {"item_id": "pk_ts", "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|small|default"]},
            {"item_id": "pk_tl", "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|large|default"]},
        ], "audience_keys": ["STANDARD_DIRECT|zh|A|small|default", "STANDARD_DIRECT|zh|A|large|default"]}).json()["snapshot"]
        _fake_trial_all(client, auth, p4, sn4, "f4")
        client.post(f"/api/v1/merchant/products/{p4}/publications", headers=auth, json={"request_key": "p4", "snapshot_id": sn4["snapshot_id"], "manifest_digest": sn4["manifest_digest"], "authorized_name": "老板", "agreed": True})
        r4 = client.get(f"/api/h5/models/{p4}/published").json()
        ev["P0-R4_package_guessed"] = {"audience_key_returned": r4.get("audience_key"), "tasks": [t["item_id"] for t in r4.get("tasks") or []]}

        # P0-R7: retained task A step edited r1->r2 blocks unrelated new task B
        p7 = _create_prod(client, auth, "RR2-304", "rr2-304")
        c7 = client.post(f"/api/v1/merchant/products/{p7}/changes", headers=auth, json={"request_key": "c7", "operations": [
            {"item_id": "a_s1", "item_kind": "step", "expected_rev": 0, "payload": {"title": "A1", "instruction": "a1"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "a_s2", "item_kind": "step", "expected_rev": 0, "payload": {"title": "A2", "instruction": "a2"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "a_svc", "item_kind": "service", "expected_rev": 0, "payload": {"title": "客服", "message": "联系"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "a_task", "item_kind": "task", "expected_rev": 0, "payload": {"title": "任务A", "goal": "g", "scene": "install"}, "refs": [{"slot": "steps", "target_id": "a_s1", "role": "dependency", "position": 0}, {"slot": "steps", "target_id": "a_s2", "role": "dependency", "position": 1}, {"slot": "failure_exit", "target_id": "a_svc", "role": "navigation", "position": 0}], "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
        ]}).json()
        e7 = {a["item_id"]: a["evidence_ids"] for a in c7["applied"]}
        client.post(f"/api/v1/merchant/products/{p7}/decisions", headers=auth, json={"request_key": "d7", "decisions": [
            {"item_id": "a_s1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e7["a_s1"]},
            {"item_id": "a_s2", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e7["a_s2"]},
            {"item_id": "a_svc", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "售", "evidence_set": e7["a_svc"]},
            {"item_id": "a_task", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e7["a_task"]},
            {"item_id": "a_task", "rev": 1, "duty": "ops", "action": "approve", "business_person": "运", "evidence_set": []},
        ]})
        sn7a = client.post(f"/api/v1/merchant/products/{p7}/candidates", headers=auth, json={"request_key": "sn7a", "selected_items": [{"item_id": "a_task", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]}).json()["snapshot"]
        _fake_trial_all(client, auth, p7, sn7a, "f7a")
        pub7a = client.post(f"/api/v1/merchant/products/{p7}/publications", headers=auth, json={"request_key": "p7a", "snapshot_id": sn7a["snapshot_id"], "manifest_digest": sn7a["manifest_digest"], "authorized_name": "老板", "agreed": True}).json()["publication"]["event_id"]
        # Draft edit a_s2 -> r2, add independent b_task
        c7b = client.post(f"/api/v1/merchant/products/{p7}/changes", headers=auth, json={"request_key": "c7b", "operations": [
            {"item_id": "a_s2", "item_kind": "step", "expected_rev": 1, "payload": {"title": "A2新版草稿", "instruction": "draft"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "b_s1", "item_kind": "step", "expected_rev": 0, "payload": {"title": "B1", "instruction": "b1"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "b_svc", "item_kind": "service", "expected_rev": 0, "payload": {"title": "B客服", "message": "b"}, "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
            {"item_id": "b_task", "item_kind": "task", "expected_rev": 0, "payload": {"title": "任务B", "goal": "g", "scene": "fault"}, "refs": [{"slot": "steps", "target_id": "b_s1", "role": "dependency", "position": 0}, {"slot": "failure_exit", "target_id": "b_svc", "role": "navigation", "position": 0}], "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "工", "statement": "s"}]},
        ]}).json()
        e7b = {a["item_id"]: a["evidence_ids"] for a in c7b["applied"]}
        client.post(f"/api/v1/merchant/products/{p7}/decisions", headers=auth, json={"request_key": "d7b", "decisions": [
            {"item_id": "b_s1", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e7b["b_s1"]},
            {"item_id": "b_svc", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "售", "evidence_set": e7b["b_svc"]},
            {"item_id": "b_task", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工", "evidence_set": e7b["b_task"]},
            {"item_id": "b_task", "rev": 1, "duty": "ops", "action": "approve", "business_person": "运", "evidence_set": []},
        ]})
        sn7b = client.post(f"/api/v1/merchant/products/{p7}/candidates", headers=auth, json={"request_key": "sn7b", "base_event_id": pub7a, "selected_items": [{"item_id": "b_task", "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"], "retain_from_base": True}).json()["snapshot"]
        _fake_trial_all(client, auth, p7, sn7b, "f7b")
        pub7b = client.post(f"/api/v1/merchant/products/{p7}/publications", headers=auth, json={"request_key": "p7b", "snapshot_id": sn7b["snapshot_id"], "manifest_digest": sn7b["manifest_digest"], "base_event_id": pub7a, "authorized_name": "老板", "agreed": True})
        ev["P0-R7_retained_dep_false_block"] = {"selected_dep_heads": sn7b["scope_plan"].get("selected_dep_heads"), "retained_heads": sn7b["scope_plan"].get("retained_heads"), "publish_b_status": pub7b.status_code, "detail": pub7b.json().get("detail")}

    (HERE / "pre_fix_r2_repro.json").write_text(json.dumps(ev, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(ev, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
