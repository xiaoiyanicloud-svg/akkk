<template>
  <div class="px-4 pt-4 space-y-3.5 pb-[calc(92px+env(safe-area-inset-bottom))] flex-1 flex flex-col">
    <!-- Loading State -->
    <div v-if="syncing && !claim" class="ak-grouped-list p-6 text-center text-xs text-[#6B7280]">
      {{ store.lang === 'zh' ? '正在同步核销凭证状态...' : store.lang === 'de' ? 'Status wird synchronisiert...' : 'Syncing support code status...' }}
    </div>

    <!-- Empty State -->
    <div v-else-if="!claim" role="status" class="ak-grouped-list p-6 text-center space-y-3">
      <div v-if="store.claimProgress" class="space-y-2">
        <strong class="block font-mono text-3xl">{{ store.claimProgress.code }}</strong>
        <p>{{ store.claimProgress.status === 'VERIFIED' ? t('aiParts.voucherStatusVerified') : t('aiParts.voucherStatusPending') }}</p>
        <p class="text-sm text-[#4B5563]">
          {{ store.lang === 'zh' ? '仅凭口令可以查看进度。请回到申请时的原会话核实详情，或在购买平台联系店铺客服。' : store.lang === 'de' ? 'Der Code zeigt nur den Status. Öffnen Sie die ursprüngliche Sitzung für Details oder kontaktieren Sie den Verkäufer.' : 'The code only shows progress. Return to your original session for details or contact the seller.' }}
        </p>
      </div>
      <div v-else-if="store.claimUnavailable" class="text-sm text-[#4B5563]">
        {{ store.lang === 'zh' ? '暂时无法核实这条口令，请回原会话核对口令并检查网络。' : store.lang === 'de' ? 'Bitte prüfen Sie den Code in der ursprünglichen Sitzung und Ihre Verbindung.' : 'Check the code in your original session and your connection.' }}
      </div>
      <div v-else class="text-sm font-bold text-[#111827]">
        {{ store.lang === 'zh' ? '当前会话暂无已签发补发口令' : store.lang === 'de' ? 'Noch kein Support-Code erstellt' : 'No Support Code Issued Yet' }}
      </div>
      <button
        type="button"
        class="px-4 py-2.5 rounded-[12px] bg-[#111827] text-white text-xs font-bold cursor-pointer"
        @click="goHome"
      >
        {{ store.lang === 'zh' ? '返回产品主页排查' : store.lang === 'de' ? 'Zur Produkt-Startseite' : 'Back to Product Home' }}
      </button>
    </div>

    <div v-else class="space-y-3.5">
      <!-- Boarding-Pass / Work-Order Credential Card -->
      <section class="ak-grouped-list overflow-hidden">
        <!-- Top Status Tag + Sync Timestamp + Extra-Large Monospace 4-Char Code -->
        <div class="px-4 py-5 text-center space-y-2">
          <div class="flex justify-center items-center gap-2">
            <span
              class="inline-flex items-center gap-1.5 text-[11px] font-semibold"
              :class="isClaimVerified ? 'text-emerald-700' : 'text-[#2563EB]'"
            >
              <span
                class="w-1.5 h-1.5 rounded-full"
                :class="isClaimVerified ? 'bg-emerald-500' : 'bg-[#2563EB]'"
              />
              <span>{{ isClaimVerified ? t('aiParts.voucherStatusVerified') : t('aiParts.voucherStatusPending') }}</span>
            </span>

            <button
              type="button"
              class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-[#F5F6F8] hover:bg-black/[0.06] text-[10.5px] font-medium text-[#6B7280] cursor-pointer"
              :disabled="syncing"
              @click="refreshStatus"
            >
              <RefreshCw class="w-3 h-3" :class="syncing ? 'animate-spin' : ''" />
              <span>{{ store.lang === 'zh' ? '刷新状态' : store.lang === 'de' ? 'Aktualisieren' : 'Refresh' }}</span>
            </button>
          </div>

          <div v-if="syncTimeLabel" class="text-[10.5px] font-mono text-[#9CA3AF] tabular-nums">
            {{ store.lang === 'zh' ? `状态同步于 ${syncTimeLabel}` : store.lang === 'de' ? `Stand ${syncTimeLabel}` : `Synced at ${syncTimeLabel}` }}
          </div>

          <div class="text-[42px] leading-none font-mono font-black tracking-[0.22em] text-[#111827] select-all tabular-nums pt-1">
            {{ claim.code }}
          </div>

          <p class="text-[11px] text-[#6B7280] m-0">
            {{
              store.lang === 'zh'
                ? '免填订单号 · 复制发给原购买店铺客服即可核销'
                : store.lang === 'de'
                  ? 'Ohne Bestellnr. · Code direkt an den Verkäufer-Chat senden'
                  : 'No order # needed · Send to your store order chat to verify'
            }}
          </p>
        </div>

        <!-- Perforated Ticket Divider -->
        <div class="ak-ticket-divider mx-4" />

        <!-- Middle Key-Value Hairline Credential Details -->
        <div class="px-4 py-4 space-y-3">
          <div class="divide-y divide-[#F1F3F5]">
            <div class="py-2.5 first:pt-0 flex items-start justify-between gap-4">
              <span class="text-xs text-[#6B7280] shrink-0">
                {{ store.lang === 'zh' ? '机型' : store.lang === 'de' ? 'Modell' : 'Model' }}
              </span>
              <span class="text-xs font-semibold text-[#111827] text-right">
                {{ modelDisplay }}
              </span>
            </div>

            <div class="py-2.5 flex items-start justify-between gap-4">
              <span class="text-xs text-[#6B7280] shrink-0">
                {{ store.lang === 'zh' ? '申请配件' : store.lang === 'de' ? 'Ersatzteil' : 'Part' }}
              </span>
              <span class="text-xs font-semibold text-[#111827] text-right">
                {{ claim.part_name }}
              </span>
            </div>

            <div v-if="claim.fault_trace" class="py-2.5 flex items-start justify-between gap-4">
              <span class="text-xs text-[#6B7280] shrink-0">
                {{ store.lang === 'zh' ? '关联故障/说明' : store.lang === 'de' ? 'Anlass' : 'Related Issue' }}
              </span>
              <span class="text-xs font-semibold text-[#111827] text-right">
                {{ relatedFaultDisplay }}
              </span>
            </div>

            <div class="py-2.5 flex items-start justify-between gap-4">
              <span class="text-xs text-[#6B7280] shrink-0">
                {{ store.lang === 'zh' ? '生成时间' : store.lang === 'de' ? 'Erstellt' : 'Issued At' }}
              </span>
              <span class="text-xs font-mono font-semibold text-[#111827] text-right tabular-nums">
                {{ formatIso(claim.created_at) }}
              </span>
            </div>

            <div v-if="claim.verified_at" class="py-2.5 flex items-start justify-between gap-4">
              <span class="text-xs text-[#6B7280] shrink-0">
                {{ store.lang === 'zh' ? '核销时间' : store.lang === 'de' ? 'Verifiziert' : 'Verified At' }}
              </span>
              <span class="text-xs font-mono font-semibold text-emerald-700 text-right tabular-nums">
                {{ formatIso(claim.verified_at) }}
              </span>
            </div>

            <div v-if="claim.remark" class="py-2.5 flex items-center justify-between gap-3">
              <span class="text-xs text-[#6B7280] shrink-0">
                {{ store.lang === 'zh' ? '客服备注/单号' : store.lang === 'de' ? 'Hinweis' : 'CS Remark' }}
              </span>
              <div class="flex items-center gap-1.5 min-w-0 justify-end">
                <span class="text-xs font-mono font-semibold text-emerald-700 truncate">
                  {{ claim.remark }}
                </span>
                <button
                  type="button"
                  class="shrink-0 px-2 py-0.5 rounded-full bg-emerald-50 hover:bg-emerald-100 text-emerald-700 text-[10.5px] font-semibold inline-flex items-center gap-1 cursor-pointer transition"
                  @click="onCopyRemarkSync"
                >
                  <Check v-if="remarkCopied" class="w-3 h-3" />
                  <Copy v-else class="w-3 h-3" />
                  <span>
                    {{
                      remarkCopied
                        ? (store.lang === 'zh' ? '已复制' : store.lang === 'de' ? 'Kopiert' : 'Copied')
                        : (store.lang === 'zh' ? '复制单号' : store.lang === 'de' ? 'Kopieren' : 'Copy')
                    }}
                  </span>
                </button>
              </div>
            </div>

            <div class="py-2.5 last:pb-0 flex items-center justify-between gap-4">
              <span class="text-xs text-[#6B7280] shrink-0">
                {{ store.lang === 'zh' ? '现场实拍' : store.lang === 'de' ? 'Belegfoto' : 'Site Photo' }}
              </span>

              <button
                v-if="hasUsablePhoto"
                type="button"
                aria-label="Preview uploaded proof image"
                class="w-16 h-12 rounded-[10px] overflow-hidden border border-black/[0.08] bg-[#F8F9FA] shrink-0 relative flex items-center justify-center cursor-pointer"
                @click="showImageZoom = true"
              >
                <img
                  :src="claim.photo_url"
                  alt=""
                  class="w-full h-full object-cover"
                  :class="claimImgLoaded ? 'opacity-100' : 'opacity-0'"
                  @load="onClaimImgLoad"
                  @error="claimImgBroken = true"
                />
                <PackageCheck
                  v-if="!claimImgLoaded"
                  class="w-5 h-5 text-[#2563EB] absolute"
                />
              </button>

              <div
                v-else
                class="w-16 h-12 rounded-[10px] border border-black/[0.06] bg-[#F8F9FA] flex items-center justify-center shrink-0"
              >
                <PackageCheck class="w-5 h-5 text-[#2563EB]" />
              </div>
            </div>
          </div>

          <!-- Quiet Lightweight Channel Guidance -->
          <div class="px-3 py-2.5 rounded-[10px] bg-[#F9FAFB] border border-black/[0.06] border-l-[3px] border-l-[#2563EB] text-xs text-[#374151] leading-relaxed">
            {{ claim.return_channel_guide }}
          </div>

          <!-- Collapsible Order Platform Contact Path Guide (Strictly Isolated for Amazon / Global) -->
          <div class="rounded-[10px] border border-black/[0.06] bg-white overflow-hidden">
            <button
              type="button"
              class="w-full px-3 py-2.5 flex items-center justify-between gap-2 text-left text-xs font-semibold text-[#111827] hover:bg-[#F9FAFB] transition cursor-pointer"
              @click="showChannelGuide = !showChannelGuide"
            >
              <span>
                {{
                  store.lang === 'zh'
                    ? '各下单平台联系客服路径指引'
                    : store.lang === 'de'
                      ? 'So erreichen Sie den Verkäufer-Chat'
                      : 'How to Open Your Order Chat'
                }}
              </span>
              <ChevronDown
                class="w-3.5 h-3.5 text-[#6B7280] shrink-0 transition-transform duration-200"
                :class="showChannelGuide ? 'rotate-180' : ''"
              />
            </button>

            <div
              v-if="showChannelGuide"
              class="px-3 pb-3 pt-2 border-t border-[#F1F3F5] space-y-2 text-[11.5px] text-[#374151] leading-relaxed bg-[#F9FAFB]/60"
            >
              <div
                v-for="item in platformContactPaths"
                :key="item.platform"
                class="flex items-start gap-2"
              >
                <span class="shrink-0 font-semibold text-[#111827]">
                  {{ item.platform }}{{ store.lang === 'zh' ? '：' : ': ' }}
                </span>
                <span>{{ item.path }}</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Secondary Outline Save Long Image Action -->
      <button
        type="button"
        class="w-full h-10.5 rounded-[12px] border border-black/[0.08] bg-white hover:bg-[#F9FAFB] text-[#111827] font-semibold text-xs flex items-center justify-center gap-1.5 transition cursor-pointer"
        @click="generateLongImage"
      >
        <Download class="w-3.5 h-3.5 text-[#6B7280]" />
        <span>{{ t('voucher.saveImgBtn') }}</span>
      </button>
    </div>

    <!-- Fixed Bottom Primary CTA Bar (Wet-Hand >= 56px + Safe-Area) -->
    <div v-if="claim" class="fixed bottom-0 inset-x-0 z-20 flex justify-center pointer-events-none">
      <div class="w-full max-w-[430px] bg-white/92 backdrop-blur-md border-t border-black/[0.06] px-4 pt-2.5 pb-[calc(10px+env(safe-area-inset-bottom))] pointer-events-auto">
        <button
          type="button"
          class="w-full h-12 rounded-[12px] font-bold text-sm flex items-center justify-center gap-2 active:scale-[0.99] transition cursor-pointer"
          :class="copied ? 'bg-[#2563EB] text-white' : 'bg-[#111827] hover:bg-slate-800 text-white'"
          @click="onCopySync"
        >
          <Check v-if="copied" class="w-4 h-4 stroke-[2.5]" />
          <Copy v-else class="w-4 h-4" />
          <span>{{ copied ? t('voucher.copied') : t('voucher.copyBtn') }}</span>
        </button>
      </div>
    </div>

    <!-- Centered Long-Image Save Modal -->
    <van-popup
      v-model:show="showLongImageModal"
      teleport="body"
      position="center"
      round
      class="w-[92vw] max-w-[390px] rounded-[18px]! overflow-hidden bg-white"
      :overlay-style="{ background: 'rgba(17, 24, 39, 0.55)' }"
    >
      <div class="p-4 bg-white space-y-3">
        <div class="flex items-center justify-between gap-2">
          <div class="min-w-0">
            <h3 class="text-[14px] font-bold text-[#111827] m-0">
              {{ store.lang === 'zh' ? '长按图片保存 / 发给客服' : store.lang === 'de' ? 'Bild gedrückt halten zum Speichern' : 'Long-Press to Save & Send' }}
            </h3>
            <p class="text-[11px] text-[#6B7280] m-0 mt-0.5">
              {{ t('voucher.saveTip') }}
            </p>
          </div>
          <button
            type="button"
            aria-label="Close long image modal"
            class="w-7 h-7 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center shrink-0 cursor-pointer"
            @click="showLongImageModal = false"
          >
            <X class="w-4 h-4" />
          </button>
        </div>

        <div
          v-if="generatingImage"
          class="h-64 rounded-[12px] bg-[#F5F6F8] border border-black/[0.06] flex flex-col items-center justify-center gap-2 text-xs text-[#6B7280]"
        >
          <Loader2 class="w-6 h-6 text-[#2563EB] animate-spin" />
          <span>{{ store.lang === 'zh' ? '正在生成高清凭证长图...' : store.lang === 'de' ? 'Belegbild wird erstellt...' : 'Rendering voucher image...' }}</span>
        </div>

        <div
          v-else-if="generatedCardDataUrl"
          class="max-h-[60vh] overflow-y-auto rounded-[12px] border border-black/[0.08] bg-[#F5F6F8]"
        >
          <img :src="generatedCardDataUrl" alt="Voucher Long Card" class="w-full block" />
        </div>
      </div>
    </van-popup>

    <!-- Proof Image Fullscreen Preview Modal -->
    <van-popup
      v-model:show="showImageZoom"
      teleport="body"
      round
      class="max-w-[400px] w-[90%] rounded-[14px]!"
      :overlay-style="{ background: 'rgba(17, 24, 39, 0.45)' }"
    >
      <div class="p-3.5 bg-white space-y-2.5">
        <div class="flex items-center justify-between">
          <span class="text-xs font-bold text-[#111827]">
            {{ store.lang === 'zh' ? '现场实拍凭证图' : store.lang === 'de' ? 'Belegfoto' : 'Uploaded Proof Photo' }}
          </span>
          <button
            type="button"
            aria-label="Close preview"
            class="w-7 h-7 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center transition cursor-pointer"
            @click="showImageZoom = false"
          >
            <X class="w-4 h-4" />
          </button>
        </div>
        <img
          v-if="claim?.photo_url"
          :src="claim.photo_url"
          alt=""
          class="w-full max-h-[65vh] object-contain rounded-[12px] bg-[#F5F6F8]"
        />
      </div>
    </van-popup>
  </div>
</template>

<script setup lang="ts">
import { Check, ChevronDown, Copy, Download, Loader2, PackageCheck, RefreshCw, X } from 'lucide-vue-next'
import { showToast } from 'vant'
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import { useGuideStore } from '../stores/useGuideStore'
import { copyTextSync, formatSupportCopyScript } from '../utils/syncCopy'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const store = useGuideStore()

const claim = computed(() => store.currentClaim)
const syncing = ref(false)
const lastSyncedAt = ref<Date | null>(null)
const copied = ref(false)
const remarkCopied = ref(false)
const showChannelGuide = ref(false)
const showLongImageModal = ref(false)
const generatingImage = ref(false)
const generatedCardDataUrl = ref('')
const showImageZoom = ref(false)
const claimImgLoaded = ref(false)
const claimImgBroken = ref(false)
let copyTimer: number | null = null
let remarkCopyTimer: number | null = null
let fallbackTimer: number | null = null
let refreshId = 0

async function refreshStatus() {
  if (route.name !== 'voucher') return
  const current = ++refreshId
  const queryCode = route.query.code === undefined ? undefined
    : typeof route.query.code === 'string' ? route.query.code : ''
  syncing.value = true
  try {
    const ticket = await store.syncClaimStatus(queryCode)
    if (current === refreshId) lastSyncedAt.value = ticket ? new Date() : null
  } finally {
    if (current === refreshId) syncing.value = false
  }
}

watch(() => route.query.code, refreshStatus, { immediate: true })

watch(
  () => claim.value?.id,
  () => {
    clearCanvasTimer()
    showImageZoom.value = false
    showLongImageModal.value = false
    generatedCardDataUrl.value = ''
    generatingImage.value = false
    copied.value = false
    remarkCopied.value = false
    showChannelGuide.value = false
  },
  { flush: 'sync' },
)

watch(
  () => claim.value?.photo_url,
  () => {
    claimImgLoaded.value = false
    claimImgBroken.value = false
  },
)

const isClaimVerified = computed(() => claim.value?.status === 'VERIFIED')

const syncTimeLabel = computed(() => {
  if (!lastSyncedAt.value) return ''
  const d = lastSyncedAt.value
  const hh = String(d.getHours()).padStart(2, '0')
  const mi = String(d.getMinutes()).padStart(2, '0')
  const ss = String(d.getSeconds()).padStart(2, '0')
  return `${hh}:${mi}:${ss}`
})

const isCrossBorderPure = computed(
  () => store.isAmazonPure || store.hideExternalLinks || store.product?.region_profile === 'global',
)

const platformContactPaths = computed(() => {
  const l = store.lang
  if (isCrossBorderPure.value) {
    return [
      {
        platform: 'Amazon',
        path:
          l === 'de'
            ? 'Amazon App → Meine Bestellungen → Bestellung öffnen → Verkäufer kontaktieren → Code einfügen.'
            : l === 'zh'
              ? '打开 Amazon → Your Orders（我的订单）→ Contact Seller（联系卖家）→ 粘贴发送上方 4 位口令。'
              : 'Open Amazon → Your Orders → Select this item → Contact Seller → Paste your 4-char support code.',
      },
    ]
  }
  if (l === 'de') {
    return [
      {
        platform: 'Bestell-Chat',
        path: 'Bestellungs-App öffnen → Meine Bestellungen → Verkäufer kontaktieren → 4-stelligen Code einfügen.',
      },
    ]
  }
  if (l === 'en') {
    return [
      {
        platform: 'Store Chat',
        path: 'Open your shopping app → My Orders → Select this order → Contact Seller → Paste your 4-char code.',
      },
    ]
  }
  return [
    {
      platform: '淘宝 / 天猫',
      path: '我的淘宝 → 我的订单 → 进入对应商品订单 → 点击左下角「联系客服」粘贴发送口令。',
    },
    {
      platform: '京东',
      path: '我的 → 我的订单 → 找到对应商品订单 → 点击「联系商家 / 在线客服」发送口令。',
    },
    {
      platform: '拼多多',
      path: '个人中心 → 我的订单 → 点进商品订单详情 → 点击「联系商家」粘贴发送口令。',
    },
  ]
})

const hasUsablePhoto = computed(() => {
  const url = claim.value?.photo_url
  return Boolean(url && !claimImgBroken.value)
})

const modelDisplay = computed(() => {
  if (!store.product) return claim.value?.model_code || ''
  const name = store.tText(store.product.product_name)
  const model = store.product.model_code
  if (!name) return model
  if (name.toLowerCase().includes(model.toLowerCase())) return name
  return `${model} · ${name}`
})

const relatedFaultDisplay = computed(() => {
  const trace = (claim.value?.fault_trace || '').trim()
  if (!trace) return ''
  if (trace === '__UNBOXING__' || trace.startsWith('__UNBOXING__ |')) {
    const suffix = trace.includes('|') ? ` · ${trace.split('|').slice(1).join('|').trim()}` : ''
    const base = store.lang === 'zh' ? '开箱点检缺件' : store.lang === 'de' ? 'Fehlteil bei Lieferung' : 'Unboxing Missing Part'
    return `${base}${suffix}`
  }
  if (trace === '__SERVICE_SPARE__' || trace.startsWith('__SERVICE_SPARE__ |')) {
    const suffix = trace.includes('|') ? ` · ${trace.split('|').slice(1).join('|').trim()}` : ''
    const base = store.lang === 'zh' ? '配件专区申领' : store.lang === 'de' ? 'Ersatzteil-Anfrage' : 'Parts Service Claim'
    return `${base}${suffix}`
  }
  const fc = store.activeBatch?.content.fault_cards.find((c) => c.fault_id === trace)
  if (fc) return `${fc.error_code} · ${store.tText(fc.symptom_title)}`
  return trace
})

function formatIso(raw: string) {
  if (!raw) return '-'
  const d = new Date(raw)
  if (Number.isNaN(d.getTime())) return raw
  const yyyy = d.getFullYear()
  const mm = String(d.getMonth() + 1).padStart(2, '0')
  const dd = String(d.getDate()).padStart(2, '0')
  const hh = String(d.getHours()).padStart(2, '0')
  const mi = String(d.getMinutes()).padStart(2, '0')
  return `${yyyy}-${mm}-${dd} ${hh}:${mi}`
}

function onClaimImgLoad(e: Event) {
  const img = e.target as HTMLImageElement
  if (!img.naturalWidth || !img.naturalHeight) {
    claimImgBroken.value = true
    return
  }
  claimImgLoaded.value = true
}

function goHome() {
  const q: Record<string, string> = {}
  if (route.query.demo === '1') q.demo = '1'
  if (route.query.preview === '1') q.preview = '1'
  router.push({ path: `/s/${store.product?.short_code || 'ro600'}`, query: q })
}

// Strictly synchronous click handler (zero pre-await) for iOS Safari / WeChat compatibility
function onCopySync() {
  if (!claim.value || !store.product) return
  const modelName = store.tText(store.product.product_name) || store.product.model_code
  copyTextSync(formatSupportCopyScript(claim.value, modelName, store.lang))
  copied.value = true
  showToast({ message: t('aiParts.copiedToast'), duration: 2600 })
  if (copyTimer !== null) window.clearTimeout(copyTimer)
  copyTimer = window.setTimeout(() => {
    copied.value = false
    copyTimer = null
  }, 3500)
}

function onCopyRemarkSync() {
  if (!claim.value?.remark) return
  copyTextSync(claim.value.remark)
  remarkCopied.value = true
  showToast({
    message:
      store.lang === 'zh'
        ? '物流单号/备注已复制'
        : store.lang === 'de'
          ? 'Sendungsnr. / Hinweis kopiert'
          : 'Copied tracking / remark',
    duration: 2000,
  })
  if (remarkCopyTimer !== null) window.clearTimeout(remarkCopyTimer)
  remarkCopyTimer = window.setTimeout(() => {
    remarkCopied.value = false
    remarkCopyTimer = null
  }, 2800)
}

function clearCanvasTimer() {
  if (fallbackTimer !== null) {
    window.clearTimeout(fallbackTimer)
    fallbackTimer = null
  }
}

watch(showLongImageModal, (val) => {
  if (!val) clearCanvasTimer()
})

onBeforeUnmount(() => {
  if (copyTimer !== null) window.clearTimeout(copyTimer)
  if (remarkCopyTimer !== null) window.clearTimeout(remarkCopyTimer)
  clearCanvasTimer()
})

function generateLongImage() {
  if (!claim.value) return
  const c = claim.value
  const l = store.lang
  clearCanvasTimer()
  showLongImageModal.value = true
  generatingImage.value = true
  generatedCardDataUrl.value = ''

  const labels =
    l === 'zh'
      ? {
          header: '官方补件电子凭证单',
          codeHint: '4 位核销口令（发给店铺客服即可）',
          partPrefix: '申请配件：',
          statusPrefix: '状态：',
          verified: '已核销',
          pending: '待核销',
          noReturn: '免寄回整机',
        }
      : l === 'de'
        ? {
            header: 'OFFIZIELLER ERSATZTEIL-BELEG',
            codeHint: '4-STELLIGER CODE (FÜR VERKÄUFER-CHAT)',
            partPrefix: 'Ersatzteil: ',
            statusPrefix: 'Status: ',
            verified: 'VERIFIZIERT',
            pending: 'AUSSTEHEND',
            noReturn: 'Kein Komplett-Rückversand nötig',
          }
        : {
            header: 'OFFICIAL PART DISPATCH VOUCHER',
            codeHint: '4-CHAR SUPPORT CODE (SEND TO STORE CHAT)',
            partPrefix: 'Spare / Item: ',
            statusPrefix: 'Status: ',
            verified: 'VERIFIED',
            pending: 'PENDING',
            noReturn: 'No Full Return Required',
          }

  const drawBase = (includePhoto: HTMLImageElement | null) => {
    const canvas = document.createElement('canvas')
    canvas.width = 720
    canvas.height = 860
    const ctx = canvas.getContext('2d')!

    ctx.fillStyle = '#FFFFFF'
    ctx.fillRect(0, 0, 720, 860)

    ctx.fillStyle = '#111827'
    ctx.fillRect(0, 0, 720, 112)
    ctx.fillStyle = '#FFFFFF'
    ctx.font = 'bold 26px sans-serif'
    ctx.fillText(labels.header, 36, 56, 648)
    ctx.fillStyle = '#9CA3AF'
    ctx.font = '18px monospace'
    ctx.fillText(`${c.model_code} · SIG ${c.hmac_sig.slice(0, 10).toUpperCase()}`, 36, 88, 648)

    ctx.fillStyle = '#F5F6F8'
    ctx.fillRect(36, 138, 648, 146)
    ctx.strokeStyle = '#EAECF0'
    ctx.lineWidth = 2
    ctx.strokeRect(36, 138, 648, 146)

    ctx.fillStyle = '#2563EB'
    ctx.font = 'bold 18px sans-serif'
    ctx.textAlign = 'center'
    ctx.fillText(labels.codeHint, 360, 174, 620)
    ctx.fillStyle = '#111827'
    ctx.font = 'bold 68px monospace'
    ctx.fillText(c.code, 360, 252, 620)
    ctx.textAlign = 'left'

    ctx.fillStyle = '#111827'
    ctx.font = 'bold 22px sans-serif'
    ctx.fillText(`${labels.partPrefix}${c.part_name}`, 36, 330, 648)
    ctx.fillStyle = '#6B7280'
    ctx.font = '20px sans-serif'
    const stText = c.status === 'VERIFIED' ? labels.verified : labels.pending
    const statusLine = store.showNoReturnNotice
      ? `${labels.statusPrefix}${stText}  |  ${labels.noReturn}`
      : `${labels.statusPrefix}${stText}`
    ctx.fillText(statusLine, 36, 366, 648)

    if (includePhoto && includePhoto.naturalWidth > 0 && includePhoto.naturalHeight > 0) {
      const boxX = 36
      const boxY = 398
      const boxW = 648
      const boxH = 376
      ctx.fillStyle = '#F5F6F8'
      ctx.fillRect(boxX, boxY, boxW, boxH)
      const scale = Math.min(boxW / includePhoto.naturalWidth, boxH / includePhoto.naturalHeight)
      const dw = includePhoto.naturalWidth * scale
      const dh = includePhoto.naturalHeight * scale
      ctx.drawImage(includePhoto, boxX + (boxW - dw) / 2, boxY + (boxH - dh) / 2, dw, dh)
    }

    ctx.fillStyle = '#6B7280'
    ctx.font = '18px monospace'
    ctx.fillText(formatIso(c.created_at), 36, 822, 648)
    return canvas
  }

  let settled = false
  const finish = (photoEl: HTMLImageElement | null) => {
    if (settled || claim.value !== c || !showLongImageModal.value) return
    settled = true
    clearCanvasTimer()
    try {
      const canvas = drawBase(photoEl)
      generatedCardDataUrl.value = canvas.toDataURL('image/jpeg', 0.92)
    } catch {
      try {
        const cleanCanvas = drawBase(null)
        generatedCardDataUrl.value = cleanCanvas.toDataURL('image/jpeg', 0.92)
      } catch {
        generatedCardDataUrl.value = ''
      }
    } finally {
      generatingImage.value = false
    }
  }

  fallbackTimer = window.setTimeout(() => finish(null), 4000)

  const img = new Image()
  img.crossOrigin = 'anonymous'
  img.onload = () => finish(img)
  img.onerror = () => finish(null)
  img.src = c.photo_url
}
</script>
