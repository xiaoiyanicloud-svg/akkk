"""Shared test helper performing REAL server-persisted interactive trial sessions."""
from __future__ import annotations

from fastapi.testclient import TestClient


def run_real_trial_session(
    client: TestClient,
    owner_headers: dict[str, str],
    product_id: str,
    snap: dict,
    rc: dict,
    *,
    request_key: str,
    external_links_count: int = 0,
) -> dict:
    """Start a server trial session, walk every mandatory state in order, and record pass."""
    sid = snap["snapshot_id"]
    md = snap["manifest_digest"]
    start = client.post(
        f"/api/v1/merchant/products/{product_id}/candidates/{sid}/trial-sessions",
        headers=owner_headers,
        json={
            "request_key": f"sess_{request_key}",
            "manifest_digest": md,
            "audience_key": rc["audience_key"],
            "case_key": rc["case_key"],
        },
    )
    assert start.status_code == 200, start.text
    session_id = start.json()["session_id"]

    ev_url = f"/api/v1/merchant/products/{product_id}/candidates/{sid}/trial-sessions/{session_id}/events"
    path_kind = rc["path_kind"]
    req_steps = list(rc.get("required_step_ids") or [])

    if rc.get("requires_fit_check") and path_kind in ("success", "handoff"):
        r = client.post(ev_url, headers=owner_headers, json={"event_type": "confirm_fit"})
        assert r.status_code == 200, r.text

    if path_kind == "success":
        if rc.get("requires_safety_ack"):
            r = client.post(ev_url, headers=owner_headers, json={"event_type": "ack_safety"})
            assert r.status_code == 200, r.text
        for step_id in req_steps:
            r = client.post(
                ev_url,
                headers=owner_headers,
                json={"event_type": "advance_step", "payload": {"step_id": step_id}},
            )
            assert r.status_code == 200, r.text
        r = client.post(
            ev_url,
            headers=owner_headers,
            json={"event_type": "confirm_result", "payload": {"result_choice": "completed"}},
        )
        assert r.status_code == 200, r.text
    elif path_kind == "handoff":
        if rc.get("requires_safety_ack"):
            r = client.post(ev_url, headers=owner_headers, json={"event_type": "ack_safety"})
            assert r.status_code == 200, r.text
        if req_steps:
            r = client.post(
                ev_url,
                headers=owner_headers,
                json={"event_type": "advance_step", "payload": {"step_id": req_steps[0]}},
            )
            assert r.status_code == 200, r.text
        r = client.post(ev_url, headers=owner_headers, json={"event_type": "open_handoff", "payload": {"fit_choice": "unclear"}})
        assert r.status_code == 200, r.text
    elif path_kind == "unknown_variant":
        r = client.post(ev_url, headers=owner_headers, json={"event_type": "view_scope_options"})
        assert r.status_code == 200, r.text
        r = client.post(ev_url, headers=owner_headers, json={"event_type": "confirm_scope_picker"})
        assert r.status_code == 200, r.text

    chk = client.post(
        f"/api/v1/merchant/products/{product_id}/candidates/{sid}/checks",
        headers=owner_headers,
        json={
            "request_key": request_key,
            "manifest_digest": md,
            "audience_key": rc["audience_key"],
            "case_key": rc["case_key"],
            "executor_kind": "human_trial",
            "result": "pass",
            "trial_session_id": session_id,
            "observed": {"external_links_count": external_links_count},
        },
    )
    assert chk.status_code == 200, chk.text
    return chk.json()


def complete_all_real_trials(
    client: TestClient,
    owner_headers: dict[str, str],
    product_id: str,
    snap: dict,
    *,
    prefix: str = "tr",
) -> None:
    for idx, rc in enumerate(snap["scope_plan"]["required_trials"]):
        run_real_trial_session(
            client,
            owner_headers,
            product_id,
            snap,
            rc,
            request_key=f"{prefix}_{idx}_{rc['case_key']}",
        )
