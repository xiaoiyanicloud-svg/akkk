export type LangCode = 'zh' | 'en' | 'de'
export type SceneMode = 'unboxing_install' | 'daily_operation' | 'fault_diagnosis'
export type ResolveMode = 'FULL_AI' | 'LITE_VIDEO_STATIC' | 'EXPIRED_BASIC_TEXT'
export type InspectVerdict = 'PASS' | 'FAIL_RETRY' | 'PART_DEFECT' | 'UNCERTAIN' | 'MANUAL_EVIDENCE'
export type ChannelComplianceProfile = 'AMAZON_PURE_SUPPORT' | 'STANDARD_DIRECT'
export type VoucherOutcome = 'UNVERIFIED' | 'INTERCEPTED_RETURN' | 'SELF_FIXED_NO_PART' | 'STILL_RETURNED'

export interface SpecOption {
  key: string
  label: Record<string, string>
}

export interface UnboxingItem {
  id: string
  name: Record<string, string>
  thumb_url: string
  spare_sku: string | null
}

export interface HotspotItem {
  x_pct: number
  y_pct: number
  label: Record<string, string>
}

export interface QuickFaqItem {
  q: Record<string, string>
  a: Record<string, string>
}

export interface PhotoCheckConfig {
  enabled: boolean
  svg_mask_type: string
  pass_ref_img_url: string
  fail_ref_img_url: string
  difference_highlight: Record<string, string>
  min_confidence: number
  physical_verify_tip?: Record<string, string> | null
  check_prompt: string
}

export interface GuideStep {
  step_id: string
  scene: SceneMode
  apply_specs: string[]
  title: Record<string, string>
  instruction: Record<string, string>
  pitfall_tip?: Record<string, string> | null
  video_url?: string | null
  poster_url: string
  voice_url: Record<string, string>
  hotspots: HotspotItem[]
  quick_faqs: QuickFaqItem[]
  linked_fault_id?: string | null
  photo_check?: PhotoCheckConfig | null
  consumable_reorder?: Record<string, string> | null
}

export interface FaultCard {
  fault_id: string
  error_code: string
  led_anim_type: string
  symptom_title: Record<string, string>
  symptom_desc: Record<string, string>
  prechecks: { q: Record<string, string>; expected_answer: string }[]
  fix_steps_ref: string[]
  fallback_spare_sku: string | null
}

export interface GuideContentSchema {
  schema_version: string
  supported_langs: LangCode[]
  spec_options: SpecOption[]
  unboxing_items: UnboxingItem[]
  steps: GuideStep[]
  fault_cards: FaultCard[]
}

export interface BatchSummary {
  guide_id: string
  batch_code: string
  batch_label_i18n: Record<string, string>
  batch_thumb_url: string
  content: GuideContentSchema
}

export interface SparePartItem {
  sku: string
  name_i18n: Record<string, string>
  part_cost: number
  reorder_url: string | null
}

export interface ResolveProductResponse {
  mode: ResolveMode
  short_code: string
  region_profile: 'cn' | 'global'
  brand_name: Record<string, string>
  product_id: string
  model_code: string
  product_name: Record<string, string>
  channel_compliance_profile: ChannelComplianceProfile
  effective_lang: LangCode
  ai_live_enabled: boolean
  session_token: string
  active_guide_id: string
  batches: BatchSummary[]
  spares: SparePartItem[]
  emergency_contact: Record<string, string>
  content_confirmed_at: string | null
}

export interface StepAskResponse {
  status: 'ANSWERED' | 'HAZARD_ABORT' | 'MANUAL_FALLBACK'
  answer: string
  source: string
  emergency_contact?: Record<string, string> | null
  remaining_asks: number
}

export interface StepInspectResponse {
  inspect_log_id: string
  verdict: InspectVerdict
  confidence: number
  key_part_visible: boolean
  reason: string
  fix_action: string
  matched_spare_sku: string | null
  proof_image_url: string
  degraded: boolean
  remaining_inspects: number
}

export interface VoucherIssueResponse {
  voucher_no: string
  voucher_type: 'SPARE_DISPATCH' | 'DIAGNOSTIC_REPORT'
  matched_spare_sku: string | null
  matched_spare_name: string | null
  proof_image_url: string
  verdict: InspectVerdict
  neutral_notice: string
  copy_payload_text: string
  return_channel_guide: string
  hmac_sig: string
  created_at: string
}

export interface DemoCatalogItem {
  short_code: string
  model_code: string
  name_i18n: Record<string, string>
  brand_name_i18n: Record<string, string>
  region_profile: 'cn' | 'global'
  compliance_profile: ChannelComplianceProfile
  login_account: string
  currency: string
  unit_return_loss: number
}

export interface VoucherDetailDTO {
  id: string
  voucher_no: string
  product_id: string
  model_code: string
  product_name: string
  matched_spare_sku: string | null
  proof_image_url: string
  currency: string
  return_loss_avoided: number
  spare_part_cost: number
  net_saved_amount: number
  dup_claim_count: number
  outcome: VoucherOutcome
  merchant_order_memo: string | null
  confirmed_by: string | null
  confirmed_at: string | null
  created_at: string
  can_edit_until: string
  suggested_reply_zh: string
  suggested_reply_en: string
}
