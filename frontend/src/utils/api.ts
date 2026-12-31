import type {
  H5AiAssistResponse,
  H5CatalogItem,
  H5ClaimTicket,
  H5EventType,
  H5ModelApiResponse,
  H5StepInspectResponse,
  H5UploadResponse,
  LangCode,
  PublishedModelSnapshot,
  ResolveProductResponse,
} from '../types/guide'

const DEVICE_ID_STORAGE_KEY = 'ak_did'
let memoryDeviceId = ''

export function getOrCreateDeviceId(): string {
  if (memoryDeviceId) return memoryDeviceId
  try {
    const existing = localStorage.getItem(DEVICE_ID_STORAGE_KEY)
    if (existing && existing.trim()) {
      memoryDeviceId = existing.trim().slice(0, 64)
      return memoryDeviceId
    }
  } catch {
    // ignore storage errors
  }

  let raw = ''
  try {
    if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
      raw = crypto.randomUUID().replace(/-/g, '')
    }
  } catch {
    // ignore
  }
  if (!raw) {
    raw = `${Date.now().toString(16)}${Math.random().toString(16).slice(2)}${Math.random().toString(16).slice(2)}`.slice(0, 32)
  }
  const nextId = `ak_${raw}`.slice(0, 64)
  memoryDeviceId = nextId
  try {
    localStorage.setItem(DEVICE_ID_STORAGE_KEY, nextId)
  } catch {
    // ignore storage errors
  }
  return nextId
}

async function extractErrorMessage(res: Response, fallback: string): Promise<string> {
  try {
    const data = await res.json()
    if (typeof data?.detail === 'string' && data.detail) return data.detail
  } catch {
    // ignore non-json responses
  }
  return `${fallback} (${res.status})`
}

export async function apiFetchH5Catalog(): Promise<H5CatalogItem[]> {
  const res = await fetch('/api/h5/models')
  if (!res.ok) throw new Error(await extractErrorMessage(res, 'Catalog failed'))
  const data = await res.json()
  return data.items || []
}

export async function apiGetH5Model(
  modelId: string,
  opts?: { lang?: LangCode; entry?: string; variant?: string; preview?: boolean },
): Promise<ResolveProductResponse> {
  const params = new URLSearchParams()
  if (opts?.lang) params.set('lang', opts.lang)
  if (opts?.entry) params.set('entry', opts.entry)
  if (opts?.variant) params.set('variant', opts.variant)
  if (opts?.preview) params.set('preview', '1')
  const qs = params.toString() ? `?${params.toString()}` : ''

  const res = await fetch(`/api/h5/models/${encodeURIComponent(modelId)}${qs}`, {
    cache: 'no-store',
  })
  if (!res.ok) {
    const err = new Error(await extractErrorMessage(res, `HTTP ${res.status}`)) as Error & { status?: number }
    err.status = res.status
    throw err
  }
  const raw = (await res.json()) as H5ModelApiResponse & {
    read_mode?: 'legacy' | 'v1'
    event_id?: string | null
    release_no?: number | null
    locked_channel?: string
    support_contact?: Record<string, any>
  }
  const cfg = raw.config
  const batches = cfg.batches || []
  return {
    mode: 'FULL_AI',
    short_code: raw.id,
    region_profile: raw.cross_border_mode ? 'global' : 'cn',
    merchant_id: raw.merchant_id,
    merchant_name: raw.merchant_name,
    brand_name: cfg.brand_name || { zh: raw.merchant_name, en: raw.merchant_name },
    product_id: raw.id,
    model_code: raw.code,
    product_name: cfg.product_name || { zh: raw.code, en: raw.code },
    channel_compliance_profile: raw.cross_border_mode
      ? 'AMAZON_PURE_SUPPORT'
      : cfg.channel_compliance_profile || 'STANDARD_DIRECT',
    compliance_options: cfg.compliance_options,
    effective_lang: raw.effective_lang,
    ai_live_enabled: raw.ai_live_enabled,
    read_mode: raw.read_mode || 'legacy',
    has_published_snapshot: Boolean(raw.has_published_snapshot),
    event_id: raw.event_id ?? null,
    release_no: raw.release_no ?? null,
    locked_channel: raw.locked_channel,
    support_contact: raw.support_contact,
    active_guide_id: batches[0]?.guide_id || '',
    batches,
    spares: cfg.spares || [],
    emergency_contact: cfg.emergency_contact || {},
    service_commitments: cfg.service_commitments || [],
    safety_notice_preset: cfg.safety_notice_preset,
    safety_notice_custom: cfg.safety_notice_custom,
    template_type: cfg.template_type,
  }
}

