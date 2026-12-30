from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field

LangCode = Literal["zh", "en", "de"]
SceneMode = Literal["unboxing_install", "daily_operation", "fault_diagnosis"]
ChannelComplianceProfile = Literal["AMAZON_PURE_SUPPORT", "STANDARD_DIRECT"]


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
    estimated_mins: int | None = Field(default=None, ge=1, le=120)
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


class SparePartItem(BaseModel):
    sku: str
    name_i18n: dict[str, str]
    part_cost: float
    reorder_url: str | None = None
    image_url: str | None = None
    spec_desc: dict[str, str] = Field(default_factory=dict)
    # 省略和 AI 导入均不构成售后政策，须由负责人明确开启。
    allow_free_claim: bool = Field(default=False, strict=True)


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
    webhook_platform: Literal["wecom", "feishu"] | None = None
    webhook_triggers: dict[str, bool] | None = None


class MerchantComplianceUpdateRequest(BaseModel):
    mode: ChannelComplianceProfile
    hide_external_links: bool = False
    force_multilang: bool = False
    show_no_return_notice: bool = True


class ServiceCommitmentItem(BaseModel):
    title: dict[str, str] = Field(default_factory=dict)
    desc: dict[str, str] = Field(default_factory=dict)


class ProductUpdateRequest(BaseModel):
    unit_return_loss: float = Field(..., gt=0)
    loss_confirmed_by: str | None = Field(default=None, max_length=64)
    spares: list[SparePartItem] = Field(default_factory=list)
    emergency_contact: dict[str, str] = Field(default_factory=dict)
    service_commitments: list[ServiceCommitmentItem] | None = None
    safety_notice_preset: Literal["water", "mech", "general", "custom"] | None = None
    safety_notice_custom: dict[str, str] | None = None


class GuideCreateUpdateRequest(BaseModel):
    product_id: str
    batch_code: str = Field(..., min_length=1, max_length=128)
    batch_label_i18n: dict[str, str]
    batch_thumb_url: str | None = None
    content: GuideContentSchema
    # 工作台合并保存资料与服务信息，旧客户端单独存稿仍可用。
    commercials: ProductUpdateRequest | None = None
    expected_review: str | None = Field(default=None, min_length=64, max_length=64)


class GuideAuthorizeRequest(BaseModel):
    confirmed_by: str = Field(..., min_length=1, max_length=64)
    product_id: str | None = Field(default=None, min_length=1, max_length=64)
    expected_review: str | None = Field(default=None, min_length=64, max_length=64)
    agreed: bool = Field(default=False, strict=True)


class AiManualParseRequest(BaseModel):
    product_id: str | None = Field(default=None, max_length=64)
    model_code: str = Field(..., min_length=1, max_length=64)
    product_name: str = Field(default="", max_length=128)
    template_type: Literal["water_v1", "mech_v1"] = "water_v1"
    region_profile: Literal["cn", "global"] = "cn"
    manual_text: str = Field(default="", max_length=20000)
    bad_reviews: list[str] = Field(default_factory=list)
    reviews: list[str] = Field(default_factory=list)
    bad_reviews_text: str = Field(default="", max_length=10000)
    images: list[str] = Field(default_factory=list, max_length=6)


class AiManualParseResponse(BaseModel):
    source: Literal["live_llm", "structured_fallback"]
    summary: str
    stats: dict[str, int] = Field(default_factory=dict)
    coverage: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)
    content: GuideContentSchema
    spares: list[SparePartItem]
    emergency_contact: dict[str, str] = Field(default_factory=dict)
    service_commitments: list[ServiceCommitmentItem] = Field(default_factory=list)
    safety_notice_preset: Literal["water", "mech", "general", "custom"] = "general"
    safety_notice_custom: dict[str, str] = Field(default_factory=dict)
