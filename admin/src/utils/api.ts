import { useAuthStore } from '../stores/useAuthStore'
import type {
  AiGenerateFaultResponse,
  AiManualParseResponse,
  AiPolishContentResponse,
  AiRecommendPartsResponse,
  BackupMetadata,
  ChannelComplianceProfile,
  ClaimOutcome,
  ClaimsFilterStatus,
  DashboardRange,
  LoginResponse,
  MerchantClaimDTO,
  MerchantClaimsSummaryResponse,
  MerchantDashboardResponse,
  MerchantInfoDTO,
  MerchantModelOption,
  MerchantTeamUserDTO,
  WebhookTestResult,
  WeeklyReportPushResponse,
  WorkspaceResponse,
} from '../types'

export class ApiError extends Error {
  status: number
  data?: Record<string, any>

  constructor(message: string, status: number, data?: Record<string, any>) {
    super(message)
    this.status = status
    this.data = data
  }
}

function extractErrorDetail(err: any, fallback: string): string {
  const detail = err?.detail
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }
  if (Array.isArray(detail) && detail.length > 0) {
    const msgs = detail
      .map((item) => {
        if (typeof item === 'string') return item
        if (item && typeof item === 'object' && typeof item.msg === 'string') {
          const field = Array.isArray(item.loc) ? String(item.loc[item.loc.length - 1] || '') : ''
          return field ? `${field}: ${item.msg}` : item.msg
        }
        return ''
      })
      .filter(Boolean)
    if (msgs.length) return msgs.join('；')
  }
  return fallback
}

async function handleUnauthorized(res: Response): Promise<never> {
  const auth = useAuthStore()
  const err = await res.json().catch(() => ({}))
  const reason = extractErrorDetail(err, '登录已过期或账号状态已变更，请重新登录')
  auth.clearAuth()
  if (window.location.pathname !== '/login') {
    window.location.assign(`/login?reason=${encodeURIComponent(reason)}`)
  }
  throw new ApiError(reason, 401, err)
}

async function authFetch<T>(url: string, init: RequestInit = {}): Promise<T> {
  const auth = useAuthStore()
  const headers: Record<string, string> = {
    ...((init.headers as Record<string, string>) || {}),
  }
  if (auth.token) {
    headers.Authorization = `Bearer ${auth.token}`
  }
  const res = await fetch(url, { ...init, headers })
  if (res.status === 401) {
    return handleUnauthorized(res)
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }))
    throw new ApiError(extractErrorDetail(err, `HTTP ${res.status}`), res.status, err)
  }
  return res.json()
}

export async function apiLogin(username: string, password: string): Promise<LoginResponse> {
  const res = await fetch('/api/merchant/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: username.trim(), password }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: '账号或密码错误' }))
    throw new ApiError(extractErrorDetail(err, '账号或密码错误'), res.status, err)
  }
  return res.json()
}

export interface ListClaimsParams {
  limit?: number
  offset?: number
  status?: ClaimsFilterStatus
  model_id?: string
  q?: string
}

export function apiListClaims(params: ListClaimsParams = {}): Promise<MerchantClaimDTO[]> {
  const qs = new URLSearchParams()
  qs.set('limit', String(params.limit ?? 20))
  if (params.offset && params.offset > 0) {
    qs.set('offset', String(params.offset))
  }
  if (params.status && params.status !== 'ALL') {
    qs.set('status', params.status)
  }
  if (params.model_id?.trim()) {
    qs.set('model_id', params.model_id.trim())
  }
  if (params.q?.trim()) {
    qs.set('q', params.q.trim())
  }
  return authFetch(`/api/merchant/claims?${qs.toString()}`)
}

export function apiListRecentClaims(
  limit = 10,
  status?: ClaimsFilterStatus,
): Promise<MerchantClaimDTO[]> {
  return apiListClaims({ limit, status })
}

export function apiGetClaimsSummary(params: {
  model_id?: string
  range?: '7d' | '30d' | 'month' | 'all'
  q?: string
} = {}): Promise<MerchantClaimsSummaryResponse> {
  const qs = new URLSearchParams()
  if (params.model_id?.trim()) {
    qs.set('model_id', params.model_id.trim())
  }
  if (params.range) {
    qs.set('range', params.range)
  }
  if (params.q?.trim()) {
    qs.set('q', params.q.trim())
  }
  const suffix = qs.toString() ? `?${qs.toString()}` : ''
  return authFetch(`/api/merchant/claims/summary${suffix}`)
}

