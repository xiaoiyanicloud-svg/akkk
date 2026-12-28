import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import type { LoginResponse, MerchantInfoDTO, MerchantUserDTO } from '../types'

export const STORAGE_KEY = 'akkk_merchant_auth_v2'

export const useAuthStore = defineStore('auth', () => {
  const token = ref('')
  const user = ref<MerchantUserDTO | null>(null)
  const merchant = ref<MerchantInfoDTO | null>(null)

  function loadFromStorage() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      if (!raw) return
      const parsed = JSON.parse(raw)
      token.value = parsed.token || ''
      user.value = parsed.user || null
      merchant.value = parsed.merchant || null
    } catch {
      clearAuth()
    }
  }

  loadFromStorage()

  const isAuthenticated = computed(() => Boolean(token.value && user.value && merchant.value))
  const isOwner = computed(() => user.value?.role === 'owner')

  function persist() {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        token: token.value,
        user: user.value,
        merchant: merchant.value,
      }),
    )
  }

  function setSession(res: LoginResponse) {
    token.value = res.access_token
    user.value = res.user
    merchant.value = res.merchant
    persist()
  }

  function updateMerchant(nextMerchant: MerchantInfoDTO) {
    merchant.value = nextMerchant
    persist()
  }

  function updateToken(nextToken: string) {
    token.value = nextToken
    persist()
  }

  function dropSession() {
    token.value = ''
    user.value = null
    merchant.value = null
  }

  function clearAuth() {
    dropSession()
    localStorage.removeItem(STORAGE_KEY)
  }

  return {
    token,
    user,
    merchant,
    isAuthenticated,
    isOwner,
    setSession,
    updateMerchant,
    updateToken,
    clearAuth,
    dropSession,
  }
})
