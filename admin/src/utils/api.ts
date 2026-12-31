import { useAuthStore } from '../stores/useAuthStore'
import type {
  AiGenerateFaultResponse,
  AiManualParseResponse,
  AiPolishContentResponse,
  AiRecommendPartsResponse,
  BackupMetadata,
  CandidatePreviewResponse,
  ChannelComplianceProfile,
  ClaimOutcome,
  ClaimsFilterStatus,
  DashboardRange,
  ExtractionRunDetailDTO,
  ExtractionRunSummaryDTO,
  GuideMaterial,
  LoginResponse,
  MaterialCategory,
  MerchantClaimDTO,
  MerchantClaimsSummaryResponse,
  MerchantDashboardResponse,
  MerchantInfoDTO,
  MerchantModelOption,
  MerchantTeamUserDTO,
  PrivateTaskPreviewResponse,
  ProductEntryDTO,
  ProductImpactResponse,
  ProductWorkResponse,
  ProfileItemKind,
  PublicationDTO,
  ReleaseSnapshotDTO,
  ReviewAction,
  ReviewDuty,
  SourceBindingDTO,
  SourceBindingDecision,
  SourceRedactionState,
  SourceRight,
  SourceVersionDTO,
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

function normalizeUnauthorizedReason(message: string): string {
  const englishAuthErrors = new Set([
    'Merchant token expired or invalid',
    'Missing merchant access token',
    'Merchant user no longer valid',
    'Merchant tenant not found',
  ])
  return englishAuthErrors.has(message.trim()) ? '登录凭证已过期或无效，请重新登录' : message
}

async function handleUnauthorized(res: Response, token: string): Promise<never> {
  const auth = useAuthStore()
  const err = await res.json().catch(() => ({}))
  if(auth.token!==token)throw new ApiError('当前账号已切换，请重新读取。',409)
  const reason = normalizeUnauthorizedReason(extractErrorDetail(err, '登录已过期或账号状态已变更，请重新登录'))
  auth.clearAuth()
  if (window.location.pathname !== '/login') {
    const redirect = window.location.pathname + window.location.search
    window.location.assign(`/login?reason=${encodeURIComponent(reason)}&redirect=${encodeURIComponent(redirect)}`)
  }
  throw new ApiError(reason, 401, err)
}

async function authResponse(url: string, init: RequestInit = {}): Promise<Response> {
  const auth = useAuthStore()
  const token=auth.token
  const headers: Record<string, string> = {
    ...((init.headers as Record<string, string>) || {}),
  }
  if (auth.token) {
    headers.Authorization = `Bearer ${auth.token}`
  }
  const res = await fetch(url, { ...init, headers })
  if(auth.token!==token)throw new ApiError('当前账号已切换，请重新读取。',409)
  if (res.status === 401) {
    return handleUnauthorized(res,token)
  }
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: `HTTP ${res.status}` }))
    throw new ApiError(extractErrorDetail(err, `HTTP ${res.status}`), res.status, err)
  }
  return res
}

export async function apiLoadClaimPhoto(url: string, signal: AbortSignal): Promise<Blob> {
  if (!/^\/uploads\/[\w-]+\.(?:webp|png|jpe?g)$/i.test(url)) {
    throw new Error('本单没有可用的实拍照片')
  }
  const response = await authResponse(url, { signal, cache: 'no-store', redirect: 'error' })
  return response.blob()
}

export async function apiLoadEditorMedia(url: string, signal: AbortSignal): Promise<Blob> {
  if (!/^\/cdn\/merchant\/[\w-]+\/[\w-]+\.(?:webp|mp4|png|jpe?g)$/i.test(url)) {
    throw new Error('无效的本店展示副本地址')
  }
  const response = await authResponse(url, { signal, cache: 'no-store', redirect: 'error' })
  return response.blob()
}

