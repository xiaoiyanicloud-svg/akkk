<template>
  <div v-if="store.product && store.activeBatch" class="p-3.5 space-y-3 pb-[92px] flex-1 flex flex-col">
    <!-- 1. Dynamic Top Claim Ticket Card (Synced from DB) -->
    <section
      v-if="store.currentClaim"
      class="ak-card rounded-[16px] p-4 space-y-3"
    >
      <div class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-2 min-w-0">
          <span class="text-xs font-bold text-[#111827] truncate">{{ t('aiParts.voucherCardTitle') }}</span>
          <span
            class="px-2 py-0.5 rounded-[8px] text-[10px] font-bold shrink-0"
            :class="isClaimVerified ? 'bg-emerald-50 text-emerald-700' : 'bg-blue-50 text-[#2563EB]'"
          >
            {{ isClaimVerified ? t('aiParts.voucherStatusVerified') : t('aiParts.voucherStatusPending') }}
          </span>
        </div>
        <button
          type="button"
          class="text-[11px] font-semibold text-[#6B7280] hover:text-[#111827] flex items-center gap-0.5 shrink-0"
          @click="openFullVoucher"
        >
          <span>{{ t('aiParts.voucherDetail') }}</span>
          <ChevronRight class="w-3.5 h-3.5" />
        </button>
      </div>

      <!-- Hero 4-Char Code + Clean Evidence Thumbnail -->
      <div class="rounded-[12px] bg-[#F5F6F8] border border-[#EAECF0] p-3 flex items-center justify-between gap-3">
        <div class="min-w-0">
          <div class="text-[30px] leading-none font-mono font-black tracking-[0.2em] text-[#111827] select-all tabular-nums">
            {{ store.currentClaim.code }}
          </div>
          <div class="text-[11px] text-[#6B7280] truncate mt-1.5">
            {{ store.currentClaim.part_name }}
          </div>
          <div v-if="store.currentClaim.remark" class="text-[11px] text-emerald-700 font-medium truncate mt-0.5">
            {{ store.lang === 'zh' ? '客服备注：' : 'Note: ' }}{{ store.currentClaim.remark }}
          </div>
        </div>

        <button
          v-if="hasUsablePhoto"
          type="button"
          aria-label="Preview uploaded proof image"
          class="w-14 h-12 rounded-[10px] overflow-hidden border border-[#EAECF0] shrink-0 bg-white relative flex items-center justify-center"
          @click="showImageZoom = true"
        >
          <img
            :src="store.currentClaim.photo_url"
            alt=""
            crossorigin="anonymous"
            class="w-full h-full object-cover"
            :class="claimImgLoaded ? 'opacity-100' : 'opacity-0'"
            @load="onClaimImgLoad"
            @error="claimImgBroken = true"
          />
          <PackageCheck
            v-if="!claimImgLoaded"
            class="w-6 h-6 text-[#2563EB] absolute"
          />
        </button>
        <div
          v-else
          class="w-14 h-12 rounded-[10px] bg-white border border-[#EAECF0] flex items-center justify-center shrink-0"
        >
          <PackageCheck class="w-6 h-6 text-[#2563EB]" />
        </div>
      </div>

      <!-- Synchronous Copy Button -->
      <button
        type="button"
        class="w-full h-11 rounded-[12px] font-bold text-xs flex items-center justify-center gap-1.5 active:scale-[0.99] transition"
        :class="copied ? 'bg-[#2563EB] text-white' : 'bg-[#111827] hover:bg-slate-800 text-white'"
        @click="onCopyVoucherSync"
      >
        <Check v-if="copied" class="w-4 h-4 stroke-[2.5]" />
        <Copy v-else class="w-4 h-4" />
        <span>{{ copied ? t('aiParts.copiedTip') : t('aiParts.copyToSupport') }}</span>
      </button>
    </section>

    <!-- 2. Core AI & Photo Triage Guidance + 3 Quick Bubbles -->
    <section class="ak-card rounded-[16px] p-3.5 space-y-3">
      <p class="text-xs text-[#6B7280] leading-relaxed">
        {{ t('aiParts.introTip') }}
      </p>

      <div class="flex flex-wrap gap-2">
        <button
          v-for="chip in quickBubbles"
          :key="chip.key"
          type="button"
          class="px-3 py-1.5 rounded-[10px] bg-[#F5F6F8] hover:bg-slate-200/70 border border-[#EAECF0] text-xs font-medium text-[#111827] transition active:scale-[0.98]"
          @click="onQuickChip(chip)"
        >
          {{ chip.label }}
        </button>
      </div>

      <!-- Always-Available Fallback CTA: Upload Photo -> Create 4-Char Code -->
      <button
        type="button"
        class="w-full h-11 rounded-[12px] border border-[#EAECF0] bg-[#F5F6F8] hover:bg-slate-100 text-[#111827] font-bold text-xs flex items-center justify-center gap-1.5 active:scale-[0.99] transition"
        @click="openApplyPartCamera()"
      >
        <Ticket class="w-4 h-4 text-[#2563EB] shrink-0" />
        <span>
          {{
            store.currentClaim
              ? t('aiParts.fallbackReapplyBtn')
              : t('aiParts.fallbackIssueBtn')
          }}
        </span>
      </button>
    </section>

    <!-- 3. Conversation / Photo Triage Stream -->
    <div v-if="messages.length" class="space-y-2.5">
      <div
        v-for="msg in messages"
        :key="msg.id"
        class="ak-card rounded-[14px] p-3 text-xs leading-relaxed space-y-2"
        :class="msg.role === 'user' ? 'bg-[#111827]! text-white border-[#111827]!' : ''"
      >
        <div
          v-if="msg.role === 'assistant'"
          class="flex items-center justify-between text-[10px] font-mono uppercase tracking-wider text-[#6B7280]"
        >
          <span>{{ msg.tag || 'AI ASSISTANT' }}</span>
        </div>

        <div
          v-if="msg.hazard"
          class="p-2.5 rounded-[10px] bg-red-50 border border-red-200 text-red-800 space-y-2 font-medium"
        >
          <div class="flex items-start gap-2">
            <AlertTriangle class="w-4 h-4 shrink-0 mt-0.5 text-red-600" />
            <span>{{ msg.text }}</span>
          </div>
          <div
            v-if="msg.emergencyContact && (msg.emergencyContact.phone || msg.emergencyContact.email)"
            class="px-2.5 py-2 rounded-[8px] bg-white/90 border border-red-200 text-[11px] text-[#111827]"
          >
            <div class="font-bold">{{ msg.emergencyContact.label || '官方售后技术专线' }}</div>
            <div class="font-mono text-red-700 mt-0.5">
              {{ msg.emergencyContact.phone || msg.emergencyContact.email }}
            </div>
          </div>
        </div>

        <p v-else class="whitespace-pre-line" :class="msg.role === 'user' ? 'text-white font-medium' : 'text-[#111827]'">
          {{ msg.text }}
        </p>

        <!-- Engine 2: Clickable Deterministic Jump Card -->
        <button
          v-if="msg.role === 'assistant' && !msg.hazard && msg.matchedCard"
          type="button"
          class="w-full p-2.5 rounded-[12px] bg-[#F5F6F8] hover:bg-white border border-[#EAECF0] hover:border-[#2563EB] text-left flex items-center gap-2.5 transition active:scale-[0.99]"
          @click="openMatchedCard(msg.matchedCard)"
        >
          <div class="w-9 h-9 rounded-[10px] bg-white border border-[#EAECF0] flex items-center justify-center shrink-0">
            <Wrench v-if="msg.matchedCard.card_type === 'install_step'" class="w-4 h-4 text-[#2563EB]" />
            <RotateCcw v-else-if="msg.matchedCard.card_type === 'daily_operation'" class="w-4 h-4 text-[#2563EB]" />
            <AlertCircle v-else-if="msg.matchedCard.card_type === 'fault_card'" class="w-4 h-4 text-[#D97706]" />
            <PackageCheck v-else class="w-4 h-4 text-[#2563EB]" />
          </div>
          <div class="flex-1 min-w-0">
            <div class="flex items-center gap-1.5">
              <span
                v-if="msg.matchedCard.badge"
                class="px-1.5 py-0.5 rounded bg-[#111827] text-white font-mono text-[10px] font-bold shrink-0"
              >
                {{ msg.matchedCard.badge }}
              </span>
              <span class="text-xs font-bold text-[#111827] truncate">{{ msg.matchedCard.title }}</span>
            </div>
            <div class="text-[11px] text-[#6B7280] truncate mt-0.5">
              {{ msg.matchedCard.summary }}
            </div>
          </div>
          <div class="shrink-0 text-[11px] font-semibold text-[#2563EB] flex items-center gap-0.5">
            <span>{{ matchedCardActionLabel(msg.matchedCard) }}</span>
            <ChevronRight class="w-3.5 h-3.5" />
          </div>
        </button>

        <div v-if="msg.imageUrl" class="flex items-center gap-2.5 pt-1">
          <img
            :src="msg.imageUrl"
            alt=""
            crossorigin="anonymous"
            class="w-16 h-12 rounded-[10px] object-cover border border-[#EAECF0] bg-slate-100 shrink-0"
          />
          <div v-if="msg.verdict" class="text-[11px] font-mono text-[#2563EB] font-semibold">
            {{ msg.verdict }}
          </div>
        </div>

        <!-- Lightweight Escalation Action on Every Assistant Reply -->
        <div v-if="msg.role === 'assistant'" class="pt-1 border-t border-[#EAECF0]">
          <button
            type="button"
            class="text-[11px] font-semibold text-[#2563EB] hover:text-blue-700 inline-flex items-center gap-1"
            @click="openApplyPartCamera()"
          >
            <Camera class="w-3.5 h-3.5" />
            <span>{{ t('aiParts.unresolvedApplyBtn') }}</span>
            <ChevronRight class="w-3 h-3" />
          </button>
        </div>
      </div>
    </div>

    <div v-if="actionError" class="p-3 rounded-[12px] bg-red-50 border border-red-200 text-xs text-red-800 font-medium">
      {{ actionError }}
    </div>

    <div ref="chatBottomRef" class="h-1" />

    <!-- 4. Fixed Bottom Input Bar -->
    <div class="fixed bottom-[calc(56px+env(safe-area-inset-bottom))] inset-x-0 z-20 flex justify-center pointer-events-none">
      <div class="w-full max-w-[430px] bg-white border-t border-[#EAECF0] px-3 py-2 flex items-center gap-2 pointer-events-auto">
        <button
          type="button"
          :aria-label="t('aiParts.photoBtn')"
          class="w-10 h-10 rounded-[10px] border border-[#EAECF0] bg-[#F5F6F8] hover:bg-slate-100 text-[#111827] flex items-center justify-center shrink-0 transition"
          @click="openApplyPartCamera()"
        >
          <Camera class="w-4.5 h-4.5 text-[#2563EB]" />
        </button>

        <input
          v-model="inputText"
          type="text"
          :placeholder="t('aiParts.inputPlaceholder')"
          class="flex-1 min-w-0 h-10 px-3 rounded-[10px] bg-[#F5F6F8] border border-[#EAECF0] text-xs text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:bg-white focus:border-[#111827] transition"
          @keyup.enter="sendQuestion(inputText)"
        />

        <button
          type="button"
          :disabled="asking || !inputText.trim()"
          class="h-10 px-3.5 rounded-[10px] bg-[#111827] hover:bg-slate-800 text-white text-xs font-bold shrink-0 disabled:opacity-40 transition"
          @click="sendQuestion(inputText)"
        >
          {{ asking ? '...' : t('aiParts.sendBtn') }}
        </button>
      </div>
    </div>

    <!-- Proof Image Fullscreen Preview Modal -->
    <van-popup
      v-model:show="showImageZoom"
      teleport="body"
      round
      class="max-w-[400px] w-[90%]"
    >
      <div class="p-3 bg-white space-y-2.5">
        <div class="flex items-center justify-between">
          <span class="text-xs font-bold text-[#111827]">
            {{ store.lang === 'zh' ? '现场实拍凭证图' : 'Uploaded Proof Photo' }}
          </span>
          <button
            type="button"
            aria-label="Close preview"
            class="w-7 h-7 rounded-lg bg-[#F5F6F8] text-[#6B7280] flex items-center justify-center"
            @click="showImageZoom = false"
          >
            <X class="w-4 h-4" />
          </button>
        </div>
        <img
          v-if="store.currentClaim?.photo_url"
          :src="store.currentClaim.photo_url"
          alt=""
          crossorigin="anonymous"
          class="w-full max-h-[65vh] object-contain rounded-[12px] bg-slate-100"
        />
      </div>
    </van-popup>

    <GuidedCameraModal
      v-model:show="showCamera"
      step-id="__UNBOXING__"
      :spare-sku-hint="cameraSpareSku"
      :is-unboxing="true"
      @claimed="onClaimCreated"
    />
  </div>
