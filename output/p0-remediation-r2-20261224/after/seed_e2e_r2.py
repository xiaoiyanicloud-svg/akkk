"""Seed isolated DB for Round 2 dual-context Playwright E2E verification."""
from __future__ import annotations

import asyncio
import io
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
OUT_DIR = Path(__file__).resolve().parent
DB_PATH = OUT_DIR / "e2e_r2.db"
SRC_DIR = OUT_DIR / "e2e_private_sources"
MAT_DIR = OUT_DIR / "e2e_guide_materials"

if DB_PATH.exists():
    DB_PATH.unlink()

os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{DB_PATH.as_posix()}"
sys.path.insert(0, str(ROOT / "backend"))

from fastapi.testclient import TestClient  # noqa: E402
from PIL import Image  # noqa: E402
from sqlalchemy import delete  # noqa: E402

from app.core.database import AsyncSessionLocal, init_db_tables  # noqa: E402
from app.main import app  # noqa: E402
from app.services import guide_materials, source_inbox_svc  # noqa: E402
from app.services.seed_svc import seed_default_merchants_if_empty  # noqa: E402
from tests.trial_test_helper import complete_all_real_trials  # noqa: E402

guide_materials.MATERIAL_ROOT = MAT_DIR
source_inbox_svc.PRIVATE_SOURCES_DIR = SRC_DIR


def _png_bytes(color: str) -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (96, 96), color).save(buf, format="PNG")
    return buf.getvalue()