export async function apiLoadTrialImage(url: string, signal: AbortSignal): Promise<Blob> {
  if (!/^\/api\/v1\/merchant\/products\/[^/]+\/candidates\/[^/]+\/media\/[^/?]+(?:\?|$)/.test(url)) {
    throw new Error('无效的私有试走图片地址')
  }
  const response = await authResponse(url, { signal, cache: 'no-store', redirect: 'error' })
  return response.blob()
}

export async function authFetch<T>(url: string, init: RequestInit = {}): Promise<T> {
  const auth=useAuthStore(),token=auth.token
  const response = await authResponse(url, init)
  const data=await response.json()
  if(auth.token!==token)throw new ApiError('当前账号已切换，请重新读取。',409)
  return data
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
  range?: DashboardRange
  period_basis?: 'verified' | 'outcome'
  limit?: number
  offset?: number
  status?: ClaimsFilterStatus
  model_id?: string
  q?: string
}

export function apiListClaims(params: ListClaimsParams = {}): Promise<MerchantClaimDTO[]> {
  const qs = new URLSearchParams()
  qs.set('limit', String(params.limit ?? 20))
  if (params.range) qs.set('range', params.range)
  if (params.period_basis) qs.set('period_basis', params.period_basis)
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
  payload: { outcome: ClaimOutcome; remark?: string | null; expected_revision: number; evidence?: Record<string,string|number>; currency?: string },
): Promise<MerchantClaimDTO> {
  const normalized = code.trim().toUpperCase()
  return authFetch(`/api/merchant/claims/${encodeURIComponent(normalized)}/outcome`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      ...payload,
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

export function apiListMerchantModels(): Promise<MerchantModelOption[]> {
  return authFetch('/api/merchant/claims/models')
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
  q?: string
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
    if (params.q?.trim()) qs.set('q', params.q.trim())
    if (params.status) qs.set('status', params.status)
    if (params.model_id) qs.set('model_id', params.model_id)
    if (params.range) qs.set('range', params.range)
  }
  const suffix = qs.toString() ? `?${qs.toString()}` : ''
  const token=auth.token
  const res = await authResponse(`/api/merchant/claims/export${suffix}`)
  const blob = await res.blob()
  if(token!==auth.token)throw new ApiError('账号已切换，已停止导出。',409)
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
    commercials?: Parameters<typeof apiUpdateProduct>[1]
    expected_review?: string
  },
): Promise<{ guide_id: string; version_no: number; requires_authorization: boolean; review_digest: string }> {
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
  review: { product_id: string; expected_review: string; agreed: boolean },
): Promise<{ guide_id: string; content_confirmed_by: string; content_confirmed_at: string }> {
  return authFetch(`/api/v1/merchant/guides/${encodeURIComponent(guideId)}/authorize`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confirmed_by: confirmedBy, ...review }),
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

interface StickerDesign {
  entry_code: string
  publication_id: string
  size: '50x30' | '60x40'
  lang: 'zh' | 'en' | 'de'
  tagline: string
}

export function apiSampleStatus(productId: string, design: StickerDesign & { batch_code:string, batch_codes?:string[] }) {
  return authFetch<{
    printable: boolean
    pending_batches: string[]
    status: 'missing' | 'waiting' | 'expired' | 'fail' | 'pass'
    review: '' | 'flagged' | 'ready' | 'closed'
    reason: string
    size: string | null
    lang: string | null
    same_design: boolean
  }>(
    `/api/v1/merchant/products/${encodeURIComponent(productId)}/stickers/status`,
    { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(design) },
  )
}

