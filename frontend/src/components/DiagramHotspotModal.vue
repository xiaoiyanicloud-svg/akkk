<template>
  <van-popup
    :show="show"
    teleport="body"
    position="center"
    class="w-[95vw] max-w-[430px] rounded-2xl overflow-hidden bg-zinc-950"
    @update:show="$emit('update:show', $event)"
  >
    <div class="p-3 flex items-center justify-between bg-zinc-900 text-white border-b border-zinc-800">
      <span class="text-xs font-semibold">{{ t('step.tapZoom') }}</span>
      <div class="flex items-center gap-1.5">
        <button
          type="button"
          class="w-7 h-7 rounded-md bg-zinc-800 hover:bg-zinc-700 flex items-center justify-center"
          @click="scale = Math.max(1, scale - 0.5)"
        >
          <Minus class="w-3.5 h-3.5" />
        </button>
        <span class="text-xs font-mono w-10 text-center tabular-nums">{{ Math.round(scale * 100) }}%</span>
        <button
          type="button"
          class="w-7 h-7 rounded-md bg-zinc-800 hover:bg-zinc-700 flex items-center justify-center"
          @click="scale = Math.min(3.5, scale + 0.5)"
        >
          <Plus class="w-3.5 h-3.5" />
        </button>
        <button
          type="button"
          class="w-7 h-7 rounded-md text-zinc-400 hover:text-white flex items-center justify-center ml-1"
          @click="$emit('update:show', false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>
    </div>

    <div class="relative w-full h-[60vh] overflow-auto bg-zinc-950 flex items-center justify-center touch-pan-x touch-pan-y">
      <div
        class="w-[390px] aspect-[16/10] transition-transform duration-150 origin-center"
        :style="{ transform: `scale(${scale})` }"
      >
        <HardwareDiagramCanvas
          :step-id="stepId"
          :poster-url="posterUrl"
          :hotspots="hotspots"
        />
      </div>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { Minus, Plus, X } from 'lucide-vue-next'
import { ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import type { HotspotItem } from '../types/guide'
import HardwareDiagramCanvas from './HardwareDiagramCanvas.vue'

const props = defineProps<{
  show: boolean
  stepId?: string
  posterUrl: string
  hotspots: HotspotItem[]
}>()
defineEmits<{ (e: 'update:show', v: boolean): void }>()

const { t } = useI18n()
const scale = ref(1)

watch(
  () => props.show,
  (val) => {
    if (val) scale.value = 1
  },
)
</script>
