<template>
  <div class="p-3.5 space-y-3.5 flex-1 flex flex-col">
    <div v-if="!voucher" class="p-6 ak-card rounded-2xl text-center space-y-3">
      <div class="text-sm font-bold text-slate-800">
        {{ store.lang === 'zh' ? '当前会话暂无已签发补发口令' : 'No Support Code Issued Yet' }}
      </div>
      <button
        type="button"
        class="px-4 py-2.5 rounded-xl bg-slate-900 text-white text-xs font-bold"
        @click="goHome"
      >
        {{ store.lang === 'zh' ? '返回产品主页排查' : 'Back to Product Home' }}
      </button>
    </div>

    <div v-else class="space-y-3.5">
      <!-- Authentic Perforated Official Dispatch & Warranty Ticket -->
      <section class="bg-white rounded-2xl border border-slate-300/90 overflow-hidden shadow-md">
        <!-- Ticket Dark Header -->
        <div class="bg-slate-900 text-white px-4 py-3.5 flex items-center justify-between gap-2">
          <div class="flex items-center gap-2 min-w-0">
            <ShieldCheck class="w-4 h-4 text-emerald-400 shrink-0" />
            <span class="text-xs font-bold tracking-wide truncate">{{ t('voucher.title') }}</span>
          </div>
          <span class="text-[10px] text-slate-400 font-mono tabular-nums shrink-0">
            SIG·{{ voucher.hmac_sig.slice(0, 8).toUpperCase() }}
          </span>
        </div>

        <!-- 3-Step Visual Buyer Conversion Guide -->
        <div class="bg-slate-50 border-b border-slate-200/80 px-3 py-2.5 grid grid-cols-3 gap-1.5 text-center">
          <div class="space-y-0.5">
            <div class="w-5 h-5 rounded-full bg-blue-600 text-white font-mono text-[10px] font-bold flex items-center justify-center mx-auto">
              1
            </div>
            <div class="text-[10px] font-bold text-slate-800 leading-tight">{{ t('voucher.step1') }}</div>
          </div>
          <div class="space-y-0.5">
            <div class="w-5 h-5 rounded-full bg-slate-900 text-white font-mono text-[10px] font-bold flex items-center justify-center mx-auto">
              2
            </div>
            <div class="text-[10px] font-bold text-slate-800 leading-tight">{{ t('voucher.step2') }}</div>
          </div>
          <div class="space-y-0.5">
            <div class="w-5 h-5 rounded-full bg-emerald-600 text-white font-mono text-[10px] font-bold flex items-center justify-center mx-auto">
              3
            </div>
            <div class="text-[10px] font-bold text-emerald-800 leading-tight">{{ t('voucher.step3') }}</div>
          </div>
        </div>

        <div class="p-4 space-y-4">
          <!-- Hero 4-Char Short Code Box -->
          <div class="text-center bg-gradient-to-b from-blue-50/70 to-slate-50 border-2 border-blue-200/90 rounded-2xl py-4 px-3">
            <div class="text-[10px] font-bold uppercase tracking-wider text-blue-800">
              {{ t('voucher.codeLabel') }}
            </div>
            <div class="text-[40px] leading-none font-black tracking-[0.22em] text-slate-950 mt-2 font-mono select-all tabular-nums">
              {{ voucher.voucher_no }}
            </div>
            <div class="mt-2 inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-100/80 text-emerald-900 text-[10px] font-semibold">
              <Check class="w-3 h-3 stroke-[2.5]" />
              <span>
                {{
                  store.lang === 'zh'
                    ? '客服输入此 4 位码即可秒调您的实拍图核销补寄'
                    : store.lang === 'de'
                      ? 'Support sieht Ihr Foto sofort über diesen 4-stelligen Code'
                      : 'Support agent sees your photo instantly via this 4-char code'
                }}
              </span>
            </div>
          </div>

          <!-- Perforated Divider with Side Cutouts -->
          <div class="ak-ticket-divider pt-3.5 space-y-3">
            <!-- Customer Photo Proof + Matched Spare Item -->
            <div class="flex items-center gap-3 p-2.5 rounded-xl bg-slate-50 border border-slate-200/90">
              <img
                :src="voucher.proof_image_url"
                alt="Proof capture"
                crossorigin="anonymous"
                class="w-20 h-16 rounded-lg object-cover border border-slate-200 shrink-0 bg-slate-200"
              />
              <div class="text-xs space-y-1 min-w-0 flex-1">
                <div class="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
                  {{ store.lang === 'zh' ? '拟补寄配件 / 诊断留档' : 'MATCHED SPARE / RECORD' }}
                </div>
                <div class="font-bold text-slate-900 truncate">
                  {{ voucher.matched_spare_name || voucher.matched_spare_sku || (store.lang === 'zh' ? '现场实拍照片已关联' : 'Photo Evidence Attached') }}
                </div>
                <div class="font-mono text-[10px] text-emerald-700 font-semibold">
                  {{ store.lang === 'zh' ? '无需寄回沉重整机' : 'NO FULL UNIT RETURN NEEDED' }}
                </div>
              </div>
            </div>

            <!-- Return to Original Store Order Chat Instruction -->
            <div class="p-3 rounded-xl bg-amber-50/90 border border-amber-200 text-xs text-amber-950 leading-relaxed flex items-start gap-2">
              <MessageSquare class="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
              <span>{{ voucher.return_channel_guide }}</span>
            </div>

            <!-- Neutral Notice -->
            <p class="text-[11px] text-slate-500 leading-relaxed px-0.5">
              {{ voucher.neutral_notice }}
            </p>
          </div>

          <!-- Pure Synchronous Copy Button (iOS Safari / WeChat Gesture-Safe) -->
          <button
            type="button"
            class="w-full h-14 rounded-2xl font-bold text-sm flex items-center justify-center gap-2 shadow-md active:scale-[0.99] transition"
            :class="
              copied
                ? 'bg-emerald-600 text-white'
                : 'bg-blue-600 hover:bg-blue-700 text-white'
            "
            @click="onCopySync"
          >
            <Check v-if="copied" class="w-4 h-4 stroke-[2.5]" />
            <Copy v-else class="w-4 h-4" />
            <span>{{ copied ? t('voucher.copied') : t('voucher.copyBtn') }}</span>
          </button>

          <button
            type="button"
            class="w-full h-10.5 rounded-xl border border-slate-300 bg-white text-slate-700 font-semibold text-xs flex items-center justify-center gap-1.5 hover:bg-slate-50 transition"
            @click="generateLongImage"
          >
            <Download class="w-3.5 h-3.5" />
            <span>{{ t('voucher.saveImgBtn') }}</span>
          </button>
        </div>
      </section>

      <!-- Canvas Long-Image Preview for Long-Press Save in iOS Safari / WeChat -->
      <div v-if="generatedCardDataUrl" class="ak-card rounded-2xl p-3 space-y-2 text-center">
        <img :src="generatedCardDataUrl" alt="Voucher image" class="w-full rounded-xl border border-slate-200 shadow-xs" />
        <p class="text-xs font-bold text-emerald-700">{{ t('voucher.saveTip') }}</p>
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
import { useRoute, useRouter } from 'vue-router'
import LegalFooter from '../components/LegalFooter.vue'
import { useGuideStore } from '../stores/useGuideStore'
import { copyTextSync } from '../utils/syncCopy'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const store = useGuideStore()