export async function apiRecordH5Event(payload: {
  model_id: string
  event_type: H5EventType
  fault_id?: string | null
  entry_code?: string | null
  publication_id?: string | null
  audience_key?: string | null
  lang?: string | null
  variant?: string | null
  pack?: string | null
  spec?: string | null
  task_ref?: string | null
  result_basis?: string | null
  client_event_id?: string | null
}): Promise<Record<string, any>> {
  const did = getOrCreateDeviceId()
  const res = await fetch('/api/h5/events', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-AK-DID': did,
    },
    body: JSON.stringify({
      model_id: payload.model_id,
      event_type: payload.event_type,
      fault_id: payload.fault_id || null,
      device_fp_hash: did,
      entry_code: payload.entry_code || null,
      publication_id: payload.publication_id || null,
      audience_key: payload.audience_key || null,
      lang: payload.lang || null,
      variant: payload.variant || null,
      pack: payload.pack || null,
      spec: payload.spec || null,
      task_ref: payload.task_ref || null,
      result_basis: payload.result_basis || null,
      client_event_id: payload.client_event_id || null,
    }),
  })
  if (!res.ok) {
    const err = new Error(await extractErrorMessage(res, `HTTP ${res.status}`)) as Error & { status?: number }
    err.status = res.status
    throw err
  }
  return res.json()
}

export async function apiUploadH5Photo(file: File, lang?: LangCode): Promise<H5UploadResponse> {
  if (file.size > 2 * 1024 * 1024) {
    throw new Error(
      lang === 'de'
        ? 'Bildgröße darf 2 MB nicht überschreiten.'
        : lang === 'en'
          ? 'Image size must not exceed 2MB.'
          : '图片大小不能超过 2MB',
    )
  }
  const form = new FormData()
  form.append('file', file)
  const res = await fetch('/api/h5/upload', {
    method: 'POST',
    body: form,
  })
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, 'Upload failed'))
  }
  return res.json()
}

// 回执只在原页签内保存。禁用会话存储时，仅保留在当前页面内存中。
const claimReceipts = new Map<string, string>()
function claimKey(modelId: string, code: string) {
  return `akkk_claim_receipt_${encodeURIComponent(modelId)}_${code.trim().toUpperCase()}`
}

export interface ClaimContext {
  model_id: string
  part_sku?: string | null
  entry_code?: string
  publication_id?: string | null
  audience_key?: string | null
  part_ref?: string | null
}
export async function apiClaimEligibility(ctx:ClaimContext,lang?:LangCode) {
  const query=new URLSearchParams()
  for (const [k,v] of Object.entries({entry:ctx.entry_code,part_sku:ctx.part_sku,part_ref:ctx.part_ref,audience_key:ctx.audience_key,lang}))
    if(v) query.set(k,v)
  const r=await fetch(`/api/h5/models/${encodeURIComponent(ctx.model_id)}/claim-eligibility?${query}`, {cache:'no-store'})
  if(!r.ok)throw new Error(await extractErrorMessage(r,'请回原渠道核实补件资格'))
  const info=await r.json()
  if (!info.eligible || (info.publication_id || null)!==(ctx.publication_id || null)
    || (ctx.publication_id && (info.audience_key!==ctx.audience_key || info.part_ref!==ctx.part_ref)))
    throw new Error(info.eligible ? '产品指南已换版，请从原入口重新核对' : info.message || '请联系原店铺核实')
  return info
}
const pendingClaims=new Set<string>()
export function pendingClaim(id:string) {
  try {return pendingClaims.has(id)||!!sessionStorage.getItem('ak_pending_claim_'+id)} catch{return pendingClaims.has(id)}
}
export function clearPendingClaim(id:string){
  pendingClaims.delete(id)
  try {sessionStorage.removeItem('ak_pending_claim_'+id)} catch { /* 当前页生效 */ }
}

