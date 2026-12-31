"""在有效发布切片内解释本次描述。只用目录与展示副本，禁止回读私有原件。"""
from __future__ import annotations

import hmac
import json
import re
import unicodedata
from typing import Any

from fastapi import HTTPException

from app.schemas.api_schemas import H5AiAssistRequest, H5AiAssistResponse, LingFacts
from app.services.ai_assist_svc import is_hazard


# 仅归一化问法，不改写产品名、型号或资料中的数值。具体意图以已发布标题、别名与适用条件为准。
_ASK = re.compile(r"请问|请教|您好|这个|那个|怎么|怎样|如何|可以|能不能|什么|哪里|在哪[里儿]?|有没有|一下|到底|应该|帮我|我的|想问|的话|[的了啊呢吗呀嘛着要]")
_SIMILAR = (
    ("开启", "打开"), ("开起", "打开"), ("拧开", "打开"), ("开一下", "打开"),
    ("关上", "合上"), ("关闭", "合上"), ("盖上", "合上"), ("调节", "调"), ("调整", "调"),
    ("仍然", "还"), ("仍旧", "还"), ("依然", "还"), ("还是", "还"), ("仍", "还"),
    ("一直", "还"), ("没有", "没"), ("不出", "没出"), ("无", "没"), ("亮着", "亮"), ("没灭", "还亮"), ("不熄灭", "还亮"),
)
_TOKEN = r"[A-Za-z0-9][A-Za-z0-9._/+~-]{0,63}"
_PACK = re.compile(
    r"(?:包装盒?|外盒|盒子?|盒上|箱子?|标记|印字|包装袋|标签|box|package)"
    r"(?:的|上面?|外面|标签|型号|规格|完整|标记|显示|印|写|标|着|有|的是|为|是|[:：]|[「“『\x22]|\s)*"
    r"(?P<value>[一-鿿]{1,16}[-_/+][A-Za-z0-9._/+~-]{1,45}|" + _TOKEN + r")", re.I,
)
_DEVICE_CODE = re.compile(r"(?<![A-Za-z0-9_-])(?=[A-Za-z0-9_-]*[A-Za-z])(?=[A-Za-z0-9_-]*\d)"
                          r"[A-Za-z0-9][A-Za-z0-9_-]{1,63}(?![A-Za-z0-9_-])")
_SAID_VARIANT = re.compile(r"(?:面板|图案|我的是|我家是|款式)(?:是|为|[:：])?\s*([\u4e00-\u9fffA-Za-z0-9._-]{1,16})(?:[，。？、,?\s]|$)")
_NOT_TRIED = re.compile(r"(?:没(?:有)?|不曾|未|不清楚是否)(?:按[^，。！？]{0,8})?(?:试|操作|看|查|检查|排查|做|尝试|核对)|没动过|未做|not (?:yet )?(?:tried|checked)|haven['’]t (?:tried|checked)", re.I)
_TRIED = re.compile(r"(?:试|查|排查|检查|看|做|操作|核对)(?:了|过|完|好)|按(?:照)?(?:说明|提示|教程).{0,4}(?:操作|检查|试|做)|已(?:经)?(?:试|查|做|排查|操作|检查)|\b(?:tried|checked|still not working|still broken|already tried|already checked)\b", re.I)
_DEICTIC = re.compile(r"这个(?:是|怎么|在哪|指|按|步骤|按钮|位置|图|零件|[?？]|$)|这[里一颗是张幅步边]|哪[个里儿边]|在哪|当前|图中|本步|此处|刚才|什么意思|具体位置|第几步|怎么做|下一步|不明白|what is this|where is it", re.I)
_IDENTITY = re.compile(r"型号(?:不对|不符|不同|不一致|错|有误|不明|不清)|机型(?:不符|不是|不明|有误|错|不同)|认错(?:了)?(?:款|型号)|不是这(?:台|款|个型号)|错款|\b(?:wrong model|not this model|different model|model mismatch)\b", re.I)
_BAD_TEXT = re.compile(r"https?[:/]|www\.|[\w.-]+@[\w.-]+\.\w+|(?<!\d)\+?\d(?:[ -]?\d){9,}(?!\d)|(?:微信|手机|订单号|收货地址|联系电话|身份证|姓名|收件人)(?:号|是|为|[:：]|\s)*[\w-]{2,}", re.I)


