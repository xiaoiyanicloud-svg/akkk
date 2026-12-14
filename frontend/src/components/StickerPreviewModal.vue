<template>
  <van-popup
    :show="show"
    teleport="body"
    position="center"
    class="w-[92vw] max-w-[400px] rounded-2xl overflow-hidden bg-white p-4 space-y-3.5"
    @update:show="$emit('update:show', $event)"
  >
    <div class="flex items-center justify-between">
      <h3 class="font-bold text-sm text-zinc-900">
        {{ lang === 'zh' ? '印刷级防水机身贴纸预览（1机1平面）' : 'Print-Ready Flat Chassis Label SVG' }}
      </h3>
      <button
        type="button"
        class="w-7 h-7 rounded-lg bg-stone-100 text-zinc-500 flex items-center justify-center"
        @click="$emit('update:show', false)"
      >
        <X class="w-4 h-4" />
      </button>
    </div>

    <div class="flex gap-2">
      <button
        type="button"
        class="flex-1 py-2 rounded-lg text-xs font-semibold border transition"
        :class="size === '50x30' ? 'bg-zinc-900 text-white border-zinc-900' : 'bg-stone-50 text-zinc-700 border-stone-200'"
        @click="size = '50x30'"
      >
        50×30mm 标准卷筒
      </button>
      <button
        type="button"
        class="flex-1 py-2 rounded-lg text-xs font-semibold border transition"
        :class="size === '60x40' ? 'bg-zinc-900 text-white border-zinc-900' : 'bg-stone-50 text-zinc-700 border-stone-200'"
        @click="size = '60x40'"
      >
        60×40mm 加大卷筒
      </button>
    </div>

    <div class="p-3 bg-stone-100 rounded-xl flex justify-center border border-stone-200">
      <img v-if="stickerUrl" :src="stickerUrl" alt="Sticker SVG" class="max-w-full h-auto shadow-xs" />
    </div>

    <p class="text-[11px] text-zinc-500 leading-relaxed">
      耐 -30℃~120℃ 强粘油胶哑银 PET · 仅贴控制面板旁或水箱正面永久平面（严禁贴在一次性保护膜上）。
    </p>

    <a
      v-if="downloadUrl"
      :href="downloadUrl"
      class="w-full h-11 rounded-xl bg-zinc-900 text-white font-semibold text-xs flex items-center justify-center gap-1.5"
    >
      <Download class="w-3.5 h-3.5" />
      <span>下载矢量 SVG 印刷文件</span>
    </a>
  </van-popup>
</template>

<script setup lang="ts">
import { Download, X } from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { useGuideStore } from '../stores/useGuideStore'

const props = defineProps<{
  show: boolean
  shortCode?: string
  compliance?: string
}>()
defineEmits<{ (e: 'update:show', v: boolean): void }>()

const store = useGuideStore()
const size = ref<'50x30' | '60x40'>('50x30')
const lang = computed(() => store.lang || 'zh')

const code = computed(() => props.shortCode || store.product?.short_code || '')
const comp = computed(() => props.compliance || store.product?.channel_compliance_profile || 'STANDARD_DIRECT')

const stickerUrl = computed(() => {
  if (!code.value) return ''
  return `/api/v1/sticker/${code.value}.svg?size=${size.value}&lang=${lang.value}&compliance=${comp.value}`
})

const downloadUrl = computed(() => (stickerUrl.value ? `${stickerUrl.value}&download=1` : ''))
</script>