export function apiLookupClaim(code: string): Promise<MerchantClaimDTO> {
  const normalized = code.trim().toUpperCase()
  return authFetch(`/api/merchant/claims/lookup?code=${encodeURIComponent(normalized)}`)
}

export function apiVerifyClaim(code: string, remark?: string): Promise<MerchantClaimDTO> {
  const normalized = code.trim().toUpperCase()
  return authFetch(`/api/merchant/claims/${encodeURIComponent(normalized)}/verify`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ remark: remark?.trim() || null }),
  })
}

export function apiPatchClaimOutcome(
  code: string,
  payload: { outcome: ClaimOutcome; remark?: string | null },
): Promise<MerchantClaimDTO> {
  const normalized = code.trim().toUpperCase()
  return authFetch(`/api/merchant/claims/${encodeURIComponent(normalized)}/outcome`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      outcome: payload.outcome,
      remark: payload.remark?.trim() || null,
    }),
  })
}

export function apiUpdateClaimRemark(code: string, remark: string): Promise<MerchantClaimDTO> {
  const normalized = code.trim().toUpperCase()
  return authFetch(`/api/merchant/claims/${encodeURIComponent(normalized)}/remark`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ remark: remark.trim() || null }),
  })
}

export async function apiListMerchantModels(merchantId?: string): Promise<MerchantModelOption[]> {
  const res = await fetch('/api/h5/models')
  if (!res.ok) return []
  const data = (await res.json().catch(() => null)) as {
    items?: Array<{
      id: string
      merchant_id?: string
      code: string
      name_i18n?: Record<string, string>
    }>
  } | null
  const items = Array.isArray(data?.items) ? data.items : []
  return items
    .filter((item) => !merchantId || item.merchant_id === merchantId)
    .map((item) => ({
      id: item.id,
      code: item.code,
      name: item.name_i18n?.zh || item.name_i18n?.en || item.code,
    }))
}

export function apiGetDashboard(params: {
  range?: DashboardRange
  model_id?: string
} = {}): Promise<MerchantDashboardResponse> {
  const qs = new URLSearchParams()
  if (params.range) {
    qs.set('range', params.range)
  }
  if (params.model_id?.trim()) {
    qs.set('model_id', params.model_id.trim())
  }
  const suffix = qs.toString() ? `?${qs.toString()}` : ''
  return authFetch(`/api/merchant/dashboard${suffix}`)
}

export function apiUpdateSettings(payload: {
  unit_save_cost: number
  currency?: string
  cross_border_mode?: boolean
}): Promise<MerchantInfoDTO> {
  return authFetch('/api/merchant/settings', {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export interface ExportClaimsParams {
  status?: 'PENDING' | 'VERIFIED' | 'STILL_RETURNED'
  model_id?: string
  range?: '7d' | '30d' | 'month' | 'all'
}

export async function apiExportClaimsCsv(
  params?: 'PENDING' | 'VERIFIED' | 'STILL_RETURNED' | ExportClaimsParams,
): Promise<void> {
  const auth = useAuthStore()
  const qs = new URLSearchParams()
  if (typeof params === 'string') {
    qs.set('status', params)
  } else if (params) {
    if (params.status) qs.set('status', params.status)
    if (params.model_id) qs.set('model_id', params.model_id)
    if (params.range) qs.set('range', params.range)
  }
  const suffix = qs.toString() ? `?${qs.toString()}` : ''
  const res = await fetch(`/api/merchant/claims/export${suffix}`, {
    headers: auth.token ? { Authorization: `Bearer ${auth.token}` } : {},
  })
  if (res.status === 401) {
    return handleUnauthorized(res)
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: '导出失败' }))
    throw new ApiError(extractErrorDetail(err, '导出失败'), res.status, err)
  }
  const blob = await res.blob()
  const disposition = res.headers.get('Content-Disposition') || ''
  const match = disposition.match(/filename="?([^"]+)"?/i)
  const filename = match?.[1] || `claims-export-${new Date().toISOString().slice(0, 10)}.csv`

  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

