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
  unit_save_cost?: number
  currency: string
  cross_border_mode: boolean
}

export interface LoginResponse {
  access_token: string
  token_type: string
  user: MerchantUserDTO
  merchant: MerchantInfoDTO
}

export interface OutcomeSubmission {
  outcome: ClaimOutcome
  evidence?: Record<string, string | number>
  currency?: string
}
export interface MerchantClaimDTO {
  result_revision: number
  dispatched: boolean
  evidence?: Record<string, string | number>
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
  outcome_at?: string | null
  needs_review?: boolean
  publication_id?: string | null
  consent_at?: string | null
  handoff_summary?: string | null
  policy_ref?: string | null
  bundle_ref?: string | null
  spare_part_cost?: number | null
  return_loss_avoided?: number | null
  net_saved_amount?: number | null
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
  saved_amount: number | null
  net_saved_amount?: number | null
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
  verified_claims_saved: number | null
  fault_solved_saved: number
  intercepted_return_count: number
  unconfirmed_count: number
  legacy_review_count: number
  self_fixed_count: number
  hard_net_saved: number | null
  total_spare_cost: number | null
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

export type MaterialCategory = 'manual' | 'installation' | 'operation' | 'troubleshooting'

export interface GuideMaterial {
  source_version_id?: string
  id: string
  category: MaterialCategory
  name: string
  media_type: string
  size: number
  created_at: string
}

export type SourceRedactionState = 'not_applicable' | 'redacted' | 'pending'
export type SourceBindingDecision = 'grant' | 'restrict' | 'revoke'
export type SourceRight = 'internal_read' | 'ai_extract' | 'display_copy' | 'public_display'

export interface SourceBindingDTO {
  binding_id: string
  grant_rev: number
  source_id: string
  version_no: number
  product_id: string | null
  context_key: string
  purpose_tags: MaterialCategory[]
  redaction_state: SourceRedactionState
  ai_allowed: boolean
  rights: SourceRight[]
  allowed_channels: string[]
  allowed_locales: string[]
  valid_from: string | null
  valid_until: string | null
  permitted_ranges?: Record<string, any> | Array<Record<string, any>> | null
  allowed_run_id?: string | null
  grantor_account: string
  decision: SourceBindingDecision
  reason: string | null
  created_at: string
}

export interface SourceDuplicateCandidateDTO {
  source_version_id: string
  source_id: string
  version_no: number
  original_name: string
  created_at: string
}

export interface SourceVersionDTO {
  source_version_id: string
  source_id: string
  version_no: number
  parent_source_id: string | null
  parent_version_no: number | null
  digest: string
  bytes: number
  mime: string
  original_name: string
  origin: 'upload' | 'paste' | 'derived' | 'migration'
  uploaded_by: string
  receipt_key: string
  ingest_state: 'staging' | 'ready' | 'quarantined' | 'purged'
  access_epoch: number
  blocked_at: string | null
  created_at: string
  bindings: SourceBindingDTO[]
  duplicate_candidates: SourceDuplicateCandidateDTO[]
}

export interface ProductEntryDTO {
  entry_id: string
  product_id: string
  token_key: string
  kind: 'primary' | 'legacy_alias' | 'channel_entry'
  channel_limit: ChannelComplianceProfile | null
  legacy_batch_map: Record<string, string>
  status: 'reserved' | 'active' | 'retired'
  activated_at: string | null
  retired_at: string | null
  created_at: string
}

export type ProfileItemKind =
  | 'identity' | 'variant' | 'scope' | 'part' | 'pack_line' | 'spare' | 'claim_rule'
  | 'feature' | 'spec' | 'task' | 'step' | 'block' | 'fault' | 'safety' | 'service'
  | 'manual' | 'media' | 'presentation' | 'translation'

export type ReviewDuty = 'tech' | 'warehouse' | 'after_sales' | 'ops' | 'owner_auth'
export type ReviewAction = 'pending' | 'approve' | 'reject' | 'conflict' | 'withdraw'
export type EvidenceSourceRole = 'manufacturer_doc' | 'manufacturer_reply' | 'physical_photo' | 'cs_note' | 'customer_quote'

export interface RevisionRefDTO {
  edge_id?: string
  slot: string
  target_id: string
  target_rev: number | null
  role: 'dependency' | 'navigation'
  position: number
  attrs?: Record<string, any>
  used_fields?: string[]
}

export interface EvidenceLinkDTO {
  evidence_id: string
  item_id: string
  rev: number
  field_code: string
  member_key: string
  binding_id: string | null
  grant_rev: number | null
  locator: Record<string, any> | null
  excerpt: string | null
  statement: string | null
  source_role: EvidenceSourceRole
  originator: string | null
  recorded_by: string
  provided_at: string | null
  stance: 'support' | 'challenge'
  scope_note: string | null
  created_at: string | null
}

export interface ReviewDecisionDTO {
  decision_id: string
  item_id: string
  rev: number
  field_code: string
  member_key: string
  duty: ReviewDuty
  round_no: number
  action: ReviewAction
  basis_key: string
  evidence_set: string[]
  business_person: string
  authority_ref: string | null
  recorded_by: string
  decision_at: string | null
  recorded_at: string | null
  reason: string | null
  supersedes_id: string | null
  carried_from_id: string | null
  group_id: string
}

export interface ProfileItemWorkDTO {
  item_id: string
  item_kind: ProfileItemKind
  owner_item_id: string | null
  stable_key: string
  head_rev: number
  archived_at: string | null
  created_by: string
  created_at: string | null
  revision: {
    rev: number
    prev_rev: number | null
    schema_version: number
    payload: Record<string, any>
    field_state: Record<string, any>
    changed_paths: string[]
    source_locale: string
    origin: string
    reason: string | null
    edited_by: string
    draft_revision: number
    copy_binding_id?: string | null
    copy_grant_rev?: number | null
    created_at: string | null
  }
  refs: RevisionRefDTO[]
  evidence: EvidenceLinkDTO[]
  decisions: ReviewDecisionDTO[]
  approval: {
    status: 'approved' | 'pending' | 'conflict' | 'rejected' | 'withdrawn'
    required_duties: ReviewDuty[]
    approved_count: number
    duties: Array<{
      duty: ReviewDuty
      action: string
      decision_id: string | null
      round_no?: number
      business_person?: string
      decision_at?: string | null
      reason?: string | null
      basis_valid: boolean
    }>
  }
}

export interface ProductWorkResponse {
  product_id: string
  model_code: string
  draft_revision: number
  row_revision: number
  state_event_id: string | null
  items: ProfileItemWorkDTO[]
}

export interface ProductImpactResponse {
  official_status: string
  published_members: Array<{ event_id: string; release_no: number; audience_key: string; item_id: string; rev: number; available: boolean; use_mask: string; origin: string }>
  query: { item_id: string | null; rev: number | null; binding_id: string | null; grant_rev: number | null }
  binding_evidence_hits: Array<{ evidence_id: string; item_id: string; rev: number; field_code: string }>
  affected_draft_items: Array<{
    item_id: string
    item_kind: string
    rev: number
    is_current_draft: boolean
    via_slot: string
    via_role: string
    target_id: string
    target_rev: number | null
    depth: number
  }>
  affected_historical_revisions: Array<{
    item_id: string
    item_kind: string
    rev: number
    via_slot: string
    depth: number
  }>
  affected_approvals_to_recheck: Array<{
    decision_id: string
    item_id: string
    rev: number
    field_code: string
    duty: ReviewDuty
    action: string
    business_person: string
  }>
}

export interface PrivateTaskPreviewResponse {
  preview_mode: string
  publishable: boolean
  product_id: string
  task_id: string
  task_rev: number
  title: string
  goal: string
  approval: ProfileItemWorkDTO['approval']
  safety: Array<{ item_id: string; rev: number | null; title: string; text: string; approval_status: string }>
  parts_and_pack: Array<{ item_id: string; item_kind: string; rev: number | null; payload: Record<string, any>; approval_status: string }>
  steps: Array<{
    position: number
    item_id: string
    rev: number | null
    title: string
    instruction: string
    success_check: string
    approval_status: string
    evidence_count: number
  }>
  failure_exits: Array<{ item_id: string; item_kind: string; rev: number | null; title: string; payload: Record<string, any>; approval_status: string }>
  gaps: string[]
}

export interface ReleaseCheckDTO {
  check_id: string
  audience_key: string
  case_key: string
  executor_kind: 'system_auto' | 'human_trial' | 'sample_sticker'
  actor_id: string
  result: 'pass' | 'fail' | 'blocked'
  observed: Record<string, any>
  checked_at: string | null
}

export interface ReleaseSnapshotDTO {
  snapshot_id: string
  product_id: string
  base_event_id: string | null
  base_release_id: string | null
  built_at_revision: number
  scope_plan: Record<string, any>
  policy_epoch: number
  rules_version: number
  renderer_version: string
  manifest_digest: string
  members_count: number
  created_by: string
  created_at: string | null
  expires_at: string | null
  expired: boolean
  checks: ReleaseCheckDTO[]
}

export interface RequiredTrialDTO {
  audience_key: string
  case_key: string
  path_kind: 'success' | 'handoff' | 'unknown_variant'
  scope_dimension?: 'variant' | 'pack' | 'spec' | string
  task_id: string | null
  task_title: string
  required_step_ids: string[]
  min_visited_steps?: number
  requires_safety_ack?: boolean
  expected_terminal: 'completed' | 'handoff' | 'variant_picker'
  enforce_zero_external_links?: boolean
  latest_result?: 'missing' | 'pass' | 'fail' | 'blocked'
  latest_check_id?: string | null
  latest_checked_at?: string | null
}

export interface TrialSessionResponse {
  session_id: string
  status: string
  expires_at: string | null
  req_case: RequiredTrialDTO
  trial_view: Record<string, any>
  progress: {
    all_steps_seen: boolean
    safety_acknowledged: boolean
    handoff_opened: boolean
    scope_options_seen: boolean
    scope_choices_tested: string[]
    visited_steps: string[]
    terminal_state: string | null
    expected_terminal: string
    can_pass: boolean
  }
  idempotent_replay?: boolean
}

export interface StaleItemDTO {
  item_id: string
  frozen_rev: number
  current_rev: number | null
  reason: string
}

export interface CandidatePreviewResponse {
  preview_mode: string
  side_effects: boolean
  snapshot: ReleaseSnapshotDTO
  trial_token: string
  required_trials: RequiredTrialDTO[]
  stale_items: StaleItemDTO[]
  invalid_items: Record<string, string[]>
  slices: Record<string, {
    audience_key: string
    channel: string
    lang: string
    variant: string
    pack?: string
    spec?: string
    tasks: any[]
    items: Record<string, any>
  }>
  case_views?: Record<string, Record<string, any>>
  public_bundle: Record<string, any>
}

export interface PublicationDTO {
  event_id: string
  product_id: string
  action: 'publish' | 'suspend'
  release_no: number | null
  snapshot_id: string | null
  previous_event_id: string | null
  previous_release_id: string | null
  operator_id: string
  authorized_name: string | null
  authorization_ref: string | null
  statement_version: string | null
  agreed: boolean
  manifest_digest: string | null
  check_ids: string[]
  occurred_at: string | null
  reason: string | null
  request_key: string
}

export interface WorkspaceGuide {
  id: string
  review_digest?: string
  batch_code: string
  published_batch_code?: string
  version_no: number
  published_version_no?: number
  batch_label_i18n: Record<string, string>
  batch_thumb_url: string | null
  is_active: boolean
  content_confirmed_by: string | null
  content_confirmed_at: string | null
  has_unpublished_draft?: boolean
  content: Record<string, any>
}

export interface WorkspaceProduct {
  legacy_template_issue?: string
  live_contact?: Record<string,string>
  contact_version?: string
  id: string
  model_code: string
  read_mode?: 'legacy' | 'v1'
  official_status?: 'v1_published' | 'v1_suspended' | 'v1_corrupted' | 'legacy_published' | 'draft'
  release_no?: number | null
  state_event_id?: string | null
  name_i18n: Record<string, string>
  brand_name_i18n: Record<string, string>
  template_type: string
  currency: string
  unit_return_loss: number
  loss_confirmed_by: string | null
  has_unpublished_commercial_draft?: boolean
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
  inventory?: Array<{
    product_id: string
    availability: 'published' | 'legacy' | 'unavailable'
    event_id: string | null
    release_no: number | null
    slices: Array<{ channel: string; lang: string; variant: string; pack: string; spec: string;
      count: number; requires_online_media: boolean; requires_online_lookup: boolean }>
    batches: Array<{ code: string; version: number; steps: number; faults: number }>
  }>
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
  coverage?: {
    input_chars: number
    read_chars: number
    unread_chars: number
    truncated: boolean
    total_reviews: number
    read_reviews: number
    images_received: number
    images_valid: number
  }
  warnings?: string[]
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
  notice: string
  led_anim_type: '' | 'red_solid' | 'red_fast_blink_3' | 'red_green_alt'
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
  reference_only: true
  source: 'live_llm' | 'rule_fallback'
  items: RecommendedSparePart[]
}

export interface WorkspaceResponse {
  guide_release_enabled?: boolean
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
    hard_net_saved_7d: number | null
    verified_count_7d: number
    total_effective_interceptions: number
    milestone_level: number
    renewal_notice_included: boolean
  }
}

