<template>
  <van-popup
    :show="show"
    teleport="body"
    position="bottom"
    round
    class="max-w-[430px] mx-auto"
    @update:show="$emit('update:show', $event)"
  >
    <div class="p-4 pb-7 bg-white space-y-3.5">
      <div class="flex items-start justify-between gap-2">
        <div class="min-w-0">
          <div class="inline-flex items-center gap-1 text-[10px] font-mono font-bold uppercase text-blue-700 bg-blue-50 px-2 py-0.5 rounded">
            <Sparkles class="w-3 h-3" />
            <span>{{ store.lang === 'zh' ? '官方说明书受控答疑' : 'OFFICIAL STEP ASSISTANT' }}</span>
          </div>
          <h3 class="font-bold text-sm text-slate-900 truncate mt-1">
            {{ stepTitle || (store.lang === 'zh' ? '针对当前步骤提问' : 'Ask About This Step') }}
          </h3>
        </div>
        <button
          type="button"
          class="w-8 h-8 rounded-xl bg-slate-100 text-slate-500 hover:bg-slate-200 flex items-center justify-center shrink-0"
          @click="$emit('update:show', false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Suggested Buyer Questions (No QA Hazard Test Button Leaked to Retail Buyers) -->
      <div class="space-y-1.5">
        <div class="text-[11px] font-medium text-slate-500">
          {{ store.lang === 'zh' ? '点击常见问题或输入您的卡点：' : 'Tap a common question or type below:' }}
        </div>
        <div class="flex flex-wrap gap-1.5">
          <button
            v-for="(sq, idx) in suggestedQuestions"
            :key="idx"
            type="button"
            class="text-[11px] px-2.5 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200/80 text-slate-800 font-medium border border-slate-200 text-left transition"
            @click="sendQuestion(sq)"
          >
            {{ sq }}
          </button>

          <!-- Evaluator-Only Safety Interlock Trigger (?demo=1 / ?preview=1 only) -->
          <button
            v-if="store.demoFixturesEnabled"
            type="button"
            class="text-[11px] px-2.5 py-1.5 rounded-xl bg-red-50 text-red-700 font-medium border border-red-200"
            @click="sendQuestion(store.lang === 'zh' ? '能不能用打火机烤热或者拆电池？' : 'Can I use a lighter or open battery?')"
          >
            {{ store.lang === 'zh' ? '[演示] 高危操作熔断测试' : '[Demo] Hazard Interlock Test' }}
          </button>
        </div>
      </div>

      <!-- Hazard Circuit Breaker -->
      <div
        v-if="lastResponse?.status === 'HAZARD_ABORT'"
        class="p-3.5 rounded-2xl bg-red-600 text-white space-y-2 shadow-xs"
      >
        <div class="flex items-start gap-2 font-bold text-xs leading-relaxed">
          <AlertTriangle class="w-4 h-4 shrink-0 mt-0.5" />
          <span>{{ lastResponse.answer }}</span>
        </div>
        <div v-if="lastResponse.emergency_contact" class="text-xs bg-red-900/60 p-2.5 rounded-xl">
          <div class="font-bold">{{ lastResponse.emergency_contact.label }}</div>
          <div class="mt-0.5 font-mono">
            {{ lastResponse.emergency_contact.phone || lastResponse.emergency_contact.email }}
          </div>
        </div>
      </div>

      <!-- Standard Grounded Answer -->
      <div
        v-else-if="lastResponse"
        class="p-3.5 rounded-2xl bg-slate-50 border border-slate-200 text-xs sm:text-sm text-slate-800 leading-relaxed space-y-1.5"
      >
        <div class="flex items-center justify-between text-[10px] font-mono uppercase tracking-wider text-slate-400">
          <span>{{ lastResponse.source === 'live_llm' ? 'OFFICIAL AI ANSWER' : 'VERIFIED MANUAL' }}</span>
          <span>{{ store.lang === 'zh' ? `剩余 ${lastResponse.remaining_asks} 次提问` : `${lastResponse.remaining_asks} LEFT` }}</span>
        </div>
        <p>{{ lastResponse.answer }}</p>
      </div>

      <div v-if="askError" class="p-3 rounded-xl bg-red-50 border border-red-200 text-xs text-red-800 font-medium">
        {{ askError }}
      </div>

      <div class="flex gap-2 pt-0.5">
        <input
          v-model="inputText"
          type="text"
          :placeholder="store.lang === 'zh' ? '描述您在这步遇到的具体情况...' : 'Describe what is happening on this step...'"
          class="flex-1 px-3.5 py-2.5 rounded-xl border border-slate-300 bg-slate-50 focus:bg-white text-sm focus:outline-none focus:border-slate-900 transition"
          @keyup.enter="sendQuestion(inputText)"
        />
        <button
          type="button"
          :disabled="asking || !inputText.trim()"
          class="px-4 py-2.5 rounded-xl bg-slate-900 text-white font-bold text-xs disabled:opacity-40 shrink-0"
          @click="sendQuestion(inputText)"
        >
          {{ asking ? '...' : store.lang === 'zh' ? '提问' : 'Ask' }}
        </button>
      </div>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { AlertTriangle, Sparkles, X } from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { QuickFaqItem, StepAskResponse } from '../types/guide'
import { apiAskStep } from '../utils/api'
import { trackEvent } from '../utils/telemetryQueue'

const props = withDefaults(
  defineProps<{
    show: boolean
    stepId: string
    stepTitle?: string
    faqs?: QuickFaqItem[]
  }>(),
  {
    stepTitle: '',
    faqs: () => [],
  },
)
defineEmits<{ (e: 'update:show', v: boolean): void }>()

const store = useGuideStore()
const inputText = ref('')
const asking = ref(false)
const askError = ref('')
const lastResponse = ref<StepAskResponse | null>(null)

const suggestedQuestions = computed(() => {
  const fromStep = (props.faqs || [])
    .map((f) => store.tText(f.q))
    .filter(Boolean)
    .slice(0, 2)
  const fallback =
    store.lang === 'zh'
      ? '怎么确认这一步已经安装到位不会漏？'
      : store.lang === 'de'
        ? 'Wie erkenne ich, dass die Verbindung fest sitzt?'
        : 'How can I confirm this joint is fully seated?'
  return [...fromStep, fallback]
})

watch(
  () => props.stepId,
  () => {
    lastResponse.value = null
    inputText.value = ''
    askError.value = ''
  },
)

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
