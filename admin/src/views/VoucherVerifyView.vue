<template>
  <div class="space-y-5 max-w-6xl">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-zinc-900 tracking-tight">PC 客服 4 位核销口令工作台</h1>
        <p class="text-xs text-zinc-500 mt-0.5">
          常驻千牛 / 拼多多 / Amazon 客服旁标签页 · 输入 4 位短码即刻调出实拍图，点选结案并一键复制安抚话术
        </p>
      </div>
      <n-button secondary size="small" :disabled="!vouchers.length" @click="exportCsv">
        导出对账单 CSV
      </n-button>
    </div>

    <!-- Search & Filter Bar -->
    <div class="bg-white rounded-2xl border border-stone-200 p-4 space-y-3">
      <div class="flex flex-wrap items-center gap-3">
        <div class="flex-1 min-w-[240px]">
          <n-input
            v-model:value="queryCode"
            size="large"
            autofocus
            clearable
            placeholder="输入买家发来的 4 位口令（如 A309）或订单备注..."
            @keyup.enter="loadList"
          />
        </div>
        <div class="w-44">
          <n-select v-model:value="outcomeFilter" :options="outcomeOptions" size="large" @update:value="loadList" />
        </div>
        <div class="w-40">
          <n-input v-model:value="staffName" size="large" placeholder="客服姓名/工号" />
        </div>
        <n-button type="primary" size="large" @click="loadList">查询凭证</n-button>
      </div>

      <!-- 1-Tap Quick Filter Pills -->
      <div class="flex flex-wrap items-center gap-2 text-xs">
        <span class="text-zinc-400">快捷筛选：</span>
        <button
          v-for="pill in quickPills"
          :key="pill.value"
          type="button"
          class="px-2.5 py-1 rounded-lg border font-medium transition"
          :class="
            outcomeFilter === pill.value
              ? 'bg-zinc-900 text-white border-zinc-900'
              : 'bg-stone-50 text-zinc-600 border-stone-200 hover:border-zinc-400'
          "
          @click="selectQuickFilter(pill.value)"
        >
          {{ pill.label }}
        </button>
      </div>
    </div>

    <!-- Last Confirmed CS Script Copy Callout -->
    <div
      v-if="lastScript"
      class="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
    >
      <div class="space-y-1 flex-1 min-w-0">
        <div class="text-xs font-bold text-emerald-900">
          已完成核销入账！直接复制下方安抚话术 Ctrl+V 发回聊天窗口：
        </div>
        <div class="text-xs text-zinc-800 bg-white px-3 py-2 rounded-lg border border-emerald-200/80 select-all">
          {{ lastScript }}
        </div>
      </div>
      <n-button type="primary" size="small" @click="copyScript(lastScript)">
        一键复制回复话术
      </n-button>
    </div>

    <!-- Vouchers Feed -->
    <div v-if="loading" class="p-8 text-center text-xs text-zinc-400">加载核销队列中...</div>
    <div v-else-if="!vouchers.length" class="bg-white rounded-2xl border border-stone-200 p-10 text-center text-xs text-zinc-400">
      当前条件无匹配口令凭证。可在 C 端样板站（http://localhost:5173/s/ro600 或 h1heat）上传拍照并签发一张凭证后实时在此查验。
    </div>

    <div v-else class="grid grid-cols-1 gap-4">
      <div
        v-for="v in vouchers"
        :key="v.id"
        class="bg-white rounded-2xl border border-stone-200 p-5 flex flex-col lg:flex-row gap-5"
      >
        <!-- Evidence Image (Click to Zoom Lightbox) -->
        <img
          :src="v.proof_image_url"
          alt="Evidence"
          title="点击放大核查买家实拍原图"
          class="w-full lg:w-52 h-40 object-cover rounded-xl border border-stone-200 bg-stone-100 shrink-0 cursor-zoom-in hover:opacity-90 transition"
          @click="zoomImg = v.proof_image_url"
        />

        <!-- Details + Risk Flag -->
        <div class="flex-1 min-w-0 space-y-2.5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex items-center gap-2.5">
              <span class="px-3 py-1 rounded-lg bg-zinc-900 text-white font-mono text-base font-black tracking-widest">
                {{ v.voucher_no }}
              </span>
              <span class="text-sm font-bold text-zinc-900">{{ v.product_name }}</span>
              <span class="text-xs font-mono text-zinc-500">{{ v.model_code }}</span>
            </div>
            <n-tag :type="outcomeTagType(v.outcome)" size="small">{{ outcomeLabel(v.outcome) }}</n-tag>
          </div>

          <div class="flex flex-wrap gap-x-6 gap-y-1 text-xs text-zinc-600">
            <span>拟补寄小件：<strong class="font-mono text-zinc-900">{{ v.matched_spare_sku || '未指定' }}</strong></span>
            <span>避损估算：<strong class="font-mono text-emerald-700">{{ v.currency }} {{ v.net_saved_amount }}</strong></span>
            <span>开单时间：<span class="font-mono">{{ v.created_at }}</span></span>
          </div>

          <div
            v-if="v.dup_claim_count > 0"
            class="px-3 py-2 rounded-lg bg-amber-50 border border-amber-200 text-xs font-semibold text-amber-900"
          >
            黄色风控提示：同一设备近 30 天已申领 {{ v.dup_claim_count }} 次（请核对原电商订单号，防恶意薅件）。
          </div>

          <div class="flex flex-wrap items-center gap-2 pt-1">
            <div class="w-48">
              <n-input
                v-model:value="memoMap[v.id]"
                size="small"
                placeholder="填写订单尾号/备注 (如 TB-9921)"
              />
            </div>

            <n-button
              type="success"
              size="small"
              :loading="confirmingId === v.id"
              @click="confirm(v, 'INTERCEPTED_RETURN')"
            >
              确认已寄小件防退
            </n-button>
            <n-button
              type="info"
              size="small"
              secondary
              :loading="confirmingId === v.id"
              @click="confirm(v, 'SELF_FIXED_NO_PART')"
            >
              顾客自修好未寄件
            </n-button>
            <n-button
              type="warning"
              size="small"
              tertiary
              :loading="confirmingId === v.id"
              @click="confirm(v, 'STILL_RETURNED')"
            >
              仍整机退回 (记 ¥0)
            </n-button>
          </div>
        </div>
      </div>
    </div>

    <n-modal v-model:show="showZoomModal" preset="card" title="买家实拍凭证原图" style="width: 680px">
      <img v-if="zoomImg" :src="zoomImg" alt="Zoomed proof" class="w-full max-h-[75vh] object-contain rounded-xl bg-zinc-950" />
    </n-modal>
  </div>