def has_private_text(text: str) -> bool:
    return bool(_BAD_TEXT.search(unicodedata.normalize("NFKC", text)))


def _key(raw: str) -> str:
    text = unicodedata.normalize("NFKC", raw).lower()
    for src, dst in _SIMILAR:
        text = text.replace(src, dst)
    return re.sub(r"[\s。，、？！,.?!：:（）“”]+", "", _ASK.sub("", text))


def public_targets(view: dict) -> list[dict]:
    items = view.get("items") or {}
    targets = list((view.get("directory") or {}).get("targets") or [])
    seen = {t["item_id"] for t in targets}
    # 旧正式任务只用已通过公开白名单的标题与动作。缺失的新版目标不能从旧结构补回。
    for item in view.get("tasks") or []:
        payload = item.get("payload") or {}
        if item["item_id"] in seen or payload.get("guide_kind") or not payload.get("title"):
            continue
        scene = payload.get("scene")
        category = "fault" if scene in ("fault", "fault_diagnosis") else "use" if scene in ("use", "daily_operation") else "install"
        steps = []
        for ref in item.get("refs") or []:
            step = items.get(ref.get("target_id")) or {}
            if ref.get("slot") == "steps" and step.get("item_kind") == "step":
                steps.append({"item_id": step["item_id"], **step["payload"]})
        targets.append({
            "item_id": item["item_id"], "title": payload["title"], "category": category,
            "summary": payload.get("goal") or payload.get("summary") or "", "steps": steps,
        })
    return targets


_SCOPE_FIELDS = ("product_id", "entry_code", "event_id", "locked_channel", "lang", "variant", "pack", "spec")


def support_proof(view: dict, task_ref=None, step_id=None) -> str | None:
    """交接只证明厂家本版可见的入口、范围和引用，不能代替身份、买家确认或实时复核。"""
    from app.core.config import settings
    secret = settings.app_secret
    if not secret or secret == type(settings).model_fields["app_secret"].default:
        return None
    if (not view.get("scope_matched") or view.get("needs_scope_selection")
            or not all(view.get(k) for k in _SCOPE_FIELDS)
            or view["audience_key"] != "|".join(view[k] for k in _SCOPE_FIELDS[3:])):
        return None
    rev = None
    if task_ref:
        row = next((r for r in (view.get("directory") or {}).get("targets", [])
                    if r["item_id"] == task_ref and r.get("ai_citable") is True), None)
        if not row or (step_id and not any(s["item_id"] == step_id for s in row["steps"])):
            return None
        rev = row["rev"]
    elif step_id:
        return None
    lookup = view.get("lookup") or {}
    fit = {} if task_ref else lookup.get("answer") or {}
    if not task_ref and not fit and not any(
        t.get("ai_citable") is True for t in (view.get("directory") or {}).get("targets", [])
    ):
        return None
    scope = [view[k] for k in _SCOPE_FIELDS]
    body = ["support-v1", *scope, task_ref, rev, step_id, fit.get("item_id"), fit.get("rev")]
    return hmac.digest(secret.encode(), json.dumps(body, separators=(",", ":")).encode(), "sha256").hex()


def attach_support_proofs(view, *, entry, lang, variant, pack, spec):
    # 只为明确的原入口和请求语言生成。单一非默认切片也需要买家明确选择。
    if (not entry or entry != view.get("entry_code") or lang not in ("zh", "en", "de")
            or lang != view.get("lang") or any((value or "default") != view.get(k)
                for k, value in (("variant", variant), ("pack", pack), ("spec", spec)))):
        return
    if proof := support_proof(view):
        view["support_proof"] = proof
    for t in (view.get("directory") or {}).get("targets", []):
        if proof := support_proof(view, t["item_id"]):
            t["support_proof"] = proof
            for step in t["steps"]:
                step["support_proof"] = support_proof(view, t["item_id"], step["item_id"])


