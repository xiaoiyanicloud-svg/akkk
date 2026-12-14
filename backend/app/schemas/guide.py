from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field

LangCode = Literal["zh", "en", "de"]
SceneMode = Literal["unboxing_install", "daily_operation", "fault_diagnosis"]
ResolveMode = Literal["FULL_AI", "LITE_VIDEO_STATIC", "EXPIRED_BASIC_TEXT"]
InspectVerdict = Literal["PASS", "FAIL_RETRY", "PART_DEFECT", "UNCERTAIN", "MANUAL_EVIDENCE"]
VoucherType = Literal["SPARE_DISPATCH", "DIAGNOSTIC_REPORT"]
StickerMountType = Literal["SINGLE_FLAT_LABEL"]
ChannelComplianceProfile = Literal["AMAZON_PURE_SUPPORT", "STANDARD_DIRECT"]
VoucherOutcome = Literal["UNVERIFIED", "INTERCEPTED_RETURN", "SELF_FIXED_NO_PART", "STILL_RETURNED"]


class SpecOption(BaseModel):
    key: str
    label: dict[str, str]


class UnboxingItem(BaseModel):
    id: str
    name: dict[str, str]
    thumb_url: str
    spare_sku: str | None = None


class HotspotItem(BaseModel):
    x_pct: float
    y_pct: float
    label: dict[str, str]


class QuickFaqItem(BaseModel):
    q: dict[str, str]
    a: dict[str, str]


class PhotoCheckConfig(BaseModel):
    enabled: bool = True
    svg_mask_type: str = "generic_box"
    pass_ref_img_url: str
    fail_ref_img_url: str
    difference_highlight: dict[str, str]
    min_confidence: float = 0.80
    physical_verify_tip: dict[str, str] | None = None
    check_prompt: str


class GuideStep(BaseModel):
    step_id: str
    scene: SceneMode
    apply_specs: list[str] = Field(default_factory=list)
    title: dict[str, str]
    instruction: dict[str, str]
    pitfall_tip: dict[str, str] | None = None
    video_url: str | None = None
    poster_url: str
    voice_url: dict[str, str] = Field(default_factory=dict)
    hotspots: list[HotspotItem] = Field(default_factory=list)
    quick_faqs: list[QuickFaqItem] = Field(default_factory=list)
    linked_fault_id: str | None = None
    photo_check: PhotoCheckConfig | None = None
    consumable_reorder: dict[str, str] | None = None


class PrecheckQuestion(BaseModel):
    q: dict[str, str]
    expected_answer: str = "yes"


class FaultCard(BaseModel):
    fault_id: str
    error_code: str
    led_anim_type: str
    symptom_title: dict[str, str]
    symptom_desc: dict[str, str] = Field(default_factory=dict)
    prechecks: list[PrecheckQuestion] = Field(default_factory=list)
    fix_steps_ref: list[str] = Field(default_factory=list)
    fallback_spare_sku: str | None = None


class GuideContentSchema(BaseModel):
    schema_version: str = "1.2"
    supported_langs: list[LangCode] = Field(default_factory=lambda: ["zh", "en"])
    spec_options: list[SpecOption] = Field(default_factory=list)
    unboxing_items: list[UnboxingItem] = Field(default_factory=list)
    steps: list[GuideStep] = Field(default_factory=list)
    fault_cards: list[FaultCard] = Field(default_factory=list)


class BatchSummary(BaseModel):
    guide_id: str
    batch_code: str
    batch_label_i18n: dict[str, str]
    batch_thumb_url: str
    content: GuideContentSchema


class SparePartItem(BaseModel):
    sku: str
    name_i18n: dict[str, str]
    part_cost: float
    reorder_url: str | None = None


class ResolveProductResponse(BaseModel):
    mode: ResolveMode = "FULL_AI"
    short_code: str
    region_profile: Literal["cn", "global"]
    brand_name: dict[str, str]
    product_id: str
    model_code: str
    product_name: dict[str, str]
    channel_compliance_profile: ChannelComplianceProfile
    effective_lang: LangCode
    ai_live_enabled: bool = False
    session_token: str
    active_guide_id: str
    batches: list[BatchSummary]
    spares: list[SparePartItem]
    emergency_contact: dict[str, str]
    content_confirmed_at: str | None = None


class StepAskRequest(BaseModel):
    step_id: str
    question: str = Field(..., min_length=1, max_length=500)
    lang: LangCode = "zh"


class StepAskResponse(BaseModel):
    status: Literal["ANSWERED", "HAZARD_ABORT", "MANUAL_FALLBACK"]
    answer: str
    source: Literal["rule_hazard", "live_llm", "offline_grounded", "soft_fallback"]
    emergency_contact: dict[str, str] | None = None
    remaining_asks: int


