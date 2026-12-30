"""沿用 E6 厂家合成材料，有买家可见的实物名，回环 HTTP 真核准、试走、签发。"""
import os,sys,json,httpx
from pathlib import Path
from datetime import datetime,timedelta,timezone
lab=Path(__file__).resolve().parent/'lab'
assert Path.cwd()==lab and os.getenv('AKKK_DEV_API_TARGET')=='http://127.0.0.1:18248'
sys.path.insert(0,str(lab/'backend'))
seed=json.loads((lab/'scripts/seeds/purespring.json').read_text(encoding='utf8'))
client=httpx.Client(base_url='http://127.0.0.1:18248',trust_env=False,timeout=25)
login=client.post('/api/merchant/login',json={'username':'purespring_boss','password':seed['users'][0]['password']})
login.raise_for_status()
owner={'Authorization':'Bearer '+login.json()['access_token']}
# Build V1.0 published snapshot with service + spare + claim_rule (F057)
chg = client.post(
    "/api/v1/merchant/products/ro600/changes",
    headers=owner,
    json={
        "request_key": "e6_v1_setup",
        "operations": [
            {
                "item_id": "itm_part_clip",
                "item_kind": "part",
                "expected_rev": 0,
                "payload": {"title": "蓝色卡扣", "name":"蓝色卡扣"},
                "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "技术", "statement": "配件实物"}],
            },
            {
                "item_id": "svc_claim_pol",
                "item_kind": "service",
                "expected_rev": 0,
                "payload": {
                    "title": "补件政策",
                    "claim_enabled": True,
                    "cost_promise": "free",
                    "valid_until": (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(),
                },
                "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "售后", "statement": "30天政策"}],
            },
            {
                "item_id": "clr_clip_map",
                "item_kind": "claim_rule",
                "expected_rev": 0,
                "payload": {"kind": "claim_rule", "title": "卡扣映射", "part_ref": "itm_part_clip", "bundle_ref": "BND-CLIP"},
                "refs": [
                    {"slot": "part", "target_id": "itm_part_clip", "role": "dependency", "position": 0},
                ],
                "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "仓储", "statement": "仓库发货包对应"}],
            },
            {
                "item_id": "stp_demo",
                "item_kind": "step",
                "expected_rev": 0,
                "payload": {"title": "检查卡扣", "instruction": "核对是否松动"},
                "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "技术", "statement": "步骤"}],
            },
            {
                "item_id": "tsk_demo",
                "item_kind": "task",
                "expected_rev": 0,
                "payload": {"title": "漏水故障排查", "goal": "确认是否解决", "scene": "fault"},
                "refs": [
                    {"slot": "steps", "target_id": "stp_demo", "role": "dependency", "position": 0},
                    {"slot": "failure_exit", "target_id": "svc_claim_pol", "role": "navigation", "position": 0},
                ],
                "evidence": [{"field_code": "ROOT", "source_role": "manufacturer_reply", "originator": "技术", "statement": "任务"}],
            },
        ],
    },
)
assert chg.status_code == 200, chg.text
ev_map = {a["item_id"]: a["evidence_ids"] for a in chg.json()["applied"]}

# Approve part (warehouse + tech), service (after_sales), claim_rule (warehouse + after_sales), step & task
dec = client.post(
    "/api/v1/merchant/products/ro600/decisions",
    headers=owner,
    json={
        "request_key": "e6_v1_dec",
        "decisions": [
            {"item_id": "itm_part_clip", "rev": 1, "duty": "warehouse", "action": "approve", "business_person": "仓管", "evidence_set": ev_map["itm_part_clip"]},
            {"item_id": "itm_part_clip", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工程", "evidence_set": ev_map["itm_part_clip"]},
            {"item_id": "svc_claim_pol", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "售后", "evidence_set": ev_map["svc_claim_pol"]},
            {"item_id": "clr_clip_map", "rev": 1, "duty": "warehouse", "action": "approve", "business_person": "仓管", "evidence_set": ev_map["clr_clip_map"]},
            {"item_id": "clr_clip_map", "rev": 1, "duty": "after_sales", "action": "approve", "business_person": "售后", "evidence_set": ev_map["clr_clip_map"]},
            {"item_id": "stp_demo", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工程", "evidence_set": ev_map["stp_demo"]},
            {"item_id": "tsk_demo", "rev": 1, "duty": "tech", "action": "approve", "business_person": "工程", "evidence_set": ev_map["tsk_demo"]},
            {"item_id": "tsk_demo", "rev": 1, "duty": "ops", "action": "approve", "business_person": "运营", "evidence_set": []},
        ],
    },
)
assert dec.status_code == 200, dec.text

# Freeze candidate -> real interactive required trials -> publish
cand = client.post(
    "/api/v1/merchant/products/ro600/candidates",
    headers=owner,
    json={
        "request_key": "e6_cand_1",
        "base_event_id": None,
        "selected_items": [
            {"item_id": "itm_part_clip", "rev": 1},
            {"item_id": "svc_claim_pol", "rev": 1},
            {"item_id": "clr_clip_map", "rev": 1},
            {"item_id": "tsk_demo", "rev": 1},
        ],
        "audience_keys": ["STANDARD_DIRECT|zh|default|default|default"],
    },
)
assert cand.status_code == 200, cand.text
snap = cand.json()["snapshot"]
from tests.trial_test_helper import complete_all_real_trials
complete_all_real_trials(client, owner, "ro600", snap, prefix="e6_chk")
pub = client.post(
    "/api/v1/merchant/products/ro600/publications",
    headers=owner,
    json={
        "request_key": "e6_pub_1",
        "snapshot_id": snap["snapshot_id"],
        "manifest_digest": snap["manifest_digest"],
        "base_event_id": None,
        "authorized_name": "张总",
        "statement_version": "v1.0",
        "agreed": True,
    },
)
assert pub.status_code == 200, pub.text
pub_id = pub.json()["publication"]["event_id"]

# Eligible BEFORE withdrawal!
elig_ok = client.get("/api/h5/models/ro600/claim-eligibility?part_ref=itm_part_clip")
assert elig_ok.status_code == 200
assert elig_ok.json()["eligible"] is True
assert elig_ok.json()['publication_id']==pub_id
print("PASS V1 real trials and publication, allowed clip, same release")
