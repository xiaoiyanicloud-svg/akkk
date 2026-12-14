import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import type { LoginResponse } from '../types'

const STORAGE_KEY = 'akkk_merchant_auth_v1'

export const useAuthStore = defineStore('auth', () => {
  const token = ref('')
  const tenantId = ref('')
  const tenantName = ref('')
  const regionProfile = ref('cn')
  const planTier = ref('')

  function loadFromStorage() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY)
      if (!raw) return
      const parsed = JSON.parse(raw)
      token.value = parsed.token || ''
      tenantId.value = parsed.tenantId || ''
      tenantName.value = parsed.tenantName || ''
      regionProfile.value = parsed.regionProfile || 'cn'
      planTier.value = parsed.planTier || ''
    } catch {
      clearAuth()
    }
  }

  loadFromStorage()

  const isAuthenticated = computed(() => Boolean(token.value))

  function setSession(res: LoginResponse) {
    token.value = res.access_token
    tenantId.value = res.tenant_id
    tenantName.value = res.tenant_name
    regionProfile.value = res.region_profile
    planTier.value = res.plan_tier
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        token: token.value,
        tenantId: tenantId.value,
        tenantName: tenantName.value,
        regionProfile: regionProfile.value,
        planTier: planTier.value,
      }),
    )
  }

  function clearAuth() {
    token.value = ''
    tenantId.value = ''
    tenantName.value = ''
    planTier.value = ''
    localStorage.removeItem(STORAGE_KEY)
  }

  return {
    token,
    tenantId,
    tenantName,
    regionProfile,
    planTier,
    isAuthenticated,
    setSession,
    clearAuth,
  }
})