</template>

<script setup lang="ts">
import {
  AlertCircle,
  AlertTriangle,
  Camera,
  Check,
  ChevronRight,
  Copy,
  PackageCheck,
  RotateCcw,
  Ticket,
  Wrench,
  X,
} from 'lucide-vue-next'
import { showToast } from 'vant'
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import GuidedCameraModal from '../components/GuidedCameraModal.vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { H5ClaimTicket, H5MatchedCard } from '../types/guide'
import { apiH5AiAssist } from '../utils/api'
import { copyTextSync, formatSupportCopyScript } from '../utils/syncCopy'

interface ChatItem {
  id: string
  role: 'user' | 'assistant'
  text: string
  tag?: string
  hazard?: boolean
  imageUrl?: string
  verdict?: string
  matchedCard?: H5MatchedCard | null
  emergencyContact?: Record<string, string> | null
}

const { t } = useI18n()
const store = useGuideStore()
const route = useRoute()
const router = useRouter()

const copied = ref(false)
const inputText = ref('')
const asking = ref(false)
const actionError = ref('')
const showCamera = ref(false)
const cameraSpareSku = ref<string | null>(null)
const showImageZoom = ref(false)
const messages = ref<ChatItem[]>([])
const chatBottomRef = ref<HTMLElement | null>(null)

