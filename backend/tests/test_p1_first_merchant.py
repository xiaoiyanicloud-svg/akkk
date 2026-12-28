"""Regression tests for the first merchant's materials, guidance and deployment flow."""
from __future__ import annotations

from io import BytesIO
import json
from zipfile import ZipFile

import httpx
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import (
    DecodedStreamObject, DictionaryObject, NameObject,
)

from app.core.config import settings
from app.main import app
from app.services import extraction_svc
from tests.test_e5_extraction_and_coach import _upload_and_bind
from tests.test_p0_r2_remediation import (
    clean_r2_env, _approve, _create_product, _login, _make_png, _seed_simple_task, _upload_bind,
)
from tests.trial_test_helper import complete_all_real_trials


def _pdf_with_text_and_blank() -> bytes:
    out = BytesIO()
    pdf = PdfWriter()
    page = pdf.add_blank_page(width=300, height=400)
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): DictionaryObject({
            NameObject("/Type"): NameObject("/Font"), NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        })}),
    })
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 12 Tf 20 320 Td (MODEL RO-600G) Tj ET")
    page[NameObject("/Contents")] = pdf._add_object(stream)
    pdf.add_blank_page(width=300, height=400)
    pdf.write(out)
    return out.getvalue()


def test_p1_live_provider_runs_for_text_pdf_and_image_with_honest_coverage(monkeypatch):
    monkeypatch.setattr(settings, "dashscope_api_key", "fixture-only")
    monkeypatch.setattr(settings, "dashscope_base_url", "https://example.invalid/v1")
    monkeypatch.setattr(settings, "extraction_prices", {"fixture-text-version":(100,300)})
    async_client = httpx.AsyncClient
    requests = []

    def fake_provider(request):
        assert request.url.host == "example.invalid"
        body = json.loads(request.content)
        requests.append(body)
        assert "messages" in body and body["response_format"]["type"] == "json_object"
        image = isinstance(body["messages"][1]["content"], list)
        if image:
            data_url = body["messages"][1]["content"][1]["image_url"]["url"]
            assert data_url.startswith("data:image/png;base64,")
            payload = {"transcript": "MODEL RO-600G", "readable": True}
        else:
            payload = {"quotes": ["MODEL RO-600G", "unsupported invented quote"]}
        return httpx.Response(200, json={
            "model": "fixture-vision-version" if image else "fixture-text-version",
            "usage": {"prompt_tokens": 31, "completion_tokens": 7},
            "choices": [{"finish_reason": "stop", "message": {"content": json.dumps(payload)}}],
        })

    def local_client(**kwargs):
        return async_client(transport=httpx.MockTransport(fake_provider), **kwargs)

    monkeypatch.setattr(extraction_svc.httpx, "AsyncClient", local_client)
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        path = "/api/v1/merchant/extractions"
        for i, (name, raw, unit) in enumerate([
            ("manufacturer.txt", b"MODEL RO-600G", "char"),
            ("manufacturer.pdf", _pdf_with_text_and_blank(), "page"),
            ("panel.png", _make_png(), "image"),
        ]):
            src = _upload_and_bind(client, owner, receipt_key=f"p1_model_{i}", name=name, content=raw)
            r = client.post(path, headers=owner, json={
                "binding_id": src["binding_id"], "mode": "live_llm", "process_first_chunk": True,
            })
            assert r.status_code == 200, r.text
            result = r.json()
            assert result["resolved_model"] == ("fixture-vision-version" if unit == "image" else "fixture-text-version")
            assert result["usage"]["input_tokens"] == 31
            if unit == "image":
                assert result["usage"]["cost_fen"] is None and result["usage"]["cost_status"] == "unknown"
            else:
                assert result["usage"]["cost_fen"] == 0.0052 and result["usage"]["cost_status"] == "estimated"
            assert result["coverage"]["unit"] == unit
            facts = [c for c in result["candidates"] if c["field_code"] == "F004"]
            assert len(facts) == 1
            if unit == "page":
                assert facts[0]["locator"] == {"type": "pdf", "page": 1}
                follow = client.post(path + f"/{result['run_id']}/continue", headers=owner, json={}).json()
                assert follow["coverage"]["covered_units"] == follow["coverage"]["unread_units"] == 1
            if unit == "image":
                assert facts[0]["locator"]["type"] == "image"
                assert facts[0]["adoptable"] is False
        assert len(requests) == 3