export async function apiCreateH5Claim(
  payload: ClaimContext & {
    part_name: string
    consent: boolean
    fault_trace?: string | null
    photo_url: string
  },
  lang?: LangCode,
): Promise<H5ClaimTicket> {
  if (!payload.photo_url || !payload.photo_url.trim()) {
    throw new Error(
      lang === 'de'
        ? 'Bitte laden Sie zuerst ein Belegfoto hoch.'
        : lang === 'en'
          ? 'Please upload a hardware photo before generating your code.'
          : '请先上传现场实拍照片后再生成口令',
    )
  }
  const did = getOrCreateDeviceId()
  const qs = lang ? `?lang=${encodeURIComponent(lang)}` : ''
  if(!payload.consent || pendingClaim(payload.model_id))throw new Error('请先核实本次申请')
  const request_key=Array.from(crypto.getRandomValues(new Uint8Array(16)),v=>v.toString(16).padStart(2,'0')).join('')
  pendingClaims.add(payload.model_id)
  try {sessionStorage.setItem('ak_pending_claim_'+payload.model_id,request_key)} catch { /* 当前页防重 */ }
  const res = await fetch(`/api/h5/claims${qs}`, {
    signal:AbortSignal.timeout(30000),
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-AK-DID': did,
    },
    body: JSON.stringify({
      model_id: payload.model_id,
      part_name: payload.part_name,
      part_sku: payload.part_sku || null, consent: payload.consent, request_key,
      entry_code:payload.entry_code, part_ref:payload.part_ref,
      publication_id:payload.publication_id, audience_key:payload.audience_key,
      fault_trace: payload.fault_trace || null,
      photo_url: payload.photo_url.trim(),
      device_fp_hash: did,
    }),
  })
  if (!res.ok) {
    if(res.status<500 && ![408,409].includes(res.status))clearPendingClaim(payload.model_id)
    throw new Error(await extractErrorMessage(res, 'Claim failed'))
  }
  const claim: H5ClaimTicket = await res.json()
  if (!claim.id || !claim.code || claim.model_id !== payload.model_id) {
    throw new Error('Invalid claim receipt')
  }
  clearPendingClaim(payload.model_id)
  const key = claimKey(claim.model_id, claim.code)
  try {
    sessionStorage.setItem(key, claim.id)
    claimReceipts.delete(key)
  } catch {
    claimReceipts.set(key, claim.id)
  }
  return claim
}

export async function apiInspectStepPhoto(payload: {
  model_id: string
  step_id: string
  photo_url: string
  batch_code?: string | null
  guide_id?: string | null
  lang?: LangCode
}): Promise<H5StepInspectResponse> {
  const did = getOrCreateDeviceId()
  const res = await fetch('/api/h5/step-inspect', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-AK-DID': did,
    },
    body: JSON.stringify({
      model_id: payload.model_id,
      step_id: payload.step_id,
      photo_url: payload.photo_url.trim(),
      batch_code: payload.batch_code || null,
      guide_id: payload.guide_id || null,
      lang: payload.lang,
      device_fp_hash: did,
    }),
  })
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, 'Step inspect failed'))
  }
  return res.json()
}

