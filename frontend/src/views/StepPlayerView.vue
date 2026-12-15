<template>
  <div v-if="store.product && currentStep" class="p-3.5 space-y-3.5 pb-28">
    <!-- 1. Interactive 1-Tap Step Scrubber Tabs -->
    <div v-if="steps.length > 1" class="ak-card rounded-2xl p-2 flex items-center gap-1.5">
      <button
        v-for="(st, i) in steps"
        :key="st.step_id"
        type="button"
        class="flex-1 py-2 px-2 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 transition"
        :class="
          i === stepIdx
            ? 'bg-slate-900 text-white shadow-xs'
            : i < stepIdx
              ? 'bg-emerald-50 text-emerald-800 border border-emerald-200/70'
              : 'bg-slate-50 text-slate-500 hover:bg-slate-100'
        "
        @click="jumpToIndex(i)"
      >
        <Check v-if="i < stepIdx" class="w-3.5 h-3.5 stroke-[2.5] text-emerald-600 shrink-0" />
        <span class="font-mono tabular-nums">
          {{ store.lang === 'zh' ? `第${i + 1}步` : `0${i + 1}` }}
        </span>
      </button>
    </div>

    <!-- Spec Quick Switcher (Zero ugly OS horizontal scrollbar) -->
    <div
      v-if="(store.activeBatch?.content.spec_options.length || 0) > 1 && scene === 'unboxing_install'"
      class="grid grid-cols-2 gap-1.5"
    >
      <button
        v-for="sp in store.activeBatch?.content.spec_options || []"
        :key="sp.key"
        type="button"
        class="px-2.5 py-1.5 rounded-xl text-[11px] font-semibold border truncate transition text-center"
        :class="
          store.selectedSpec === sp.key
            ? 'bg-slate-800 text-white border-slate-800 shadow-xs'
            : 'bg-white text-slate-600 border-slate-200 hover:border-slate-400'
        "
        @click="store.selectedSpec = sp.key"
      >
        {{ store.tText(sp.label) }}
      </button>
    </div>

    <!-- 2. Unified Visual Stage + Scannable Action Card (Zero Duplicated Paragraphs) -->
    <article class="ak-card rounded-2xl overflow-hidden">
      <InlineMicroVideo :step="currentStep" @zoom="showZoom = true" />

      <div class="p-4 space-y-3.5">
        <!-- Step Header -->
        <div class="space-y-1">
          <div class="flex items-center justify-between gap-2">
            <span class="text-[10px] font-mono font-bold uppercase tracking-wider text-blue-700 bg-blue-50 border border-blue-200/70 px-2 py-0.5 rounded tabular-nums">
              STEP {{ String(stepIdx + 1).padStart(2, '0') }} / {{ String(steps.length).padStart(2, '0') }}
            </span>
            <span v-if="currentStep.photo_check?.enabled" class="text-[10px] font-semibold text-emerald-700 bg-emerald-50 px-2 py-0.5 rounded">
              {{ store.lang === 'zh' ? '含 AI 接口验漏' : 'AI Fit Check' }}
            </span>
          </div>
          <h2 class="text-[17px] font-extrabold text-slate-900 leading-snug tracking-tight pt-0.5">
            {{ cleanStepTitle }}
          </h2>
        </div>

        <!-- Scannable Clause-by-Clause Action Breakdown -->
        <div v-if="instructionClauses.length > 1" class="space-y-2">
          <div
            v-for="(clause, cIdx) in instructionClauses"
            :key="cIdx"
            class="flex items-start gap-2.5 text-[14px] text-slate-800 leading-relaxed"
          >
            <span class="mt-0.5 w-5 h-5 rounded-full bg-slate-900 text-white font-mono text-[11px] font-bold flex items-center justify-center shrink-0">
              {{ cIdx + 1 }}
            </span>
            <span>{{ clause }}</span>
          </div>
        </div>
        <p v-else class="text-[14px] text-slate-800 leading-relaxed">
          {{ store.tText(currentStep.instruction) }}
        </p>

        <!-- Integrated High-Contrast Anti-Return Pitfall Callout -->
        <div
          v-if="currentStep.pitfall_tip"
          class="p-3 rounded-xl bg-amber-50/95 border-l-4 border-amber-500 border-y border-r border-amber-200/80 flex items-start gap-2.5 text-xs font-semibold text-amber-950 leading-relaxed"
        >
          <AlertTriangle class="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
          <span>{{ store.tText(currentStep.pitfall_tip).replace(/^[⚠️\s]+/, '') }}</span>
        </div>
      </div>
    </article>

    <!-- 3. Dedicated Single AI Connector Fit-Check Card (Replaces Duplicate Photo Buttons) -->
    <section
      v-if="currentStep.photo_check?.enabled && !inspectResult"
      class="ak-card rounded-2xl p-3.5 space-y-3 border-blue-200/90"
    >
      <div class="flex items-center justify-between gap-2">
        <div class="flex items-center gap-1.5">
          <Camera class="w-4 h-4 text-blue-600 shrink-0" />
          <h3 class="text-xs font-bold text-slate-900">{{ t('step.photoCardTitle') }}</h3>
        </div>
        <span class="text-[10px] font-mono font-bold text-blue-700 bg-blue-50 px-1.5 py-0.5 rounded">
          {{ store.lang === 'zh' ? '推荐核验' : 'RECOMMENDED' }}
        </span>
      </div>

      <!-- PASS vs FAIL Visual Reference Mini Preview -->
      <div class="grid grid-cols-2 gap-2">
        <div class="rounded-xl overflow-hidden border border-emerald-200 bg-emerald-50/30">
          <div class="bg-emerald-600 text-white text-[10px] font-bold px-2 py-0.5 flex items-center gap-1">
            <Check class="w-3 h-3 stroke-[2.5]" />
            <span>{{ store.lang === 'zh' ? '正确到位标准' : store.lang === 'de' ? 'Korrekt (PASS)' : 'Correct Fit' }}</span>
          </div>
          <img
            :src="currentStep.photo_check.pass_ref_img_url"
            alt="PASS reference"
            crossorigin="anonymous"
            class="w-full h-20 object-cover bg-slate-900"
          />
        </div>
        <div class="rounded-xl overflow-hidden border border-red-200 bg-red-50/30">
          <div class="bg-red-600 text-white text-[10px] font-bold px-2 py-0.5 flex items-center gap-1">
            <span>×</span>
            <span>{{ store.lang === 'zh' ? '常见未到位错例' : store.lang === 'de' ? 'Fehler (FAIL)' : 'Common Mistake' }}</span>
          </div>
          <img
            :src="currentStep.photo_check.fail_ref_img_url"
            alt="FAIL reference"
            crossorigin="anonymous"
            class="w-full h-20 object-cover bg-slate-900"
          />
        </div>
      </div>

      <p class="text-[11px] font-medium text-slate-600 leading-snug">
        {{ store.tText(currentStep.photo_check.difference_highlight) }}
      </p>

      <button
        type="button"
        class="w-full h-11 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs flex items-center justify-center gap-2 shadow-xs active:scale-[0.99] transition"
        @click="showCamera = true"
      >
        <Camera class="w-4 h-4" />
        <span>{{ t('step.photoCardBtn') }}</span>
      </button>
    </section>

    <!-- AI / Manual Inspection Verdict Card -->
    <CompareVerdictCard
      v-if="inspectResult"
      :result="inspectResult"
      :photo-config="currentStep.photo_check"
      @retake="showCamera = true"
    />

    <!-- 4. Cohesive Zero-Latency Stuck Points & Help Escalation Card -->
    <section class="ak-card rounded-2xl p-3.5 space-y-3">
      <QuickFaqChips :step-id="currentStep.step_id" :scene="scene" :faqs="currentStep.quick_faqs" />

      <div
        class="flex items-center gap-2"
        :class="currentStep.quick_faqs.length ? 'pt-1 border-t border-slate-100' : ''"
      >
        <button
          type="button"
          class="flex-1 h-10 px-3 rounded-xl bg-slate-100 hover:bg-slate-200/80 text-slate-800 font-semibold text-xs inline-flex items-center justify-center gap-1.5 transition"
          @click="showAsk = true"
        >
          <MessageSquare class="w-3.5 h-3.5 text-blue-600 shrink-0" />
          <span>{{ t('step.askBtn') }}</span>
        </button>

        <button
          v-if="currentStep.linked_fault_id"
          type="button"
          class="flex-1 h-10 px-3 rounded-xl bg-amber-50 hover:bg-amber-100 border border-amber-200/90 text-amber-950 font-semibold text-xs inline-flex items-center justify-center gap-1.5 transition"
          @click="jumpFault(currentStep.linked_fault_id)"
        >
          <HelpCircle class="w-3.5 h-3.5 text-amber-600 shrink-0" />
          <span>{{ t('step.stuck') }}</span>
        </button>
      </div>
    </section>

    <!-- Consumable Reorder Card (Physically Hidden under AMAZON_PURE_SUPPORT) -->
    <div
      v-if="currentStep.consumable_reorder && !store.isAmazonPure"
      class="ak-card p-4 rounded-2xl border-emerald-200 space-y-2.5"
    >
      <div class="flex items-center justify-between gap-2">
        <div class="text-sm font-bold text-slate-900">{{ currentStep.consumable_reorder.title }}</div>
        <span class="text-[10px] font-mono uppercase px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
          OEM PART
        </span>
      </div>
      <div class="text-xs text-slate-500">{{ currentStep.consumable_reorder.subtitle }}</div>
      <a
        :href="currentStep.consumable_reorder.url"
        target="_blank"
        rel="noopener"
        class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-bold hover:bg-emerald-700"
        @click="onConsumableClick"
      >
        <span>{{ currentStep.consumable_reorder.cta }}</span>
        <ArrowRight class="w-3.5 h-3.5" />
      </a>
    </div>

    <!-- Completion Confirmation Banner -->
    <div
      v-if="completedAll"
      ref="completionBannerEl"
      class="p-4 rounded-2xl bg-emerald-700 text-white space-y-2.5 shadow-md"
    >
      <div class="flex items-center gap-2 text-sm font-bold">
        <Check class="w-4 h-4 stroke-[2.5]" />
        <span>
          {{
            store.lang === 'zh'
              ? '全部步骤已完成！机器可安心投入使用'
              : store.lang === 'de'
                ? 'Alle Schritte abgeschlossen!'
                : 'Setup & Verification Complete!'
          }}
        </span>
      </div>
      <div class="text-xs text-emerald-100 leading-relaxed">
        {{
          store.lang === 'zh'
            ? '请保留机身上的防水二维码标贴，日后换滤芯、保养复位或查故障随时扫码即达。'
            : store.lang === 'de'
              ? 'Bitte lassen Sie den QR-Aufkleber am Gerät für spätere Wartung und Ersatzteile.'
              : 'Keep the waterproof QR label on your unit for future filter care and 1-tap support.'
        }}
      </div>
      <div class="flex gap-2 pt-1">
        <button
          type="button"
          class="px-3.5 py-2 rounded-xl bg-white text-emerald-900 text-xs font-bold"
          @click="pushSub('')"
        >
          {{ store.lang === 'zh' ? '返回产品主页' : store.lang === 'de' ? 'Zur Startseite' : 'Back to Home' }}
        </button>
        <button
          type="button"
          class="px-3.5 py-2 rounded-xl bg-emerald-800/90 border border-emerald-400/40 text-white text-xs font-semibold"
          @click="pushSub('/faults')"
        >
          {{ store.lang === 'zh' ? '试机遇到异常？去排查' : store.lang === 'de' ? 'Fehlerhilfe' : 'Test Issue? Troubleshoot' }}
        </button>
      </div>
    </div>

    <!-- Thumb-Friendly Fixed Bottom Navigation Bar -->
    <div class="fixed bottom-0 inset-x-0 flex justify-center bg-white/95 backdrop-blur-md border-t border-slate-200/90 p-3 z-20">
      <div class="w-full max-w-[406px] flex gap-2">
        <button
          type="button"
          :disabled="stepIdx === 0"
          class="h-13.5 px-4 rounded-2xl border border-slate-300 bg-white text-slate-700 font-semibold text-xs sm:text-sm disabled:opacity-35"
          @click="goPrev"
        >
          {{ t('step.prev') }}
        </button>

        <button
          v-if="currentStep.photo_check?.enabled && !inspectResult"
          type="button"
          aria-label="Photo fit check"
          class="h-13.5 px-3.5 rounded-2xl border border-blue-200 bg-blue-50 text-blue-700 font-bold text-xs flex items-center justify-center gap-1.5 shrink-0 hover:bg-blue-100 transition"
          @click="showCamera = true"
        >
          <Camera class="w-4 h-4" />
          <span>{{ t('step.photoBtn') }}</span>
        </button>

        <button
          type="button"
          class="h-13.5 flex-1 rounded-2xl font-bold text-sm shadow-md active:scale-[0.99] transition flex items-center justify-center gap-1.5"
          :class="
            stepIdx < steps.length - 1
              ? 'bg-slate-900 hover:bg-slate-800 text-white'
              : 'bg-emerald-600 hover:bg-emerald-700 text-white'
          "
          @click="goNext"
        >
          <span>{{ stepIdx < steps.length - 1 ? t('step.next') : t('step.finish') }}</span>
          <ArrowRight v-if="stepIdx < steps.length - 1" class="w-4 h-4 text-amber-400" />
        </button>
      </div>
    </div>

    <DiagramHotspotModal
      v-model:show="showZoom"
      :step-id="currentStep.step_id"
      :poster-url="currentStep.poster_url"
      :hotspots="currentStep.hotspots"
    />
    <StepAskDrawer
      v-model:show="showAsk"
      :step-id="currentStep.step_id"
      :step-title="cleanStepTitle"
      :faqs="currentStep.quick_faqs"
    />
    <GuidedCameraModal
      v-model:show="showCamera"
      :step-id="currentStep.step_id"
      :photo-check="currentStep.photo_check"
      @result="onInspectResult"
    />
  </div>
