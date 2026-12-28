"""首批查询发布。每个用例都在全新 SQLite 测试库和独立资料目录中运行。"""
import json
import sqlite3
from pathlib import Path
from uuid import uuid4
from fastapi.testclient import TestClient
from tests.test_p0_r2_remediation import (
    app, clean_r2_env, _login, _upload_bind, _make_png, _create_entry,
)


def key():
    return uuid4().hex


class Store:
    def __init__(self, client, pid, owner="purespring_boss", *, channel="STANDARD_DIRECT",
                 images=None, create=True, mark="Q7", code="Q7"):
        self.client = client
        self.pid = pid
        self.owner = _login(client, owner)
        self.url = f"/api/v1/merchant/products/{pid}"
        self.read = f"/api/h5/models/{pid}/published"
        self.support = f"/api/merchant/support/products/{pid}"
        if create:
            r = client.post("/api/v1/merchant/products", headers=self.owner, json={
                "model_code": code, "short_code": pid, "template_type": "water_v1",
                "name_i18n": {"zh": "厨下净水机"}, "brand_name_i18n": {"zh": "澄川净水" if mark == "Q7" else "乙店"},
                "channel_compliance_profile": channel,
            })
            assert r.status_code == 200, r.text
        table = (f"适配依据（隔离测试）\n型号|面板|完整标记\n{code}|圆环|{mark}-A\n{code}|横条|{mark}-B\n"
                 f"{code}|圆环|{mark}-A|技术|技术甲|确认适配\n{code}|横条|{mark}-B|技术|技术乙|确认适配\n"
                 f"{code}|横条|{mark}-B|售后|售后丙|专业人员更换")
        self.table = _upload_bind(client, self.owner, pid, key(), filename="适配表与回执.txt", content=table.encode())
        self.images = [_upload_bind(client, self.owner, pid, key(), filename=f"{name}.png",
                                    content=raw, rights=["internal_read", "display_copy", "public_display"])
                       for name, raw in zip(("圆环", "横条", "机身"), images or [
                           _make_png(), _make_png("#333333"), _make_png("#555555")])]
        self.base = None

    def handoff(self, variant="圆环"):
        view = self.client.get(self.read, params={
            "entry": self.pid, "lang": "zh", "variant": variant, "target": "lookup",
        }).json()
        return {**{k: view[k] for k in ("event_id", "entry_code", "variant", "lang", "pack", "spec")},
                "proof": view["support_proof"]}

    def support_get(self, actor, context, **options):
        params = {**context, **options}
        headers = {**actor, "X-Guide-Proof": params.pop("proof")}
        return self.client.get(self.support, params=params, headers=headers)

    def post(self, path, data, status=200):
        r = self.client.post(self.url + path, headers=self.owner, json={"request_key": key(), **data})
        assert r.status_code == status, (path, r.status_code, r.text[:480])
        return r.json()

    def review(self, row, line, duty="tech"):
        return self.post(f"/lookups/{row['item_id']}/review", {
            "expected_rev": row["rev"], "line": line, "duty": duty, "action": "approve",
            "confirmed_display": True, "confirmed_summary": True, "binding_id": self.table["binding_id"],
        })

    def prepare(self, index):
        draft = self.post("/lookups", {"variant": ("圆环", "横条")[index], "expected_rev": 0,
                                      "table_id": self.table["binding_id"], "line": 3 + index,
                                      "photo_id": self.images[index]["binding_id"],
                                      "device_id": self.images[2]["binding_id"]})
        return self.review(draft, 5 + index)

    def freeze(self, row, status=200):
        r = self.post("/candidates", {"base_event_id": self.base, "selected_items": [
            {"item_id": row["item_id"], "rev": row["rev"], "audience_keys": [row["audience_key"]]},
        ]}, status)
        if status == 200:
            self.snap = r["snapshot"]
            self.candidate = "/candidates/" + self.snap["snapshot_id"]
            self.cases = self.snap["scope_plan"]["required_trials"]

    def start(self, case):
        self.params = {k: case[k] for k in ("audience_key", "case_key")}
        self.params["manifest_digest"] = self.snap["manifest_digest"]
        r = self.post(self.candidate + "/trial-sessions", self.params)
        self.session = r["session_id"]
        return r["trial_view"]["lookup"]

    def event(self, event, status=200, **payload):
        return self.post(self.candidate + "/trial-sessions/" + self.session + "/events",
                         {"event_type": event, "payload": payload}, status)

    def check(self, status=200):
        self.post(self.candidate + "/checks", {**self.params, "executor_kind": "human_trial",
                                              "result": "pass", "trial_session_id": self.session}, status)

    def trial(self):
        for case in self.cases:
            path = case["path_kind"]
            if not path.startswith("lookup_"):
                from tests.trial_test_helper import run_real_trial_session
                run_real_trial_session(self.client, self.owner, self.pid, self.snap, case, request_key=key())
                continue
            view = self.start(case)
            if path == "lookup_answer":
                answer = view["answer"]
                self.event("select_panel", variant=answer["variant"])
                self.event("read_answer", **answer)
            else:
                assert "answer" not in view
                if path == "lookup_unknown":
                    self.event("select_panel", variant="unknown")
                else:
                    self.event("report_failed")
                self.event("lookup_handoff", reason=path.removeprefix("lookup_"))
            self.check()

    def publish(self, status=200):
        r = self.post("/publications", {"base_event_id": self.base, "snapshot_id": self.snap["snapshot_id"],
                                        "manifest_digest": self.snap["manifest_digest"], "agreed": True,
                                        "authorized_name": "测试经办人"}, status)
        if status == 200:
            self.base = r["publication"]["event_id"]

    def release(self, row):
        self.freeze(row)
        self.trial()
        self.publish()

    def narrow(self, index):
        photo = self.images[index]
        r = self.client.post(f"/api/v1/merchant/sources/{photo['source_id']}/bindings",
                             headers=self.owner, json={"product_id": self.pid, "request_key": key(),
                             "version_no": 1, "binding_id": photo["binding_id"], "expected_grant_rev": 1,
                             "decision": "grant", "rights": ["internal_read"]})
        assert r.status_code == 200, r.text