const claimImgLoaded = ref(false)
const claimImgBroken = ref(false)

watch(
  () => store.currentClaim?.photo_url,
  () => {
    claimImgLoaded.value = false
    claimImgBroken.value = false
  },
)

onMounted(() => {
  if (store.currentClaim?.code) {
    store.syncClaimStatus()
  }
})

const isClaimVerified = computed(() => store.currentClaim?.status === 'VERIFIED')

const hasUsablePhoto = computed(() => {
  const url = store.currentClaim?.photo_url
  return Boolean(url && !claimImgBroken.value)
})

const quickBubbles = computed(() => [
  { key: 'code', label: t('aiParts.quickChip1'), prompt: t('aiParts.quickChip1') },
  { key: 'power', label: t('aiParts.quickChip2'), prompt: t('aiParts.quickChip2') },
  { key: 'missing', label: t('aiParts.quickChip3'), prompt: t('aiParts.quickChip3'), missingFlow: true },
])

const defaultStepId = computed(
  () => store.activeBatch?.content.steps[0]?.step_id || '__UNBOXING__',
)

async function scrollToBottom() {
  await nextTick()
  chatBottomRef.value?.scrollIntoView({ behavior: 'smooth', block: 'end' })
}

function onClaimImgLoad(e: Event) {
  const img = e.target as HTMLImageElement
  if (!img.naturalWidth || !img.naturalHeight) {
    claimImgBroken.value = true
    return
  }
  claimImgLoaded.value = true
}

