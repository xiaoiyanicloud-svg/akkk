export type ClaimStatus = 'PENDING' | 'VERIFIED'
export type ClaimOutcome = 'UNVERIFIED' | 'INTERCEPTED_RETURN' | 'SELF_FIXED_NO_PART' | 'STILL_RETURNED'
export type ClaimsFilterStatus = 'ALL' | 'PENDING' | 'VERIFIED' | 'STILL_RETURNED'
export type DashboardRange = '7d' | '30d' | 'month' | 'all'
export type UserRole = 'owner' | 'cs'
export type ChannelComplianceProfile = 'AMAZON_PURE_SUPPORT' | 'STANDARD_DIRECT'

export interface MerchantUserDTO {
  id: string
  username: string
  role: UserRole
}

export interface MerchantInfoDTO {
  id: string
  name: string
  unit_save_cost: number
  currency: string
  cross_border_mode: boolean
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: MerchantUserDTO
  merchant: MerchantInfoDTO
}

export interface MerchantClaimDTO {
  id: string
  code: string
  merchant_id: string
  model_id: string
  model_code: string
  product_name: string
  part_name: string
  fault_trace: string | null
  photo_url: string
  status: ClaimStatus
  outcome?: ClaimOutcome
  spare_part_cost?: number
  return_loss_avoided?: number
  net_saved_amount?: number
  device_fp_hash?: string | null
  dup_claim_count?: number
  remark: string | null
  ai_audit_note?: string | null
  verified_by: string | null
  verified_at: string | null
  created_at: string
  reply_script_zh: string
  reply_script_en: string
}

export interface MerchantClaimsSummaryResponse {
  total: number
  pending: number
  verified: number
  still_returned: number
  effective_verified: number
}

export interface MerchantModelOption {
  id: string
  code: string
  name: string
}

export interface TopFaultItem {
  model_id?: string
  model_code?: string
  fault_id: string
  error_code: string
  label: string
  count: number
}

export interface CsLeaderboardItem {
  username: string
  verified_count: number
  saved_amount: number
  net_saved_amount?: number
}

export interface DashboardFunnelDTO {
  scan_to_install_rate: number
  fault_self_solve_rate: number
  claim_intercept_rate: number
  install_done_count: number
  fault_solved_count: number
  total_claims_count: number
  effective_verified_count: number
}

export interface PilotMilestoneDTO {
  effective_interceptions: number
  target_min: number
  target_max: number
  progress_pct: number
  status: 'COLLECTING' | 'READY_FOR_RENEWAL' | 'GOAL_REACHED'
  label: string
}

export interface MerchantDashboardResponse {
  merchant: MerchantInfoDTO
  scan_count: number
  install_done_count: number
  fault_solved_count: number
  reorder_click_count: number
  pending_claims_count: number
  verified_claims_count: number
  unit_save_cost: number
  estimated_saved_cost: number
  verified_claims_saved: number
  fault_solved_saved: number
  hard_net_saved?: number
  total_spare_cost?: number
  still_returned_count?: number
  uv_scan_count?: number
  funnel?: DashboardFunnelDTO
  pilot_milestone?: PilotMilestoneDTO
  top_faults: TopFaultItem[]
  cs_leaderboard: CsLeaderboardItem[]
}

export interface WorkspaceChannel {
  id: string
  short_code: string
  channel_compliance_profile: ChannelComplianceProfile
  sticker_mount_type: string
  printed_sticker_qty: number
  sticker_config_json: {
    anti_mix_tag?: string
    title?: Record<string, string>
  }
  unique_device_count: number
  real_scan_count: number
  entry_url: string
  render_url: string
}

export interface WorkspaceGuide {
  id: string
  batch_code: string
  version_no: number
  batch_label_i18n: Record<string, string>
  batch_thumb_url: string | null
  is_active: boolean
  content_confirmed_by: string | null
  content_confirmed_at: string | null
  has_unpublished_draft?: boolean
  content: Record<string, any>
}