def test_lookup_catalog_trials_service_and_stale_copy(clean_r2_env):
    with TestClient(app) as client:
        s = Store(client, "q-read")
        cs = _login(client, "purespring_cs")
        ring = s.prepare(0)
        s.freeze({**ring, "audience_key": "STANDARD_DIRECT|zh|横条|default|default"}, 422)
        s.freeze(ring)
        s.publish(422)
        a = s.start(s.cases[0])["answer"]
        s.check(422)
        s.event("read_answer", 422, **a)
        s.event("select_panel", 422, variant="横条")
        s.event("select_panel", variant="圆环")
        s.event("read_answer", 422, **{**a, "marking": "Q7-B"})
        s.event("read_answer", 422, **{**a, "rev": a["rev"] + 1})
        s.event("open_handoff", 422)
        s.trial()
        s.publish()
        first = s.base
        for params in ({}, {"variant": "圆环"}, {"target": "lookup"}, {"target": "lookup", "variant": "横条"},
                       {"target": "lookup", "variant": "圆环", "pack": "fake"}):
            r = client.get(s.read, params=params)
            assert r.status_code == 200 and "Q7-A" not in r.text and "技术甲" not in r.text
        assert client.get(s.read + "?entry=no-entry").status_code == 404
        assert client.get(s.read + "?target=lookup&variant=圆环").json()["lookup"]["answer"]["marking"] == "Q7-A"
        assert client.get(s.support + "?channel=direct", headers=cs).status_code == 409
        original = s.handoff()
        assert "link" in s.support_get(cs, original, channel="direct").json()
        for field in original:
            forged = {field: "de" if field == "lang" else "invalid"}
            assert s.support_get(cs, original, **forged).status_code == 409, field
        row = s.prepare(1)
        s.freeze(row)
        assert len(s.cases) == 4
        assert "横条" not in client.get(s.read).text
        assert client.get(s.support + "?variant=横条", headers=cs).status_code == 409
        s.publish(422)
        s.trial()
        s.publish()
        assert client.get(s.support + "?event_id=" + first, headers=cs).status_code == 409
        assert s.support_get(cs, original).status_code == 409
        for service in (False, True):
            if service:
                s.release(s.review(row, 7, "after_sales"))
            assert not client.get(s.read).json()["has_scoped_tasks"]
            answer = client.get(s.read + "?target=lookup&variant=横条").json()["lookup"]
            assert answer["answer"]["professional"] is service
            assert "Q7-B" == answer["answer"]["marking"]
            assert "Q7-A" not in str(answer)
            latest = s.handoff("横条")
            reply = s.support_get(cs, latest).json()["reply"]
            assert ("专业人员" in reply) is service and "Q7-B" in reply
            assert not client.get(s.read + "?target=lookup&variant=圆环").json()["lookup"]["answer"]["professional"]
        s.post("/suspensions", {"expected_event_id": s.base, "reason": "测试紧急停发"})
        assert client.get(s.support + "?variant=横条", headers=cs).status_code == 409
        assert s.support_get(cs, latest).status_code == 423


