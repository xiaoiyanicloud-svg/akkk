import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { i18n } from '../i18n'
import type {
  BatchSummary,
  ChannelComplianceProfile,
  GuideStep,
  LangCode,
  ResolveProductResponse,
  SceneMode,
  VoucherIssueResponse,
} from '../types/guide'
import { apiResolveProduct } from '../utils/api'
import { setTelemetryToken, trackEvent } from '../utils/telemetryQueue'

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
  const currentVoucher = ref<VoucherIssueResponse | null>(null)
  const savedProgress = ref<SavedProgress | null>(null)
  const complianceOverride = ref<ChannelComplianceProfile | undefined>(undefined)
  const demoFixturesEnabled = ref(false)

  const activeBatch = computed<BatchSummary | null>(() => {
    if (!product.value) return null
    return (
      product.value.batches.find((b) => b.guide_id === activeGuideId.value) ||
      product.value.batches[0] ||
      null
    )
  })

  const isAmazonPure = computed(
    () => product.value?.channel_compliance_profile === 'AMAZON_PURE_SUPPORT',
  )

  function tText(map?: Record<string, string> | null): string {
    if (!map) return ''
    return map[lang.value] || map.en || map.zh || Object.values(map)[0] || ''
  }

  function _progressKey(shortCode: string) {
    return `akkk_prog_${shortCode}`
  }

  function _langKey(shortCode: string) {
    return `akkk_lang_${shortCode}`
  }

  function _voucherKey(shortCode: string) {
    return `akkk_voucher_${shortCode}`
  }

  function loadVoucherBookmark(shortCode: string) {
    try {
      const raw = localStorage.getItem(_voucherKey(shortCode))
      if (!raw) {
        currentVoucher.value = null
        return
      }
      const parsed = JSON.parse(raw) as { voucher: VoucherIssueResponse; ts: number }
      if (Date.now() - parsed.ts > PROGRESS_TTL_MS) {
        localStorage.removeItem(_voucherKey(shortCode))
        currentVoucher.value = null
        return
      }
      currentVoucher.value = parsed.voucher
    } catch {
      currentVoucher.value = null
    }
  }

  function setCurrentVoucher(v: VoucherIssueResponse | null) {
    currentVoucher.value = v
    if (!product.value) return
    try {
      if (v) {
        localStorage.setItem(
          _voucherKey(product.value.short_code),
          JSON.stringify({ voucher: v, ts: Date.now() }),
        )
      } else {
        localStorage.removeItem(_voucherKey(product.value.short_code))
      }
    } catch {
      // ignore
    }
  }

  function readSavedLang(shortCode: string): LangCode | undefined {
    try {
      const v = localStorage.getItem(_langKey(shortCode))
      if (v === 'zh' || v === 'en' || v === 'de') return v
    } catch {
      // ignore
    }
    return undefined
  }

  function loadProgressBookmark(shortCode: string) {
    try {
      const raw = localStorage.getItem(_progressKey(shortCode))
      if (!raw) {
        savedProgress.value = null
        return
      }
      const parsed: SavedProgress = JSON.parse(raw)
      if (Date.now() - parsed.ts > PROGRESS_TTL_MS) {
        localStorage.removeItem(_progressKey(shortCode))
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
    shortCode: string,
    opts?: { lang?: LangCode; compliance?: ChannelComplianceProfile; preview?: number; demo?: boolean },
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
      const preferredLang = opts?.lang || readSavedLang(shortCode)
      const data = await apiResolveProduct(shortCode, {
        lang: preferredLang,
        compliance: complianceOverride.value,
        preview: opts?.preview,
      })
      product.value = data
      activeGuideId.value = data.active_guide_id
      lang.value = preferredLang || data.effective_lang
      i18n.global.locale.value = lang.value
      setTelemetryToken(data.session_token)

      const firstBatch = data.batches[0]
      selectedSpec.value = firstBatch?.content.spec_options[0]?.key || ''
      checkedUnboxingIds.value = []
      loadVoucherBookmark(shortCode)
      loadProgressBookmark(shortCode)
      if (savedProgress.value && data.batches.some((b) => b.guide_id === savedProgress.value?.guideId)) {
        activeGuideId.value = savedProgress.value.guideId
        if (savedProgress.value.specKey) selectedSpec.value = savedProgress.value.specKey
        checkedUnboxingIds.value = savedProgress.value.checkedIds || []
      }
      trackEvent('unboxing_install', 'QR_SCAN_VALID')
    } catch (err: unknown) {
      product.value = null
      const msg = err instanceof Error ? err.message : 'Load failed'
      if (msg.includes('403')) {
        errorCode.value = 403
        error.value = '该型号说明书刚完成修改，正在等待品牌方确认授权上线（可在 URL 追加 ?preview=1 预览草稿）。'
      } else if (msg.includes('404')) {
        errorCode.value = 404
        error.value = `未找到编码 "${shortCode}" 对应的产品售后通道，请核对机身贴纸二维码。`
      } else {
        errorCode.value = 500
        error.value = '网络繁忙，无法加载产品数据，请点击下方按钮重试。'
      }
    } finally {
      loading.value = false
    }
  }

  async function refreshSessionToken(): Promise<string> {
    if (!product.value) throw new Error('No product loaded')
    const data = await apiResolveProduct(product.value.short_code, {
      lang: lang.value,
      compliance: complianceOverride.value,
    })
    product.value.session_token = data.session_token
    setTelemetryToken(data.session_token)
    return data.session_token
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
    if (batch?.content.spec_options.length) {
      selectedSpec.value = batch.content.spec_options[0].key
    }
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
    currentVoucher,
    savedProgress,
    isAmazonPure,
    demoFixturesEnabled,
    tText,
    initProduct,
    refreshSessionToken,
    setLanguage,
    selectBatch,
    stepsForScene,
    saveStepProgress,
    setCurrentVoucher,
  }
})
