<template>
  <div v-if="store.product && currentStep" class="p-4 space-y-4 pb-28">
    <!-- Precision Step Segmented Progress -->
    <div class="flex items-center justify-between gap-3">
      <span class="text-[11px] font-mono font-bold text-zinc-900 bg-white border border-stone-200 px-2.5 py-1 rounded-lg tabular-nums">
        STEP {{ String(stepIdx + 1).padStart(2, '0') }} / {{ String(steps.length).padStart(2, '0') }}
      </span>
      <div class="flex-1 flex gap-1.5">
        <div
          v-for="(_, i) in steps"
          :key="i"
          class="h-1.5 flex-1 rounded-full transition-all duration-300"
          :class="i <= stepIdx ? 'bg-zinc-900' : 'bg-stone-300/70'"
        />
      </div>
    </div>

    <h2 class="text-lg font-bold text-zinc-900 leading-snug tracking-tight">
      {{ store.tText(currentStep.title) }}
    </h2>

    <!-- Spec Quick Switcher when product supports multiple installation configurations -->
    <div v-if="(store.activeBatch?.content.spec_options.length || 0) > 1" class="flex items-center gap-1.5 overflow-x-auto pb-0.5">
      <button
        v-for="sp in store.activeBatch?.content.spec_options || []"
        :key="sp.key"
        type="button"
        class="px-2.5 py-1 rounded-lg text-[11px] font-medium border shrink-0 transition"
        :class="
          store.selectedSpec === sp.key
            ? 'bg-zinc-900 text-white border-zinc-900'
            : 'bg-white text-zinc-600 border-stone-200 hover:border-zinc-400'
        "
        @click="store.selectedSpec = sp.key"
      >
        {{ store.tText(sp.label) }}
      </button>
    </div>

    <!-- Media / Interactive CAD Schematic Card -->
    <InlineMicroVideo :step="currentStep" @zoom="showZoom = true" />

    <!-- Primary Instruction Block -->
    <div class="p-3.5 rounded-2xl bg-white border border-stone-200 text-sm text-zinc-800 leading-relaxed">
      {{ store.tText(currentStep.instruction) }}
    </div>

    <!-- High-Contrast Pitfall Warning -->
    <div
      v-if="currentStep.pitfall_tip"
      class="p-3 rounded-xl bg-amber-50 border border-amber-200/90 flex items-start gap-2.5 text-xs font-medium text-amber-950 leading-relaxed"
    >
      <AlertTriangle class="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
      <span>{{ store.tText(currentStep.pitfall_tip).replace(/^[⚠️\s]+/, '') }}</span>
    </div>

    <!-- Zero-Token Instant Quick FAQ Chips -->
    <QuickFaqChips :step-id="currentStep.step_id" :scene="scene" :faqs="currentStep.quick_faqs" />

    <!-- Action Utility Strip -->
    <div class="flex items-center gap-2 pt-0.5">
      <button
        v-if="currentStep.linked_fault_id"
        type="button"
        class="px-3 py-2 rounded-xl bg-amber-50 border border-amber-200 text-amber-900 font-semibold text-xs inline-flex items-center gap-1.5"
        @click="jumpFault(currentStep.linked_fault_id)"
      >
        <HelpCircle class="w-3.5 h-3.5 text-amber-600" />
        <span>{{ t('step.stuck') }}</span>
      </button>

      <button
        type="button"
        class="px-3 py-2 rounded-xl bg-white border border-stone-200 text-zinc-800 font-semibold text-xs inline-flex items-center gap-1.5 hover:border-zinc-400"
        @click="showAsk = true"
      >
        <MessageSquare class="w-3.5 h-3.5 text-zinc-600" />
        <span>{{ t('step.askBtn') }}</span>
      </button>

      <button
        v-if="currentStep.photo_check?.enabled"
        type="button"
        class="ml-auto px-3.5 py-2 rounded-xl bg-blue-600 hover:bg-blue-700 text-white font-semibold text-xs inline-flex items-center gap-1.5 shadow-xs"
        @click="showCamera = true"
      >
        <Camera class="w-3.5 h-3.5" />
        <span>{{ t('step.photoBtn') }}</span>
      </button>
    </div>

    <!-- Macro Visual Inspection Comparison -->
    <CompareVerdictCard
      v-if="inspectResult"
      :result="inspectResult"
      :photo-config="currentStep.photo_check"
      @retake="showCamera = true"
    />

    <!-- Consumable Reorder Card (Stripped & Hidden under AMAZON_PURE_SUPPORT) -->
    <div
      v-if="currentStep.consumable_reorder && !store.isAmazonPure"
      class="p-4 rounded-2xl bg-white border border-emerald-200 space-y-2.5"
    >
      <div class="flex items-center justify-between gap-2">
        <div class="text-sm font-bold text-zinc-900">{{ currentStep.consumable_reorder.title }}</div>
        <span class="text-[10px] font-mono uppercase px-1.5 py-0.5 rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
          OEM PART
        </span>
      </div>
      <div class="text-xs text-zinc-500">{{ currentStep.consumable_reorder.subtitle }}</div>
      <a
        :href="currentStep.consumable_reorder.url"
        target="_blank"
        rel="noopener"
        class="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 text-white text-xs font-semibold hover:bg-emerald-700"
        @click="onConsumableClick"
      >
        <span>{{ currentStep.consumable_reorder.cta }}</span>
        <ArrowRight class="w-3.5 h-3.5" />
      </a>
    </div>

    <!-- Completion Confirmation Banner -->
    <div
      v-if="completedAll"
      class="p-4 rounded-2xl bg-emerald-700 text-white space-y-2.5 shadow-sm"
    >
      <div class="flex items-center gap-2 text-sm font-bold">
        <Check class="w-4 h-4 stroke-[2.5]" />
        <span>{{ store.lang === 'zh' ? '全部步骤已完成验证' : 'Setup & Verification Complete' }}</span>
      </div>
      <div class="text-xs text-emerald-100 leading-relaxed">
        {{
          store.lang === 'zh'
            ? '请保留机身上的永久二维码标贴，后续保养换芯或查故障随时再扫即可。'
            : 'Keep the QR label intact on your unit for future maintenance and support.'
        }}
      </div>
      <div class="flex gap-2 pt-1">
        <button
          type="button"
          class="px-3 py-1.5 rounded-lg bg-white text-emerald-900 text-xs font-semibold"
          @click="router.push(`/s/${store.product.short_code}`)"
        >
          {{ store.lang === 'zh' ? '返回产品主页' : 'Back to Home' }}
        </button>
        <button
          type="button"
          class="px-3 py-1.5 rounded-lg bg-emerald-800/80 border border-emerald-500/40 text-white text-xs font-semibold"
          @click="router.push(`/s/${store.product.short_code}/faults`)"
        >
          {{ store.lang === 'zh' ? '仍未解决？去排障' : 'Still stuck? Troubleshoot' }}
        </button>
      </div>
    </div>

    <!-- >= 56px Thumb Bottom Bar -->
    <div class="fixed bottom-0 inset-x-0 flex justify-center bg-white/95 backdrop-blur-md border-t border-stone-200 p-3 z-20">
      <div class="w-full max-w-[416px] flex gap-2.5">
        <button
          type="button"
          :disabled="stepIdx === 0"
          class="h-14 px-4 rounded-2xl border border-stone-300 bg-white text-zinc-700 font-semibold text-sm disabled:opacity-35"
          @click="goPrev"
        >
          {{ t('step.prev') }}
        </button>

        <button
          v-if="currentStep.photo_check?.enabled && !inspectResult"
          type="button"
          class="h-14 flex-1 rounded-2xl bg-blue-600 text-white font-bold text-sm flex items-center justify-center gap-1.5 shadow-sm"
          @click="showCamera = true"
        >
          <Camera class="w-4 h-4" />
          <span>{{ t('step.photoBtn') }}</span>
        </button>

        <button
          type="button"
          class="h-14 flex-1 rounded-2xl bg-zinc-900 text-white font-bold text-sm shadow-sm active:scale-[0.99]"
          @click="goNext"
        >
          {{ stepIdx < steps.length - 1 ? t('step.next') : t('step.finish') }}
        </button>
      </div>
    </div>

    <DiagramHotspotModal
      v-model:show="showZoom"
      :step-id="currentStep.step_id"
      :poster-url="currentStep.poster_url"
      :hotspots="currentStep.hotspots"
    />
    <StepAskDrawer v-model:show="showAsk" :step-id="currentStep.step_id" />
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
import { computed, ref, watch } from 'vue'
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

const scene = computed<SceneMode>(() => (route.params.scene as SceneMode) || 'unboxing_install')
const steps = computed(() => store.stepsForScene(scene.value))
const currentStep = computed(() => steps.value[stepIdx.value] || steps.value[0])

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

function goPrev() {
  if (stepIdx.value > 0) {
    stepIdx.value--
    inspectResult.value = null
    completedAll.value = false
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
}

function goNext() {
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
  }
}

function jumpFault(faultId: string) {
  if (!store.product || !currentStep.value) return
  trackEvent(scene.value, 'STUCK_CLICK', currentStep.value.step_id)
  router.push(`/s/${store.product.short_code}/faults?fault=${encodeURIComponent(faultId)}`)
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
