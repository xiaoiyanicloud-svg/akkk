"""L07 的冻结与双端投影。只对完整、已授权的整项目录开放。"""
from __future__ import annotations

from collections import defaultdict
from hashlib import sha256
import json
import re

from fastapi import HTTPException

from app.core.config import has_loopback_origins, settings

PROTOCOL_VERSION = 1


def release_enabled() -> bool:
    """只由服务端配置授权本地实施，客户端、演练账号和请求参数均不能提权。"""
    if (settings.guide_release_mode != "local" or settings.ops_environment == "field"
            or not settings.database_url.startswith("sqlite+aiosqlite:///")
            or len(settings.app_secret.strip()) < 32
            or settings.app_secret == type(settings).model_fields["app_secret"].default):
        return False
    return has_loopback_origins()


def require(ok, message="指南证据、修订或依赖不完整，请重新核对"):
    if not ok:
        raise HTTPException(409, message, headers={"Cache-Control": "no-store"})


def meta(ir):
    return ((ir.field_state or {}).get("gi1") or {}) if ir is not None else {}


def is_guide_snapshot(snap):
    return ("guide_protocol" in (snap.permit_manifest or {})
            or any("guide_targets" in sl for sl in (snap.public_bundle or {}).values())
            or any(str(c.get("path_kind", "")).startswith("guide_")
                   for c in (snap.scope_plan or {}).get("required_trials", [])))


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return sha256(raw.encode("utf-8")).hexdigest()


def _locator(ev, line, lang="zh"):
    pos = ev.locator or {}
    require(ev.excerpt and ev.binding_id and ev.grant_rev and type(line) is int and line > 0)
    is_en = lang == "en"
    if pos.get("type") == "pdf":
        page = pos.get("page")
        require(type(page) is int and page > 0 and pos.get("note") == f"全件第 {line} 行")
        return f"Official Source · Page {page} · Line {line}" if is_en else f"厂家资料 · 第 {page} 页 · 全件第 {line} 行"
    if pos.get("type") == "text" and "paragraph" in pos:
        prefix = f"全件第 {line} 行 · "
        value = pos["paragraph"]
        m = re.fullmatch(
            r"正文第 ([1-9]\d{0,5}) (段 · 段内|表 · 表内)第 ([1-9]\d{0,5}) 行", value[len(prefix):]
        ) if isinstance(value, str) and value.startswith(prefix) else None
        require(m is not None)
        if is_en:
            kind = "Table" if m[2].startswith("表") else "Paragraph"
            return f"Official Source · {kind} {m[1]} · Line {m[3]}"
        return "厂家资料 · " + value[len(prefix):]
    require(pos.get("type") == "text" and type(pos.get("start")) is int
            and pos["start"] >= 0 and pos.get("end") == pos["start"] + len(ev.excerpt))
    return f"Official Source · Line {line}" if is_en else f"厂家资料 · 第 {line} 行"


