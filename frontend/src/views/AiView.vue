<template>
  <div v-if="store.product && store.activeBatch" class="px-4 pt-4 pb-[76px] flex-1 flex flex-col">
    <!-- 1. Minimalist Welcome State (Only when no messages yet; no outer white card) -->
    <div
      v-if="!messages.length"
      class="flex-1 flex flex-col items-center justify-center py-6 space-y-6"
    >
      <div class="text-center space-y-2 max-w-[290px]">
        <div class="w-10 h-10 rounded-full bg-white border border-black/[0.06] mx-auto flex items-center justify-center">
          <Sparkles class="w-4.5 h-4.5 text-[#2563EB]" />
        </div>
        <h2 class="text-[15px] font-bold tracking-[-0.01em] text-[#111827] m-0">
          {{ store.lang === 'zh' ? '官方说明书 AI 助手' : store.lang === 'de' ? 'Offizieller KI-Assistent' : 'Official AI Assistant' }}
        </h2>
        <p class="text-[12px] text-[#6B7280] leading-relaxed m-0">
          {{ store.lang === 'zh' ? '请选择本款说明中的内容，或描述遇到的问题。没有依据时，请向购买店铺核实。' : store.lang === 'de' ? 'Wählen Sie ein Thema oder stellen Sie eine Frage zu Ihrem Modell.' : 'Choose a topic or ask about your model.' }}
        </p>
      </div>

      <!-- 3 Lightweight Single-Line Quick Prompts -->
      <div v-if="quickBubbles.length" class="w-full ak-grouped-list overflow-hidden divide-y divide-[#F1F3F5]">
        <button
          v-for="chip in quickBubbles"
          :key="chip.key"
          type="button"
          class="w-full px-3.5 py-3 text-left flex items-center justify-between gap-2.5 text-[13px] font-medium text-[#111827] active:bg-[#F5F6F8] transition cursor-pointer"
          @click="sendQuestion(chip.prompt)"
        >
          <span class="truncate">{{ chip.label }}</span>
          <ChevronRight class="w-4 h-4 text-[#C4C9D2] shrink-0" />
        </button>
      </div>
    </div>

    <!-- 2. Pure Conversation Stream (Welcome automatically collapses) -->
    <div v-else class="space-y-4">
      <div
        v-for="msg in messages"
        :key="msg.id"
        :class="msg.role === 'user' ? 'flex justify-end' : 'flex flex-col items-start space-y-2.5 max-w-[96%]'"
      >
        <!-- User Message: Right-aligned compact dark bubble -->
        <div
          v-if="msg.role === 'user'"
          class="max-w-[82%] px-3.5 py-2.5 rounded-[18px] rounded-br-[4px] bg-[#111827] text-white text-[13.5px] leading-relaxed whitespace-pre-line"
        >
          {{ msg.text }}
        </div>

        <!-- Assistant Message: Left-aligned clean borderless content block -->
        <template v-else>
          <div
            class="inline-flex items-center gap-1.5 text-[#9CA3AF]"
            :class="store.lang === 'zh' ? 'text-[11px] font-medium' : 'text-[10.5px] font-mono uppercase tracking-wider'"
          >
            <Sparkles class="w-3 h-3 text-[#2563EB]" />
            <span>{{ formatAiTag(msg) }}</span>
          </div>

          <div
            v-if="msg.hazard"
            class="w-full p-3 rounded-[14px] bg-red-50 border border-red-200 text-red-800 space-y-2 text-[13px] font-medium leading-relaxed"
          >
            <div class="flex items-start gap-2">
              <AlertTriangle class="w-4 h-4 shrink-0 mt-0.5 text-red-600" />
              <span>{{ msg.text }}</span>
            </div>
            <div
              v-if="msg.emergencyContact && (msg.emergencyContact.phone || msg.emergencyContact.email)"
              class="px-3 py-2 rounded-[10px] bg-white/95 border border-red-200 text-xs text-[#111827]"
            >
              <div class="font-semibold">
                {{
                  msg.emergencyContact.label ||
                  (store.lang === 'zh' ? '官方售后技术专线' : store.lang === 'de' ? 'Offizieller Kundendienst' : 'Official Support Line')
                }}
              </div>
              <div class="font-mono text-red-700 mt-0.5">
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

          <!-- Embedded Deterministic Jump Action Bar (2-Tier Clean Hierarchy) -->
          <button
            v-if="!msg.hazard && msg.matchedCard"
            type="button"
            class="w-full ak-grouped-list px-3.5 py-3 text-left space-y-1.5 active:bg-[#F5F6F8] transition cursor-pointer"
            @click="openMatchedCard(msg.matchedCard)"
          >
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-1.5 min-w-0">
                <Wrench v-if="msg.matchedCard.card_type === 'install_step'" class="w-3.5 h-3.5 text-[#2563EB] shrink-0" />
                <RotateCcw v-else-if="msg.matchedCard.card_type === 'daily_operation'" class="w-3.5 h-3.5 text-[#2563EB] shrink-0" />
                <AlertCircle v-else-if="msg.matchedCard.card_type === 'fault_card'" class="w-3.5 h-3.5 text-[#D97706] shrink-0" />
                <PackageCheck v-else class="w-3.5 h-3.5 text-[#2563EB] shrink-0" />
                <span
                  v-if="msg.matchedCard.badge"
                  class="px-1.5 py-0.5 rounded-[5px] bg-[#111827] text-white font-mono text-[10px] font-semibold shrink-0"
                >
                  {{ msg.matchedCard.badge }}
                </span>
              </div>

              <div class="shrink-0 text-[11.5px] font-semibold text-[#2563EB] flex items-center gap-0.5">
                <span>{{ matchedCardActionLabel(msg.matchedCard) }}</span>
                <ChevronRight class="w-3.5 h-3.5" />
              </div>
            </div>

            <div class="space-y-0.5">
              <div class="text-[13.5px] font-semibold text-[#111827] leading-snug line-clamp-2">
                {{ msg.matchedCard.title }}
              </div>
              <div class="text-[11.5px] text-[#6B7280] truncate">
                {{ msg.matchedCard.summary }}
              </div>
            </div>
          </button>

          <!-- Restrained Text Weak Escalation Link (No heavy divider) -->
          <button
            type="button"
            class="text-[11.5px] font-medium text-[#6B7280] hover:text-[#2563EB] inline-flex items-center gap-1 active:opacity-70 transition cursor-pointer"
            @click="goToPartsTab()"
          >
            <span>{{ canClaim ? (store.lang === 'zh' ? '查看补件条件' : store.lang === 'de' ? 'Teile prüfen' : 'Check part eligibility') : serviceButton(store.lang) }}</span>
            <ChevronRight class="w-3 h-3" />
          </button>
        </template>
      </div>

      <!-- Subtle Thinking Indicator -->
      <div v-if="asking" class="inline-flex items-center gap-1.5 text-xs text-[#9CA3AF]">
        <Sparkles class="w-3.5 h-3.5 text-[#2563EB] animate-pulse" />
        <span>{{ store.lang === 'zh' ? '正在查找官方指引...' : 'Checking official guide...' }}</span>
      </div>
    </div>

    <div v-if="actionError" class="mt-3 p-3 rounded-[12px] bg-red-50 border border-red-200 text-xs text-red-800 font-medium">
      {{ actionError }}
    </div>

    <div ref="chatBottomRef" class="h-2 scroll-mb-[calc(132px+env(safe-area-inset-bottom))]" />

    <!-- 3. Floating Rounded Input Pill -->
    <div class="fixed bottom-[calc(56px+env(safe-area-inset-bottom))] inset-x-0 z-20 flex justify-center pointer-events-none">
      <div class="w-full max-w-[430px] bg-[#F5F6F8]/90 backdrop-blur-sm px-3.5 pb-2.5 pt-1.5 pointer-events-auto">
        <div
          class="rounded-full bg-white border border-black/[0.08] shadow-[0_4px_16px_rgba(17,24,39,0.06)] pl-4 pr-1.5 py-1.5 flex items-center gap-1.5 focus-within:border-[#111827]/35 transition"
        >
          <input
            v-model="inputText"
            type="text"
            :placeholder="t('aiParts.inputPlaceholder')"
            class="flex-1 min-w-0 bg-transparent text-[13px] text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none"
            @keyup.enter="sendQuestion(inputText)"
          />

          <button
            type="button"
            :aria-label="t('aiParts.sendBtn')"
            :disabled="asking || !inputText.trim()"
            class="w-8 h-8 rounded-full bg-[#111827] hover:bg-slate-800 text-white flex items-center justify-center shrink-0 disabled:opacity-30 active:scale-95 transition cursor-pointer"
            @click="sendQuestion(inputText)"
          >
            <ArrowUp class="w-4 h-4 stroke-[2.25]" />
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  AlertCircle,
  AlertTriangle,
  ArrowUp,
  ChevronRight,
  PackageCheck,
  RotateCcw,
  Sparkles,
  Wrench,
} from 'lucide-vue-next'
import { computed, nextTick, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { guidePrompts, serviceButton } from '@shared/task-runner/legacyPresentation'
import { useGuideStore } from '../stores/useGuideStore'
import type { H5MatchedCard } from '../types/guide'
import { apiH5AiAssist } from '../utils/api'

interface ChatItem {
  id: string
  role: 'user' | 'assistant'
  text: string
  tag?: string
  hazard?: boolean
  matchedCard?: H5MatchedCard | null
  emergencyContact?: Record<string, string> | null
}

const { t } = useI18n()
const store = useGuideStore()
const route = useRoute()
const router = useRouter()

const inputText = ref('')
const asking = ref(false)
const actionError = ref('')
const messages = ref<ChatItem[]>([])
const chatBottomRef = ref<HTMLElement | null>(null)

const canClaim = computed(() => store.product?.spares.some(p => p.allow_free_claim === true && p.sku.trim()))
const quickBubbles = computed(() => guidePrompts(
  (store.activeBatch?.content.fault_cards || []).map(c => store.tText(c.symptom_title)),
  [...store.stepsForScene('unboxing_install'), ...store.stepsForScene('daily_operation')].map(s => store.tText(s.title)),
).map((label, key) => ({ label, key, prompt: label })))

const defaultStepId = computed(
  () => store.stepsForScene('unboxing_install')[0]?.step_id || '__UNBOXING__',
)

async function scrollToBottom() {
  await nextTick()
  chatBottomRef.value?.scrollIntoView({ behavior: 'smooth', block: 'end' })
}

function contextQuery(extra?: Record<string, string>) {
  return store.guideQuery(route.query, extra)
}

function goToPartsTab(spareSku?: string | null) {
  if (!store.product) return
  if (!canClaim.value) {
    router.push({ path: `/s/${store.product.short_code}/service`, query: contextQuery() })
    return
  }
  router.push({
    path: `/s/${store.product.short_code}/parts`,
    query: contextQuery(spareSku && spareSku !== '__SPARE__' ? { sku: spareSku } : undefined),
  })
}

async function sendQuestion(rawText: string) {
  const clean = rawText.trim()
  if (!clean || !store.product || asking.value) return
  actionError.value = ''
  inputText.value = ''
  messages.value.push({ id: `u_${Date.now()}`, role: 'user', text: clean })
  await scrollToBottom()
  asking.value = true
  try {
    const res = await apiH5AiAssist({
      model_id: store.product.product_id,
      question: clean,
      step_id: defaultStepId.value,
      batch_code: store.activeBatch?.batch_code || null,
      guide_id: store.activeBatch?.guide_id || null,
      lang: store.lang,
    })
    messages.value.push({
      id: `a_${Date.now()}`,
      role: 'assistant',
      text: res.answer,
      tag: res.status === 'HAZARD_ABORT' ? 'SAFETY STOP' : res.source === 'live_llm' ? 'OFFICIAL AI' : 'AI TRIAGE',
      hazard: res.status === 'HAZARD_ABORT',
      matchedCard: res.matched_card || null,
      emergencyContact: res.emergency_contact || null,
    })
    await scrollToBottom()
  } catch {
    actionError.value = store.lang === 'zh' ? '暂时无法回答，请稍后重试或从「服务」联系店铺。' : 'Network busy, please retry.'
  } finally {
    asking.value = false
  }
}

function formatAiTag(msg: ChatItem): string {
  const l = store.lang
  if (msg.hazard || msg.tag === 'SAFETY STOP') {
    if (l === 'zh') return '安全熔断警示'
    if (l === 'de') return 'SICHERHEITSHINWEIS'
    return 'SAFETY STOP'
  }
  if (msg.tag === 'OFFICIAL AI') {
    if (l === 'zh') return '官方说明书助手'
    if (l === 'de') return 'Offizieller KI-Assistent'
    return 'Official Manual AI'
  }
  if (l === 'zh') return '官方智能分诊'
  if (l === 'de') return 'Offizielle Diagnose'
  return 'Official Triage'
}

function matchedCardActionLabel(card: H5MatchedCard): string {
  if (card.card_type === 'spare_claim') {
    return store.lang === 'zh' ? '去补件' : store.lang === 'de' ? 'Ersatz' : 'Parts'
  }
  if (card.card_type === 'fault_card') {
    return store.lang === 'zh' ? '去排查' : store.lang === 'de' ? 'Prüfen' : 'Check'
  }
  return store.lang === 'zh' ? '直达步骤' : store.lang === 'de' ? 'Öffnen' : 'Open'
}

function openMatchedCard(card: H5MatchedCard) {
  if (!store.product) return
  if (card.card_type === 'spare_claim') {
    goToPartsTab(card.card_id)
    return
  }
  if (card.card_type === 'fault_card') {
    router.push({
      path: `/s/${store.product.short_code}/faults`,
      query: contextQuery({ fault: card.card_id }),
    })
    return
  }
  const targetScene = card.card_type === 'daily_operation' ? 'daily_operation' : 'unboxing_install'
  router.push({
    path: `/s/${store.product.short_code}/steps/${targetScene}`,
    query: contextQuery({ step: card.card_id }),
  })
}
</script>
