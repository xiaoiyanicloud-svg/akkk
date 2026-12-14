import type {
  ChannelComplianceProfile,
  DemoCatalogItem,
  LangCode,
  ResolveProductResponse,
  StepAskResponse,
  StepInspectResponse,
  VoucherDetailDTO,
  VoucherIssueResponse,
  VoucherOutcome,
} from '../types/guide'

const DID_STORAGE_KEY = 'akkk_signed_did'

function readDidHeader(): string | null {
  try {
    return localStorage.getItem(DID_STORAGE_KEY)
  } catch {
    return null
  }
}

function saveDidHeader(val: string | null) {
  if (!val) return
  try {
    localStorage.setItem(DID_STORAGE_KEY, val)
  } catch {
    // ignore private browsing quota issues
  }
}

export async function apiFetchDemoCatalog(): Promise<DemoCatalogItem[]> {
  const res = await fetch('/api/v1/demo/catalog')
  if (!res.ok) throw new Error(`Catalog failed: ${res.status}`)
  const data = await res.json()
  return data.items || []
}

export async function apiResolveProduct(
  shortCode: string,
  opts?: { lang?: LangCode; compliance?: ChannelComplianceProfile; preview?: number },
): Promise<ResolveProductResponse> {
  const params = new URLSearchParams()
  if (opts?.lang) params.set('lang', opts.lang)
  if (opts?.compliance) params.set('compliance', opts.compliance)
  if (opts?.preview) params.set('preview', String(opts.preview))
  const qs = params.toString() ? `?${params.toString()}` : ''

  const headers: Record<string, string> = {}
  const cachedDid = readDidHeader()
  if (cachedDid) headers['X-AK-DID'] = cachedDid

  const res = await fetch(`/api/v1/resolve/${encodeURIComponent(shortCode)}${qs}`, {
    headers,
    credentials: 'same-origin',
  })
  if (!res.ok) throw new Error(`Resolve failed: ${res.status}`)
  saveDidHeader(res.headers.get('X-AK-DID'))
  return res.json()
}

export async function fetchWithTokenRetry<T>(
  runRequest: (token: string) => Promise<Response>,
  getToken: () => string,
  refreshToken: () => Promise<string>,
): Promise<T> {
  let res = await runRequest(getToken())
  if (res.status === 401) {
    const freshToken = await refreshToken()
    res = await runRequest(freshToken)
  }
  if (!res.ok) {
    const detail = await res.text().catch(() => '')
    throw new Error(`API error ${res.status}: ${detail}`)
  }
  return res.json()
}

export async function apiAskStep(
  token: string,
  refreshToken: () => Promise<string>,
  stepId: string,
  question: string,
  lang: LangCode,
): Promise<StepAskResponse> {
  return fetchWithTokenRetry<StepAskResponse>(
    (tk) =>
      fetch('/api/v1/step/ask', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${tk}`,
        },
        body: JSON.stringify({ step_id: stepId, question, lang }),
      }),
    () => token,
    refreshToken,
  )
}

export async function apiInspectStep(
  token: string,
  refreshToken: () => Promise<string>,
  payload: { stepId: string; lang: LangCode; file: File; spareSkuHint?: string | null; simulate?: string | null },
): Promise<StepInspectResponse> {
  return fetchWithTokenRetry<StepInspectResponse>(
    (tk) => {
      const form = new FormData()
      form.append('step_id', payload.stepId)
      form.append('lang', payload.lang)
      if (payload.spareSkuHint) form.append('spare_sku_hint', payload.spareSkuHint)
      if (payload.simulate) form.append('simulate', payload.simulate)
      form.append('file', payload.file)
      return fetch('/api/v1/step/inspect', {
        method: 'POST',
        headers: { Authorization: `Bearer ${tk}` },
        body: form,
      })
    },
    () => token,
    refreshToken,
  )
}

export async function apiIssueVoucher(
  token: string,
  refreshToken: () => Promise<string>,
  payload: { inspectLogId: string; matchedSpareSku?: string | null; lang: LangCode },
): Promise<VoucherIssueResponse> {
  return fetchWithTokenRetry<VoucherIssueResponse>(
    (tk) =>
      fetch('/api/v1/voucher/issue', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${tk}`,
        },
        body: JSON.stringify({
          inspect_log_id: payload.inspectLogId,
          voucher_type: 'SPARE_DISPATCH',
          matched_spare_sku: payload.matchedSpareSku || null,
          lang: payload.lang,
        }),
      }),
    () => token,
    refreshToken,
  )
}

export async function apiGetMagicVoucher(token: string): Promise<VoucherDetailDTO> {
  const res = await fetch(`/api/v1/magic/vouchers/${encodeURIComponent(token)}`)
  if (!res.ok) throw new Error(`Magic link error: ${res.status}`)
  return res.json()
}

export async function apiConfirmMagicVoucher(
  token: string,
  payload: { outcome: VoucherOutcome; confirmed_by: string; merchant_order_memo?: string },
): Promise<{ voucher: VoucherDetailDTO; reply_script_zh: string; reply_script_en: string }> {
  const res = await fetch(`/api/v1/magic/vouchers/${encodeURIComponent(token)}/confirm`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  })
  if (!res.ok) throw new Error(`Confirm error: ${res.status}`)
  return res.json()
}