export function apiRecordStickerSample(productId: string, design: StickerDesign & {
  batch_code: string; request_key: string; result: 'pass' | 'fail' | 'start'; receipt?: string
}) {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/stickers/sample-check`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(design),
  })
}

export async function apiDownloadStickerBatch(productId: string, design: StickerDesign & { batch_codes: string[] }) {
  const response = await authResponse(`/api/v1/merchant/products/${encodeURIComponent(productId)}/stickers/bulk`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(design),
  })
  return response.blob()
}

export function guideMaterialsApi(productId: string, guideId: string) {
  const root = `/api/v1/merchant/products/${encodeURIComponent(productId)}/guides/${encodeURIComponent(guideId)}/materials`
  const url = (item: GuideMaterial) => `${root}/${item.category}/${item.id}`
  const asMaterial = (source: SourceVersionDTO, category: MaterialCategory): GuideMaterial => ({
    id: source.source_version_id,
    source_version_id: source.source_version_id,
    category,
    name: source.original_name,
    media_type: source.mime,
    size: source.bytes,
    created_at: source.created_at,
  })
  return {
    async list() {
      const [{ items }, legacy] = await Promise.all([
        apiListSources({ product_id: productId }),
        authFetch<GuideMaterial[]>(root, { cache: 'no-store' }),
      ])
      const imported = new Set(items.map(source => source.receipt_key))
      return [
        ...items.flatMap(source => {
          const tags = new Set(source.bindings.filter(binding => (
            binding.product_id === productId && binding.decision !== 'revoke'
          )).flatMap(binding => binding.purpose_tags))
          return Array.from(tags, tag => asMaterial(source, tag))
        }),
        ...legacy.filter(item => !imported.has(`legacy:${guideId}:${item.category}:${item.id}`)),
      ]
    },
    async upload(category: MaterialCategory, file: File, receiptKey: string, signal: AbortSignal) {
      const result = await apiUploadSource({
        product_id: productId, purpose_tags: [category], receipt_key: receiptKey, file, signal,
      })
      return { item: asMaterial(result.receipt, category), duplicate: result.idempotent_replay }
    },
    async paste(category: MaterialCategory, name: string, text: string, receiptKey: string, signal?: AbortSignal) {
      const result = await apiUploadSource({
        product_id: productId, purpose_tags: [category], receipt_key: receiptKey, pasted_name: name, pasted_text: text, signal,
      })
      return { item: asMaterial(result.receipt, category), duplicate: result.idempotent_replay }
    },
    importLegacy: (item: GuideMaterial) => authFetch(`${url(item)}/import`, { method: 'POST' }),
    async download(item: GuideMaterial) {
      if (item.source_version_id) return apiDownloadSource(item.source_version_id)
      const response = await authResponse(url(item), { cache: 'no-store' })
      return response.blob()
    },
    remove: (item: GuideMaterial) => authFetch(url(item), { method: 'DELETE' }),
  }
}

// ---- E1 Private Source Inbox (T07/T08) & Permanent Entries (T06) ----

export function apiListSources(params: {
  product_id?: string
  unfiled?: boolean
  purpose_tag?: MaterialCategory
  limit?: number
  before?: string
  include_unfiled?: boolean
  version_ids?: string[]
} = {}): Promise<{ items: SourceVersionDTO[], next?: string|null }> {
  const qs = new URLSearchParams()
  if (params.product_id?.trim()) qs.set('product_id', params.product_id.trim())
  if (params.unfiled) qs.set('unfiled', '1')
  if (params.limit) qs.set('limit', String(params.limit))
  if (params.before) qs.set('before', params.before)
  if (params.include_unfiled) qs.set('include_unfiled', 'true')
  params.version_ids?.forEach(id=>qs.append('version_id', id))
  if (params.purpose_tag) qs.set('purpose_tag', params.purpose_tag)
  const suffix = qs.toString() ? `?${qs.toString()}` : ''
  return authFetch(`/api/v1/merchant/sources${suffix}`, { cache: 'no-store' })
}

type SourceReceipt = {receipt:SourceVersionDTO, idempotent_replay:boolean}

// 同源上传共用进度和切店拦截。只有私有原件具备按回执取回的语义。
function uploadWithProgress<T>(
  path: '/sources' | '/media/video' | '/media/upload', body: FormData,
  progress: (percent:number) => void, signal?: AbortSignal,
): Promise<T> {
  const source = path === '/sources'
  const auth=useAuthStore(), token=auth.token
  return new Promise((resolve,reject)=>{
    const request=new XMLHttpRequest()
    const cancel=()=>request.abort()
    const interrupted=()=>reject(new Error(source ? '传输中断，未确认是否已收。可按原回执重试。' : '未收到媒体回执，原稿未改动。请重新选择文件。'))
    request.open('POST','/api/v1/merchant'+path)
    if(token)request.setRequestHeader('Authorization','Bearer '+token)
    request.timeout=180000
    request.upload.onprogress=event=>{
      if(event.lengthComputable&&event.total)progress(Math.min(99,Math.round(100*event.loaded/event.total)))
    }
    request.onload=()=>{
      if(auth.token!==token)return reject(new ApiError('当前账号已切换，请重新读取。',409))
      if(request.status===401){
        handleUnauthorized(new Response(request.responseText,{status:401}),token).catch(reject)
        return
      }
      let result
      try{result=JSON.parse(request.responseText)}catch{result=undefined}
      if(request.status<200||request.status>=300){
        const message=request.status===413?'文件超过本次可收大小，请拆分或压缩。':'收件没有完成，请核对后重试。'
        reject(new ApiError(extractErrorDetail(result,message),request.status,result))
      }else if(source ? !result?.receipt?.source_version_id : !result?.url?.startsWith('/cdn/merchant/'))interrupted()
      else{progress(100);resolve(result)}
    }
    request.onerror=request.ontimeout=interrupted
    request.onabort=()=>reject(new Error(source ? '已取消传输。若服务器已收，可按原回执重试。' : '已取消上传，原稿未改动。'))
    request.onloadend=()=>signal?.removeEventListener('abort',cancel)
    if(signal?.aborted)return interrupted()
    signal?.addEventListener('abort',cancel,{once:true})
    request.send(body)
  })
}

export function apiUploadSource(payload: {
  receipt_key: string
  file?: File
  pasted_text?: string
  pasted_name?: string
  product_id?: string
  source_id?: string
  expected_version_no?: number
  purpose_tags?: MaterialCategory[]
  redaction_state?: SourceRedactionState
  signal?: AbortSignal
  onProgress?: (percent:number)=>void
}): Promise<SourceReceipt> {
  const body = new FormData()
  body.append('receipt_key', payload.receipt_key)
  if (payload.file) body.append('file', payload.file)
  if (payload.pasted_text !== undefined) body.append('pasted_text', payload.pasted_text)
  if (payload.pasted_name) body.append('pasted_name', payload.pasted_name)
  if (payload.product_id) body.append('product_id', payload.product_id)
  if (payload.source_id) body.append('source_id', payload.source_id)
  if (payload.expected_version_no !== undefined) body.append('expected_version_no', String(payload.expected_version_no))
  if (payload.purpose_tags?.length) body.append('purpose_tags', payload.purpose_tags.join(','))
  if (payload.redaction_state) body.append('redaction_state', payload.redaction_state)
  if(payload.onProgress)return uploadWithProgress<SourceReceipt>('/sources',body,payload.onProgress,payload.signal)
  return authFetch('/api/v1/merchant/sources', {
    method: 'POST',
    body,
    signal: payload.signal,
  })
}

export function apiGetSourceReceipt(receiptKey: string): Promise<SourceVersionDTO> {
  return authFetch(`/api/v1/merchant/sources/receipts/${encodeURIComponent(receiptKey)}`, {
    cache: 'no-store',
  })
}

export function apiBindSource(
  sourceId: string,
  payload: {
    version_no: number
    request_key: string
    decision: SourceBindingDecision
    binding_id?: string
    expected_grant_rev?: number
    product_id?: string | null
    context_key?: string
    purpose_tags?: MaterialCategory[]
    redaction_state?: SourceRedactionState
    ai_allowed?: boolean
    rights?: SourceRight[]
    allowed_channels?: string[]
    allowed_locales?: string[]
    valid_from?: string | null
    valid_until?: string | null
    permitted_ranges?: Record<string, any> | Array<Record<string, any>> | null
    allowed_run_id?: string | null
    reason?: string
  },
): Promise<{ binding: SourceBindingDTO; idempotent_replay: boolean; access_epoch: number }> {
  return authFetch(`/api/v1/merchant/sources/${encodeURIComponent(sourceId)}/bindings`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export async function apiDownloadSource(sourceVersionId: string): Promise<Blob> {
  const res = await authResponse(`/api/v1/merchant/sources/${encodeURIComponent(sourceVersionId)}/download`, {
    cache: 'no-store',
  })
  return res.blob()
}

export function apiListProductEntries(productId?: string): Promise<{ items: ProductEntryDTO[] }> {
  const suffix = productId?.trim() ? `?product_id=${encodeURIComponent(productId.trim())}` : ''
  return authFetch(`/api/v1/merchant/entries${suffix}`, { cache: 'no-store' })
}

export function apiRegisterChannelEntry(productId: string, payload: {
  token_key: string
  expected_event_id: string
  channel_limit: 'STANDARD_DIRECT' | 'AMAZON_PURE_SUPPORT'
}): Promise<Pick<ProductEntryDTO, 'entry_id' | 'token_key' | 'product_id' | 'status' | 'kind' | 'channel_limit'>> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/entries`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...payload, kind: 'channel_entry' }),
  })
}

