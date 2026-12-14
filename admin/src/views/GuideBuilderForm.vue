<template>
  <div class="space-y-5 max-w-6xl">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-zinc-900 tracking-tight">多批次图文图纸 & 坐标热区可视化编排</h1>
        <p class="text-xs text-zinc-500 mt-0.5">
          任何步骤图文修改后，必须点击【签发授权上线】更新 content_confirmed_at 才会对真实买家的扫一扫生效
        </p>
      </div>
      <div class="flex items-center gap-2">
        <n-button secondary size="small" @click="showNewSkuModal = true">+ 新增机型 SKU</n-button>
      </div>
    </div>

    <div v-if="workspace" class="grid grid-cols-1 lg:grid-cols-3 gap-5">
      <!-- Left Column: Product & Batch Selector -->
      <div class="bg-white rounded-2xl border border-stone-200 p-4 space-y-4">
        <div>
          <div class="text-xs font-semibold text-zinc-500 mb-1.5">选择机型</div>
          <n-select
            v-model:value="selectedProductId"
            :options="productOptions"
            @update:value="onProductChange"
          />
        </div>

        <div v-if="activeProduct">
          <div class="text-xs font-semibold text-zinc-500 mb-1.5">版本/批次 ({{ activeProduct.guides.length }})</div>
          <div class="space-y-2">
            <button
              v-for="g in activeProduct.guides"
              :key="g.id"
              type="button"
              class="w-full p-3 rounded-xl border text-left transition"
              :class="selectedGuideId === g.id ? 'border-zinc-900 bg-stone-50' : 'border-stone-200 bg-white'"
              @click="selectGuide(g)"
            >
              <div class="flex items-center justify-between">
                <span class="font-mono text-xs font-bold">{{ g.batch_code }} (v{{ g.version_no }})</span>
                <n-tag :type="g.content_confirmed_at ? 'success' : 'warning'" size="tiny">
                  {{ g.content_confirmed_at ? '已授权上线' : '待老板授权' }}
                </n-tag>
              </div>
              <div class="text-xs text-zinc-600 mt-1">{{ g.batch_label_i18n.zh || g.batch_label_i18n.en }}</div>
            </button>
          </div>
        </div>

        <div v-if="activeGuide" class="pt-3 border-t border-stone-200 space-y-2">
          <n-input v-model:value="authorizerName" size="small" placeholder="授权人姓名 (如 张总)" />
          <n-button type="primary" block size="medium" @click="authorizeCurrentGuide">
            签发授权上线 ({{ activeGuide.batch_code }})
          </n-button>
        </div>
      </div>

      <!-- Right 2 Columns: Visual Step & Hotspot Editor -->
      <div v-if="activeGuide && editableContent" class="lg:col-span-2 bg-white rounded-2xl border border-stone-200 p-5 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-stone-100 pb-3">
          <div class="flex items-center gap-2">
            <span class="text-sm font-bold text-zinc-900">编辑步骤 ({{ editableContent.steps.length }})</span>
            <n-select
              v-model:value="selectedStepIdx"
              size="small"
              class="w-56"
              :options="stepOptions"
            />
          </div>
          <n-button type="primary" size="small" :loading="saving" @click="saveGuideContent">
            保存修改 (创建草稿等待授权)
          </n-button>
        </div>

        <div v-if="currentStep" class="space-y-4">
          <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <div class="text-xs font-semibold text-zinc-500 mb-1">步骤标题 (中文)</div>
              <n-input v-model:value="currentStep.title.zh" />
            </div>
            <div>
              <div class="text-xs font-semibold text-zinc-500 mb-1">Step Title (EN)</div>
              <n-input v-model:value="currentStep.title.en" />
            </div>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
            <div>
              <div class="text-xs font-semibold text-zinc-500 mb-1">操作说明 (中文)</div>
              <n-input v-model:value="currentStep.instruction.zh" type="textarea" :rows="2" />
            </div>
            <div>
              <div class="text-xs font-semibold text-zinc-500 mb-1">避坑提示 (Pitfall Warning)</div>
              <n-input v-model:value="pitfallZh" type="textarea" :rows="2" />
            </div>
          </div>

          <!-- Click-on-Diagram Hotspot Picker -->
          <div class="space-y-2">
            <div class="flex items-center justify-between">
              <span class="text-xs font-semibold text-zinc-600">
                点击下方图纸任意位置可直接校准热区坐标 ({ x_pct, y_pct })
              </span>
              <label class="text-xs font-semibold text-blue-600 cursor-pointer underline">
                上传替换主图纸 (自动转 WebP)
                <input type="file" accept="image/*" class="hidden" @change="onUploadStepPoster" />
              </label>
            </div>

            <div
              class="relative w-full h-64 rounded-xl overflow-hidden border border-stone-300 bg-zinc-950 cursor-crosshair select-none"
              @click="onPickHotspot"
            >
              <img :src="currentStep.poster_url" alt="" class="w-full h-full object-contain" />
              <div
                v-for="(hs, idx) in currentStep.hotspots"
                :key="idx"
                class="absolute -translate-x-1/2 -translate-y-1/2 pointer-events-none"
                :style="{ left: `${hs.x_pct}%`, top: `${hs.y_pct}%` }"
              >
                <div class="w-8 h-8 rounded-full border-2 border-amber-400 bg-amber-400/25" />
                <span class="block text-[10px] font-mono bg-amber-400 text-zinc-950 px-1.5 rounded font-bold mt-0.5 whitespace-nowrap">
                  {{ hs.x_pct.toFixed(1) }}%, {{ hs.y_pct.toFixed(1) }}%
                </span>
              </div>
            </div>
          </div>

          <!-- Difference Highlight for Photo Inspection -->
          <div v-if="currentStep.photo_check" class="p-3.5 rounded-xl bg-stone-50 border border-stone-200 space-y-2.5">
            <div class="text-xs font-bold text-zinc-800">AI 拍照比对核心差异点提示 (1 句话防出错)</div>
            <n-input v-model:value="currentStep.photo_check.difference_highlight.zh" placeholder="如：正确=黑线完全入卡；错误=留缝3mm" />
          </div>
        </div>
      </div>
    </div>

    <!-- New Product SKU Modal -->
    <n-modal v-model:show="showNewSkuModal" preset="card" title="新增机型 SKU" style="width: 480px">
      <div class="space-y-3">
        <n-input v-model:value="newProd.model_code" placeholder="机型编码 (如 KF-300)" />
        <n-input v-model:value="newProd.short_code" placeholder="二维码短链码 (仅英文数字, 如 kf300)" />
        <n-input v-model:value="newProd.name_zh" placeholder="产品名称 (如 半自动商用咖啡机)" />
        <n-input-number v-model:value="newProd.unit_return_loss" :min="10" placeholder="单次退货/上门损失基准" style="width: 100%" />
        <n-select v-model:value="newProd.compliance" :options="complianceOpts" />
        <n-button type="primary" block :loading="creatingProd" @click="createNewProduct">立即创建初始样板</n-button>
      </div>
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { NButton, NInput, NInputNumber, NModal, NSelect, NTag, useMessage } from 'naive-ui'
import { computed, onMounted, reactive, ref, watch } from 'vue'
import type { ChannelComplianceProfile, WorkspaceGuide, WorkspaceResponse } from '../types'
import { apiAuthorizeGuide, apiCreateProduct, apiGetWorkspace, apiSaveGuide, apiUploadMedia } from '../utils/api'