class StepInspectResponse(BaseModel):
    inspect_log_id: str
    verdict: InspectVerdict
    confidence: float
    key_part_visible: bool
    reason: str
    fix_action: str
    matched_spare_sku: str | None = None
    proof_image_url: str
    degraded: bool = False
    remaining_inspects: int


class VoucherIssueRequest(BaseModel):
    inspect_log_id: str
    voucher_type: VoucherType = "SPARE_DISPATCH"
    matched_spare_sku: str | None = None
    lang: LangCode = "zh"


class VoucherIssueResponse(BaseModel):
    voucher_no: str
    voucher_type: VoucherType
    matched_spare_sku: str | None = None
    matched_spare_name: str | None = None
    proof_image_url: str
    verdict: InspectVerdict
    neutral_notice: str
    copy_payload_text: str
    return_channel_guide: str
    hmac_sig: str
    created_at: str


class TelemetryEventItem(BaseModel):
    scene: SceneMode
    step_id: str | None = None
    event_type: str


class TelemetryBatchRequest(BaseModel):
    events: list[TelemetryEventItem] = Field(default_factory=list, max_length=50)


# ---- Merchant Admin & Magic Confirm Schemas ----

class MerchantLoginRequest(BaseModel):
    account: str
    password: str


class MerchantLoginResponse(BaseModel):
    access_token: str
    tenant_id: str
    tenant_name: str
    region_profile: str
    plan_tier: str


class VoucherDetailDTO(BaseModel):
    id: str
    voucher_no: str
    product_id: str
    model_code: str
    product_name: str
    matched_spare_sku: str | None
    proof_image_url: str
    currency: str
    return_loss_avoided: float
    spare_part_cost: float
    net_saved_amount: float
    dup_claim_count: int
    outcome: VoucherOutcome
    merchant_order_memo: str | None
    confirmed_by: str | None
    confirmed_at: str | None
    created_at: str
    can_edit_until: str
    suggested_reply_zh: str
    suggested_reply_en: str


class VoucherConfirmRequest(BaseModel):
    outcome: VoucherOutcome
    confirmed_by: str = Field(..., min_length=1, max_length=64)
    merchant_order_memo: str | None = Field(default=None, max_length=64)


class VoucherConfirmResponse(BaseModel):
    voucher: VoucherDetailDTO
    reply_script_zh: str
    reply_script_en: str


class DashboardResponse(BaseModel):
    tenant_name: str
    plan_tier: str
    currency: str
    unit_return_loss_benchmark: float
    loss_confirmed_by: str | None
    used_ai_count: int
    monthly_ai_quota: int
    ai_cost_fen_total: int
    confirmed_intercept_orders: int
    confirmed_net_saved: float
    confirmed_taught_orders: int
    pending_orders: int
    uv_scanned: int
    uv_entered_guide: int
    uv_self_taught_done: int
    zero_token_chip_hits: int
    consumable_reorder_clicks: int
    milestone_ready_for_renewal: bool
    live_ai_configured: bool = False
    cs_leaderboard: list[dict[str, Any]]
    top_bottlenecks: list[dict[str, Any]]


class GuideCreateUpdateRequest(BaseModel):
    product_id: str
    batch_code: str
    batch_label_i18n: dict[str, str]
    batch_thumb_url: str | None = None
    content: GuideContentSchema


class GuideAuthorizeRequest(BaseModel):
    confirmed_by: str = Field(..., min_length=1, max_length=64)


class ChannelConfigUpdateRequest(BaseModel):
    channel_compliance_profile: ChannelComplianceProfile
    sticker_config_json: dict[str, Any] = Field(default_factory=dict)


class ProductCreateRequest(BaseModel):
    model_code: str
    name_i18n: dict[str, str]
    brand_name_i18n: dict[str, str]
    template_type: Literal["mech_v1", "water_v1"] = "mech_v1"
    currency: Literal["CNY", "USD"] = "CNY"
    unit_return_loss: float = 300.0
    loss_confirmed_by: str | None = None
    short_code: str
    channel_compliance_profile: ChannelComplianceProfile = "STANDARD_DIRECT"


class MerchantSettingsUpdateRequest(BaseModel):
    notify_webhook_url: str | None = None
    contact_wechat: str | None = Field(default=None, max_length=64)


class ProductUpdateRequest(BaseModel):
    unit_return_loss: float = Field(..., gt=0)
    loss_confirmed_by: str | None = Field(default=None, max_length=64)
    spares: list[SparePartItem] = Field(default_factory=list)
    emergency_contact: dict[str, str] = Field(default_factory=dict)
