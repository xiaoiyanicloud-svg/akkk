<template>
  <div class="p-4 space-y-4 flex-1 flex flex-col">
    <div v-if="!voucher" class="p-6 bg-white rounded-2xl border border-stone-200 text-center space-y-3">
      <div class="text-sm font-semibold text-zinc-700">当前会话暂无已签发口令</div>
      <button
        type="button"
        class="px-4 py-2.5 rounded-xl bg-zinc-900 text-white text-xs font-semibold"
        @click="router.push(`/s/${store.product?.short_code || 'ro600'}`)"
      >
        返回首页排查
      </button>
    </div>

    <div v-else class="space-y-4">
      <!-- Precision Hardware Support Slip -->
      <div class="bg-white rounded-2xl border border-zinc-900/80 overflow-hidden shadow-sm">
        <div class="bg-zinc-900 text-white px-4 py-3 flex items-center justify-between">
          <div class="flex items-center gap-2">
            <ShieldCheck class="w-4 h-4 text-emerald-400" />
            <span class="text-xs font-bold tracking-wide">{{ t('voucher.title') }}</span>
          </div>
          <span class="text-[11px] text-zinc-400 font-mono tabular-nums">HMAC {{ voucher.hmac_sig.slice(0, 8) }}</span>
        </div>

        <div class="p-4 space-y-4">
          <div class="text-center bg-stone-50 border border-stone-200 rounded-2xl py-4 px-3">
            <div class="text-[10px] font-mono uppercase tracking-wider text-zinc-500">{{ t('voucher.codeLabel') }}</div>
            <div class="text-4xl font-black tracking-[0.22em] text-zinc-900 mt-1.5 font-mono select-all tabular-nums">
              {{ voucher.voucher_no }}
            </div>
          </div>

          <div class="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-950 font-medium leading-relaxed">
            {{ voucher.neutral_notice }}
          </div>

          <!-- Customer Photo Evidence -->
          <div class="flex items-center gap-3 p-2.5 rounded-xl bg-stone-50 border border-stone-200">
            <img
              :src="voucher.proof_image_url"
              alt=""
              crossorigin="anonymous"
              class="w-20 h-16 rounded-lg object-cover border border-stone-200 shrink-0"
            />
            <div class="text-xs space-y-1 min-w-0">
              <div class="font-bold text-zinc-900 truncate">
                {{ voucher.matched_spare_name || voucher.matched_spare_sku || 'Evidence Attached' }}
              </div>
              <div class="font-mono text-[11px] text-zinc-500">VERDICT · {{ voucher.verdict }}</div>
            </div>
          </div>

          <!-- Return to Original Order Chat Guidance -->
          <div class="p-3 rounded-xl bg-stone-100 border border-stone-200/70 text-xs text-zinc-700 leading-relaxed flex items-start gap-2">
            <MessageSquare class="w-4 h-4 text-zinc-500 shrink-0 mt-0.5" />
            <span>{{ voucher.return_channel_guide }}</span>
          </div>

          <!-- Pure Synchronous Copy Button (iOS Safari Gesture-Safe) -->
          <button
            type="button"
            class="w-full h-14 rounded-2xl bg-blue-600 hover:bg-blue-700 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-xs active:scale-[0.99] transition"
            @click="onCopySync"
          >
            <Check v-if="copied" class="w-4 h-4 stroke-[2.5]" />
            <Copy v-else class="w-4 h-4" />
            <span>{{ copied ? t('voucher.copied') : t('voucher.copyBtn') }}</span>
          </button>

          <button
            type="button"
            class="w-full h-11 rounded-xl border border-stone-300 bg-white text-zinc-700 font-semibold text-xs flex items-center justify-center gap-1.5 hover:bg-stone-50"
            @click="generateLongImage"
          >
            <Download class="w-3.5 h-3.5" />
            <span>{{ t('voucher.saveImgBtn') }}</span>
          </button>
        </div>
      </div>

      <!-- Canvas Long-Image Preview for Long-Press Save in iOS Safari / WeChat -->
      <div v-if="generatedCardDataUrl" class="bg-white rounded-2xl border border-stone-200 p-3 space-y-2 text-center">
        <img :src="generatedCardDataUrl" alt="Voucher image" class="w-full rounded-xl border border-stone-200 shadow-xs" />
        <p class="text-xs font-semibold text-emerald-700">{{ t('voucher.saveTip') }}</p>
      </div>
    </div>

    <div class="mt-auto">
      <LegalFooter />
    </div>
  </div>
</template>

<script setup lang="ts">
import { Check, Copy, Download, MessageSquare, ShieldCheck } from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRouter } from 'vue-router'
import LegalFooter from '../components/LegalFooter.vue'
import { useGuideStore } from '../stores/useGuideStore'
import { copyTextSync } from '../utils/syncCopy'

const { t } = useI18n()
const router = useRouter()
const store = useGuideStore()

const voucher = computed(() => store.currentVoucher)
const copied = ref(false)
const generatedCardDataUrl = ref('')

// Strictly synchronous click handler (zero pre-await) for iOS Safari / WeChat compatibility
function onCopySync() {
  if (!voucher.value) return
  copyTextSync(voucher.value.copy_payload_text)
  copied.value = true
  window.setTimeout(() => {
    copied.value = false
  }, 3000)
}

function generateLongImage() {
  if (!voucher.value) return
  const v = voucher.value
  const canvas = document.createElement('canvas')
  canvas.width = 720
  canvas.height = 840
  const ctx = canvas.getContext('2d')!

  ctx.fillStyle = '#FFFFFF'
  ctx.fillRect(0, 0, 720, 840)

  ctx.fillStyle = '#18181B'
  ctx.fillRect(0, 0, 720, 108)
  ctx.fillStyle = '#FFFFFF'
  ctx.font = 'bold 28px sans-serif'
  ctx.fillText('OFFICIAL SUPPORT VOUCHER', 36, 66)

  ctx.fillStyle = '#F5F5F4'
  ctx.fillRect(36, 136, 648, 140)
  ctx.fillStyle = '#18181B'
  ctx.font = 'bold 64px monospace'
  ctx.fillText(v.voucher_no, 240, 224)

  ctx.fillStyle = '#27272A'
  ctx.font = '22px sans-serif'
  ctx.fillText(`Part: ${v.matched_spare_name || v.matched_spare_sku || 'See Photo'}`, 36, 320)
  ctx.fillText(`Verdict: ${v.verdict}  |  HMAC: ${v.hmac_sig.slice(0, 10)}`, 36, 360)

  const img = new Image()
  img.crossOrigin = 'anonymous'
  img.onload = () => {
    ctx.drawImage(img, 36, 396, 648, 360)
    ctx.fillStyle = '#52525B'
    ctx.font = '20px sans-serif'
    ctx.fillText(v.created_at, 36, 804)
    generatedCardDataUrl.value = canvas.toDataURL('image/jpeg', 0.9)
  }
  img.onerror = () => {
    generatedCardDataUrl.value = canvas.toDataURL('image/jpeg', 0.9)
  }
  img.src = v.proof_image_url
}
</script>