const message = useMessage()
const workspace = ref<WorkspaceResponse | null>(null)
const selectedProductId = ref('')
const selectedGuideId = ref('')
const selectedStepIdx = ref(0)
const editableContent = ref<Record<string, any> | null>(null)
const authorizerName = ref('张总')
const saving = ref(false)
const showNewSkuModal = ref(false)
const creatingProd = ref(false)

const newProd = reactive({
  model_code: '',
  short_code: '',
  name_zh: '',
  unit_return_loss: 320,
  compliance: 'STANDARD_DIRECT' as ChannelComplianceProfile,
})

const complianceOpts = [
  { label: '国内/直连合规 (允许耗材复购)', value: 'STANDARD_DIRECT' },
  { label: '亚马逊纯售后合规 (物理剥离外链)', value: 'AMAZON_PURE_SUPPORT' },
]

const productOptions = computed(() =>
  (workspace.value?.products || []).map((p) => ({
    label: `${p.model_code} · ${p.name_i18n.zh || p.name_i18n.en}`,
    value: p.id,
  })),
)

const activeProduct = computed(
  () => workspace.value?.products.find((p) => p.id === selectedProductId.value) || null,
)

const activeGuide = computed(
  () => activeProduct.value?.guides.find((g) => g.id === selectedGuideId.value) || null,
)

