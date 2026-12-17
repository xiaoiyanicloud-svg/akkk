<template>
  <van-popup
    :show="show"
    teleport="body"
    position="center"
    round
    class="w-[92vw] max-w-[400px] rounded-[18px]! overflow-hidden bg-white border border-[#EAECF0]"
    :overlay-style="{ background: 'rgba(17, 24, 39, 0.55)' }"
    @update:show="$emit('update:show', $event)"
  >
    <div class="p-4 space-y-3.5 bg-white">
      <div class="flex items-start justify-between gap-2">
        <div class="min-w-0">
          <h3 class="font-bold text-[14px] text-[#111827] m-0">
            {{ previewLang === 'zh' ? '印刷级防水机身贴纸预览' : 'Print-Ready Flat Chassis Label SVG' }}
          </h3>
          <div class="mt-1 inline-flex items-center gap-1.5 text-[10.5px] font-semibold">
            <span
              class="px-2 py-0.5 rounded-[5px]"
              :class="
                isAmazonPure
                  ? 'bg-[#F3F4F6] text-[#111827]'
                  : 'bg-blue-50 text-[#2563EB]'
              "
            >
              {{
                previewLang === 'zh'
                  ? (isAmazonPure ? '亚马逊纯净合规 · 零外链' : '国内直连 · 302 入口隔离')
                  : (isAmazonPure ? 'Amazon Pure Support · Zero Links' : '302 Short-Entry Isolated')
              }}
            </span>
          </div>
        </div>
        <button
          type="button"
          aria-label="Close"
          class="w-7 h-7 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center shrink-0 cursor-pointer"
          @click="$emit('update:show', false)"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <div class="grid grid-cols-2 gap-2">
        <button
          type="button"
          class="py-2 rounded-[10px] text-xs font-semibold border transition cursor-pointer"
          :class="
            size === '50x30'
              ? 'bg-[#111827] text-white border-[#111827]'
              : 'bg-[#F5F6F8] text-[#374151] border-[#EAECF0]'
          "
          @click="size = '50x30'"
        >
          {{ previewLang === 'zh' ? '50×30mm 标准卷筒' : '50×30mm Standard Roll' }}
        </button>
        <button
          type="button"
          class="py-2 rounded-[10px] text-xs font-semibold border transition cursor-pointer"
          :class="
            size === '60x40'
              ? 'bg-[#111827] text-white border-[#111827]'
              : 'bg-[#F5F6F8] text-[#374151] border-[#EAECF0]'
          "
          @click="size = '60x40'"
        >
          {{ previewLang === 'zh' ? '60×40mm 加大卷筒' : '60×40mm Large Roll' }}
        </button>
      </div>

      <div class="p-3.5 cad-grid rounded-[14px] flex justify-center border border-[#EAECF0]">
        <img v-if="stickerUrl" :src="stickerUrl" alt="Sticker SVG" class="max-w-full h-auto" />
      </div>

      <p class="text-[11px] text-[#6B7280] leading-relaxed m-0">
        {{
          previewLang === 'zh'
            ? '耐 -30℃~120℃ 强粘油胶哑银 PET · 仅贴控制面板旁或水箱正面永久平面（严禁贴在一次性保护膜上）。'
            : 'Matte silver PET (-30°C to 120°C) · Apply ONLY to a permanent flat surface next to the panel (never on peelable protective film).'
        }}
      </p>

      <a
        v-if="downloadUrl"
        :href="downloadUrl"
        class="w-full h-11 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white font-bold text-xs flex items-center justify-center gap-1.5 transition"
      >
        <Download class="w-3.5 h-3.5" />
        <span>{{ previewLang === 'zh' ? '下载矢量 SVG 印刷文件' : 'Download Print Vector SVG' }}</span>
      </a>
    </div>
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

const code = computed(() => props.shortCode || store.product?.short_code || '')
const comp = computed(() => props.compliance || store.product?.channel_compliance_profile || 'STANDARD_DIRECT')
const isAmazonPure = computed(() => comp.value === 'AMAZON_PURE_SUPPORT')

const previewLang = computed(() => {
  if (props.shortCode && isAmazonPure.value) return 'en'
  return store.lang || 'zh'
})

const stickerUrl = computed(() => {
  if (!code.value) return ''
  return `/api/h5/models/${encodeURIComponent(code.value)}/sticker.svg?size=${size.value}&lang=${previewLang.value}`
})

const downloadUrl = computed(() => (stickerUrl.value ? `${stickerUrl.value}&download=1` : ''))
</script>