// ---- Restored v1 Authoring, Sticker, Webhook & Offline Backup APIs ----

export function apiGetWorkspace(): Promise<WorkspaceResponse> {
  return authFetch('/api/v1/merchant/workspace')
}

export function apiCreateProduct(payload: {
  model_code: string
  name_i18n: Record<string, string>
  brand_name_i18n: Record<string, string>
  template_type: 'mech_v1' | 'water_v1'
  currency: 'CNY' | 'USD'
  unit_return_loss: number
  short_code: string
  channel_compliance_profile: ChannelComplianceProfile
}): Promise<{ product_id: string; guide_id: string; short_code: string }> {
  return authFetch('/api/v1/merchant/products', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiUpdateProduct(
  productId: string,
  payload: {
    unit_return_loss: number
    loss_confirmed_by: string | null
    spares: any[]
    emergency_contact?: Record<string, string>
    service_commitments?: Array<{ title: Record<string, string>; desc: Record<string, string> }>
    safety_notice_preset?: 'water' | 'mech' | 'general' | 'custom'
    safety_notice_custom?: Record<string, string>
  },
): Promise<any> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiDeleteProduct(productId: string): Promise<{ deleted: boolean; product_id: string }> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}`, {
    method: 'DELETE',
  })
}

export function apiSaveGuide(
  guideId: string | null,
  payload: {
    product_id: string
    batch_code: string
    batch_label_i18n: Record<string, string>
    batch_thumb_url?: string | null
    content: Record<string, any>
  },
): Promise<{ guide_id: string; version_no: number; requires_authorization: boolean }> {
  const url = guideId ? `/api/v1/merchant/guides/${encodeURIComponent(guideId)}` : '/api/v1/merchant/guides'
  return authFetch(url, {
    method: guideId ? 'PUT' : 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiAuthorizeGuide(
  guideId: string,
  confirmedBy: string,
): Promise<{ guide_id: string; content_confirmed_by: string; content_confirmed_at: string }> {
  return authFetch(`/api/v1/merchant/guides/${encodeURIComponent(guideId)}/authorize`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confirmed_by: confirmedBy }),
  })
}

export function apiToggleGuideBatchStatus(
  guideId: string,
  isActive: boolean,
): Promise<{ guide_id: string; product_id: string; is_active: boolean }> {
  return authFetch(`/api/v1/merchant/guides/${encodeURIComponent(guideId)}/status`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ is_active: isActive }),
  })
}

export function apiDeleteGuideBatch(
  guideId: string,
): Promise<{ deleted: boolean; guide_id: string; product_id: string; remaining_batches: number }> {
  return authFetch(`/api/v1/merchant/guides/${encodeURIComponent(guideId)}`, {
    method: 'DELETE',
  })
}

export function apiUpdateChannelConfig(
  channelId: string,
  payload: {
    channel_compliance_profile: ChannelComplianceProfile
    sticker_config_json: Record<string, any>
  },
): Promise<any> {
  return authFetch(`/api/v1/merchant/channels/${encodeURIComponent(channelId)}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export async function apiUploadMedia(file: File): Promise<{ url: string }> {
  const auth = useAuthStore()
  const form = new FormData()
  form.append('file', file)
  const res = await fetch('/api/v1/merchant/media/upload', {
    method: 'POST',
    headers: auth.token ? { Authorization: `Bearer ${auth.token}` } : {},
    body: form,
  })
  if (res.status === 401) {
    return handleUnauthorized(res)
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: '上传失败' }))
    throw new ApiError(extractErrorDetail(err, '上传失败'), res.status, err)
  }
  return res.json()
}

export async function apiUploadVideo(
  file: File,
): Promise<{ url: string; size_bytes: number; transcoded: boolean; note?: string }> {
  const auth = useAuthStore()
  const form = new FormData()
  form.append('file', file)
  const res = await fetch('/api/v1/merchant/media/video', {
    method: 'POST',
    headers: auth.token ? { Authorization: `Bearer ${auth.token}` } : {},
    body: form,
  })
  if (res.status === 401) {
    return handleUnauthorized(res)
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: '视频上传失败' }))
    throw new ApiError(extractErrorDetail(err, '视频上传失败'), res.status, err)
  }
  return res.json()
}

