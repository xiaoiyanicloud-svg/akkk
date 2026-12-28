<template>
  <div v-if="store.product && store.activeBatch" class="flex-1 flex flex-col">
    <!-- Layer 1: Edge-to-Edge Device Identity Hero Surface (Directly under Top Bar, No Outer Card) -->
    <section class="bg-white px-4 pt-4 pb-4 border-b border-black/[0.06]">
      <div class="flex items-center gap-3.5">
        <HardwarePartVisual
          mode="hero"
          :short-code="store.product.short_code"
          :img-url="store.activeBatch.batch_thumb_url"
          class="w-[52px] h-[52px] rounded-[12px] border border-black/[0.06] bg-[#F8F9FA] shrink-0"
        />

        <div class="flex-1 min-w-0">
          <h2 class="text-[16px] font-bold tracking-[-0.015em] text-[#111827] leading-snug truncate m-0">
            {{ store.tText(store.product.product_name) }}
          </h2>
          <p class="text-[12px] text-[#6B7280] mt-0.5 leading-snug truncate m-0">
            {{ subtitleText }}
          </p>

          <button
            v-if="store.product.batches.length > 1"
            type="button"
            class="mt-1.5 inline-flex items-center gap-1 text-[11.5px] font-medium text-[#2563EB] active:opacity-70 transition max-w-full"
            @click="showBatchModal = true"
          >
            <span class="truncate">{{ t('landing.batchShortBtn') }} · {{ store.activeBatch.batch_code }}</span>
            <ChevronDown class="w-3 h-3 shrink-0" />
          </button>
        </div>
      </div>
    </section>

    <!-- Degraded Mode Notice (Subtle Hairline Strip) -->
    <div
      v-if="store.product.mode !== 'FULL_AI'"
      class="px-4 py-2 bg-[#F9FAFB] border-b border-black/[0.05] text-[11px] text-[#6B7280]"
    >
      {{
        store.product.mode === 'EXPIRED_BASIC_TEXT'
          ? (store.lang === 'zh' ? '基础图文保障模式（核心装机与故障卡永久可读）' : 'Basic Manual Guarantee Mode')
          : (store.lang === 'zh' ? '官方人工优先核验模式已就绪' : 'Priority Manual Review Mode')
      }}
    </div>

    <!-- Layer 2: Sole High-Contrast Dark Primary Action Focal Card (#111827) -->
    <div class="px-4 pt-4">
      <button
        type="button"
        class="w-full text-left rounded-[14px] bg-[#111827] hover:bg-[#1a2234] active:scale-[0.985] text-white px-4 py-4 flex items-center justify-between gap-3 transition cursor-pointer"
        @click="handleInstallCta"
      >
        <div class="min-w-0 flex-1">
          <template v-if="matchingSavedProgress">
            <div class="text-[11px] text-white/65 font-mono truncate">
              {{ t('landing.sceneInstallShort') }} · {{ t('landing.metaInfo', { count: installCount, mins: installMins }) }}
            </div>
            <div class="mt-1 text-[16px] font-bold tracking-[-0.015em] text-white leading-snug">
              {{ t('landing.continueStep', { step: matchingSavedProgress.stepNum }) }}
            </div>
          </template>
          <template v-else>
            <div class="text-[11px] text-white/65 font-mono">
              {{ t('landing.metaInfo', { count: installCount, mins: installMins }) }}
            </div>
            <div class="mt-1 text-[16px] font-bold tracking-[-0.015em] text-white leading-snug">
              {{ t('landing.sceneInstallShort') }}
            </div>
            <div class="mt-0.5 text-[12px] text-white/75">
              {{ t('landing.startInstall', { mins: installMins }) }}
            </div>
          </template>
        </div>

        <span class="w-8 h-8 rounded-full bg-white/12 flex items-center justify-center shrink-0">
          <ArrowRight class="w-4 h-4 text-white stroke-[2.25]" />
        </span>
      </button>
    </div>

    <!-- Optional V1.0 Published Task Runner Entry (Shown ONLY when a T18 snapshot is live) -->
    <div v-if="publishedReleaseNo !== null" class="px-4 pt-3">
      <button
        type="button"
        class="w-full text-left rounded-[12px] bg-white border border-black/[0.08] px-3.5 py-3 flex items-center justify-between gap-2.5 active:bg-[#F5F6F8] transition cursor-pointer"
        @click="pushSub('/tasks')"
      >
        <div class="min-w-0">
          <div class="text-[13px] font-semibold text-[#111827] truncate">
            {{ store.lang === 'zh' ? '按需求选择标准任务' : 'Guided Tasks' }}
          </div>
          <div class="text-[11px] text-[#6B7280] mt-0.5">
            {{ store.lang === 'zh' ? `正式版 #${publishedReleaseNo} · 无需输入问题` : `Release #${publishedReleaseNo}` }}
          </div>
        </div>
        <ChevronRight class="w-4 h-4 text-[#2563EB] shrink-0" />
      </button>
    </div>

    <!-- Layer 3: Common Errors & Quick Troubleshooting (Grouped List Layer, No Outer White Card) -->
    <section class="px-4 pt-5 pb-3 space-y-2.5 flex-1">
      <h3 class="px-1 text-[12px] font-semibold text-[#6B7280] tracking-wide m-0">
        {{ t('landing.faultQuickTitle') }}
      </h3>

      <!-- Standalone Pure-White Pill Search Bar directly on canvas -->
      <div class="relative">
        <Search class="w-4 h-4 text-[#9CA3AF] absolute left-3.5 top-1/2 -translate-y-1/2 pointer-events-none" />
        <input
          v-model="searchQuery"
          type="text"
          :placeholder="dynamicSearchPlaceholder"
          class="w-full h-10 pl-10 pr-8 rounded-full bg-white border border-black/[0.07] text-[13px] text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:border-[#111827]/40 transition"
        />
        <button
          v-if="searchQuery"
          type="button"
          aria-label="Clear search"
          class="absolute right-3 top-1/2 -translate-y-1/2 text-[#9CA3AF] hover:text-[#111827] text-sm font-bold leading-none"
          @click="searchQuery = ''"
        >
          ×
        </button>
      </div>

      <!-- iOS Inset Grouped List (Refined LED dot + Light Monospace Error Code) -->
      <div
        v-if="visibleFaults.length"
        class="ak-grouped-list overflow-hidden divide-y divide-[#F1F3F5]"
      >
        <button
          v-for="fc in visibleFaults"
          :key="fc.fault_id"
          type="button"
          class="w-full px-3.5 py-3 text-left flex items-center gap-3 active:bg-[#F5F6F8] transition cursor-pointer"
          @click="goFault(fc.fault_id)"
        >
          <div class="w-[56px] shrink-0 flex items-center gap-1.5">
            <span class="w-2 h-2 rounded-full shrink-0" :class="ledClass(fc.led_anim_type)" />
            <span class="text-[11.5px] font-mono font-semibold text-[#374151] tracking-tight truncate">
              {{ fc.error_code }}
            </span>
          </div>

          <div class="flex-1 min-w-0">
            <div class="text-[13.5px] font-semibold text-[#111827] leading-snug truncate">
              {{ store.tText(fc.symptom_title) }}
            </div>
            <div class="text-[11.5px] text-[#6B7280] truncate mt-0.5">
              {{ store.tText(fc.symptom_desc) }}
            </div>
          </div>

          <ChevronRight class="w-4 h-4 text-[#C4C9D2] shrink-0" />
        </button>
      </div>

      <!-- Unmatched Query -> Redirect to Tab 2 AI Assistant / Tab 3 Parts -->
      <div
        v-else-if="searchQuery.trim()"
        class="ak-grouped-list p-4 text-center space-y-2.5"
      >
        <div class="text-xs text-[#6B7280]">
          {{ store.lang === 'zh' ? '未匹配到该报错码，可去 AI 助手提问或前往补件拍照' : 'No matching code — ask AI Assistant or claim a spare part' }}
        </div>
        <div class="flex justify-center gap-2">
          <button
            type="button"
            class="px-3.5 py-2 rounded-[10px] bg-[#111827] text-white text-xs font-semibold"
            @click="pushSub('/ai')"
          >
            {{ store.lang === 'zh' ? '去「AI助手」提问' : 'Ask AI Assistant' }}
          </button>
          <button
            type="button"
            class="px-3.5 py-2 rounded-[10px] bg-white border border-black/[0.08] text-[#111827] text-xs font-semibold"
            @click="pushSub('/parts')"
          >
            {{ store.lang === 'zh' ? '去「补件」拍照' : 'Claim Part' }}
          </button>
        </div>
      </div>

      <!-- Lightweight View All Faults Text Link -->
      <div class="pt-0.5 text-center">
        <button
          type="button"
          class="inline-flex items-center gap-0.5 py-1.5 px-3 text-[12px] font-medium text-[#2563EB] active:opacity-70 transition"
          @click="openScene('faults')"
        >
          <span>{{ t('landing.viewAllFaults') }}</span>
          <ChevronRight class="w-3.5 h-3.5" />
        </button>
      </div>
    </section>

    <BatchSelectModal v-model:show="showBatchModal" />
  </div>
</template>

<script setup lang="ts">
import { ArrowRight, ChevronDown, ChevronRight, Search } from 'lucide-vue-next'
import { computed, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import BatchSelectModal from '../components/BatchSelectModal.vue'
import HardwarePartVisual from '../components/HardwarePartVisual.vue'
import { useGuideStore } from '../stores/useGuideStore'
import { apiGetPublishedModel } from '../utils/api'

const { t } = useI18n()
const store = useGuideStore()
const route = useRoute()
const router = useRouter()
const searchQuery = ref('')
const showBatchModal = ref(false)
const publishedReleaseNo = ref<number | null>(null)

async function probePublishedSnapshot() {
  const code = store.product?.short_code
  if (!code || !store.product?.has_published_snapshot) {
    publishedReleaseNo.value = null
    return
  }
  if (store.product.read_mode === 'v1') {
    router.replace({
      path: `/s/${code}/tasks`,
      query: { entry: typeof route.query.entry === 'string' && route.query.entry.trim() ? route.query.entry.trim() : code },
    })
    return
  }
  try {
    const snap = await apiGetPublishedModel(code)
    publishedReleaseNo.value = (snap.tasks || []).length > 0 ? (snap.release_no ?? 1) : null
  } catch {
    publishedReleaseNo.value = null
  }
}

onMounted(() => { void probePublishedSnapshot() })
watch(() => store.product?.short_code, () => { void probePublishedSnapshot() })

const installCount = computed(() => store.stepsForScene('unboxing_install').length)
const installMins = computed(() => Math.max(3, installCount.value))

const subtitleText = computed(() => {
  const hasFreeSpare = (store.product?.spares || []).some((sp) => sp.allow_free_claim === true)
  if (store.showNoReturnNotice && hasFreeSpare) return t('landing.heroPromiseShort')
  if (store.lang === 'zh') return '官方分步装机与自助排障指南'
  if (store.lang === 'de') return 'Offizielle Aufbau- & Servicehilfe'
  return 'Official Setup & Support Guide'
})

const dynamicSearchPlaceholder = computed(() => {
  const codes = (store.activeBatch?.content.fault_cards || [])
    .map((fc) => fc.error_code)
    .filter(Boolean)
    .slice(0, 2)
  if (!codes.length) return t('landing.searchPlaceholderGeneric')
  return t('landing.searchPlaceholderWithCodes', { codes: codes.join(' / ') })
})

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

function openScene(target: 'unboxing' | 'faults') {
  if (!store.product) return
  if (target === 'unboxing') {
    pushSub('/unboxing')
  } else {
    pushSub('/faults')
  }
}

const matchingSavedProgress = computed(() =>
  store.savedProgress && store.savedProgress.guideId === store.activeGuideId ? store.savedProgress : null,
)

function handleInstallCta() {
  if (matchingSavedProgress.value) {
    resumeSaved()
  } else {
    openScene('unboxing')
  }
}

function goFault(faultId: string) {
  pushSub('/faults', { fault: faultId })
}

function resumeSaved() {
  if (!store.product || !matchingSavedProgress.value) return
  pushSub('/steps/unboxing_install', { step: matchingSavedProgress.value.stepId })
}
</script>