// ---- E2 Private Knowledge Archive (T10-T14) ----

export function apiGetProductWork(
  productId: string,
  params: { item_kind?: ProfileItemKind; item_id?: string; include_archived?: boolean } = {},
): Promise<ProductWorkResponse> {
  const qs = new URLSearchParams()
  if (params.item_kind) qs.set('item_kind', params.item_kind)
  if (params.item_id) qs.set('item_id', params.item_id)
  if (params.include_archived) qs.set('include_archived', '1')
  const suffix = qs.toString() ? `?${qs.toString()}` : ''
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/work${suffix}`, { cache: 'no-store' })
}

export function apiApplyProductChanges(
  productId: string,
  payload: {
    request_key: string
    operations: Array<Record<string, any>>
    reason?: string
  },
): Promise<{
  change_id: string | null
  draft_revision: number
  applied: Array<{ item_id: string; item_kind?: string; rev: number; evidence_ids?: string[] }>
  unchanged: Array<{ item_id: string; rev: number }>
  idempotent_replay: boolean
}> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/changes`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiGetProductImpact(
  productId: string,
  params: { item_id?: string; rev?: number; binding_id?: string; grant_rev?: number },
): Promise<ProductImpactResponse> {
  const qs = new URLSearchParams()
  if (params.item_id) qs.set('item_id', params.item_id)
  if (params.rev !== undefined) qs.set('rev', String(params.rev))
  if (params.binding_id) qs.set('binding_id', params.binding_id)
  if (params.grant_rev !== undefined) qs.set('grant_rev', String(params.grant_rev))
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/impact?${qs.toString()}`, {
    cache: 'no-store',
  })
}

export function apiRecordProductDecisions(
  productId: string,
  payload: {
    request_key: string
    decisions: Array<{
      item_id: string
      rev: number
      field_code?: string
      member_key?: string
      duty: ReviewDuty
      action: ReviewAction
      business_person: string
      authority_ref?: string
      evidence_set: string[]
      expected_prev_decision_id?: string | null
      reason?: string
    }>
  },
): Promise<{ group_id: string; decisions: any[]; idempotent_replay: boolean }> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/decisions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiPreviewPrivateTask(
  productId: string,
  taskId: string,
): Promise<PrivateTaskPreviewResponse> {
  return authFetch(
    `/api/v1/merchant/products/${encodeURIComponent(productId)}/tasks/${encodeURIComponent(taskId)}/preview`,
    { cache: 'no-store' },
  )
}

// ---- E3 Release Snapshots, Checks, Atomic Publish & Suspend (T15-T18) ----

export function apiListCandidates(productId: string): Promise<{ items: ReleaseSnapshotDTO[] }> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/candidates`, { cache: 'no-store' })
}

