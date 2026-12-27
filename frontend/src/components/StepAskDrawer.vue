<template>
  <van-popup
    :show="show"
    teleport="body"
    position="bottom"
    round
    class="max-w-[430px] mx-auto rounded-t-2xl!"
    :overlay-style="{ background: 'rgba(17, 24, 39, 0.45)' }"
    @update:show="$emit('update:show', $event)"
  >
    <div class="p-4 pb-[calc(16px+env(safe-area-inset-bottom))] bg-white max-h-[82vh] flex flex-col gap-3">
      <!-- Fixed Header -->
      <div class="flex items-center justify-between gap-2 shrink-0">
        <div class="min-w-0">
          <h3 class="font-bold text-[15px] text-[#111827] truncate m-0">
            {{ stepTitle || (store.lang === 'zh' ? '本步安装答疑' : store.lang === 'de' ? 'Schritt-Hilfe' : 'Step Support') }}
          </h3>
          <div class="text-[11px] text-[#6B7280] mt-0.5">
            {{
              store.lang === 'zh'
                ? '结合本步图纸与官方故障库即时解答（支持连续追问）'
                : store.lang === 'de'
                  ? 'Mehrstufige Diagnose anhand dieser Anleitung'
                  : 'Multi-turn Q&A grounded on this step'
            }}
          </div>
        </div>
        <button
          type="button"
          aria-label="Close"
          class="w-8 h-8 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center shrink-0 transition cursor-pointer"
          @click="$emit('update:show', false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Scrollable Multi-Turn Conversation & Quick Prompts -->
      <div ref="threadScrollEl" class="flex-1 overflow-y-auto space-y-3.5 pr-0.5 min-h-[140px]">
        <!-- Suggested Buyer Questions -->
        <div v-if="!currentMessages.length" class="space-y-2 pt-1">
          <div class="text-xs font-medium text-[#6B7280]">
            {{
              store.lang === 'zh'
                ? '点选常见卡点，或直接输入追问：'
                : store.lang === 'de'
                  ? 'Häufige Frage wählen oder eigene stellen:'
                  : 'Tap a common question or ask below:'
            }}
          </div>
          <div class="ak-grouped-list overflow-hidden divide-y divide-[#F1F3F5]">
            <button
              v-for="(sq, idx) in suggestedQuestions"
              :key="idx"
              type="button"
              class="w-full px-3.5 py-2.5 text-left text-xs font-medium text-[#111827] flex items-center justify-between gap-2 active:bg-[#F5F6F8] transition cursor-pointer"
              @click="sendQuestion(sq)"
            >
              <span class="line-clamp-2">{{ sq }}</span>
              <ChevronRight class="w-3.5 h-3.5 text-[#9CA3AF] shrink-0" />
            </button>
          </div>

          <!-- Evaluator-Only Safety Interlock Trigger (?demo=1 only) -->
          <button
            v-if="store.demoFixturesEnabled"
            type="button"
            class="text-xs px-3 py-1.5 rounded-[10px] bg-[#FEF2F2] text-[#B91C1C] font-medium border border-[#FECACA] cursor-pointer"
            @click="sendQuestion(store.lang === 'zh' ? '能不能用打火机烤热或者拆电池？' : 'Can I use a lighter or open battery?')"
          >
            {{ store.lang === 'zh' ? '[演示] 高危操作熔断测试' : '[Demo] Hazard Interlock Test' }}
          </button>
        </div>

        <!-- Multi-Turn Message Stream (Borderless Native Typography) -->
        <div v-else class="space-y-3.5">
          <div
            v-for="msg in currentMessages"
            :key="msg.id"
            :class="msg.role === 'user' ? 'flex justify-end' : 'flex flex-col items-start space-y-2'"
          >
            <div
              v-if="msg.role === 'user'"
              class="max-w-[82%] px-3.5 py-2 rounded-[16px] rounded-br-[4px] bg-[#111827] text-white text-[13px] leading-relaxed"
            >
              {{ msg.text }}
            </div>

            <template v-else>
              <div
                class="inline-flex items-center gap-1.5 text-[#9CA3AF]"
                :class="store.lang === 'zh' ? 'text-[11px] font-medium' : 'text-[10.5px] font-mono uppercase tracking-wider'"
              >
                <Sparkles class="w-3 h-3 text-[#2563EB]" />
                <span>{{ formatAiTag(msg) }}</span>
              </div>

              <!-- 0ms Hazard Circuit Breaker -->
              <div
                v-if="msg.hazard"
                class="w-full p-3 rounded-[12px] bg-[#FEF2F2] border border-[#FECACA] border-l-[3px] border-l-[#DC2626] text-[#991B1B] space-y-2"
              >
                <div class="flex items-start gap-2 font-bold text-xs leading-relaxed">
                  <AlertTriangle class="w-4 h-4 shrink-0 mt-0.5 text-[#DC2626]" />
                  <span>{{ msg.text }}</span>
                </div>
                <div
                  v-if="msg.emergencyContact && (msg.emergencyContact.phone || msg.emergencyContact.email)"
                  class="text-xs bg-white/90 border border-[#FECACA] p-2.5 rounded-[10px]"
                >
                  <div class="font-bold text-[#111827]">{{ msg.emergencyContact.label }}</div>
                  <div class="mt-0.5 font-mono text-[#991B1B]">
                    {{ msg.emergencyContact.phone || msg.emergencyContact.email }}
                  </div>
                </div>
              </div>

              <p
                v-else
                class="text-[13.5px] leading-[1.6] text-[#111827] whitespace-pre-line m-0"
              >
                {{ msg.text }}
              </p>

              <button
                v-if="!msg.hazard && msg.matchedCard && msg.matchedCard.card_id !== stepId"
                type="button"
                class="w-full ak-grouped-list px-3 py-2.5 text-left flex items-center justify-between gap-2 active:bg-[#F5F6F8] transition cursor-pointer"
                @click="jumpMatchedCard(msg.matchedCard)"
              >
                <div class="min-w-0">
                  <div class="text-xs font-bold text-[#111827] truncate">{{ msg.matchedCard.title }}</div>
                  <div class="text-[11px] text-[#6B7280] truncate">{{ msg.matchedCard.summary }}</div>
                </div>
                <span class="text-[11px] font-semibold text-[#2563EB] shrink-0">
                  {{ store.lang === 'zh' ? '直达 →' : store.lang === 'de' ? 'Öffnen →' : 'Open →' }}
                </span>
              </button>
            </template>
          </div>

          <div v-if="asking" class="inline-flex items-center gap-1.5 text-xs text-[#9CA3AF]">
            <Sparkles class="w-3.5 h-3.5 text-[#2563EB] animate-pulse" />
            <span>
              {{
                store.lang === 'zh'
                  ? '正在查找本步指引...'
                  : store.lang === 'de'
                    ? 'Prüfe offizielle Anleitung...'
                    : 'Checking step guidance...'
              }}
            </span>
          </div>
        </div>
      </div>

      <div
        v-if="askError"
        class="px-3 py-2 rounded-[10px] bg-[#FEF2F2] border border-[#FECACA] text-xs text-[#B91C1C] font-medium shrink-0"
      >
        {{ askError }}
      </div>

      <!-- Fixed Bottom Capsule Input + Quiet Spare Link -->
      <div class="shrink-0 space-y-2 pt-1 border-t border-[#F1F3F5]">
        <div class="rounded-full bg-[#F5F6F8] border border-black/[0.08] pl-3.5 pr-1.5 py-1 flex items-center gap-1.5 focus-within:bg-white focus-within:border-[#111827]/40 transition">
          <input
            v-model="inputText"
            type="text"
            :placeholder="store.lang === 'zh' ? '继续追问这一步的细节...' : store.lang === 'de' ? 'Weitere Frage zu diesem Schritt...' : 'Ask a follow-up on this step...'"
            class="flex-1 min-w-0 bg-transparent text-[13px] text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none"
            @keyup.enter="sendQuestion(inputText)"
          />
          <button
            type="button"
            :aria-label="store.lang === 'zh' ? '发送' : store.lang === 'de' ? 'Senden' : 'Send'"
            :disabled="asking || !inputText.trim()"
            class="w-8 h-8 rounded-full bg-[#111827] hover:bg-slate-800 text-white flex items-center justify-center shrink-0 disabled:opacity-35 transition cursor-pointer"
            @click="sendQuestion(inputText)"
          >
            <ArrowUp class="w-4 h-4 stroke-[2.25]" />
          </button>
        </div>

        <div class="flex items-center justify-between px-1">
          <button
            type="button"
            class="text-[11.5px] font-medium text-[#6B7280] hover:text-[#2563EB] inline-flex items-center gap-0.5 transition cursor-pointer"
            @click="goToPartsTab"
          >
            <span>
              {{
                store.lang === 'zh'
                  ? '少件或配件损坏？去「补件」拍照领口令'
                  : store.lang === 'de'
                    ? 'Fehlendes/defektes Teil? Gratis-Code anfordern'
                    : 'Missing/broken part? Get free spare code'
              }}
            </span>
            <ChevronRight class="w-3 h-3" />
          </button>
        </div>
      </div>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { AlertTriangle, ArrowUp, ChevronRight, Sparkles, X } from 'lucide-vue-next'