def _question_key(raw: str) -> str:
    # 只去除明确的礼貌前缀和提问形式，不截去否定、附加诉求、型号和限定条件。
    text = raw.strip()
    text = re.sub(
        r"^(?:请问一下|请问|请教|你好|您好|想问一下|想问|问一下|帮我看看|帮我看下|麻烦问下|hi|hello|please|can you tell me|how do i|how to|what is|where is)[，,\s]*",
        "",
        text,
        flags=re.I,
    )
    text = re.sub(
        r"(?:怎么弄|怎么做|怎样做|怎么办|怎么解决|怎么处理|怎么排查|怎么回事|是怎么回事|是什么原因|什么原因|为什么|啥原因"
        r"|如何解决|如何处理|如何排查|(?:怎么|怎样|如何)操作|有哪些|有什么|怎么看|怎么查)[呢呀啊嘛吗？?。！!\s]*$",
        "",
        text,
    )
    text = re.sub(r"^((?:请问|请教|我想|怎么|怎样|如何|要|应该|\s)*)把(?=.{3})", r"\1", text)
    return _key(text)


def _reordered(query: str, term: str) -> bool:
    # 保留受词完整性。调节、调整在 _key 中统一为单字动作。
    if len(term) != len(query):
        return False
    start = 1 if term.startswith("调") else 2
    return any(term[i:] + term[:i] == query for i in range(start, len(term) - 1))


def _score(query: str, label: str) -> int:
    """保留名词与动作组合，同分冲突不按顺序选第一项。"""
    term = _key(label)
    if len(term) < 2 or len(query) < 2:
        return 0
    if term == query or _reordered(query, term):
        return 200 + len(term)
    if term in query:
        return 100 + len(term)
    if query in term and len(query) >= 2 and query not in {"打开", "合上", "操作", "说明", "使用", "任务", "检查", "提示"}:
        return 60 + len(query)
    # 同一动作在自然问题中常把受词放在前面，保留完整词项，不靠单字得分。
    for pos in range(2, len(term) - 1):
        if term[:pos] in query and term[pos:] in query:
            return 45 + len(term)
    return 0


def _find_target(raw: str, targets: list[dict]) -> dict | None:
    scores = []
    query = _question_key(raw)
    for t in targets:
        names = [t.get("title") or "", *t.get("aliases", [])]
        names.append(_without_page(names[0]))
        score = max(_score(query, name) for name in names if isinstance(name, str))
        if score:
            scores.append((score, t))
    scores.sort(key=lambda x: -x[0])
    if not scores or (len(scores) > 1 and scores[0][0] == scores[1][0]):
        return None
    return scores[0][1]


def _facts(raw: str, panels: list[str], req: H5AiAssistRequest) -> tuple[LingFacts, str | None]:
    facts = req.facts.model_copy()
    if req.confirmed or req.mode == "manual":
        return facts, None
    markings = {m["value"].rstrip(".") for m in _PACK.finditer(raw)}
    positives = set()
    negatives = set()
    for panel in panels:
        for match in re.finditer(re.escape(panel), raw, re.I):
            before = raw[max(0, match.start()-6):match.start()]
            if re.search(r"(?:不是|并非|不像|非|排除|没有|不确定)(?:一个|这款|那款)?$", before.strip()):
                negatives.add(panel)
            else:
                positives.add(panel)
    if re.search(r"(?:包装盒?|外盒|盒子?|标记|标签).{0,4}(?:并非|不是)", raw):
        facts.marking = None
        return facts, "denied"
    if len(markings) > 1 or len(positives) > 1 or positives & negatives:
        return LingFacts(), "conflict"
    if negatives and not positives:
        facts.variant = None
        return facts, "denied"
    if positives:
        facts.variant = next(iter(positives))
    elif match := _SAID_VARIANT.search(raw):
        observed = match[1].removesuffix("款")
        if observed and not re.search(r"看不|不清|不明|型号|未知|哪[款个]|不确定|什么|怎么", observed):
            facts.variant = observed
    if markings:
        facts.marking = next(iter(markings))
    sealed = re.search(r"没(?:有)?拆|未拆|原封|未开封|没开封|未撕|未打开|封条完好|unopened", raw, re.I)
    opened = re.search(r"已(?:经)?(?:开封|拆)|拆开了|拆过了|开封了", raw)
    if sealed and opened:
        return LingFacts(), "conflict"
    if sealed or opened:
        facts.sealed = bool(sealed)
    untried = _NOT_TRIED.search(raw)
    tried = _TRIED.search(_NOT_TRIED.sub("", raw))
    if untried and tried:
        return LingFacts(), "conflict"
    if tried or untried:
        facts.attempted = bool(tried)
    return facts, None


