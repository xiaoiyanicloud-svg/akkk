import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { i18n } from '../i18n'
import { setGuideUiLang } from '@shared/task-runner/guideI18n'
import type {
  BatchSummary,
  ChannelComplianceProfile,
  GuideStep,
  H5ClaimTicket,
  LangCode,
  ResolveProductResponse,
  SceneMode,
} from '../types/guide'
import { apiGetH5Claim, apiGetH5Model, getOrCreateDeviceId } from '../utils/api'
import { trackH5Event } from '../utils/telemetryQueue'

interface SavedProgress {
  guideId: string
  resultRef: string
  specKey: string
  stepId: string
  stepNum: number
  checkedIds: string[]
  ts: number
}

const PROGRESS_TTL_MS = 7 * 24 * 60 * 60 * 1000

export const useGuideStore = defineStore('guide', () => {
  const loading = ref(false)
  const error = ref('')
  const errorCode = ref<number | null>(null)
  const product = ref<ResolveProductResponse | null>(null)
  const activeGuideId = ref('')
  const lang = ref<LangCode>('zh')
  const selectedSpec = ref('')
  const checkedUnboxingIds = ref<string[]>([])
  const voiceEnabled = ref(false)
  const currentClaim = ref<H5ClaimTicket | null>(null)
  const claimProgress = ref<Pick<H5ClaimTicket, 'code' | 'status'> | null>(null)
  const claimUnavailable = ref(false)
  let claimRequest = 0
  const subpageRightText = ref('')
  const savedProgress = ref<SavedProgress | null>(null)
  const complianceOverride = ref<ChannelComplianceProfile | undefined>(undefined)
  const demoFixturesEnabled = ref(false)
  const batchPending = ref(false)
  const needsSpec = computed(() => Boolean(activeBatch.value?.content.spec_options.length && !selectedSpec.value))
  const deviceId = ref(getOrCreateDeviceId())
  let generation = 0

  const activeBatch = computed<BatchSummary | null>(() => {
    if (!product.value) return null
    return (
      product.value.batches.find((b) => b.guide_id === activeGuideId.value) ||
      product.value.batches[0] ||
      null
    )
  })

  const isAmazonPure = computed(
    () =>
      complianceOverride.value === 'AMAZON_PURE_SUPPORT' ||
      product.value?.channel_compliance_profile === 'AMAZON_PURE_SUPPORT',
  )

  const hideExternalLinks = computed(
    () => isAmazonPure.value || Boolean(product.value?.compliance_options?.hide_external_links),
  )

  const showNoReturnNotice = computed(
    () => product.value?.compliance_options?.show_no_return_notice !== false,
  )

  function tText(map?: Record<string, string> | null): string {
    if (!map) return ''
    return map[lang.value] || map.en || map.zh || Object.values(map)[0] || ''
  }

  function _progressKey(modelId: string) {
    return `akkk_prog_${modelId}`
  }

  function _langKey(modelId: string) {
    return `akkk_lang_${modelId}`
  }

  function _claimCodeKey(modelId: string) {
    return `akkk_claim_code_${modelId}`
  }

  function readSavedClaimCode(modelId: string): string | null {
    try {
      return sessionStorage.getItem(_claimCodeKey(modelId))
    } catch {
      return null
    }
  }

  function clearClaimView() {
    ++claimRequest
    currentClaim.value = null
    claimProgress.value = null
    claimUnavailable.value = false
  }

  function setCurrentClaim(claim: H5ClaimTicket | null) {
    const modelId = product.value?.product_id
    if (claim && claim.model_id !== modelId) return
    clearClaimView()
    currentClaim.value = claim
    if (!modelId) return
    try {
      if (claim) sessionStorage.setItem(_claimCodeKey(modelId), claim.code)
      else sessionStorage.removeItem(_claimCodeKey(modelId))
    } catch { /* 禁用会话存储时仅保留当前页面 */ }
  }

  async function syncClaimStatus(codeOverride?: string): Promise<H5ClaimTicket | null> {
    const modelId = product.value?.product_id
    const target = codeOverride === undefined
      ? currentClaim.value?.code || claimProgress.value?.code || (modelId && readSavedClaimCode(modelId))
      : codeOverride.trim().toUpperCase()

    // 切换口令时同步撤下照片、客服备注和复制入口，晚到的上一次响应不得恢复旧单。
    clearClaimView()
    if (!modelId || !target || !/^[A-Z0-9]{4}$/.test(target)) {
      claimUnavailable.value = codeOverride !== undefined
      return null
    }
    const active = generation
    const request = claimRequest
    try {
      const fresh = await apiGetH5Claim(modelId, target, lang.value)
      if (active !== generation || request !== claimRequest) return null
      if ('id' in fresh) {
        setCurrentClaim(fresh)
        return fresh
      }
      claimProgress.value = fresh
    } catch {
      if (active === generation && request === claimRequest) claimUnavailable.value = true
    }
    return null
  }

  function readSavedLang(modelId: string): LangCode | undefined {
    try {
      const v = localStorage.getItem(_langKey(modelId))
      if (v === 'zh' || v === 'en' || v === 'de') return v
    } catch {
      // ignore
    }
    return undefined
  }

  function loadProgressBookmark(modelId: string) {
    try {
      const raw = localStorage.getItem(_progressKey(modelId))
      if (!raw) {
        savedProgress.value = null
        return
      }
      const parsed: SavedProgress = JSON.parse(raw)
      const batch = product.value?.batches.find(b => b.guide_id === parsed.guideId)
      if (!Number.isFinite(parsed.ts) || Date.now() - parsed.ts > PROGRESS_TTL_MS ||
          !batch?.result_ref || parsed.resultRef !== batch.result_ref || !Array.isArray(parsed.checkedIds) ||
          (batch.content.spec_options.length ? !batch.content.spec_options.some(sp => sp.key === parsed.specKey) : parsed.specKey !== '') ||
          !batch.content.steps.some(s => s.step_id === parsed.stepId && s.scene === 'unboxing_install' &&
            (!s.apply_specs.length || s.apply_specs.includes(parsed.specKey)))) {
        localStorage.removeItem(_progressKey(modelId))
        savedProgress.value = null
        return
      }
      savedProgress.value = parsed
    } catch {
      savedProgress.value = null
    }
  }

  function saveStepProgress(stepId: string, stepNum: number) {
    if (!product.value || !activeBatch.value?.result_ref || needsSpec.value || batchPending.value) return
    const payload: SavedProgress = {
      resultRef: activeBatch.value.result_ref,
      guideId: activeGuideId.value,
      specKey: selectedSpec.value,
      stepId,
      stepNum,
      checkedIds: checkedUnboxingIds.value,
      ts: Date.now(),
    }
    savedProgress.value = payload
    try {
      localStorage.setItem(_progressKey(product.value.short_code), JSON.stringify(payload))
    } catch {
      // ignore
    }
  }

  async function initProduct(
    modelId: string,
    opts?: { lang?: LangCode; entry?: string; compliance?: ChannelComplianceProfile; batch?: string; demo?: boolean; preview?: boolean },
  ) {
    const active = ++generation
    if (modelId !== product.value?.short_code) {
      clearClaimView()
      product.value = null
      savedProgress.value = null
    }
    loading.value = true
    error.value = ''
    errorCode.value = null
    if (opts?.demo !== undefined) {
      demoFixturesEnabled.value = opts.demo
    }
    try {
      if (opts?.compliance !== undefined) {
        complianceOverride.value = opts.compliance
      }
      const preferredLang = opts?.lang || readSavedLang(modelId)
      const data = await apiGetH5Model(modelId, { lang: preferredLang, entry: opts?.entry, preview: opts?.preview })
      if (active !== generation) return
      product.value = data
      activeGuideId.value = data.active_guide_id
      lang.value = data.effective_lang
      i18n.global.locale.value = lang.value

      batchPending.value = false
      savedProgress.value = null
      if (data.read_mode === 'v1') {
        selectedSpec.value = ''
        checkedUnboxingIds.value = []
        clearClaimView()
        return
      }

      if (!opts?.preview && !opts?.demo) loadProgressBookmark(data.short_code)
      const matching = opts?.batch ? data.batches.find(b => b.batch_code.toLowerCase() === opts.batch?.trim().toLowerCase())
        : data.batches.find(b => b.guide_id === savedProgress.value?.guideId)
      selectBatch((matching || data.batches[0])?.guide_id || '')
      batchPending.value = !matching && (Boolean(opts?.batch) || data.batches.length > 1)

      await syncClaimStatus()
      if (!opts?.preview && !opts?.demo && active === generation) {
        trackH5Event(data.product_id, 'SCAN')
      }
    } catch (err: unknown) {
      if (active !== generation) return
      product.value = null
      const status = (err as { status?: number })?.status
      const errLang = lang.value
      if (status === 423) {
        errorCode.value = 423
        error.value =
          (err as { message?: string })?.message ||
          (errLang === 'zh' ? '该产品指南已暂停分发，请联系官方客服。' : 'This product guide is currently suspended. Please contact support.')
        try { localStorage.removeItem(`akkk_task_bm_${modelId}`) } catch { /* ignore */ }
      } else if (status === 409) {
        errorCode.value = 409
        error.value =
          (err as { message?: string })?.message ||
          (errLang === 'zh' ? '部分核准或授权已变更，已暂停受影响内容，请联系官方客服。' : 'Content is pending re-verification. Please contact support.')
        try { localStorage.removeItem(`akkk_task_bm_${modelId}`) } catch { /* ignore */ }
      } else if (status === 410) {
        errorCode.value = 410
        error.value = (err as { message?: string })?.message || (errLang === 'zh' ? '该二维码入口已停用。' : 'This QR entry has been retired.')
      } else if (status === 403) {
        errorCode.value = 403
        error.value =
          (err as { message?: string })?.message ||
          (errLang === 'zh'
            ? '该机型说明书正在审核发布中，请稍后再试。'
            : errLang === 'de'
              ? 'Diese Anleitung befindet sich noch in der Prüfung.'
              : 'This product guide is currently under review. Please try again later.')
      } else if (status === 404) {
        errorCode.value = 404
        error.value =
          errLang === 'zh'
            ? `未找到编码 "${modelId}" 对应的产品售后通道，请核对机身贴纸二维码。`
            : errLang === 'de'
              ? `Modellcode "${modelId}" nicht gefunden. Bitte QR-Etikett prüfen.`
              : `No support channel found for model "${modelId}". Please verify the unit QR sticker.`
      } else {
        errorCode.value = 500
        error.value =
          errLang === 'zh'
            ? '网络繁忙，无法加载产品数据，请点击下方按钮重试。'
            : errLang === 'de'
              ? 'Netzwerk ausgelastet. Bitte tippen Sie unten auf „Neu laden“.'
              : 'Network busy. Tap Reload below to try again.'
      }
    } finally {
      if (active === generation) loading.value = false
    }
  }

  function setLanguage(newLang: LangCode) {
    lang.value = newLang
    i18n.global.locale.value = newLang
    setGuideUiLang(newLang)
    if (product.value) {
      try {
        localStorage.setItem(_langKey(product.value.short_code), newLang)
      } catch {
        // ignore
      }
    }
  }

  function selectBatch(guideId: string) {
    const batch = product.value?.batches.find(b => b.guide_id === guideId)
    if (!batch) return
    activeGuideId.value = batch.guide_id
    batchPending.value = false
    const specs = batch.content.spec_options
    selectedSpec.value = specs.length === 1 ? specs[0].key : ''
    checkedUnboxingIds.value = []
    const bookmark = savedProgress.value
    if (bookmark && bookmark.guideId === guideId && bookmark.resultRef === batch.result_ref) {
      selectedSpec.value = bookmark.specKey
      const ids = new Set(batch.content.unboxing_items.map(item => item.id))
      checkedUnboxingIds.value = [...new Set(bookmark.checkedIds.filter(id => ids.has(id)))]
    }
  }

  function selectSpec(key: string) {
    if (key === selectedSpec.value || !activeBatch.value?.content.spec_options.some(s => s.key === key)) return
    selectedSpec.value = key
    checkedUnboxingIds.value = []
  }

  // 只传递入口上下文和当前明确选择的批次，不把凭证、搜索词等页面私有参数带到其他页。
  function guideQuery(query: Record<string, unknown>, extra?: Record<string, string>) {
    const result: Record<string, string> = { ...extra }
    for (const key of ['entry', 'variant', 'pack']) {
      if (typeof query[key] === 'string') result[key] = query[key]
    }
    if (typeof query.lang === 'string') result.lang = lang.value
    if (query.demo === '1') result.demo = '1'
    if (query.preview === '1') result.preview = '1'
    if (!batchPending.value && activeBatch.value && (query.batch || (product.value?.batches.length || 0) > 1)) {
      result.batch = activeBatch.value.batch_code
    }
    return result
  }

  function stepsForScene(scene: SceneMode): GuideStep[] {
    if (batchPending.value || needsSpec.value) return []
    const steps = activeBatch.value?.content.steps || []
    return steps.filter((s) => {
      if (s.scene !== scene) return false
      if (!s.apply_specs.length) return true
      return s.apply_specs.includes(selectedSpec.value)
    })
  }

  return {
    loading,
    error,
    errorCode,
    product,
    activeGuideId,
    activeBatch,
    lang,
    selectedSpec,
    checkedUnboxingIds,
    voiceEnabled,
    currentClaim,
    claimProgress,
    claimUnavailable,
    subpageRightText,
    savedProgress,
    isAmazonPure,
    hideExternalLinks,
    showNoReturnNotice,
    demoFixturesEnabled,
    deviceId,
    tText,
    initProduct,
    setLanguage,
    selectBatch,
    selectSpec,
    guideQuery,
    needsSpec,
    batchPending,
    stepsForScene,
    saveStepProgress,
    setCurrentClaim,
    syncClaimStatus,
  }
})
