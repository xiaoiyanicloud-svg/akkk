<template>
  <div v-if="store.product && store.activeBatch" class="flex-1 flex flex-col">
    <!-- 1. Edge-to-Edge Official Brand Verification Header -->
    <section class="bg-white px-4 py-4 border-b border-black/[0.06]">
      <div class="flex items-start gap-3">
        <div class="w-10 h-10 rounded-[11px] bg-[#111827] text-white flex items-center justify-center font-mono text-xs font-bold shrink-0">
          {{ brandInitial }}
        </div>
        <div class="flex-1 min-w-0">
          <div class="flex items-center gap-1.5 flex-wrap">
            <h2 class="text-[15px] font-bold tracking-[-0.01em] text-[#111827] leading-tight m-0">
              {{ store.tText(store.product.brand_name) }}
            </h2>
            <span class="inline-flex items-center gap-0.5 text-[11px] font-medium text-[#2563EB] shrink-0">
              <ShieldCheck class="w-3.5 h-3.5" />
              <span>{{ t('service.officialBadge') }}</span>
            </span>
          </div>
          <div class="text-xs text-[#6B7280] mt-1 leading-snug">
            {{ modelDisplayLine }}
          </div>
          <div class="text-[11px] text-[#9CA3AF] mt-1 leading-snug flex items-start justify-between gap-2">
            <span class="min-w-0 flex-1">{{ store.tText(store.activeBatch.batch_label_i18n) }}</span>
            <button
              v-if="store.product.batches.length > 1"
              type="button"
              class="shrink-0 text-[#2563EB] font-medium flex items-center gap-0.5 cursor-pointer"
              @click="showBatchModal = true"
            >
              <span>{{ t('landing.batchShortBtn') }}</span>
              <ChevronDown class="w-3 h-3" />
            </button>
          </div>
        </div>
      </div>
    </section>

    <!-- 2. Apple Support Native Inset Grouped Sections -->
    <div class="px-4 pt-4 pb-2 space-y-5 flex-1">
      <!-- Section A: Periodic Care Guide -->
      <section v-if="opsCount > 0" class="space-y-1.5">
        <h3 class="px-1 text-[12px] font-semibold text-[#6B7280] m-0">
          {{ t('service.carePartsTitle') }}
        </h3>
        <div class="ak-grouped-list overflow-hidden">
          <button
            type="button"
            class="w-full px-3.5 py-3 text-left flex items-center justify-between gap-3 active:bg-[#F5F6F8] transition cursor-pointer"
            @click="openCareSteps"
          >
            <div class="flex items-center gap-2.5 min-w-0">
              <RefreshCw class="w-4 h-4 text-[#2563EB] shrink-0" />
              <div class="min-w-0">
                <div class="text-[13px] font-semibold text-[#111827] truncate">{{ t('service.careGuideTitle') }}</div>
                <div class="text-[11px] text-[#6B7280] truncate mt-0.5">
                  {{ t('landing.metaInfo', { count: opsCount, mins: opsMins }) }}
                </div>
              </div>
            </div>
            <ChevronRight class="w-4 h-4 text-[#C4C9D2] shrink-0" />
          </button>
        </div>
      </section>

      <!-- Section B: OEM Spares & Consumables (Default first 3, expandable) -->
      <section v-if="store.product.spares.length" class="space-y-1.5">
        <h3 class="px-1 text-[12px] font-semibold text-[#6B7280] m-0">
          {{ t('service.partsListLabel') }}
        </h3>
        <div class="ak-grouped-list overflow-hidden divide-y divide-[#F1F3F5]">
          <button
            v-for="sp in visibleSpares"
            :key="sp.sku"
            type="button"
            class="w-full px-3.5 py-2.5 flex items-center justify-between gap-2.5 text-left active:bg-[#F5F6F8] transition cursor-pointer"
            @click="selectedSpare = sp"
          >
            <div class="flex items-center gap-2.5 min-w-0">
              <img
                v-if="sp.image_url"
                :src="sp.image_url"
                alt=""
                class="w-9 h-9 rounded-[8px] object-cover border border-black/[0.06] bg-[#F8F9FA] shrink-0"
              />
              <div class="min-w-0">
                <div class="text-[13px] font-medium text-[#111827] truncate">{{ store.tText(sp.name_i18n) }}</div>
                <div class="text-[10.5px] font-mono text-[#9CA3AF] mt-0.5">SKU · {{ sp.sku }}</div>
              </div>
            </div>
            <ChevronRight class="w-4 h-4 text-[#C4C9D2] shrink-0" />
          </button>

          <button
            v-if="store.product.spares.length > 3"
            type="button"
            class="w-full px-3.5 py-2.5 text-center text-xs font-medium text-[#2563EB] active:bg-[#F5F6F8] transition cursor-pointer"
            @click="sparesExpanded = !sparesExpanded"
          >
            {{
              sparesExpanded
                ? (store.lang === 'zh' ? '收起配件清单' : 'Show Less')
                : (store.lang === 'zh' ? `展开全部 ${store.product.spares.length} 项配件` : `Show All ${store.product.spares.length} Parts`)
            }}
          </button>
        </div>
      </section>

      <!-- Section C: Official Service Commitments (Compact Inset Grouped List) -->
      <section class="space-y-1.5">
        <h3 class="px-1 text-[12px] font-semibold text-[#6B7280] m-0">
          {{ t('service.warrantyTitle') }}
        </h3>
        <div class="ak-grouped-list overflow-hidden divide-y divide-[#F1F3F5]">
          <div
            v-for="(item, idx) in renderedCommitments"
            :key="idx"
            class="px-3.5 py-2.5 flex items-start gap-2.5"
          >
            <PackageCheck v-if="idx === 0" class="w-4 h-4 text-[#2563EB] shrink-0 mt-0.5" />
            <Wrench v-else-if="idx === 1" class="w-4 h-4 text-[#374151] shrink-0 mt-0.5" />
            <ShieldCheck v-else class="w-4 h-4 text-[#374151] shrink-0 mt-0.5" />
            <div class="min-w-0 flex-1">
              <div class="text-[12.5px] font-semibold text-[#111827] leading-snug">{{ item.title }}</div>
              <div class="text-[11px] text-[#6B7280] mt-0.5 leading-snug">{{ item.desc }}</div>
            </div>
          </div>
        </div>
      </section>

      <!-- Section D: Contact Official Support -->
      <section v-if="contactValue" class="space-y-1.5">
        <h3 class="px-1 text-[12px] font-semibold text-[#6B7280] m-0">
          {{ store.product.emergency_contact.label || t('service.contactTitle') }}
        </h3>
        <div class="ak-grouped-list px-3.5 py-3 flex items-center justify-between gap-2.5">
          <div class="flex items-center gap-2.5 min-w-0">
            <PhoneCall class="w-4 h-4 text-[#111827] shrink-0" />
            <span class="text-xs font-mono font-medium text-[#111827] truncate select-all">
              {{ contactValue }}
            </span>
          </div>
          <button
            type="button"
            class="shrink-0 h-7 px-3 rounded-full bg-[#111827] text-white text-[11px] font-semibold flex items-center gap-1 cursor-pointer"
            @click="copyContact"
          >
            <Check v-if="contactCopied" class="w-3 h-3" />
            <span>{{ contactCopied ? t('service.contactCopied') : t('service.contactCopy') }}</span>
          </button>
        </div>
      </section>
    </div>

    <div class="mt-auto px-3.5 pb-2">
      <LegalFooter />
    </div>

    <BatchSelectModal v-model:show="showBatchModal" />

    <!-- Spare Detail Bottom Drawer -->
    <van-popup
      :show="Boolean(selectedSpare)"
      teleport="body"
      position="bottom"
      round
      class="max-w-[430px] mx-auto rounded-t-2xl!"
      :overlay-style="{ background: 'rgba(17, 24, 39, 0.45)' }"
      @update:show="(v: boolean) => { if (!v) selectedSpare = null }"
    >
      <div v-if="selectedSpare" class="p-4 pb-[calc(20px+env(safe-area-inset-bottom))] bg-white space-y-4">
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0 space-y-1">
            <h3 class="text-[15px] font-bold text-[#111827] truncate m-0">{{ store.tText(selectedSpare.name_i18n) }}</h3>
            <div class="flex items-center gap-2 flex-wrap">
              <span class="text-[11px] font-mono text-[#6B7280]">SKU · {{ selectedSpare.sku }}</span>
              <span
                class="px-2 py-0.5 rounded-[6px] text-[10.5px] font-semibold"
                :class="
                  selectedSpare.allow_free_claim !== false
                    ? 'bg-blue-50 text-[#2563EB]'
                    : 'bg-[#F3F4F6] text-[#374151]'
                "
              >
                {{
                  selectedSpare.allow_free_claim !== false
                    ? (store.lang === 'zh' ? '免费直补小件' : store.lang === 'de' ? 'Gratis-Kleinteil' : 'Free Spare Part')
                    : (store.lang === 'zh' ? '原厂周期耗材' : store.lang === 'de' ? 'Original-Verbrauchsteil' : 'OEM Consumable')
                }}
              </span>
            </div>
          </div>
          <button
            type="button"
            aria-label="Close"
            class="w-8 h-8 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center shrink-0 cursor-pointer"
            @click="selectedSpare = null"
          >
            <X class="w-4 h-4" />
          </button>
        </div>

        <div v-if="selectedSpare.image_url" class="w-full h-40 rounded-[12px] overflow-hidden border border-[#EAECF0] bg-[#F5F6F8]">
          <img
            :src="selectedSpare.image_url"
            alt=""
            class="w-full h-full object-contain"
          />
        </div>

        <div class="p-3 rounded-[12px] bg-[#F5F6F8] border border-[#EAECF0] space-y-1">
          <div class="text-[11px] font-semibold text-[#6B7280]">
            {{ store.lang === 'zh' ? '规格与更换周期说明' : store.lang === 'de' ? 'Spezifikation & Wechselintervall' : 'Spec & Replacement Cycle' }}
          </div>
          <div class="text-xs text-[#111827] leading-relaxed">
            {{ spareSpecText(selectedSpare) }}
          </div>
        </div>

        <div class="flex flex-col gap-2">
          <button
            v-if="selectedSpare.allow_free_claim !== false"
            type="button"
            class="w-full h-11 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white font-bold text-xs flex items-center justify-center gap-1.5 transition cursor-pointer"
            @click="applyFreeSpare(selectedSpare.sku)"
          >
            <Camera class="w-4 h-4" />
            <span>
              {{
                store.lang === 'zh'
                  ? '免费申请补发小件 · 拍照领 4 位口令'
                  : store.lang === 'de'
                    ? 'Gratis-Ersatz per Foto anfordern'
                    : 'Claim Free Spare · Snap Photo for Code'
              }}
            </span>
          </button>

          <a
            v-if="selectedSpare.reorder_url && !store.hideExternalLinks && !store.isAmazonPure"
            :href="selectedSpare.reorder_url"
            target="_blank"
            rel="noopener"
            class="w-full h-11 rounded-[12px] font-semibold text-xs flex items-center justify-center gap-1 transition"
            :class="
              selectedSpare.allow_free_claim === false
                ? 'bg-[#111827] hover:bg-slate-800 text-white'
                : 'border border-[#EAECF0] bg-white hover:bg-[#F5F6F8] text-[#2563EB]'
            "
            @click="onReorderClick(selectedSpare.sku)"
          >
            <span>
              {{
                store.lang === 'zh'
                  ? '原厂耗材复购直达'
                  : store.lang === 'de'
                    ? 'Original-Ersatzteil nachbestellen'
                    : 'Reorder Official Consumable'
              }}
            </span>
            <ChevronRight class="w-3.5 h-3.5" />
          </a>

          <p
            v-else-if="selectedSpare.allow_free_claim === false"
            class="text-[11.5px] text-[#6B7280] text-center leading-relaxed m-0 px-2"
          >
            {{
              store.lang === 'zh'
                ? `请记下原厂编号 ${selectedSpare.sku}，前往原购买平台店铺内搜索下单原装耗材。`
                : store.lang === 'de'
                  ? `Bitte suchen Sie nach der SKU ${selectedSpare.sku} direkt in Ihrem Bestell-Shop.`
                  : `Search SKU ${selectedSpare.sku} in your original store to order genuine OEM replacements.`
            }}
          </p>
        </div>
      </div>
    </van-popup>

    <GuidedCameraModal
      v-model:show="showCamera"
      step-id="__SERVICE_SPARE__"
      :spare-sku-hint="cameraSpareSku"
      :is-unboxing="true"
      @claimed="onClaimCreated"
    />
  </div>
