<template>
  <div
    v-if="show"
    class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
    @click.self="close"
  >
    <div class="w-full max-w-2xl max-h-[88vh] bg-white rounded-xl border border-[#EAECF0] flex flex-col overflow-hidden">
      <!-- Header -->
      <div class="px-5 py-3.5 border-b border-[#EAECF0] flex items-center justify-between gap-3 shrink-0">
        <div class="flex items-center gap-2 min-w-0">
          <Sparkles class="w-4 h-4 text-[#2563EB] shrink-0" />
          <div class="min-w-0">
            <h3 class="text-sm font-bold text-[#111827] m-0 truncate">
              AI 智能导入说明书与差评（{{ modelCode }}）
            </h3>
            <p class="text-[11px] text-[#6B7280] m-0 mt-0.5 truncate">
              支持说明书文本、差评与实拍说明书页三合一输入，一键解析后可逐条勾选合入
            </p>
          </div>
        </div>
        <button
          type="button"
          class="text-[#6B7280] hover:text-[#111827] p-1 rounded-lg hover:bg-[#F5F6F8] cursor-pointer"
          @click="close"
        >
          <X class="w-4 h-4" />
        </button>
      </div>

      <!-- Body -->
      <div class="p-5 overflow-y-auto ak-scroll space-y-4 flex-1">
        <!-- Input Step -->
        <template v-if="!previewResult">
          <div class="space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-semibold text-[#111827]">1. 原始说明书文本（安装、换芯保养、报错说明）</span>
              <button
                type="button"
                class="text-xs font-medium text-[#2563EB] hover:underline cursor-pointer"
                @click="fillSample"
              >
                填入演示样本
              </button>
            </div>
            <textarea
              v-model="manualText"
              rows="5"
              placeholder="可直接粘贴厂内说明书文字，例如：&#10;1. 关闭冷水角阀，三通阀缠生料带顺时针拧紧。&#10;2. 白色PE管垂直插到底18mm，卡入蓝色C型卡扣防漏。&#10;3. 首次通水冲洗3分钟排尽空气。&#10;4. 半年更换PPC滤芯后，通电长按复位键3秒清零红灯。"
              class="w-full p-2.5 rounded-lg border border-[#EAECF0] bg-[#F5F6F8] focus:bg-white text-xs text-[#111827] leading-relaxed placeholder:text-[#9CA3AF] focus:outline-none focus:border-[#2563EB] transition resize-none"
            />
          </div>

          <div class="space-y-1.5">
            <label class="block text-xs font-semibold text-[#111827]">
              2. 电商高频差评 / 客服最常被问的问题（每行一条或用 | 分隔）
            </label>
            <textarea
              v-model="reviewsText"
              rows="3"
              placeholder="例如：&#10;通水后机器嗡嗡响不出水，还亮红灯 AIR-01&#10;快接接口漏水，不知道要插到底并卡蓝色卡扣&#10;换完新滤芯面板红灯一直闪不知道怎么消"
              class="w-full p-2.5 rounded-lg border border-[#EAECF0] bg-[#F5F6F8] focus:bg-white text-xs text-[#111827] leading-relaxed placeholder:text-[#9CA3AF] focus:outline-none focus:border-[#2563EB] transition resize-none"
            />
          </div>

          <!-- 3. Multimodal Manual Images -->
          <div class="space-y-2">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-semibold text-[#111827]">
                3. 说明书拍照 / 截图（选填，最多 6 张，自动压缩识别）
              </span>
              <span class="text-[11px] text-[#9CA3AF] tabular-nums">{{ uploadedImages.length }}/6</span>
            </div>

            <div
              class="rounded-lg border border-dashed p-3 transition"
              :class="dragOver ? 'border-[#2563EB] bg-[#EFF6FF]/60' : 'border-[#D1D5DB] bg-[#FAFBFD]'"
              @dragover.prevent="dragOver = true"
              @dragleave.prevent="dragOver = false"
              @drop.prevent="onDropImages"
            >
              <div class="flex flex-wrap items-center justify-between gap-2">
                <div class="text-xs text-[#6B7280]">
                  将纸质说明书拍照图或排版截图拖拽到此处，或点击右侧选择图片
                </div>
                <label
                  class="h-7 px-2.5 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/70 hover:bg-[#EFF6FF] text-[#2563EB] text-[11px] font-semibold inline-flex items-center gap-1 cursor-pointer transition"
                >
                  <ImagePlus class="w-3.5 h-3.5" />
                  <span>{{ compressing ? '压缩中...' : '选择说明书图片' }}</span>
                  <input
                    type="file"
                    accept="image/*"
                    multiple
                    class="hidden"
                    :disabled="compressing || uploadedImages.length >= 6"
                    @change="onPickImages"
                  />
                </label>
              </div>

              <div v-if="uploadedImages.length" class="mt-2.5 grid grid-cols-3 sm:grid-cols-6 gap-2">
                <div
                  v-for="(imgUrl, idx) in uploadedImages"
                  :key="idx"
                  class="relative aspect-square rounded-lg overflow-hidden border border-[#EAECF0] bg-white group"
                >
                  <img :src="imgUrl" alt="说明书页" class="w-full h-full object-cover" />
                  <button
                    type="button"
                    class="absolute top-1 right-1 w-5 h-5 rounded-full bg-black/70 text-white flex items-center justify-center opacity-85 hover:opacity-100 cursor-pointer"
                    title="移除"
                    @click="uploadedImages.splice(idx, 1)"
                  >
                    <X class="w-3 h-3" />
                  </button>
                </div>
              </div>
            </div>
          </div>

          <div
            v-if="parseError"
            class="px-3 py-2 rounded-lg bg-[#FEF2F2] border border-[#FECACA] text-xs text-[#B91C1C]"
          >
            {{ parseError }}
          </div>
        </template>

        <!-- Preview & Selective Check Step -->
        <template v-else>
          <div class="p-3.5 rounded-lg bg-[#F5F6F8] border border-[#EAECF0] space-y-2.5">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="inline-flex items-center gap-1.5 text-xs font-bold text-[#111827]">
                <CheckCircle2 class="w-4 h-4 text-[#2563EB]" />
                <span>AI 结构化解析完成（请勾选要保留的条目）</span>
              </span>
              <span
                class="px-2 py-0.5 rounded-md text-[10px] font-medium border"
                :class="
                  previewResult.source === 'live_llm'
                    ? 'bg-[#EFF6FF] border-[#BFDBFE] text-[#2563EB]'
                    : 'bg-white border-[#EAECF0] text-[#6B7280]'
                "
              >
                {{ previewResult.source === 'live_llm' ? '大模型多模态解析' : '本地智能规则引擎' }}
              </span>
            </div>

            <p class="text-xs text-[#374151] m-0 leading-relaxed">{{ previewResult.summary }}</p>

            <!-- Selected Stats Pills -->
            <div class="flex flex-wrap gap-1.5 pt-0.5">
              <span class="px-2 py-0.5 rounded bg-white border border-[#EAECF0] text-[11px] font-medium text-[#111827] tabular-nums">
                已选步骤 {{ selectedStepIdxs.length }}/{{ previewSteps.length }}
              </span>
              <span class="px-2 py-0.5 rounded bg-white border border-[#EAECF0] text-[11px] font-medium text-[#111827] tabular-nums">
                已选故障 {{ selectedFaultIdxs.length }}/{{ previewFaults.length }}
              </span>
              <span class="px-2 py-0.5 rounded bg-white border border-[#EAECF0] text-[11px] font-medium text-[#111827] tabular-nums">
                已选配件 {{ selectedSpareIdxs.length }}/{{ previewSpares.length }}
              </span>
              <span
                v-if="statsView.images > 0"
                class="px-2 py-0.5 rounded bg-[#EFF6FF] border border-[#BFDBFE] text-[11px] font-medium text-[#2563EB] tabular-nums"
              >
                已识图 {{ statsView.images }} 张
              </span>
            </div>
          </div>

          <!-- Extracted Contact & Safety Summary -->
          <div
            v-if="previewResult.emergency_contact?.phone || previewResult.emergency_contact?.email || previewResult.safety_notice_preset"
            class="px-3 py-2 rounded-lg bg-white border border-[#EAECF0] flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-[#6B7280]"
          >
            <span v-if="previewResult.emergency_contact?.phone">
              售后电话：<strong class="font-mono text-[#111827]">{{ previewResult.emergency_contact.phone }}</strong>
            </span>
            <span v-if="previewResult.emergency_contact?.email">
              跨境邮箱：<strong class="font-mono text-[#111827]">{{ previewResult.emergency_contact.email }}</strong>
            </span>
            <span v-if="previewResult.safety_notice_preset">
              安全警示：<strong class="text-[#111827]">{{ safetyLabel(previewResult.safety_notice_preset) }}</strong>
            </span>
          </div>

          <!-- Selective Steps Preview -->
          <div class="space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-semibold text-[#111827]">
                生成的步骤与保养复位卡（{{ selectedStepIdxs.length }}/{{ previewSteps.length }}）
              </span>
              <button
                v-if="previewSteps.length"
                type="button"
                class="text-[11px] font-medium text-[#2563EB] hover:underline cursor-pointer"
                @click="toggleAllSteps"
              >
                {{ selectedStepIdxs.length === previewSteps.length ? '全不选' : '全选' }}
              </button>
            </div>
            <div class="space-y-1.5">
              <label
                v-for="(st, idx) in previewSteps"
                :key="st.step_id || idx"
                class="p-2.5 rounded-lg border flex items-start gap-2.5 cursor-pointer transition"
                :class="
                  selectedStepIdxs.includes(idx)
                    ? 'border-[#2563EB]/60 bg-[#EFF6FF]/25'
                    : 'border-[#EAECF0] bg-white opacity-70'
                "
              >
                <input
                  v-model="selectedStepIdxs"
                  type="checkbox"
                  :value="idx"
                  class="mt-0.5 w-4 h-4 accent-[#111827] shrink-0"
                />
                <div class="min-w-0 flex-1">
                  <div class="flex items-center justify-between gap-2">
                    <span class="text-xs font-semibold text-[#111827]">
                      {{ st.title?.zh || st.title?.en }}
                    </span>
                    <span
                      class="px-1.5 py-0.5 rounded text-[10px] font-medium shrink-0"
                      :class="st.scene === 'daily_operation' ? 'bg-[#EFF6FF] text-[#2563EB]' : 'bg-[#F3F4F6] text-[#6B7280]'"
                    >
                      {{ st.scene === 'daily_operation' ? '保养复位' : '安装步骤' }}
                    </span>
                  </div>
                  <div class="text-[11px] text-[#6B7280] mt-0.5 line-clamp-2">
                    {{ st.instruction?.zh || st.instruction?.en }}
                  </div>
                </div>
              </label>
            </div>
          </div>

          <!-- Selective Faults Preview -->
          <div class="space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-semibold text-[#111827]">
                提炼的高频假故障排查卡（{{ selectedFaultIdxs.length }}/{{ previewFaults.length }}）
              </span>
              <button
                v-if="previewFaults.length"
                type="button"
                class="text-[11px] font-medium text-[#2563EB] hover:underline cursor-pointer"
                @click="toggleAllFaults"
              >
                {{ selectedFaultIdxs.length === previewFaults.length ? '全不选' : '全选' }}
              </button>
            </div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
              <label
                v-for="(fc, fIdx) in previewFaults"
                :key="fc.fault_id || fIdx"
                class="p-2.5 rounded-lg border flex items-start gap-2 cursor-pointer transition"
                :class="
                  selectedFaultIdxs.includes(fIdx)
                    ? 'border-[#2563EB]/60 bg-[#EFF6FF]/25'
                    : 'border-[#EAECF0] bg-white opacity-70'
                "
              >
                <input
                  v-model="selectedFaultIdxs"
                  type="checkbox"
                  :value="fIdx"
                  class="mt-0.5 w-4 h-4 accent-[#111827] shrink-0"
                />
                <div class="min-w-0 flex-1">
                  <div class="flex items-center gap-1.5">
                    <span class="px-1.5 py-0.5 rounded bg-[#111827] text-white font-mono text-[10px] font-bold shrink-0">
                      {{ fc.error_code }}
                    </span>
                    <span class="text-xs font-semibold text-[#111827] truncate">
                      {{ fc.symptom_title?.zh || fc.symptom_title?.en }}
                    </span>
                  </div>
                  <div class="text-[11px] text-[#6B7280] mt-1 truncate">
                    关联配件：{{ fc.fallback_spare_sku || '无' }}
                  </div>
                </div>
              </label>
            </div>
          </div>

          <!-- Selective Spares Preview -->
          <div class="space-y-1.5">
            <div class="flex items-center justify-between gap-2">
              <span class="text-xs font-semibold text-[#111827]">
                识别的原厂易损配件（{{ selectedSpareIdxs.length }}/{{ previewSpares.length }}）
              </span>
              <button
                v-if="previewSpares.length"
                type="button"
                class="text-[11px] font-medium text-[#2563EB] hover:underline cursor-pointer"
                @click="toggleAllSpares"
              >
                {{ selectedSpareIdxs.length === previewSpares.length ? '全不选' : '全选' }}
              </button>
            </div>
            <div class="flex flex-wrap gap-1.5">
              <label
                v-for="(sp, sIdx) in previewSpares"
                :key="sp.sku || sIdx"
                class="px-2.5 py-1.5 rounded-md border text-[11px] inline-flex items-center gap-1.5 cursor-pointer transition"
                :class="
                  selectedSpareIdxs.includes(sIdx)
                    ? 'bg-[#EFF6FF]/40 border-[#2563EB]/60 text-[#111827]'
                    : 'bg-[#F5F6F8] border-[#EAECF0] text-[#6B7280] opacity-70'
                "
              >
                <input
                  v-model="selectedSpareIdxs"
                  type="checkbox"
                  :value="sIdx"
                  class="w-3.5 h-3.5 accent-[#111827]"
                />
                <span class="font-mono text-[#6B7280]">{{ sp.sku }}</span>
                <span>· {{ sp.name_i18n?.zh || sp.name_i18n?.en }}</span>
                <span v-if="sp.allow_free_claim !== false" class="text-[#2563EB]">· 免费补件</span>
              </label>
            </div>
          </div>

          <!-- Diff Hint Strip -->
          <div class="rounded-lg border border-[#EAECF0] bg-[#FAFBFD] px-3 py-2 text-[11px] text-[#374151]">
            <strong>合入预览：</strong>
            将写入已勾选的
            <strong class="text-[#111827]">{{ selectedStepIdxs.length }} 步</strong>、
            <strong class="text-[#111827]">{{ selectedFaultIdxs.length }} 张故障卡</strong>、
            <strong class="text-[#111827]">{{ selectedSpareIdxs.length }} 件配件</strong>
            <span v-if="currentCounts" class="text-[#6B7280]">
              （当前已有 {{ currentCounts.steps }} 步 / {{ currentCounts.faults }} 故障 / {{ currentCounts.spares }} 配件；选「合并补充」按 ID/SKU 去重追加，选「覆盖写入」将整体替换）
            </span>
          </div>
        </template>
      </div>

      <!-- Footer -->
      <div class="px-5 py-3 border-t border-[#EAECF0] bg-[#FAFBFD] flex flex-wrap items-center justify-end gap-2 shrink-0">
        <template v-if="!previewResult">
          <button
            type="button"
            class="h-9 px-3.5 rounded-lg border border-[#EAECF0] bg-white text-xs font-medium text-[#6B7280] hover:text-[#111827] cursor-pointer"
            @click="close"
          >
            取消
          </button>
          <button
            type="button"
            :disabled="parsing || compressing || !canSubmit"
            class="h-9 px-4 rounded-lg bg-[#111827] hover:bg-[#1f2937] disabled:opacity-50 text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
            @click="runParse"
          >
            <Loader2 v-if="parsing" class="w-3.5 h-3.5 animate-spin" />
            <Sparkles v-else class="w-3.5 h-3.5" />
            <span>{{ parsing ? 'AI 解析中...' : 'AI 一键解析生成' }}</span>
          </button>
        </template>

        <template v-else>
          <button
            type="button"
            class="h-9 px-3.5 rounded-lg border border-[#EAECF0] bg-white text-xs font-medium text-[#6B7280] hover:text-[#111827] cursor-pointer mr-auto"
            @click="previewResult = null"
          >
            返回修改输入
          </button>
          <button
            type="button"
            :disabled="totalSelectedCount === 0"
            class="h-9 px-3.5 rounded-lg border border-[#EAECF0] bg-white hover:bg-[#F5F6F8] disabled:opacity-45 text-xs font-semibold text-[#111827] cursor-pointer"
            @click="apply('merge')"
          >
            合并补充 ({{ totalSelectedCount }})
          </button>
          <button
            type="button"
            :disabled="totalSelectedCount === 0"
            class="h-9 px-4 rounded-lg bg-[#111827] hover:bg-[#1f2937] disabled:opacity-45 text-white text-xs font-semibold cursor-pointer"
            @click="apply('overwrite')"
          >
            覆盖写入 ({{ totalSelectedCount }})
          </button>
        </template>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { CheckCircle2, ImagePlus, Loader2, Sparkles, X } from 'lucide-vue-next'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import type { AiManualParseResponse } from '../../types'
import { apiAiParseManual } from '../../utils/api'

const props = defineProps<{
  show: boolean
  productId?: string
  modelCode: string
  productName: string
  templateType: 'water_v1' | 'mech_v1'
  regionProfile: 'cn' | 'global'
  currentCounts?: { steps: number; faults: number; spares: number }
  presetManualText?: string
  presetReviewsText?: string
}>()

const emit = defineEmits<{
  (e: 'update:show', v: boolean): void
  (
    e: 'apply',
    payload: {
      mode: 'overwrite' | 'merge'
      result: AiManualParseResponse
      selectedCategories: { steps: boolean; faults: boolean; spares: boolean }
    },
  ): void
}>()

const manualText = ref('')
const reviewsText = ref('')
const uploadedImages = ref<string[]>([])
const dragOver = ref(false)
const compressing = ref(false)
const parsing = ref(false)
const parseError = ref('')
const previewResult = ref<AiManualParseResponse | null>(null)

const selectedStepIdxs = ref<number[]>([])
const selectedFaultIdxs = ref<number[]>([])
const selectedSpareIdxs = ref<number[]>([])

watch(
  () => props.productId,
  () => {
    manualText.value = ''
    reviewsText.value = ''
    uploadedImages.value = []
    parseError.value = ''
    previewResult.value = null
    selectedStepIdxs.value = []
    selectedFaultIdxs.value = []
    selectedSpareIdxs.value = []
  },
)

const canSubmit = computed(
  () => Boolean(manualText.value.trim() || reviewsText.value.trim() || uploadedImages.value.length),
)

const previewSteps = computed<any[]>(() => previewResult.value?.content?.steps || [])
const previewFaults = computed<any[]>(() => previewResult.value?.content?.fault_cards || [])
const previewSpares = computed<any[]>(() => previewResult.value?.spares || [])
const totalSelectedCount = computed(
  () => selectedStepIdxs.value.length + selectedFaultIdxs.value.length + selectedSpareIdxs.value.length,
)

const statsView = computed(() => {
  const res = previewResult.value
  return {
    images: res?.stats?.images_processed ?? uploadedImages.value.length,
  }
})

watch(
  () => props.show,
  (val) => {
    if (val) {
      parseError.value = ''
      if (props.presetManualText) manualText.value = props.presetManualText
      if (props.presetReviewsText) reviewsText.value = props.presetReviewsText
      previewResult.value = null
      selectedStepIdxs.value = []
      selectedFaultIdxs.value = []
      selectedSpareIdxs.value = []
    }
  },
)

watch(previewResult, (val) => {
  if (!val) return
  selectedStepIdxs.value = (val.content?.steps || []).map((_: any, i: number) => i)
  selectedFaultIdxs.value = (val.content?.fault_cards || []).map((_: any, i: number) => i)
  selectedSpareIdxs.value = (val.spares || []).map((_: any, i: number) => i)
})

function toggleAllSteps() {
  if (selectedStepIdxs.value.length === previewSteps.value.length) {
    selectedStepIdxs.value = []
  } else {
    selectedStepIdxs.value = previewSteps.value.map((_, i) => i)
  }
}

function toggleAllFaults() {
  if (selectedFaultIdxs.value.length === previewFaults.value.length) {
    selectedFaultIdxs.value = []
  } else {
    selectedFaultIdxs.value = previewFaults.value.map((_, i) => i)
  }
}

function toggleAllSpares() {
  if (selectedSpareIdxs.value.length === previewSpares.value.length) {
    selectedSpareIdxs.value = []
  } else {
    selectedSpareIdxs.value = previewSpares.value.map((_, i) => i)
  }
}

function close() {
  emit('update:show', false)
}

function safetyLabel(preset: string): string {
  const map: Record<string, string> = {
    water: '净水 / 涉水断电关阀警示',
    mech: '机电 / 强电安全警示',
    general: '通用设备安全警示',
    custom: '自定义警示文案',
  }
  return map[preset] || preset
}

function compressImageToDataUrl(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader()
    reader.onerror = () => reject(new Error('读取图片失败'))
    reader.onload = () => {
      const img = new Image()
      img.onerror = () => reject(new Error('图片格式不支持'))
      img.onload = () => {
        const maxSide = 1280
        const scale = Math.min(1, maxSide / Math.max(img.width, img.height))
        const w = Math.max(1, Math.round(img.width * scale))
        const h = Math.max(1, Math.round(img.height * scale))
        const canvas = document.createElement('canvas')
        canvas.width = w
        canvas.height = h
        const ctx = canvas.getContext('2d')
        if (!ctx) {
          resolve(String(reader.result || ''))
          return
        }
        ctx.drawImage(img, 0, 0, w, h)
        resolve(canvas.toDataURL('image/jpeg', 0.82))
      }
      img.src = String(reader.result || '')
    }
    reader.readAsDataURL(file)
  })
}