def test_lookup_permissions_and_two_stores(clean_r2_env):
    with TestClient(app) as client:
        s = Store(client, "q-shop")
        cs = _login(client, "purespring_cs")
        s.release(s.prepare(0))
        _create_entry(client, s.owner, s.pid, "q-restricted", "AMAZON_PURE_SUPPORT")
        r = client.get("/g/q-restricted?entry=q-shop", follow_redirects=False)
        assert "entry=q-restricted" in r.headers["location"]
        assert client.get(s.read + "?entry=q-restricted&target=lookup&variant=圆环").status_code == 409
        assert client.get(s.support, headers=cs).status_code == 409
        context = s.handoff()
        assert s.support_get(cs, context).json()["link"] is None
        assert s.support_get(cs, context, channel="restricted").json()["link"] is None
        from urllib.parse import urlsplit, parse_qs
        link = urlsplit(s.support_get(cs, context, channel="direct").json()["link"])
        assert link.path == "/g/q-shop"
        assert parse_qs(link.query) == {"target": ["lookup"], "lang": ["zh"], "variant": ["圆环"],
                                        "pack": ["default"], "spec": ["default"]}
        other = Store(client, "q-second", owner="nordheat_boss", channel="AMAZON_PURE_SUPPORT", mark="乙")
        other.release(other.prepare(0))
        assert client.get(other.support, headers=cs).status_code == 404
        assert client.get(other.read + "?entry=q-shop").status_code == 403
        public = client.get(other.read + "?target=lookup&variant=圆环")
        assert "Q7-A" not in public.text and "乙-A" in public.text and "https:" not in public.text
        assert other.support_get(other.owner, other.handoff(), channel="direct").json()["link"] is None
        assert other.support_get(other.owner, context, channel="direct").status_code == 409


def test_lookup_revoke_during_trial_and_after_publication(clean_r2_env):
    with TestClient(app) as client:
        s = Store(client, "q-revoke")
        ring = s.prepare(0)
        s.release(ring)
        ring_image = client.get(s.read).json()["lookup"]["panels"][0]["photo_url"]
        assert client.get(ring_image).content == _make_png()
        row = s.prepare(1)
        s.freeze(row)
        case = next(c for c in s.cases if "横条" in c["audience_key"])
        s.start(case)
        s.narrow(1)
        s.event("select_panel", 409, variant="横条")
        s.check(409)
        s.publish(422)
        s.freeze(row, 422)
        assert client.get(ring_image).status_code == 200
        s.narrow(0)
        assert client.get(ring_image).status_code == 403
        assert "Q7-A" not in client.get(s.read + "?target=lookup&variant=圆环").text
        assert client.get(s.support + "?variant=圆环", headers=s.owner).status_code == 409


