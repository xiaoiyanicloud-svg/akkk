<template>
  <div v-if="faqs.length" class="space-y-2">
    <div class="flex items-center gap-1.5 text-xs font-bold text-slate-800">
      <Zap class="w-3.5 h-3.5 text-amber-500 shrink-0" />
      <span>{{ t('step.quickFaqTitle') }}</span>
    </div>

    <div class="space-y-1.5">
      <div
        v-for="(faq, idx) in faqs"
        :key="idx"
        class="rounded-xl border transition overflow-hidden"
        :class="
          activeIdx === idx
            ? 'border-slate-900 bg-slate-50/90'
            : 'border-slate-200/90 bg-slate-50/50 hover:bg-white'
        "
      >
        <button
          type="button"
          class="w-full px-3 py-2.5 text-left flex items-center justify-between gap-2"
          @click="selectChip(idx)"
        >
          <span class="text-xs font-semibold text-slate-800 leading-snug">
            {{ store.tText(faq.q) }}
          </span>
          <ChevronDown
            class="w-4 h-4 text-slate-400 shrink-0 transition-transform duration-200"
            :class="activeIdx === idx ? 'rotate-180 text-slate-900' : ''"
          />
        </button>

        <div
          v-if="activeIdx === idx"
          class="px-3 pb-3 pt-1 text-xs text-slate-700 leading-relaxed border-t border-slate-200/70 bg-white"
        >
          {{ store.tText(faq.a) }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ChevronDown, Zap } from 'lucide-vue-next'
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