def test_p1_legacy_migration_internal_and_model_choice_survives_reload():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        product = client.get("/api/v1/merchant/workspace", headers=owner).json()["products"][0]
        pid = product["id"]
        guide = product["guides"][0]["id"]
        materials = f"/api/v1/merchant/products/{pid}/guides/{guide}/materials/manual"
        old = client.post(materials, headers=owner, files={
            "file": ("labels.txt", b"MODEL RO-600G\nMODEL RO-800G"),
        }).json()["item"]
        path = materials + "/" + old["id"] + "/import"
        migrated = client.post(path, headers=owner).json()["receipt"]
        assert client.post(path, headers=owner).json()["receipt"]["source_version_id"] == migrated["source_version_id"]
        assert migrated["origin"] == "migration"
        assert migrated["bindings"][0]["rights"] == ["internal_read"]
        assert migrated["bindings"][0]["ai_allowed"] is False
        assert len(client.get("/api/v1/merchant/sources", headers=owner, params={"product_id": pid, "purpose_tag": "manual"}).json()["items"]) == 1
        route = "/api/v1/merchant/extractions"
        start = client.post(route, headers=owner, json={"binding_id": migrated["bindings"][0]["binding_id"], "process_first_chunk": True})
        assert start.status_code == 200, start.text
        run = start.json()
        run_url = route + "/" + run["run_id"]
        question = run["next_question"]["question_key"]
        assert not any(c["adoptable"] for c in run["candidates"])
        uncertain = client.post(run_url + "/answers", headers=owner, json={"question_key": question, "option_key": "uncertain"})
        assert uncertain.json()["coach"]["model_uncertain"] is True
        choice = client.post(run_url + "/answers", headers=owner, json={"question_key": question, "option_key": "pick:RO-600G"})
        assert choice.status_code == 200, choice.text
        updated = client.get(run_url, headers=owner).json()
        assert updated["coach"]["product_id"] == pid
        assert {c["proposed_value"]["model_code"] for c in updated["candidates"] if c["field_code"] == "F004"} == {"RO-600G"}
        assert updated["next_question"]["priority"] == "ready"


def test_p1_fit_gate_and_batch_requires_current_matching_sample():
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        pid = _create_product(client, owner, "FILTER-P1", "filterp1")
        merchant = f"/api/v1/merchant/products/{pid}"
        h5 = f"/api/h5/models/{pid}"
        src = _upload_bind(client, owner, pid, "fit_src")
        g = _seed_simple_task(client, owner, pid, src["binding_id"], prefix="fit", scene="fault", step_count=1)
        r = client.post(merchant + "/changes", headers=owner, json={
            "request_key": "fit_role",
            "operations": [{
                "item_id": g["task_id"], "item_kind": "task", "expected_rev": 1,
                "payload": {"title": "我要换滤芯", "scene": "fault", "maintenance_mode": "self_service",
                            "compatible_part": "F1-A", "compatibility_cue": "核对滤芯包装侧面的 F1-A 标签"},
                "refs": [
                    {"slot": "steps", "target_id": g["step_ids"][0], "target_rev": 1, "role": "dependency", "position": 0},
                    {"slot": "failure_exit", "target_id": g["exit_id"], "target_rev": 1, "role": "navigation", "position": 0},
                ],
                "evidence": [{"field_code": "ROOT", "binding_id": src["binding_id"], "grant_rev": 1,
                              "source_role": "manufacturer_doc", "originator": "厂家", "statement": "工程组确认 F1-A"}],
            }],
        })
        assert r.status_code == 200, r.text
        _approve(client, owner, pid, [
            (g["task_id"], 2, "tech", r.json()["applied"][0]["evidence_ids"]),
            (g["task_id"], 2, "ops", []),
        ], key="fit_auth")
        r = client.post(merchant + "/candidates", headers=owner, json={
            "request_key": "fit_freeze", "selected_items": [{"item_id": g["task_id"], "rev": 2}],
        })
        assert r.status_code == 200, r.text
        snap = r.json()["snapshot"]
        assert snap["scope_plan"]["required_trials"][0]["requires_fit_check"]
        complete_all_real_trials(client, owner, pid, snap, prefix="fitwalk")
        r = client.post(merchant + "/publications", headers=owner, json={
            "request_key": "fit_pub", "snapshot_id": snap["snapshot_id"], "manifest_digest": snap["manifest_digest"],
            "agreed": True, "authorized_name": "复验人",
        })
        assert r.status_code == 200, r.text
        event = r.json()["publication"]["event_id"]
        verify = {"action": "advance_step", "task_id": g["task_id"], "event_id": event}
        assert not client.post(h5 + "/verify-action", json=verify).json()["valid"]
        assert client.post(h5 + "/verify-action", json={**verify, "compatible_confirmed": True}).json()["valid"]
        sticker = {"entry_code": pid, "publication_id": event, "size": "50x30", "lang": "zh"}
        batch = "FILTER-P1-STD"
        bulk = merchant + "/stickers/bulk"
        check = merchant + "/stickers/sample-check"
        params = {**sticker, "batch_codes": [batch]}
        assert client.get(f"/api/v1/sticker/{pid}.svg?batch={batch}").status_code == 200
        assert client.post(bulk, headers=owner, json=params).status_code == 409
        from urllib.parse import urlparse, parse_qs
        status = merchant + "/stickers/status"
        design = {**sticker, "batch_code": batch}
        def state():
            return client.post(status, headers=owner, json=design).json()["status"]
        assert state() == "missing"
        code = ""
        for ix, result in enumerate(("pass", "fail", "pass")):
            if result == "pass":
                invalid = {**design, "request_key": f"no_scan_{ix}", "result": "pass", "receipt": code}
                assert client.post(check, headers=owner, json=invalid).status_code == 409
                start = {**design, "request_key": f"sample_start_{ix}", "result": "start"}
                assert client.post(check, headers=owner, json=start).status_code == 200
                assert state() == "waiting"
                assert client.post(bulk, headers=owner, json=params).status_code == 409
                wrong = client.get(f"/g/{pid}?batch=other&sample_receipt=123", follow_redirects=False)
                assert "sample_receipt" not in wrong.headers["location"]
                scan = client.get(f"/g/{pid}?batch={batch}", follow_redirects=False)
                code = parse_qs(urlparse(scan.headers["location"]).query)["sample_receipt"][0]
                assert client.post(check, headers=owner, json={**invalid, "receipt": code, "size": "60x40"}).status_code == 409
            record = client.post(check, headers=owner, json={
                **design, "request_key": f"sticker_sample_{ix}", "result": result, "receipt": code,
            })
            assert record.status_code == 200, record.text
            assert state() == result
            r = client.post(bulk, headers=owner, json=params)
            assert r.status_code == (200 if result == "pass" else 409), r.text[:250]
            if result == "pass":
                with ZipFile(BytesIO(r.content)) as out:
                    expected = client.get(f"/api/v1/sticker/{pid}.svg?batch={batch}&lang=zh")
                    assert out.read(out.namelist()[0]) == expected.content
        assert client.post(bulk, headers=owner, json={**params, "size": "60x40"}).status_code == 409
        stopped = client.post(merchant + "/suspensions", headers=owner, json={
            "request_key": "p1_sticker_stop", "expected_event_id": event, "reason": "样贴暂停",
        })
        assert stopped.status_code == 200, stopped.text
        assert client.post(bulk, headers=owner, json=params).status_code == 409



