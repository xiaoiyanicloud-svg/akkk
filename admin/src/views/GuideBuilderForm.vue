<template>
  <div class="flex-1 min-h-0 w-full max-w-full flex flex-col bg-[var(--ak-surface-canvas)] overflow-hidden overflow-x-hidden">
    <template v-if="loading && !workspace">
      <header class="h-[52px] shrink-0 bg-white border-b border-[#E5E7EB] px-4 flex items-center">
        <h1 class="text-[14px] font-semibold text-[#111827] m-0">产品指南</h1>
      </header>
      <div class="flex-1 flex items-center justify-center p-8 text-xs text-[#6B7280]">
        正在加载机型与编排配置...
      </div>
    </template>

    <GuideMaterials
      v-else-if="workspace && !editing"
      :key="JSON.stringify([selectedProductId, selectedGuideId])"
      v-model:category="materialCategory"
      :products="workspace.products"
      :product="activeProduct"
      :guide="activeGuide"
      :content="editableContent"
      :editor-dirty="isDirty"
      :preview-url="((activeProduct?.official_status === 'v1_published') || (activeProduct?.read_mode !== 'v1' && activeGuide?.content_confirmed_at && activeGuide?.is_active)) && primaryShortCode ? `${h5BaseUrl}/g/${primaryShortCode}` : ''"
      @create="showNewSkuModal = true"
      @product="requestProductChange"
      @batch="requestSelectGuide"
      @edit="openEditor"
      @apply="applyMaterial"
      @ai-import="openAiImportPlain"
      @send-to-ai="openAiImportWithMaterial"
      @refresh="loadWorkspace"
      @reload-product="reloadProduct"
    />

    <template v-else-if="workspace">
      <!-- 1. Single-Row 52px Unified Context Bar (+ Batch Manager Modal) -->
      <div class="relative z-20 shrink-0 w-full max-w-full min-w-0 bg-white">
        <GuideTopToolbar
          :selected-product-id="selectedProductId"
          :products="workspace.products"
          :active-product="activeProduct"
          :active-guide="activeGuide"
          :batch-meta="editableBatchMeta"
          :primary-short-code="primaryShortCode"
          :h5-base-url="h5BaseUrl"
          :saving="saving"
          :is-dirty="isDirty"
          :deleting-product="deletingProduct"
          :has-editable-content="Boolean(editableContent)"
          :outline-summary-label="mobileOutlineLabel"
          :edit-lang="editLang"
          :can-delete-current="canDeleteCurrentSelection"
          @materials="editing = false"
          @request-product-change="requestProductChange"
          @open-new-sku="showNewSkuModal = true"
          @open-ai-import="showAiImportModal = true"
          @request-select-guide="requestSelectGuide"
          @open-new-batch="showNewBatchModal = true"
          @upload-batch-thumb="onUploadBatchThumb"
          @toggle-batch-status="handleToggleBatchStatus"
          @request-delete-batch="requestDeleteBatch"
          @request-delete-product="requestDeleteProduct"
          @open-preview-drawer="showPreviewDrawer = true"
          @open-outline-drawer="showMobileOutlineDrawer = true"
          @save-draft="saveAllDraft"
          @open-authorize="openAuthorizeModal"
          @update:edit-lang="editLang = $event"
          @delete-current="requestDeleteCurrentSelection"
        />
      </div>

      <!-- 2. Three-Column Locked-Viewport Workbench -->
      <div
        v-if="activeGuide && editableContent"
        class="flex-1 min-h-0 w-full max-w-full min-w-0 flex overflow-hidden overflow-x-hidden"
      >
        <!-- Left Pane: 216px Structure Outline + Activated AI Audit Card -->
        <GuideOutlineSidebar
          :content="editableContent"
          :spares="commercialForm.spares"
          :selection="selection"
          @select="selection = $event"
          @add-step="addNewStep"
          @duplicate-step="duplicateStep"
          @move-step="moveStep"
          @add-fault="addFaultCard"
          @duplicate-fault="duplicateFaultCard"
          @add-spare="addSparePart"
        />

        <!-- Center Pane: Focused Desktop SaaS Editor -->
        <GuideItemEditor
          v-model:edit-lang="editLang"
          :product-id="activeProduct?.id"
          :model-name="activeProduct?.name_i18n?.zh || activeProduct?.model_code"
          :content="editableContent"
          :commercial-form="commercialForm"
          :selection="selection"
          :currency="activeProduct?.currency || 'CNY'"
          :template-type="activeProduct?.template_type || 'water_v1'"
          :brand-name="brandName"
          :open-recommend-parts-tick="openRecommendPartsTick"
          :audit-pulse="auditPulse"
          @delete-step="requestDeleteStep"
          @delete-fault="requestDeleteFault"
          @delete-spare="requestDeleteSpare"
          @add-step="addNewStep"
          @add-fault="addFaultCard"
          @add-spare="addSparePart"
          @select-spare="selection = { kind: 'spare', index: $event }"
        />

        <!-- Right Pane: 308px Real-Time Phone Preview (Permanent on >= 1200px) -->
        <aside
          class="hidden min-[1200px]:flex w-[308px] shrink-0 border-l border-[#E5E7EB] bg-[var(--ak-surface-canvas)] items-center justify-center p-2.5 overflow-hidden"
        >
          <GuideLivePreview
            v-model:edit-lang="editLang"
            :product="activeProduct"
            :active-guide="previewActiveGuide"
            :content="editableContent"
            :commercial-form="commercialForm"
            :selection="selection"
            :brand-name="brandName"
            :cross-border-mode="isCrossBorderMode"
          />
        </aside>
      </div>

      <div
        v-else
        class="flex-1 flex items-center justify-center p-8 text-xs text-[#6B7280]"
      >
        暂无可编排的机型或批次，请先点击左上角「新建机型」
      </div>
    </template>
    <div v-else class="m-auto text-center">
      <p class="text-sm text-[#475467]">暂时无法读取产品指南</p>
      <button class="mt-3 cursor-pointer text-[#2563EB]" @click="loadWorkspace">重新加载</button>
    </div>

    <!-- Mobile / Narrow Screen Left Slide-Out Outline Drawer (< 768px) -->
    <div
      v-if="showMobileOutlineDrawer && activeGuide && editableContent"
      role="dialog"
      aria-modal="true"
      aria-label="编排目录"
      class="fixed inset-0 z-50 md:hidden bg-black/45 flex justify-start"
      @click.self="showMobileOutlineDrawer = false"
    >
      <div class="w-[min(82vw,300px)] h-full bg-white border-r border-[#E5E7EB] shadow-2xl flex flex-col overflow-hidden pb-[env(safe-area-inset-bottom)]">
        <div class="h-12 shrink-0 px-3.5 border-b border-[#E5E7EB] flex items-center justify-between gap-2">
          <span class="text-xs font-bold text-[#111827] truncate">编排目录</span>
          <div class="flex items-center gap-1.5 shrink-0">
            <button
              type="button"
              @click="openNewSkuFromOutlineDrawer"
              class="h-7 px-2 rounded-md border border-[#E5E7EB] bg-[#F5F6F8] text-[11px] font-medium text-[#111827] inline-flex items-center gap-1 cursor-pointer"
            >
              <Plus class="w-3 h-3" />
              <span>新建机型</span>
            </button>
            <button
              type="button"
              aria-label="关闭目录"
              @click="showMobileOutlineDrawer = false"
              class="w-8 h-8 rounded-lg text-[#6B7280] hover:text-[#111827] flex items-center justify-center cursor-pointer"
            >
              <X class="w-4 h-4" />
            </button>
          </div>
        </div>
        <GuideOutlineSidebar
          drawer-mode
          :content="editableContent"
          :spares="commercialForm.spares"
          :selection="selection"
          @select="onMobileOutlineSelect"
          @add-step="onMobileOutlineAddStep"
          @duplicate-step="onMobileOutlineDuplicateStep"
          @move-step="moveStep"
          @add-fault="onMobileOutlineAddFault"
          @duplicate-fault="onMobileOutlineDuplicateFault"
          @add-spare="onMobileOutlineAddSpare"
        />
      </div>
    </div>

    <!-- Narrow/Half-Screen Slide-Over Phone Preview Drawer (< 1200px) -->
    <div
      v-if="showPreviewDrawer && activeGuide && editableContent"
      role="dialog"
      aria-modal="true"
      aria-label="买家预览"
      class="fixed inset-0 z-50 min-[1200px]:hidden bg-black/50 flex justify-end"
      @click.self="showPreviewDrawer = false"
    >
      <div class="w-full max-w-[360px] h-full bg-[var(--ak-surface-canvas)] border-l border-[#E5E7EB] flex flex-col">
        <div class="h-12 shrink-0 bg-white border-b border-[#E5E7EB] px-4 flex items-center justify-between">
          <span class="text-xs font-bold text-[#111827]">H5 手机端实时预览</span>
          <button
            type="button"
            @click="showPreviewDrawer = false"
            class="w-7 h-7 rounded-[7px] text-[#6B7280] hover:text-[#111827] hover:bg-[#F3F4F6] flex items-center justify-center cursor-pointer"
          >
            <X class="w-4 h-4" />
          </button>
        </div>
        <div class="flex-1 min-h-0 p-3 flex items-center justify-center overflow-hidden">
          <GuideLivePreview
            v-model:edit-lang="editLang"
            :product="activeProduct"
            :active-guide="previewActiveGuide"
            :content="editableContent"
            :commercial-form="commercialForm"
            :selection="selection"
            :brand-name="brandName"
            :cross-border-mode="isCrossBorderMode"
          />
        </div>
      </div>
    </div>

    <!-- Existing Release / New SKU / New Batch Modals -->
    <GuideModals
      v-model:show-authorize-modal="showAuthorizeModal"
      v-model:show-new-sku-modal="showNewSkuModal"
      v-model:show-new-batch-modal="showNewBatchModal"
      v-model:authorizer-name="authorizerName"
      v-model:authorize-agreed="authorizeAgreed"
      :active-guide="activeGuide"
      :authorizing="authorizing"
      :publish-summary="publishSummary"
      :creating-prod="creatingProd"
      :products="workspace?.products || []"
      :new-prod="newProd"
      :creating-batch="creatingBatch"
      :new-batch="newBatch"
      @authorize="authorizeCurrentGuide"
      @review-check="reviewPublishCheck"
      @create-product="createNewProduct"
      @create-batch="createNewBatch"
    />

    <!-- Existing AI Manual & Reviews Import Modal -->
    <GuideAiImportModal
      v-if="activeProduct"
      v-model:show="showAiImportModal"
      :product-id="activeProduct.id"
      :model-code="activeProduct.model_code"
      :product-name="activeProduct.name_i18n.zh || activeProduct.name_i18n.en || activeProduct.model_code"
      :template-type="activeProduct.template_type === 'mech_v1' ? 'mech_v1' : 'water_v1'"
      :region-profile="workspace?.tenant.cross_border_mode ? 'global' : 'cn'"
      :current-counts="currentCounts"
      :preset-manual-text="aiPresetManualText"
      :preset-reviews-text="aiPresetReviewsText"
      @apply="applyAiImport"
    />

    <!-- 3-Way Unsaved Changes Confirmation Modal -->
    <div
      v-if="showUnsavedModal"
      class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
      @click.self="cancelUnsavedAction"
    >
      <div class="w-full max-w-md bg-white rounded-xl border border-[#EAECF0] p-5 space-y-4 shadow-xl">
        <div class="flex items-start gap-3">
          <div class="w-9 h-9 rounded-full bg-[#EFF6FF] text-[#2563EB] flex items-center justify-center shrink-0">
            <AlertTriangle class="w-5 h-5" />
          </div>
          <div class="min-w-0">
            <h3 class="text-sm font-bold text-[#111827] m-0">当前有未保存的编辑草稿</h3>
            <p class="text-xs text-[#6B7280] leading-5 mt-1 m-0">
              切换机型/批次或离开当前页面前，是否先保存草稿？未保存修改将丢失。
            </p>
          </div>
        </div>
        <div class="flex flex-wrap items-center justify-end gap-2 pt-1">
          <button
            type="button"
            class="h-8.5 px-3 rounded-lg border border-[#EAECF0] text-xs font-medium text-[#6B7280] hover:text-[#111827] cursor-pointer"
            @click="cancelUnsavedAction"
          >
            取消
          </button>
          <button
            type="button"
            class="h-8.5 px-3 rounded-lg border border-[#FECACA] bg-[#FEF2F2] text-xs font-medium text-[#B91C1C] cursor-pointer"
            @click="discardAndContinue"
          >
            放弃修改
          </button>
          <button
            type="button"
            :disabled="saving"
            class="h-8.5 px-3.5 rounded-lg bg-[#111827] hover:bg-[#1F2937] disabled:opacity-50 text-xs font-semibold text-white cursor-pointer"
            @click="saveAndContinue"
          >
            {{ saving ? '保存中...' : '保存并继续' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Unified Delete Confirmation Modal -->
    <div
      v-if="deleteConfirmState"
      class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
      @click.self="deleteConfirmState = null"
    >
      <div class="w-full max-w-sm bg-white rounded-xl border border-[#EAECF0] p-5 space-y-4 shadow-xl">
        <div class="flex items-start gap-3">
          <div class="w-9 h-9 rounded-full bg-[#FEF2F2] text-[#DC2626] flex items-center justify-center shrink-0">
            <Trash2 class="w-4.5 h-4.5" />
          </div>
          <div class="min-w-0">
            <h3 class="text-sm font-bold text-[#111827] m-0">{{ deleteConfirmState.title }}</h3>
            <p class="text-xs text-[#6B7280] leading-5 mt-1 m-0">{{ deleteConfirmState.desc }}</p>
          </div>
        </div>
        <div class="flex items-center justify-end gap-2 pt-1">
          <button
            type="button"
            :disabled="deletingProduct"
            class="h-8.5 px-3 rounded-lg border border-[#EAECF0] text-xs font-medium text-[#6B7280] hover:text-[#111827] cursor-pointer"
            @click="deleteConfirmState = null"
          >
            取消
          </button>
          <button
            type="button"
            :disabled="deletingProduct"
            class="h-8.5 px-3.5 rounded-lg bg-[#DC2626] hover:bg-[#B91C1C] disabled:opacity-50 text-xs font-semibold text-white cursor-pointer"
            @click="confirmPendingDelete"
          >
            {{ deletingProduct ? '处理中...' : '确认删除' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { AlertTriangle, Plus, Trash2, X } from 'lucide-vue-next'
import { useMessage } from 'naive-ui'
import { computed, nextTick, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { onBeforeRouteLeave, useRoute } from 'vue-router'
import GuideAiImportModal from '../components/guide/GuideAiImportModal.vue'
import GuideItemEditor from '../components/guide/GuideItemEditor.vue'
import GuideLivePreview from '../components/guide/GuideLivePreview.vue'
import GuideMaterials from '../components/guide/GuideMaterials.vue'
import type { MaterialPlacement } from '../components/guide/materials'
import GuideModals from '../components/guide/GuideModals.vue'
import GuideOutlineSidebar from '../components/guide/GuideOutlineSidebar.vue'
import { stepScene, type AuditActionType, type StepScene } from '../components/guide/types'
import GuideTopToolbar from '../components/guide/GuideTopToolbar.vue'
import type {
  AuditPulseEvent,
  CommercialFormState,
  GuideEditLang,
  OutlineSelection,
  PublishSummary,
} from '../components/guide/types'
import { useAuthStore } from '../stores/useAuthStore'
import type { AiManualParseResponse, ChannelComplianceProfile, MaterialCategory, WorkspaceGuide, WorkspaceResponse } from '../types'
import {
  apiAuthorizeGuide,
  apiCreateProduct,
  apiDeleteGuideBatch,
  apiDeleteProduct,
  apiGetWorkspace,
  apiSaveGuide,
  apiToggleGuideBatchStatus,
  apiUpdateProduct,
  apiUploadMedia,
} from '../utils/api'

const message = useMessage()
let draftNotice: ReturnType<typeof message.success> | undefined
function notifyDraft(text: string) {
  draftNotice?.destroy()
  draftNotice = message.success(text, { duration: 1500 })
}
const auth = useAuthStore()
const route = useRoute()
const editing = ref(Boolean(route.query.section || route.query.fault || route.query.lang))
const materialCategory = ref<MaterialCategory | null>(null)
const h5BaseUrl = (import.meta.env.VITE_H5_BASE_URL || 'http://localhost:5173').replace(/\/+$/, '')

const loading = ref(false)
const workspace = ref<WorkspaceResponse | null>(null)
const selectedProductId = ref('')
const selectedGuideId = ref('')
const editableContent = ref<Record<string, any> | null>(null)
const editableBatchMeta = reactive({
  batch_code: '',
  batch_thumb_url: '',
  batch_label_i18n: { zh: '', en: '' },
})

function syncBatchMeta(g: WorkspaceGuide | null) {
  editableBatchMeta.batch_code = g?.batch_code || ''
  editableBatchMeta.batch_thumb_url = g?.batch_thumb_url || ''
  editableBatchMeta.batch_label_i18n = {
    zh: g?.batch_label_i18n?.zh || '',
    en: g?.batch_label_i18n?.en || '',
  }
}

const previewActiveGuide = computed<WorkspaceGuide | null>(() => {
  if (!activeGuide.value) return null
  return {
    ...activeGuide.value,
    batch_code: editableBatchMeta.batch_code,
    batch_thumb_url: editableBatchMeta.batch_thumb_url,
    batch_label_i18n: {
      zh: editableBatchMeta.batch_label_i18n.zh,
      en: editableBatchMeta.batch_label_i18n.en,
    },
  }
})

const selection = ref<OutlineSelection>({ kind: 'step', index: 0 })
const editLang = ref<GuideEditLang>('zh')
const showPreviewDrawer = ref(false)
const showMobileOutlineDrawer = ref(false)
const openRecommendPartsTick = ref(0)
const auditPulse = ref<AuditPulseEvent>({ target: 'photo_check', tick: 0 })

const cleanSnapshot = ref('')
const showUnsavedModal = ref(false)
const pendingNavAction = ref<
  | { kind: 'product'; productId: string }
  | { kind: 'guide'; guide: WorkspaceGuide }
  | { kind: 'route' }
  | { kind: 'create-product' }
  | null
>(null)
let pendingRouteResolve: ((allow: boolean) => void) | null = null

const deletingProduct = ref(false)
const deleteConfirmState = ref<{
  kind: 'step' | 'fault' | 'spare' | 'batch' | 'product'
  index?: number
  guide?: WorkspaceGuide
  title: string
  desc: string
} | null>(null)

const authorizerName = ref('')
const authorizeAgreed = ref(false)
const saving = ref(false)
const authorizing = ref(false)
const showAuthorizeModal = ref(false)
const showNewSkuModal = ref(false)
const creatingProd = ref(false)
const showNewBatchModal = ref(false)
const creatingBatch = ref(false)
const showAiImportModal = ref(false)
const aiPresetManualText = ref('')
const aiPresetReviewsText = ref('')

function openAiImportPlain() {
  aiPresetManualText.value = ''
  aiPresetReviewsText.value = ''
  showAiImportModal.value = true
}

function openAiImportWithMaterial(payload: { category: MaterialCategory; text: string }) {
  if (payload.category === 'troubleshooting') {
    aiPresetManualText.value = ''
    aiPresetReviewsText.value = payload.text
  } else {
    aiPresetManualText.value = payload.text
    aiPresetReviewsText.value = ''
  }
  showAiImportModal.value = true
}

function defaultCommitments(templateType: string) {
  const isMech = templateType === 'mech_v1'
  return [
    {
      title: { zh: '小件损坏免费直补', en: 'Free Small-Part Replacement' },
      desc: {
        zh: '开箱少件或运输小件破损，拍照生成口令即可免费补寄，免寄整机。',
        en: 'Missing or damaged small parts are dispatched free with a photo code — no full return.',
      },
    },
    {
      title: { zh: '免拆整机退换指导', en: 'No-Return Troubleshooting First' },
      desc: {
        zh: isMech
          ? '优先提供油路/电路自查与图文复位方案，减少不必要拆卸与退换耗时。'
          : '优先提供水路自查与图文复位方案，减少不必要的拆装与退换耗时。',
        en: 'Step-by-step checks and visual resets help resolve issues without repacking the unit.',
      },
    },
    {
      title: { zh: '官方质保支持', en: 'Official Warranty Support' },
      desc: {
        zh: '机身专属二维码通道长期有效，随时查阅安装指南与售后技术支持。',
        en: 'Your unit QR support channel remains accessible for setup, care, and technical help.',
      },
    },
  ]
}

const commercialForm = reactive<CommercialFormState>({
  unit_return_loss: 300,
  loss_confirmed_by: '',
  spares: [],
  emergency_contact: {
    label: '官方售后技术专线',
    phone: '',
    email: '',
    note: '',
  },
  service_commitments: defaultCommitments('water_v1'),
  safety_notice_preset: 'water',
  safety_notice_custom: { zh: '', en: '' },
})

const newProd = reactive({
  model_code: '',
  short_code: '',
  name_zh: '',
  template_type: 'water_v1' as 'water_v1' | 'mech_v1',
  currency: 'CNY' as 'CNY' | 'USD',
  unit_return_loss: 320,
  compliance: 'STANDARD_DIRECT' as ChannelComplianceProfile,
  clone_from_id: '',
})

const newBatch = reactive({
  code: '',
  labelZh: '',
})

const activeProduct = computed(
  () => workspace.value?.products.find((p) => p.id === selectedProductId.value) || null,
)
const primaryShortCode = computed(() => activeProduct.value?.channels?.[0]?.short_code || '')
const activeGuide = computed(
  () => activeProduct.value?.guides.find((g) => g.id === selectedGuideId.value) || null,
)
// Restore the last upload destination for this tab only, after checking current access.
watch([selectedProductId, selectedGuideId], ([product, guide]) => {
  if (!workspace.value || !activeGuide.value) return
  try {
    sessionStorage.setItem(`akkk-guide:${workspace.value.tenant.id}`, JSON.stringify({ product, guide }))
  } catch { /* Storage may be disabled in embedded browsers. */ }
})

function restoreGuide(workspace: WorkspaceResponse) {
  try {
    const last = JSON.parse(sessionStorage.getItem(`akkk-guide:${workspace.tenant.id}`) || 'null')
    const product = workspace.products.find(item => item.id === last?.product)
    const batch = product?.guides.find(item => item.id === last?.guide)
    if (product && batch) {
      selectedProductId.value = product.id
      syncCommercialForm()
      selectGuide(batch)
      return
    }
  } catch { /* Fall back to the first available product. */ }
  selectedProductId.value = workspace.products[0].id
  onProductChange()
}
const brandName = computed(
  () => activeProduct.value?.brand_name_i18n?.zh || workspace.value?.tenant.name || '品牌官方',
)
const isCrossBorderMode = computed(() =>
  Boolean(
    workspace.value?.tenant?.cross_border_mode ||
      activeProduct.value?.channels?.some((c) => c.channel_compliance_profile === 'AMAZON_PURE_SUPPORT'),
  ),
)

function openEditor(category: MaterialCategory | null) {
  editing.value = true
  if (!category || category === 'manual' || isDirty.value || !editableContent.value) return
  if (category === 'troubleshooting') {
    selection.value = { kind: 'fault', index: 0 }
  } else {
    const scene = category === 'operation' ? 'daily_operation' : 'unboxing_install'
    const index = editableContent.value.steps?.findIndex((step: any) => stepScene(step) === scene) ?? -1
    selection.value = { kind: 'step', index, emptyScene: scene }
  }
}

function applyMaterial(placement: MaterialPlacement) {
  const content = editableContent.value
  if (!content) return
  const { field, value, title } = placement
  if (field === 'symptom_desc') {
    content.fault_cards ||= []
    const index = placement.index === 'new' ? content.fault_cards.length : placement.index
    if (placement.index === 'new') {
      content.fault_cards.push({
        fault_id: `fault_${Date.now()}`, error_code: '', led_anim_type: '',
        symptom_title: { zh: title }, prechecks: [], fix_steps_ref: [], fallback_spare_sku: null,
      })
    }
    const fault = content.fault_cards[index]
    fault.symptom_desc = { ...fault.symptom_desc, zh: value }
    selection.value = { kind: 'fault', index }
  } else {
    content.steps ||= []
    const index = placement.index === 'new' ? content.steps.length : placement.index
    if (placement.index === 'new') {
      const specKeys = (content.spec_options || []).map((s: any) => s.key)
      content.steps.push({
        step_id: `step_custom_${Date.now()}`,
        scene: materialCategory.value === 'operation' ? 'daily_operation' : 'unboxing_install',
        apply_specs: specKeys,
        title: { zh: title, en: '' },
        instruction: { zh: '', en: '' },
        pitfall_tip: { zh: '', en: '' },
        video_url: null,
        poster_url: '',
        voice_url: {},
        hotspots: [],
        quick_faqs: [],
        linked_fault_id: null,
        photo_check: null,
      })
    }
    const step = content.steps[index]
    if (field === 'instruction') step.instruction = { ...step.instruction, zh: value }
    else step[field] = value
    if (field === 'poster_url') step.hotspots = []
    selection.value = { kind: 'step', index }
  }
  editLang.value = 'zh'
  editing.value = true
  notifyDraft('资料已带入，请核对后保存草稿')
}

function serializeSnapshot(): string {
  return JSON.stringify({
    productId: selectedProductId.value,
    guideId: selectedGuideId.value,
    batchCode: editableBatchMeta.batch_code || '',
    batchLabel: editableBatchMeta.batch_label_i18n || {},
    batchThumb: editableBatchMeta.batch_thumb_url || '',
    content: editableContent.value || null,
    commercial: {
      unit_return_loss: commercialForm.unit_return_loss,
      loss_confirmed_by: commercialForm.loss_confirmed_by,
      spares: commercialForm.spares,
      emergency_contact: commercialForm.emergency_contact,
      service_commitments: commercialForm.service_commitments,
      safety_notice_preset: commercialForm.safety_notice_preset,
      safety_notice_custom: commercialForm.safety_notice_custom,
    },
  })
}

const isDirty = computed(() => {
  if (!cleanSnapshot.value || !editableContent.value) return false
  return serializeSnapshot() !== cleanSnapshot.value
})

function markClean() {
  void nextTick(() => {
    cleanSnapshot.value = serializeSnapshot()
  })
}

const currentCounts = computed(() => ({
  steps: editableContent.value?.steps?.length || 0,
  faults: editableContent.value?.fault_cards?.length || 0,
  spares: commercialForm.spares.length,
}))

function isDemoAssetUrl(url: unknown): boolean {
  if (typeof url !== 'string') return false
  return /^\/cdn\/(ro_|h1_|part_)/.test(url.trim())
}

function stepHasDemoMedia(step: any): boolean {
  if (!step) return false
  if (isDemoAssetUrl(step.poster_url)) return true
  if (step.photo_check?.enabled) {
    if (isDemoAssetUrl(step.photo_check.pass_ref_img_url) || isDemoAssetUrl(step.photo_check.fail_ref_img_url)) {
      return true
    }
  }
  return false
}

const publishSummary = computed<PublishSummary>(() => {
  const stList = editableContent.value?.steps || []
  const fcList = editableContent.value?.fault_cards || []
  const spList = commercialForm.spares || []
  const ec = commercialForm.emergency_contact
  const hasDemoMedia = stList.some((s: any) => stepHasDemoMedia(s))

  const checks: Array<{ label: string; ok: boolean; action: AuditActionType; level?: 'warning' | 'info' }> = [
    {
      label: '替换系统示例图文为本机型实物图',
      action: 'replace_demo_media',
      level: 'warning',
      ok: !hasDemoMedia,
    },
    {
      label: '开启关键步拍照核验',
      action: 'enable_photo_check',
      ok: stList.some((s: any) => s.scene !== 'daily_operation' && Boolean(s.photo_check?.enabled)),
    },
    {
      label: fcList.length ? '故障卡关联步骤/配件' : '至少配置1张故障卡',
      action: fcList.length ? 'fix_unlinked_fault' : 'add_fault',
      ok: fcList.length > 0 && fcList.every((f: any) => Boolean(f.fix_steps_ref?.[0] || f.fallback_spare_sku)),
    },
    {
      label: isCrossBorderMode.value ? '填写跨境售后邮箱' : '填写官方紧急电话',
      action: 'config_contact',
      ok: isCrossBorderMode.value ? Boolean(ec?.email?.trim()) : Boolean(ec?.phone?.trim()),
    },
    {
      label: '配1个免费补件小件',
      action: 'recommend_spares',
      ok: spList.some((sp: any) => sp.allow_free_claim !== false),
    },
    {
      label: '完善英文出海翻译',
      action: 'translate_en',
      ok:
        !isCrossBorderMode.value ||
        (stList.every((s: any) => Boolean(s.title?.en?.trim() && s.instruction?.en?.trim())) &&
          fcList.every((f: any) => Boolean(f.symptom_title?.en?.trim()))),
    },
  ]

  const passed = checks.filter((c) => c.ok).length
  return {
    stepsCount: stList.length,
    faultsCount: fcList.length,
    sparesCount: spList.length,
    passedAuditCount: passed,
    totalAuditCount: checks.length,
    failedChecks: checks.filter((c) => !c.ok),
  }
})

const mobileOutlineLabel = computed(() => {
  const pad = (n: number) => String(n).padStart(2, '0')
  if (selection.value.kind === 'step') {
    const steps = editableContent.value?.steps || []
    const index = selection.value.index
    const scene = selection.value.emptyScene && !steps[index] ? selection.value.emptyScene : stepScene(steps[index])
    const position = steps.slice(0, index + 1).filter((step: any) => stepScene(step) === scene).length
    const label = scene === 'daily_operation' ? '保养' : '安装'
    return position ? `${label}步骤 ${pad(position)}` : `${label}步骤`
  }
  if (selection.value.kind === 'fault') {
    const total = editableContent.value?.fault_cards?.length || 0
    return `故障 ${pad(selection.value.index + 1)}/${pad(Math.max(total, 1))}`
  }
  if (selection.value.kind === 'spare') {
    const total = commercialForm.spares.length
    return `配件 ${pad(selection.value.index + 1)}/${pad(Math.max(total, 1))}`
  }
  return selection.value.kind === 'unboxing' ? '开箱点检' : '服务信息'
})

const canDeleteCurrentSelection = computed(() => {
  if (selection.value.kind === 'step') {
    return selection.value.index >= 0 && (editableContent.value?.steps?.length || 0) > 1
  }
  if (selection.value.kind === 'fault') {
    return Boolean(editableContent.value?.fault_cards?.[selection.value.index])
  }
  if (selection.value.kind === 'spare') {
    return Boolean(commercialForm.spares[selection.value.index])
  }
  return false
})

function requestDeleteCurrentSelection() {
  if (selection.value.kind === 'step') requestDeleteStep(selection.value.index)
  else if (selection.value.kind === 'fault') requestDeleteFault(selection.value.index)
  else if (selection.value.kind === 'spare') requestDeleteSpare(selection.value.index)
}

function openNewSkuFromOutlineDrawer() {
  showMobileOutlineDrawer.value = false
  showNewSkuModal.value = true
}

function onMobileOutlineSelect(sel: OutlineSelection) {
  selection.value = sel
  showMobileOutlineDrawer.value = false
}

function onMobileOutlineAddStep(scene: StepScene) {
  addNewStep(scene)
  showMobileOutlineDrawer.value = false
}

function onMobileOutlineDuplicateStep(idx: number) {
  duplicateStep(idx)
  showMobileOutlineDrawer.value = false
}

function onMobileOutlineAddFault() {
  addFaultCard()
  showMobileOutlineDrawer.value = false
}

function onMobileOutlineDuplicateFault(idx: number) {
  duplicateFaultCard(idx)
  showMobileOutlineDrawer.value = false
}

function onMobileOutlineAddSpare() {
  addSparePart()
  showMobileOutlineDrawer.value = false
}

function reviewPublishCheck(action: AuditActionType) {
  showAuthorizeModal.value = false
  if (!editableContent.value) return
  const steps = editableContent.value.steps || []
  const faults = editableContent.value.fault_cards || []

  if (action === 'replace_demo_media') {
    const idx = steps.findIndex((s: any) => stepHasDemoMedia(s))
    selection.value = { kind: 'step', index: idx >= 0 ? idx : 0 }
    return
  }
  if (action === 'enable_photo_check') {
    const installIndex = steps.findIndex((step: any) => stepScene(step) === 'unboxing_install')
    if (installIndex === -1) addNewStep('unboxing_install')
    else selection.value = { kind: 'step', index: installIndex }
    auditPulse.value = { target: 'photo_check', tick: auditPulse.value.tick + 1 }
    return
  }
  if (action === 'add_fault') {
    addFaultCard()
    auditPulse.value = { target: 'fault_links', tick: auditPulse.value.tick + 1 }
    return
  }
  if (action === 'fix_unlinked_fault') {
    const idx = faults.findIndex((f: any) => !f.fix_steps_ref?.[0] && !f.fallback_spare_sku)
    selection.value = { kind: 'fault', index: idx >= 0 ? idx : 0 }
    auditPulse.value = { target: 'fault_links', tick: auditPulse.value.tick + 1 }
    return
  }
  if (action === 'config_contact') {
    selection.value = { kind: 'settings' }
    auditPulse.value = { target: 'contact', tick: auditPulse.value.tick + 1 }
    return
  }
  if (action === 'recommend_spares') {
    selection.value = { kind: 'spare', index: 0 }
    openRecommendPartsTick.value += 1
    auditPulse.value = { target: 'spares', tick: auditPulse.value.tick + 1 }
    return
  }
  if (action === 'translate_en') {
    editLang.value = 'en'
    const stepMissingEn = steps.findIndex((s: any) => !s.title?.en?.trim() || !s.instruction?.en?.trim())
    if (stepMissingEn >= 0) {
      selection.value = { kind: 'step', index: stepMissingEn }
      auditPulse.value = { target: 'translate_en', tick: auditPulse.value.tick + 1 }
      return
    }
    const faultMissingEn = faults.findIndex((f: any) => !f.symptom_title?.en?.trim())
    if (faultMissingEn >= 0) {
      selection.value = { kind: 'fault', index: faultMissingEn }
      auditPulse.value = { target: 'translate_en', tick: auditPulse.value.tick + 1 }
    }
  }
}

function clampSelection() {
  const cur = selection.value
  if (cur.kind === 'step') {
    const len = editableContent.value?.steps?.length || 0
    if (!len) selection.value = { kind: 'settings' }
    else if (cur.index >= len) selection.value = { kind: 'step', index: len - 1 }
  } else if (cur.kind === 'fault') {
    const len = editableContent.value?.fault_cards?.length || 0
    if (!len) selection.value = (editableContent.value?.steps?.length || 0) ? { kind: 'step', index: 0 } : { kind: 'settings' }
    else if (cur.index >= len) selection.value = { kind: 'fault', index: len - 1 }
  } else if (cur.kind === 'spare') {
    const len = commercialForm.spares.length
    if (!len) selection.value = { kind: 'settings' }
    else if (cur.index >= len) selection.value = { kind: 'spare', index: len - 1 }
  }
}

function syncCommercialForm() {
  if (!activeProduct.value) return
  commercialForm.unit_return_loss = activeProduct.value.unit_return_loss
  commercialForm.loss_confirmed_by = activeProduct.value.loss_confirmed_by || ''
  commercialForm.spares = JSON.parse(JSON.stringify(activeProduct.value.spares || [])).map((sp: any) => ({
    ...sp,
    image_url: sp.image_url || '',
    spec_desc: typeof sp.spec_desc === 'object' && sp.spec_desc ? sp.spec_desc : { zh: '', en: '' },
    allow_free_claim: sp.allow_free_claim !== false,
  }))
  const ec = activeProduct.value.emergency_contact || {}
  commercialForm.emergency_contact = {
    label: ec.label || '官方售后技术专线',
    phone: ec.phone || '',
    email: ec.email || '',
    note: ec.note || '',
  }
  const existingCommits = activeProduct.value.service_commitments
  commercialForm.service_commitments =
    existingCommits && existingCommits.length
      ? JSON.parse(JSON.stringify(existingCommits))
      : defaultCommitments(activeProduct.value.template_type || 'water_v1')
  commercialForm.safety_notice_preset =
    activeProduct.value.safety_notice_preset ||
    (activeProduct.value.template_type === 'mech_v1' ? 'mech' : 'water')
  commercialForm.safety_notice_custom = {
    zh: activeProduct.value.safety_notice_custom?.zh || '',
    en: activeProduct.value.safety_notice_custom?.en || '',
  }
}

function selectGuide(g: WorkspaceGuide) {
  selectedGuideId.value = g.id
  syncBatchMeta(g)
  editableContent.value = JSON.parse(JSON.stringify(g.content))
  clampSelection()
}

function onProductChange() {
  syncCommercialForm()
  const g = activeProduct.value?.guides[0]
  if (g) {
    selectedGuideId.value = g.id
    syncBatchMeta(g)
    editableContent.value = JSON.parse(JSON.stringify(g.content))
  } else {
    selectedGuideId.value = ''
    syncBatchMeta(null)
    editableContent.value = null
  }
  selection.value = editableContent.value?.steps?.length ? { kind: 'step', index: 0 } : { kind: 'settings' }
}

// ---- Outline Item CRUD Helpers ----

function addNewStep(scene: StepScene = 'unboxing_install') {
  if (!editableContent.value) return
  if (!editableContent.value.steps) editableContent.value.steps = []
  const n = editableContent.value.steps.filter((step: any) => stepScene(step) === scene).length + 1
  const isCare = scene === 'daily_operation'
  const specKeys = (editableContent.value.spec_options || []).map((s: any) => s.key)
  const defaultPoster =
    activeProduct.value?.template_type === 'mech_v1' ? '/cdn/h1_s2_diagram.webp' : '/cdn/ro_s2_diagram.webp'
  editableContent.value.steps.push({
    step_id: `step_custom_${Date.now()}`,
    scene,
    apply_specs: specKeys,
    title: { zh: `第${n}步：${isCare ? '新增保养步骤' : '新增安装步骤'}`, en: `Step ${n}: ${isCare ? 'Maintenance' : 'Installation'}` },
    instruction: { zh: '请填写具体的关键安装动作与观察要求。', en: 'Enter detailed step instructions.' },
    pitfall_tip: { zh: '请勿带电带压操作接口。', en: 'Disconnect power and pressure before servicing.' },
    video_url: null,
    poster_url: defaultPoster,
    voice_url: {},
    hotspots: [{ x_pct: 50, y_pct: 50, label: { zh: '操作关注点', en: 'Key Point' } }],
    quick_faqs: [],
    linked_fault_id: null,
    photo_check: null,
  })
  selection.value = { kind: 'step', index: editableContent.value.steps.length - 1 }
}

function moveStep({ index, target }: { index: number; target: number }) {
  const steps = editableContent.value?.steps
  if (!steps?.[index] || !steps[target] || stepScene(steps[index]) !== stepScene(steps[target])) return
  const moved = steps[index]
  steps[index] = steps[target]
  steps[target] = moved
  if (selection.value.kind !== 'step') return
  if (selection.value.index === index) selection.value = { kind: 'step', index: target }
  else if (selection.value.index === target) selection.value = { kind: 'step', index }
}

function duplicateStep(index: number) {
  const steps = editableContent.value?.steps
  if (!steps || !steps[index]) return
  const clone = JSON.parse(JSON.stringify(steps[index]))
  clone.step_id = `step_copy_${Date.now()}`
  if (!clone.title || typeof clone.title !== 'object') clone.title = { zh: '', en: '' }
  clone.title.zh = `${clone.title.zh || '步骤'} (副本)`
  if (clone.title.en) clone.title.en = `${clone.title.en} (Copy)`
  steps.splice(index + 1, 0, clone)
  selection.value = { kind: 'step', index: index + 1 }
  message.success('已复制该步骤')
}

function removeStep(index: number) {
  const steps = editableContent.value?.steps
  if (!steps || steps.length <= 1) return
  steps.splice(index, 1)
  selection.value = { kind: 'step', index: Math.max(0, Math.min(index, steps.length - 1)) }
}

function addFaultCard() {
  if (!editableContent.value) return
  if (!editableContent.value.fault_cards) editableContent.value.fault_cards = []
  editableContent.value.fault_cards.push({
    fault_id: `fault_${Date.now()}`,
    error_code: 'ERR-NEW',
    led_anim_type: 'red_solid',
    symptom_title: { zh: '新故障现象（点击编辑）', en: 'New Fault Symptom' },
    symptom_desc: { zh: '常见可自排原因说明', en: 'Self-service root cause note' },
    prechecks: [{ q: { zh: '是否已确认电源或开关开启？', en: 'Switch ON?' }, expected_answer: 'yes' }],
    fix_steps_ref: editableContent.value.steps?.length ? [editableContent.value.steps[0].step_id] : [],
    fallback_spare_sku: commercialForm.spares?.[0]?.sku || null,
  })
  selection.value = { kind: 'fault', index: editableContent.value.fault_cards.length - 1 }
}

function duplicateFaultCard(index: number) {
  const faults = editableContent.value?.fault_cards
  if (!faults || !faults[index]) return
  const clone = JSON.parse(JSON.stringify(faults[index]))
  clone.fault_id = `fault_copy_${Date.now()}`
  if (!clone.symptom_title || typeof clone.symptom_title !== 'object') clone.symptom_title = { zh: '', en: '' }
  clone.symptom_title.zh = `${clone.symptom_title.zh || '故障卡'} (副本)`
  if (clone.symptom_title.en) clone.symptom_title.en = `${clone.symptom_title.en} (Copy)`
  faults.splice(index + 1, 0, clone)
  selection.value = { kind: 'fault', index: index + 1 }
  message.success('已复制该故障排查卡')
}

function removeFaultCard(index: number) {
  const faults = editableContent.value?.fault_cards
  if (!faults) return
  faults.splice(index, 1)
  if (faults.length) {
    selection.value = { kind: 'fault', index: Math.max(0, Math.min(index, faults.length - 1)) }
  } else {
    selection.value = editableContent.value?.steps?.length ? { kind: 'step', index: 0 } : { kind: 'settings' }
  }
}

function addSparePart() {
  commercialForm.spares.push({
    sku: `SP-NEW-${commercialForm.spares.length + 1}`,
    name_i18n: { zh: '易损小配件', en: 'Spare Part' },
    part_cost: 5.0,
    reorder_url: null,
    image_url: '',
    spec_desc: { zh: '', en: '' },
    allow_free_claim: true,
  })
  selection.value = { kind: 'spare', index: commercialForm.spares.length - 1 }
}

function removeSparePart(index: number) {
  commercialForm.spares.splice(index, 1)
  if (commercialForm.spares.length) {
    selection.value = { kind: 'spare', index: Math.max(0, Math.min(index, commercialForm.spares.length - 1)) }
  } else {
    selection.value = { kind: 'settings' }
  }
}

// ---- Delete & Unsaved Navigation Guards ----

function requestDeleteStep(index: number) {
  const steps = editableContent.value?.steps || []
  if (steps.length <= 1) return
  const title = steps[index]?.title?.zh || steps[index]?.title?.en || `步骤 ${index + 1}`
  deleteConfirmState.value = {
    kind: 'step',
    index,
    title: `删除步骤「${title}」？`,
    desc: '删除后该步骤及关联热点配置将移除，保存草稿后生效。',
  }
}

function requestDeleteFault(index: number) {
  const fc = editableContent.value?.fault_cards?.[index]
  const title = fc?.symptom_title?.zh || fc?.error_code || '故障卡'
  deleteConfirmState.value = {
    kind: 'fault',
    index,
    title: `删除故障卡「${title}」？`,
    desc: '删除后该闪灯报错排查卡将移除，建议先核对是否有安装步骤关联了此卡。',
  }
}

function requestDeleteSpare(index: number) {
  const sp = commercialForm.spares[index]
  const title = sp?.name_i18n?.zh || sp?.sku || '配件'
  deleteConfirmState.value = {
    kind: 'spare',
    index,
    title: `删除配件「${title}」？`,
    desc: '删除后买家补件与服务页将不再展示该 SKU。',
  }
}

function requestDeleteBatch(g: WorkspaceGuide) {
  deleteConfirmState.value = {
    kind: 'batch',
    guide: g,
    title: `删除硬件批次「${g.batch_code}」？`,
    desc: '此批次的上传原件、草稿与版本配置将永久删除。',
  }
}

function requestDeleteProduct() {
  if (!activeProduct.value) return
  deleteConfirmState.value = {
    kind: 'product',
    title: `删除测试机型「${activeProduct.value.model_code}」？`,
    desc: '此机型的全部批次、上传原件和指南将永久删除。已关联补件工单的机型无法删除。',
  }
}

async function confirmPendingDelete() {
  const pending = deleteConfirmState.value
  if (!pending) return

  if (pending.kind === 'step' && typeof pending.index === 'number') {
    removeStep(pending.index)
    deleteConfirmState.value = null
    return
  }
  if (pending.kind === 'fault' && typeof pending.index === 'number') {
    removeFaultCard(pending.index)
    deleteConfirmState.value = null
    return
  }
  if (pending.kind === 'spare' && typeof pending.index === 'number') {
    removeSparePart(pending.index)
    deleteConfirmState.value = null
    return
  }
  if (pending.kind === 'batch' && pending.guide) {
    deletingProduct.value = true
    try {
      await apiDeleteGuideBatch(pending.guide.id)
      deleteConfirmState.value = null
      message.success(`已删除批次 ${pending.guide.batch_code}`)
      if (selectedGuideId.value === pending.guide.id) {
        selectedGuideId.value = ''
        await loadWorkspace()
      } else if (activeProduct.value) {
        activeProduct.value.guides = activeProduct.value.guides.filter((g) => g.id !== pending.guide!.id)
      }
    } catch (err: any) {
      message.error(err?.message || '删除批次失败')
    } finally {
      deletingProduct.value = false
    }
    return
  }
  if (pending.kind === 'product' && activeProduct.value) {
    deletingProduct.value = true
    try {
      const deletedCode = activeProduct.value.model_code
      await apiDeleteProduct(activeProduct.value.id)
      deleteConfirmState.value = null
      selectedProductId.value = ''
      selectedGuideId.value = ''
      cleanSnapshot.value = ''
      message.success(`已安全清理测试机型 ${deletedCode}`)
      await loadWorkspace()
    } catch (err: any) {
      message.error(err?.message || '删除机型失败')
    } finally {
      deletingProduct.value = false
    }
  }
}

async function handleToggleBatchStatus({ guide, isActive }: { guide: WorkspaceGuide; isActive: boolean }) {
  try {
    await apiToggleGuideBatchStatus(guide.id, isActive)
    guide.is_active = isActive
    message.success(isActive ? `已启用批次 ${guide.batch_code}` : `已停用批次 ${guide.batch_code}`)
  } catch (err: any) {
    message.error(err?.message || '更新批次状态失败')
  }
}

function commitProductSwitch(nextId: string) {
  selectedProductId.value = nextId
  onProductChange()
  markClean()
}

function commitGuideSwitch(g: WorkspaceGuide) {
  selectGuide(g)
  markClean()
}

function requestProductChange(nextId: string) {
  if (!nextId || nextId === selectedProductId.value) return
  if (isDirty.value) {
    pendingNavAction.value = { kind: 'product', productId: nextId }
    showUnsavedModal.value = true
    return
  }
  commitProductSwitch(nextId)
}

function requestSelectGuide(g: WorkspaceGuide) {
  if (g.id === selectedGuideId.value) return
  if (isDirty.value) {
    pendingNavAction.value = { kind: 'guide', guide: g }
    showUnsavedModal.value = true
    return
  }
  commitGuideSwitch(g)
}

function cancelUnsavedAction() {
  showUnsavedModal.value = false
  pendingNavAction.value = null
  if (pendingRouteResolve) {
    pendingRouteResolve(false)
    pendingRouteResolve = null
  }
}

async function saveAndContinue() {
  const ok = await saveAllDraft()
  if (!ok) return
  const action = pendingNavAction.value
  showUnsavedModal.value = false
  pendingNavAction.value = null
  if (action?.kind === 'product') {
    commitProductSwitch(action.productId)
  } else if (action?.kind === 'guide') {
    commitGuideSwitch(action.guide)
  } else if (action?.kind === 'create-product') {
    await executeCreateNewProduct()
  } else if (action?.kind === 'route' && pendingRouteResolve) {
    pendingRouteResolve(true)
    pendingRouteResolve = null
  }
}

function discardAndContinue() {
  const action = pendingNavAction.value
  showUnsavedModal.value = false
  pendingNavAction.value = null
  if (action?.kind === 'product') {
    commitProductSwitch(action.productId)
  } else if (action?.kind === 'guide') {
    commitGuideSwitch(action.guide)
  } else if (action?.kind === 'create-product') {
    void executeCreateNewProduct()
  } else if (action?.kind === 'route' && pendingRouteResolve) {
    cleanSnapshot.value = ''
    pendingRouteResolve(true)
    pendingRouteResolve = null
  }
}

// ---- Batch Thumb Upload & AI Import ----

async function onUploadBatchThumb(e: Event) {
  if (!activeGuide.value) return
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file) return
  try {
    const res = await apiUploadMedia(file)
    editableBatchMeta.batch_thumb_url = res.url
    message.success('款式缩略图已上传，请点击顶部「保存草稿」生效')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '图片上传失败')
  }
}

function applyAiImport({
  mode,
  result,
  selectedCategories,
}: {
  mode: 'overwrite' | 'merge'
  result: AiManualParseResponse
  selectedCategories?: { steps: boolean; faults: boolean; spares: boolean }
}) {
  if (!editableContent.value) return
  const parsedContent = JSON.parse(JSON.stringify(result.content || {}))
  const parsedSpares = JSON.parse(JSON.stringify(result.spares || []))
  const selCats = selectedCategories || {
    steps: (parsedContent.steps || []).length > 0,
    faults: (parsedContent.fault_cards || []).length > 0,
    spares: parsedSpares.length > 0,
  }
  if (result.emergency_contact) {
    if (result.emergency_contact.label && (mode === 'overwrite' || !commercialForm.emergency_contact.label.trim())) {
      commercialForm.emergency_contact.label = result.emergency_contact.label
    }
    if (result.emergency_contact.phone && (mode === 'overwrite' || !commercialForm.emergency_contact.phone.trim())) {
      commercialForm.emergency_contact.phone = result.emergency_contact.phone
    }
    if (result.emergency_contact.email && (mode === 'overwrite' || !commercialForm.emergency_contact.email.trim())) {
      commercialForm.emergency_contact.email = result.emergency_contact.email
    }
    if (result.emergency_contact.note && (mode === 'overwrite' || !commercialForm.emergency_contact.note.trim())) {
      commercialForm.emergency_contact.note = result.emergency_contact.note
    }
  }
  if (result.service_commitments?.length && mode === 'overwrite') {
    commercialForm.service_commitments = JSON.parse(JSON.stringify(result.service_commitments))
  }
  if (result.safety_notice_preset && mode === 'overwrite') {
    commercialForm.safety_notice_preset = result.safety_notice_preset
  }
  if (result.safety_notice_custom && (mode === 'overwrite' || !commercialForm.safety_notice_custom.zh?.trim())) {
    commercialForm.safety_notice_custom = {
      zh: result.safety_notice_custom.zh || commercialForm.safety_notice_custom.zh || '',
      en: result.safety_notice_custom.en || commercialForm.safety_notice_custom.en || '',
    }
  }

  if (mode === 'overwrite') {
    const prev = editableContent.value
    editableContent.value = {
      ...parsedContent,
      steps: selCats.steps ? parsedContent.steps || [] : prev.steps || [],
      fault_cards: selCats.faults ? parsedContent.fault_cards || [] : prev.fault_cards || [],
      unboxing_items:
        (parsedContent.unboxing_items || []).length > 0 ? parsedContent.unboxing_items : prev.unboxing_items || [],
      spec_options: (parsedContent.spec_options || []).length > 0 ? parsedContent.spec_options : prev.spec_options || [],
    }
    if (selCats.spares && parsedSpares.length) {
      commercialForm.spares = parsedSpares
    }
    selection.value = editableContent.value?.steps?.length ? { kind: 'step', index: 0 } : { kind: 'settings' }
    message.success('已按所选分类覆盖写入 AI 解析结果，请微调后点击「保存草稿」并发布上线')
    return
  }

  const cur = editableContent.value
  const existingStepIds = new Set((cur.steps || []).map((s: any) => s.step_id))
  const existingFaultIds = new Set((cur.fault_cards || []).map((f: any) => f.fault_id))
  const stamp = Date.now()
  const stepIdRemap = new Map<string, string>()
  const faultIdRemap = new Map<string, string>()

  const incomingSteps: any[] = parsedContent.steps || []
  incomingSteps.forEach((st: any, sIdx: number) => {
    const origId = String(st.step_id || `step_ai_${sIdx + 1}`)
    let nextId = origId
    if (existingStepIds.has(nextId)) {
      nextId = `${origId}_ai_${stamp}_${sIdx}`
      stepIdRemap.set(origId, nextId)
    }
    st.step_id = nextId
    existingStepIds.add(nextId)
  })

  const incomingFaults: any[] = parsedContent.fault_cards || []
  incomingFaults.forEach((fc: any, fIdx: number) => {
    const origId = String(fc.fault_id || `fault_ai_${fIdx + 1}`)
    let nextId = origId
    if (existingFaultIds.has(nextId)) {
      nextId = `${origId}_ai_${stamp}_${fIdx}`
      faultIdRemap.set(origId, nextId)
    }
    fc.fault_id = nextId
    existingFaultIds.add(nextId)
  })

  for (const st of incomingSteps) {
    if (st.linked_fault_id && faultIdRemap.has(st.linked_fault_id)) {
      st.linked_fault_id = faultIdRemap.get(st.linked_fault_id)
    }
    cur.steps = [...(cur.steps || []), st]
  }
  for (const fc of incomingFaults) {
    if (Array.isArray(fc.fix_steps_ref)) {
      fc.fix_steps_ref = fc.fix_steps_ref.map((sid: string) => stepIdRemap.get(sid) || sid)
    }
    cur.fault_cards = [...(cur.fault_cards || []), fc]
  }
  const existingUnboxIds = new Set((cur.unboxing_items || []).map((u: any) => u.id))
  for (const ub of parsedContent.unboxing_items || []) {
    if (!existingUnboxIds.has(ub.id)) {
      cur.unboxing_items = [...(cur.unboxing_items || []), ub]
      existingUnboxIds.add(ub.id)
    }
  }
  const existingSpecKeys = new Set((cur.spec_options || []).map((sp: any) => sp.key))
  for (const sp of parsedContent.spec_options || []) {
    if (!existingSpecKeys.has(sp.key)) {
      cur.spec_options = [...(cur.spec_options || []), sp]
      existingSpecKeys.add(sp.key)
    }
  }
  const existingSkus = new Set(commercialForm.spares.map((s: any) => s.sku))
  for (const sp of parsedSpares) {
    if (!existingSkus.has(sp.sku)) {
      commercialForm.spares.push(sp)
      existingSkus.add(sp.sku)
    }
  }
  clampSelection()
  message.success('已将 AI 解析内容合并追加至当前配置，请微调后点击「保存草稿」')
}

watch(activeProduct, (p) => {
  if (p) {
    syncCommercialForm()
    if (p.guides.length && !p.guides.some((g) => g.id === selectedGuideId.value)) {
      selectGuide(p.guides[0])
    }
  }
})

function applyRouteDrilldown() {
  if (!workspace.value?.products?.length) return

  const qProd = typeof route.query.product === 'string' ? route.query.product.trim() : ''
  if (qProd) {
    const matched = workspace.value.products.find(
      (p) => p.id === qProd || p.model_code.toLowerCase() === qProd.toLowerCase(),
    )
    if (matched && selectedProductId.value !== matched.id) {
      selectedProductId.value = matched.id
      onProductChange()
    }
  }

  const qLang = typeof route.query.lang === 'string' ? route.query.lang.trim().toLowerCase() : ''
  if (qLang === 'en' || qLang === 'zh') {
    editLang.value = qLang
  }

  const qFault = typeof route.query.fault === 'string' ? route.query.fault.trim() : ''
  if (qFault && activeProduct.value) {
    const needle = qFault.toLowerCase()
    const matchIndexIn = (cards: any[] | undefined) =>
      (cards || []).findIndex(
        (f: any) =>
          String(f?.fault_id || '').trim().toLowerCase() === needle ||
          String(f?.error_code || '').trim().toLowerCase() === needle,
      )

    let idx = matchIndexIn(editableContent.value?.fault_cards)
    if (idx < 0) {
      for (const g of activeProduct.value.guides || []) {
        const foundIdx = matchIndexIn(g.content?.fault_cards)
        if (foundIdx >= 0) {
          selectGuide(g)
          idx = foundIdx
          break
        }
      }
    }
    if (idx >= 0) {
      selection.value = { kind: 'fault', index: idx }
      const matchedFault = editableContent.value?.fault_cards?.[idx]
      const faultTitle =
        matchedFault?.symptom_title?.zh || matchedFault?.symptom_title?.en || matchedFault?.error_code || qFault
      message.info(`已自动定位报错卡：${faultTitle}`)
      return
    }
  }

  const qSection = typeof route.query.section === 'string' ? route.query.section.trim().toLowerCase() : ''
  const rawSpareIdx = typeof route.query.spareIdx === 'string' ? Number.parseInt(route.query.spareIdx, 10) : Number.NaN
  if (qSection === 'spares') {
    if (Number.isFinite(rawSpareIdx) && rawSpareIdx >= 0 && rawSpareIdx < commercialForm.spares.length) {
      selection.value = { kind: 'spare', index: rawSpareIdx }
    } else {
      selection.value = commercialForm.spares.length ? { kind: 'spare', index: 0 } : { kind: 'settings' }
    }
  } else if (qSection === 'settings') {
    selection.value = { kind: 'settings' }
  }
  if (qProd || qFault || qSection) {
    markClean()
  }
}

watch(
  () => [route.query.product, route.query.fault, route.query.section, route.query.spareIdx, route.query.lang],
  () => {
    editing.value = Boolean(route.query.section || route.query.fault || route.query.lang)
    if (workspace.value) {
      applyRouteDrilldown()
    }
  },
)

// ---- Persistence & Release ----

async function reloadProduct(id:string) {
  await loadWorkspace()
  if (workspace.value?.products.some(p=>p.id===id)) requestProductChange(id)
}

async function loadWorkspace() {
  loading.value = true
  try {
    workspace.value = await apiGetWorkspace()
    if (workspace.value.products.length && !selectedProductId.value) {
      restoreGuide(workspace.value)
    } else {
      syncCommercialForm()
      if (activeGuide.value) selectGuide(activeGuide.value)
    }
    applyRouteDrilldown()
    markClean()
  } catch (err: any) {
    message.error(err?.message || '加载机型工作区失败')
  } finally {
    loading.value = false
  }
}

function cleanStepNoteEmoji(raw: unknown): string {
  if (typeof raw !== 'string') return ''
  return raw
    .replace(/\uFE0F/g, '')
    .replace(/\s*[✅☑️✔]\s*/gu, '，')
    .replace(/[⚠️⚠❗❕]/gu, '')
    .replace(/^[，,、\s]+|[，,\s]+$/gu, '')
    .replace(/\s{2,}/g, ' ')
    .trim()
}

async function saveAllDraft(): Promise<boolean> {
  if (saving.value || !activeProduct.value || !activeGuide.value || !editableContent.value) return false
  saving.value = true
  try {
    const ecPayload: Record<string, string> = {
      label: commercialForm.emergency_contact.label.trim() || '官方售后技术专线',
    }
    if (commercialForm.emergency_contact.phone.trim()) {
      ecPayload.phone = commercialForm.emergency_contact.phone.trim()
    }
    if (commercialForm.emergency_contact.email.trim()) {
      ecPayload.email = commercialForm.emergency_contact.email.trim()
    }
    if (commercialForm.emergency_contact.note.trim()) {
      ecPayload.note = commercialForm.emergency_contact.note.trim()
    }

    const normalizedUnitLoss = Number.isFinite(Number(commercialForm.unit_return_loss))
      ? Math.max(0, Number(commercialForm.unit_return_loss))
      : 0
    commercialForm.unit_return_loss = normalizedUnitLoss

    for (const sp of commercialForm.spares) {
      const rawCost = Number(sp.part_cost)
      sp.part_cost = Number.isFinite(rawCost) && rawCost >= 0 ? rawCost : 0
    }

    if (Array.isArray(editableContent.value.steps)) {
      for (const st of editableContent.value.steps) {
        const rawVal = st?.estimated_mins
        if (rawVal === '' || rawVal === null || rawVal === undefined) {
          st.estimated_mins = null
        } else {
          const parsedMins = Math.round(Number(rawVal))
          st.estimated_mins = Number.isFinite(parsedMins) && parsedMins >= 0 ? parsedMins : null
        }
        if (st?.pitfall_tip && typeof st.pitfall_tip === 'object') {
          if (typeof st.pitfall_tip.zh === 'string') st.pitfall_tip.zh = cleanStepNoteEmoji(st.pitfall_tip.zh)
          if (typeof st.pitfall_tip.en === 'string') st.pitfall_tip.en = cleanStepNoteEmoji(st.pitfall_tip.en)
        }
        if (st?.photo_check?.physical_verify_tip && typeof st.photo_check.physical_verify_tip === 'object') {
          if (typeof st.photo_check.physical_verify_tip.zh === 'string') {
            st.photo_check.physical_verify_tip.zh = cleanStepNoteEmoji(st.photo_check.physical_verify_tip.zh)
          }
          if (typeof st.photo_check.physical_verify_tip.en === 'string') {
            st.photo_check.physical_verify_tip.en = cleanStepNoteEmoji(st.photo_check.physical_verify_tip.en)
          }
        }
      }
    }

    await apiUpdateProduct(activeProduct.value.id, {
      unit_return_loss: normalizedUnitLoss,
      loss_confirmed_by: commercialForm.loss_confirmed_by || null,
      spares: commercialForm.spares,
      emergency_contact: ecPayload,
      service_commitments: commercialForm.service_commitments,
      safety_notice_preset: commercialForm.safety_notice_preset,
      safety_notice_custom: commercialForm.safety_notice_custom,
    })

    const nextBatchCode = editableBatchMeta.batch_code.trim() || activeGuide.value.batch_code
    await apiSaveGuide(activeGuide.value.id, {
      product_id: activeProduct.value.id,
      batch_code: nextBatchCode,
      batch_label_i18n: {
        zh: editableBatchMeta.batch_label_i18n.zh,
        en: editableBatchMeta.batch_label_i18n.en,
      },
      batch_thumb_url: editableBatchMeta.batch_thumb_url,
      content: editableContent.value,
    })

    notifyDraft('草稿已保存，发布后买家可见')
    await loadWorkspace()
    return true
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '保存失败')
    return false
  } finally {
    saving.value = false
  }
}

function openAuthorizeModal() {
  authorizeAgreed.value = false
  showAuthorizeModal.value = true
}

async function authorizeCurrentGuide() {
  if (!activeGuide.value || !authorizeAgreed.value || !authorizerName.value.trim()) return
  if (isDirty.value) {
    const saved = await saveAllDraft()
    if (!saved) return
  }
  authorizing.value = true
  try {
    await apiAuthorizeGuide(activeGuide.value.id, authorizerName.value.trim() || '值班负责人')
    showAuthorizeModal.value = false
    message.success('已发布上线，扫码买家即时拉取最新内容')
    await loadWorkspace()
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '发布失败')
  } finally {
    authorizing.value = false
  }
}

async function createNewProduct() {
  if (!newProd.model_code.trim() || !newProd.short_code.trim() || !newProd.name_zh.trim()) {
    message.warning('请填写完整的机型编码、短链标识和产品名称')
    return
  }
  if (isDirty.value) {
    pendingNavAction.value = { kind: 'create-product' }
    showUnsavedModal.value = true
    return
  }
  await executeCreateNewProduct()
}

async function executeCreateNewProduct() {
  creatingProd.value = true
  try {
    const cloneSource = newProd.clone_from_id
      ? workspace.value?.products.find((p) => p.id === newProd.clone_from_id) || null
      : null
    const defaultBrandName = workspace.value?.tenant.name || ''
    const res = await apiCreateProduct({
      model_code: newProd.model_code.trim(),
      short_code: newProd.short_code.trim(),
      name_i18n: { zh: newProd.name_zh.trim(), en: newProd.model_code.trim() },
      brand_name_i18n: { zh: defaultBrandName, en: defaultBrandName },
      template_type: cloneSource ? (cloneSource.template_type === 'mech_v1' ? 'mech_v1' : 'water_v1') : newProd.template_type,
      currency: newProd.currency,
      unit_return_loss: Number(newProd.unit_return_loss) || 300,
      channel_compliance_profile: newProd.compliance,
    })
    if (cloneSource) {
      await apiUpdateProduct(res.product_id, {
        unit_return_loss: Number(newProd.unit_return_loss) || cloneSource.unit_return_loss,
        loss_confirmed_by: cloneSource.loss_confirmed_by || null,
        spares: JSON.parse(JSON.stringify(cloneSource.spares || [])),
        emergency_contact: JSON.parse(JSON.stringify(cloneSource.emergency_contact || {})),
        service_commitments: JSON.parse(JSON.stringify(cloneSource.service_commitments || [])),
        safety_notice_preset: cloneSource.safety_notice_preset || (cloneSource.template_type === 'mech_v1' ? 'mech' : 'water'),
        safety_notice_custom: JSON.parse(JSON.stringify(cloneSource.safety_notice_custom || { zh: '', en: '' })),
      })
      const sourceGuide = cloneSource.guides?.[0]
      if (sourceGuide?.content) {
        await apiSaveGuide(res.guide_id, {
          product_id: res.product_id,
          batch_code: `${newProd.model_code.trim()}-STD`,
          batch_label_i18n: { zh: '标准版', en: 'Standard' },
          batch_thumb_url: sourceGuide.batch_thumb_url || '',
          content: JSON.parse(JSON.stringify(sourceGuide.content)),
        })
      }
    }
    showNewSkuModal.value = false
    newProd.model_code = ''
    newProd.short_code = ''
    newProd.name_zh = ''
    newProd.clone_from_id = ''
    message.success(
      cloneSource
        ? `已克隆 ${cloneSource.model_code} 创建机型 (${res.short_code})，请核对后发布`
        : `创建机型成功 (${res.short_code})，已处于待发布草稿状态`,
    )
    await loadWorkspace()
    selectedProductId.value = res.product_id
    materialCategory.value = null
    editing.value = false
    onProductChange()
    markClean()
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '创建失败')
  } finally {
    creatingProd.value = false
  }
}

