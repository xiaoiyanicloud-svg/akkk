<template>
  <van-popup
    :show="show"
    teleport="body"
    round
    position="bottom"
    class="max-w-[430px] mx-auto"
    @update:show="$emit('update:show', $event)"
  >
    <div class="p-4 pb-7 bg-white">
      <div class="flex items-start justify-between gap-3 mb-4">
        <div>
          <span class="text-[10px] font-mono font-bold uppercase tracking-wider text-blue-700 bg-blue-50 px-2 py-0.5 rounded">
            {{ store.lang === 'zh' ? '防装错核对' : store.lang === 'de' ? 'BAUREIHEN-WAHL' : 'CONNECTOR MATCH' }}
          </span>
          <h3 class="text-base font-bold text-slate-900 mt-1">
            {{
              store.lang === 'zh'
                ? '对照您手头机器的接口外观'
                : store.lang === 'de'
                  ? 'Wählen Sie Ihre Anschluss-Version'
                  : 'Match Your Connector Version'
            }}
          </h3>
          <p class="text-xs text-slate-500 mt-0.5">
            {{
              store.lang === 'zh'
                ? '不同生产批次锁紧方式不同，点选一致的图示自动切换对应步骤'
                : store.lang === 'de'
                  ? 'Passendes Bild antippen, um die exakte Anleitung zu laden'
                  : 'Tap the matching connector below to load the exact steps'
            }}
          </p>
        </div>
        <button
          type="button"
          aria-label="Close"
          class="text-slate-500 bg-slate-100 hover:bg-slate-200 rounded-xl w-8 h-8 flex items-center justify-center shrink-0"
          @click="$emit('update:show', false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <div class="grid grid-cols-1 gap-2.5">
        <button
          v-for="b in store.product?.batches || []"
          :key="b.guide_id"
          type="button"
          class="flex items-center gap-3.5 p-3 rounded-2xl border text-left transition"
          :class="
            b.guide_id === store.activeGuideId
              ? 'border-slate-900 bg-slate-50/90 ring-1 ring-slate-900 shadow-xs'
              : 'border-slate-200 bg-white hover:border-slate-300'
          "
          @click="choose(b.guide_id)"
        >
          <HardwarePartVisual
            mode="batch"
            :short-code="store.product?.short_code || ''"
            :img-url="b.batch_thumb_url"
            class="w-24 h-16 rounded-xl border border-slate-200 shrink-0"
          />
          <div class="flex-1 min-w-0">
            <div class="inline-flex items-center gap-1.5">
              <span class="text-[10px] font-mono font-semibold text-slate-500 bg-slate-100 px-1.5 py-0.5 rounded">
                {{ b.batch_code }}
              </span>
              <span
                v-if="b.guide_id === store.activeGuideId"
                class="text-[10px] font-bold text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded"
              >
                {{ store.lang === 'zh' ? '当前已选' : 'ACTIVE' }}
              </span>
            </div>
            <div class="font-bold text-sm text-slate-900 leading-snug mt-1">
              {{ store.tText(b.batch_label_i18n) }}
            </div>
          </div>
          <span
            class="w-6 h-6 rounded-full flex items-center justify-center shrink-0 border transition"
            :class="
              b.guide_id === store.activeGuideId
                ? 'bg-slate-900 border-slate-900 text-white'
                : 'border-slate-300 bg-white'
            "
          >
            <Check v-if="b.guide_id === store.activeGuideId" class="w-3.5 h-3.5 stroke-[2.5]" />
          </span>
        </button>
      </div>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { Check, X } from 'lucide-vue-next'
import { useGuideStore } from '../stores/useGuideStore'
import HardwarePartVisual from './HardwarePartVisual.vue'

defineProps<{ show: boolean }>()
const emit = defineEmits<{ (e: 'update:show', v: boolean): void }>()

const store = useGuideStore()

function choose(guideId: string) {
  store.selectBatch(guideId)
  emit('update:show', false)
}
</script>