export function apiCreateCandidate(
  productId: string,
  payload: {
    request_key: string
    base_event_id: string | null
    selected_items: Array<{ item_id: string; rev?: number; audience_keys?: string[] }>
    audience_keys?: string[]
    retain_from_base?: boolean
    remove_items?: Array<{ item_id: string; audience_key: string }>
  },
): Promise<{ snapshot: ReleaseSnapshotDTO; idempotent_replay: boolean }> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/candidates`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiPreviewCandidate(
  productId: string,
  snapshotId: string,
  compact = false,
): Promise<CandidatePreviewResponse> {
  return authFetch(
    `/api/v1/merchant/products/${encodeURIComponent(productId)}/candidates/${encodeURIComponent(snapshotId)}/preview${compact?'?compact=true':''}`,
    { cache: 'no-store' },
  )
}

export function apiStartTrialSession(
  productId: string,
  snapshotId: string,
  payload: {
    request_key: string
    manifest_digest: string
    audience_key: string
    case_key: string
  },
): Promise<{
  session_id: string
  status: string
  expires_at: string | null
  req_case: any
  trial_view: Record<string, any>
  progress: Record<string, any>
}> {
  return authFetch(
    `/api/v1/merchant/products/${encodeURIComponent(productId)}/candidates/${encodeURIComponent(snapshotId)}/trial-sessions`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    },
  )
}

export function apiPostTrialSessionEvent(
  productId: string,
  snapshotId: string,
  sessionId: string,
  payload: {
    event_type:
      | 'ack_safety'
      | 'confirm_fit'
      | 'advance_step'
      | 'open_handoff'
      | 'confirm_result'
      | 'view_scope_options'
      | 'test_scope_choice'
      | 'confirm_scope_picker'
    payload?: Record<string, any>
  },
): Promise<{
  session_id: string
  status: string
  progress: Record<string, any>
  trial_view?: Record<string, any>
}> {
  return authFetch(
    `/api/v1/merchant/products/${encodeURIComponent(productId)}/candidates/${encodeURIComponent(snapshotId)}/trial-sessions/${encodeURIComponent(sessionId)}/events`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    },
  )
}

export function apiRecordReleaseCheck(
  productId: string,
  snapshotId: string,
  payload: {
    request_key: string
    manifest_digest: string
    audience_key: string
    case_key: string
    executor_kind: 'human_trial' | 'sample_sticker'
    result: 'pass' | 'fail' | 'blocked'
    trial_session_id?: string | null
    observed?: Record<string, any>
  },
): Promise<{ check_id: string; result: string; executor_kind: string; trial_session_id?: string | null; idempotent_replay: boolean }> {
  return authFetch(
    `/api/v1/merchant/products/${encodeURIComponent(productId)}/candidates/${encodeURIComponent(snapshotId)}/checks`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    },
  )
}

export function apiListPublications(
  productId: string,
): Promise<{ product_id: string; state_event_id: string | null; items: PublicationDTO[] }> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/publications`, { cache: 'no-store' })
}