</template>

<script setup lang="ts">
import { NButton, NInput, NModal, NSelect, NTag, useMessage } from 'naive-ui'
import { computed, onMounted, reactive, ref } from 'vue'
import type { VoucherDetailDTO, VoucherOutcome } from '../types'
import { apiConfirmVoucher, apiLookupVouchers } from '../utils/api'

const message = useMessage()
const loading = ref(false)
const queryCode = ref('')
const outcomeFilter = ref('ALL')
const staffName = ref('客服小王')
const vouchers = ref<VoucherDetailDTO[]>([])
const memoMap = reactive<Record<string, string>>({})
const confirmingId = ref('')
const lastScript = ref('')
const zoomImg = ref('')
const showZoomModal = computed({
  get: () => Boolean(zoomImg.value),
  set: (v: boolean) => {
    if (!v) zoomImg.value = ''
  },
})

const outcomeOptions = [
  { label: '全部状态', value: 'ALL' },
  { label: '待核销 (UNVERIFIED)', value: 'UNVERIFIED' },
  { label: '已发小件防退 (INTERCEPTED)', value: 'INTERCEPTED_RETURN' },
  { label: '已自修好 (SELF_FIXED)', value: 'SELF_FIXED_NO_PART' },
  { label: '仍退整机 (STILL_RETURNED)', value: 'STILL_RETURNED' },
]

const quickPills = [
  { label: '全部队列', value: 'ALL' },
  { label: '仅看未核销待审', value: 'UNVERIFIED' },
  { label: '已发小件防退', value: 'INTERCEPTED_RETURN' },
  { label: '纯教学自修好', value: 'SELF_FIXED_NO_PART' },
]

function selectQuickFilter(val: string) {
  outcomeFilter.value = val
  loadList()
}

function outcomeTagType(o: VoucherOutcome) {
  if (o === 'INTERCEPTED_RETURN' || o === 'SELF_FIXED_NO_PART') return 'success'
  if (o === 'STILL_RETURNED') return 'error'
  return 'warning'
}

function outcomeLabel(o: VoucherOutcome) {
  const m: Record<VoucherOutcome, string> = {
    UNVERIFIED: '待客服审核',
    INTERCEPTED_RETURN: '已寄小件 · 成功拦截',
    SELF_FIXED_NO_PART: '纯教学自修好',
    STILL_RETURNED: '仍旧退货 (不计止损)',
  }
  return m[o] || o
}

async function loadList() {
  loading.value = true
  try {
    const list = await apiLookupVouchers(queryCode.value, outcomeFilter.value)
    vouchers.value = list
    for (const v of list) {
      if (memoMap[v.id] === undefined) memoMap[v.id] = v.merchant_order_memo || ''
    }
  } catch (e: unknown) {
    message.error(e instanceof Error ? e.message : '查询失败')
  } finally {
    loading.value = false
  }
}

function copyScript(text: string) {
  if (navigator.clipboard?.writeText) {
    navigator.clipboard.writeText(text).then(() => message.success('安抚话术已复制！'))
  } else {
    const ta = document.createElement('textarea')
    ta.value = text
    document.body.appendChild(ta)
    ta.select()
    document.execCommand('copy')
    ta.remove()
    message.success('安抚话术已复制！')
  }
}

async function confirm(v: VoucherDetailDTO, outcome: VoucherOutcome) {
  confirmingId.value = v.id
  try {
    const res = await apiConfirmVoucher(v.id, {
      outcome,
      confirmed_by: staffName.value || '值班客服',
      merchant_order_memo: memoMap[v.id] || '',
    })
    lastScript.value = v.currency === 'USD' ? res.reply_script_en : res.reply_script_zh
    message.success(`口令 ${v.voucher_no} 核销成功！净止损记账已更新`)
    await loadList()
  } catch (e: unknown) {
    message.error(e instanceof Error ? e.message : '核销失败')
  } finally {
    confirmingId.value = ''
  }
}

function exportCsv() {
  const cols = ['voucher_no', 'model_code', 'matched_spare_sku', 'outcome', 'currency', 'net_saved_amount', 'confirmed_by', 'merchant_order_memo', 'created_at']
  const lines = [cols.join(',')]
  for (const v of vouchers.value) {
    const row = [
      v.voucher_no,
      v.model_code,
      v.matched_spare_sku || '',
      v.outcome,
      v.currency,
      String(v.net_saved_amount),
      v.confirmed_by || '',
      v.merchant_order_memo || '',
      v.created_at,
    ].map((cell) => `"${String(cell).replace(/"/g, '""')}"`)
    lines.push(row.join(','))
  }
  const blob = new Blob(['\uFEFF' + lines.join('\n')], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `akkk-vouchers-${Date.now()}.csv`
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

onMounted(loadList)
</script>
