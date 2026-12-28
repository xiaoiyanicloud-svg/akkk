"""只读查询与操作任务共用同一冻结快照、有效性报告和试走会话。"""
from __future__ import annotations

from typing import Any

from fastapi import HTTPException

from app.services.official_state_svc import parse_audience_key, sanitize_public_item, sanitize_amazon_text


def freeze_lookup(audience, members, items, revisions, references):
    """只编译一个显式的适配入口，禁止将孤立事实当作可发布的答案。"""
    rows = {iid: revisions[iid, m["rev"]] for iid, m in members.items()
            if revisions[iid, m["rev"]].payload.get("lookup_kind") == "filter"}
    if not rows:
        return None
    roots = [row for row in rows.values() if items[row.item_id].item_kind == "presentation"]
    if len(roots) != 1:
        raise HTTPException(422, "请按面板选择一条已核准的适配查询，不能单独发布其依据")
    root = roots[0]
    scope = parse_audience_key(audience)
    panel = scope["variant"]
    if (root.payload.get("audience_key") != audience or panel != root.payload.get("variant")
            or panel.lower() in ("default", "unknown")):
        raise HTTPException(422, "面板与适配依据的核准范围不一致")
    deps = {}
    kinds = {"fit": "feature", "panel": "media", "device": "media", "service": "service"}
    for ref in references.get((root.item_id, root.rev), []):
        row = rows.get(ref.target_id)
        if (not row or row.rev != ref.target_rev or kinds.get(ref.slot) != items[row.item_id].item_kind
                or ref.slot in deps or ref.role != "dependency"):
            raise HTTPException(422, "适配查询依赖的对象、范围或修订不正确")
        deps[ref.slot] = row
    if not {"fit", "panel"} <= deps.keys() or len(rows) != len(deps) + 1:
        raise HTTPException(422, "适配查询须精确关联原表和面板图，请移除无关依据")
    fit = deps["fit"].payload
    service = deps["service"].payload if "service" in deps else {}
    marking = fit.get("marking")
    if (not deps["panel"].copy_binding_id or not marking or fit.get("variant") != panel
            or (service and (service.get("variant") != panel or service.get("professional") is not True))):
        raise HTTPException(422, "面板图片、技术适配或售后范围不一致")
    if scope["channel"] == "AMAZON_PURE_SUPPORT" and any(
        sanitize_amazon_text(v) != v for v in (panel, marking)
    ):
        raise HTTPException(422, "纯站内渠道的面板和标记不可含引流信息")
    return {
        "item_id": root.item_id, "rev": root.rev, "title": "查滤芯型号", "variant": panel,
        "marking": marking, "photo_id": deps["panel"].item_id,
        "device_id": deps["device"].item_id if "device" in deps else None,
        "professional": service.get("professional") is True,
        "summary_fields": [f for f in ("model", "panel", "observation") if f in service.get("summary_fields", [])],
        "members": {key: row.rev for key, row in rows.items()},
    }


def lookup_trials(bundle, keys):
    result = []
    groups = set()
    for aud in sorted(keys):
        row = bundle[aud].get("lookup")
        if not row:
            continue
        scope = parse_audience_key(aud)
        group = (scope["channel"], scope["lang"])
        paths = [("answer", row["variant"] + " · 查型号", "answer")]
        if group not in groups:
            paths.extend([("unknown", "面板无法辨认", "handoff"), ("failed", "已查仍亮", "handoff")])
            groups.add(group)
        for path, label, terminal in paths:
            result.append({
                "audience_key": aud, "case_key": f"lookup:{row['item_id']}:{row['rev']}:{path}",
                "path_kind": "lookup_" + path, "task_title": label, "task_id": None,
                "required_step_ids": [], "expected_terminal": terminal,
                "enforce_zero_external_links": scope["channel"] == "AMAZON_PURE_SUPPORT",
            })
    return result


def active_lookup(row, report):
    return (not report.whole_product_blocked and set(row["members"]) <= report.valid_item_ids
            and not set(row["members"]).intersection(report.expired_policy_ids)
            and row["photo_id"] in report.authorized_media_ids)