import { computed, nextTick, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useGuideStore } from '../stores/useGuideStore'
import type { H5MatchedCard, QuickFaqItem } from '../types/guide'
import { apiH5AiAssist } from '../utils/api'

interface StepChatMessage {
  id: string
  role: 'user' | 'assistant'
  text: string
  source?: 'rule_hazard' | 'live_llm' | 'rule_fallback'
  hazard?: boolean
  matchedCard?: H5MatchedCard | null
  emergencyContact?: Record<string, string> | null
}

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
const emit = defineEmits<{ (e: 'update:show', v: boolean): void }>()

const route = useRoute()
const router = useRouter()
const store = useGuideStore()
const inputText = ref('')
const asking = ref(false)
const askError = ref('')
const threadScrollEl = ref<HTMLElement | null>(null)
const threadsByStep = ref<Record<string, StepChatMessage[]>>({})

const threadKey = computed(() => `${store.product?.product_id || ''}:${props.stepId}`)
const currentMessages = computed(() => threadsByStep.value[threadKey.value] || [])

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
    inputText.value = ''
    askError.value = ''
  },
)

function formatAiTag(msg: StepChatMessage): string {
  const l = store.lang
  if (msg.hazard || msg.source === 'rule_hazard') {
    if (l === 'zh') return '安全熔断警示'
    if (l === 'de') return 'SICHERHEITSHINWEIS'
    return 'SAFETY STOP'
  }
  if (msg.source === 'live_llm') {
    if (l === 'zh') return '官方说明书助手'
    if (l === 'de') return 'Offizieller KI-Assistent'
    return 'Official Manual AI'
  }
  if (l === 'zh') return '官方智能分诊'
  if (l === 'de') return 'Offizielle Diagnose'
  return 'Official Triage'
}

