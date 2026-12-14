<template>
  <van-popup
    :show="show"
    teleport="body"
    round
    position="bottom"
    class="max-w-[440px] mx-auto"
    @update:show="$emit('update:show', $event)"
  >
    <div class="p-4 pb-6 bg-white">
      <div class="flex items-center justify-between mb-3.5">
        <div>
          <h3 class="text-base font-bold text-zinc-900">
            {{ store.lang === 'zh' ? '请选择您的机器接口外观' : 'Confirm Your Hardware Version' }}
          </h3>
          <p class="text-xs text-zinc-500 mt-0.5">
            {{ store.lang === 'zh' ? '不同生产批次接口不同，点选实物照片防装错' : 'Select matching connector photo to load exact steps' }}
          </p>
        </div>
        <button
          type="button"
          aria-label="Close"
          class="text-zinc-500 bg-stone-100 hover:bg-stone-200 rounded-lg w-8 h-8 flex items-center justify-center shrink-0"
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
          class="flex items-center gap-3 p-3 rounded-xl border text-left transition"
          :class="b.guide_id === store.activeGuideId ? 'border-zinc-900 bg-stone-50 ring-1 ring-zinc-900' : 'border-stone-200 bg-white'"
          @click="choose(b.guide_id)"
        >
          <img
            :src="b.batch_thumb_url"
            alt=""
            class="w-24 h-16 rounded-lg object-cover border border-stone-200 shrink-0 bg-stone-100"
          />
          <div class="flex-1 min-w-0">
            <div class="font-semibold text-sm text-zinc-900 truncate">
              {{ store.tText(b.batch_label_i18n) }}
            </div>
            <div class="text-[11px] font-mono text-zinc-500 mt-0.5">{{ b.batch_code }}</div>
          </div>
          <span
            v-if="b.guide_id === store.activeGuideId"
            class="w-6 h-6 rounded-full bg-zinc-900 text-white flex items-center justify-center shrink-0"
          >
            <Check class="w-3.5 h-3.5" />
          </span>
        </button>
      </div>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { Check, X } from 'lucide-vue-next'
import { useGuideStore } from '../stores/useGuideStore'

defineProps<{ show: boolean }>()
const emit = defineEmits<{ (e: 'update:show', v: boolean): void }>()

const store = useGuideStore()

function choose(guideId: string) {
  store.selectBatch(guideId)
  emit('update:show', false)
}
</script>
