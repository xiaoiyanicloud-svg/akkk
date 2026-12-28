"""C06–C08，使用本轮隔离样本验证原表、厂家回执与私有修订。"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from tests.test_p0_r2_remediation import (
    clean_r2_env, _create_product, _login, _make_png, _upload_bind,
)


@pytest.fixture
def studio(clean_r2_env):
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "Q7", "studio-q7")
        table = _upload_bind(client, owner, pid, "table", content=(
            "测试用适配表\n机型|面板|盒标\nQ7|圆环|Q7-A\nQ7|横条|Q7-B\n"
            "Q8|横条|Q8-C\nQ7|横条|Q7-B|技术|张工|确认适配\n"
            "Q7|圆环|Q7-A|技术|张工|确认适配\nQ7|横条|Q7-B|售后|李工|专业人员更换\n"
            "Q7|横条|Q7-B|技术|张工|暂不确认适配"
        ).encode())
        photo = _upload_bind(client, owner, pid, "panel", filename="panel.png", content=_make_png(),
                             rights=["internal_read", "display_copy", "public_display"])
        body = dict(request_key="save", expected_rev=0, variant="横条",
                    table_id=table["binding_id"], line=4, photo_id=photo["binding_id"])
        yield client, owner, f"/api/v1/merchant/products/{pid}", body


def test_lookup_row_selection_revision_and_tenant(studio):
    client, owner, url, draft = studio
    path = url + "/lookups"
    other = _login(client, "nordheat_boss")
    cs = _login(client, "purespring_cs")
    for auth, status in [(other, 404), (cs, 403)]:
        assert client.get(path, headers=auth).status_code == status
        assert client.post(path, headers=auth, json=draft).status_code == status
    for line in (3, 5, 6, 99):
        assert client.post(path, headers=owner, json={**draft, "line": line}).status_code == 422
    assert client.get(url + "/work", headers=owner).json()["items"] == []
    result = client.post(path, headers=owner, json=draft)
    assert result.status_code == 200, result.text
    first = result.json()
    assert first["marking"] == "Q7-B" and first["rev"] == 1 and not first.get("tech")
    assert client.post(path, headers=owner, json=draft).json() == first
    assert client.post(path, headers=owner, json={**draft, "line": 3, "variant": "圆环"}).status_code == 409
    assert client.post(path, headers=owner, json={**draft, "request_key": "stale"}).status_code == 409
    work = client.get(url + "/work", headers=owner).json()
    assert all(not item["decisions"] for item in work["items"])
    assert {i["item_kind"] for i in work["items"]} == {"feature", "presentation", "media"}
    assert client.get(path, headers=owner).json()["online"] == []
    assert client.post(url + "/candidates", headers=owner, json={
        "request_key": "draft_freeze", "selected_items": [{"item_id": first["item_id"],
        "rev": 1, "audience_keys": [first["audience_key"]]}],
    }).status_code in (409, 422)


def test_lookup_receipts_are_pinned_to_variant_and_duty(studio):
    client, owner, url, draft = studio
    path = url + "/lookups"
    row = client.post(path, headers=owner, json=draft).json()
    review = path + "/" + row["item_id"] + "/review"
    tech = dict(request_key="tech", expected_rev=row["rev"], binding_id=draft["table_id"],
                duty="tech", line=6, action="approve", confirmed_display=True)
    for invalid in ({"line": 7}, {"line": 8}, {"line": 9}, {"confirmed_display": False}):
        assert client.post(review, headers=owner, json={**tech, **invalid}).status_code == 422
    approved = client.post(review, headers=owner, json=tech)
    assert approved.status_code == 200, approved.text
    assert client.post(review, headers=owner, json=tech).json() == approved.json()
    assert approved.json()["tech"]["person"] == "张工" and not approved.json().get("service")
    after = {**tech, "line": 8, "duty": "after_sales", "request_key": "service", "confirmed_summary": True}
    assert client.post(review, headers=owner, json=after).status_code == 409
    after["expected_rev"] = approved.json()["rev"]
    missing_ack = client.post(review, headers=owner, json={**after, "confirmed_summary": False})
    assert missing_ack.status_code == 422
    service = client.post(review, headers=owner, json=after)
    assert service.status_code == 200, service.text
    assert service.json()["service"]["person"] == "李工"
    assert service.json()["tech"] == approved.json()["tech"]
    work = client.get(url + "/work", headers=owner).json()
    assert all(item["approval"]["status"] == "approved" for item in work["items"])
    feature = next(i for i in work["items"] if i["item_kind"] == "feature")
    assert {e["source_role"] for e in feature["evidence"]} == {"manufacturer_doc", "manufacturer_reply"}
    assert feature["decisions"][0]["business_person"] != feature["decisions"][0]["recorded_by"]
    withdrawn = client.post(review, headers=owner, json={
        **after, "expected_rev": service.json()["rev"], "action": "withdraw", "request_key": "withdraw",
    })
    assert withdrawn.status_code == 200, withdrawn.text
    assert not withdrawn.json().get("service") and withdrawn.json()["tech"] == approved.json()["tech"]
    assert client.get(path, headers=owner).json()["online"] == []


def test_lookup_wrong_image_rights_or_other_product_rejected(studio):
    client, owner, url, draft = studio
    pid = url.split("/")[-1]
    other_id = _create_product(client, owner, "Q8", "studio-q8")
    wrong = _upload_bind(client, owner, other_id, "other", filename="other.png", content=_make_png(),
                         rights=["internal_read", "display_copy", "public_display"])
    hidden = _upload_bind(client, owner, pid, "hidden", filename="hidden.png", content=_make_png())
    for source in (wrong, hidden):
        for field in ("photo_id", "device_id"):
            result = client.post(url + "/lookups", headers=owner, json={
                **draft, field: source["binding_id"],
            })
            assert result.status_code == 422, result.text
    assert client.get(url + "/work", headers=owner).json()["items"] == []


def test_scope_keeps_registered_service_private_until_explicitly_selected(clean_r2_env):
    from tests.test_lookup_release import Store
    with TestClient(app) as client:
        s = Store(client, "scope-lookup")
        s.release(s.prepare(0))
        fit = s.prepare(1)
        route = f"/lookups/{fit['item_id']}/scope"
        s.post(route, {"expected_rev": fit["rev"], "include_service": True}, 422)
        full = s.review(fit, 7, "after_sales")
        private = s.post(route, {"expected_rev": full["rev"], "include_service": False})
        assert private["service"] is None and private["deferred_service"] == full["service"]
        assert private["targets"]["fit"] == full["targets"]["fit"]
        s.release(private)
        data = client.get(s.url + "/lookups", headers=s.owner).json()
        assert not any(r.get("service") or r.get("deferred_service") for r in data["online"])
        query = {"variant": "横条", "target": "lookup"}
        before = client.get(s.read, params=query).json()["lookup"]
        assert not before["answer"]["professional"] and not before["summary_fields"]
        s.post(route, {"expected_rev": full["rev"], "include_service": True}, 409)
        both = s.post(route, {"expected_rev": private["rev"], "include_service": True})
        assert both["targets"]["service"] == full["targets"]["service"]
        assert not client.get(s.read, params=query).json()["lookup"]["answer"]["professional"]
        s.release(both)
        assert client.get(s.read, params=query).json()["lookup"]["answer"]["professional"]
