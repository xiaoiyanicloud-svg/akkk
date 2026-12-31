from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field

LangCode = Literal["zh", "en", "de"]
EventType = Literal["SCAN", "INSTALL_DONE", "FAULT_SOLVED", "REORDER_CLICK"]
ClaimStatus = Literal["PENDING", "VERIFIED"]
ClaimOutcome = Literal["UNVERIFIED", "INTERCEPTED_RETURN", "SELF_FIXED_NO_PART", "STILL_RETURNED"]
InspectVerdict = Literal["PASS", "FAIL_RETRY", "PART_DEFECT", "UNCERTAIN", "MANUAL_EVIDENCE"]
UserRole = Literal["owner", "cs"]
MatchedCardType = Literal["install_step", "daily_operation", "fault_card", "spare_claim"]


class H5EventRequest(BaseModel):
    model_id: str = Field(..., min_length=1, max_length=64)
    event_type: EventType
    fault_id: str | None = Field(default=None, max_length=64)
    device_fp_hash: str | None = Field(default=None, max_length=64)
    entry_code: str | None = Field(default=None, max_length=96)
    publication_id: str | None = Field(default=None, max_length=64)
    audience_key: str | None = Field(default=None, max_length=128)
    lang: LangCode | None = None
    variant: str | None = Field(default=None, max_length=64)
    pack: str | None = Field(default=None, max_length=64)
    spec: str | None = Field(default=None, max_length=64)
    task_ref: str | None = Field(default=None, max_length=64)
    result_basis: str | None = Field(default=None, max_length=64)
    client_event_id: str | None = Field(default=None, max_length=128)


class H5VerifyActionRequest(BaseModel):
    action: Literal[
        "start_task",
        "advance_step",
        "resume_bookmark",
        "switch_scope",
        "restore_page",
        "submit_result",
        "open_claim",
        "open_related_task",
    ] = "advance_step"
    event_id: str | None = Field(default=None, max_length=64)
    entry_code: str | None = Field(default=None, max_length=96)
    audience_key: str | None = Field(default=None, max_length=128)
    lang: str | None = Field(default=None, max_length=16)
    variant: str | None = Field(default=None, max_length=64)
    pack: str | None = Field(default=None, max_length=64)
    spec: str | None = Field(default=None, max_length=64)
    task_id: str | None = Field(default=None, max_length=64)
    step_id: str | None = Field(default=None, max_length=64)
    compatible_confirmed: bool = False
    next_step_id: str | None = Field(default=None, max_length=64)


class H5ClaimCreateRequest(BaseModel):
    model_id: str = Field(..., min_length=1, max_length=64)
    part_name: str = Field(default="", max_length=128)
    part_sku: str | None = Field(default=None, max_length=64)
    fault_trace: str | None = Field(default=None, max_length=256)
    photo_url: str | None = Field(default=None, max_length=512)
    device_fp_hash: str | None = Field(default=None, max_length=64)
    entry_code: str | None = Field(default=None, max_length=96)
    audience_key: str | None = Field(default=None, max_length=128)
    part_ref: str | None = Field(default=None, max_length=64)
    handoff_summary: str | None = Field(default=None, max_length=1000)
    consent: bool = Field(False, strict=True)
    request_key: str | None = Field(None, min_length=16, max_length=96, pattern=r"^[A-Za-z0-9_-]+$")
    publication_id: str | None = Field(None, max_length=64)


class H5ClaimResponse(BaseModel):
    id: str
    code: str
    merchant_id: str
    model_id: str
    model_code: str
    product_name: dict[str, str] = Field(default_factory=dict)
    part_name: str
    fault_trace: str | None = None
    photo_url: str
    status: ClaimStatus
    outcome: ClaimOutcome = "UNVERIFIED"
    outcome_at: str | None = None
    publication_id: str | None = None
    policy_ref: str | None = None
    cost_promise: str = "unknown"
    remark: str | None = None
    ai_audit_note: str | None = None
    verified_by: str | None = None
    verified_at: str | None = None
    created_at: str
    return_channel_guide: str
    copy_payload_text: str
    hmac_sig: str


