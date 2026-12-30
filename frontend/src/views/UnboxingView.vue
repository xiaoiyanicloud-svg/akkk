<template>
  <div v-if="store.product && store.activeBatch" class="px-4 pt-4 space-y-4 pb-[calc(92px+env(safe-area-inset-bottom))]">
    <!-- Lightweight Callout when Entering via "Missing / Damaged Part" Quick Rescue -->
    <div
      v-if="isClaimFocus && hasFreeClaimPolicy"
      class="px-3.5 py-2.5 rounded-[12px] bg-[#FFFBF5] border border-black/[0.06] border-l-[3px] border-l-[#D97706] flex items-start gap-2.5"
    >
      <PackageCheck class="w-4 h-4 text-[#D97706] shrink-0 mt-0.5" />
      <div class="text-xs text-[#374151] leading-relaxed">
        <span class="font-bold text-[#111827]">
          {{
            store.lang === 'zh'
              ? '缺少或损坏的配件'
              : store.lang === 'de'
                ? 'Direkter Ersatzteil-Service: '
                : 'Missing or damaged parts · '
          }}
        </span>
        <span>
          {{
            store.lang === 'zh'
              ? '点击对应小件下方「缺损核实」，上传实拍图即可生成 4 位核实口令。'
              : store.lang === 'de'
                ? 'Tippen Sie beim fehlenden Teil auf „Teileprüfung“ und machen Sie ein Foto für Ihren 4-stelligen Code.'
                : 'Tap "Missing? Report a problem" on the affected part below and snap 1 photo to get your 4-char support code.'
          }}
        </span>
      </div>
    </div>

    <!-- 1. Environment / Spec Variant Selector (Grouped List) -->
    <section
      v-if="store.activeBatch.content.spec_options.length"
      class="space-y-1.5"
    >
      <h2 class="px-1 text-[12px] font-semibold text-[#6B7280] m-0">{{ t('unboxing.specTitle') }}</h2>

      <div class="ak-grouped-list overflow-hidden divide-y divide-[#F1F3F5]">
        <button
          v-for="sp in store.activeBatch.content.spec_options"
          :key="sp.key"
          type="button"
          class="w-full px-3.5 py-3 text-left text-[13px] font-medium flex items-center justify-between gap-2 transition cursor-pointer"
          :class="
            store.selectedSpec === sp.key
              ? 'bg-[#F9FAFB] text-[#111827] font-semibold'
              : 'bg-white text-[#374151] active:bg-[#F5F6F8]'
          "
          @click="store.selectSpec(sp.key)"
        >
          <span>{{ store.tText(sp.label) }}</span>
          <div class="flex items-center gap-2 shrink-0">
            <span class="text-[11px] font-mono text-[#6B7280] tabular-nums">
              {{ store.lang === 'zh' ? `${stepCountForSpec(sp.key)} 步` : `${stepCountForSpec(sp.key)} steps` }}
            </span>
            <span
              class="w-5 h-5 rounded-full flex items-center justify-center border shrink-0 transition"
              :class="
                store.selectedSpec === sp.key
                  ? 'bg-[#111827] border-[#111827] text-white'
                  : 'border-[#D1D5DB] bg-white'
              "
            >
              <Check v-if="store.selectedSpec === sp.key" class="w-3 h-3 stroke-[3]" />
            </span>
          </div>
        </button>
      </div>
    </section>

    <!-- 2. Visual Box Parts Checklist & 1-Tap Spare Dispatch -->
    <section v-if="parsedItems.length" class="space-y-2">
      <div class="flex items-center justify-between gap-2 px-1">
        <h2 class="text-[12px] font-semibold text-[#6B7280] m-0">{{ store.lang === 'zh' ? '核对随箱物品' : store.lang === 'de' ? 'Lieferumfang prüfen' : 'Check package contents' }}</h2>
        <button
          type="button"
          class="text-[11px] font-semibold px-2.5 py-1 rounded-full border transition flex items-center gap-1 cursor-pointer"
          :class="
            allItemsChecked
              ? 'bg-[#111827] border-[#111827] text-white'
              : 'bg-white border-black/[0.08] text-[#111827] hover:bg-[#F9FAFB]'
          "
          @click="toggleAllItems"
        >
          <Check class="w-3 h-3 stroke-[2.5]" />
          <span>{{ allItemsChecked ? t('unboxing.allCheckedDone') : t('unboxing.checkAllBtn') }}</span>
        </button>
      </div>

      <div class="ak-grouped-list p-3.5 space-y-3">
        <!-- Checked Progress Bar -->
        <div class="space-y-1.5">
          <div class="flex items-center justify-between text-[11.5px] font-semibold text-[#6B7280] tabular-nums">
            <span>{{ t('unboxing.tip') }}</span>
            <span class="shrink-0 ml-2 text-[#111827] font-mono">
              {{
                store.lang === 'zh'
                  ? `已核对 ${checkedCount}/${parsedItems.length} 件`
                  : `${checkedCount}/${parsedItems.length}`
              }}
            </span>
          </div>
          <div class="h-[3px] w-full rounded-full bg-black/[0.06] overflow-hidden">
            <div
              class="h-full rounded-full transition-all duration-200"
              :class="allItemsChecked ? 'bg-[#2563EB]' : 'bg-[#111827]'"
              :style="{ width: `${checkedProgressPct}%` }"
            />
          </div>
        </div>

        <div class="grid grid-cols-2 gap-2.5">
          <div
            v-for="item in parsedItems"
            :key="item.raw.id"
            class="rounded-[12px] border p-2.5 flex flex-col justify-between gap-2 transition cursor-pointer"
            :class="
              isChecked(item.raw.id)
                ? 'border-[#111827] bg-[#F9FAFB]'
                : 'border-black/[0.07] bg-white hover:border-black/20'
            "
            @click="toggleItem(item.raw.id)"
          >
            <div class="space-y-2">
              <div
                class="relative rounded-[10px] overflow-hidden border border-black/[0.06] h-22 group"
                @click.stop="item.raw.thumb_url ? openPartPreview(item) : toggleItem(item.raw.id)"
              >
                <HardwarePartVisual
                  mode="part"
                  :short-code="store.product.short_code"
                  :img-url="item.raw.thumb_url"
                  :alt="item.cleanName"
                  class="w-full h-full"
                />
                <!-- Quantity Pill Bottom-Left -->
                <span
                  v-if="item.qtyBadge"
                  class="absolute bottom-1.5 left-1.5 px-1.5 py-0.5 rounded-[6px] bg-[#111827]/85 text-white font-mono text-[10px] font-bold tabular-nums"
                >
                  {{ item.qtyBadge }}
                </span>
                <!-- Zoom Hint Pill Bottom-Right -->
                <span
                  v-if="item.raw.thumb_url"
                  class="absolute bottom-1.5 right-1.5 w-5 h-5 rounded-full bg-white/92 border border-black/[0.08] text-[#111827] flex items-center justify-center"
                >
                  <ZoomIn class="w-3 h-3" />
                </span>
                <!-- Checkmark Pill Top-Right -->
                <button
                  type="button"
                  aria-label="Toggle check"
                  class="absolute top-1.5 right-1.5 w-5 h-5 rounded-full flex items-center justify-center transition cursor-pointer"
                  :class="
                    isChecked(item.raw.id)
                      ? 'bg-[#111827] text-white'
                      : 'bg-white/95 text-[#D1D5DB] border border-black/[0.08]'
                  "
                  @click.stop="toggleItem(item.raw.id)"
                >
                  <Check class="w-3 h-3 stroke-[2.5]" />
                </button>
              </div>

              <div class="text-xs font-semibold text-[#111827] leading-snug px-0.5">
                {{ item.cleanName }}
              </div>
            </div>

            <button
              v-if="item.raw.spare_sku && isEligibleFreeSpare(item.raw.spare_sku)"
              type="button"
              class="w-full py-1.5 px-2 rounded-[8px] text-[11px] font-semibold flex items-center justify-center gap-1 transition cursor-pointer"
              :class="
                isClaimFocus
                  ? 'bg-blue-50 text-[#2563EB] hover:bg-blue-100/70'
                  : 'bg-[#F5F6F8] hover:bg-black/[0.05] text-[#111827]'
              "
              @click.stop="claimMissingPart(item.raw.spare_sku)"
            >
              <span>{{ t('unboxing.missingBtn') }}</span>
            </button>
          </div>
        </div>
      </div>
    </section>

    <section v-else class="ak-grouped-list p-4 text-sm text-[#4B5563]">
      {{ store.lang === 'zh' ? '本批次未提供随箱清单。如需确认物品，请联系店铺。' : store.lang === 'de' ? 'Keine Packliste für diese Variante. Bitte beim Händler nachfragen.' : 'No packing list for this version. Check with the seller if needed.' }}
    </section>

    <div
      v-if="voucherError"
      class="px-3.5 py-2.5 rounded-[12px] bg-[#FEF2F2] border border-[#FECACA] text-xs text-[#B91C1C] font-medium"
    >
      {{ voucherError }}
    </div>

    <!-- Fixed Bottom CTA (Wet-Hand >= 56px + Safe-Area) -->
    <div class="fixed bottom-0 inset-x-0 z-20 flex justify-center pointer-events-none">
      <div class="w-full max-w-[430px] bg-white/92 backdrop-blur-md border-t border-black/[0.06] px-4 pt-2.5 pb-[calc(10px+env(safe-area-inset-bottom))] pointer-events-auto">
        <button
          type="button"
          class="w-full min-h-14 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white font-bold text-sm flex items-center justify-center gap-1.5 active:scale-[0.99] transition cursor-pointer"
          :disabled="store.needsSpec"
          :class="{ 'opacity-60': store.needsSpec }"
          @click="startSteps"
        >
          <span>{{ nextLabel }}</span>
          <span v-if="installStepCount" class="text-xs font-mono text-slate-300 tabular-nums">
            ({{ store.lang === 'zh' ? `共 ${installStepCount} 步` : store.lang === 'de' ? `${installStepCount} Schritte` : `${installStepCount} steps` }})
          </span>
        </button>
      </div>
    </div>

    <!-- High-Res Part Detail Modal -->
    <van-popup
      :show="Boolean(previewItem)"
      teleport="body"
      position="center"
      class="w-[92vw] max-w-[390px] rounded-[18px] overflow-hidden bg-white border border-[#EAECF0]"
      :overlay-style="{ background: 'rgba(17, 24, 39, 0.52)' }"
      @update:show="(v: boolean) => { if (!v) previewItem = null }"
    >
      <div v-if="previewItem" class="p-4 space-y-3.5 bg-white">
        <div class="flex items-start justify-between gap-2">
          <div class="min-w-0">
            <div class="flex items-center gap-2">
              <h3 class="text-[15px] font-bold text-[#111827] m-0 truncate">{{ previewItem.cleanName }}</h3>
              <span
                v-if="previewItem.qtyBadge"
                class="px-1.5 py-0.5 rounded-[6px] bg-[#111827] text-white font-mono text-[10px] font-bold tabular-nums shrink-0"
              >
                {{ previewItem.qtyBadge }}
              </span>
            </div>
            <p v-if="previewSpecDesc" class="text-[12px] text-[#6B7280] mt-1 mb-0 leading-relaxed">
              {{ previewSpecDesc }}
            </p>
          </div>
          <button
            type="button"
            aria-label="Close"
            class="w-7 h-7 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center shrink-0"
            @click="previewItem = null"
          >
            <X class="w-4 h-4" />
          </button>
        </div>

        <div class="w-full h-52 rounded-[14px] overflow-hidden border border-black/[0.06] bg-[#F5F6F8]">
          <HardwarePartVisual
            mode="part"
            :short-code="store.product.short_code"
            :img-url="previewItem.raw.thumb_url"
            :alt="previewItem.cleanName"
            class="w-full h-full"
          />
        </div>

        <div class="flex gap-2">
          <button
            type="button"
            class="flex-1 h-11 rounded-[12px] border border-[#EAECF0] bg-[#F5F6F8] text-[#111827] font-semibold text-xs flex items-center justify-center gap-1.5 cursor-pointer"
            @click="togglePreviewChecked"
          >
            <Check class="w-3.5 h-3.5" />
            <span>
              {{
                isChecked(previewItem.raw.id)
                  ? (store.lang === 'zh' ? '取消已核对' : store.lang === 'de' ? 'Abwählen' : 'Uncheck')
                  : (store.lang === 'zh' ? '确认配件齐全' : store.lang === 'de' ? 'Als geprüft markieren' : 'Mark Checked')
              }}
            </span>
          </button>
          <button
            v-if="previewItem.raw.spare_sku && isEligibleFreeSpare(previewItem.raw.spare_sku)"
            type="button"
            class="flex-1 h-11 rounded-[12px] bg-[#111827] text-white font-semibold text-xs flex items-center justify-center gap-1.5 cursor-pointer"
            @click="claimFromPreview(previewItem.raw.spare_sku)"
          >
            <span>{{ t('unboxing.missingBtn') }}</span>
          </button>
        </div>
      </div>
    </van-popup>

    <GuidedCameraModal
      v-model:show="showCamera"
      step-id="__UNBOXING__"
      :spare-sku-hint="missingSku"
      :is-unboxing="true"
      @claimed="onMissingClaimCreated"
    />
  </div>
