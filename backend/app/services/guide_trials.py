"""私有指南试走。只消费服务端冻结的必测项和本次重验后的目录。

T17 归属、候选摘要、有效期、授权重验及并发写入由发布服务负责。
本模块独占 guide_* 会话的 events，保留 session_started，不截掉早期步骤。
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata

from fastapi import HTTPException
from pydantic import ValidationError

from app.schemas.api_schemas import H5AiAssistRequest
from app.services.ai_assist_svc import is_hazard
from app.services.ling_svc import _summary, has_private_text
from app.services.ling_llm_svc import answer_local
from app.services.official_state_svc import parse_audience_key


def _digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _require(ok, message: str, status: int = 422) -> None:
    if not ok:
        raise HTTPException(status, message)


def _ids(rows: list[dict]) -> list[str]:
    _require(isinstance(rows, list) and rows, "试走缺少目标或真实步骤", 409)
    ids = [row.get("item_id") if isinstance(row, dict) else None for row in rows]
    _require(all(isinstance(i, str) and i.strip() for i in ids) and len(set(ids)) == len(ids),
             "试走对象标识缺失或重复", 409)
    return ids


def _catalog(rows: list[dict]) -> str:
    """确认试问所见目录完整，尤其不可把撤权后的空目录当作「无依据」证明。"""
    _ids(rows)
    records = []
    for row in sorted(rows, key=lambda t: t["item_id"]):
        _require(type(row.get("rev")) is int and row["rev"] > 0
                 and all(isinstance(row.get(k), str) and row[k].strip()
                         for k in ("title", "source", "category", "kind")), "冻结指南缺少修订或出处", 409)
        _ids(row.get("steps"))
        record = {k: row.get(k) for k in ("item_id", "rev", "category", "kind", "title", "source",
                                          "summary", "aliases", "prerequisite", "scope", "ai_citable")}
        if row.get("guidance"):
            record["guidance"] = row["guidance"]
        if row.get("related_id"):
            record.update(related_id=row["related_id"], related_rev=row["related_rev"])
        # 试走图片地址按会话生成，不参加目录相等性判断。媒体授权由上层逐次重验。
        record["steps"] = [{k: step.get(k) for k in ("item_id", "title", "instruction", "expected_result")}
                           for step in row["steps"]]
        records.append(record)
    # 新增多通道匹配后，旧算法下通过的候选需重建；不修改正式内容或历史记录。
    return _digest({"answer_rule": 2, "targets": records})


def _case_key(case: dict) -> str:
    # 不包括预览时追加的 latest_result、latest_check_id 等动态状态。
    keys = ("audience_key", "path_kind", "expected_terminal", "task_id", "task_rev", "task_title",
            "required_step_ids", "question", "guide_catalog", "guide_citation", "guide_answer",
            "guide_reason", "enforce_zero_external_links", "requires_safety_ack")
    return "guide:" + _digest([case.get(k) for k in keys])


def guide_trials(public_bundle, keys) -> list[dict]:
    """每个范围各自验证全部目标，并要求在完整目录中实际提出一道无依据问题。"""
    result = []
    for aud in sorted(set(keys)):
        rows = public_bundle[aud].get("guide_targets", [])
        if rows == []:
            continue
        common = {
            "audience_key": aud, "guide_catalog": _catalog(rows),
            "enforce_zero_external_links": parse_audience_key(aud)["channel"] == "AMAZON_PURE_SUPPORT",
        }
        is_en = parse_audience_key(aud)["lang"] == "en"
        for row in sorted(rows, key=lambda t: t["item_id"]):
            base = {**common, "task_id": row["item_id"], "task_rev": row["rev"], "task_title": row["title"]}
            steps = _ids(row["steps"])
            walk = {**base, "requires_safety_ack": bool(row.get("prerequisite"))}
            result.append({**walk, "path_kind": "guide_success", "expected_terminal": "completed",
                           "required_step_ids": steps})
            result.append({**walk, "path_kind": "guide_handoff", "expected_terminal": "handoff",
                           "required_step_ids": steps[:1]})
            if row.get("ai_citable") is not True:
                continue
            # 故障类的正向试问需明确尚未尝试。不能直接传 task_ref 强迫命中。
            question = (("Not tried yet, " if is_en else "还没尝试，") if row["category"] == "fault" else "") + row["title"]
            expected = {"title": row["source"], "text": _summary(row, None)}
            result.append({**base, "path_kind": "guide_question", "expected_terminal": "answer",
                           "required_step_ids": [], "question": question, "guide_citation": _digest(expected),
                           "guide_answer": _digest(expected["text"]),
                           "guide_reason": "try_once" if row["category"] == "fault" else "guide"})
        result.append({**common, "path_kind": "guide_question", "expected_terminal": "handoff",
                       "task_id": None, "task_rev": None,
                       "task_title": "Ask an unsupported question for this edition" if is_en else "请试问一项本版没有依据的问题",
                       "required_step_ids": [], "question": "", "guide_reason": "no_match"})
    for case in result:
        case["case_key"] = _case_key(case)
    return result


def _event(case: dict, seq: int, event: str, **fields) -> dict:
    return {"type": event, "seq": seq, "case_key": case["case_key"], **fields}


def _step_log(case: dict, visited: list) -> list[dict]:
    prefix = [_event(case, 1, "ack_safety")] if case.get("requires_safety_ack") else []
    return prefix + [_event(case, i, "guide_step", step_id=sid)
                     for i, sid in enumerate(visited, 1 + len(prefix))]


def _finish(case: dict) -> dict:
    kind = "guide_finish" if case["path_kind"] == "guide_success" else "guide_handoff"
    return _event(case, len(_step_log(case, case["required_step_ids"])) + 1, kind,
                  item_id=case["task_id"], rev=case["task_rev"])


def _session(state: dict, case: dict) -> bool:
    events = state.get("events")
    return bool(
        case["case_key"] == _case_key(case) and state.get("session_kind") == "interactive_v2"
        and state.get("task_id") == case["task_id"] and state.get("path_kind") == case["path_kind"]
        and state.get("required_step_ids") == case["required_step_ids"]
        and isinstance(state.get("visited_steps"), list)
        and isinstance(events, list) and events and isinstance(events[0], dict)
        and events[0].get("type") == "session_started" and events[0].get("at")
        and state.get("result_choice") is None and not state.get("verified_lookup")
        and not state.get("scope_options_seen") and not state.get("scope_choices_tested")
        and not state.get("fit_confirmed")
        and (case.get("requires_safety_ack") or state.get("safety_acknowledged") is False)
    )


def _question_proof(case: dict, question: str, answer: dict) -> dict | None:
    """只保存题目和答案指纹与命中依据，不保存试问原话和模型上下文。"""
    if answer.get("status") != "ANSWERED" or not (answer.get("answer") or "").strip():
        return None
    result = answer.get("result")
    if (result != case["expected_terminal"] or answer.get("task_ref") != case["task_id"]
            or answer.get("reason") != case["guide_reason"]):
        return None
    citation = answer.get("citation")
    card = answer.get("matched_card")
    if result == "answer":
        if (not citation or not citation.get("text") or citation["text"] != answer["answer"]
                or _digest(citation) != case["guide_citation"] or _digest(answer["answer"]) != case["guide_answer"]
                or (card and card.get("card_id") != case["task_id"])):
            return None
    elif (result != "handoff" or answer.get("reason") != "no_match" or citation or card
          or answer.get("matched_fault_id") or answer.get("suggested_part")):
        # 风险、隐私、型号不符、已试失败、权限收窄等都不能替代真正缺少依据的试问。
        return None
    return _event(case, 1, "guide_ask", question_digest=_digest(question),
                  answer_digest=_digest(answer["answer"]), result=result, reason=answer["reason"],
                  task_ref=answer.get("task_ref"), rev=case["task_rev"],
                  citation_digest=_digest(citation) if citation else None)


def advance_guide(state, case, view, event, data) -> dict | None:
    """合法事件原位推进。试问未命中预期时仍返回真实答复，允许重新试问。"""
    _require(_session(state, case), "会话与必测项不一致，请重新试走", 409)
    _require(state.get("terminal_state") is None and not state.get("handoff_opened")
             and not state.get("verified_guide"), "本次试走已经结束，请重新开始", 409)
    aud = case["audience_key"]
    scope = parse_audience_key(aud)
    _require(view.get("audience_key") == aud and view.get("lang") == scope["lang"]
             and view.get("locked_channel") == scope["channel"] and view.get("scope_matched") is True
             and not view.get("needs_scope_selection"), "试走范围不一致或尚未确定", 409)
    rows = (view.get("directory") or {}).get("targets")
    _require(_catalog(rows) == case["guide_catalog"], "试走目录已变化，请重新核对本版依据", 409)
    required, visited = case["required_step_ids"], state["visited_steps"]
    if case.get("requires_safety_ack") and state.get("safety_acknowledged") is not True:
        _require(event == "ack_safety" and data == {} and not visited and len(state["events"]) == 1,
                 "请先确认当前指南的安全前提")
        state.update(safety_acknowledged=True, events=[*state["events"], _event(case, 1, event)])
        return None
    _require(visited == required[:len(visited)] and state["events"][1:] == _step_log(case, visited),
             "试走步骤记录不完整，请重新开始", 409)
    _require(isinstance(data, dict), "试走参数格式不正确")
    path = case["path_kind"]
    answer = None
    if path == "guide_question":
        _require(event == "guide_ask" and set(data) == {"question"} and isinstance(data["question"], str),
                 "请通过私有试问验证该项")
        question = unicodedata.normalize("NFKC", data["question"]).strip()
        _require(1 <= len(question) <= 500 and sum(c.isalnum() for c in question) >= 2,
                 "请填写完整的试问内容")
        _require(is_hazard(question) or not has_private_text(question), "请去掉联系方式和个人信息后再试问")
        try:
            req = H5AiAssistRequest(model_id=view.get("product_id") or view.get("model_id"),
                                    question=question, mode="local", lang=view["lang"])
        except ValidationError as exc:
            raise HTTPException(422, "请核对试问范围和问题内容") from exc
        answer = answer_local(view, req).model_dump(mode="json")
        last = _question_proof(case, question, answer)
        if last is None:
            return answer
    else:
        _require(path in {"guide_success", "guide_handoff"}, "不支持的指南试走路径")
        if event == "guide_step":
            pos = len(visited)
            _require(pos < len(required) and data == {"step_id": required[pos]}, "请按冻结顺序逐步核对")
            state["visited_steps"] = [*visited, data["step_id"]]
            state["events"] = [*state["events"], _event(case, len(state["events"]), event, step_id=data["step_id"])]
            return None
        last = _finish(case)
        _require(required and visited == required and event == last["type"]
                 and type(data.get("rev")) is int
                 and data == {"item_id": case["task_id"], "rev": case["task_rev"]},
                 "试走未按顺序完成，或目标、修订和终点不符")
    events = [*state["events"], last]
    state.update(events=events, terminal_state=case["expected_terminal"],
                 handoff_opened=case["expected_terminal"] == "handoff",
                 verified_guide=case["case_key"], guide_trace=_digest(events))
    return answer


def guide_pass(state, case) -> bool:
    """只用服务端 T17 的完整记录和重新计算的冻结用例判定。无效、截断或混入旧事件时失败。"""
    try:
        if (not _session(state, case) or state.get("verified_guide") != case["case_key"]
                or state.get("terminal_state") != case["expected_terminal"]
                or state.get("handoff_opened") is not (case["expected_terminal"] == "handoff")
                or state.get("guide_trace") != _digest(state["events"])):
            return False
        path, terminal = case["path_kind"], case["expected_terminal"]
        steps, events = case["required_step_ids"], state["events"][1:]
        if (state["visited_steps"] != steps
                or state.get("safety_acknowledged") is not bool(case.get("requires_safety_ack"))):
            return False
        if path in ("guide_success", "guide_handoff"):
            return (bool(steps) and len(set(steps)) == len(steps)
                    and terminal == ("completed" if path == "guide_success" else "handoff")
                    and _digest(events) == _digest([*_step_log(case, steps), _finish(case)]))
        if path != "guide_question" or steps or len(events) != 1:
            return False
        proof = events[0]
        if not all(re.fullmatch("[0-9a-f]{64}", proof[k]) for k in ("question_digest", "answer_digest")):
            return False
        reason = case["guide_reason"]
        if terminal == "answer":
            if (not case["task_id"] or not case.get("guide_citation") or reason not in ("guide", "try_once")
                    or proof["answer_digest"] != case["guide_answer"]):
                return False
        elif terminal != "handoff" or case["task_id"] is not None or reason != "no_match":
            return False
        expected = _event(case, 1, "guide_ask", question_digest=proof["question_digest"],
                          answer_digest=proof["answer_digest"], result=terminal, reason=reason,
                          task_ref=case["task_id"], rev=case["task_rev"], citation_digest=case.get("guide_citation"))
        return _digest(proof) == _digest(expected)
    except (AttributeError, KeyError, TypeError, ValueError):
        return False