async function createNewBatch() {
  if (!activeProduct.value || !editableContent.value || !newBatch.code.trim() || !newBatch.labelZh.trim()) {
    message.warning('请填写批次代码与外观识别描述')
    return
  }
  creatingBatch.value = true
  try {
    const res = await apiSaveGuide(null, {
      product_id: activeProduct.value.id,
      batch_code: newBatch.code.trim(),
      batch_label_i18n: { zh: newBatch.labelZh.trim(), en: newBatch.code.trim() },
      batch_thumb_url:
        activeProduct.value.template_type === 'mech_v1' ? '/cdn/h1_batch_std.webp' : '/cdn/ro_batch_clip.webp',
      content: editableContent.value,
    })
    showNewBatchModal.value = false
    newBatch.code = ''
    newBatch.labelZh = ''
    message.success('新硬件批次草稿已创建，请核对后点击「发布上线」')
    await loadWorkspace()
    selectedGuideId.value = res.guide_id
    if (activeGuide.value) selectGuide(activeGuide.value)
    markClean()
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '新建批次失败')
  } finally {
    creatingBatch.value = false
  }
}

function onGlobalKeydown(e: KeyboardEvent) {
  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 's') {
    e.preventDefault()
    if (editing.value) void saveAllDraft()
    return
  }
  if (e.key === 'Escape') {
    if (deleteConfirmState.value) {
      deleteConfirmState.value = null
      return
    }
    if (showUnsavedModal.value) {
      cancelUnsavedAction()
      return
    }
    if (showMobileOutlineDrawer.value) {
      showMobileOutlineDrawer.value = false
      return
    }
    if (showPreviewDrawer.value) {
      showPreviewDrawer.value = false
    }
  }
}

function onBeforeUnload(e: BeforeUnloadEvent) {
  if (!isDirty.value) return
  e.preventDefault()
  e.returnValue = ''
}

onBeforeRouteLeave(() => {
  if (!isDirty.value) return true
  return new Promise<boolean>((resolve) => {
    pendingRouteResolve = resolve
    pendingNavAction.value = { kind: 'route' }
    showUnsavedModal.value = true
  })
})

onMounted(() => {
  window.addEventListener('keydown', onGlobalKeydown)
  window.addEventListener('beforeunload', onBeforeUnload)
  void loadWorkspace()
})

onUnmounted(() => {
  window.removeEventListener('keydown', onGlobalKeydown)
  window.removeEventListener('beforeunload', onBeforeUnload)
  if (pendingRouteResolve) {
    pendingRouteResolve(false)
    pendingRouteResolve = null
  }
})
</script>