</template>

<script setup lang="ts">
import { Check, PackageCheck, X, ZoomIn } from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import GuidedCameraModal from '../components/GuidedCameraModal.vue'
import HardwarePartVisual from '../components/HardwarePartVisual.vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { H5ClaimTicket, UnboxingItem } from '../types/guide'

interface ParsedUnboxingItem {
  raw: UnboxingItem
  cleanName: string
  qtyBadge: string
}

const { t } = useI18n()
const store = useGuideStore()
const route = useRoute()
const router = useRouter()
const showCamera = ref(false)
const missingSku = ref<string | null>(null)
const voucherError = ref('')
const previewItem = ref<ParsedUnboxingItem | null>(null)

const isClaimFocus = computed(() => route.query.claim === '1')
const installStepCount = computed(() => store.stepsForScene('unboxing_install').length)
const hasFreeClaimPolicy = computed(
  () => (store.product?.spares || []).some((sp) => sp.allow_free_claim === true),
)

function isEligibleFreeSpare(sku?: string | null): boolean {
  if (!sku) return false
  return Boolean(store.product?.spares.some((s) => s.sku === sku && s.allow_free_claim === true))
}

function stepCountForSpec(specKey: string): number {
  const steps = store.activeBatch?.content.steps || []
  return steps.filter((s) => {
    if (s.scene !== 'unboxing_install') return false
    if (!specKey || !s.apply_specs.length) return true
    return s.apply_specs.includes(specKey)
  }).length
}