def test_lookup_publish_requires_intact_checklist_and_session(clean_r2_env):
    # 只在 pytest 建立的临时库模拟旧版缺项、孤立回执。最后还原并验证正常签发。
    with TestClient(app) as client, sqlite3.connect(Path(__file__).with_name(".test_akkk.db")) as db:
        s = Store(client, "q-incomplete")
        s.freeze(s.prepare(0))
        s.trial()
        s.check(409)
        snapshot_id = s.snap["snapshot_id"]
        for cases in ([], s.cases[:-1], s.cases):
            plan = {**s.snap["scope_plan"], "required_trials": cases}
            db.execute("UPDATE release_snapshots SET scope_plan=? WHERE snapshot_id=?", (json.dumps(plan), snapshot_id))
            db.commit()
            if cases != s.cases:
                s.publish(422)
        stmt = "UPDATE release_checks SET reused_check_id=? WHERE snapshot_id=? AND case_key=? AND executor_kind='human_trial'"
        for ref in (None, "stale-session", s.session):
            db.execute(stmt, (ref, snapshot_id, s.params["case_key"]))
            db.commit()
            if ref != s.session:
                s.publish(422)
        s.publish()


def publish_mixed_guide(s):
    from tests.test_p0_r2_remediation import _seed_simple_task

    table = _upload_bind(s.client, s.owner, s.pid, key())
    common = _seed_simple_task(s.client, s.owner, s.pid, table["binding_id"], prefix="common",
                               title="首次使用前检查")
    scoped = _seed_simple_task(s.client, s.owner, s.pid, table["binding_id"], prefix="scoped",
                               title="横条面板操作")
    rows = [s.prepare(i) for i in range(2)]
    scopes = [row["audience_key"] for row in rows]
    items = [{"item_id": row["item_id"], "rev": row["rev"], "audience_keys": [row["audience_key"]]}
             for row in rows]
    items.extend([
        {"item_id": common["task_id"], "rev": 1, "audience_keys": scopes},
        {"item_id": scoped["task_id"], "rev": 1, "audience_keys": [scopes[1]]},
    ])
    s.snap = s.post("/candidates", {"base_event_id": None, "selected_items": items})["snapshot"]
    s.candidate = "/candidates/" + s.snap["snapshot_id"]
    s.cases = s.snap["scope_plan"]["required_trials"]
    s.trial()
    s.publish()


def test_lookup_common_and_scoped_guidance_coexist(clean_r2_env):
    with TestClient(app) as client:
        s = Store(client, "q-mixed", code="Q8", mark="Q8")
        publish_mixed_guide(s)
        home = client.get(s.read).json()
        assert home["has_scoped_tasks"]
        assert [task["payload"]["title"] for task in home["tasks"]] == ["首次使用前检查"]
        assert len(home["lookup"]["panels"]) == 2
        assert "Q8-B" not in str(home)
        assert len(client.get(s.read + "?variant=横条").json()["tasks"]) == 2
        assert len(client.get(s.read + "?variant=圆环").json()["tasks"]) == 1
        # 只有旧任务和分款适配表的首页没有可交接的公共引用。不能借用某款的凭据。
        cs = _login(client, "purespring_cs")
        entry = client.get(s.read, params={"entry": s.pid, "lang": "zh", "variant": "default",
                                           "target": "lookup"}).json()
        assert "support_proof" not in entry
        request = dict(s.handoff("圆环"), variant="default", question="外盒写着 Q8-B，没拆封",
                       channel="restricted", confirmed=True)
        assert client.post(s.support + "/assist", headers=cs, json=request).status_code == 409