_GUIDE_OTHER = re.compile(r"(?:别的|其他|其它|另外|不同|不确定|不知道|不清楚|另一|其他的)(?:的)?(?:机型|型号|规格|款式|款|版本)")
_GUIDE_FOLLOW = re.compile(
    r"(?:请问|请教)?(?:这里|这儿|这个|这个步骤|这一步|本步|当前步骤|图中|这个位置|这步|下一步)?"
    r"(?:具体)?(?:怎么做|如何做|怎么操作|怎么弄|什么意思|在哪里|在哪儿?|指什么|看不懂|没看懂|不明白|怎么继续|怎么办|what is this|where is it)"
    r"[呢啊呀吗?？。！!]*", re.I)
_GUIDE_UNTRIED = re.compile(r"(?:还|尚)?(?:没有|没|未)(?:按说明)?(?:尝试|检查|试|查|操作|排查)(?:过|了)?|(?:not\s+(?:yet\s+)?(?:tried|checked)|haven['’]t\s+(?:yet\s+)?(?:tried|checked))(?:\s*(?:yet|[,，]))?", re.I)
_READ_ONLY = re.compile(r"(?:看|读|阅读|查阅|翻看)(?:了|过|完)(?:了)?(?:说明书?|手册|指南|教程|资料|文档)")


def _without_page(title: str) -> str:
    # 核准页码仅用于定位。去掉页码后如有重名，仍由匹配器按歧义拒答。
    return re.sub(r"（第 [0-9]+ 页）$", "", title)


def _guide_matches(raw: str, target: dict, model: str) -> bool:
    """完整问题须由标题或核准别名解释，不能凭局部重合回答附加问题。"""
    text = raw
    if model:
        text = re.sub(r"^(?:我的|我用的是|型号是)?\s*" + re.escape(model)
                      + r"(?![a-zA-Z0-9_.+-])\s*", "", text, count=1, flags=re.I)
    if target.get("category") == "fault":
        text = _GUIDE_UNTRIED.sub("", text)
    query = _question_key(text)
    for label in (target["title"], _without_page(target["title"]), *target.get("aliases", [])):
        term = _key(label)
        if query and query == term:
            return True
        if target.get("category") == "fault" and len(term) >= 3 and len(query) == len(term) + 1:
            # 故障口语中可能补上标题里的部件名末字，或带“后”时间连接词（如“通电后不亮”）。
            if any((query[pos] in target["title"] or query[pos] == "后") and query[:pos] + query[pos + 1:] == term
                   for pos in range(1, len(term))):
                return True
        if _reordered(query, term):
            return True
    return False


def _summary(target: dict, step: dict | None) -> str:
    if step and target.get("kind") != "professional":
        parts = [step.get("title"), step.get("location"), step.get("instruction")]
    else:
        parts = [target.get("summary") or target.get("title")]
        steps = target.get("steps") or []
        if len(steps) == 1 and target.get("kind") not in ("professional", "checklist", "diagram"):
            parts.append(steps[0].get("instruction"))
    prereq = (target.get("prerequisite") or "").strip()
    if prereq:
        parts.insert(0, prereq)
    return " ".join(dict.fromkeys(p.strip() for p in parts if p and p.strip()))