const voucher = computed(() => store.currentVoucher)
const copied = ref(false)
const generatedCardDataUrl = ref('')

function goHome() {
  const q: Record<string, string> = {}
  if (route.query.demo === '1') q.demo = '1'
  if (route.query.preview === '1') q.preview = '1'
  router.push({ path: `/s/${store.product?.short_code || 'ro600'}`, query: q })
}

// Strictly synchronous click handler (zero pre-await) for iOS Safari / WeChat compatibility
function onCopySync() {
  if (!voucher.value) return
  copyTextSync(voucher.value.copy_payload_text)
  copied.value = true
  window.setTimeout(() => {
    copied.value = false
  }, 3500)
}

function generateLongImage() {
  if (!voucher.value) return
  const v = voucher.value
  const canvas = document.createElement('canvas')
  canvas.width = 720
  canvas.height = 860
  const ctx = canvas.getContext('2d')!

  ctx.fillStyle = '#FFFFFF'
  ctx.fillRect(0, 0, 720, 860)

  ctx.fillStyle = '#0F172A'
  ctx.fillRect(0, 0, 720, 112)
  ctx.fillStyle = '#FFFFFF'
  ctx.font = 'bold 26px sans-serif'
  ctx.fillText('OFFICIAL PART DISPATCH VOUCHER', 36, 56)
  ctx.fillStyle = '#94A3B8'
  ctx.font = '18px monospace'
  ctx.fillText(`${store.product?.model_code || ''} · SIG ${v.hmac_sig.slice(0, 10).toUpperCase()}`, 36, 88)

  ctx.fillStyle = '#EFF6FF'
  ctx.fillRect(36, 138, 648, 146)
  ctx.strokeStyle = '#BFDBFE'
  ctx.lineWidth = 2
  ctx.strokeRect(36, 138, 648, 146)

  ctx.fillStyle = '#1E40AF'
  ctx.font = 'bold 18px sans-serif'
  ctx.fillText('4-CHAR SUPPORT CODE (SEND TO STORE CHAT)', 152, 174)
  ctx.fillStyle = '#0F172A'
  ctx.font = 'bold 68px monospace'
  ctx.fillText(v.voucher_no, 246, 252)

  ctx.fillStyle = '#1E293B'
  ctx.font = 'bold 22px sans-serif'
  ctx.fillText(`Spare / Item: ${v.matched_spare_name || v.matched_spare_sku || 'Photo Evidence'}`, 36, 330)
  ctx.fillStyle = '#475569'
  ctx.font = '20px sans-serif'
  ctx.fillText(`Status: ${v.verdict}  |  No Full Return Required`, 36, 366)

  const img = new Image()
  img.crossOrigin = 'anonymous'
  img.onload = () => {
    ctx.drawImage(img, 36, 398, 648, 376)
    ctx.fillStyle = '#64748B'
    ctx.font = '18px monospace'
    ctx.fillText(v.created_at, 36, 822)
    generatedCardDataUrl.value = canvas.toDataURL('image/jpeg', 0.92)
  }
  img.onerror = () => {
    generatedCardDataUrl.value = canvas.toDataURL('image/jpeg', 0.92)
  }
  img.src = v.proof_image_url
}
</script>
