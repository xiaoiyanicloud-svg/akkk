<template>
  <div class="space-y-5 max-w-6xl">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-zinc-900 tracking-tight">多批次图文图纸 &amp; 坐标热区可视化编排</h1>
        <p class="text-xs text-zinc-500 mt-0.5">
          任何步骤图文修改后，必须点击【签发授权上线】更新 content_confirmed_at 才会对真实买家的扫一扫生效
        </p>
      </div>
      <div class="flex items-center gap-2">
        <n-button secondary size="small" :disabled="!activeProduct" @click="showNewBatchModal = true">
          + 新增硬件批次
        </n-button>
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
          <a
            v-if="primaryShortCode"
            :href="`http://localhost:5173/s/${primaryShortCode}?preview=1`"
            target="_blank"
            class="block w-full text-center py-2 rounded-lg border border-stone-300 bg-stone-50 text-xs font-semibold text-zinc-700 hover:bg-stone-100"
          >
            预览草稿效果 (?preview=1)
          </a>
        </div>
      </div>

      <!-- Right 2 Columns: Visual Step & Hotspot Editor -->
      <div v-if="activeGuide && editableContent" class="lg:col-span-2 bg-white rounded-2xl border border-stone-200 p-5 space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2 border-b border-stone-100 pb-3">
          <div class="flex flex-wrap items-center gap-2">
            <span class="text-sm font-bold text-zinc-900">编辑步骤 ({{ editableContent.steps.length }})</span>
            <n-select
              v-model:value="selectedStepIdx"
              size="small"
              class="w-56"
              :options="stepOptions"
            />
            <n-button size="small" secondary @click="addNewStep">+ 新增步骤</n-button>
            <n-button
              size="small"
              tertiary
              type="error"
              :disabled="editableContent.steps.length <= 1"
              @click="removeCurrentStep"
            >
              删除此步
            </n-button>
          </div>
          <n-button type="primary" size="small" :loading="saving" @click="saveGuideContent">
            保存修改 (创建草稿等待授权)
          </n-button>
        </div>

        <div v-if="currentStep" class="space-y-4">
          <div class="grid grid-cols-1 md:grid-cols-3 gap-3">
            <div>
              <div class="text-xs font-semibold text-zinc-500 mb-1">步骤所属场景</div>
              <n-select v-model:value="currentStep.scene" :options="sceneOpts" />
            </div>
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

          <div>
            <div class="text-xs font-semibold text-zinc-500 mb-1">10秒微视频地址 (.mp4 可选，留空则显示矢量/图纸)</div>
            <n-input v-model:value="currentStep.video_url" placeholder="https://cdn.example.com/step1.mp4 (可选)" />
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

          <!-- Photo Check Config + PASS/FAIL Macro Upload -->
          <div v-if="currentStep.photo_check" class="p-4 rounded-xl bg-stone-50 border border-stone-200 space-y-3">
            <div class="flex items-center justify-between">
              <span class="text-xs font-bold text-zinc-800">AI 拍照质检核心差异点 &amp; 厂区正误标样图</span>
              <n-tag size="tiny" :type="currentStep.photo_check.enabled ? 'success' : 'default'">
                {{ currentStep.photo_check.enabled ? '已启用拍照核验' : '未启用' }}
              </n-tag>
            </div>
            <n-input
              v-model:value="currentStep.photo_check.difference_highlight.zh"
              placeholder="如：正确=黑线完全入卡；错误=留缝3mm"
            />
            <div class="grid grid-cols-1 md:grid-cols-2 gap-3">
              <div class="p-2.5 rounded-lg bg-white border border-stone-200 flex items-center gap-3">
                <img :src="currentStep.photo_check.pass_ref_img_url" alt="PASS" class="w-16 h-12 rounded object-cover bg-zinc-950 shrink-0" />
                <div class="text-xs space-y-1">
                  <div class="font-semibold text-emerald-700">PASS 标准正确示例图</div>
                  <label class="text-blue-600 cursor-pointer underline">
                    上传替换正确照
                    <input type="file" accept="image/*" class="hidden" @change="onUploadRefPhoto($event, 'pass')" />
                  </label>
                </div>
              </div>
              <div class="p-2.5 rounded-lg bg-white border border-stone-200 flex items-center gap-3">
                <img :src="currentStep.photo_check.fail_ref_img_url" alt="FAIL" class="w-16 h-12 rounded object-cover bg-zinc-950 shrink-0" />
                <div class="text-xs space-y-1">
                  <div class="font-semibold text-red-700">FAIL 常见错误示例图</div>
                  <label class="text-blue-600 cursor-pointer underline">
                    上传替换错误照
                    <input type="file" accept="image/*" class="hidden" @change="onUploadRefPhoto($event, 'fail')" />
                  </label>
                </div>
              </div>
            </div>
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

    <!-- New Hardware Batch Modal -->
    <n-modal v-model:show="showNewBatchModal" preset="card" title="为当前机型新增硬件批次" style="width: 460px">
      <div class="space-y-3">
        <n-input v-model:value="newBatch.code" placeholder="批次代码 (如 2026-V2)" />
        <n-input v-model:value="newBatch.labelZh" placeholder="给买家看的批次特征描述 (如 2026改款·金属快接)" />
        <n-button type="primary" block :loading="creatingBatch" @click="createNewBatch">复制当前结构新建批次</n-button>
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
const showNewBatchModal = ref(false)
const creatingBatch = ref(false)