const parsedItems = computed<ParsedUnboxingItem[]>(() => {
  const items = store.activeBatch?.content.unboxing_items || []
  return items.map((raw) => {
    const full = store.tText(raw.name)
    const match = full.match(/([×xX]\s*\d+)\s*$/)
    const qtyBadge = match ? match[1].replace(/\s+/g, '') : ''
    const cleanName = match ? full.slice(0, match.index).trim() : full
    return { raw, cleanName, qtyBadge }
  })
})

const checkedCount = computed(() => {
  const validIds = new Set(parsedItems.value.map((p) => p.raw.id))
  return store.checkedUnboxingIds.filter((id) => validIds.has(id)).length
})

const checkedProgressPct = computed(() => {
  const total = parsedItems.value.length
  if (!total) return 0
  return Math.round((checkedCount.value / total) * 100)
})

const allItemsChecked = computed(() => {
  const items = store.activeBatch?.content.unboxing_items || []
  return items.length > 0 && items.every((i) => store.checkedUnboxingIds.includes(i.id))
})

const previewSpecDesc = computed(() => {
  if (!previewItem.value?.raw.spare_sku || !store.product) return ''
  const sp = store.product.spares.find((x) => x.sku === previewItem.value?.raw.spare_sku)
  if (!sp?.spec_desc) return ''
  if (typeof sp.spec_desc === 'string') return sp.spec_desc
  return store.tText(sp.spec_desc)
})

