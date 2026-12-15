<template>
  <div v-if="store.product && store.activeBatch" class="p-3.5 space-y-3 flex-1 flex flex-col">
    <!-- 1. Official Product Visual & Anti-Return Reassurance Hero Card -->
    <section class="ak-card rounded-2xl overflow-hidden">
      <!-- Top Trust Promise Strip -->
      <div class="bg-emerald-50/90 border-b border-emerald-200/70 px-3.5 py-2 flex items-center gap-2">
        <ShieldCheck class="w-3.5 h-3.5 text-emerald-700 shrink-0" />
        <span class="text-[11px] font-semibold text-emerald-950 leading-tight">
          {{ t('landing.heroPromise') }}
        </span>
      </div>

      <!-- Product Visual + Active Connector Version Row -->
      <div class="p-3.5 flex items-center gap-3.5">
        <HardwarePartVisual
          mode="hero"
          :short-code="store.product.short_code"
          :img-url="store.activeBatch.batch_thumb_url"
          class="w-24 h-20 rounded-xl border border-slate-200/80 shrink-0"
        />

        <div class="flex-1 min-w-0 space-y-2">
          <div class="space-y-0.5">
            <div class="flex items-center gap-1.5">
              <span class="text-[10px] font-bold uppercase tracking-wide text-blue-700 bg-blue-50 border border-blue-200/70 px-1.5 py-0.5 rounded">
                {{ t('landing.heroBadge') }}
              </span>
            </div>
            <div class="text-xs font-semibold text-slate-700 truncate pt-0.5">
              {{ store.tText(store.activeBatch.batch_label_i18n) }}
            </div>
          </div>

          <!-- Inline Batch Switcher Trigger when multiple connector batches exist -->
          <button
            v-if="store.product.batches.length > 1"
            type="button"
            class="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-100 hover:bg-slate-200/80 border border-slate-200 text-[11px] font-semibold text-slate-800 transition"
            @click="showBatchModal = true"
          >
            <Layers class="w-3.5 h-3.5 text-blue-600 shrink-0" />
            <span>{{ t('landing.batchBtn') }} ({{ store.product.batches.length }})</span>
          </button>

          <div v-else class="flex flex-wrap gap-1.5 text-[10px] font-medium text-slate-500">
            <span class="px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200/80">
              {{ store.lang === 'zh' ? '10秒分步图解' : store.lang === 'de' ? 'Schritt-Skizzen' : 'Visual Steps' }}
            </span>
            <span class="px-1.5 py-0.5 rounded bg-slate-100 border border-slate-200/80">
              {{ store.lang === 'zh' ? '拍照防漏自检' : store.lang === 'de' ? 'Foto-Prüfung' : 'Photo Fit Check' }}
            </span>
          </div>
        </div>
      </div>
    </section>

    <!-- Continuity Alerts: Saved 4-Char Dispatch Code or 7-Day Step Bookmark -->
    <div
      v-if="store.currentVoucher"
      class="bg-blue-600 text-white rounded-2xl px-3.5 py-2.5 flex items-center justify-between gap-2.5 shadow-xs"
    >
      <div class="flex items-center gap-2 min-w-0">
        <Ticket class="w-4 h-4 text-amber-300 shrink-0" />
        <div class="min-w-0">
          <div class="text-[11px] text-blue-100 leading-tight">
            {{
              store.lang === 'zh'
                ? '已生成免费补发核销口令'
                : store.lang === 'de'
                  ? 'Gespeicherter Service-Code'
                  : 'Active Part Support Code'
            }}
          </div>
          <div class="text-sm font-mono font-black tracking-widest">{{ store.currentVoucher.voucher_no }}</div>
        </div>
      </div>
      <button
        type="button"
        class="shrink-0 px-3 py-1.5 rounded-xl bg-white text-blue-700 text-xs font-bold shadow-xs"
        @click="pushSub('/voucher')"
      >
        {{ store.lang === 'zh' ? '复制发客服' : store.lang === 'de' ? 'Öffnen' : 'Open Code' }}
      </button>
    </div>

    <div
      v-if="store.savedProgress"
      class="bg-amber-50 border border-amber-300/80 rounded-2xl px-3.5 py-2.5 flex items-center justify-between gap-2"
    >
      <div class="flex items-center gap-2 text-xs font-bold text-amber-950 min-w-0">
        <Clock class="w-4 h-4 text-amber-600 shrink-0" />
        <span class="truncate">{{ t('landing.resumeTitle', { step: store.savedProgress.stepNum }) }}</span>
      </div>
      <button
        type="button"
        class="shrink-0 px-3 py-1.5 rounded-xl bg-slate-900 text-white text-xs font-bold flex items-center gap-1"
        @click="resumeSaved"
      >
        <span>{{ t('landing.resumeBtn') }}</span>
        <ArrowRight class="w-3.5 h-3.5" />
      </button>
    </div>

    <!-- Degraded Mode Transparent Notice -->
    <div
      v-if="store.product.mode !== 'FULL_AI'"
      class="bg-slate-200/70 border border-slate-300/70 rounded-xl px-3 py-2 text-[11px] text-slate-600 flex items-center justify-between gap-2"
    >
      <span>
        {{
          store.product.mode === 'EXPIRED_BASIC_TEXT'
            ? (store.lang === 'zh' ? '基础图文保障模式（核心装机与故障卡永久可读）' : 'Basic Manual Guarantee Mode')
            : (store.lang === 'zh' ? '官方人工优先核验模式已就绪' : 'Priority Manual Review Mode')
        }}
      </span>
    </div>

    <!-- 2. PRIMARY CONVERSION TRACK A: First-Time Setup Wizard -->
    <button
      type="button"
      class="w-full rounded-2xl bg-slate-900 hover:bg-slate-800 text-white text-left p-4 space-y-3 shadow-md active:scale-[0.99] transition"
      @click="openScene('unboxing')"
    >
      <div class="flex items-start justify-between gap-3">
        <div class="flex items-center gap-2.5 min-w-0">
          <div class="w-10 h-10 rounded-xl bg-amber-400/15 border border-amber-400/30 flex items-center justify-center shrink-0">
            <Wrench class="w-5 h-5 text-amber-400" />
          </div>
          <div class="min-w-0">
            <div class="text-[16px] font-bold tracking-tight text-white">{{ t('landing.sceneInstall') }}</div>
            <div class="text-[11px] font-mono text-amber-300 mt-0.5">
              {{ t('landing.metaInfo', { count: installCount, mins: Math.max(2, installCount + 1) }) }}
            </div>
          </div>
        </div>
        <span class="shrink-0 inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-amber-400 text-slate-950 text-xs font-extrabold shadow-xs">
          <span>{{ store.lang === 'zh' ? '去安装' : store.lang === 'de' ? 'Start' : 'Start' }}</span>
          <ArrowRight class="w-3.5 h-3.5 stroke-[2.5]" />
        </span>
      </div>

      <!-- 3-Stage Visual Momentum Preview -->
      <div class="grid grid-cols-3 gap-1.5 pt-0.5 text-[11px] text-slate-300">
        <div class="bg-white/8 rounded-lg px-2 py-1.5 truncate">
          <span class="text-amber-400 font-mono font-bold mr-1">01</span>
          <span>{{ store.lang === 'zh' ? '核对配件' : store.lang === 'de' ? 'Teile' : 'Parts Fit' }}</span>
        </div>
        <div class="bg-white/8 rounded-lg px-2 py-1.5 truncate">
          <span class="text-amber-400 font-mono font-bold mr-1">02</span>
          <span>{{ store.lang === 'zh' ? '图解带练' : store.lang === 'de' ? 'Schritte' : 'Step Guide' }}</span>
        </div>
        <div class="bg-white/8 rounded-lg px-2 py-1.5 truncate">
          <span class="text-amber-400 font-mono font-bold mr-1">03</span>
          <span>{{ store.lang === 'zh' ? '拍照验漏' : store.lang === 'de' ? 'Foto-Check' : 'Fit Check' }}</span>
        </div>
      </div>
    </button>

    <!-- 3. PRIMARY CONVERSION TRACK B: Zero-Typing Symptom & Error-Code Fast Rescue Hub -->
    <section class="ak-card rounded-2xl p-3.5 space-y-3">
      <div class="flex items-start justify-between gap-2">
        <div>
          <div class="flex items-center gap-1.5">
            <span class="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
            <h2 class="text-sm font-bold text-slate-900">{{ t('landing.rescueTitle') }}</h2>
          </div>
          <p class="text-[11px] text-slate-500 mt-0.5 leading-snug">{{ t('landing.rescueSub') }}</p>
        </div>
        <button
          type="button"
          class="shrink-0 text-[11px] font-semibold text-blue-700 hover:text-blue-800 flex items-center gap-0.5 pt-0.5"
          @click="openScene('faults')"
        >
          <span>{{ t('landing.viewAllFaults') }}</span>
          <ChevronRight class="w-3.5 h-3.5" />
        </button>
      </div>

      <!-- Compact Instant Error / Keyword Filter -->
      <div class="relative">
        <Search class="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5 pointer-events-none" />
        <input
          v-model="searchQuery"
          type="text"
          :placeholder="t('landing.searchPlaceholder')"
          class="w-full pl-8.5 pr-7 py-2 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-900 placeholder:text-slate-400 focus:outline-none focus:bg-white focus:border-slate-900 transition"
        />
        <button
          v-if="searchQuery"
          type="button"
          class="absolute right-2.5 top-2 text-slate-400 hover:text-slate-700 text-xs font-bold"
          @click="searchQuery = ''"
        >
          ×
        </button>
      </div>

      <!-- 1-Tap Direct Hardware Symptom Cards (Eliminates Guesswork & Typing!) -->
      <div class="space-y-2">
        <button
          v-for="fc in visibleFaults"
          :key="fc.fault_id"
          type="button"
          class="w-full p-2.5 rounded-xl border border-slate-200/90 bg-slate-50/60 hover:bg-white hover:border-slate-400 active:scale-[0.99] transition text-left flex items-center gap-2.5"
          @click="goFault(fc.fault_id)"
        >
          <div class="w-14 h-11 rounded-lg bg-slate-900 flex flex-col items-center justify-center shrink-0 border border-slate-800">
            <span class="w-2.5 h-2.5 rounded-full" :class="ledClass(fc.led_anim_type)" />
            <span class="text-[10px] font-mono font-bold text-slate-200 mt-1 leading-none">{{ fc.error_code }}</span>
          </div>
          <div class="flex-1 min-w-0">
            <div class="text-xs font-bold text-slate-900 truncate">{{ store.tText(fc.symptom_title) }}</div>
            <div class="text-[11px] text-slate-500 truncate mt-0.5">{{ store.tText(fc.symptom_desc) }}</div>
          </div>
          <span class="shrink-0 text-[11px] font-semibold text-blue-700 bg-blue-50 border border-blue-200/70 px-2 py-1 rounded-lg">
            {{ store.lang === 'zh' ? '秒查' : store.lang === 'de' ? 'Lösen' : 'Fix' }}
          </span>
        </button>

        <div
          v-if="searchQuery.trim() && !visibleFaults.length"
          class="p-3 rounded-xl bg-slate-50 border border-slate-200 text-center space-y-2"
        >
          <div class="text-xs text-slate-600">
            {{ store.lang === 'zh' ? '未匹配到该报错码，可直接拍照生成售后诊断凭证' : 'No matching code — snap a photo for direct support' }}
          </div>
          <button
            type="button"
            class="px-3 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-semibold"
            @click="openScene('faults')"
          >
            {{ store.lang === 'zh' ? '进入人工/拍照排障通道' : 'Open Photo Triage' }}
          </button>
        </div>

        <!-- 1-Tap Missing / Broken Part Free Replacement Shortcut -->
        <button
          type="button"
          class="w-full p-2.5 rounded-xl border border-amber-200/90 bg-amber-50/60 hover:bg-amber-50 active:scale-[0.99] transition text-left flex items-center justify-between gap-2.5"
          @click="goMissingClaim"
        >
          <div class="flex items-center gap-2.5 min-w-0">
            <div class="w-9 h-9 rounded-lg bg-amber-100 border border-amber-300/60 flex items-center justify-center shrink-0">
              <PackageCheck class="w-4 h-4 text-amber-800" />
            </div>
            <div class="min-w-0">
              <div class="text-xs font-bold text-amber-950 truncate">{{ t('landing.missingQuickTitle') }}</div>
              <div class="text-[11px] text-amber-800/90 truncate">{{ t('landing.missingQuickSub') }}</div>
            </div>
          </div>
          <ChevronRight class="w-4 h-4 text-amber-700 shrink-0" />
        </button>
      </div>
    </section>

    <!-- 4. Secondary Care & Official Support Row -->
    <button
      type="button"
      class="w-full ak-card rounded-2xl p-3.5 text-left flex items-center justify-between gap-3 hover:border-slate-400 active:scale-[0.99] transition"
      @click="openScene('daily_operation')"
    >
      <div class="flex items-center gap-3 min-w-0">
        <div class="w-9 h-9 rounded-xl bg-emerald-50 border border-emerald-200/80 flex items-center justify-center shrink-0">
          <RefreshCw class="w-4 h-4 text-emerald-700" />
        </div>
        <div class="min-w-0">
          <div class="text-xs font-bold text-slate-900">{{ t('landing.sceneOps') }}</div>
          <div class="text-[11px] text-slate-500 truncate mt-0.5">{{ t('landing.sceneOpsSub') }}</div>
        </div>
      </div>
      <span class="shrink-0 text-[10px] font-mono font-semibold text-emerald-700 bg-emerald-50 px-2 py-1 rounded-lg border border-emerald-200/70">
        {{ t('landing.metaInfo', { count: opsCount, mins: 2 }) }}
      </span>
    </button>

    <div class="mt-auto">
      <LegalFooter />
    </div>

    <BatchSelectModal v-model:show="showBatchModal" />
  </div>
