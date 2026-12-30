"""L07 私有向导。复用现有档案事务，新稿与核准分开，全程不签发。"""
from __future__ import annotations

import hmac
import re
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError, OperationalError

from app.core.config import settings
from app.models.db_models import ItemRevision, Merchant, ProductModel, ReviewDecision
from app.schemas.guide import ProductCreateRequest
from app.services import knowledge_studio_svc as studio, merchant_svc, official_state_svc as official
from app.services import guide_parse as parse, guide_directory
from app.services.guide_objects import allows_link, context_of, context_note, group, make_operations, object_id, validate_value
from app.services.guide_sources import Sources, require, scope, PREFIX, TAG


def _meta(item):
    return item["revision"]["field_state"].get("gi1") or {}


def _root(item):
    return _meta(item).get("root") == item["item_id"]


def _reviewed(item):
    # 可见状态以本修订、当前职责最新决定、真实证据集合为准。
    checks = item["approval"]
    if checks["status"] != "approved":
        return False
    ids = {d["decision_id"] for d in checks["duties"] if d["action"] == "approve"}
    current = [d for d in item["decisions"] if d["decision_id"] in ids]
    return len(current) == len(checks["required_duties"]) and all(
        d["field_code"] == "ROOT" and d["member_key"] == "root"
        and (d.get("authority_ref") or "").startswith(PREFIX)
        and d["evidence_set"] for d in current)


def _link_slots(meta):
    return ["text"] + [
        s for s, bid in (
            ("photo", meta["target"].get("photo_id")),
            ("device", meta.get("device")),
            ("wrong", meta["target"].get("wrong_id")),
        ) if bid
    ]