async function ingestFiles(files: FileList | null) {
  if (!files || !files.length) return
  compressing.value = true
  parseError.value = ''
  try {
    const remaining = Math.max(0, 6 - uploadedImages.value.length)
    const slice = Array.from(files).filter((f) => f.type.startsWith('image/')).slice(0, remaining)
    for (const f of slice) {
      const dataUrl = await compressImageToDataUrl(f)
      if (dataUrl) uploadedImages.value.push(dataUrl)
    }
  } catch (err: unknown) {
    parseError.value = err instanceof Error ? err.message : '图片处理失败'
  } finally {
    compressing.value = false
  }
}

async function onPickImages(e: Event) {
  const input = e.target as HTMLInputElement
  await ingestFiles(input.files)
  input.value = ''
}

async function onDropImages(e: DragEvent) {
  dragOver.value = false
  await ingestFiles(e.dataTransfer?.files || null)
}

function fillSample() {
  if (props.templateType === 'mech_v1') {
    manualText.value = [
      '1. 核对主机、油泵、排气管与耐高温紧固卡箍配件，拆除运输堵头。',
      '2. 将进油管垂直插紧油泵并拧紧不锈钢卡箍，排气管务必引出车外远离可燃物。',
      '3. 初次开机使用连续按排油键建立油路，观察3分钟无白烟即正常点火。',
      '4. 关机散热时严禁直接拔电，等待风扇自动停转3分钟后再断电；定期清理进气滤网并长按复位键3秒。',
    ].join('\n')
    reviewsText.value = [
      '新机点不着火报错 E08 冒白烟',
      '油管接头处渗油，卡箍松了',
      '关机后风扇还在转以为坏了直接断电导致报 E04',
    ].join('\n')
  } else {
    manualText.value = [
      '1. 关闭冷水角阀并放空余水，三通球阀外丝顺时针缠12圈生料带拧紧。',
      '2. 白色3分PE进水管垂直用力插到底18mm，随后必须卡入蓝色C型防漏卡扣。',
      '3. 打开三通开关与水龙头，首次通水持续冲洗3分钟排净内部空气与碳粉水。',
      '4. 半年更换1号PPC复合滤芯后，通电状态下长按面板复位键3秒清零红灯提示。',
    ].join('\n')
    reviewsText.value = [
      '通水后机器嗡嗡响不出水，面板亮红灯 AIR-01',
      '白色水管接口漏水，原来没插到底也没装蓝色卡扣',
      '换完新滤芯面板红灯一直闪不知道怎么消',
    ].join('\n')
  }
}

