<template>
  <!-- Modal 1: Authorize & Publish Release -->
  <div
    v-if="showAuthorizeModal && activeGuide"
    class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
    @click.self="$emit('update:showAuthorizeModal', false)"
  >
    <div class="w-full max-w-md bg-white rounded-xl border border-[#EAECF0] p-5 space-y-4">
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-bold text-[#111827] m-0">确认发布上线（{{ activeGuide.batch_code }}）</h3>
        <button type="button" class="text-[#6B7280] hover:text-[#111827] cursor-pointer" @click="$emit('update:showAuthorizeModal', false)">
          <X class="w-4 h-4" />
        </button>
      </div>

      <p class="text-xs text-[#6B7280] leading-relaxed m-0">
        签发授权后，当前批次的最新步骤、图纸与故障卡草稿将立即对真实扫码买家生效，并记录官方发布责任人。
      </p>

      <!-- Release Content Summary + Stop-Loss Audit Box -->
      <div v-if="publishSummary" class="rounded-lg border border-[#EAECF0] bg-[#FAFBFD] p-3 space-y-2.5">
        <div class="grid grid-cols-3 gap-2 text-center">
          <div class="rounded-md bg-white border border-[#EAECF0] py-1.5">
            <div class="text-[10px] text-[#6B7280]">步骤总数</div>
            <div class="text-sm font-bold font-mono text-[#111827] tabular-nums">{{ publishSummary.stepsCount }}</div>
          </div>
          <div class="rounded-md bg-white border border-[#EAECF0] py-1.5">
            <div class="text-[10px] text-[#6B7280]">故障排查卡</div>
            <div class="text-sm font-bold font-mono text-[#111827] tabular-nums">{{ publishSummary.faultsCount }}</div>
          </div>
          <div class="rounded-md bg-white border border-[#EAECF0] py-1.5">
            <div class="text-[10px] text-[#6B7280]">配件与耗材</div>
            <div class="text-sm font-bold font-mono text-[#111827] tabular-nums">{{ publishSummary.sparesCount }}</div>
          </div>
        </div>

        <div
          class="rounded-md px-2.5 py-2 text-[11px] flex items-start gap-2"
          :class="
            publishSummary.passedAuditCount >= publishSummary.totalAuditCount
              ? 'bg-[#ECFDF5] border border-[#A7F3D0] text-[#065F46]'
              : 'bg-[#FFFBEB] border border-[#FDE68A] text-[#92400E]'
          "
        >
          <CheckCircle2
            v-if="publishSummary.passedAuditCount >= publishSummary.totalAuditCount"
            class="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#059669]"
          />
          <AlertTriangle v-else class="w-3.5 h-3.5 shrink-0 mt-0.5 text-[#D97706]" />
          <div class="min-w-0 leading-4">
            <div class="font-semibold">
              AI 止损体检：{{ publishSummary.passedAuditCount }}/{{ publishSummary.totalAuditCount }} 已达标
            </div>
            <div v-if="publishSummary.failedAuditLabels.length" class="mt-0.5 opacity-90">
              待优化项：{{ publishSummary.failedAuditLabels.join('、') }}
            </div>
          </div>
        </div>
      </div>

      <div>
        <label class="block text-xs font-medium text-[#374151] mb-1">发布授权人姓名</label>
        <input
          ref="authorizerInputRef"
          v-model="authorizerNameModel"
          type="text"
          placeholder="例如：张总"
          class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
        />
      </div>

      <label class="flex items-start gap-2.5 p-3 rounded-lg bg-[#F5F6F8] border border-[#EAECF0] text-xs text-[#111827] leading-relaxed cursor-pointer">
        <input v-model="authorizeAgreedModel" type="checkbox" class="mt-0.5 w-4 h-4 accent-[#111827] shrink-0" />
        <span>我方已核对全部图文步骤与安全警告准确无误，授权对外发布并承担官方内容准确性责任。</span>
      </label>

      <div class="flex items-center justify-end gap-2 pt-1">
        <button
          type="button"
          class="h-9 px-3.5 rounded-lg border border-[#EAECF0] text-xs font-medium text-[#6B7280] hover:text-[#111827] cursor-pointer"
          @click="$emit('update:showAuthorizeModal', false)"
        >
          取消
        </button>
        <button
          type="button"
          :disabled="authorizing || !authorizeAgreedModel || !authorizerNameModel.trim()"
          class="h-9 px-4 rounded-lg bg-[#111827] hover:bg-[#1f2937] disabled:opacity-50 text-white text-xs font-semibold cursor-pointer"
          @click="$emit('authorize')"
        >
          {{ authorizing ? '发布中...' : '确认签发上线' }}
        </button>
      </div>
    </div>
  </div>

  <!-- Modal 2: New Product SKU (Auto short_code + Live Regex Validation) -->
  <div
    v-if="showNewSkuModal"
    class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
    @click.self="$emit('update:showNewSkuModal', false)"
  >
    <div class="w-full max-w-md bg-white rounded-xl border border-[#EAECF0] p-5 space-y-4">
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-bold text-[#111827] m-0">新建产品机型 SKU</h3>
        <button type="button" class="text-[#6B7280] hover:text-[#111827] cursor-pointer" @click="$emit('update:showNewSkuModal', false)">
          <X class="w-4 h-4" />
        </button>
      </div>
      <div class="space-y-3">
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1">机型编码</label>
            <input
              ref="skuCodeInputRef"
              v-model="newProd.model_code"
              type="text"
              placeholder="如：KF-300"
              class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1">二维码短码（自动推导）</label>
            <input
              v-model="newProd.short_code"
              type="text"
              placeholder="如：kf300"
              class="w-full h-9 px-3 rounded-lg border font-mono text-[13px] text-[#111827] focus:outline-none transition"
              :class="shortCodeError ? 'border-[#DC2626] focus:border-[#DC2626]' : 'border-[#EAECF0] focus:border-[#2563EB]'"
              @input="shortCodeTouched = true"
            />
          </div>
        </div>

        <div v-if="newProd.short_code" class="text-[11px] leading-4">
          <span v-if="shortCodeValid" class="text-[#059669] font-mono">
            ✓ 302 印刷短链路径：/g/{{ newProd.short_code }}
          </span>
          <span v-else class="text-[#DC2626]">
            {{ shortCodeError }}
          </span>
        </div>
        <div v-else-if="newProd.model_code.trim()" class="text-[11px] leading-4 text-[#D97706]">
          未能自动生成有效短码，请手动输入 2–32 位小写字母、数字、下划线或短横线作为二维码短码
        </div>

        <div>
          <label class="block text-xs font-medium text-[#374151] mb-1">产品名称</label>
          <input
            v-model="newProd.name_zh"
            type="text"
            placeholder="如：半自动商用咖啡机"
            class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
          />
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1">品类模板</label>
            <select
              v-model="newProd.template_type"
              class="w-full h-9 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
            >
              <option value="water_v1">水饮 / 净水 / 咖啡机</option>
              <option value="mech_v1">机电 / 柴暖 / 电动设备</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1">结算币种</label>
            <select
              v-model="newProd.currency"
              class="w-full h-9 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
            >
              <option value="CNY">CNY (¥)</option>
              <option value="USD">USD ($)</option>
            </select>
          </div>
        </div>
        <div class="grid grid-cols-2 gap-3">
          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1">单台止损基准</label>
            <input
              v-model.number="newProd.unit_return_loss"
              type="number"
              min="10"
              class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] text-[13px] text-[#111827] tabular-nums focus:outline-none focus:border-[#2563EB]"
            />
          </div>
          <div>
            <label class="block text-xs font-medium text-[#374151] mb-1">渠道合规模式</label>
            <select
              v-model="newProd.compliance"
              class="w-full h-9 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
            >
              <option value="STANDARD_DIRECT">国内直连模式</option>
              <option value="AMAZON_PURE_SUPPORT">亚马逊纯净模式</option>
            </select>
          </div>
        </div>
      </div>
      <div class="flex items-center justify-end gap-2 pt-1">
        <button
          type="button"
          class="h-9 px-3.5 rounded-lg border border-[#EAECF0] text-xs font-medium text-[#6B7280] hover:text-[#111827] cursor-pointer"
          @click="$emit('update:showNewSkuModal', false)"
        >
          取消
        </button>
        <button
          type="button"
          :disabled="creatingProd || !canSubmitNewProd"
          class="h-9 px-4 rounded-lg bg-[#111827] hover:bg-[#1f2937] disabled:opacity-50 text-white text-xs font-semibold cursor-pointer"
          @click="$emit('create-product')"
        >
          {{ creatingProd ? '创建中...' : '立即创建样板' }}
        </button>
      </div>
    </div>
  </div>

  <!-- Modal 3: New Hardware Batch -->
  <div
    v-if="showNewBatchModal"
    class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
    @click.self="$emit('update:showNewBatchModal', false)"
  >
    <div class="w-full max-w-md bg-white rounded-xl border border-[#EAECF0] p-5 space-y-4">
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-bold text-[#111827] m-0">新增硬件批次</h3>
        <button type="button" class="text-[#6B7280] hover:text-[#111827] cursor-pointer" @click="$emit('update:showNewBatchModal', false)">
          <X class="w-4 h-4" />
        </button>
      </div>
      <div class="space-y-3">
        <div>
          <label class="block text-xs font-medium text-[#374151] mb-1">批次代码</label>
          <input
            ref="batchCodeInputRef"
            v-model="newBatch.code"
            type="text"
            placeholder="如：2026-V2"
            class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] font-mono text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
          />
        </div>
        <div>
          <label class="block text-xs font-medium text-[#374151] mb-1">买家外观识别描述</label>
          <input
            v-model="newBatch.labelZh"
            type="text"
            placeholder="如：2026 改款 · 金属快接版本"
            class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
          />
        </div>
      </div>
      <div class="flex items-center justify-end gap-2 pt-1">
        <button
          type="button"
          class="h-9 px-3.5 rounded-lg border border-[#EAECF0] text-xs font-medium text-[#6B7280] hover:text-[#111827] cursor-pointer"
          @click="$emit('update:showNewBatchModal', false)"
        >
          取消
        </button>
        <button
          type="button"
          :disabled="creatingBatch || !newBatch.code.trim() || !newBatch.labelZh.trim()"
          class="h-9 px-4 rounded-lg bg-[#111827] hover:bg-[#1f2937] disabled:opacity-50 text-white text-xs font-semibold cursor-pointer"
          @click="$emit('create-batch')"
        >
          {{ creatingBatch ? '创建中...' : '复制结构并新建' }}
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { AlertTriangle, CheckCircle2, X } from 'lucide-vue-next'
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import type { ChannelComplianceProfile, WorkspaceGuide } from '../../types'
import type { PublishSummary } from './types'

const SHORT_CODE_REGEX = /^[a-z0-9][a-z0-9_-]{1,23}$/

const authorizerNameModel = defineModel<string>('authorizerName', { required: true })
const authorizeAgreedModel = defineModel<boolean>('authorizeAgreed', { required: true })

const props = defineProps<{
  activeGuide: WorkspaceGuide | null
  showAuthorizeModal: boolean
  authorizing: boolean
  publishSummary?: PublishSummary
  showNewSkuModal: boolean
  creatingProd: boolean
  newProd: {
    model_code: string
    short_code: string
    name_zh: string
    template_type: 'water_v1' | 'mech_v1'
    currency: 'CNY' | 'USD'
    unit_return_loss: number
    compliance: ChannelComplianceProfile
  }
  showNewBatchModal: boolean
  creatingBatch: boolean
  newBatch: {
    code: string
    labelZh: string
  }
}>()

const emit = defineEmits<{
  (e: 'update:showAuthorizeModal', v: boolean): void
  (e: 'update:showNewSkuModal', v: boolean): void
  (e: 'update:showNewBatchModal', v: boolean): void
  (e: 'authorize'): void
  (e: 'create-product'): void
  (e: 'create-batch'): void
}>()

const authorizerInputRef = ref<HTMLInputElement | null>(null)
const skuCodeInputRef = ref<HTMLInputElement | null>(null)
const batchCodeInputRef = ref<HTMLInputElement | null>(null)
const shortCodeTouched = ref(false)

const shortCodeValid = computed(() => SHORT_CODE_REGEX.test((props.newProd.short_code || '').trim()))
const shortCodeError = computed(() => {
  const val = (props.newProd.short_code || '').trim()
  if (!val) return ''
  if (!SHORT_CODE_REGEX.test(val)) {
    return '短码须为 2–24 位小写字母、数字、- 或 _，且以字母/数字开头'
  }
  return ''
})

const canSubmitNewProd = computed(
  () =>
    Boolean(props.newProd.model_code.trim()) &&
    Boolean(props.newProd.name_zh.trim()) &&
    shortCodeValid.value,
)

watch(
  () => props.newProd.model_code,
  (val) => {
    if (shortCodeTouched.value) return
    const derived = (val || '')
      .toLowerCase()
      .replace(/[^a-z0-9]/g, '')
      .slice(0, 20)
    props.newProd.short_code = derived
  },
)

watch(
  () => props.showAuthorizeModal,
  (val) => {
    if (val) {
      void nextTick(() => authorizerInputRef.value?.focus())
    }
  },
)

watch(
  () => props.showNewSkuModal,
  (val) => {
    if (val) {
      shortCodeTouched.value = false
      void nextTick(() => skuCodeInputRef.value?.focus())
    }
  },
)

watch(
  () => props.showNewBatchModal,
  (val) => {
    if (val) {
      void nextTick(() => batchCodeInputRef.value?.focus())
    }
  },
)

function onKeydown(e: KeyboardEvent) {
  if (e.key !== 'Escape') return
  if (props.showAuthorizeModal) {
    emit('update:showAuthorizeModal', false)
  } else if (props.showNewSkuModal) {
    emit('update:showNewSkuModal', false)
  } else if (props.showNewBatchModal) {
    emit('update:showNewBatchModal', false)
  }
}

onMounted(() => window.addEventListener('keydown', onKeydown))
onUnmounted(() => window.removeEventListener('keydown', onKeydown))
</script>