</template>

<script setup lang="ts">
import {
  ArrowRight,
  ChevronRight,
  Clock,
  Layers,
  PackageCheck,
  RefreshCw,
  Search,
  ShieldCheck,
  Ticket,
  Wrench,
} from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import BatchSelectModal from '../components/BatchSelectModal.vue'
import HardwarePartVisual from '../components/HardwarePartVisual.vue'
import LegalFooter from '../components/LegalFooter.vue'
import { useGuideStore } from '../stores/useGuideStore'
import { trackEvent } from '../utils/telemetryQueue'

const { t } = useI18n()
const store = useGuideStore()
const route = useRoute()
const router = useRouter()
const searchQuery = ref('')
const showBatchModal = ref(false)

const installCount = computed(() => store.stepsForScene('unboxing_install').length)
const opsCount = computed(() => store.stepsForScene('daily_operation').length)

const visibleFaults = computed(() => {
  const all = store.activeBatch?.content.fault_cards || []
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return all
  return all.filter((fc) => {
    const title = store.tText(fc.symptom_title).toLowerCase()
    const desc = store.tText(fc.symptom_desc).toLowerCase()
    return fc.error_code.toLowerCase().includes(q) || title.includes(q) || desc.includes(q)
  })
})

function contextQuery(extra?: Record<string, string>) {
  const q: Record<string, string> = { ...(extra || {}) }
  if (route.query.demo === '1') q.demo = '1'
  if (route.query.preview === '1') q.preview = '1'
  return q
}