async function runParse() {
  parseError.value = ''
  parsing.value = true
  try {
    previewResult.value = await apiAiParseManual({
      product_id: props.productId || undefined,
      model_code: props.modelCode,
      product_name: props.productName,
      template_type: props.templateType,
      region_profile: props.regionProfile,
      manual_text: manualText.value,
      bad_reviews_text: reviewsText.value,
      images: uploadedImages.value,
    })
  } catch (err: unknown) {
    parseError.value = err instanceof Error ? err.message : 'AI 解析失败，请检查内容后重试'
  } finally {
    parsing.value = false
  }
}

function apply(mode: 'overwrite' | 'merge') {
  if (!previewResult.value || totalSelectedCount.value === 0) return
  const raw = previewResult.value
  const stepSet = new Set(selectedStepIdxs.value)
  const faultSet = new Set(selectedFaultIdxs.value)
  const spareSet = new Set(selectedSpareIdxs.value)

  const filtered: AiManualParseResponse = {
    ...raw,
    content: {
      ...(raw.content || {}),
      steps: (raw.content?.steps || []).filter((_: any, i: number) => stepSet.has(i)),
      fault_cards: (raw.content?.fault_cards || []).filter((_: any, i: number) => faultSet.has(i)),
    },
    spares: (raw.spares || []).filter((_: any, i: number) => spareSet.has(i)),
  }
  emit('apply', {
    mode,
    result: filtered,
    selectedCategories: {
      steps: selectedStepIdxs.value.length > 0,
      faults: selectedFaultIdxs.value.length > 0,
      spares: selectedSpareIdxs.value.length > 0,
    },
  })
  close()
}

function onKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && props.show) {
    close()
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>