class GuideIntake:
    def __init__(self, db, actor, merchant):
        self.db, self.actor, self.m = db, actor, merchant
        self.sources = Sources(db, merchant, actor)
        require(actor.merchant_id == merchant.id and actor.role == "owner" and actor.is_active,
                "仅本店有效负责人可操作", 403)

    def channel(self, pm):
        if pm:
            return official._default_channel_for_model(pm, self.m)
        return "AMAZON_PURE_SUPPORT" if self.m.cross_border_mode else "STANDARD_DIRECT"

    async def model(self, code):
        if not code:
            return None
        rows = (await self.db.scalars(select(ProductModel).where(
            ProductModel.merchant_id == self.m.id, func.lower(ProductModel.code) == code.lower()
        ).limit(2))).all()
        require(len(rows) <= 1, "本店存在同码档案，请先人工核对", 409)
        return rows[0] if rows else None

    async def packet(self, body):
        code = body.get("model_code")
        known = await self.model(code)
        pid = known.id if known else None
        channel = self.channel(known)
        sources = {}
        for pin in sorted(body["bindings"], key=lambda r: r["binding_id"]):
            require(pin["binding_id"] not in sources, "同一原件许可不能重复提交")
            src = await self.sources.load(pin, pid, channel)
            sources[pin["binding_id"]] = src
        require(len({s.version.digest for s in sources.values()}) == len(sources), "同一内容请只选择一份")
        files = [s.file for s in sources.values()]
        # 先用各自的授权用途筛选再去重，不能让用途受限的同值行覆盖可采用来源。
        inputs = [{**s.file, "allowed_categories": {category for category, tag in TAG.items()
                                                    if not s.grant.purpose_tags or tag in s.grant.purpose_tags}}
                  for s in sources.values()]
        parsed = parse.parse_files(inputs, model_code=code, consent=body["consent"])
        require(len(parsed["models"]) <= 80, "型号过多，请按产品拆分")
        for identity in parsed["models"]:
            existing = await self.model(identity["code"])
            if existing:
                identity["product_id"] = existing.id
        if parsed["selected"]:
            known = await self.model(parsed["selected"])
            require(self.channel(known) == channel, "目标渠道已改变，请进入本款重新整理", 409)
        # 先以类型约束剔除不能用于该栏的行。禁止在采用时绕过显示层。
        selected = []
        for t in parsed["targets"]:
            tags = sources[t["binding_id"]].grant.purpose_tags
            if not tags or TAG[t["category"]] in tags:
                selected.append(t)
            else:
                parsed["notices"].append("存在用途不符的条目，请核对原件用途。")
        parsed["targets"] = selected
        parsed["applicability"] = [
            a for a in parsed["applicability"]
            if not (tags := sources[a["binding_id"]].grant.purpose_tags) or TAG[a["category"]] in tags
        ]
        parsed["conflicts"] = [c for c in parsed["conflicts"]
                               if sum(t["title"] == c["title"] for t in selected) > 1]
        for item in parsed["conflicts"]:
            # 不再把已被用途过滤的行列为候选选项。
            item["keys"] = [t["key"] for t in selected if t["title"] == item["title"]]
            item["options"] = [f'{sources[t["binding_id"]].file["name"]} · 第 {t["line"]} 行 · '
                               + sources[t["binding_id"]].line(t["line"])[0]
                               for t in selected if t["title"] == item["title"]]
        # 文件列表仅来自实际回读。摘要绑定身份、用途、权限版本、所选型号和候选语义。
        proof = [PREFIX, self.m.id, self.actor.id, scope(channel), body["consent"],
                 [s.pin for s in sources.values()], parsed["selected"], parsed["targets"], parsed["applicability"], parsed["comparisons"],
                 {s.grant.binding_id: s.file["visual_pages"] for s in sources.values() if s.file.get("visual_pages")}]
        token = hmac.digest(settings.app_secret.encode(), studio._canonical_json(proof).encode(), "sha256").hex()
        hints = {t["key"]: hint for t in selected
                 if (hint := parse.guidance_from_line(sources[t["binding_id"]].line(t["line"])[0]))}
        return {**parsed, "digest": token, "files": files, "guidance": hints}, sources, known

    async def inspect(self, body):
        result, _, _ = await self.packet(body)
        return result

    async def archive(self, pm):
        work = await studio.get_product_work(self.db, merchant_id=self.m.id, product_id=pm.id, guide_internal=True)
        return [r for r in work["items"] if _meta(r)]

    async def verify_root(self, pm, row):
        meta = _meta(row)
        channel = self.channel(pm)
        require(meta["scope"] == scope(channel) and meta["links"], "产品范围已变化", 409)
        slots = _link_slots(meta)
        images = {}
        for idx, link in enumerate(meta["links"]):
            slot = slots[idx] if idx < len(slots) else ""
            version = await self.sources.verify_link(
                link, pm.id, channel, meta["target"]["category"],
                allow_manual_fallback=(slot == "device"),
            )
            if link["display"]:
                images[link["parent"]["binding_id"]] = version
        return images

    async def draft(self, pid):
        pm = await studio._require_owned_product(self.db, self.m.id, pid)
        from app.services.release_svc import pending_guide_trial, read_public_published_bundle
        channel = self.channel(pm)
        archive = await self.archive(pm)
        online = set()
        if pm.state_event_id:
            try:
                # 向导只维护整机通用范围。多款适配并存时，必须完整指定这个切片，
                # 再按产品、当前版本、目标及修订逐项核对，不能把选款页误判为都未上线。
                view = await read_public_published_bundle(
                    self.db, token_or_id=pm.id, requested_lang="zh", requested_audience_key=scope(channel),
                    requested_variant="default", requested_pack="default", requested_spec="default")
                if (view["product_id"] == pm.id and view["event_id"] == pm.state_event_id
                        and view["audience_key"] == scope(channel)):
                    online = {(g["item_id"], g["rev"]) for g in view.get("directory", {}).get("targets", [])}
            except HTTPException as exc:
                if exc.status_code not in (403, 404, 409, 410, 423):
                    raise
        rows = []
        annotations = {}
        uncertain = {}
        flag_counts = {}
        image_sources = {}
        devices = set()
        for row in sorted((r for r in archive if _root(r)), key=lambda r: r["item_id"]):
            meta = _meta(row)
            try:
                checked_images = await self.verify_root(pm, row)
                image_sources.update(checked_images)
                device_source = checked_images.get(meta.get("device"))
            except HTTPException as exc:
                if exc.status_code not in (403, 404, 409, 422):
                    raise
                # 不向失权客户端回显摘录、图片、操作、回执或别名。
                rows.append({"key": row["item_id"], "item_id": row["item_id"], "rev": row["head_rev"],
                             "title": "依据受限，请重新核对原件", "summary": "", "steps": [],
                             "kind": "reference", "category": meta["target"]["category"], "prerequisite": "",
                             "aliases": [], "failure": "", "scope": "product", "line": 0, "binding_id": "",
                             "approved": False, "online": False, "valid": False, "required_duties": [],
                             "receipts": [], "excerpt": "", "source": ""})
                continue
            for a in meta.get("applicability", []):
                annotations[(a["binding_id"], a["line"])] = a
            if meta.get("pending_codes"):
                bid = meta["target"]["binding_id"]
                flag_counts[bid] = max(flag_counts.get(bid, 0), meta.get("pending_codes_total", len(meta["pending_codes"])))
            for flag in meta.get("pending_codes", []):
                uncertain[flag["binding_id"], flag["line"]] = flag
            members = group(archive, row)
            duties = sorted({d for it in members for d in it["approval"]["required_duties"]})
            proof = next(e for e in row["evidence"] if e["source_role"] == "manufacturer_doc")
            rows.append({**meta["target"], "item_id": row["item_id"], "rev": row["head_rev"],
                         "approved": all(_reviewed(it) for it in members), "valid": True,
                         "online": (row["item_id"], row["head_rev"]) in online, "required_duties": duties, "receipts": meta["receipts"],
                         "titles": meta.get("titles", [meta["target"]["title"]]),
                         "origin": row["revision"]["origin"],
                         "checked_pages": meta.get("layout_check", {}).get("pages", []),
                         "source": meta["source"], "excerpt": proof["excerpt"], "context": meta.get("context", []),
                         **({"guidance": meta["guidance"]} if meta.get("guidance") else {})})
            if device_source:
                devices.add((meta["device"], device_source))
        # 多份原件给出不同整机图时不按记录顺序猜测。
        device, version = next(iter(devices)) if len(devices) == 1 else (None, None)
        revisions = {t["item_id"]: t["rev"] for t in rows if t["valid"]}
        for t in rows:
            if t.get("related"):
                t["related_stale"] = revisions.get(t["related"]) != t["related_rev"]
        cfg = pm.config_json or {}
        from app.services.support_contact import contact_info
        return {"product_id": pm.id, "model_code": pm.code, "state_event_id": pm.state_event_id,
                **contact_info(cfg, channel),
                "can_trial": guide_directory.release_enabled(), "has_published_guide": bool(online),
                "pending_trial": await pending_guide_trial(self.db, self.m, pm, self.actor.id) if rows else None,
                "revision": int(pm.draft_revision), "channel": channel, "audience_keys": [scope(channel)],
                "name": (cfg.get("product_name") or {}).get("zh", ""),
                "brand": (cfg.get("brand_name") or {}).get("zh", ""),
                "image_sources": image_sources, "pending_codes_total": sum(flag_counts.values()),
                "targets": rows, "applicability": list(annotations.values()), "pending_codes": list(uncertain.values()),
                **({"device_id": device, "device_source_id": version} if device else {})}

    async def replay(self, op, pid, key, digest):
        cls = ReviewDecision if op == "review" else ItemRevision
        previous = (await self.db.scalars(select(cls).where(
            cls.merchant_id == self.m.id, cls.request_key == key).limit(2))).all()
        if not previous:
            return None
        require(len(previous) == 1, "请求回执不唯一，请重新核对", 409)
        head = previous[0]
        require(not pid or head.product_id == pid, "请求键已用于其他产品", 409)
        if op == "review":
            require((head.authority_ref or "").startswith(PREFIX + digest + ":"),
                    "同键对应不同核准内容", 409)
        else:
            require((head.field_state or {}).get("gi1", {}).get("request") == digest, "同键对应不同稿件", 409)
        result = await self.draft(head.product_id)
        if op == "review":
            approved = {(t["item_id"], t["rev"]) for t in result["targets"] if t["approved"] and t["valid"]}
            require(all((a["item_id"], a["rev"]) in approved for a in self.body["items"]),
                    "该批已登记，但决定或原件现已变化，请刷新", 409)
        else:
            require(result["revision"] == head.draft_revision, "该请求已处理，之后又有新修订，请刷新", 409)
            require(all(r["valid"] for r in result["targets"]), "已保存，但部分授权已变化，请重新打开", 409)
        return result

    async def write(self, op, pid, body):
        self.body = body
        digest = studio._digest([op, pid, self.actor.id, body])
        key = PREFIX + studio._digest([self.m.id, self.actor.id, op, body["request_key"]])
        try:
            if op == "adopt" and not await self.db.scalar(select(ItemRevision.id).where(
                    ItemRevision.merchant_id == self.m.id, ItemRevision.request_key == key).limit(1)):
                # 先定位原文，避免整本 PDF / Word 解析占用店铺写锁。锁内再次核对原件和授权。
                product = await self.model(body["model_code"])
                for pin in body["bindings"]:
                    await self.sources.load(pin, product.id if product else None, self.channel(product))
            self.sources.locking = True
            # 先串行化同店新品的请求键检查。SQLite 以无值变化的 UPDATE 取写锁。
            lock = await self.db.execute(update(Merchant).where(Merchant.id == self.m.id)
                                         .values(policy_epoch=Merchant.policy_epoch))
            require(lock.rowcount == 1, "当前商家不可用", 403)
            await self.db.refresh(self.m)
            await self.db.refresh(self.actor)
            require(self.actor.is_active and self.actor.merchant_id == self.m.id
                    and self.actor.role == "owner", "负责人授权已变更", 403)
            seen = await self.replay(op, pid, key, digest)
            if seen is not None:
                await self.db.commit()
                return seen
            pm = None
            if pid:
                pm = await studio._require_owned_product(self.db, self.m.id, pid)
                expected = body.get("expected_revision", pm.draft_revision)
                locked = await self.db.execute(update(ProductModel).where(
                    ProductModel.merchant_id == self.m.id, ProductModel.id == pid,
                    ProductModel.draft_revision == expected, ProductModel.row_revision == pm.row_revision,
                ).values(row_revision=ProductModel.row_revision))
                require(locked.rowcount == 1, "草稿已更新，请保留输入并对照最新稿", 409)
            if op == "restore":
                await self.restore(pm, body, key, digest)
            elif op == "review":
                await self.review(pm, body["items"], key, digest)
            else:
                pm = await self.save(pm, body, key, digest)
            await self.db.flush()
            result = await self.draft(pm.id)
            if op == "review":
                passed = {(r["item_id"], r["rev"]) for r in result["targets"] if r["approved"]}
                require(all((r["item_id"], r["rev"]) in passed for r in body["items"]),
                        "决定与当前证据不符，未提交", 409)
            else:
                saved = {r["item_id"] for r in result["targets"] if r["valid"]}
                require(self.changed and self.changed <= saved, "证据失效，未保存", 409)
            await self.db.commit()
            return result
        except (IntegrityError, OperationalError) as exc:
            await self.db.rollback()
            if (isinstance(exc, OperationalError) and "locked" not in str(exc).lower()
                    and getattr(exc.orig, "sqlstate", None) not in {"40P01", "40001"}):
                raise
            raise HTTPException(409, "并发变更，请用原请求键重新核对") from exc
        except Exception:
            await self.db.rollback()
            raise


    async def save(self, pm, body, key, digest):
        old = {it["item_id"]: it for it in await self.archive(pm)} if pm else {}
        existing = {t["item_id"]: t for t in old.values() if _root(t)}
        edit = "target" in body
        if edit:
            row = body["target"]
            root = next((r for r in existing.values() if _meta(r)["target"]["key"] == row["key"]), None)
            require(root, "请选择已保存的本款目标", 404)
            await self.verify_root(pm, root)
            previous = _meta(root)
            require((row["binding_id"], row["line"]) ==
                    (previous["target"]["binding_id"], previous["target"]["line"]),
                    "更换来源请重新交资料，不能沿用原决定")
            code, channel, device = pm.code, self.channel(pm), previous.get("device")
            materials = {}
            for link in previous["links"]:
                pin = link["parent"]
                materials[pin["binding_id"]] = await self.sources.load(pin, pm.id, channel, display=link["display"])
            changed_photo = row.get("photo_id") != previous["target"].get("photo_id")
            new_grant = body.get("replacement")
            if changed_photo:
                require(row["kind"] == previous["target"]["kind"] == "diagram",
                        "只能在部件图解中更换图片")
                require(not row["visibility"] and all("x" not in s and "y" not in s for s in row["steps"]),
                        "换图须先清除原图热点和用途，存为私稿后重新标记")
                require(new_grant and new_grant["binding_id"] == row.get("photo_id"),
                        "请选择新图并确认当前展示许可")
                replacement = await self.sources.load(new_grant, pm.id, channel, category=row["category"], display=True)
                materials[row["photo_id"]] = replacement
            else:
                require(not new_grant, "图片未变，请重新核对当前修订", 409)
            rows, manual, proposals = [row], True, {}
        else:
            require(bool(pm) == ("expected_revision" in body), "已有机型必须提供当前草稿修订", 409)
            packet, materials, known = await self.packet(body)
            require(hmac.compare_digest(body["digest"].encode(), packet["digest"].encode()),
                    "原件摘要或选款已变，请重新读取", 409)
            code, channel, device = body["model_code"], self.channel(pm), body.get("device_id")
            require(parse._code(code) and parse._safe_text(code), "请核实完整型号")
            require(parse._safe_text(body["name"]) and parse._safe_text(body["brand"]), "请核实名称及品牌")
            require((known.id if known else None) == (pm.id if pm else None), "请核对本店已有档案", 409)
            if pm:
                require(pm.code == code, "产品和原件型号不符", 409)
            manual = not body["consent"]
            if not manual:
                require(packet["selected"] == code, "必须明确选择原件中的完整型号")
                identity = next(m for m in packet["models"] if m["code"] == code)
                for field in ("name", "brand"):
                    if identity[field]:
                        require(identity[field] == body[field], "产品身份与原文不一致")
            proposals = {(t["binding_id"], t["line"]): t for t in packet["targets"]}
            rows = body["targets"]
            # 只要求本次实际采用的原件。按服务端重读得到的页号逐件核对，空白页仍由 read_lines 拒绝。
            needed = {bid: source.file["visual_pages"] for bid, source in materials.items()
                      if source.file.get("visual_pages") and any(t["binding_id"] == bid for t in rows)}
            require((body.get("layout_checks") or {}) == needed, "请逐份对照原图，核实标注页的步骤顺序和适用范围后再采用")
        replacements = body.get("replacements") or {}
        if replacements:
            require(pm and not edit and set(replacements) <= {t["key"] for t in rows},
                    "请在同一已有产品中逐项指定新依据", 409)
            require(len({r["item_id"] for r in replacements.values()}) == len(replacements),
                    "每个已有目标只能替换一次", 409)
        manual_keys = set(body.get("manual_keys") or [])
        require(manual_keys <= {t["key"] for t in rows}, "手动标记不属于本次目标")
        require(len({t["key"] for t in rows}) == len(rows), "目标键重复")
        require(len({(t["binding_id"], t["line"]) for t in rows}) == len(rows), "同一行请只采用一次")
        require(len({t["title"] for t in rows}) == len(rows), "同名冲突请先核对并只保留一项")
        for t in rows:
            src = materials.get(t["binding_id"])
            require(src, "证据不在此次授权范围内", 403)
            candidate = proposals.get((t["binding_id"], t["line"]))
            if candidate:
                require(t["key"] == candidate["key"], "候选键与原文位置不一致", 409)
            if t["key"] in manual_keys and not manual:
                require(not candidate and t["kind"] == "reference" and t["category"] == "manual"
                        and len(parse.section_row(src.file, t["line"], src.line(t["line"])[0])) == 1,
                        "手动补充仅允许独立原文查阅，有候选的行请从候选核对")
            validate_value(t, src, code, candidate, manual=manual or t["key"] in manual_keys)
            if not edit:
                mapping = replacements.get(t["key"])
                replace_id = mapping["item_id"] if mapping else None
                if mapping:
                    original = existing.get(replace_id)
                    require(original and original["head_rev"] == mapping["expected_rev"],
                            "旧目标已更新或不属于本款，请重新核对差异", 409)
                    previous_meta = _meta(original)
                    before = previous_meta["target"]
                    require(previous_meta["scope"] == scope(channel) and
                            all(before[k] == t[k] for k in ("kind", "category", "scope")),
                            "替换必须属于相同栏目、类型、渠道及适用范围", 409)
                    # 受限旧稿不能拿来复制图片、授权、原文或回执。仅明确选择修复时复用对象编号。
                    if mapping.get("replace_restricted"):
                        try:
                            await self.verify_root(pm, original)
                        except HTTPException as exc:
                            if exc.status_code not in (403, 404, 409, 422):
                                raise
                        else:
                            raise HTTPException(409, "原依据已可用，请先核对前后差异")
                        require(not t["visibility"] and not t.get("related") and not t.get("photo_id")
                                and not t.get("wrong_id") and not device,
                                "受限项须先以独立纯文字私稿补证，再核对图片、关联与用途", 409)
                    else:
                        await self.verify_root(pm, original)
                for saved in existing.values():
                    if saved["item_id"] == replace_id:
                        continue
                    prior = _meta(saved)["target"]
                    require(prior["title"] != t["title"] and saved["item_id"] != t["key"] and
                            (prior["binding_id"], prior["line"]) != (t["binding_id"], t["line"]),
                            "本款已有同名或同源目标，请选择替换原稿或暂缓本项", 409)
            else:
                require(not any(r["item_id"] != root["item_id"] and
                                _meta(r)["target"]["title"] == t["title"] for r in existing.values()),
                        "修改后与已有目标重名，请先核实", 409)
        if not pm:
            # 此前全部原件已完成完整性检查。创建 T03 及 reserved T06，不修改线上版本。
            created = await merchant_svc.create_product_and_channel(
                self.db, merchant=self.m, req=ProductCreateRequest(
                    short_code="g-" + uuid4().hex[:20], model_code=code,
                    name_i18n={"zh": body["name"]}, brand_name_i18n={"zh": body["brand"]},
                    channel_compliance_profile=channel), flush_only=True)
            pm = await studio._require_owned_product(self.db, self.m.id, created["product_id"])
        ops = []
        self.changed = set()
        # 草稿只存服务端对象和确切修订。一次采用的行可以任意排序，不信任客户端对象编号。
        new_ids = {}
        for t in rows:
            generated = object_id(pm.id, "root", materials[t["binding_id"]].version.source_version_id, t["line"])
            replace = replacements.get(t["key"])
            iid = root["item_id"] if edit else replace["item_id"] if replace else generated
            require(edit or generated not in old or (replace and generated == iid),
                    "原件位置已有对应的对象，请重新核对", 409)
            new_ids[t["key"]] = iid
        require(len(set(new_ids.values())) == len(new_ids), "同一对象不能在本轮写入两次", 409)
        batch = {t["key"]: t for t in rows}
        for t in rows:
            iid = new_ids[t["key"]]
            require(edit or t["key"] in replacements or iid not in old, "该原文位置已有目标，请从原目标编辑", 409)
            if related := t.get("related"):
                if related in batch:
                    target, destination = batch[related], new_ids[related]
                    revision = old.get(destination, {}).get("head_rev", 0) + 1
                else:
                    saved = existing.get(related)
                    require(saved and related not in new_ids.values(), "请选择同一款产品下本次确切修订的后续指南", 409)
                    await self.verify_root(pm, saved)
                    target, destination, revision = _meta(saved)["target"], saved["item_id"], saved["head_rev"]
                require(iid != destination and allows_link(t, target), "后续指南与本项的用途或范围不匹配")
                t = {**t, "related": destination, "related_rev": revision}
            self.changed.add(iid)
            # 采用后 UI 使用服务端稳定键；客户端临时 key 不作为对象 id。
            hand_entered = manual or t["key"] in manual_keys
            t = {**t, "key": iid}
            changes = await make_operations(
                self.sources, pm, channel, t, materials, old, digest,
                root_id=iid, device=device, manual=hand_entered)
            # 只随本次采用的同源正文保存，私稿读取时重验父授权。不得写入发布 payload。
            declarations = previous.get("applicability", []) if edit else packet["applicability"]
            attached = [a for a in declarations if a["binding_id"] == t["binding_id"]]
            state = next(op for op in changes if op["item_id"] == iid)["field_state"]["gi1"]
            if attached:
                state["applicability"] = attached
            if edit and previous.get("layout_check"):
                state["layout_check"] = previous["layout_check"]
            elif not edit and t["binding_id"] in needed:
                state["layout_check"] = {"pages": needed[t["binding_id"]], "actor_id": self.actor.id}
            # 待核代号只随已选、同一原件的私稿保存。禁止写入买家正文、对客答复或适配结论。
            flags = previous.get("pending_codes", []) if edit else packet.get("pending_codes", [])
            flags = [f for f in flags if f["binding_id"] == t["binding_id"]]
            if flags:
                state["pending_codes"] = flags[:40]
                state["pending_codes_total"] = previous.get("pending_codes_total", len(flags)) if edit else len(flags)
            ops.extend(changes)
        await studio.apply_product_changes(
            self.db, merchant_id=self.m.id, product_id=pm.id, actor_id=self.actor.id,
            request_key=key, operations=ops, reason="向导单项修订" if edit else
            "更换已指定目标的依据" if replacements else "采用已核对的原件行",
            guide_internal=True)
        return pm

    async def restore(self, pm, body, key, digest):
        # 首版仅接受单一范围、全部为向导、未被新稿覆盖的整组。拒绝跨范围按 ID 覆盖。
        from app.models.db_models import ReleaseSnapshot
        from app.services import guide_directory as guides

        snap = await self.db.scalar(select(ReleaseSnapshot).where(
            ReleaseSnapshot.merchant_id == self.m.id, ReleaseSnapshot.product_id == pm.id,
            ReleaseSnapshot.snapshot_id == body["snapshot_id"]))
        channel = self.channel(pm)
        aud = scope(channel)
        require(snap and set(snap.public_bundle) == {aud}, "多范围历史需逐项核对，未回稿", 409)
        report = await official.evaluate_snapshot_live_validity(
            self.db, merchant=self.m, pm=pm, snap=snap, require_all_members_valid=True)
        sl = snap.public_bundle[aud]
        require(not report.whole_product_blocked and not report.invalid_items
                and set(sl["items"]) == guides.member_ids(sl), "历史版含其他任务或失效证据，未回稿", 409)
        archive = {r["item_id"]: r for r in await self.archive(pm)}
        require(all(archive.get(iid, {}).get("head_rev") == it["rev"] for iid, it in sl["items"].items()),
                "已有不同修订，请比较差异后重新核对，未覆盖工作稿", 409)
        self.changed = set()
        prepared = []
        for target in sl["guide_targets"]:
            iid = target["item_id"]
            root = archive[iid]
            await self.verify_root(pm, root)
            meta = _meta(root)
            data = {}
            slots = _link_slots(meta)
            for idx, link in enumerate(meta["links"]):
                parent = link["parent"]
                slot = slots[idx] if idx < len(slots) else ""
                data[parent["binding_id"]] = await self.sources.load(
                    parent, pm.id, channel, category=target["category"], display=link["display"],
                    allow_manual_fallback=(slot == "device"))
            # 不继承展示与引用选择。重新选用后需整项重新核准。
            restored = {**meta["target"], "visibility": []}
            if related := restored.get("related"):
                require(related in sl["items"] and sl["items"][related]["rev"] == restored["related_rev"],
                        "关联目标的历史修订不完整，未回稿", 409)
                restored["related_rev"] += 1
            # 保留同一原件的私有核对记录，不继承核准和用途。
            notes = {k: meta[k] for k in ("layout_check", "applicability", "pending_codes", "pending_codes_total") if k in meta}
            prepared.append((iid, restored, data, meta.get("device"), notes))
        ops = []
        for iid, row, sources, device, notes in prepared:
            self.changed.add(iid)
            batch = await make_operations(self.sources, pm, channel, row, sources, archive, digest,
                                          root_id=iid, device=device, manual=True)
            for op in batch:
                op["origin"] = "restoration"
                if op["item_id"] == iid:
                    op["field_state"]["gi1"].update(notes)
            ops.extend(batch)
        await studio.apply_product_changes(
            self.db, merchant_id=self.m.id, product_id=pm.id, actor_id=self.actor.id,
            request_key=key, operations=ops, reason="从已核实的历史指南恢复为新私稿", guide_internal=True)

    async def review(self, pm, choices, key, digest):
        rows = await self.archive(pm)
        roots = {r["item_id"]: r for r in rows if _root(r)}
        require(len({c["item_id"] for c in choices}) == len(choices), "同一目标不可重复确认")
        decisions = []
        for c in choices:
            root = roots.get(c["item_id"])
            require(root, "不是本款可核准目标", 404)
            require(c["confirmed"] and c["rev"] == root["head_rev"], "未确认或修订已变化", 409)
            await self.verify_root(pm, root)
            meta = _meta(root)
            require(c.get("visibility", []) == meta["target"].get("visibility", []),
                    "用途已改变，请本人重新核对展示与引用选择", 409)
            # 原件只在写入 T14 前读取。重核原文与图片完整性，不能只相信前端传来的姓名和职责。
            originals = {}
            slots = _link_slots(meta)
            for idx, link in enumerate(meta["links"]):
                slot = slots[idx] if idx < len(slots) else ""
                source = await self.sources.load(
                    link["parent"], pm.id, self.channel(pm),
                    category=meta["target"]["category"], display=link["display"],
                    allow_manual_fallback=(slot == "device"))
                originals[source.grant.binding_id] = source
            target = meta["target"]
            if related := target.get("related"):
                destination = roots.get(related)
                require(destination and destination["head_rev"] == target["related_rev"]
                        and allows_link(target, _meta(destination)["target"]),
                        "后续指南已变化，请重新选择并核准", 409)
                await self.verify_root(pm, destination)
            source = originals[target["binding_id"]]
            text, locator = source.line(target["line"])
            require(any(e["source_role"] == "manufacturer_doc" and e["excerpt"] == text
                        and e["locator"] == locator for e in root["evidence"]), "证据已改变，请重建目标", 409)
            if meta.get("context"):
                context = context_of(source, pm.code, target["line"])
                require(meta["context"] == context and any(e["source_role"] == "manufacturer_doc"
                        and e["scope_note"] == context_note(context) for e in root["evidence"]),
                        "型号或标题的原文已变，请重新核对", 409)
            members = group(rows, root)
            required = sorted({d for r in members for d in r["approval"]["required_duties"]})
            require(sorted(c["duties"]) == required, "职责与精确依赖不符", 403)
            receipt = None
            if "receipt_id" in c or "receipt_line" in c:
                receipt = next((r for r in meta["receipts"] if r["binding_id"] == c.get("receipt_id")
                                and r["line"] == c.get("receipt_line")), None)
                require(receipt and source.line(receipt["line"])[0] == receipt["text"],
                        "确认函不属于本次原件及目标", 422)
                person = re.split(r"[|\t]", receipt["text"])[3].strip()
                require(person == c["person"], "答复人与原件不符", 422)
                require(any(e["source_role"] == "manufacturer_reply" and e["excerpt"] == receipt["text"]
                            for e in root["evidence"]), "确认函未绑定到该修订", 409)
                reference = f"{receipt['binding_id']}:{receipt['line']}"
            else:
                # 只允许实名登录的本厂负责人亲自声明。不能替他人、售后政策或仓库签名。
                person = self.actor.username
                require(c["person"] == person, "本人确认请使用当前负责人账号名，代登记需原厂确认函", 403)
                reference = "self:" + self.actor.id
            for member in members:
                require(not member["decisions"], "该修订已有决定，请重新核对或创建新修订", 409)
                evidence = [e["evidence_id"] for e in member["evidence"] if e["stance"] == "support"
                            and (e["source_role"] in ("manufacturer_doc", "physical_photo") or
                                 (receipt and e["source_role"] == "manufacturer_reply" and
                                  e["excerpt"] == receipt["text"]))]
                require(evidence, "缺少当前修订的真实依据")
                for duty in member["approval"]["required_duties"]:
                    require(duty in ("tech", "ops", "owner_auth") or
                            (duty == "after_sales" and member["item_kind"] == "service"
                             and member["revision"]["payload"]["guide_kind"] == "service"),
                            "本向导不核准费用、补件、库存或服务政策", 403)
                    decisions.append({"item_id": member["item_id"], "rev": member["head_rev"],
                        "field_code": "ROOT", "member_key": "root", "duty": duty,
                        "action": "approve", "business_person": person, "evidence_set": evidence,
                        "expected_prev_decision_id": "", "authority_ref": PREFIX + digest + ":" + reference})
        await studio.record_review_decisions(
            self.db, merchant_id=self.m.id, product_id=pm.id, actor_id=self.actor.id,
            request_key=key, decisions=decisions, guide_internal=True)