</template>

<script setup lang="ts">
import {
  Camera,
  Check,
  ChevronDown,
  ChevronRight,
  PackageCheck,
  PhoneCall,
  RefreshCw,
  ShieldCheck,
  Wrench,
  X,
} from 'lucide-vue-next'
import { computed, onBeforeUnmount, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import BatchSelectModal from '../components/BatchSelectModal.vue'
import GuidedCameraModal from '../components/GuidedCameraModal.vue'
import LegalFooter from '../components/LegalFooter.vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { H5ClaimTicket, SparePartItem } from '../types/guide'
import { copyTextSync } from '../utils/syncCopy'
import { trackH5Event } from '../utils/telemetryQueue'

const { t } = useI18n()
const store = useGuideStore()
const route = useRoute()
const router = useRouter()

const showBatchModal = ref(false)
const contactCopied = ref(false)
let contactCopyTimer: number | null = null
const selectedSpare = ref<SparePartItem | null>(null)
const showCamera = ref(false)
const cameraSpareSku = ref<string | null>(null)
const sparesExpanded = ref(false)

const visibleSpares = computed(() => {
  const list = store.product?.spares || []
  return sparesExpanded.value ? list : list.slice(0, 3)
})

const brandInitial = computed(() => {
  const name = store.tText(store.product?.brand_name) || 'AK'
  return name.slice(0, 2).toUpperCase()
})

const modelDisplayLine = computed(() => {
  if (!store.product) return ''
  const name = (store.tText(store.product.product_name) || '').trim()
  const model = (store.product.model_code || '').trim()
  if (!model) return name
  if (name.toLowerCase().includes(model.toLowerCase())) return name
  return name ? `${name} · ${model}` : model
})

const opsSteps = computed(() => store.stepsForScene('daily_operation'))
const opsCount = computed(() => opsSteps.value.length)
const opsMins = computed(() => {
  const sum = opsSteps.value.reduce((acc, s) => acc + (Number(s.estimated_mins) || 0), 0)
  return sum > 0 ? sum : Math.max(2, opsCount.value)
})

const renderedCommitments = computed(() => {
  const custom = store.product?.service_commitments
  if (custom && custom.length) {
    return custom.map((c, idx) => {
      const title = store.tText(c.title)
      const desc = store.tText(c.desc)
      if (idx === 0 && !store.showNoReturnNotice) {
        return {
          title: store.lang === 'zh' ? '原厂配件技术核验' : store.lang === 'de' ? 'Original-Ersatzteilprüfung' : 'OEM Parts Verification',
          desc:
            store.lang === 'zh'
              ? '拍照提交现场情况生成核销口令，由官方客服协助核实配件规格与处理方案。'
              : 'Upload a site photo for a support code so official support can confirm exact part fitment.',
        }
      }
      return { title, desc }
    })
  }
  return [
    {
      title: store.showNoReturnNotice
        ? t('service.promise1Title')
        : store.lang === 'zh'
          ? '原厂配件技术核验'
          : store.lang === 'de'
            ? 'Original-Ersatzteilprüfung'
            : 'OEM Parts Verification',
      desc: store.showNoReturnNotice
        ? t('service.promise1Desc')
        : store.lang === 'zh'
          ? '拍照提交现场情况生成核销口令，由官方客服协助核实配件规格与处理方案。'
          : 'Upload a site photo for a support code so official support can confirm exact part fitment.',
    },
    { title: t('service.promise2Title'), desc: t('service.promise2Desc') },
    { title: t('service.promise3Title'), desc: t('service.promise3Desc') },
  ]
})

const contactValue = computed(() => {
  const ec = store.product?.emergency_contact
  if (!ec) return ''
  if (store.isAmazonPure || store.product?.region_profile === 'global') {
    return ec.email || ec.phone || ''
  }
  return ec.phone || ec.email || ''
})

function spareSpecText(sp: SparePartItem): string {
  if (typeof sp.spec_desc === 'string' && sp.spec_desc.trim()) return sp.spec_desc.trim()
  if (sp.spec_desc && typeof sp.spec_desc === 'object') {
    const txt = store.tText(sp.spec_desc)
    if (txt) return txt
  }
  return store.lang === 'zh'
    ? '原厂配套标准件，建议核对机身铭牌型号与 SKU 后使用。'
    : 'Genuine OEM part. Match SKU with your unit model label before installing.'
}

function contextQuery(extra?: Record<string, string>) {
  const q: Record<string, string> = { ...(extra || {}) }
  if (route.query.demo === '1') q.demo = '1'
  if (route.query.preview === '1') q.preview = '1'
  return q
}

function openCareSteps() {
  if (!store.product) return
  router.push({
    path: `/s/${store.product.short_code}/steps/daily_operation`,
    query: contextQuery(),
  })
}

function applyFreeSpare(sku: string) {
  selectedSpare.value = null
  cameraSpareSku.value = sku
  showCamera.value = true
}

function onClaimCreated(claim: H5ClaimTicket) {
  if (!store.product) return
  store.setCurrentClaim(claim)
  router.push({
    path: `/s/${store.product.short_code}/voucher`,
    query: contextQuery({ code: claim.code }),
  })
}

function onReorderClick(_sku: string) {
  trackH5Event(store.product?.product_id, 'REORDER_CLICK')
}

function copyContact() {
  if (!contactValue.value) return
  copyTextSync(contactValue.value)
  contactCopied.value = true
  if (contactCopyTimer !== null) window.clearTimeout(contactCopyTimer)
  contactCopyTimer = window.setTimeout(() => {
    contactCopied.value = false
    contactCopyTimer = null
  }, 2500)
}

onBeforeUnmount(() => {
  if (contactCopyTimer !== null) window.clearTimeout(contactCopyTimer)
})
</script>
