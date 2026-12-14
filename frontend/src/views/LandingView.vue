<template>
  <div v-if="store.product && store.activeBatch" class="p-4 space-y-4 flex-1 flex flex-col">
    <!-- Quick Fault & Error-Code Search -->
    <div class="relative">
      <Search class="w-4 h-4 text-zinc-400 absolute left-3.5 top-3.5 pointer-events-none" />
      <input
        v-model="searchQuery"
        type="text"
        :placeholder="t('landing.searchPlaceholder')"
        class="w-full pl-10 pr-3.5 py-2.5 rounded-xl bg-white border border-stone-200 text-sm text-zinc-900 placeholder:text-zinc-400 focus:outline-none focus:border-zinc-900 transition"
      />

      <div
        v-if="searchQuery.trim() && matchedFaults.length"
        class="mt-1.5 bg-white rounded-xl border border-stone-200 shadow-lg divide-y divide-stone-100 overflow-hidden"
      >
        <button
          v-for="fc in matchedFaults"
          :key="fc.fault_id"
          type="button"
          class="w-full px-3.5 py-2.5 text-left hover:bg-stone-50 flex items-center justify-between gap-2.5"
          @click="goFault(fc.fault_id)"
        >
          <span class="text-[11px] font-mono font-bold text-red-700 bg-red-50 border border-red-200/70 px-1.5 py-0.5 rounded">
            {{ fc.error_code }}
          </span>
          <span class="flex-1 text-xs font-medium text-zinc-800 truncate">{{ store.tText(fc.symptom_title) }}</span>
          <ChevronRight class="w-4 h-4 text-zinc-400 shrink-0" />
        </button>
      </div>
    </div>

    <!-- Hardware Revision / Connector Batch Selector -->
    <div
      v-if="store.product.batches.length > 1"
      class="flex items-center justify-between gap-2.5 bg-white px-3.5 py-2.5 rounded-xl border border-stone-200"
    >
      <div class="flex items-center gap-2.5 min-w-0">
        <img
          :src="store.activeBatch.batch_thumb_url"
          alt=""
          class="w-10 h-7 rounded-md object-cover border border-stone-200 bg-stone-100 shrink-0"
        />
        <div class="min-w-0">
          <div class="text-[10px] font-mono uppercase tracking-wider text-zinc-400">
            {{ store.activeBatch.batch_code }}
          </div>
          <div class="text-xs font-semibold text-zinc-800 truncate">
            {{ store.tText(store.activeBatch.batch_label_i18n) }}
          </div>
        </div>
      </div>
      <button
        type="button"
        class="shrink-0 inline-flex items-center gap-1 text-xs font-semibold text-zinc-800 bg-stone-100 hover:bg-stone-200 px-2.5 py-1.5 rounded-lg border border-stone-200"
        @click="showBatchModal = true"
      >
        <Layers class="w-3.5 h-3.5 text-zinc-600" />
        <span>{{ t('landing.batchBtn') }}</span>
      </button>
    </div>

    <!-- 7-Day Session Resume Callout -->
    <div
      v-if="store.savedProgress"
      class="bg-amber-50/90 border border-amber-200 rounded-xl px-3.5 py-2.5 flex items-center justify-between gap-2"
    >
      <div class="flex items-center gap-2 text-xs font-semibold text-amber-950 min-w-0">
        <Clock class="w-4 h-4 text-amber-600 shrink-0" />
        <span class="truncate">{{ t('landing.resumeTitle') }}</span>
      </div>
      <button
        type="button"
        class="shrink-0 px-3 py-1.5 rounded-lg bg-zinc-900 text-white text-xs font-semibold"
        @click="resumeSaved"
      >
        {{ t('landing.resumeBtn', { step: store.savedProgress.stepNum }) }}
      </button>
    </div>

    <!-- Saved 4-Char Support Code Recovery Pill -->
    <div
      v-if="store.currentVoucher"
      class="bg-blue-50/90 border border-blue-200 rounded-xl px-3.5 py-2.5 flex items-center justify-between gap-2"
    >
      <div class="text-xs font-semibold text-blue-950 truncate">
        {{
          store.lang === 'zh'
            ? `已保存 4 位补发口令：${store.currentVoucher.voucher_no}`
            : store.lang === 'de'
              ? `Gespeicherter Service-Code: ${store.currentVoucher.voucher_no}`
              : `Saved Support Code: ${store.currentVoucher.voucher_no}`
        }}
      </div>
      <button
        type="button"
        class="shrink-0 px-3 py-1.5 rounded-lg bg-blue-600 text-white text-xs font-semibold"
        @click="router.push(`/s/${store.product.short_code}/voucher`)"
      >
        {{ store.lang === 'zh' ? '查看凭证' : store.lang === 'de' ? 'Öffnen' : 'View Code' }}
      </button>
    </div>

    <!-- Degraded Mode Transparent Notice (Lite / Expired Basic Text) -->
    <div
      v-if="store.product.mode !== 'FULL_AI'"
      class="bg-stone-100 border border-stone-200 rounded-xl px-3.5 py-2 text-[11px] text-zinc-600 flex items-center justify-between gap-2"
    >
      <span>
        {{
          store.product.mode === 'EXPIRED_BASIC_TEXT'
            ? (store.lang === 'zh' ? '基础图文保障模式（核心装机与故障卡永久可读）' : 'Basic Manual Guarantee Mode')
            : (store.lang === 'zh' ? '人工客服优先核验通道已就绪' : 'Priority Manual Review Mode')
        }}
      </span>
    </div>

    <!-- Primary Intent Modules: Industrial Architectural Hierarchy -->
    <div class="space-y-2.5 pt-0.5">
      <!-- 1. Primary Action: Setup & Unboxing -->
      <button
        type="button"
        class="w-full p-4 rounded-2xl bg-zinc-900 text-white text-left flex items-center justify-between gap-3 active:scale-[0.99] transition shadow-sm"
        @click="openScene('unboxing')"
      >
        <div class="flex items-start gap-3 min-w-0">
          <div class="w-10 h-10 rounded-xl bg-white/10 border border-white/10 flex items-center justify-center shrink-0 mt-0.5">
            <Package class="w-5 h-5 text-amber-400" />
          </div>
          <div class="min-w-0 space-y-1">
            <div class="text-[15px] font-bold tracking-tight">{{ t('landing.sceneInstall') }}</div>
            <p class="text-xs text-zinc-300 leading-snug">{{ t('landing.sceneInstallSub') }}</p>
            <span class="inline-block text-[10px] font-mono uppercase tracking-wide text-amber-300 pt-0.5">
              {{ t('landing.metaInfo', { count: installCount, mins: Math.max(2, installCount + 1) }) }}
            </span>
          </div>
        </div>
        <ChevronRight class="w-5 h-5 text-zinc-400 shrink-0" />
      </button>

      <!-- 2. Operation & Maintenance -->
      <button
        type="button"
        class="w-full p-4 rounded-2xl bg-white border border-stone-200 text-left flex items-center justify-between gap-3 hover:border-zinc-400 active:scale-[0.99] transition"
        @click="openScene('daily_operation')"
      >
        <div class="flex items-start gap-3 min-w-0">
          <div class="w-10 h-10 rounded-xl bg-emerald-50 border border-emerald-200/70 flex items-center justify-center shrink-0 mt-0.5">
            <Settings class="w-5 h-5 text-emerald-700" />
          </div>
          <div class="min-w-0 space-y-1">
            <div class="text-[15px] font-bold text-zinc-900 tracking-tight">{{ t('landing.sceneOps') }}</div>
            <p class="text-xs text-zinc-500 leading-snug">{{ t('landing.sceneOpsSub') }}</p>
            <span class="inline-block text-[10px] font-mono uppercase tracking-wide text-emerald-700 pt-0.5">
              {{ t('landing.metaInfo', { count: opsCount, mins: 2 }) }}
            </span>
          </div>
        </div>
        <ChevronRight class="w-5 h-5 text-zinc-300 shrink-0" />
      </button>

      <!-- 3. Fault Triage & Spare Dispatch -->
      <button
        type="button"
        class="w-full p-4 rounded-2xl bg-white border border-stone-200 text-left flex items-center justify-between gap-3 hover:border-zinc-400 active:scale-[0.99] transition"
        @click="openScene('faults')"
      >
        <div class="flex items-start gap-3 min-w-0">
          <div class="w-10 h-10 rounded-xl bg-amber-50 border border-amber-200/80 flex items-center justify-center shrink-0 mt-0.5">
            <AlertTriangle class="w-5 h-5 text-amber-600" />
          </div>
          <div class="min-w-0 space-y-1">
            <div class="text-[15px] font-bold text-zinc-900 tracking-tight">{{ t('landing.sceneFault') }}</div>
            <p class="text-xs text-zinc-500 leading-snug">{{ t('landing.sceneFaultSub') }}</p>
            <span class="inline-block text-[10px] font-mono uppercase tracking-wide text-amber-700 pt-0.5">
              {{ t('landing.faultMeta', { count: faultCount }) }}
            </span>
          </div>
        </div>
        <ChevronRight class="w-5 h-5 text-zinc-300 shrink-0" />
      </button>
    </div>

    <div class="mt-auto">
      <LegalFooter />
    </div>

    <BatchSelectModal v-model:show="showBatchModal" />
  </div>