export function apiUpdateMerchantSettings(payload: {
  notify_webhook_url: string | null
  contact_wechat: string | null
  webhook_platform?: 'wecom' | 'feishu'
  webhook_triggers?: {
    claim_created: boolean
    high_risk_fault: boolean
  }
}): Promise<any> {
  return authFetch('/api/v1/merchant/settings', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiTestMerchantWebhook(): Promise<WebhookTestResult> {
  return authFetch('/api/v1/merchant/webhook/test', { method: 'POST' })
}

export function apiUpdateMerchantCompliance(payload: {
  mode: ChannelComplianceProfile
  hide_external_links: boolean
  force_multilang: boolean
  show_no_return_notice: boolean
}): Promise<any> {
  return authFetch('/api/v1/merchant/compliance', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiGetBackupStatus(): Promise<{ models_count: number; last_backup: BackupMetadata | null }> {
  return authFetch('/api/v1/merchant/backup/status')
}

export function apiAiParseManual(payload: {
  product_id?: string
  model_code: string
  product_name?: string
  template_type: 'water_v1' | 'mech_v1'
  region_profile: 'cn' | 'global'
  manual_text: string
  bad_reviews_text: string
  reviews?: string[]
  images?: string[]
}): Promise<AiManualParseResponse> {
  return authFetch('/api/v1/merchant/ai/parse-manual', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiAiPolishContent(payload: {
  product_id?: string
  mode: 'simplify' | 'translate_en'
  target_type: 'step' | 'fault' | 'service_guarantees'
  template_type: 'water_v1' | 'mech_v1'
  payload: Record<string, any>
}): Promise<AiPolishContentResponse> {
  return authFetch('/api/v1/merchant/ai/polish-content', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiAiGenerateFault(payload: {
  product_id?: string
  symptom: string
  template_type: 'water_v1' | 'mech_v1'
  existing_steps: any[]
  existing_parts: any[]
}): Promise<AiGenerateFaultResponse> {
  return authFetch('/api/v1/merchant/ai/generate-fault', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiAiRecommendParts(payload: {
  product_id?: string
  model_name: string
  template_type: 'water_v1' | 'mech_v1'
  existing_part_names: string[]
}): Promise<AiRecommendPartsResponse> {
  return authFetch('/api/v1/merchant/ai/recommend-parts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export async function apiDownloadOfflineBackup(): Promise<void> {
  const auth = useAuthStore()
  const res = await fetch('/api/v1/merchant/backup/offline.zip', {
    headers: auth.token ? { Authorization: `Bearer ${auth.token}` } : {},
  })
  if (res.status === 401) {
    return handleUnauthorized(res)
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: '导出失败' }))
    throw new ApiError(extractErrorDetail(err, '导出失败'), res.status, err)
  }
  const blob = await res.blob()
  const disposition = res.headers.get('Content-Disposition') || ''
  const match = disposition.match(/filename="?([^"]+)"?/i)
  const filename = match?.[1] || 'akkk-offline-backup.zip'
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

// ---- Team Management, Self Password & Weekly Boss Report ----

export function apiListMerchantUsers(): Promise<{ items: MerchantTeamUserDTO[] }> {
  return authFetch('/api/v1/merchant/users')
}

export function apiCreateMerchantUser(payload: {
  username: string
  password: string
}): Promise<MerchantTeamUserDTO> {
  return authFetch('/api/v1/merchant/users', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiUpdateMerchantUser(
  userId: string,
  payload: { is_active?: boolean; new_password?: string },
): Promise<MerchantTeamUserDTO> {
  return authFetch(`/api/v1/merchant/users/${encodeURIComponent(userId)}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiChangeMyPassword(payload: {
  old_password: string
  new_password: string
}): Promise<{ ok: boolean; username: string; access_token?: string }> {
  return authFetch('/api/merchant/me/password', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiPushWeeklyReport(): Promise<WeeklyReportPushResponse> {
  return authFetch('/api/v1/merchant/report/push-weekly', {
    method: 'POST',
  })
}
