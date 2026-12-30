<template>
  <van-popup
    :show="show"
    teleport="body"
    round
    position="bottom"
    class="max-w-[430px] mx-auto rounded-t-2xl!"
    :overlay-style="{ background: 'rgba(17, 24, 39, 0.45)' }"
    @update:show="$emit('update:show', $event)"
  >
    <div class="p-4 pb-[calc(20px+env(safe-area-inset-bottom))] bg-white space-y-4">
      <div class="flex items-start justify-between gap-3">
        <div class="min-w-0">
          <h3 class="text-[15px] font-bold text-[#111827] m-0">
            {{
              store.lang === 'zh'
                ? '核对产品批次'
                : store.lang === 'de'
                  ? 'Version wählen'
                  : 'Choose your version'
            }}
          </h3>
          <p class="text-xs text-[#6B7280] mt-0.5 mb-0 leading-relaxed">
            {{
              store.lang === 'zh'
                ? '请对照实物和包装标识选择批次，无法判断时联系购买店铺。'
                : store.lang === 'de'
                  ? 'Bild zum Vergrößern antippen und passende Ausführung wählen'
                  : 'Match the code on the item or package. If unsure, ask the seller.'
            }}
          </p>
        </div>
        <button
          type="button"
          aria-label="Close"
          class="w-8 h-8 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center shrink-0 transition cursor-pointer"
          @click="$emit('update:show', false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <div class="ak-grouped-list overflow-hidden divide-y divide-[#F1F3F5]">
        <div
          v-for="b in store.product?.batches || []"
          :key="b.guide_id"
          role="button"
          tabindex="0"
          class="w-full flex items-center gap-3 p-3 text-left transition cursor-pointer"
          :class="
            b.guide_id === store.activeGuideId
              ? 'bg-[#F5F6F8]'
              : 'bg-white hover:bg-[#F9FAFB]'
          "
          @click="choose(b.guide_id)"
          @keyup.enter="choose(b.guide_id)"
        >
          <!-- Enlarged Thumbnail + Click to Open HD Close-Up -->
          <div
            v-if="b.batch_thumb_url"
            class="relative w-26 h-18 rounded-[10px] border border-black/[0.08] shrink-0 overflow-hidden bg-[#F8F9FA]"
            @click.stop="previewBatch = b"
          >
            <HardwarePartVisual
              mode="batch"
              :short-code="store.product?.short_code || ''"
              :img-url="b.batch_thumb_url"
              class="w-full h-full"
            />
            <span
              class="absolute bottom-1 right-1 w-5 h-5 rounded-full bg-white/92 border border-black/[0.08] text-[#111827] flex items-center justify-center"
            >
              <ZoomIn class="w-3 h-3" />
            </span>
          </div>

          <div class="flex-1 min-w-0 space-y-1">
            <div class="flex items-center gap-1.5 flex-wrap">
              <span class="text-[11px] font-mono text-[#6B7280]">
                {{ b.batch_code }}
              </span>
              <span
                v-if="b.guide_id === store.activeGuideId"
                class="px-1.5 py-0.5 rounded-[5px] bg-[#2563EB]/10 text-[#2563EB] text-[10px] font-semibold leading-none"
              >
                {{ store.lang === 'zh' ? '当前使用中' : store.lang === 'de' ? 'Aktiv' : 'Current' }}
              </span>
            </div>
            <div class="font-bold text-[13px] text-[#111827] leading-snug">
              {{ store.tText(b.batch_label_i18n) }}
            </div>
          </div>

          <span
            class="w-5 h-5 rounded-full flex items-center justify-center shrink-0 border transition"
            :class="
              b.guide_id === store.activeGuideId
                ? 'bg-[#111827] border-[#111827] text-white'
                : 'border-[#D1D5DB] bg-white'
            "
          >
            <Check v-if="b.guide_id === store.activeGuideId" class="w-3 h-3 stroke-[2.5]" />
          </span>
        </div>
      </div>
    </div>
  </van-popup>

  <!-- HD Connector Close-Up Popup -->
  <van-popup
    :show="Boolean(previewBatch)"
    teleport="body"
    position="center"
    round
    class="w-[92vw] max-w-[390px] rounded-[18px]! overflow-hidden bg-white"
    :overlay-style="{ background: 'rgba(17, 24, 39, 0.56)' }"
    @update:show="(v: boolean) => { if (!v) previewBatch = null }"
  >
    <div v-if="previewBatch" class="p-4 bg-white space-y-3.5">
      <div class="flex items-start justify-between gap-2">
        <div class="min-w-0">
          <div class="text-[11px] font-mono text-[#6B7280]">{{ previewBatch.batch_code }}</div>
          <h3 class="text-[15px] font-bold text-[#111827] mt-0.5 mb-0">
            {{ store.tText(previewBatch.batch_label_i18n) }}
          </h3>
        </div>
        <button
          type="button"
          aria-label="Close close-up"
          class="w-7 h-7 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center shrink-0 cursor-pointer"
          @click="previewBatch = null"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <div class="w-full h-52 rounded-[14px] overflow-hidden border border-black/[0.08] bg-[#F5F6F8]">
        <HardwarePartVisual
          mode="batch"
          :short-code="store.product?.short_code || ''"
          :img-url="previewBatch.batch_thumb_url"
          class="w-full h-full"
        />
      </div>

      <button
        type="button"
        class="w-full h-11 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white font-bold text-xs flex items-center justify-center gap-1.5 cursor-pointer transition"
        @click="chooseFromPreview(previewBatch.guide_id)"
      >
        <Check class="w-4 h-4" />
        <span>
          {{
            previewBatch.guide_id === store.activeGuideId
              ? (store.lang === 'zh' ? '当前已选用此款式' : store.lang === 'de' ? 'Aktuell ausgewählt' : 'Currently Selected')
              : (store.lang === 'zh' ? '确认使用此批次' : store.lang === 'de' ? 'Diese Version wählen' : 'Use this version')
          }}
        </span>
      </button>
    </div>
  </van-popup>
</template>

<script setup lang="ts">
import { Check, X, ZoomIn } from 'lucide-vue-next'
import { ref } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useGuideStore } from '../stores/useGuideStore'
import type { BatchSummary } from '../types/guide'
import HardwarePartVisual from './HardwarePartVisual.vue'

defineProps<{ show: boolean }>()
const emit = defineEmits<{ (e: 'update:show', v: boolean): void }>()

const route = useRoute()
const router = useRouter()
const store = useGuideStore()
const previewBatch = ref<BatchSummary | null>(null)

function choose(guideId: string) {
  store.selectBatch(guideId)
  router.replace({ path: route.path, query: store.guideQuery(route.query) })
  emit('update:show', false)
}

function chooseFromPreview(guideId: string) {
  previewBatch.value = null
  choose(guideId)
}
</script>