</template>

<script setup lang="ts">
import { AlertTriangle, ChevronRight, Clock, Layers, Package, Search, Settings } from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import BatchSelectModal from '../components/BatchSelectModal.vue'
import LegalFooter from '../components/LegalFooter.vue'
import { useGuideStore } from '../stores/useGuideStore'
import { trackEvent } from '../utils/telemetryQueue'

const { t } = useI18n()
const store = useGuideStore()
const router = useRouter()
const searchQuery = ref('')
const showBatchModal = ref(false)

const installCount = computed(() => store.stepsForScene('unboxing_install').length)
const opsCount = computed(() => store.stepsForScene('daily_operation').length)
const faultCount = computed(() => store.activeBatch?.content.fault_cards.length || 0)

const matchedFaults = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  if (!q || !store.activeBatch) return []
  return store.activeBatch.content.fault_cards.filter((fc) => {
    const title = store.tText(fc.symptom_title).toLowerCase()
    const desc = store.tText(fc.symptom_desc).toLowerCase()
    return fc.error_code.toLowerCase().includes(q) || title.includes(q) || desc.includes(q)
  })
})

function openScene(target: 'unboxing' | 'daily_operation' | 'faults') {
  if (!store.product) return
  if (target === 'unboxing') {
    trackEvent('unboxing_install', 'SCENE_SELECT')
    router.push(`/s/${store.product.short_code}/unboxing`)
  } else if (target === 'daily_operation') {
    trackEvent('daily_operation', 'SCENE_SELECT')
    router.push(`/s/${store.product.short_code}/steps/daily_operation`)
  } else {
    trackEvent('fault_diagnosis', 'SCENE_SELECT')
    router.push(`/s/${store.product.short_code}/faults`)
  }
}

function goFault(faultId: string) {
  if (!store.product) return
  router.push(`/s/${store.product.short_code}/faults?fault=${encodeURIComponent(faultId)}`)
}

function resumeSaved() {
  if (!store.product || !store.savedProgress) return
  router.push(
    `/s/${store.product.short_code}/steps/unboxing_install?step=${encodeURIComponent(store.savedProgress.stepId)}`,
  )
}
</script>
