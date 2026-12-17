<template>
  <div v-if="faqs.length" class="space-y-2">
    <div class="text-xs font-bold text-[#6B7280]">
      {{ t('step.quickFaqTitle') }}
    </div>

    <div class="divide-y divide-[#EAECF0] border border-[#EAECF0] rounded-[12px] bg-white overflow-hidden">
      <div
        v-for="(faq, idx) in faqs"
        :key="idx"
        class="transition"
      >
        <button
          type="button"
          class="w-full px-3 py-2.5 text-left flex items-center justify-between gap-2 hover:bg-[#F5F6F8]/60 transition"
          @click="selectChip(idx)"
        >
          <span class="text-xs font-semibold text-[#111827] leading-snug">
            {{ store.tText(faq.q) }}
          </span>
          <ChevronDown
            class="w-4 h-4 text-[#6B7280] shrink-0 transition-transform duration-200"
            :class="activeIdx === idx ? 'rotate-180 text-[#111827]' : ''"
          />
        </button>

        <div
          v-if="activeIdx === idx"
          class="px-3 pb-3 pt-2 text-xs text-[#374151] leading-relaxed border-t border-[#EAECF0] bg-[#F9FAFB]"
        >
          {{ store.tText(faq.a) }}
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ChevronDown } from 'lucide-vue-next'
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useGuideStore } from '../stores/useGuideStore'
import type { QuickFaqItem, SceneMode } from '../types/guide'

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
}

watch(
  () => props.stepId,
  () => {
    activeIdx.value = null
  },
)
</script>
