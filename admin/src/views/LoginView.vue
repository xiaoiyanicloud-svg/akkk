<template>
  <div class="min-h-screen flex items-center justify-center p-6 bg-[#f5f5f4]">
    <div class="w-full max-w-md bg-white rounded-2xl border border-stone-200 shadow-sm p-7 space-y-6">
      <div class="space-y-1.5">
        <div class="inline-flex items-center gap-2">
          <div class="w-8 h-8 rounded-lg bg-zinc-950 text-amber-400 font-mono font-black text-xs flex items-center justify-center">
            AK
          </div>
          <span class="text-xs font-mono font-bold uppercase tracking-wider text-zinc-500">
            AKKK MERCHANT WORKBENCH
          </span>
        </div>
        <h1 class="text-xl font-bold text-zinc-900 tracking-tight">商家退货止损与核销工作台</h1>
        <p class="text-xs text-zinc-500">
          基于开源 Naive UI 构建 · 专用于 PC 客服 4 位口令核销、老板省钱账本与贴纸下发
        </p>
      </div>

      <n-form @submit.prevent="onSubmit">
        <n-form-item label="商户登录账号">
          <n-input v-model:value="account" placeholder="如：demo_cn 或 demo_global" size="large" />
        </n-form-item>
        <n-form-item label="登录密码">
          <n-input
            v-model:value="password"
            type="password"
            show-password-on="click"
            placeholder="默认演示密码 akkk2026"
            size="large"
            @keyup.enter="onSubmit"
          />
        </n-form-item>

        <div v-if="err" class="mb-3 p-2.5 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700">
          {{ err }}
        </div>

        <n-button type="primary" block size="large" :loading="loading" attr-type="submit">
          登录工作台
        </n-button>
      </n-form>

      <div class="pt-4 border-t border-stone-200 space-y-2.5">
        <div class="text-[11px] font-mono font-semibold text-zinc-500 uppercase">快速填充并登录演示商户</div>
        <div class="grid grid-cols-2 gap-2.5">
          <n-button secondary size="small" @click="quickLogin('demo_cn', 'akkk2026')">
            国内水饮：demo_cn
          </n-button>
          <n-button secondary size="small" @click="quickLogin('demo_global', 'akkk2026')">
            出海机电：demo_global
          </n-button>
        </div>
        <div class="flex items-center justify-between pt-2 text-[11px] text-zinc-500">
          <a href="http://localhost:5173/demo" target="_blank" class="underline hover:text-zinc-900">
            查看 C 端样板站 (:5173)
          </a>
          <a href="http://127.0.0.1:8000/sys-admin" target="_blank" class="underline hover:text-zinc-900">
            SQLAdmin 超管后台
          </a>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { NButton, NForm, NFormItem, NInput } from 'naive-ui'
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/useAuthStore'
import { apiLogin } from '../utils/api'

const router = useRouter()
const auth = useAuthStore()

const account = ref('demo_cn')
const password = ref('akkk2026')
const loading = ref(false)
const err = ref('')

async function doLogin(acc: string, pwd: string) {
  loading.value = true
  err.value = ''
  try {
    const res = await apiLogin(acc, pwd)
    auth.setSession(res)
    router.push('/')
  } catch (e: unknown) {
    err.value = e instanceof Error ? e.message : '登录失败'
  } finally {
    loading.value = false
  }
}

function onSubmit() {
  doLogin(account.value, password.value)
}

function quickLogin(acc: string, pwd: string) {
  account.value = acc
  password.value = pwd
  doLogin(acc, pwd)
}
</script>
