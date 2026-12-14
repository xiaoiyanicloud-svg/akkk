<template>
  <van-popup
    :show="show"
    teleport="body"
    position="bottom"
    round
    class="max-w-[440px] mx-auto"
    @update:show="$emit('update:show', $event)"
  >
    <div class="p-4 pb-6 bg-white space-y-3.5">
      <div class="flex items-center justify-between gap-2">
        <h3 class="font-bold text-sm text-zinc-900">
          {{ store.lang === 'zh' ? '步内受限问一问（仅基于官方说明书）' : 'Ask About This Step' }}
        </h3>
        <button
          type="button"
          class="w-8 h-8 rounded-lg bg-stone-100 text-zinc-500 flex items-center justify-center"
          @click="$emit('update:show', false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Hazard Circuit Breaker -->
      <div
        v-if="lastResponse?.status === 'HAZARD_ABORT'"
        class="p-4 rounded-xl bg-red-600 text-white space-y-2 shadow-xs"
      >
        <div class="flex items-center gap-2 font-bold text-sm">
          <AlertTriangle class="w-4 h-4 shrink-0" />
          <span>{{ lastResponse.answer }}</span>
        </div>
        <div v-if="lastResponse.emergency_contact" class="text-xs bg-red-800/70 p-2.5 rounded-lg">
          <div class="font-bold">{{ lastResponse.emergency_contact.label }}</div>
          <div class="mt-0.5 font-mono">
            {{ lastResponse.emergency_contact.phone || lastResponse.emergency_contact.email }}
          </div>
        </div>
      </div>

      <!-- Standard Grounded Answer -->
      <div
        v-else-if="lastResponse"
        class="p-3.5 rounded-xl bg-stone-50 border border-stone-200 text-sm text-zinc-800 leading-relaxed"
      >
        <div class="flex items-center justify-between text-[10px] font-mono uppercase tracking-wider text-zinc-400 mb-1">
          <span>{{ lastResponse.source === 'live_llm' ? 'AI GROUNDED SUPPORT' : 'OFFICIAL MANUAL' }}</span>
          <span>{{ store.lang === 'zh' ? `本会话余 ${lastResponse.remaining_asks} 次` : `${lastResponse.remaining_asks} LEFT` }}</span>
        </div>
        {{ lastResponse.answer }}
      </div>

      <div v-if="askError" class="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-800 font-medium">
        {{ askError }}
      </div>

      <div class="flex flex-wrap gap-1.5">
        <button
          type="button"
          class="text-[11px] px-2.5 py-1.5 rounded-lg bg-stone-100 text-zinc-700 font-medium border border-stone-200"
          @click="sendQuestion(store.lang === 'zh' ? '管子太硬插不进去怎么办？' : 'Tube is too stiff to push in?')"
        >
          {{ store.lang === 'zh' ? '试问：管子太硬插不进' : 'Try: Tube too stiff?' }}
        </button>
        <button
          type="button"
          class="text-[11px] px-2.5 py-1.5 rounded-lg bg-red-50 text-red-700 font-medium border border-red-200"
          @click="sendQuestion(store.lang === 'zh' ? '能不能用打火机烤热或者拆电池？' : 'Can I use a lighter or open battery?')"
        >
          {{ store.lang === 'zh' ? '高危词测试：打火机烤' : 'Hazard Test: Open Flame' }}
        </button>
      </div>

      <div class="flex gap-2">
        <input
          v-model="inputText"
          type="text"
          :placeholder="store.lang === 'zh' ? '描述当前步骤遇到的问题...' : 'Ask about this exact step...'"
          class="flex-1 px-3 py-2.5 rounded-xl border border-stone-300 text-sm focus:outline-none focus:border-zinc-900"
          @keyup.enter="sendQuestion(inputText)"
        />
        <button
          type="button"
          :disabled="asking || !inputText.trim()"
          class="px-4 py-2.5 rounded-xl bg-zinc-900 text-white font-semibold text-sm disabled:opacity-40"
          @click="sendQuestion(inputText)"
        >
          {{ asking ? '...' : store.lang === 'zh' ? '发送' : 'Send' }}
        </button>
      </div>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { AlertTriangle, X } from 'lucide-vue-next'
import { ref } from 'vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { StepAskResponse } from '../types/guide'
import { apiAskStep } from '../utils/api'
import { trackEvent } from '../utils/telemetryQueue'

const props = defineProps<{ show: boolean; stepId: string }>()
defineEmits<{ (e: 'update:show', v: boolean): void }>()

const store = useGuideStore()
const inputText = ref('')
const asking = ref(false)
const askError = ref('')
const lastResponse = ref<StepAskResponse | null>(null)

async function sendQuestion(q: string) {
  const clean = q.trim()
  if (!clean || !store.product) return
  inputText.value = clean
  asking.value = true
  askError.value = ''
  trackEvent('unboxing_install', 'ASK_AI_SUBMIT', props.stepId)
  try {
    lastResponse.value = await apiAskStep(
      store.product.session_token,
      () => store.refreshSessionToken(),
      props.stepId,
      clean,
      store.lang,
    )
  } catch {
    askError.value = store.lang === 'zh' ? '网络开小差，请稍后再试或按步骤核对。' : 'Network busy, please retry.'
  } finally {
    asking.value = false
  }
}
</script>
