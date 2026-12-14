<template>
  <div v-if="faqs.length" class="space-y-2">
    <div class="text-[11px] font-mono font-bold text-zinc-500 uppercase tracking-wider">
      {{ t('step.quickFaqTitle') }}
    </div>
    <div class="flex flex-wrap gap-2">
      <button
        v-for="(faq, idx) in faqs"
        :key="idx"
        type="button"
        class="px-3 py-1.5 rounded-lg text-xs font-medium border transition text-left"
        :class="
          activeIdx === idx
            ? 'bg-zinc-900 text-white border-zinc-900'
            : 'bg-white text-zinc-700 border-stone-200 hover:border-zinc-400'
        "
        @click="selectChip(idx)"
      >
        {{ store.tText(faq.q) }}
      </button>
    </div>

    <div
      v-if="activeIdx !== null && faqs[activeIdx]"
      class="p-3.5 rounded-xl bg-white border border-stone-300 text-xs sm:text-sm text-zinc-800 leading-relaxed"
    >
      <div class="font-bold text-zinc-900 text-xs mb-1">
        {{ store.tText(faqs[activeIdx].q) }}
      </div>
      {{ store.tText(faqs[activeIdx].a) }}
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useGuideStore } from '../stores/useGuideStore'
import type { QuickFaqItem, SceneMode } from '../types/guide'
import { trackEvent } from '../utils/telemetryQueue'

const props = defineProps<{
  stepId: string
  scene: SceneMode
  faqs: QuickFaqItem[]
}>()

const { t } = useI18n()
const store = useGuideStore()
const activeIdx = ref<number | null>(null)

function selectChip(idx: number) {
  activeIdx.value = activeIdx.value === idx ? null : idx
  if (activeIdx.value !== null) {
    trackEvent(props.scene, 'FAQ_CHIP_CLICK', props.stepId)
  }
}

watch(
  () => props.stepId,
  () => {
    activeIdx.value = null
  },
)
</script>
