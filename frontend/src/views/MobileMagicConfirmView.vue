<template>
  <div class="p-4 space-y-4">
    <div v-if="loading" class="p-6 bg-white rounded-2xl border border-stone-200 text-center text-xs text-zinc-500">
      正在调取凭证与现场实拍图...
    </div>

    <div v-else-if="errMsg" class="p-5 bg-red-50 border border-red-200 rounded-2xl text-xs text-red-800 font-medium">
      {{ errMsg }}
    </div>

    <div v-else-if="detail" class="space-y-4">
      <!-- Voucher Quick Summary -->
      <div class="bg-white rounded-2xl border border-stone-200 p-4 space-y-3">
        <div class="flex items-center justify-between">
          <div>
            <div class="text-[11px] font-mono text-zinc-400">{{ detail.model_code }}</div>
            <h2 class="text-base font-bold text-zinc-900">{{ detail.product_name }}</h2>
          </div>
          <span class="px-3 py-1 rounded-lg bg-zinc-900 text-white font-mono text-lg font-black tracking-widest tabular-nums">
            {{ detail.voucher_no }}
          </span>
        </div>

        <img
          :src="detail.proof_image_url"
          alt="Buyer photo"
          class="w-full h-48 object-cover rounded-xl border border-stone-200 bg-stone-100"
        />

        <div class="grid grid-cols-2 gap-2 text-xs">
          <div class="p-2.5 rounded-xl bg-stone-50 border border-stone-200/80">
            <div class="text-zinc-500">拟补寄小件</div>
            <div class="font-mono font-bold text-zinc-900 mt-0.5">{{ detail.matched_spare_sku || '待定' }}</div>
          </div>
          <div class="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200/80">
            <div class="text-emerald-700">预估净止损</div>
            <div class="font-mono font-bold text-emerald-800 mt-0.5 tabular-nums">
              {{ detail.currency }} {{ detail.net_saved_amount }}
            </div>
          </div>
        </div>

        <div
          v-if="detail.dup_claim_count > 0"
          class="p-2.5 rounded-xl bg-amber-50 border border-amber-200 text-xs font-semibold text-amber-900"
        >
          黄色风控提示：该设备 30 天内已有 {{ detail.dup_claim_count }} 次历史申领记录，建议核对原单号。
        </div>
      </div>

      <!-- 1-Tap Outcome Confirmation Form -->
      <div class="bg-white rounded-2xl border border-stone-200 p-4 space-y-3">
        <div class="grid grid-cols-2 gap-2">
          <input
            v-model="staffName"
            type="text"
            placeholder="核销人 (如: 客服小王)"
            class="px-3 py-2.5 rounded-xl border border-stone-300 text-xs focus:outline-none focus:border-zinc-900"
          />
          <input
            v-model="orderMemo"
            type="text"
            placeholder="订单尾号/备注 (选填)"
            class="px-3 py-2.5 rounded-xl border border-stone-300 text-xs focus:outline-none focus:border-zinc-900"
          />
        </div>

        <button
          type="button"
          :disabled="submitting"
          class="w-full h-12 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-sm shadow-xs"
          @click="submitOutcome('INTERCEPTED_RETURN')"
        >
          确认：已寄出小件，成功防退整机
        </button>

        <button
          type="button"
          :disabled="submitting"
          class="w-full h-11 rounded-xl bg-zinc-900 hover:bg-zinc-800 text-white font-semibold text-xs"
          @click="submitOutcome('SELF_FIXED_NO_PART')"
        >
          确认：顾客照教程已自修好（未寄件）
        </button>

        <button
          type="button"
          :disabled="submitting"
          class="w-full h-10 rounded-xl border border-stone-300 bg-white text-zinc-600 font-semibold text-xs"
          @click="submitOutcome('STILL_RETURNED')"
        >
          标记为：整机仍旧退回（不计省钱）
        </button>
      </div>

      <!-- Sync Copyable Customer Reply Script -->
      <div v-if="confirmedScript" class="bg-emerald-50 border border-emerald-200 rounded-2xl p-4 space-y-2.5">
        <div class="flex items-center justify-between">
          <span class="text-xs font-bold text-emerald-900">核销已入账！一键复制安抚话术回千牛/Amazon</span>
          <Check class="w-4 h-4 text-emerald-700" />
        </div>
        <p class="text-xs text-zinc-800 leading-relaxed bg-white p-2.5 rounded-xl border border-emerald-200/70">
          {{ confirmedScript }}
        </p>
        <button
          type="button"
          class="w-full h-11 rounded-xl bg-zinc-900 text-white text-xs font-bold flex items-center justify-center gap-1.5"
          @click="copyScriptSync"
        >
          <Copy class="w-3.5 h-3.5" />
          <span>{{ scriptCopied ? '已复制到剪贴板' : '复制安抚回复话术' }}</span>
        </button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Check, Copy } from 'lucide-vue-next'
import { onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import type { VoucherDetailDTO, VoucherOutcome } from '../types/guide'
import { apiConfirmMagicVoucher, apiGetMagicVoucher } from '../utils/api'
import { copyTextSync } from '../utils/syncCopy'

const route = useRoute()
const loading = ref(true)
const submitting = ref(false)
const errMsg = ref('')
const detail = ref<VoucherDetailDTO | null>(null)
const staffName = ref('值班老板')
const orderMemo = ref('')
const confirmedScript = ref('')
const scriptCopied = ref(false)

onMounted(async () => {
  try {
    detail.value = await apiGetMagicVoucher(route.params.token as string)
    orderMemo.value = detail.value.merchant_order_memo || ''
    if (detail.value.confirmed_by) staffName.value = detail.value.confirmed_by
  } catch (e: unknown) {
    errMsg.value = e instanceof Error ? e.message : '链接已失效或不存在'
  } finally {
    loading.value = false
  }
})

async function submitOutcome(outcome: VoucherOutcome) {
  submitting.value = true
  try {
    const res = await apiConfirmMagicVoucher(route.params.token as string, {
      outcome,
      confirmed_by: staffName.value || '值班老板',
      merchant_order_memo: orderMemo.value,
    })
    detail.value = res.voucher
    confirmedScript.value = res.voucher.currency === 'USD' ? res.reply_script_en : res.reply_script_zh
  } finally {
    submitting.value = false
  }
}

function copyScriptSync() {
  if (!confirmedScript.value) return
  copyTextSync(confirmedScript.value)
  scriptCopied.value = true
  window.setTimeout(() => (scriptCopied.value = false), 2500)
}
</script>