export interface WorkspaceProduct {
  id: string
  model_code: string
  name_i18n: Record<string, string>
  brand_name_i18n: Record<string, string>
  template_type: string
  currency: string
  unit_return_loss: number
  loss_confirmed_by: string | null
  spares: any[]
  emergency_contact: Record<string, string>
  service_commitments?: Array<{ title: Record<string, string>; desc: Record<string, string> }>
  safety_notice_preset?: 'water' | 'mech' | 'general' | 'custom'
  safety_notice_custom?: Record<string, string>
  channels: WorkspaceChannel[]
  guides: WorkspaceGuide[]
}

export interface BackupMetadata {
  generated_at: string
  filename: string
  size_bytes: number
  models_count: number
  assets_count: number
}

export interface MerchantDeployConfig {
  webhook_platform: 'wecom' | 'feishu'
  webhook_triggers: {
    claim_created: boolean
    high_risk_fault: boolean
  }
  compliance_options: {
    hide_external_links: boolean
    force_multilang: boolean
    show_no_return_notice: boolean
  }
  last_backup: BackupMetadata | null
}

export interface WebhookTestResult {
  ok: boolean
  delivered: boolean
  platform: string
  http_status: number | null
  provider_code: string | number | null
  provider_message: string
  raw_response: string
  detail: string
}

export interface AiManualParseResponse {
  source: 'live_llm' | 'structured_fallback'
  summary: string
  stats?: {
    install_steps?: number
    daily_operation_steps?: number
    fault_cards?: number
    spares?: number
    images_processed?: number
  }
  content: Record<string, any>
  spares: any[]
  emergency_contact?: Record<string, string>
  service_commitments?: Array<{ title: Record<string, string>; desc: Record<string, string> }>
  safety_notice_preset?: 'water' | 'mech' | 'general' | 'custom'
  safety_notice_custom?: Record<string, string>
}

export interface AiPolishContentResponse {
  source: 'live_llm' | 'rule_fallback'
  mode: 'simplify' | 'translate_en'
  target_type: 'step' | 'fault' | 'service_guarantees'
  result: Record<string, any>
}

export interface AiGenerateFaultResponse {
  source: 'live_llm' | 'rule_fallback'
  fault_id: string
  error_code: string
  led_anim_type: 'red_solid' | 'red_fast_blink_3' | 'red_green_alt'
  led_status_desc: string
  symptom_title: Record<string, string>
  symptom_desc: Record<string, string>
  prechecks: Array<{ q: Record<string, string>; expected_answer: string }>
  matched_step_id: string | null
  matched_part_sku: string | null
  fix_steps_ref: string[]
  fallback_spare_sku: string | null
}

export interface RecommendedSparePart {
  name: string
  name_i18n: Record<string, string>
  suggested_sku: string
  estimated_cost: number
  cycle_note: string
  spec_desc: Record<string, string>
  allow_free_claim: boolean
  reason: string
  image_url: string
}

export interface AiRecommendPartsResponse {
  source: 'live_llm' | 'rule_fallback'
  items: RecommendedSparePart[]
}

export interface WorkspaceResponse {
  tenant: {
    id: string
    name: string
    region_profile: string
    plan_tier: string
    notify_webhook_url: string | null
    contact_wechat: string | null
    cross_border_mode?: boolean
    deploy_config?: MerchantDeployConfig
  }
  products: WorkspaceProduct[]
}

export interface MerchantTeamUserDTO {
  id: string
  username: string
  role: UserRole
  is_active: boolean
  verified_count: number
}

export interface WeeklyReportPushResponse {
  ok: boolean
  delivered: boolean
  skipped: boolean
  week_key: string
  platform?: string
  http_status?: number | null
  provider_code?: string | number | null
  provider_message?: string
  raw_response?: string
  report?: {
    week_key: string
    title: string
    hard_net_saved_7d: number
    verified_count_7d: number
    total_effective_interceptions: number
    milestone_level: number
    renewal_notice_included: boolean
  }
}