def _login(c: TestClient, u: str = "purespring_boss") -> dict[str, str]:
    r = c.post("/api/merchant/login", json={"username": u, "password": "akkk2026"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _create_prod(c: TestClient, o: dict, code: str, sc: str) -> str:
    r = c.post(
        "/api/v1/merchant/products", headers=o,
        json={"model_code": code, "name_i18n": {"zh": code, "en": code}, "brand_name_i18n": {"zh": "净泉", "en": "PureSpring"}, "short_code": sc, "template_type": "water_v1", "region_profile": "cn"},
    )
    assert r.status_code == 200, r.text
    return r.json()["product_id"]


def _up_bind(c: TestClient, o: dict, pid: str, tag: str, *, filename="m.txt", content=b"manual", rights=None, allowed_channels=None):
    up = c.post("/api/v1/merchant/sources", headers=o, data={"receipt_key": f"e2e_r_{tag}", "product_id": pid, "purpose_tags": "manual,media"}, files={"file": (filename, content)})
    assert up.status_code == 200, up.text
    sv = up.json()["receipt"]
    body = {"version_no": 1, "request_key": f"e2e_b_{tag}", "decision": "grant", "product_id": pid, "purpose_tags": ["manual", "media"], "rights": rights or ["internal_read"]}
    if allowed_channels is not None:
        body["allowed_channels"] = allowed_channels
    bd = c.post(f"/api/v1/merchant/sources/{sv['source_id']}/bindings", headers=o, json=body)
    assert bd.status_code == 200, bd.text
    return bd.json()["binding"]["binding_id"]


def _seed_task(c: TestClient, o: dict, pid: str, bid: str, prefix: str, title: str, *, step_count=2, media_id=None, media_bid=None, extra_items=None):
    ops = []
    if media_id and media_bid:
        ops.append({"item_id": media_id, "item_kind": "media", "expected_rev": 0, "copy_binding_id": media_bid, "copy_grant_rev": 1, "payload": {"title": "步骤配图", "media_type": "image"}, "evidence": [{"field_code": "ROOT", "binding_id": media_bid, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": "配图"}]})
    sids = []
    for i in range(1, step_count + 1):
        sid = f"{prefix}_s{i}"
        sids.append(sid)
        pl = {"title": f"{title} · 第{i}步", "instruction": f"请按官方规范执行 {title} 第 {i} 步操作。", "expected_result": f"第{i}步指示灯正常"}
        s_op = {"item_id": sid, "item_kind": "step", "expected_rev": 0, "payload": pl, "evidence": [{"field_code": "ROOT", "binding_id": bid, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": f"步骤{i}"}]}
        if i == 1 and media_id:
            pl["media_ids"] = [media_id]
            s_op["refs"] = [{"slot": "media", "target_id": media_id, "target_rev": 1, "role": "dependency", "position": 0}]
        ops.append(s_op)
    eid = f"{prefix}_ex"
    ops.append({"item_id": eid, "item_kind": "service", "expected_rev": 0, "payload": {"title": "官方人工客服", "message": "请回到原下单渠道联系官方客服处理。"}, "evidence": [{"field_code": "ROOT", "binding_id": bid, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "客服部", "statement": "人工支持"}]})
    tid = f"{prefix}_t"
    ops.append({"item_id": tid, "item_kind": "task", "expected_rev": 0, "payload": {"title": title, "goal": f"完成{title}", "scene": "install"}, "evidence": [{"field_code": "ROOT", "binding_id": bid, "grant_rev": 1, "source_role": "manufacturer_doc", "originator": "工程部", "statement": title}], "refs": [*[{"slot": "steps", "target_id": s, "target_rev": 1, "role": "dependency", "position": idx} for idx, s in enumerate(sids)], {"slot": "failure_exit", "target_id": eid, "target_rev": 1, "role": "navigation", "position": 0}]})
    if extra_items:
        ops.extend(extra_items)
    chg = c.post(f"/api/v1/merchant/products/{pid}/changes", headers=o, json={"request_key": f"e2e_c_{prefix}", "operations": ops})
    assert chg.status_code == 200, chg.text
    ev_map = {a["item_id"]: a.get("evidence_ids", []) for a in chg.json()["applied"]}
    decs = []
    if media_id and media_bid:
        decs.append({"item_id": media_id, "rev": 1, "duty": "ops", "action": "approve", "business_person": "运营李", "evidence_set": ev_map[media_id]})
    for s in sids:
        decs.append({"item_id": s, "rev": 1, "duty": "tech", "action": "approve", "business_person": "总工张", "evidence_set": ev_map[s]})
    decs.append({"item_id": eid, "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "售后王", "evidence_set": ev_map[eid]})
    decs.append({"item_id": tid, "rev": 1, "duty": "tech", "action": "approve", "business_person": "总工张", "evidence_set": ev_map[tid]})
    decs.append({"item_id": tid, "rev": 1, "duty": "ops", "action": "approve", "business_person": "运营李", "evidence_set": []})
    for xi in (extra_items or []):
        xid = xi["item_id"]
        xk = xi["item_kind"]
        if xk in ("variant", "scope"):
            decs.append({"item_id": xid, "rev": 1, "duty": "tech", "action": "approve", "business_person": "总工张", "evidence_set": ev_map[xid]})
    dr = c.post(f"/api/v1/merchant/products/{pid}/decisions", headers=o, json={"request_key": f"e2e_d_{prefix}", "decisions": decs})
    assert dr.status_code == 200, dr.text
    return {"task_id": tid, "step_ids": sids, "ev_map": ev_map}


async def _init() -> None:
    await init_db_tables()
    async with AsyncSessionLocal() as db:
        await seed_default_merchants_if_empty(db)
        await source_inbox_svc.sync_all_legacy_product_entries(db)


def main() -> None:
    asyncio.run(_init())
    meta: dict = {}
    with TestClient(app) as c:
        o = _login(c)

        # 1. RO-600G (P0-R1 foreground pause test)
        bid_ro = _up_bind(c, o, "ro600", "ro_doc")
        g_ro = _seed_task(c, o, "ro600", bid_ro, "ro", "净水器滤芯安装", step_count=2)
        c_ro = c.post("/api/v1/merchant/products/ro600/candidates", headers=o, json={"request_key": "e2e_ro_c1", "base_event_id": None, "selected_items": [{"item_id": g_ro["task_id"], "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]}).json()["snapshot"]
        complete_all_real_trials(c, o, "ro600", c_ro, prefix="e2e_ro")
        p_ro = c.post("/api/v1/merchant/products/ro600/publications", headers=o, json={"request_key": "e2e_ro_p1", "snapshot_id": c_ro["snapshot_id"], "manifest_digest": c_ro["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True}).json()["publication"]
        meta["ro600"] = {"event_id": p_ro["event_id"], "task_id": g_ro["task_id"]}

        # 2. R2-MED (P0-R2 direct-only image + P0-R6 Amazon entry completion)
        p_med = _create_prod(c, o, "R2-MED", "r2med")
        c.post(f"/api/v1/merchant/products/{p_med}/entries", headers=o, json={"token_key": "r2directentry", "channel_limit": "STANDARD_DIRECT"})
        c.post(f"/api/v1/merchant/products/{p_med}/entries", headers=o, json={"token_key": "r2amzentry", "channel_limit": "AMAZON_PURE_SUPPORT"})
        bid_md = _up_bind(c, o, p_med, "med_doc")
        png_data = _png_bytes("#2563eb")
        bid_img = _up_bind(c, o, p_med, "med_img", filename="direct.png", content=png_data, rights=["internal_read", "display_copy", "public_display"], allowed_channels=["STANDARD_DIRECT"])
        gd = _seed_task(c, o, p_med, bid_md, "md", "直销安装指南", media_id="md_pic", media_bid=bid_img)
        ga = _seed_task(c, o, p_med, bid_md, "ma", "Amazon Setup Guide")
        c_med = c.post(f"/api/v1/merchant/products/{p_med}/candidates", headers=o, json={"request_key": "e2e_med_c1", "base_event_id": None, "selected_items": [{"item_id": gd["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|vA|default|default"]}, {"item_id": ga["task_id"], "rev": 1, "audience_keys": ["AMAZON_PURE_SUPPORT|en|vB|default|default"]}]}).json()["snapshot"]
        complete_all_real_trials(c, o, p_med, c_med, prefix="e2e_med")
        p_med_pub = c.post(f"/api/v1/merchant/products/{p_med}/publications", headers=o, json={"request_key": "e2e_med_p1", "snapshot_id": c_med["snapshot_id"], "manifest_digest": c_med["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True}).json()["publication"]
        meta["r2med"] = {"product_id": p_med, "event_id": p_med_pub["event_id"], "media_id": "md_pic", "media_bytes": len(png_data), "direct_entry": "r2directentry", "amazon_entry": "r2amzentry", "amz_task_id": ga["task_id"]}

        # 3. R2-PACK (P0-R4 multi-pack disambiguation + P0-R5 trial runner with real options)
        p_pk = _create_prod(c, o, "R2-PACK", "r2pack")
        bid_pk = _up_bind(c, o, p_pk, "pk_doc")
        gs = _seed_task(c, o, p_pk, bid_pk, "ps", "标准小包装安装", step_count=1)
        gl = _seed_task(c, o, p_pk, bid_pk, "pl", "家庭大包装安装", step_count=1)
        c_pk = c.post(f"/api/v1/merchant/products/{p_pk}/candidates", headers=o, json={"request_key": "e2e_pk_c1", "base_event_id": None, "selected_items": [{"item_id": gs["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|small|default"]}, {"item_id": gl["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|A|large|default"]}]}).json()["snapshot"]
        complete_all_real_trials(c, o, p_pk, c_pk, prefix="e2e_pk")
        c.post(f"/api/v1/merchant/products/{p_pk}/publications", headers=o, json={"request_key": "e2e_pk_p1", "snapshot_id": c_pk["snapshot_id"], "manifest_digest": c_pk["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True})
        meta["r2pack"] = {"product_id": p_pk, "snapshot_id": c_pk["snapshot_id"]}

        # 4. R2-TRIAL (P0-R5 unpublished candidate for merchant trial runner screenshot)
        p_tr = _create_prod(c, o, "R2-TRIAL", "r2trial")
        bid_tr = _up_bind(c, o, p_tr, "tr_doc")
        gt1 = _seed_task(c, o, p_tr, bid_tr, "ta", "A款安装", step_count=1)
        gt2 = _seed_task(c, o, p_tr, bid_tr, "tb", "B款安装", step_count=1)
        c_tr = c.post(f"/api/v1/merchant/products/{p_tr}/candidates", headers=o, json={"request_key": "e2e_tr_c1", "base_event_id": None, "selected_items": [{"item_id": gt1["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|varA|default|default"]}, {"item_id": gt2["task_id"], "rev": 1, "audience_keys": ["STANDARD_DIRECT|zh|varB|default|default"]}]}).json()["snapshot"]
        meta["r2trial"] = {"product_id": p_tr, "snapshot_id": c_tr["snapshot_id"]}

        # 5. R2-WD (P0-R1 foreground step-2 approval withdrawal test)
        p_wd = _create_prod(c, o, "R2-WD", "r2wd")
        bid_wd = _up_bind(c, o, p_wd, "wd_doc")
        g_wd = _seed_task(c, o, p_wd, bid_wd, "wd", "双步撤回测试任务", step_count=2)
        c_wd = c.post(f"/api/v1/merchant/products/{p_wd}/candidates", headers=o, json={"request_key": "e2e_wd_c1", "base_event_id": None, "selected_items": [{"item_id": g_wd["task_id"], "rev": 1}], "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"]}).json()["snapshot"]
        complete_all_real_trials(c, o, p_wd, c_wd, prefix="e2e_wd")
        p_wd_pub = c.post(f"/api/v1/merchant/products/{p_wd}/publications", headers=o, json={"request_key": "e2e_wd_p1", "snapshot_id": c_wd["snapshot_id"], "manifest_digest": c_wd["manifest_digest"], "base_event_id": None, "authorized_name": "王总", "agreed": True}).json()["publication"]
        meta["r2wd"] = {"product_id": p_wd, "event_id": p_wd_pub["event_id"], "step2_id": "wd_s2", "step2_ev_ids": g_wd["ev_map"]["wd_s2"]}

    (OUT_DIR / "e2e_seed_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print("SEEDED E2E OK:", json.dumps(meta, ensure_ascii=False))


if __name__ == "__main__":
    main()
