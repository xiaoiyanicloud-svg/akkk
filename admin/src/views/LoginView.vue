<template>
  <div class="min-h-dvh bg-[var(--ak-surface-canvas)] flex flex-col items-center justify-center px-4 py-6 pt-[max(1.5rem,env(safe-area-inset-top))] pb-[max(1.5rem,env(safe-area-inset-bottom))] overflow-y-auto">
    <div class="w-full max-w-[400px] my-auto">
      <!-- Main White Panel -->
      <div class="ak-panel p-6 sm:p-8">
        <div class="flex items-center gap-3 mb-6">
          <div
            class="w-9 h-9 rounded-[8px] bg-[#111827] text-white font-mono font-bold text-xs flex items-center justify-center shrink-0"
          >
            AK
          </div>
          <div>
            <h1 class="text-base font-bold text-[#111827] leading-tight m-0">AKKK 商家工作台</h1>
            <p class="text-xs text-[#6B7280] mt-0.5 m-0">客服核销与售后止损看板</p>
          </div>
        </div>

        <form class="space-y-4" @submit.prevent="handleLogin">
          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1.5">商家账号</label>
            <input
              v-model="username"
              type="text"
              autocomplete="username"
              placeholder="请输入账号"
              class="w-full h-11 min-[600px]:h-10 px-3 rounded-[8px] border border-[#E5E7EB] bg-white text-[16px] min-[600px]:text-sm text-[#111827] placeholder-[#9CA3AF] focus:outline-none focus:border-[#2563EB] transition"
            />
          </div>

          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1.5">登录密码</label>
            <input
              v-model="password"
              type="password"
              autocomplete="current-password"
              placeholder="请输入密码"
              class="w-full h-11 min-[600px]:h-10 px-3 rounded-[8px] border border-[#E5E7EB] bg-white text-[16px] min-[600px]:text-sm text-[#111827] placeholder-[#9CA3AF] focus:outline-none focus:border-[#2563EB] transition"
            />
          </div>

          <div
            v-if="sessionReason && !errorMsg"
            class="px-3 py-2 rounded-[8px] bg-[#FFFBEB] border border-[#FDE68A] text-xs text-[#92400E]"
          >
            {{ sessionReason }}
          </div>

          <div
            v-if="errorMsg"
            class="px-3 py-2 rounded-[8px] bg-[#FEF2F2] border border-[#FECACA] text-xs text-[#B91C1C]"
          >
            {{ errorMsg }}
          </div>

          <button
            type="submit"
            :disabled="loading"
            class="w-full h-11 min-[600px]:h-10 rounded-[8px] bg-[#111827] hover:bg-[#1f2937] disabled:opacity-50 text-white text-sm font-semibold transition cursor-pointer"
          >
            {{ loading ? '登录中...' : '登录工作台' }}
          </button>
        </form>
      </div>

      <!-- Discreet Demo Quick-Fill Row -->
      <div v-if="localDemo" class="mt-4 px-2 text-center">
        <div class="text-[11px] text-[#9CA3AF] mb-2">一键填入演示账号</div>
        <div class="flex flex-wrap items-center justify-center gap-1.5">
          <button
            type="button"
            @click="fillDemo('purespring_boss')"
            class="min-h-[36px] min-[600px]:min-h-0 px-3 py-1.5 min-[600px]:px-2.5 min-[600px]:py-1 rounded-[6px] bg-white hover:bg-[#F9FAFB] border border-[#E5E7EB] text-[11px] text-[#6B7280] hover:text-[#111827] transition cursor-pointer"
          >
            净泉老板
          </button>
          <button
            type="button"
            @click="fillDemo('purespring_cs')"
            class="min-h-[36px] min-[600px]:min-h-0 px-3 py-1.5 min-[600px]:px-2.5 min-[600px]:py-1 rounded-[6px] bg-white hover:bg-[#F9FAFB] border border-[#E5E7EB] text-[11px] text-[#6B7280] hover:text-[#111827] transition cursor-pointer"
          >
            净泉客服
          </button>
          <button
            type="button"
            @click="fillDemo('nordheat_boss')"
            class="min-h-[36px] min-[600px]:min-h-0 px-3 py-1.5 min-[600px]:px-2.5 min-[600px]:py-1 rounded-[6px] bg-white hover:bg-[#F9FAFB] border border-[#E5E7EB] text-[11px] text-[#6B7280] hover:text-[#111827] transition cursor-pointer"
          >
            北境老板
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/useAuthStore'
import { apiLogin } from '../utils/api'

const route = useRoute()
const router = useRouter()
const auth = useAuthStore()

const sessionReason = computed(() =>
  typeof route.query.reason === 'string' && route.query.reason.trim() ? route.query.reason.trim() : '',
)

const localDemo = ref(false)
if (import.meta.env.DEV && ['localhost', '127.0.0.1', '[::1]'].includes(window.location.hostname)) {
  void fetch('/api/h5/models', { cache: 'no-store' })
    .then(r => r.ok ? r.json() : null)
    .then(data => { localDemo.value = Boolean(data?.items?.length) })
    .catch(() => { localDemo.value = false })
}

const username = ref('')
const password = ref('')
const loading = ref(false)
const errorMsg = ref('')

function fillDemo(account: string) {
  if (!import.meta.env.DEV || !localDemo.value) return
  username.value = account
  password.value = 'akkk2026'
  errorMsg.value = ''
}

async function handleLogin() {
  errorMsg.value = ''
  if (!username.value.trim() || !password.value) {
    errorMsg.value = '请输入账号和密码'
    return
  }
  loading.value = true
  try {
    const res = await apiLogin(username.value, password.value)
    auth.setSession(res)
    const redirect = typeof route.query.redirect === 'string' && route.query.redirect.startsWith('/') ? route.query.redirect : ''
    if (redirect) {
      router.replace(redirect)
    } else {
      router.replace({ name: auth.isOwner ? 'guides' : 'claims' })
    }
  } catch (err: any) {
    errorMsg.value = err?.message || '账号或密码错误'
  } finally {
    loading.value = false
  }
}
</script>