const stepOptions = computed(() =>
  (editableContent.value?.steps || []).map((st: any, idx: number) => ({
    label: `Step ${idx + 1}: ${st.title?.zh || st.title?.en || st.step_id}`,
    value: idx,
  })),
)

const currentStep = computed(() => editableContent.value?.steps?.[selectedStepIdx.value] || null)

const pitfallZh = computed({
  get: () => currentStep.value?.pitfall_tip?.zh || '',
  set: (v: string) => {
    if (!currentStep.value) return
    if (!currentStep.value.pitfall_tip) currentStep.value.pitfall_tip = { zh: '', en: '' }
    currentStep.value.pitfall_tip.zh = v
  },
})

function selectGuide(g: WorkspaceGuide) {
  selectedGuideId.value = g.id
  editableContent.value = JSON.parse(JSON.stringify(g.content))
  selectedStepIdx.value = 0
}

function onProductChange() {
  const g = activeProduct.value?.guides[0]
  if (g) selectGuide(g)
}

watch(activeProduct, (p) => {
  if (p && p.guides.length && !p.guides.some((g) => g.id === selectedGuideId.value)) {
    selectGuide(p.guides[0])
  }
})

async function loadWorkspace() {
  workspace.value = await apiGetWorkspace()
  if (workspace.value.products.length && !selectedProductId.value) {
    selectedProductId.value = workspace.value.products[0].id
    onProductChange()
  } else if (activeGuide.value) {
    selectGuide(activeGuide.value)
  }
}

function onPickHotspot(e: MouseEvent) {
  if (!currentStep.value) return
  const target = e.currentTarget as HTMLElement
  const rect = target.getBoundingClientRect()
  const x = Math.max(2, Math.min(98, ((e.clientX - rect.left) / rect.width) * 100))
  const y = Math.max(2, Math.min(98, ((e.clientY - rect.top) / rect.height) * 100))
  if (!currentStep.value.hotspots?.length) {
    currentStep.value.hotspots = [{ x_pct: x, y_pct: y, label: { zh: '关键部位', en: 'Key Point' } }]
  } else {
    currentStep.value.hotspots[0].x_pct = Number(x.toFixed(1))
    currentStep.value.hotspots[0].y_pct = Number(y.toFixed(1))
  }
}

async function onUploadStepPoster(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || !currentStep.value) return
  try {
    const res = await apiUploadMedia(file)
    currentStep.value.poster_url = res.url
    message.success('图纸上传并压缩为 WebP 成功')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '上传失败')
  }
}

async function saveGuideContent() {
  if (!activeProduct.value || !activeGuide.value || !editableContent.value) return
  saving.value = true
  try {
    await apiSaveGuide(activeGuide.value.id, {
      product_id: activeProduct.value.id,
      batch_code: activeGuide.value.batch_code,
      batch_label_i18n: activeGuide.value.batch_label_i18n,
      batch_thumb_url: activeGuide.value.batch_thumb_url,
      content: editableContent.value,
    })
    message.success('图纸步骤已保存，请点击左侧【签发授权上线】生效！')
    await loadWorkspace()
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '保存失败')
  } finally {
    saving.value = false
  }
}

async function authorizeCurrentGuide() {
  if (!activeGuide.value) return
  try {
    await apiAuthorizeGuide(activeGuide.value.id, authorizerName.value || '值班负责人')
    message.success('已签发上线授权，终端扫码即时拉取最新图纸！')
    await loadWorkspace()
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '授权失败')
  }
}

async function createNewProduct() {
  if (!newProd.model_code || !newProd.short_code || !newProd.name_zh) {
    message.warning('请填写完整的机型编码、短码和产品名称')
    return
  }
  creatingProd.value = true
  try {
    const res = await apiCreateProduct({
      model_code: newProd.model_code,
      short_code: newProd.short_code,
      name_i18n: { zh: newProd.name_zh, en: newProd.model_code },
      brand_name_i18n: { zh: workspace.value?.tenant.name || 'OEM', en: 'OEM' },
      template_type: 'water_v1',
      currency: 'CNY',
      unit_return_loss: newProd.unit_return_loss,
      channel_compliance_profile: newProd.compliance,
    })
    showNewSkuModal.value = false
    message.success(`创建 SKU 成功 (${res.short_code})`)
    await loadWorkspace()
    selectedProductId.value = res.product_id
    onProductChange()
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '创建失败')
  } finally {
    creatingProd.value = false
  }
}

onMounted(loadWorkspace)
</script>