def freeze_guides(aud, members, items, revs, refs, evidence):
    """只接受 L07 根与同轮、同切片、同根的精确依赖。禁止新旧对象互挂。"""
    if not any("gi1" in (revs[iid, m["rev"]].field_state or {}) for iid, m in members.items()):
        return []
    from app.services.guide_objects import ALLOWED_EXITS, KINDS, SCENES, allows_link, context_note
    from app.services.guide_parse import _safe_text, guidance_from_line
    from app.services.ling_svc import has_private_text
    from app.services.official_state_svc import AMAZON_FORBIDDEN_WORDS

    rows = {iid: revs[(iid, m["rev"])] for iid, m in members.items()}
    groups = defaultdict(set)
    for iid, ir in rows.items():
        info = meta(ir)
        require(bool(info) == ("gi1" in (ir.field_state or {})))
        if info:
            require(info.get("schema") == 1 and info.get("scope") == aud and info.get("root")
                    and info.get("request") and ir.source_locale == aud.split("|")[1])
            groups[info["root"]].add(iid)
        for edge in refs.get((iid, ir.rev), []):
            target = rows.get(edge.target_id)
            if info or meta(target):
                require(target and info and edge.role == "dependency" and edge.target_rev == target.rev
                        and meta(target).get("root") == info["root"]
                        and meta(target).get("request") == info["request"])

    def text(value, *, optional=False):
        if optional and value in (None, ""):
            return ""
        require(_safe_text(value) and not has_private_text(value) and not AMAZON_FORBIDDEN_WORDS.search(value)
                and not any(v in value.lower() for v in ("://", "www.", "mailto:", "tel:", "javascript:")))
        return value

    def slots(iid, allowed):
        row = rows[iid]
        found = defaultdict(list)
        edges = sorted(refs.get((iid, row.rev), []), key=lambda r: (r.slot, r.position))
        for edge in edges:
            slot = edge.slot
            require(slot in allowed and items[edge.target_id].item_kind == allowed[slot]
                    and edge.position == len(found[slot]) and (slot == "steps" or not found[slot]))
            found[slot].append(edge.target_id)
        return found

    result = []
    for root, ids in sorted(groups.items()):
        require(root in ids and not items[root].owner_item_id)
        ir = rows[root]
        pl = ir.payload
        row = meta(ir).get("target") or {}
        related = row.get("related")
        if related:
            other = rows.get(related)
            require(related != root and related in groups and other and other.rev == row.get("related_rev")
                    and allows_link(row, meta(other)["target"]),
                    "关联目标未同版选入或已有更新，请在原项目重新选择后续指南并核准")
        category = pl.get("category")
        require(category in KINDS and pl.get("kind") in KINDS[category]
                and pl.get("scope") in ("product", "accessory") and pl.get("audience_key") == aud
                and pl.get("guide_kind") == "root" and pl.get("recordable") is False
                and items[root].item_kind == ("manual" if category == "manual" else "task")
                and pl.get("scene") == SCENES.get(category))
        fields = ("category", "kind", "scope", "title", "summary", "prerequisite", "aliases")
        require(all(k in row and row[k] == pl.get(k) for k in fields))
        docs = [ev for ev in evidence.get((root, ir.rev), []) if ev.source_role == "manufacturer_doc"]
        require(len(docs) == 1)
        aud_lang = aud.split("|")[1]
        source = _locator(docs[0], row.get("line"), aud_lang)
        context = meta(ir).get("context")
        if context is not None:
            require(len(context) in (1, 2) and docs[0].scope_note == context_note(context)
                    and all(isinstance(r["line"], int) and 0 < r["line"] < row["line"] for r in context),
                    "型号或标题的依据不完整")
        # 老稿不增加新语义。新版只公开有同版证据且可对客展示的条件或准备事项。
        guidance = meta(ir).get("guidance")
        if guidance:
            require(guidance == guidance_from_line(docs[0].excerpt), "指南条件与厂家原件不一致")
            if guidance.get("preparation"):
                require(category == "install" and pl["kind"] == "professional")
                for part in guidance["preparation"]:
                    text(part)
            if guidance.get("stop_condition"):
                require(category == "use" and pl["kind"] == "action")
                text(guidance["stop_condition"])
            if guidance.get("care"):
                require(category == "use" and pl["kind"] ==
                        ("action" if guidance["care"] == "personal" else "professional"))
        links = slots(root, {"steps": "step", "device": "media", "photo": "media", "wrong": "media", "visibility": "presentation",
                             "safety": "safety", "failure_exit": "service"})
        visibility = row.get("visibility", [])
        require(visibility in (["public"], ["public", "assistant"]) and links["visibility"]
                and rows[links["visibility"][0]].payload.get("visibility") == visibility,
                "请先明确授权该目标的公开展示用途")
        children = [cid for values in links.values() for cid in values]
        require(len(children) == len(ids) - 1 and set(children) == ids - {root})
        for cid in children:
            child = rows[cid]
            require(items[cid].owner_item_id == root and child.payload.get("guide_kind") == items[cid].item_kind)
            if items[cid].item_kind != "step":
                slots(cid, {})
            if items[cid].item_kind != "media":
                evs = evidence.get((cid, child.rev), [])
                require(len(evs) == 1 and evs[0].source_role == "manufacturer_doc"
                        and all(getattr(evs[0], k) == getattr(docs[0], k)
                                for k in ("binding_id", "grant_rev", "locator", "excerpt")))
        require(bool(links["safety"]) == bool(pl["prerequisite"])
                and bool(links["failure_exit"]) == (category != "manual")
                and bool(links["photo"]) == bool(row.get("photo_id"))
                and bool(links["wrong"]) == bool(row.get("wrong_id"))
                and bool(links["device"]) == bool(meta(ir).get("device")))
        if links["safety"]:
            require(rows[links["safety"][0]].payload.get("text") == pl["prerequisite"])
        exit_text = ""
        if links["failure_exit"]:
            exit_text = rows[links["failure_exit"][0]].payload.get("summary")
            require(exit_text in ALLOWED_EXITS)
        steps = []
        require(links["steps"] and len(links["steps"]) == len(row.get("steps", [])))
        if links["wrong"]:
            require(links["photo"] and pl["kind"] == "action" and row["wrong_id"] != row["photo_id"]
                    and type(row.get("wrong_step")) is int and 0 <= row["wrong_step"] < len(links["steps"]))
        for index, sid in enumerate(links["steps"]):
            child = rows[sid]
            payload = child.payload
            expected = row["steps"][index]
            require(slots(sid, {"media": "media"})["media"] == links["photo"]
                    and payload.get("media_ids") == links["photo"])
            out = {"item_id": sid, "rev": child.rev}
            for field in ("title", "instruction", "expected_result", "location", "help_question", "help_text"):
                require(payload.get(field) == expected.get(field))
                out[field] = text(payload.get(field), optional=field not in ("title", "instruction"))
            if "x" in payload or "y" in payload:
                for field in ("x", "y"):
                    value = payload.get(field)
                    require(links["photo"] and value == expected.get(field)
                            and type(value) in (int, float) and 0 <= value <= 100)
                    out[field] = value
            steps.append(out)
        result.append({
            "item_id": root, "rev": ir.rev, "category": category, "kind": pl["kind"],
            "ai_citable": "assistant" in visibility,
            "scope": pl["scope"], "title": text(pl["title"]), "source": source,
            "summary": text(pl["summary"], optional=True), "aliases": [text(v) for v in pl["aliases"]],
            "prerequisite": text(pl["prerequisite"], optional=True), "steps": steps,
            "failure": exit_text if links["failure_exit"] else "", "recordable": False,
            **({"guidance": guidance} if guidance else {}),
            **({"related_id": related, "related_rev": row["related_rev"]} if related else {}),
            "_members": {iid: rows[iid].rev for iid in sorted(ids)},
            "_photo": next(iter(links["photo"]), None), "_device": next(iter(links["device"]), None),
            "_device_source": digest(meta(ir)["device"]) if links["device"] else None,
            **({"_wrong": links["wrong"][0], "_wrong_step": row["wrong_step"]} if links["wrong"] else {}),
        })
    return result