const newProd = reactive({
  model_code: '',
  short_code: '',
  name_zh: '',
  unit_return_loss: 320,
  compliance: 'STANDARD_DIRECT' as ChannelComplianceProfile,
})

const newBatch = reactive({
  code: '',
  labelZh: '',
})

const complianceOpts = [
  { label: '国内/直连合规 (允许耗材复购)', value: 'STANDARD_DIRECT' },
  { label: '亚马逊纯售后合规 (物理剥离外链)', value: 'AMAZON_PURE_SUPPORT' },
]

const sceneOpts = [
  { label: '新机开箱安装 (unboxing_install)', value: 'unboxing_install' },
  { label: '日常使用保养 (daily_operation)', value: 'daily_operation' },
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

const primaryShortCode = computed(() => activeProduct.value?.channels?.[0]?.short_code || '')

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

function addNewStep() {
  if (!editableContent.value) return
  const n = (editableContent.value.steps?.length || 0) + 1
  const specKeys = (editableContent.value.spec_options || []).map((s: any) => s.key)
  editableContent.value.steps.push({
    step_id: `step_custom_${Date.now()}`,
    scene: 'unboxing_install',
    apply_specs: specKeys,
    title: { zh: `第${n}步：新增加装步骤`, en: `Step ${n}: Additional Step` },
    instruction: { zh: '请填写具体的关键安装动作与观察要求。', en: 'Enter detailed step instructions.' },
    pitfall_tip: { zh: '请勿带电带压操作接口。', en: 'Disconnect power and pressure before servicing.' },
    video_url: null,
    poster_url: '/cdn/ro_s2_diagram.webp',
    voice_url: {},
    hotspots: [{ x_pct: 50, y_pct: 50, label: { zh: '操作关注点', en: 'Target Point' } }],
    quick_faqs: [],
  })
  selectedStepIdx.value = editableContent.value.steps.length - 1
}

function removeCurrentStep() {
  if (!editableContent.value || editableContent.value.steps.length <= 1) return
  editableContent.value.steps.splice(selectedStepIdx.value, 1)
  selectedStepIdx.value = Math.max(0, selectedStepIdx.value - 1)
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

async function onUploadRefPhoto(e: Event, kind: 'pass' | 'fail') {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || !currentStep.value?.photo_check) return
  try {
    const res = await apiUploadMedia(file)
    if (kind === 'pass') currentStep.value.photo_check.pass_ref_img_url = res.url
    else currentStep.value.photo_check.fail_ref_img_url = res.url
    message.success(`${kind.toUpperCase()} 标准样图上传成功`)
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

async function createNewBatch() {
  if (!activeProduct.value || !editableContent.value || !newBatch.code.trim() || !newBatch.labelZh.trim()) {
    message.warning('请填写批次编码与批次外观说明')
    return
  }
  creatingBatch.value = true
  try {
    const res = await apiSaveGuide(null, {
      product_id: activeProduct.value.id,
      batch_code: newBatch.code.trim(),
      batch_label_i18n: { zh: newBatch.labelZh.trim(), en: newBatch.code.trim() },
      batch_thumb_url: '/cdn/ro_batch_clip.webp',
      content: editableContent.value,
    })
    showNewBatchModal.value = false
    newBatch.code = ''
    newBatch.labelZh = ''
    message.success('新硬件批次草稿创建成功，请核对后点【签发授权上线】')
    await loadWorkspace()
    selectedGuideId.value = res.guide_id
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '新建批次失败')
  } finally {
    creatingBatch.value = false
  }
}

onMounted(loadWorkspace)
</script>