async function scrollThreadBottom() {
  await nextTick()
  if (threadScrollEl.value) {
    threadScrollEl.value.scrollTop = threadScrollEl.value.scrollHeight
  }
}

async function sendQuestion(q: string) {
  const clean = q.trim()
  if (!clean || !store.product || asking.value) return
  const key = threadKey.value
  const sid = props.stepId
  if (!threadsByStep.value[key]) {
    threadsByStep.value[key] = []
  }

  const msgs = threadsByStep.value[key]
  let lastSafeUserText = ''
  for (let i = msgs.length - 1; i >= 0; i--) {
    if (msgs[i].role === 'user') {
      const nextReply = msgs[i + 1]
      if (!nextReply || !nextReply.hazard) {
        lastSafeUserText = msgs[i].text
      }
      break
    }
  }
  const queryPayload = lastSafeUserText
    ? store.lang === 'zh'
      ? `${clean}（上下文：${lastSafeUserText}）`
      : store.lang === 'de'
        ? `${clean} (Kontext: ${lastSafeUserText})`
        : `${clean} (Context: ${lastSafeUserText})`
    : clean

  threadsByStep.value[key].push({
    id: `u_${Date.now()}`,
    role: 'user',
    text: clean,
  })
  inputText.value = ''
  asking.value = true
  askError.value = ''
  await scrollThreadBottom()

  try {
    const res = await apiH5AiAssist({
      model_id: store.product.product_id,
      question: queryPayload,
      step_id: sid,
      batch_code: store.activeBatch?.batch_code || null,
      guide_id: store.activeBatch?.guide_id || null,
      lang: store.lang,
    })
    threadsByStep.value[key].push({
      id: `a_${Date.now()}`,
      role: 'assistant',
      text: res.answer,
      source: res.source,
      hazard: res.status === 'HAZARD_ABORT',
      matchedCard: res.matched_card || null,
      emergencyContact: res.emergency_contact || null,
    })
    await scrollThreadBottom()
  } catch {
    askError.value =
      store.lang === 'zh'
        ? '网络开小差，请稍后再试或按步骤核对。'
        : store.lang === 'de'
          ? 'Netzwerk ausgelastet. Bitte erneut versuchen.'
          : 'Network busy, please retry.'
  } finally {
    asking.value = false
  }
}

function contextQuery(extra?: Record<string, string>) {
  const q: Record<string, string> = { ...(extra || {}) }
  if (route.query.demo === '1') q.demo = '1'
  if (route.query.preview === '1') q.preview = '1'
  return q
}

function goToPartsTab() {
  if (!store.product) return
  emit('update:show', false)
  router.push({ path: `/s/${store.product.short_code}/parts`, query: contextQuery() })
}

function jumpMatchedCard(card: H5MatchedCard) {
  if (!store.product) return
  emit('update:show', false)
  if (card.card_type === 'spare_claim') {
    router.push({ path: `/s/${store.product.short_code}/parts`, query: contextQuery() })
    return
  }
  if (card.card_type === 'fault_card') {
    router.push({ path: `/s/${store.product.short_code}/faults`, query: contextQuery({ fault: card.card_id }) })
    return
  }
  const targetScene = card.card_type === 'daily_operation' ? 'daily_operation' : 'unboxing_install'
  router.push({ path: `/s/${store.product.short_code}/steps/${targetScene}`, query: contextQuery({ step: card.card_id }) })
}
</script>