function pushSub(subPath: string, extra?: Record<string, string>) {
  if (!store.product) return
  router.push({
    path: `/s/${store.product.short_code}${subPath}`,
    query: contextQuery(extra),
  })
}

function ledClass(animType: string) {
  if (animType === 'red_fast_blink_3') return 'led-red-fast-3'
  if (animType === 'red_green_alt') return 'led-red-green-alt'
  return 'led-red-solid'
}

function openScene(target: 'unboxing' | 'daily_operation' | 'faults') {
  if (!store.product) return
  if (target === 'unboxing') {
    trackEvent('unboxing_install', 'SCENE_SELECT')
    pushSub('/unboxing')
  } else if (target === 'daily_operation') {
    trackEvent('daily_operation', 'SCENE_SELECT')
    pushSub('/steps/daily_operation')
  } else {
    trackEvent('fault_diagnosis', 'SCENE_SELECT')
    pushSub('/faults')
  }
}

function goFault(faultId: string) {
  trackEvent('fault_diagnosis', 'SCENE_SELECT')
  pushSub('/faults', { fault: faultId })
}

function goMissingClaim() {
  trackEvent('unboxing_install', 'SCENE_SELECT')
  pushSub('/unboxing', { claim: '1' })
}

function resumeSaved() {
  if (!store.product || !store.savedProgress) return
  pushSub('/steps/unboxing_install', { step: store.savedProgress.stepId })
}
</script>