export function apiPublishCandidate(
  productId: string,
  payload: {
    request_key: string
    snapshot_id: string
    manifest_digest: string
    base_event_id: string | null
    authorized_name: string
    authorization_ref?: string
    statement_version?: string
    agreed: boolean
  },
): Promise<{ publication: PublicationDTO; idempotent_replay: boolean }> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/publications`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiSuspendProduct(
  productId: string,
  payload: { request_key: string; expected_event_id: string | null; reason: string },
): Promise<{ publication: PublicationDTO; idempotent_replay: boolean }> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/suspensions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiRestorePublication(
  productId: string,
  payload: { request_key: string; event_id: string },
): Promise<{ change_id: string | null; draft_revision: number; applied: any[] }> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/restorations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

type MediaTransfer = {progress: (percent: number) => void; signal: AbortSignal}
export type UploadedAsset = { url: string; size_bytes?: number; transcoded?: boolean; note?: string }

export async function apiUploadMedia(file: File, transfer?: MediaTransfer): Promise<UploadedAsset> {
  const form = new FormData()
  form.append('file', file)
  if (transfer) return uploadWithProgress('/media/upload', form, transfer.progress, transfer.signal)
  return authFetch('/api/v1/merchant/media/upload', {method:'POST',body:form})
}

export async function apiUploadVideo(file: File, transfer?: MediaTransfer): Promise<UploadedAsset> {
  const form = new FormData()
  form.append('file', file)
  if (transfer) return uploadWithProgress('/media/video', form, transfer.progress, transfer.signal)
  return authFetch('/api/v1/merchant/media/video', {method:'POST',body:form})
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
  const token=auth.token
  const res = await authResponse('/api/v1/merchant/backup/offline.zip')
  const blob = await res.blob()
  if(token!==auth.token)throw new ApiError('账号已切换，已停止导出。',409)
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

// ---- E5 Segmented Extraction & Single-Question Coach (T09) ----

export function apiListExtractions(productId?: string): Promise<{ items: ExtractionRunSummaryDTO[] }> {
  const qs = productId ? `?product_id=${encodeURIComponent(productId)}` : ''
  return authFetch(`/api/v1/merchant/extractions${qs}`, { cache: 'no-store' })
}

export function apiCreateExtraction(payload: {
  binding_id: string
  run_id?: string
  mode?: 'offline_rule' | 'live_llm'
  chunk_size?: number
  overlap?: number
  max_requests?: number
  process_first_chunk?: boolean
}): Promise<ExtractionRunDetailDTO> {
  return authFetch('/api/v1/merchant/extractions', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiAnswerExtraction(runId: string, questionKey: string, optionKey: string): Promise<ExtractionRunDetailDTO> {
  return authFetch(`/api/v1/merchant/extractions/${encodeURIComponent(runId)}/answers`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question_key: questionKey, option_key: optionKey }),
  })
}

export function apiGetExtraction(runId: string): Promise<ExtractionRunDetailDTO> {
  return authFetch(`/api/v1/merchant/extractions/${encodeURIComponent(runId)}`, { cache: 'no-store' })
}

export function apiContinueExtraction(
  runId: string,
  payload: { max_chunks?: number; max_requests?: number; chunk_key?: string } = {},
): Promise<ExtractionRunDetailDTO> {
  return authFetch(`/api/v1/merchant/extractions/${encodeURIComponent(runId)}/continue`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export function apiAdoptExtraction(
  runId: string,
  payload: {
    product_id: string
    request_key: string
    candidate_ids: string[]
    expected_revs?: Record<string, number>
    reason?: string
  },
): Promise<{ run_id: string; adopted_count: number; change_result: any }> {
  return authFetch(`/api/v1/merchant/extractions/${encodeURIComponent(runId)}/adopt`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}

export interface ProductSupportContactPayload {
  expected_contact_version?: string
  label?: string
  phone?: string
  email?: string
  service_hours?: string
  note?: string
}

export function apiUpdateProductSupportContact(
  productId: string,
  payload: ProductSupportContactPayload,
): Promise<{ product_id: string; emergency_contact: Record<string, string>; support_contact: Record<string, any>; live_contact: Record<string,string>; contact_version: string }> {
  return authFetch(`/api/v1/merchant/products/${encodeURIComponent(productId)}/support-contact`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
}
