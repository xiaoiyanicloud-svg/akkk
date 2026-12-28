<template>
  <div v-if="store.product && store.activeBatch" class="flex-1 flex flex-col">
    <!-- BRANCH A: Active Claim Exists -> Focus Exclusively on Boarding-Pass Voucher Card -->
    <template v-if="store.currentClaim">
      <div class="p-4 space-y-4 flex-1 flex flex-col">
        <section class="ak-grouped-list overflow-hidden">
          <!-- Top: Status & Model Identity -->
          <div class="px-4 py-3.5 flex items-center justify-between gap-2">
            <div class="min-w-0">
              <div class="flex items-center gap-2">
                <span
                  class="w-2 h-2 rounded-full shrink-0"
                  :class="isClaimVerified ? 'bg-emerald-500' : 'bg-[#2563EB]'"
                />
                <span class="text-xs font-semibold text-[#111827] truncate">
                  {{ t('aiParts.voucherCardTitle') }}
                </span>
                <span
                  class="text-[11px] font-medium shrink-0"
                  :class="isClaimVerified ? 'text-emerald-700' : 'text-[#2563EB]'"
                >
                  · {{ isClaimVerified ? t('aiParts.voucherStatusVerified') : t('aiParts.voucherStatusPending') }}
                </span>
              </div>
              <div class="text-[11px] font-mono text-[#6B7280] mt-0.5 truncate">
                {{ store.product.model_code }} · {{ store.currentClaim.part_name }}
              </div>
            </div>

            <button
              type="button"
              class="text-[11.5px] font-medium text-[#2563EB] flex items-center gap-0.5 shrink-0 cursor-pointer"
              @click="openFullVoucher"
            >
              <span>{{ t('aiParts.voucherDetail') }}</span>
              <ChevronRight class="w-3.5 h-3.5" />
            </button>
          </div>

          <!-- Perforated Ticket Divider + Center Oversized 4-Char Code & Thumbnail -->
          <div class="px-4 py-4 ak-ticket-divider">
            <div class="flex items-center justify-between gap-3">
              <div class="min-w-0">
                <div class="text-[11px] text-[#6B7280]">
                  {{ store.lang === 'zh' ? '4 位核销口令' : '4-Char Dispatch Code' }}
                </div>
                <div class="mt-1 text-[34px] leading-none font-mono font-black tracking-[0.2em] text-[#111827] select-all tabular-nums">
                  {{ store.currentClaim.code }}
                </div>
                <div v-if="store.currentClaim.remark" class="flex items-center gap-1.5 mt-2 flex-wrap">
                  <span class="text-[11px] text-emerald-700 font-medium truncate max-w-[165px]">
                    {{ store.lang === 'zh' ? '客服备注：' : 'Note: ' }}{{ store.currentClaim.remark }}
                  </span>
                  <button
                    type="button"
                    class="shrink-0 px-2 py-0.5 rounded-full bg-emerald-50 hover:bg-emerald-100 text-emerald-700 text-[10.5px] font-semibold inline-flex items-center gap-1 cursor-pointer transition"
                    @click="onCopyRemarkSync"
                  >
                    <Check v-if="remarkCopied" class="w-3 h-3" />
                    <Copy v-else class="w-3 h-3" />
                    <span>{{ remarkCopied ? (store.lang === 'zh' ? '已复制' : 'Copied') : (store.lang === 'zh' ? '复制单号' : 'Copy') }}</span>
                  </button>
                </div>
              </div>

              <button
                v-if="hasUsablePhoto"
                type="button"
                aria-label="Preview uploaded proof image"
                class="w-16 h-14 rounded-[10px] overflow-hidden border border-black/[0.08] shrink-0 bg-[#F8F9FA] relative flex items-center justify-center cursor-pointer"
                @click="showImageZoom = true"
              >
                <img
                  :src="store.currentClaim.photo_url"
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
                class="w-16 h-14 rounded-[10px] bg-[#F8F9FA] border border-black/[0.06] flex items-center justify-center shrink-0"
              >
                <PackageCheck class="w-5 h-5 text-[#2563EB]" />
              </div>
            </div>
          </div>

          <!-- Bottom: Primary Copy CTA + 3-Step Usage Guide -->
          <div class="px-4 pb-4 pt-1 space-y-3">
            <button
              type="button"
              class="w-full h-11 rounded-[12px] font-semibold text-[13px] flex items-center justify-center gap-1.5 active:scale-[0.99] transition cursor-pointer"
              :class="copied ? 'bg-[#2563EB] text-white' : 'bg-[#111827] hover:bg-slate-800 text-white'"
              @click="onCopyVoucherSync"
            >
              <Check v-if="copied" class="w-4 h-4 stroke-[2.5]" />
              <Copy v-else class="w-4 h-4" />
              <span>{{ copied ? t('aiParts.copiedTip') : t('aiParts.copyToSupport') }}</span>
            </button>

            <div class="grid grid-cols-3 divide-x divide-[#F1F3F5] pt-2 border-t border-[#F1F3F5] text-center">
              <div class="px-1">
                <div class="text-[10px] font-mono font-bold text-[#2563EB]">01</div>
                <div class="text-[10.5px] text-[#6B7280] mt-0.5">
                  {{ store.lang === 'zh' ? '复制口令' : 'Copy Code' }}
                </div>
              </div>
              <div class="px-1">
                <div class="text-[10px] font-mono font-bold text-[#111827]">02</div>
                <div class="text-[10.5px] text-[#6B7280] mt-0.5">
                  {{ store.lang === 'zh' ? '发给客服' : 'Send Support' }}
                </div>
              </div>
              <div class="px-1">
                <div class="text-[10px] font-mono font-bold text-emerald-600">03</div>
                <div class="text-[10.5px] text-[#6B7280] mt-0.5">
                  {{ store.lang === 'zh' ? '核实处理' : 'Seller review' }}
                </div>
              </div>
            </div>
          </div>
        </section>

        <!-- Secondary Entry to Reapply in Bottom Drawer -->
        <div class="text-center pt-1">
          <button
            type="button"
            class="inline-flex items-center gap-1.5 px-4 py-2 rounded-full border border-black/[0.08] bg-white hover:bg-[#F9FAFB] text-xs font-medium text-[#374151] active:scale-[0.98] transition cursor-pointer"
            @click="showApplyDrawer = true"
          >
            <Camera class="w-3.5 h-3.5 text-[#6B7280]" />
            <span>{{ t('aiParts.fallbackReapplyBtn') }}</span>
          </button>
        </div>
      </div>

      <!-- Reapply Secondary Bottom Drawer -->
      <van-popup
        v-model:show="showApplyDrawer"
        teleport="body"
        position="bottom"
        round
        class="max-w-[430px] mx-auto rounded-t-[18px]!"
        :overlay-style="{ background: 'rgba(17, 24, 39, 0.45)' }"
      >
        <div class="p-4 pb-[calc(20px+env(safe-area-inset-bottom))] bg-white space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="text-[15px] font-bold text-[#111827] m-0">
              {{ t('aiParts.fallbackReapplyBtn') }}
            </h3>
            <button
              type="button"
              aria-label="Close"
              class="w-7 h-7 rounded-full bg-[#F5F6F8] text-[#6B7280] flex items-center justify-center"
              @click="showApplyDrawer = false"
            >
              <X class="w-4 h-4" />
            </button>
          </div>

          <div v-if="freeClaimSpares.length" class="space-y-2">
            <div class="text-xs font-medium text-[#6B7280]">
              {{ store.lang === 'zh' ? '1. 选择受损或缺失配件' : store.lang === 'de' ? '1. Betroffenes Teil wählen' : '1. Select affected part' }}
            </div>
            <div class="flex flex-wrap gap-1.5">
              <button
                v-for="sp in freeClaimSpares"
                :key="sp.sku"
                type="button"
                class="px-3 py-1.5 rounded-full border text-xs font-medium transition cursor-pointer"
                :class="
                  selectedSpareSku === sp.sku
                    ? 'bg-[#111827] text-white border-[#111827]'
                    : 'bg-[#F5F6F8] text-[#111827] border-transparent hover:border-black/15'
                "
                @click="selectedSpareSku = selectedSpareSku === sp.sku ? null : sp.sku"
              >
                {{ store.tText(sp.name_i18n) }}
              </button>

              <button
                type="button"
                class="px-3 py-1.5 rounded-full border text-xs font-medium transition cursor-pointer"
                :class="
                  selectedSpareSku === null
                    ? 'bg-[#111827] text-white border-[#111827]'
                    : 'bg-[#F5F6F8] text-[#111827] border-transparent hover:border-black/15'
                "
                @click="selectedSpareSku = null"
              >
                {{ store.lang === 'zh' ? '其他配件 / 运输破损' : store.lang === 'de' ? 'Sonstiges / Transportschaden' : 'Other / Box Damage' }}
              </button>
            </div>
          </div>

          <button
            type="button"
            class="w-full h-11 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white font-semibold text-[13px] flex items-center justify-center gap-2 active:scale-[0.99] transition cursor-pointer"
            @click="openApplyPartCamera()"
          >
            <Camera class="w-4 h-4 shrink-0" />
            <span>{{ store.lang === 'zh' ? '2. 拍照生成 4 位核实口令' : store.lang === 'de' ? '2. Foto für 4-stelligen Code' : '2. Snap Photo for 4-Char Code' }}</span>
          </button>
        </div>
      </van-popup>
    </template>

    <section v-else-if="store.claimProgress || store.claimUnavailable" class="bg-white p-5 space-y-3">
      <h2>{{ store.lang==='zh'?'先核对已有申请':store.lang==='de'?'Antrag prüfen':'Check your existing request' }}</h2>
      <p>{{ store.claimProgress?.code }} {{ store.lang==='zh'?'请凭原申请回执查询，或回原订单联系店铺核实。':store.lang==='de'?'Mit dem Originalbeleg oder beim Händler prüfen.':'Use the original receipt or contact your seller.' }}</p>
    </section>
    <!-- BRANCH B: No Active Claim -> Clean Step-by-Step Application Flow (or Neutral Support if No Free-Claim Policy) -->
    <template v-else-if="!freeClaimSpares.length">
      <section class="bg-white px-4 py-4 border-b border-black/[0.06]">
        <h2 class="text-[16px] font-bold tracking-[-0.015em] text-[#111827] m-0">
          {{ store.lang === 'zh' ? '配件核实与支持' : store.lang === 'de' ? 'Ersatzteil-Prüfung & Support' : 'Part Verification & Support' }}
        </h2>
        <p class="text-[12px] text-[#6B7280] mt-1 leading-snug m-0">
          {{
            store.lang === 'zh'
              ? '当前机型未开通自动免费补件政策。如发现少件或配件损坏，请联系官方客服人工核实。'
              : store.lang === 'de'
                ? 'Für dieses Modell ist kein automatischer Gratis-Ersatz hinterlegt. Bitte kontaktieren Sie den Kundendienst.'
                : 'No free spare-claim policy is enabled for this model. Please contact official support for verification.'
          }}
        </p>
      </section>
      <div class="px-4 pt-5">
        <button
          type="button"
          class="w-full h-12 rounded-[14px] bg-[#111827] hover:bg-slate-800 text-white font-semibold text-[13.5px] flex items-center justify-center gap-2 cursor-pointer"
          @click="router.push({ path: `/s/${store.product.short_code}/service`, query: contextQuery() })"
        >
          <span>{{ store.lang === 'zh' ? '联系官方客服' : store.lang === 'de' ? 'Kundendienst kontaktieren' : 'Contact Official Support' }}</span>
        </button>
      </div>
    </template>

    <template v-else>
      <section class="bg-white px-4 py-4 border-b border-black/[0.06]">
        <h2 class="text-[16px] font-bold tracking-[-0.015em] text-[#111827] m-0">
          {{ store.lang === 'zh' ? '核实缺件或损坏' : store.lang === 'de' ? 'Ersatzteil prüfen lassen' : 'Ask about a missing or damaged part' }}
        </h2>
        <p class="text-[12px] text-[#6B7280] mt-1 leading-snug m-0">
          {{
            store.showNoReturnNotice
              ? (store.lang === 'zh'
                  ? '提交现场照片，店铺核实是否补发及费用'
                  : 'Share a photo for seller review. Fees and shipping require confirmation.')
              : (store.lang === 'zh'
                  ? '提交现场照片，生成联系店铺的 4 位口令'
                  : 'Snap 1 photo to generate a 4-char support code')
          }}
        </p>
      </section>

      <div class="px-4 pt-5 space-y-5 flex-1">
        <!-- Step 1: Compact Part Chip List -->
        <div v-if="freeClaimSpares.length" class="space-y-2.5">
          <div class="text-xs font-semibold text-[#6B7280]">
            {{ store.lang === 'zh' ? '1. 选择受损 / 缺失配件' : store.lang === 'de' ? '1. Betroffenes Teil wählen' : '1. Select affected part' }}
          </div>
          <div class="flex flex-wrap gap-2">
            <button
              v-for="sp in freeClaimSpares"
              :key="sp.sku"
              type="button"
              class="px-3 py-1.5 rounded-full border text-xs font-medium transition cursor-pointer"
              :class="
                selectedSpareSku === sp.sku
                  ? 'bg-[#111827] text-white border-[#111827]'
                  : 'bg-white text-[#111827] border-black/[0.08] hover:border-black/25'
              "
              @click="selectedSpareSku = selectedSpareSku === sp.sku ? null : sp.sku"
            >
              {{ store.tText(sp.name_i18n) }}
            </button>

            <button
              type="button"
              class="px-3 py-1.5 rounded-full border text-xs font-medium transition cursor-pointer"
              :class="
                selectedSpareSku === null
                  ? 'bg-[#111827] text-white border-[#111827]'
                  : 'bg-white text-[#111827] border-black/[0.08] hover:border-black/25'
              "
              @click="selectedSpareSku = null"
            >
              {{ store.lang === 'zh' ? '其他配件 / 运输破损' : store.lang === 'de' ? 'Sonstiges / Transportschaden' : 'Other / Box Damage' }}
            </button>
          </div>
        </div>

        <!-- Step 2: Camera CTA -->
        <div class="space-y-2.5">
          <div class="text-xs font-semibold text-[#6B7280]">
            {{
              freeClaimSpares.length
                ? (store.lang === 'zh' ? '2. 拍照生成 4 位核实口令' : store.lang === 'de' ? '2. Foto für 4-stelligen Code' : '2. Snap photo for 4-char code')
                : (store.lang === 'zh' ? '拍照生成 4 位核实口令' : store.lang === 'de' ? 'Foto für 4-stelligen Code' : 'Snap photo for 4-char code')
            }}
          </div>

          <button
            type="button"
            class="w-full h-12 rounded-[14px] bg-[#111827] hover:bg-slate-800 text-white font-semibold text-[13.5px] flex items-center justify-center gap-2 active:scale-[0.99] transition cursor-pointer"
            @click="openApplyPartCamera()"
          >
            <Camera class="w-4 h-4 shrink-0" />
            <span>{{ t('aiParts.fallbackIssueBtn') }}</span>
          </button>

          <div class="text-center text-[11px] text-[#9CA3AF] pt-1">
            {{
              store.lang === 'zh'
                ? '01 拍件留证 → 02 复制 4 位口令 → 03 客服核实处理'
                : '01 Snap Photo → 02 Copy 4-Char Code → 03 Seller review'
            }}
          </div>
          <p class="text-center text-[10.5px] text-[#9CA3AF] m-0">
            {{
              store.lang === 'zh'
                ? '仅拍局部配件，勿拍人脸/面单，72h 自动销毁'
                : store.lang === 'de'
                  ? 'Nur Bauteil fotografieren, keine Gesichter/Etiketten, 72h Auto-Löschung'
                  : 'Photo part only (no faces/shipping labels) · Auto-deleted after 72h'
            }}
          </p>
        </div>
      </div>
    </template>

    <!-- Proof Image Fullscreen Preview Modal -->
    <van-popup
      v-model:show="showImageZoom"
      teleport="body"
      round
      class="max-w-[400px] w-[90%]"
    >
      <div class="p-3 bg-white space-y-2.5">
        <div class="flex items-center justify-between">
          <span class="text-xs font-bold text-[#111827]">
            {{ store.lang === 'zh' ? '现场实拍凭证图' : 'Uploaded Proof Photo' }}
          </span>
          <button
            type="button"
            aria-label="Close preview"
            class="w-7 h-7 rounded-lg bg-[#F5F6F8] text-[#6B7280] flex items-center justify-center"
            @click="showImageZoom = false"
          >
            <X class="w-4 h-4" />
          </button>
        </div>
        <img
          v-if="store.currentClaim?.photo_url"
          :src="store.currentClaim.photo_url"
          alt=""
          class="w-full max-h-[65vh] object-contain rounded-[12px] bg-slate-100"
        />
      </div>
    </van-popup>

    <GuidedCameraModal
      v-model:show="showCamera"
      step-id="__UNBOXING__"
      :spare-sku-hint="selectedSpareSku"
      :is-unboxing="true"
      @claimed="onClaimCreated"
    />
  </div>
</template>

<script setup lang="ts">
import { Camera, Check, ChevronRight, Copy, PackageCheck, X } from 'lucide-vue-next'
import { showToast } from 'vant'
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import GuidedCameraModal from '../components/GuidedCameraModal.vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { H5ClaimTicket } from '../types/guide'
import { copyTextSync, formatSupportCopyScript } from '../utils/syncCopy'

const { t } = useI18n()
const store = useGuideStore()
const route = useRoute()
const router = useRouter()

const copied = ref(false)
const remarkCopied = ref(false)
const showCamera = ref(false)
const showApplyDrawer = ref(false)
const showImageZoom = ref(false)
const selectedSpareSku = ref<string | null>(null)
const claimImgLoaded = ref(false)
const claimImgBroken = ref(false)
let copyTimer: number | null = null
let remarkCopyTimer: number | null = null

const freeClaimSpares = computed(() =>
  (store.product?.spares || []).filter((sp) => sp.allow_free_claim === true),
)

watch(
  [() => route.query.sku, freeClaimSpares],
  ([sku]) => {
    if (typeof sku === 'string' && sku.trim()) {
      const cleaned = sku.trim()
      if (freeClaimSpares.value.some((sp) => sp.sku === cleaned)) {
        selectedSpareSku.value = cleaned
      } else {
        selectedSpareSku.value = null
      }
      if (store.currentClaim) {
        showApplyDrawer.value = true
      }
    }
  },
  { immediate: true },
)

watch(
  () => store.currentClaim?.photo_url,
  () => {
    claimImgLoaded.value = false
    claimImgBroken.value = false
  },
)

onMounted(() => {
  if (store.currentClaim?.code) {
    store.syncClaimStatus()
  }
})

const isClaimVerified = computed(() => store.currentClaim?.status === 'VERIFIED')

const hasUsablePhoto = computed(() => {
  const url = store.currentClaim?.photo_url
  return Boolean(url && !claimImgBroken.value)
})

function onClaimImgLoad(e: Event) {
  const img = e.target as HTMLImageElement
  if (!img.naturalWidth || !img.naturalHeight) {
    claimImgBroken.value = true
    return
  }
  claimImgLoaded.value = true
}

function contextQuery(extra?: Record<string, string>) {
  const q: Record<string, string> = { ...(extra || {}) }
  if (route.query.demo === '1') q.demo = '1'
  if (route.query.preview === '1') q.preview = '1'
  return q
}

function openFullVoucher() {
  if (!store.product) return
  router.push({
    path: `/s/${store.product.short_code}/voucher`,
    query: contextQuery(store.currentClaim ? { code: store.currentClaim.code } : undefined),
  })
}

function onCopyVoucherSync() {
  if (!store.currentClaim || !store.product) return
  const modelName = store.tText(store.product.product_name) || store.product.model_code
  const script = formatSupportCopyScript(store.currentClaim, modelName, store.lang)
  copyTextSync(script)
  copied.value = true
  showToast({ message: t('aiParts.copiedToast'), duration: 2600 })
  if (copyTimer !== null) window.clearTimeout(copyTimer)
  copyTimer = window.setTimeout(() => {
    copied.value = false
    copyTimer = null
  }, 3200)
}

function onCopyRemarkSync() {
  if (!store.currentClaim?.remark) return
  copyTextSync(store.currentClaim.remark)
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

onBeforeUnmount(() => {
  if (copyTimer !== null) window.clearTimeout(copyTimer)
  if (remarkCopyTimer !== null) window.clearTimeout(remarkCopyTimer)
})

function openApplyPartCamera() {
  showApplyDrawer.value = false
  showCamera.value = true
}

function onClaimCreated(claim: H5ClaimTicket) {
  showApplyDrawer.value = false
  store.setCurrentClaim(claim)
  window.scrollTo({ top: 0, behavior: 'smooth' })
}
</script>