def member_ids(sl):
    return {iid for target in sl.get("guide_targets", []) for iid in target["_members"]}


def invalidate_groups(sl, report, denied):
    """一个目标的撤权同步收回全部文字与图片，不影响无关目标。"""
    for target in sl.get("guide_targets", []):
        ids = set(target["_members"])
        if (ids <= report.valid_item_ids and ids.isdisjoint(report.expired_policy_ids)
                and ids.isdisjoint(denied)):
            continue
        for iid in ids:
            report.valid_item_ids.discard(iid)
            report.authorized_media_ids.discard(iid)
            report.media_binding_map.pop(iid, None)
            report.invalid_items.setdefault(iid, [denied.get(iid, "所属指南的许可或核准已失效")])


def projection(snap, view):
    """仅从缩窄后的同一完整切片出目录。目标必须与白名单成员逐一相符。"""
    if not is_guide_snapshot(snap):
        return {}
    aud = view.get("audience_key")
    sl = (snap.public_bundle or {}).get(aud, {})
    if aud and not sl.get("guide_targets"):
        return {}
    targets = []
    directory = {"brand": "", "product_name": "", "targets": targets}
    if (not aud or view.get("needs_scope_selection") or not view.get("scope_matched")
            or aud != "|".join(view.get(k) or "" for k in ("locked_channel", "lang", "variant", "pack", "spec"))):
        return {"directory": directory}
    items = view["items"]
    identities = [it["payload"] for it in items.values() if it["item_kind"] == "identity"]
    if len(identities) == 1:
        directory.update(brand=identities[0].get("brand_name") or "",
                         product_name=identities[0].get("model_name") or "")
    devices = {}
    for raw in sl.get("guide_targets", []):
        if not all(items.get(iid, {}).get("rev") == rev for iid, rev in raw["_members"].items()):
            continue
        safe = {k: raw[k] for k in ("item_id", "rev", "category", "kind", "scope", "title", "source", "ai_citable",
                                   "summary", "aliases", "prerequisite", "failure", "recordable")}
        safe["steps"] = [dict(step) for step in raw["steps"]]
        if raw.get("guidance"):
            safe["guidance"] = raw["guidance"]
        for slot in ("_photo", "_device", "_wrong"):
            if not raw.get(slot):
                continue
            url = items[raw[slot]]["payload"].get("public_url")
            require(url and url.startswith("/api/"))
            if slot == "_device":
                # 每个目标有独立的受控媒体地址。只合并经过核准的同一原件，不按标题猜图。
                devices.setdefault(raw["_device_source"], url)
            elif slot == "_wrong":
                safe["steps"][raw["_wrong_step"]]["wrong_url"] = url
            else:
                safe["photo_url"] = url
                for step in safe["steps"]:
                    step["photo_url"] = url
        targets.append(safe)
    # 仅向有效导航公开目标号。失效的后续项不应遮掉仍有效的说明，也不能被跳转访问。
    visible = {(t["item_id"], t["rev"]): t for t in targets}
    for raw in sl.get("guide_targets", []):
        source = visible.get((raw["item_id"], raw["rev"]))
        if source and (raw.get("related_id"), raw.get("related_rev")) in visible:
            source.update(related_id=raw["related_id"], related_rev=raw["related_rev"])
    if len(devices) == 1:
        directory["device_url"] = next(iter(devices.values()))
    return {"directory": directory}