class LingFacts(BaseModel):
    """本次观察由使用人确认，不能作为厂家事实或写入资料。"""
    variant: str | None = Field(default=None, max_length=64)
    marking: str | None = Field(default=None, max_length=64)
    sealed: bool | None = Field(default=None, strict=True)
    attempted: bool | None = Field(default=None, strict=True)


class LingCitation(BaseModel):
    title: str
    text: str


class LingTurn(BaseModel):
    role: Literal["user", "assistant"]
    text: str = Field(..., min_length=1, max_length=240)


class LingAction(BaseModel):
    type: Literal["open_target", "open_category", "open_parts", "open_service", "open_diagram", "open_handoff"]
    label: str = Field(..., min_length=1, max_length=40)
    target_id: str | None = Field(default=None, max_length=64)
    category: Literal["install", "use", "manual", "fault"] | None = None


class H5AiAssistRequest(BaseModel):
    model_id: str = Field(..., min_length=1, max_length=64)
    question: str = Field(..., min_length=1, max_length=500)
    event_id: str | None = Field(default=None, min_length=1, max_length=64)
    task_ref: str | None = Field(default=None, min_length=1, max_length=64)
    facts: LingFacts = Field(default_factory=LingFacts)
    confirmed: bool = Field(default=False, strict=True)
    mode: Literal["local", "manual"] = "local"
    step_id: str | None = Field(default=None, max_length=64)
    entry_code: str | None = Field(default=None, max_length=96)
    variant: str | None = Field(default=None, max_length=64)
    pack: str | None = Field(default=None, max_length=64)
    spec: str | None = Field(default=None, max_length=64)
    batch_code: str | None = Field(default=None, max_length=64)
    guide_id: str | None = Field(default=None, max_length=64)
    lang: LangCode | None = None
    ui_lang: LangCode | None = None
    history: list[LingTurn] = Field(default_factory=list, max_length=6)


class MatchedCardDTO(BaseModel):
    card_type: MatchedCardType
    card_id: str
    title: str
    summary: str
    scene: Literal["unboxing_install", "daily_operation", "fault_diagnosis"] | None = None
    badge: str | None = None


class H5AiAssistResponse(BaseModel):
    status: Literal["ANSWERED", "HAZARD_ABORT"]
    answer: str
    source: Literal["rule_hazard", "live_llm", "rule_fallback"]
    intent: Literal["install", "daily_operation", "fault", "spare_claim", "unknown", "hazard"] = "unknown"
    matched_card: MatchedCardDTO | None = None
    matched_fault_id: str | None = None
    suggested_part: str | None = None
    emergency_contact: dict[str, str] | None = None
    event_id: str | None = None
    result: Literal["answer", "clarify", "confirm", "mismatch", "handoff", "hazard", "manual"] | None = None
    reason: str | None = None
    task_ref: str | None = None
    facts: LingFacts = Field(default_factory=LingFacts)
    missing: Literal["variant", "attempted", "confirm"] | None = None
    options: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    citation: LingCitation | None = None
    expected_marking: str | None = None
    actions: list[LingAction] = Field(default_factory=list)


class H5StepInspectRequest(BaseModel):
    model_id: str = Field(..., min_length=1, max_length=64)
    step_id: str = Field(..., min_length=1, max_length=64)
    photo_url: str = Field(..., min_length=1, max_length=512)
    entry_code: str | None = Field(default=None, max_length=96)
    variant: str | None = Field(default=None, max_length=64)
    pack: str | None = Field(default=None, max_length=64)
    spec: str | None = Field(default=None, max_length=64)
    batch_code: str | None = Field(default=None, max_length=64)
    guide_id: str | None = Field(default=None, max_length=64)
    lang: LangCode | None = None
    device_fp_hash: str | None = Field(default=None, max_length=64)


