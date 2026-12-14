export type VoucherOutcome = 'UNVERIFIED' | 'INTERCEPTED_RETURN' | 'SELF_FIXED_NO_PART' | 'STILL_RETURNED'
export type ChannelComplianceProfile = 'AMAZON_PURE_SUPPORT' | 'STANDARD_DIRECT'

export interface LoginResponse {
  access_token: string
  tenant_id: string
  tenant_name: string
  region_profile: string
  plan_tier: string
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

export interface DashboardResponse {
  tenant_name: string
  plan_tier: string
  currency: string
  unit_return_loss_benchmark: number
  loss_confirmed_by: string | null
  used_ai_count: number
  monthly_ai_quota: number
  ai_cost_fen_total: number
  confirmed_intercept_orders: number
  confirmed_net_saved: number
  confirmed_taught_orders: number
  pending_orders: number
  uv_scanned: number
  uv_entered_guide: number
  uv_self_taught_done: number
  zero_token_chip_hits: number
  consumable_reorder_clicks: number
  milestone_ready_for_renewal: boolean
  live_ai_configured: boolean
  cs_leaderboard: { staff: string; confirmed_count: number; net_saved: number }[]
  top_bottlenecks: {
    guide_id: string
    step_id: string
    step_label: string
    views: number
    friction_hits: number
    inspect_fails: number
  }[]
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
  spares_json: any[]
  emergency_contact: Record<string, string>
  channels: WorkspaceChannel[]
  guides: WorkspaceGuide[]
}

export interface WorkspaceResponse {
  tenant: {
    id: string
    name: string
    login_account: string
    contact_wechat: string | null
    region_profile: string
    plan_tier: string
    sku_limit: number
    notify_webhook_url: string | null
  }
  products: WorkspaceProduct[]
}