</template>

<script setup lang="ts">
import { AlertTriangle, ArrowRight, Camera, Check, HelpCircle, MessageSquare } from 'lucide-vue-next'
import { computed, nextTick, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import CompareVerdictCard from '../components/CompareVerdictCard.vue'
import DiagramHotspotModal from '../components/DiagramHotspotModal.vue'
import GuidedCameraModal from '../components/GuidedCameraModal.vue'
import InlineMicroVideo from '../components/InlineMicroVideo.vue'
import QuickFaqChips from '../components/QuickFaqChips.vue'
import StepAskDrawer from '../components/StepAskDrawer.vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { SceneMode, StepInspectResponse } from '../types/guide'
import { trackEvent } from '../utils/telemetryQueue'
import { preloadNextStep } from '../utils/useNextStepPreload'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const store = useGuideStore()

const stepIdx = ref(0)
const showZoom = ref(false)
const showAsk = ref(false)
const showCamera = ref(false)
const completedAll = ref(false)
const inspectResult = ref<StepInspectResponse | null>(null)
const completionBannerEl = ref<HTMLElement | null>(null)

const scene = computed<SceneMode>(() => (route.params.scene as SceneMode) || 'unboxing_install')
const steps = computed(() => store.stepsForScene(scene.value))
const currentStep = computed(() => steps.value[stepIdx.value] || steps.value[0])

const cleanStepTitle = computed(() => {
  if (!currentStep.value) return ''
  return store
    .tText(currentStep.value.title)
    .replace(/^(第\s*\d+\s*步[：:\s]*|Step\s*\d+[：:\s]*|Schritt\s*\d+[：:\s]*)/i, '')
})

const instructionClauses = computed(() => {
  if (!currentStep.value) return []
  const raw = store.tText(currentStep.value.instruction).trim()
  const parts = raw
    .split(/(?:；|。|\.\s+)/)
    .map((s) => s.trim())
    .filter((s) => s.length > 2)
  return parts.length > 1 ? parts : [raw]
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

function syncQueryStep() {
  const targetId = route.query.step as string | undefined
  if (targetId) {
    const found = steps.value.findIndex((s) => s.step_id === targetId)
    stepIdx.value = found >= 0 ? found : 0
  } else {
    stepIdx.value = 0
  }
  inspectResult.value = null
  completedAll.value = false
}

watch(
  [scene, () => store.activeGuideId],
  () => syncQueryStep(),
  { immediate: true },
)

watch(
  [currentStep, stepIdx, () => store.lang],
  () => {
    if (!currentStep.value) return
    store.saveStepProgress(currentStep.value.step_id, stepIdx.value + 1)
    preloadNextStep(steps.value, stepIdx.value, store.lang)
    trackEvent(scene.value, 'STEP_ENTER', currentStep.value.step_id)
  },
  { immediate: true },
)

function jumpToIndex(idx: number) {
  if (idx === stepIdx.value || idx < 0 || idx >= steps.value.length) return
  stepIdx.value = idx
  inspectResult.value = null
  completedAll.value = false
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function goPrev() {
  if (stepIdx.value > 0) {
    stepIdx.value--
    inspectResult.value = null
    completedAll.value = false
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
}

async function goNext() {
  if (currentStep.value) {
    trackEvent(scene.value, 'STEP_COMPLETE', currentStep.value.step_id)
  }
  if (stepIdx.value < steps.value.length - 1) {
    stepIdx.value++
    inspectResult.value = null
    window.scrollTo({ top: 0, behavior: 'smooth' })
  } else {
    completedAll.value = true
    trackEvent(scene.value, 'SELF_RESOLVED', currentStep.value?.step_id)
    await nextTick()
    completionBannerEl.value?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }
}

function jumpFault(faultId: string) {
  if (!store.product || !currentStep.value) return
  trackEvent(scene.value, 'STUCK_CLICK', currentStep.value.step_id)
  pushSub('/faults', { fault: faultId })
}

function onInspectResult(res: StepInspectResponse) {
  inspectResult.value = res
  if (res.verdict === 'PASS') {
    trackEvent(scene.value, 'PHOTO_CHECK_PASS', currentStep.value?.step_id)
  } else if (res.verdict === 'FAIL_RETRY') {
    trackEvent(scene.value, 'PHOTO_CHECK_RETRY', currentStep.value?.step_id)
  }
}

function onConsumableClick() {
  trackEvent(scene.value, 'REORDER_CLICK', currentStep.value?.step_id)
}
</script>