function contextQuery(extra?: Record<string, string>) {
  const q: Record<string, string> = { ...(extra || {}) }
  if (route.query.demo === '1') q.demo = '1'
  if (route.query.preview === '1') q.preview = '1'
  return q
}

function openFullVoucher() {
  if (!store.product) return
  router.push({
    path: `/s/${store.product.short_code}/voucher`,
    query: contextQuery(store.currentClaim ? { code: store.currentClaim.code } : undefined),
  })
}

// Strictly synchronous copy handler for iOS Safari / WeChat compatibility
function onCopyVoucherSync() {
  if (!store.currentClaim || !store.product) return
  const modelName = store.tText(store.product.product_name) || store.product.model_code
  const script = formatSupportCopyScript(store.currentClaim, modelName, store.lang)
  copyTextSync(script)
  copied.value = true
  showToast({ message: t('aiParts.copiedToast'), duration: 2600 })
  window.setTimeout(() => {
    copied.value = false
  }, 3200)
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
    actionError.value = store.lang === 'zh' ? '网络繁忙，请稍后再试或直接拍照留证。' : 'Network busy, please retry.'
  } finally {
    asking.value = false
  }
}

async function onQuickChip(chip: { prompt: string; missingFlow?: boolean }) {
  if (chip.missingFlow) {
    messages.value.push({ id: `u_${Date.now()}`, role: 'user', text: chip.prompt })
    messages.value.push({
      id: `a_${Date.now() + 1}`,
      role: 'assistant',
      tag: 'PARTS SUPPORT',
      text: t('aiParts.missingAutoReply'),
    })
    await scrollToBottom()
    return
  }
  await sendQuestion(chip.prompt)
}

function matchedCardActionLabel(card: H5MatchedCard): string {
  if (card.card_type === 'spare_claim') {
    return store.lang === 'zh' ? '去申请' : store.lang === 'de' ? 'Foto' : 'Apply'
  }
  if (card.card_type === 'fault_card') {
    return store.lang === 'zh' ? '去排查' : store.lang === 'de' ? 'Prüfen' : 'Check'
  }
  return store.lang === 'zh' ? '直达步骤' : store.lang === 'de' ? 'Öffnen' : 'Open'
}

function openMatchedCard(card: H5MatchedCard) {
  if (!store.product) return
  if (card.card_type === 'spare_claim') {
    openApplyPartCamera(card.card_id !== '__SPARE__' ? card.card_id : null)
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

function openApplyPartCamera(spareSku?: string | null) {
  actionError.value = ''
  cameraSpareSku.value = spareSku || null
  showCamera.value = true
}

async function onClaimCreated(claim: H5ClaimTicket) {
  store.setCurrentClaim(claim)
  messages.value.push({
    id: `p_${Date.now()}`,
    role: 'assistant',
    tag: 'CLAIM CREATED',
    text:
      store.lang === 'zh'
        ? `已生成 4 位补发口令【${claim.code}】（配件：${claim.part_name}），请点击上方卡片复制发送给原店铺客服核销。`
        : `Support code [${claim.code}] issued for ${claim.part_name}. Copy from the card above and send to your seller chat.`,
    imageUrl: claim.photo_url,
    verdict: `${claim.code} · ${claim.status}`,
  })
  await scrollToBottom()
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
</script>
