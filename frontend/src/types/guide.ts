export type LangCode = 'zh' | 'en' | 'de'
export type SceneMode = 'unboxing_install' | 'daily_operation' | 'fault_diagnosis'
export type ResolveMode = 'FULL_AI' | 'LITE_VIDEO_STATIC' | 'EXPIRED_BASIC_TEXT'
export type InspectVerdict = 'PASS' | 'FAIL_RETRY' | 'PART_DEFECT' | 'UNCERTAIN' | 'MANUAL_EVIDENCE'
export type ChannelComplianceProfile = 'AMAZON_PURE_SUPPORT' | 'STANDARD_DIRECT'
export type H5EventType = 'SCAN' | 'INSTALL_DONE' | 'FAULT_SOLVED' | 'REORDER_CLICK'
export type ClaimStatus = 'PENDING' | 'VERIFIED'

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
  estimated_mins?: number | null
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
  result_ref?: string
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
  image_url?: string | null
  spec_desc?: Record<string, string> | string | null
  allow_free_claim?: boolean
}

export interface ServiceCommitmentItem {
  title: Record<string, string>
  desc: Record<string, string>
}

export interface ComplianceOptions {
  hide_external_links: boolean
  force_multilang: boolean
  show_no_return_notice: boolean
}

export interface H5ModelConfig {
  short_code?: string
  region_profile?: 'cn' | 'global'
  brand_name: Record<string, string>
  product_id?: string
  model_code?: string
  product_name: Record<string, string>
  channel_compliance_profile: ChannelComplianceProfile
  compliance_options?: ComplianceOptions
  emergency_contact: Record<string, string>
  service_commitments?: ServiceCommitmentItem[]
  safety_notice_preset?: 'water' | 'mech' | 'general' | 'custom'
  safety_notice_custom?: Record<string, string>
  template_type?: string
  spares: SparePartItem[]
  batches: BatchSummary[]
}

export interface H5ModelApiResponse {
  id: string
  merchant_id: string
  merchant_name: string
  code: string
  currency: string
  cross_border_mode: boolean
  effective_lang: LangCode
  ai_live_enabled: boolean
  has_published_snapshot?: boolean
  config: H5ModelConfig
}

export interface ResolveProductResponse {
  mode: ResolveMode
  short_code: string
  region_profile: 'cn' | 'global'
  merchant_id: string
  merchant_name: string
  brand_name: Record<string, string>
  product_id: string
  model_code: string
  product_name: Record<string, string>
  channel_compliance_profile: ChannelComplianceProfile
  compliance_options?: ComplianceOptions
  effective_lang: LangCode
  ai_live_enabled: boolean
  read_mode?: 'legacy' | 'v1'
  has_published_snapshot?: boolean
  event_id?: string | null
  release_no?: number | null
  locked_channel?: string
  support_contact?: Record<string, any>
  active_guide_id: string
  batches: BatchSummary[]
  spares: SparePartItem[]
  emergency_contact: Record<string, string>
  service_commitments?: ServiceCommitmentItem[]
  safety_notice_preset?: 'water' | 'mech' | 'general' | 'custom'
  safety_notice_custom?: Record<string, string>
  template_type?: string
}

export interface H5CatalogItem {
  id: string
  merchant_id: string
  merchant_name: string
  code: string
  name_i18n: Record<string, string>
  brand_name_i18n: Record<string, string>
  currency: string
  read_mode?: 'legacy' | 'v1'
  release_no?: number | null
  cross_border_mode: boolean
  compliance_profile: ChannelComplianceProfile
}

export interface H5UploadResponse {
  photo_url: string
  url: string
  size_bytes: number
}

export interface H5ClaimTicket {
  id: string
  code: string
  merchant_id: string
  model_id: string
  model_code: string
  product_name: Record<string, string>
  part_name: string
  fault_trace: string | null
  photo_url: string
  status: ClaimStatus
  remark: string | null
  ai_audit_note?: string | null
  verified_at: string | null
  created_at: string
  return_channel_guide: string
  copy_payload_text: string
  hmac_sig: string
}

export type MatchedCardType = 'install_step' | 'daily_operation' | 'fault_card' | 'spare_claim'

export interface H5MatchedCard {
  card_type: MatchedCardType
  card_id: string
  title: string
  summary: string
  scene?: SceneMode | null
  badge?: string | null
}

import type { GuideReply, GuideDirectory } from '@shared/task-runner/taskRunnerModel'

export interface H5AiAssistResponse extends GuideReply {
  status: 'ANSWERED' | 'HAZARD_ABORT'
  answer: string
  source: 'rule_hazard' | 'live_llm' | 'rule_fallback'
  intent?: 'install' | 'daily_operation' | 'fault' | 'spare_claim' | 'unknown' | 'hazard'
  matched_card?: H5MatchedCard | null
  matched_fault_id?: string | null
  suggested_part?: string | null
  emergency_contact?: Record<string, string> | null
}

export interface H5StepInspectResponse {
  verdict: InspectVerdict
  confidence: number
  key_part_visible: boolean
  reason: string
  matched_spare_sku?: string | null
  source: 'local_vision_gate' | 'live_vlm' | 'manual_fallback'
  quality_flag?: 'OK' | 'TOO_DARK' | 'OVEREXPOSED' | 'TOO_BLURRY' | 'TOO_SMALL'
  difference_highlight?: string | null
  physical_verify_tip?: string | null
  pass_ref_img_url?: string | null
  fail_ref_img_url?: string | null
}

export interface StepPhotoCheckResult extends H5StepInspectResponse {
  photo_url: string
  step_id: string
  spare_name: string
  fault_trace?: string | null
}

// --- E4 Published V1.0 Task Runner Types (Read-only from T06 -> T03 -> T18 -> T15) ---

export interface PublishedRefItem {
  slot: string
  target_id: string
  position: number
}

export interface PublishedKnowledgeItem {
  item_id: string
  item_kind: string
  rev: number
  payload: Record<string, any>
  refs: PublishedRefItem[]
}

export interface PublishedVariantOption {
  dimension?: string
  value?: string
  variant_key: string
  label: string
  visual_cue: string
  photo_url: string
}

export interface PublishedModelSnapshot {
  support_proof?: string
  directory?: GuideDirectory | null
  lookup?: import('@shared/task-runner/taskRunnerModel').GuideLookupData | null
  has_scoped_tasks?: boolean
  read_mode: 'v1'
  product_id: string
  model_code: string
  event_id: string
  release_no: number | null
  occurred_at: string | null
  locked_channel: string
  entry_code?: string | null
  audience_key: string | null
  lang: string | null
  variant: string | null
  pack?: string | null
  spec?: string | null
  supported_langs: string[]
  needs_scope_selection?: boolean
  needs_variant_selection: boolean
  scope_dimension?: string | null
  scope_prompt?: string
  scope_options?: PublishedVariantOption[]
  scope_matched?: boolean
  variant_matched: boolean
  variant_options: PublishedVariantOption[]
  tasks: PublishedKnowledgeItem[]
  items: Record<string, PublishedKnowledgeItem>
  support_contact: Record<string, any>
  expired_policy_ids: string[]
}
