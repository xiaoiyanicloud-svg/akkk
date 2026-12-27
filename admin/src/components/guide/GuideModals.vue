<template>
  <!-- Modal 1: Authorize & Publish Release -->
  <div
    v-if="showAuthorizeModal && activeGuide"
    class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
    @click.self="$emit('update:showAuthorizeModal', false)"
  >
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="guide-publish-heading"
      class="w-full max-w-md max-h-[calc(100dvh-2rem)] overflow-y-auto bg-white rounded-xl border border-[#EAECF0] p-5 space-y-4"
    >
      <div class="flex items-center justify-between gap-2">
        <h3 id="guide-publish-heading" class="text-sm font-bold text-[#111827] m-0">
          {{ reviewingRelease ? '发布前检查' : '厂家授权' }} · {{ activeGuide.batch_code }}
        </h3>
        <button type="button" aria-label="关闭发布窗口" class="text-[#6B7280] hover:text-[#111827] cursor-pointer" @click="$emit('update:showAuthorizeModal', false)">
          <X class="w-4 h-4" />
        </button>
      </div>

      <template v-if="reviewingRelease">
        <div v-if="publishSummary" class="space-y-3">
          <p class="text-xs text-[#6B7280] m-0">
            {{ publishSummary.stepsCount }} 个步骤 · {{ publishSummary.faultsCount }} 张故障卡 · {{ publishSummary.sparesCount }} 件配件
          </p>
          <div class="rounded-lg border border-[#EAECF0] divide-y divide-[#EAECF0]">
            <p v-if="!publishSummary.failedChecks.length" class="px-3 py-2.5 text-xs text-[#111827] m-0">
              {{ publishSummary.totalAuditCount }} 项配置检查均已通过。
            </p>
            <template v-else>
              <p class="px-3 py-2.5 text-xs text-[#6B7280] m-0">建议补全 · {{ publishSummary.passedAuditCount }}/{{ publishSummary.totalAuditCount }} 项已达标</p>
              <button
                v-for="check in publishSummary.failedChecks"
                :key="check.action"
                type="button"
                class="w-full flex items-center justify-between gap-2 px-3 py-2.5 text-left text-xs hover:bg-[#F5F6F8] cursor-pointer"
                :class="check.level === 'warning' ? 'bg-[#FFFBEB] text-[#92400E]' : 'text-[#111827]'"
                @click="$emit('review-check', check.action)"
              >
                <span>{{ check.label }}</span>
                <span class="shrink-0 font-medium" :class="check.level === 'warning' ? 'text-[#B45309]' : 'text-[#2563EB]'">去处理</span>
              </button>
            </template>
          </div>
        </div>
        <div class="flex justify-end">
          <button
            type="button"
            class="h-9 px-4 rounded-lg bg-[#111827] text-white text-xs font-semibold cursor-pointer"
            @click="reviewingRelease = false"
          >
            继续授权
          </button>
        </div>
      </template>

      <template v-else>
        <p class="text-xs text-[#6B7280] leading-relaxed m-0">授权发布后，此批次的最新内容将对真实扫码买家生效。</p>
        <div>
          <label for="guide-authorizer" class="block text-xs font-medium text-[#374151] mb-1">发布授权人姓名</label>
          <input
            id="guide-authorizer"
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
            :disabled="authorizing"
            class="h-9 px-3.5 rounded-lg border border-[#EAECF0] text-xs font-medium text-[#6B7280] cursor-pointer"
            @click="reviewingRelease = true"
          >
            返回检查
          </button>
          <button
            type="button"
            :disabled="authorizing || !authorizeAgreedModel || !authorizerNameModel.trim()"
            class="h-9 px-4 rounded-lg bg-[#111827] hover:bg-[#1f2937] disabled:opacity-50 text-white text-xs font-semibold cursor-pointer"
            @click="$emit('authorize')"
          >
            {{ authorizing ? '发布中...' : '确认发布' }}
          </button>
        </div>
      </template>
    </div>
  </div>

  <!-- Modal 2: New Product SKU (Auto short_code + Live Regex Validation) -->
  <div
    v-if="showNewSkuModal"
    class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
    @click.self="$emit('update:showNewSkuModal', false)"
  >
    <div role="dialog" aria-label="新建机型" class="w-full max-w-md max-h-[90dvh] overflow-y-auto ak-scroll bg-white rounded-xl border border-[#EAECF0] p-5 space-y-4">
      <div class="flex items-center justify-between">
        <h3 class="text-base font-semibold text-[#111827] m-0">新建机型</h3>
        <button type="button" aria-label="关闭新建机型" class="text-[#6B7280] hover:text-[#111827] cursor-pointer" @click="$emit('update:showNewSkuModal', false)">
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
            <label class="block text-xs font-medium text-[#374151] mb-1">二维码短码</label>
            <input
              v-model="newProd.short_code"
              type="text"
              placeholder="如：kf300"
              class="w-full h-9 px-3 rounded-lg border ak-num text-[13px] text-[#111827] focus:outline-none transition"
              :class="shortCodeError ? 'border-[#DC2626] focus:border-[#DC2626]' : 'border-[#EAECF0] focus:border-[#2563EB]'"
              @input="shortCodeTouched = true"
            />
          </div>
        </div>

        <div v-if="newProd.short_code" class="text-[11px] leading-4">
          <span v-if="shortCodeValid" class="text-[#6B7280] break-all">
            二维码将指向 /g/{{ newProd.short_code }}
          </span>
          <span v-else class="text-[#DC2626]">
            {{ shortCodeError }}
          </span>
        </div>
        <div v-else-if="newProd.model_code.trim()" class="text-[11px] leading-4 text-[#D97706]">
          请手动输入 2–24 位小写字母、数字、下划线或短横线作为二维码短码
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
        <div class="grid grid-cols-1 min-[440px]:grid-cols-2 gap-3">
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
            <label class="block text-xs font-medium text-[#374151] mb-1">销售渠道</label>
            <select
              v-model="newProd.compliance"
              class="w-full h-9 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
            >
              <option value="STANDARD_DIRECT">标准直连</option>
              <option value="AMAZON_PURE_SUPPORT">亚马逊纯售后</option>
            </select>
          </div>
        </div>
        <div v-if="products?.length">
          <label class="block text-xs font-medium text-[#374151] mb-1">内容来源（可选克隆）</label>
          <select
            v-model="newProd.clone_from_id"
            class="w-full h-9 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
          >
            <option value="">使用品类默认模板</option>
            <option v-for="p in products" :key="p.id" :value="p.id">
              克隆自 {{ p.model_code }} · {{ p.name_i18n.zh || p.name_i18n.en }}
            </option>
          </select>
        </div>
        <details class="border-y border-[#EAECF0] py-3">
          <summary class="text-xs text-[#374151] cursor-pointer">单台止损基准 · {{ newProd.unit_return_loss }} {{ newProd.currency }}</summary>
          <div class="grid grid-cols-2 gap-3 mt-3">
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
            <div>
              <label class="block text-xs font-medium text-[#374151] mb-1">单台止损基准</label>
              <input
                v-model.number="newProd.unit_return_loss"
                type="number"
                min="10"
                class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] text-[13px] text-[#111827] tabular-nums focus:outline-none focus:border-[#2563EB]"
              />
            </div>
          </div>
        </details>
        <p class="text-xs leading-5 text-[#6B7280]">
          {{ newProd.clone_from_id ? '将复制所选机型的步骤、故障排查与配件草稿，核对后再发布。' : '创建后为空白机型，无预设示例图文、配件或服务承诺。请上传资料并核对后再发布。' }}
        </p>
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
          {{ creatingProd ? '创建中...' : '创建并上传资料' }}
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
            class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] ak-num text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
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
import { X } from 'lucide-vue-next'
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import type { ChannelComplianceProfile, WorkspaceGuide, WorkspaceProduct } from '../../types'
import type { AuditActionType, PublishSummary } from './types'

const SHORT_CODE_REGEX = /^[a-z0-9][a-z0-9_-]{1,23}$/

const authorizerNameModel = defineModel<string>('authorizerName', { required: true })
const authorizeAgreedModel = defineModel<boolean>('authorizeAgreed', { required: true })

const props = defineProps<{
  activeGuide: WorkspaceGuide | null
  showAuthorizeModal: boolean
  authorizing: boolean
  publishSummary?: PublishSummary
  showNewSkuModal: boolean
  products?: WorkspaceProduct[]
  creatingProd: boolean
  newProd: {
    model_code: string
    short_code: string
    name_zh: string
    template_type: 'water_v1' | 'mech_v1'
    currency: 'CNY' | 'USD'
    unit_return_loss: number
    compliance: ChannelComplianceProfile
    clone_from_id: string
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
  (e: 'review-check', action: AuditActionType): void
  (e: 'create-product'): void
  (e: 'create-batch'): void
}>()

const reviewingRelease = ref(true)
watch(() => props.showAuthorizeModal, (open) => {
  if (open) reviewingRelease.value = true
})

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
  () => props.showAuthorizeModal && !reviewingRelease.value,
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