function openPartPreview(item: ParsedUnboxingItem) {
  previewItem.value = item
}

function togglePreviewChecked() {
  if (!previewItem.value) return
  toggleItem(previewItem.value.raw.id)
}

function claimFromPreview(sku: string) {
  previewItem.value = null
  claimMissingPart(sku)
}

function contextQuery(extra?: Record<string, string>) {
  return store.guideQuery(route.query, extra)
}

function isChecked(id: string) {
  return store.checkedUnboxingIds.includes(id)
}

function toggleItem(id: string) {
  if (isChecked(id)) {
    store.checkedUnboxingIds = store.checkedUnboxingIds.filter((x) => x !== id)
  } else {
    store.checkedUnboxingIds = [...store.checkedUnboxingIds, id]
  }
}

function toggleAllItems() {
  const items = store.activeBatch?.content.unboxing_items || []
  if (allItemsChecked.value) {
    store.checkedUnboxingIds = []
  } else {
    store.checkedUnboxingIds = items.map((i) => i.id)
  }
}

function claimMissingPart(sku: string) {
  if (!isEligibleFreeSpare(sku)) return
  missingSku.value = sku
  showCamera.value = true
}

function onMissingClaimCreated(claim: H5ClaimTicket) {
  if (!store.product) return
  voucherError.value = ''
  store.setCurrentClaim(claim)
  router.push({
    path: `/s/${store.product.short_code}/voucher`,
    query: contextQuery({ code: claim.code }),
  })
}

const nextLabel = computed(() => {
  if (store.needsSpec) return store.lang === 'zh' ? '请先核对上方规格' : store.lang === 'de' ? 'Bitte Variante wählen' : 'Please select your variant'
  if (!installStepCount.value) return store.lang === 'zh' ? '返回产品指南' : store.lang === 'de' ? 'Zur Anleitung' : 'Back to guide'
  if (allItemsChecked.value) return t('unboxing.startBtn')
  return store.lang === 'zh' ? '查看安装步骤' : store.lang === 'de' ? 'Montageschritte ansehen' : 'View installation steps'
})

function startSteps() {
  if (!store.product || store.needsSpec) return
  router.push({
    path: `/s/${store.product.short_code}` + (installStepCount.value ? '/steps/unboxing_install' : ''),
    query: contextQuery(),
  })
}
</script>
