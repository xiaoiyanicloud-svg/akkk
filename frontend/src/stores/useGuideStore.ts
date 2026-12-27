import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { i18n } from '../i18n'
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
  const subpageRightText = ref('')
  const savedProgress = ref<SavedProgress | null>(null)
  const complianceOverride = ref<ChannelComplianceProfile | undefined>(undefined)
  const demoFixturesEnabled = ref(false)
  const deviceId = ref(getOrCreateDeviceId())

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
      const raw = localStorage.getItem(_claimCodeKey(modelId))
      return raw ? raw.trim().toUpperCase() : null
    } catch {
      return null
    }
  }

  function setCurrentClaim(claim: H5ClaimTicket | null) {
    currentClaim.value = claim
    const modelKey = product.value?.short_code || claim?.model_id
    if (!modelKey) return
    try {
      if (claim) {
        localStorage.setItem(_claimCodeKey(modelKey), claim.code)
      } else {
        localStorage.removeItem(_claimCodeKey(modelKey))
      }
    } catch {
      // ignore storage quota errors
    }
  }

  async function syncClaimStatus(codeOverride?: string): Promise<H5ClaimTicket | null> {
    const targetCode =
      codeOverride?.trim().toUpperCase() ||
      currentClaim.value?.code ||
      (product.value ? readSavedClaimCode(product.value.short_code) : null)

    if (!targetCode) {
      currentClaim.value = null
      return null
    }

    try {
      const fresh = await apiGetH5Claim(targetCode, lang.value)
      setCurrentClaim(fresh)
      return fresh
    } catch (err: unknown) {
      const status = (err as { status?: number })?.status
      if (status === 404) {
        setCurrentClaim(null)
      }
      return currentClaim.value
    }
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
      if (Date.now() - parsed.ts > PROGRESS_TTL_MS) {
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
    if (!product.value) return
    const payload: SavedProgress = {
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
      product.value = data
      activeGuideId.value = data.active_guide_id
      lang.value = data.effective_lang
      i18n.global.locale.value = lang.value

      if (data.read_mode === 'v1') {
        selectedSpec.value = ''
        checkedUnboxingIds.value = []
        await syncClaimStatus()
        return
      }

      if (opts?.batch) {
        const matchedBatch = data.batches.find(
          (b) => b.batch_code.toLowerCase() === opts.batch?.trim().toLowerCase(),
        )
        if (matchedBatch) {
          activeGuideId.value = matchedBatch.guide_id
        }
      }

      const firstBatch = data.batches.find((b) => b.guide_id === activeGuideId.value) || data.batches[0]
      selectedSpec.value = firstBatch?.content.spec_options[0]?.key || ''
      checkedUnboxingIds.value = []

      loadProgressBookmark(data.short_code)
      if (!opts?.batch && savedProgress.value && data.batches.some((b) => b.guide_id === savedProgress.value?.guideId)) {
        activeGuideId.value = savedProgress.value.guideId
        if (savedProgress.value.specKey) selectedSpec.value = savedProgress.value.specKey
        checkedUnboxingIds.value = savedProgress.value.checkedIds || []
      }

      await syncClaimStatus()
      if (!opts?.preview) {
        trackH5Event(data.product_id, 'SCAN')
      }
    } catch (err: unknown) {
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
      loading.value = false
    }
  }

  function setLanguage(newLang: LangCode) {
    lang.value = newLang
    i18n.global.locale.value = newLang
    if (product.value) {
      try {
        localStorage.setItem(_langKey(product.value.short_code), newLang)
      } catch {
        // ignore
      }
    }
  }

  function selectBatch(guideId: string) {
    activeGuideId.value = guideId
    const batch = activeBatch.value
    selectedSpec.value = batch?.content.spec_options[0]?.key || ''
  }

  function stepsForScene(scene: SceneMode): GuideStep[] {
    const steps = activeBatch.value?.content.steps || []
    return steps.filter((s) => {
      if (s.scene !== scene) return false
      if (!selectedSpec.value || !s.apply_specs.length) return true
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
    stepsForScene,
    saveStepProgress,
    setCurrentClaim,
    syncClaimStatus,
  }
})