// ---- E5 Extraction Chunks (T09) & Single-Question Coach ----

export interface ExtractionCoverageDTO {
  unit: string
  known_total: boolean
  total: number | null
  covered_units: number
  unread_units: number | null
  coverage_pct: number | null
  merged_ranges: Array<{ start: number; end: number }>
  unread_ranges: Array<{ start: number; end: number }>
}

export interface ExtractionChunkDTO {
  chunk_key: string
  stage: string
  origin_unit: string
  planned_range: { start: number; end: number }
  actual_ranges: Array<{ start: number; end: number }>
  state: 'pending' | 'leased' | 'succeeded' | 'partial' | 'failed' | 'cancelled' | 'revoked'
  attempt: number
  error_code: string | null
  lease_until: string | null
  usage: Record<string, number>
  attempt_log: Array<Record<string, any>>
  updated_at: string | null
}

export interface ExtractionCandidateDTO {
  candidate_id: string
  pending_reason?: string
  item_kind: ProfileItemKind
  field_code: string
  proposed_value: Record<string, any>
  unit: string | null
  quantity_role: string | null
  scope_hint: string | null
  source_role: string
  stance: string
  locator: Record<string, any> | null
  excerpt: string | null
  chunk_key: string
  binding_id: string
  grant_rev: number
  requires_human_decision: boolean
  adoptable: boolean
  payload_template?: Record<string, any>
}