def test_p1_provider_failure_has_no_rule_fallback(monkeypatch):
    monkeypatch.setattr(settings, "dashscope_api_key", "fixture-only")
    original = httpx.AsyncClient
    calls = []
    def provider(request):
        calls.append(request)
        return httpx.Response(503, json={"error": "fixture"})
    monkeypatch.setattr(extraction_svc.httpx, "AsyncClient",
                        lambda **kwargs: original(transport=httpx.MockTransport(provider), **kwargs))
    with TestClient(app) as client:
        owner = _login(client, "purespring_boss")
        source = _upload_and_bind(client, owner, receipt_key="no_fallback", name="manual.txt", content=b"MODEL RO-600G")
        response = client.post("/api/v1/merchant/extractions", headers=owner, json={
            "binding_id": source["binding_id"], "mode": "live_llm", "process_first_chunk": True,
        })
        assert response.status_code == 200, response.text
        result = response.json()
        assert len(calls) == 1
        assert result["state"] == "failed"
        assert result["usage"]["cost_status"] == "unknown" and result["usage"]["cost_fen"] is None
        assert result["resolved_model"] is None
        assert result["coverage"]["covered_units"] == 0
        assert result["candidates"] == []
        assert result["chunks"][0]["error_code"] == "live_provider_http_503"


def test_p1_public_model_names_can_repeat_but_entries_stay_owned():
    with TestClient(app) as client:
        owner = _login(client, "nordheat_boss")
        result = client.post("/api/v1/merchant/products", headers=owner, json={
            "model_code": "RO-600G", "short_code": "nh-private-r", "name_i18n": {"zh": "重名产品"},
            "brand_name_i18n": {"zh": "独立商家"},
        })
        assert result.status_code == 200, result.text
        assert client.get("/api/h5/models/ro-600g").json()["id"] == "ro600"
        duplicate = client.post("/api/v1/merchant/products", headers=owner, json={
            "model_code": "ro-600g", "short_code": "nh-private-r2", "name_i18n": {"zh": "重复"},
            "brand_name_i18n": {"zh": "独立商家"},
        })
        assert duplicate.status_code == 409
        entries = client.get("/api/v1/merchant/entries", headers=owner).json()["items"]
        assert all(row["token_key"] != "ro-600g" for row in entries)
        blocked = client.get("/api/h5/models/nh-private-r?entry=ro-600g")
        assert blocked.status_code == 403
        cannot_reuse = client.post("/api/v1/merchant/products", headers=owner, json={
            "model_code": "OWN-1", "short_code": "ro-600g", "name_i18n": {"zh": "冲突"},
            "brand_name_i18n": {"zh": "独立商家"},
        })
        assert cannot_reuse.status_code == 409


def test_extraction_unpriced_attempt_never_hidden(monkeypatch):
    monkeypatch.setattr(settings,"extraction_prices",{"v":(100,300)})
    for tokens in (None, -1, True, "3"):
        assert extraction_svc._receipt_cost("v",dict(input_tokens=tokens,output_tokens=7)) is None
    assert extraction_svc._usage_view(dict(requests=2, priced_requests=1,microfen=5200), True)["cost_fen"] is None
    assert extraction_svc._usage_view(dict(requests=1, cost_fen=0), True)["cost_fen"] is None