def lookup_view(*, pm, merchant, snap, validity, channel, lang, entry=None, variant=None,
                matched=True, trial=False, event_id=None, pack=None, spec=None) -> dict[str, Any] | None:
    """目录只给经许可的辨认图。即使只剩一款，仍需显式选择才返回型号。"""
    panels = []
    device_url = None
    answer = None
    fields = []
    found = False
    for aud, data in sorted(snap.public_bundle.items()):
        row = data.get("lookup")
        scope = parse_audience_key(aud)
        if (not row or scope["channel"] != channel or scope["lang"] != lang
                or scope["pack"] != (pack or "default") or scope["spec"] != (spec or "default")
                or scope["variant"] != row["variant"]):
            continue
        found = True
        report = validity.for_audience(aud)
        if not active_lookup(row, report):
            continue
        def media_url(iid):
            media = sanitize_public_item(
                "media", {}, model_id=pm.id, channel=channel, item_id=iid,
                authorized_media_ids=report.authorized_media_ids, for_trial=trial,
                snapshot_id=snap.snapshot_id, trial_audience_key=aud,
                media_query_params={**scope, "entry": entry},
            )
            return media["public_url"] if trial else media["public_url"] + "&event=" + event_id

        if row.get("device_id") and (not device_url or row["variant"] == variant):
            device_url = media_url(row["device_id"])
        photo = media_url(row["photo_id"])
        panels.append({"variant": row["variant"], "label": row["variant"], "photo_url": photo})
        if matched and variant and row["variant"] == variant:
            answer = {k: row[k] for k in ("variant", "marking", "professional", "item_id", "rev")}
            fields = row["summary_fields"]
    if not found:
        return None
    brand = (pm.config_json or {}).get("brand_name") or {}
    name = (brand.get(lang) if isinstance(brand, dict) else None) or merchant.name
    names = (pm.config_json or {}).get("product_name") or {}
    product_name = names.get(lang, "") if isinstance(names, dict) else ""
    if channel == "AMAZON_PURE_SUPPORT":
        name = sanitize_amazon_text(name)
        product_name = sanitize_amazon_text(product_name)
    return {
        "product_name": product_name, **({"device_url": device_url} if device_url else {}),
        "model": pm.code, "brand": name, "title": "查滤芯型号", "prompt": "你的面板和哪张图一样？",
        "panels": panels, "summary_fields": fields,
        "state": "answer" if answer else ("identify" if panels and matched and not variant else "unavailable"),
        **({"answer": answer} if answer else {}),
    }


def advance_lookup(state, req, view, event, data):
    """使用服务端重读的目标和快照修订判定终点，拒绝任意任务完成事件。"""
    path = req["path_kind"]
    answer = view.get("answer")
    if state.get("terminal_state"):
        raise HTTPException(409, "该路径已走到终点，请确认或重新开始")
    if event == "select_panel":
        if path == "lookup_answer" and answer and data.get("variant") == answer["variant"]:
            state["selection"] = answer["variant"]
            return
        if path == "lookup_unknown" and data.get("variant") == "unknown":
            state["selection"] = "unknown"
            return
    if event == "report_failed" and path == "lookup_failed":
        state["selection"] = "failed"
        return
    if (event == "read_answer" and path == "lookup_answer" and answer
            and state.get("selection") == answer["variant"]
            and all(data.get(k) == answer[k] for k in ("item_id", "rev", "variant", "marking"))):
        state["terminal_state"] = "answer"
    elif (event == "lookup_handoff" and path in ("lookup_unknown", "lookup_failed")
          and data.get("reason") == state.get("selection") == path.removeprefix("lookup_")):
        state["terminal_state"] = "handoff"
        state["handoff_opened"] = True
    else:
        raise HTTPException(422, "本次选择、型号或交接与必测路径不符，请按提示重新试走")
    state["verified_lookup"] = req["case_key"]
