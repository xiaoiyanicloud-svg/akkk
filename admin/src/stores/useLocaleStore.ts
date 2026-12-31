import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { setGuideUiLang } from '@shared/task-runner/guideI18n'

export type AdminLocale = 'zh' | 'en'

const ADMIN_LANG_KEY = 'akkk_admin_lang'

function readInitialLocale(): AdminLocale {
  if (typeof window === 'undefined') return 'zh'
  try {
    const saved = window.localStorage.getItem(ADMIN_LANG_KEY)
    if (saved === 'en' || saved === 'zh') return saved
  } catch {
    // ignore storage errors
  }
  return 'zh'
}

export const useLocaleStore = defineStore('locale', () => {
  const locale = ref<AdminLocale>(readInitialLocale())
  const isEn = computed(() => locale.value === 'en')

  function applyDom(next: AdminLocale) {
    if (typeof document !== 'undefined') {
      document.documentElement.lang = next === 'en' ? 'en' : 'zh-CN'
    }
    setGuideUiLang(next, false)
  }

  function setLocale(next: AdminLocale) {
    locale.value = next
    applyDom(next)
    if (typeof window !== 'undefined') {
      try {
        window.localStorage.setItem(ADMIN_LANG_KEY, next)
      } catch {
        // ignore storage errors
      }
    }
  }

  function toggleLocale(): AdminLocale {
    const next: AdminLocale = locale.value === 'en' ? 'zh' : 'en'
    setLocale(next)
    return next
  }

  function bi(zh: string, en: string): string {
    return locale.value === 'en' ? en : zh
  }

  applyDom(locale.value)

  return { locale, isEn, setLocale, toggleLocale, bi }
})
