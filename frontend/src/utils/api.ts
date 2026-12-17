import type {
  H5AiAssistResponse,
  H5CatalogItem,
  H5ClaimTicket,
  H5EventType,
  H5ModelApiResponse,
  H5StepInspectResponse,
  H5UploadResponse,
  LangCode,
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
  opts?: { lang?: LangCode; preview?: boolean },
): Promise<ResolveProductResponse> {
  const params = new URLSearchParams()
  if (opts?.lang) params.set('lang', opts.lang)
  if (opts?.preview) params.set('preview', '1')
  const qs = params.toString() ? `?${params.toString()}` : ''

  const res = await fetch(`/api/h5/models/${encodeURIComponent(modelId)}${qs}`)
  if (!res.ok) {
    const err = new Error(await extractErrorMessage(res, `HTTP ${res.status}`)) as Error & { status?: number }
    err.status = res.status
    throw err
  }
  const raw = (await res.json()) as H5ModelApiResponse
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
}): Promise<void> {
  const did = getOrCreateDeviceId()
  await fetch('/api/h5/events', {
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
    }),
    keepalive: true,
  })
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

export async function apiCreateH5Claim(
  payload: {
    model_id: string
    part_name: string
    part_sku?: string | null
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
  const res = await fetch(`/api/h5/claims${qs}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-AK-DID': did,
    },
    body: JSON.stringify({
      model_id: payload.model_id,
      part_name: payload.part_name,
      part_sku: payload.part_sku || null,
      fault_trace: payload.fault_trace || null,
      photo_url: payload.photo_url.trim(),
      device_fp_hash: did,
    }),
  })
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, 'Claim failed'))
  }
  return res.json()
}

export async function apiInspectStepPhoto(payload: {
  model_id: string
  step_id: string
  photo_url: string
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
      lang: payload.lang,
      device_fp_hash: did,
    }),
  })
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, 'Step inspect failed'))
  }
  return res.json()
}

export async function apiGetH5Claim(code: string, lang?: LangCode): Promise<H5ClaimTicket> {
  const qs = lang ? `?lang=${encodeURIComponent(lang)}` : ''
  const res = await fetch(`/api/h5/claims/${encodeURIComponent(code.trim().toUpperCase())}${qs}`)
  if (!res.ok) {
    const err = new Error(await extractErrorMessage(res, `HTTP ${res.status}`)) as Error & { status?: number }
    err.status = res.status
    throw err
  }
  return res.json()
}

export async function apiH5AiAssist(payload: {
  model_id: string
  question: string
  step_id?: string | null
  lang?: LangCode
}): Promise<H5AiAssistResponse> {
  const res = await fetch('/api/h5/ai-assist', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) {
    throw new Error(await extractErrorMessage(res, 'AI Assist failed'))
  }
  return res.json()
}