def answer_public(bundle: dict[str, Any], req: H5AiAssistRequest) -> H5AiAssistResponse:
    """共享只读判断；调用者负责取得已复验的正式版或本次私有试走切片。"""
    raw = unicodedata.normalize("NFKC", req.question).strip()
    event = bundle.get("event_id")
    reply_lang = req.ui_lang or req.lang or bundle.get("lang") or "zh"
    is_en = reply_lang == "en"
    if is_hazard(raw):
        safety = {
            "zh": "请先停止操作，远离异常物品，联系专业人员处理。请勿继续尝试。",
            "en": "Stop using the product. Keep away and contact a qualified professional.",
            "de": "Bitte die Nutzung sofort einstellen, Abstand halten und Fachpersonal kontaktieren.",
        }
        return H5AiAssistResponse(
            status="HAZARD_ABORT", answer=safety.get(reply_lang, safety["zh"]),
            intent="hazard", source="rule_hazard", result="hazard", event_id=event, reason="risk",
        )
    if req.event_id and req.event_id != event:
        raise HTTPException(409, "指南版本已变化，请重新核实本次情况")
    if not raw:
        raise HTTPException(422, "请输入本次问题")
    # 仅对向导对象执行独立引用许可。旧版任务由 public_targets 从已核准切片构造。
    guide_ids = {t["item_id"] for t in (bundle.get("directory") or {}).get("targets", [])}
    allowed = [t for t in public_targets(bundle)
               if t["item_id"] not in guide_ids or t.get("ai_citable") is True]
    titles = list(dict.fromkeys(t["title"] for t in allowed))[:4]

    def reply(result: str, reason: str, text: str, **values) -> H5AiAssistResponse:
        return H5AiAssistResponse(status="ANSWERED", answer=text, source="rule_fallback",
                                  result=result, event_id=event, reason=reason, **values)

    def help_desk(reason: str = "no_match", **values) -> H5AiAssistResponse:
        if is_en:
            text = "No verified answer is available in the official guide. Please contact the store via your original order."
            if reason == "tried":
                text = "Since you have already tried the guide and the issue remains, please stop repeating steps and share what you tried with the store."
            elif reason in {"model", "conflict", "denied", "scope"}:
                text = "This description is not enough to confirm the model or variant. Please check the full model code on the device and contact the store."
            elif reason == "unknown_variant":
                text = "Compatibility cannot be verified right now. Please keep the original packaging and ask the store to check."
        else:
            text = "目前没有可核实的对应说明，请在原会话联系店铺核实。"
            if reason == "tried":
                text = "已经按说明试过仍未解决，请不用重复操作。请把已试过的情况告诉原店铺，由人工接手。"
            elif reason in {"model", "conflict", "denied", "scope"}:
                text = "当前描述不足以确认机型或款式，请先核对机身上的完整型号，在原会话请店铺核实。"
            elif reason == "unknown_variant":
                text = "暂时无法核实这款的适配依据，请保留现有包装，交给店铺进一步核实。"
        return reply("handoff", reason, text, **values)

    if req.lang and bundle.get("lang") not in (None, req.lang):
        # 浏览目录可以显式换到回退语种。问答不把另一种语言的资料当成本次指定的证据。
        return reply("handoff", "locale", {
            "zh": "本版没有你选择语言的可用答复。请切换到已发布的语言，或在原会话联系店铺。",
            "en": "No answer is available in this language. Switch to a published language or contact the store.",
            "de": "Keine Antwort in dieser Sprache verfügbar. Bitte die Sprache wechseln oder den Händler kontaktieren.",
        }[req.lang])
    if req.mode == "manual" and not req.task_ref and not req.confirmed:
        msg = "Assistant is turned off. Browse the official guide or contact the store." if is_en else "辅助已关闭，可从本机型指南中选择，也可以联系原店铺。"
        return reply("manual", "manual", msg, suggestions=titles)
    if has_private_text(raw) or any(has_private_text(v or "") for v in (req.facts.variant, req.facts.marking)):
        return help_desk("privacy")
    model = str(bundle.get("model_code") or "")
    if _IDENTITY.search(raw) or (model and re.search(r"(?:不是|并非|非)\s*" + re.escape(model), raw, re.I)):
        return help_desk("model")
    specified = re.search(r"(?:型号|机型|机身)(?:是|写着|为|上是|[:：])?\s*(" + _TOKEN + ")", raw)
    if (specified and model and specified[1].casefold() != model.casefold()
            and not re.search(r"(?:包装|盒子?|标签)(?:上|的)?$", raw[:specified.start()])):
        return help_desk("model")
    lookup = bundle.get("lookup") or {}
    panels = [p["variant"] for p in lookup.get("panels") or []]
    # 排除对包装标记的引用。型号含后缀视作独立型号，不能借用基础款的说明。
    if model:
        other = _PACK.sub("", raw)
        for token in _DEVICE_CODE.finditer(other):
            code = token.group()
            if code.casefold() == model.casefold() or code in panels:
                continue
            if (code.casefold().startswith(model.casefold() + "-")
                    or model.casefold().startswith(code.casefold() + "-")
                    or re.search(r"(?:机型|设备|用的是|这台是|我买的|我的型号|我家是|我的是)\s*$", other[:token.start()])):
                return help_desk("model")
    if not bundle.get("scope_matched", True):
        if req.facts.variant and req.facts.variant not in panels:
            return help_desk("unknown_variant", facts=req.facts)
        return help_desk("scope")
    if guide_ids and _GUIDE_OTHER.search(raw):
        return help_desk("model")
    if guide_ids:
        # “看过说明”不能当成试过操作。买家和客服采用同样的尝试判断。
        action_text = _READ_ONLY.sub("", raw)
        facts, conflict = _facts(action_text, panels, req)
        if req.confirmed and req.facts.attempted is None and not req.facts.variant:
            inferred, conflict = _facts(action_text, panels, req.model_copy(update={"confirmed": False}))
            facts.attempted = inferred.attempted
    else:
        facts, conflict = _facts(raw, panels, req)
    if not lookup:
        facts = LingFacts(attempted=facts.attempted)
    elif req.confirmed and facts.variant:
        # 口头或看图确认时仍需核查同一问句里的明确否定和冲突。
        _, conflict = _facts(raw, panels, req.model_copy(update={"confirmed": False}))
    if conflict:
        return help_desk(conflict)
    context = next((t for t in allowed if t["item_id"] == req.task_ref), None)
    if req.task_ref and not context:
        raise HTTPException(409, "该目标不在当前可用的指导范围，请重新选择")
    step = None
    if req.step_id:
        choices = [(t, s) for t in ([context] if context else allowed)
                   for s in t.get("steps") or [] if s["item_id"] == req.step_id]
        if len(choices) != 1:
            raise HTTPException(409, "当前步骤或图示已不可用，请重新核对")
        context, step = choices[0]
    matched = _find_target(raw, allowed)
    if matched and matched["item_id"] in guide_ids and not _guide_matches(raw, matched, model):
        matched = None
    if context and context["item_id"] in guide_ids and matched and matched is not context:
        return help_desk("scope")
    if facts.attempted and (not matched or matched.get("category") == "fault"
                            or re.search(r"未解决|仍没|失败|不行|没效果|没用|没成功|没变化|还是一样", raw)):
        return help_desk("tried", facts=facts, task_ref=matched["item_id"] if matched else req.task_ref)
    detail = step or context or {}
    help_match = bool(detail.get("help_question") and _score(_key(raw), detail["help_question"]))
    in_place = context and (help_match or req.mode == "manual" or _DEICTIC.search(raw)
                            or (facts.attempted is not None and context.get("category") == "fault"))
    if context and context["item_id"] in guide_ids:
        help_match = bool(detail.get("help_question") and _key(raw)
                          and _key(raw) == _key(detail["help_question"])
                          and (matched is context or _GUIDE_FOLLOW.fullmatch(raw)))
        in_place = bool(help_match or _GUIDE_FOLLOW.fullmatch(raw)
                        or (context.get("category") == "fault" and _GUIDE_UNTRIED.fullmatch(raw)))
    lookup_name = lookup.get("title") or ""
    subject = re.sub(r"查询?|核对|型号|款式|适配", "", lookup_name)
    lookup_question = bool(lookup and not context and not matched and (
        re.fullmatch(r"(?:核对|确认|型号|查型号|核对型号|核对适配|查适配|查询型号)", raw)
        or (req.confirmed and facts.variant in panels and raw.strip() in {facts.variant, facts.variant + "款"})
        or _score(_key(raw), lookup_name)
        or (len(subject) > 1 and subject in raw and re.search(r"哪|买|配|型号|规格|款式", raw))
        or re.search(r"面板|适配|适用|匹配|盒子|外盒|包装|哪个型号", raw)
        or (not req.confirmed and (facts.variant or facts.marking))
    ))
    # 当前步骤里的指代优先于模糊的适配词。明确提到实物款式时才转入核对。
    explicit_observation = facts.variant or facts.marking
    follow_current = in_place and (req.mode == "manual" or not explicit_observation)
    if lookup_question and not (matched and matched["category"] == "fault") and not follow_current:
        title = lookup.get("title") or "适配查询"
        if not facts.variant:
            if not panels:
                return help_desk("unknown_variant", facts=facts)
            prompt_msg = "Please confirm your panel variant first." if is_en else (lookup.get("prompt") or "请先确认当前款式。")
            return reply("clarify", "ask_variant", prompt_msg,
                         missing="variant", facts=facts, options=panels)
        if facts.variant not in panels:
            return help_desk("unknown_variant", facts=facts)
        if not req.confirmed:
            confirm_msg = "Please confirm the detected variant and box marking before checking." if is_en else "请核实识别到的款式和包装标记，再按本次观察核对。"
            return reply("confirm", "confirm", confirm_msg,
                         missing="confirm", options=panels, facts=facts)
        answer = lookup.get("answer")
        if not answer or answer["variant"] != facts.variant:
            return help_desk("unknown_variant", facts=facts)
        marking = answer["marking"]
        mismatch = bool(facts.marking and facts.marking != marking)
        if is_en:
            evidence = f"Matching box marking for {model} ({facts.variant}) is {marking}."
            if mismatch:
                detail = (
                    "The marking does not match. Keep the item as is and contact the store."
                    if facts.sealed is False
                    else "The marking does not match. Do not unseal yet — contact the store to verify."
                )
            elif facts.marking:
                detail = " Matches the marking you provided."
            else:
                detail = " Please verify the full marking on the box before opening."
            if not mismatch:
                detail += " Professional replacement required." if answer.get("professional") else " Confirm replacement instructions with the store."
        else:
            evidence = f"{model} {facts.variant}款对应的完整标记是 {marking}。"
            if mismatch:
                detail = "包装标记不一致，请保留现状，联系店铺核实。" if facts.sealed is False else "包装标记不一致，请先别拆封，联系店铺核实。"
            elif facts.marking:
                detail = "与您提供的标记一致。"
            else:
                detail = "请核对包装上的完整标记，不同或看不清时先别拆封。"
            if not mismatch:
                detail += "请由专业人员更换。" if answer.get("professional") else "更换方式还需另行核实。"
        return reply("mismatch" if mismatch else "answer", "different" if mismatch else "fit",
                     evidence + detail, facts=facts, options=panels, expected_marking=marking,
                     citation={"title": title, "text": evidence})
    if in_place:
        matched = context
    if not matched:
        return help_desk(suggestions=titles, facts=facts)
    ref = matched["item_id"]
    category = matched["category"]
    if category == "fault" and facts.attempted is None:
        ask_msg = "Have you already checked according to the guide, or not yet?" if is_en else "已经按说明检查过，还是尚未尝试？"
        return reply("clarify", "ask_attempted", ask_msg, missing="attempted",
                     task_ref=ref, facts=facts, intent="fault")
    if matched is not context:
        step = None
    text = (help_match and detail.get("help_text")) or _summary(matched, step)
    if not text or is_hazard(text):
        return help_desk()
    intent, card = {"install": ("install", "install_step"), "use": ("daily_operation", "daily_operation"),
                    "fault": ("fault", "fault_card")}.get(category, ("unknown", None))
    return reply(
        "answer", "try_once" if category == "fault" else "guide", text,
        intent=intent, facts=facts, task_ref=ref,
        citation={"title": matched.get("source") or matched["title"], "text": text},
        matched_card={"card_type": card, "card_id": ref, "title": matched["title"], "summary": text[:200]} if card else None,
        suggestions=list(matched.get("aliases") or [])[:3],
    )
