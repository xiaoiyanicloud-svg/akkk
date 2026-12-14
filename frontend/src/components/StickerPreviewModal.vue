<template>
  <van-popup
    :show="show"
    teleport="body"
    position="center"
    class="w-[92vw] max-w-[400px] rounded-2xl overflow-hidden bg-white p-4 space-y-3"
    @update:show="$emit('update:show', $event)"
  >
    <div class="flex items-center justify-between">
      <h3 class="font-bold text-base text-slate-900">
        {{ store.lang === 'zh' ? '印刷级防水机身贴纸预览（1机1平面）' : 'Print-Ready Flat Chassis Label SVG' }}
      </h3>
      <button class="text-slate-400 px-2" @click="$emit('update:show', false)">✕</button>
    </div>

    <div class="flex gap-2">
      <button
        type="button"
        class="flex-1 py-2 rounded-lg text-xs font-bold border"
        :class="size === '50x30' ? 'bg-slate-900 text-white border-slate-900' : 'bg-slate-50 text-slate-700 border-slate-200'"
        @click="size = '50x30'"
      >
        50×30mm 标准卷筒
      </button>
      <button
        type="button"
        class="flex-1 py-2 rounded-lg text-xs font-bold border"
        :class="size === '60x40' ? 'bg-slate-900 text-white border-slate-900' : 'bg-slate-50 text-slate-700 border-slate-200'"
        @click="size = '60x40'"
      >
        60×40mm 加大卷筒
      </button>
    </div>

    <div class="p-3 bg-slate-100 rounded-xl flex justify-center border border-slate-200">
      <img :src="stickerUrl" alt="Sticker SVG" class="max-w-full h-auto shadow" />
    </div>

    <p class="text-[11px] text-slate-500 leading-relaxed">
      耐 -30℃~120℃ 强粘油胶哑银 PET · 仅贴控制面板旁或水箱正面永久平面（严禁贴在一次性撕膜上）。
    </p>

    <a
      :href="downloadUrl"
      class="block w-full text-center py-3 rounded-xl bg-blue-600 text-white font-bold text-sm"
    >
      下载矢量 SVG 印刷文件
    </a>
  </van-popup>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useGuideStore } from '../stores/useGuideStore'

defineProps<{ show: boolean }>()
defineEmits<{ (e: 'update:show', v: boolean): void }>()

const store = useGuideStore()
const size = ref<'50x30' | '60x40'>('50x30')

const stickerUrl = computed(() => {
  if (!store.product) return ''
  return `/api/v1/sticker/${store.product.short_code}.svg?size=${size.value}&lang=${store.lang}&compliance=${store.product.channel_compliance_profile}`
})

const downloadUrl = computed(() => `${stickerUrl.value}&download=1`)
</script>