class H5StepInspectResponse(BaseModel):
    verdict: InspectVerdict
    confidence: float = 0.0
    key_part_visible: bool = False
    reason: str
    matched_spare_sku: str | None = None
    source: Literal["local_vision_gate", "live_vlm", "manual_fallback"]
    quality_flag: Literal["OK", "TOO_DARK", "OVEREXPOSED", "TOO_BLURRY", "TOO_SMALL"] = "OK"
    difference_highlight: str | None = None
    physical_verify_tip: str | None = None
    pass_ref_img_url: str | None = None
    fail_ref_img_url: str | None = None


class MerchantLoginRequest(BaseModel):
    username: str | None = Field(default=None, max_length=64)
    account: str | None = Field(default=None, max_length=64)
    password: str = Field(..., min_length=1, max_length=128)


class MerchantVerifyClaimRequest(BaseModel):
    remark: str | None = Field(default=None, max_length=500)


class MerchantClaimRemarkPatchRequest(BaseModel):
    remark: str | None = Field(default=None, max_length=500)


class OutcomeEvidence(BaseModel):
    model_config = {"extra": "forbid", "str_strip_whitespace": True}
    return_intent_ref: str | None = Field(None, min_length=1, max_length=96)
    intervention_ref: str | None = Field(None, min_length=1, max_length=96)
    retention_ref: str | None = Field(None, min_length=1, max_length=96)
    dispatch_ref: str | None = Field(None, min_length=1, max_length=96)
    actual_cost_ref: str | None = Field(None, min_length=1, max_length=96)
    avoided_loss_ref: str | None = Field(None, min_length=1, max_length=96)
    actual_cost: float | None = Field(None, ge=0, le=1e12, allow_inf_nan=False, strict=True)
    avoided_loss: float | None = Field(None, ge=0, le=1e12, allow_inf_nan=False, strict=True)


class MerchantClaimOutcomePatchRequest(BaseModel):
    outcome: ClaimOutcome
    expected_revision: int = Field(0, ge=0)
    evidence: OutcomeEvidence | None = None
    currency: str | None = Field(None, min_length=1, max_length=8)
    remark: str | None = Field(default=None, max_length=500)


class MerchantSettingsPatchRequest(BaseModel):
    unit_save_cost: float = Field(..., gt=0)
    currency: str | None = Field(default=None, min_length=1, max_length=8)
    cross_border_mode: bool | None = None


class MerchantUserDTO(BaseModel):
    id: str
    username: str
    role: UserRole


class MerchantInfoDTO(BaseModel):
    id: str
    name: str
    unit_save_cost: float
    currency: str
    cross_border_mode: bool


class MerchantClaimDTO(BaseModel):
    id: str
    code: str
    merchant_id: str
    model_id: str
    model_code: str
    product_name: str
    part_name: str
    fault_trace: str | None = None
    photo_url: str
    status: ClaimStatus
    outcome: ClaimOutcome = "UNVERIFIED"
    outcome_at: str | None = None
    publication_id: str | None = None
    audience_key: str | None = None
    part_ref: str | None = None
    bundle_ref: str | None = None
    policy_ref: str | None = None
    handoff_summary: str | None = None
    consent_at: str | None = None
    needs_review: bool = False
    result_revision: int = 0
    evidence: dict[str, str | float] | None = None
    dispatched: bool = False
    spare_part_cost: float | None = None
    return_loss_avoided: float | None = None
    net_saved_amount: float | None = None
    dup_claim_count: int = 0
    remark: str | None = None
    ai_audit_note: str | None = None
    verified_by: str | None = None
    verified_at: str | None = None
    created_at: str
    reply_script_zh: str
    reply_script_en: str


class MerchantClaimsSummaryResponse(BaseModel):
    total: int
    pending: int
    verified: int
    still_returned: int
    effective_verified: int = 0
    intercepted_return: int = 0
    self_fixed_no_part: int = 0


class DashboardFunnelDTO(BaseModel):
    scan_to_install_rate: float = 0.0
    fault_self_solve_rate: float = 0.0
    claim_intercept_rate: float = 0.0
    install_done_count: int = 0
    fault_solved_count: int = 0
    total_claims_count: int = 0
    effective_verified_count: int = 0