export async function apiGetH5Claim(
  modelId: string,
  code: string,
  lang?: LangCode,
): Promise<H5ClaimTicket | Pick<H5ClaimTicket, 'code' | 'status'>> {
  const normalized = code.trim().toUpperCase()
  const key = claimKey(modelId, normalized)
  let receipt = claimReceipts.get(key)
  try {
    receipt ||= sessionStorage.getItem(key) || undefined
  } catch { /* 仅使用当前页面内存中的回执 */ }
  const qs = lang ? `?lang=${encodeURIComponent(lang)}` : ''
  const res = await fetch(`/api/h5/claims/${encodeURIComponent(normalized)}${qs}`, {
    headers: receipt ? { 'X-AK-Claim': receipt } : {},
    cache: 'no-store',
    redirect: 'error',
  })
  if (!res.ok) {
    const err = new Error(await extractErrorMessage(res, `HTTP ${res.status}`)) as Error & { status?: number }
    err.status = res.status
    throw err
  }
  const claim: H5ClaimTicket | Pick<H5ClaimTicket, 'code' | 'status'> = await res.json()
  if (claim.code !== normalized || !['PENDING', 'VERIFIED'].includes(claim.status)) {
    throw new Error('Invalid claim status')
  }
  if (receipt && 'id' in claim && claim.id === receipt && claim.model_id === modelId) return claim
  return { code: claim.code, status: claim.status }
}

export async function apiH5AiAssist(payload: {
  model_id: string
  event_id?: string
  task_ref?: string
  facts?: import('@shared/task-runner/taskRunnerModel').GuideFacts
  confirmed?: boolean
  mode?: 'local' | 'manual'
  question: string
  entry_code?: string
  variant?: string
  pack?: string
  spec?: string
  step_id?: string | null
  batch_code?: string | null
  guide_id?: string | null
  lang?: LangCode
  ui_lang?: LangCode
}): Promise<H5AiAssistResponse> {
  const res = await fetch('/api/h5/ai-assist', {
    method: 'POST',
    signal: typeof AbortSignal.timeout === 'function' ? AbortSignal.timeout(12000) : undefined,
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) {
    throw Object.assign(new Error(await extractErrorMessage(res, 'AI Assist failed')), { status: res.status })
  }
  return res.json()
}

export async function apiGetPublishedModel(
  modelId: string,
  opts?: { entry?: string; lang?: string; variant?: string; pack?: string; spec?: string; target?: 'lookup' },
): Promise<PublishedModelSnapshot> {
  const params = new URLSearchParams()
  if (opts?.target) params.set('target', opts.target)
  if (opts?.entry) params.set('entry', opts.entry)
  if (opts?.lang) params.set('lang', opts.lang)
  if (opts?.variant) params.set('variant', opts.variant)
  if (opts?.pack) params.set('pack', opts.pack)
  if (opts?.spec) params.set('spec', opts.spec)
  const qs = params.toString() ? `?${params.toString()}` : ''
  const res = await fetch(`/api/h5/models/${encodeURIComponent(modelId)}/published${qs}`, {
    cache: 'no-store',
  })
  if (!res.ok) {
    const err = new Error(await extractErrorMessage(res, `HTTP ${res.status}`)) as Error & { status?: number }
    err.status = res.status
    throw err
  }
  return res.json()
}

export async function apiVerifyH5Action(
  modelId: string,
  payload: {
    action:
      | 'start_task'
      | 'advance_step'
      | 'resume_bookmark'
      | 'switch_scope'
      | 'restore_page'
      | 'submit_result'
      | 'open_claim'
      | 'open_related_task'
    event_id?: string | null
    entry_code?: string | null
    audience_key?: string | null
    lang?: string | null
    variant?: string | null
    pack?: string | null
    spec?: string | null
    task_id?: string | null
    step_id?: string | null
    compatible_confirmed?: boolean
    next_step_id?: string | null
  },
): Promise<{
  valid: boolean
  reason_code?: string
  message?: string
  current_event_id?: string | null
  must_reload?: boolean
  support_contact?: Record<string, any>
}> {
  const res = await fetch(`/api/h5/models/${encodeURIComponent(modelId)}/verify-action`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    cache: 'no-store',
    body: JSON.stringify(payload),
  })
  if (!res.ok) {
    const err = new Error(await extractErrorMessage(res, `HTTP ${res.status}`)) as Error & { status?: number }
    err.status = res.status
    throw err
  }
  return res.json()
}
