import { useAuthStore } from '../stores/useAuthStore'
import type {
  ChannelComplianceProfile,
  DashboardResponse,
  LoginResponse,
  VoucherDetailDTO,
  VoucherOutcome,
  WorkspaceResponse,
} from '../types'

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
    auth.clearAuth()
    throw new Error('登录已过期，请重新登录')
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export async function apiLogin(account: string, password: string): Promise<LoginResponse> {
  const res = await fetch('/api/v1/merchant/login', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ account, password }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: '账号或密码错误' }))
    throw new Error(err.detail || '账号或密码错误')
  }
  return res.json()
}

export function apiGetDashboard(): Promise<DashboardResponse> {
  return authFetch('/api/v1/merchant/dashboard')
}

export function apiGetWorkspace(): Promise<WorkspaceResponse> {
  return authFetch('/api/v1/merchant/workspace')
}

export function apiLookupVouchers(q = '', outcome = 'ALL'): Promise<VoucherDetailDTO[]> {
  const params = new URLSearchParams()
  if (q.trim()) params.set('q', q.trim())
  if (outcome && outcome !== 'ALL') params.set('outcome', outcome)
  return authFetch(`/api/v1/merchant/vouchers?${params.toString()}`)
}

export function apiConfirmVoucher(
  voucherIdOrNo: string,
  payload: { outcome: VoucherOutcome; confirmed_by: string; merchant_order_memo?: string },
): Promise<{ voucher: VoucherDetailDTO; reply_script_zh: string; reply_script_en: string }> {
  return authFetch(`/api/v1/merchant/vouchers/${encodeURIComponent(voucherIdOrNo)}/confirm`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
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
  },
): Promise<any> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}`, {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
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

export function apiAuthorizeGuide(guideId: string, confirmedBy: string): Promise<any> {
  return authFetch(`/api/v1/merchant/guides/${encodeURIComponent(guideId)}/authorize`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confirmed_by: confirmedBy }),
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
    headers: { Authorization: `Bearer ${auth.token}` },
    body: form,
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: '上传失败' }))
    throw new Error(err.detail || '上传失败')
  }
  return res.json()
}

export async function apiDownloadOfflineBackup(): Promise<void> {
  const auth = useAuthStore()
  const res = await fetch('/api/v1/merchant/backup/offline.zip', {
    headers: { Authorization: `Bearer ${auth.token}` },
  })
  if (!res.ok) throw new Error('下载备份包失败')
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `akkk-offline-backup-${Date.now()}.zip`
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export function apiUpdateMerchantSettings(payload: {
  notify_webhook_url: string | null
  contact_wechat: string | null
}): Promise<{ notify_webhook_url: string | null; contact_wechat: string | null }> {
  return authFetch('/api/v1/merchant/settings', {
    method: 'PUT',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiTestMerchantWebhook(): Promise<{ delivered: boolean; detail: string }> {
  return authFetch('/api/v1/merchant/webhook/test', {
    method: 'POST',
  })
}