class PilotMilestoneDTO(BaseModel):
    effective_interceptions: int = 0
    target_min: int = 5
    target_max: int = 10
    progress_pct: float = 0.0
    status: Literal["COLLECTING", "READY_FOR_RENEWAL", "GOAL_REACHED"] = "COLLECTING"
    label: str = ""


class CsLeaderboardItem(BaseModel):
    username: str
    verified_count: int
    saved_amount: float | None = None
    net_saved_amount: float | None = None


class MerchantDashboardResponse(BaseModel):
    merchant: MerchantInfoDTO
    scan_count: int
    install_done_count: int
    fault_solved_count: int
    reorder_click_count: int
    pending_claims_count: int
    verified_claims_count: int
    unit_save_cost: float
    estimated_saved_cost: float
    verified_claims_saved: float | None
    fault_solved_saved: float
    hard_net_saved: float | None = None
    total_spare_cost: float | None = None
    unconfirmed_count: int = 0
    legacy_review_count: int = 0
    still_returned_count: int = 0
    intercepted_return_count: int = 0
    self_fixed_count: int = 0
    uv_scan_count: int = 0
    funnel: DashboardFunnelDTO = Field(default_factory=DashboardFunnelDTO)
    pilot_milestone: PilotMilestoneDTO = Field(default_factory=PilotMilestoneDTO)
    period_basis: str = "outcome_at"
    top_faults: list[dict[str, Any]]
    cs_leaderboard: list[CsLeaderboardItem] = Field(default_factory=list)


class AiPolishContentRequest(BaseModel):
    product_id: str | None = Field(default=None, max_length=64)
    mode: Literal["simplify", "translate_en"]
    target_type: Literal["step", "fault", "service_guarantees"]
    template_type: Literal["water_v1", "mech_v1"] = "water_v1"
    payload: dict[str, Any] = Field(default_factory=dict)


class AiPolishContentResponse(BaseModel):
    source: Literal["live_llm", "rule_fallback"]
    mode: Literal["simplify", "translate_en"]
    target_type: Literal["step", "fault", "service_guarantees"]
    result: dict[str, Any] = Field(default_factory=dict)


class AiGenerateFaultRequest(BaseModel):
    product_id: str | None = Field(default=None, max_length=64)
    symptom: str = Field(..., min_length=1, max_length=300)
    template_type: Literal["water_v1", "mech_v1"] = "water_v1"
    existing_steps: list[dict[str, Any]] = Field(default_factory=list)
    existing_parts: list[dict[str, Any]] = Field(default_factory=list)


class AiGenerateFaultResponse(BaseModel):
    source: Literal["live_llm", "rule_fallback"]
    fault_id: str
    error_code: str
    notice: str = ""
    led_anim_type: Literal["", "red_solid", "red_fast_blink_3", "red_green_alt"]
    led_status_desc: str
    symptom_title: dict[str, str]
    symptom_desc: dict[str, str]
    prechecks: list[dict[str, Any]] = Field(default_factory=list)
    matched_step_id: str | None = None
    matched_part_sku: str | None = None
    fix_steps_ref: list[str] = Field(default_factory=list)
    fallback_spare_sku: str | None = None


class AiRecommendPartsRequest(BaseModel):
    product_id: str | None = Field(default=None, max_length=64)
    model_name: str = Field(..., min_length=1, max_length=128)
    template_type: Literal["water_v1", "mech_v1"] = "water_v1"
    existing_part_names: list[str] = Field(default_factory=list)


class RecommendedSparePart(BaseModel):
    name: str
    name_i18n: dict[str, str]
    suggested_sku: str
    estimated_cost: float
    cycle_note: str
    spec_desc: dict[str, str]
    allow_free_claim: bool
    reason: str
    image_url: str


class AiRecommendPartsResponse(BaseModel):
    reference_only: Literal[True] = True
    source: Literal["live_llm", "rule_fallback"]
    items: list[RecommendedSparePart] = Field(default_factory=list)
