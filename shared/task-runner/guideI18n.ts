import { computed, ref } from 'vue'

export type GuideUiLang = 'zh' | 'en'

const STORAGE_KEY = 'akkk_ui_lang'

function readInitialLang(): GuideUiLang {
  if (typeof window === 'undefined') return 'zh'
  try {
    const saved = window.localStorage.getItem(STORAGE_KEY)
    if (saved === 'en' || saved === 'zh') return saved
  } catch {
    // ignore storage errors
  }
  return 'zh'
}

export const guideUiLang = ref<GuideUiLang>(readInitialLang())
export const isGuideEn = computed(() => guideUiLang.value === 'en')

export function setGuideUiLang(lang: 'zh' | 'en' | 'de' | string | null | undefined, persist = true) {
  const next: GuideUiLang = lang === 'en' ? 'en' : 'zh'
  guideUiLang.value = next
  if (persist && typeof window !== 'undefined') {
    try {
      window.localStorage.setItem(STORAGE_KEY, next)
    } catch {
      // ignore storage errors
    }
  }
}

export function toggleGuideUiLang(): GuideUiLang {
  const next: GuideUiLang = guideUiLang.value === 'en' ? 'zh' : 'en'
  setGuideUiLang(next)
  return next
}

export function gText(zh: string, en: string, lang?: string | null): string {
  const active = lang === 'en' || lang === 'zh' ? lang : guideUiLang.value
  return active === 'en' ? en : zh
}