export interface ExtractionConflictDTO {
  conflict_id: string
  kind: string
  field_code: string
  scope_hint: string
  label: string
  candidate_ids: string[]
  values: Array<{
    candidate_id: string
    value: string
    excerpt: string
    locator: Record<string, any> | null
  }>
}

export interface ExtractionRejectionDTO {
  rejection_id: string
  reason_code: string
  message: string
  excerpt: string | null
  locator: Record<string, any> | null
}

export interface CoachNextQuestionDTO {
  question_key: string
  priority: string
  prompt: string
  excerpt: string | null
  locator: Record<string, any> | null
  conflict_values?: ExtractionConflictDTO['values']
  remaining_count?: number
  options: Array<{ key: string; label: string; consequence: string }>
}

export interface ExtractionRunSummaryDTO {
  run_id: string
  product_id: string | null
  binding_id: string
  grant_rev: number
  mode: 'offline_rule' | 'mock_llm' | 'live_llm'
  simulated: boolean
  state: string
  revoked_restricted: boolean
  coverage: ExtractionCoverageDTO
  candidates_count: number
  conflicts_count: number
  rejections_count: number
  created_at: string | null
  source_name: string
}

export interface ExtractionRunDetailDTO {
  run_id: string
  product_id: string | null
  binding_id: string
  grant_rev: number
  mode: 'offline_rule' | 'mock_llm' | 'live_llm'
  provider: string
  requested_model: string | null
  resolved_model: string | null
  simulated: boolean
  state: string
  revoked_restricted: boolean
  already_sent_ranges: Array<{ start: number; end: number }>
  coverage: ExtractionCoverageDTO
  usage: { input_tokens: number; output_tokens: number; requests: number; cost_fen: number | null; cost_status: "estimated" | "unknown" | "not_billed" }
  chunks: ExtractionChunkDTO[]
  candidates: ExtractionCandidateDTO[]
  conflicts: ExtractionConflictDTO[]
  rejections: ExtractionRejectionDTO[]
  coach?: { model_code: string | null; product_id: string | null; model_uncertain: boolean; scope_pending: boolean } | null
  next_question: CoachNextQuestionDTO | null
  base_heads: Record<string, number>
  created_by: string
  created_at: string | null
  expires_at: string | null
}
