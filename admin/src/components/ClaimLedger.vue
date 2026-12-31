<template>
  <section>
    <h2>{{ loc.bi('本期工单明细', 'Period Claim Details') }}</h2>
    <small>{{ loc.bi('按当前时间与机型筛选。核销看处理日期，结果看确认日期。周报使用全店近七天。', 'Filtered by date range & model. Verification uses handled date; outcomes use confirmation date.') }}</small>
    <nav>
      <button v-for="(title,k) in titles" :key="k" :disabled="busy" :aria-pressed="basis===k" @click="load(k,0)">{{ title }}</button>
    </nav>
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-else-if="basis">
      <p v-if="busy">{{ loc.bi('正在读取…', 'Loading…') }}</p>
      <p v-else-if="!rows.length">{{ loc.bi('当前期间没有匹配记录。', 'No records in this period.') }}</p>
      <details v-for="row in rows" :key="row.id">
        <summary>{{ row.code }} · {{ row.model_code }} · {{ labels[row.outcome || 'UNVERIFIED'] }} · {{ date(basis==='verified'?row.verified_at:row.outcome_at) }}</summary>
        <p>{{ row.part_name }} · {{ row.dispatched ? loc.bi('已有寄出凭据', 'Shipment recorded') : loc.bi('寄出待核', 'Shipment pending') }}</p>
        <p>{{ loc.bi('核销 ', 'Verified ') }}{{ date(row.verified_at) }}　{{ loc.bi('结果 ', 'Outcome ') }}{{ date(row.outcome_at) }}</p>
        <p>{{ loc.bi('避损 ', 'Avoided ') }}{{ amount(row.return_loss_avoided) }}　{{ loc.bi('成本 ', 'Cost ') }}{{ amount(row.spare_part_cost) }}　{{ loc.bi('净额 ', 'Net ') }}{{ amount(row.net_saved_amount) }}</p>
      </details>
      <nav v-if="offset || more">
        <button :disabled="!offset || busy" @click="load(basis,offset-10)">{{ loc.bi('上一页', 'Prev') }}</button>
        <button :disabled="!more || busy" @click="load(basis,offset+10)">{{ loc.bi('下一页', 'Next') }}</button>
      </nav>
    </template>
  </section>
</template>
<script setup lang="ts">
import { computed, ref } from 'vue'
import { useLocaleStore } from '../stores/useLocaleStore'
import type { DashboardRange, MerchantClaimDTO } from '../types'
import { apiListClaims } from '../utils/api'
const loc = useLocaleStore()
const props = defineProps<{ model: string; range: DashboardRange; currency: string }>()
const titles = computed(() => ({ verified: loc.bi('按核销查看', 'By Verified Date'), outcome: loc.bi('按最终结果查看', 'By Outcome Date') }))
type Basis = 'verified' | 'outcome'
const labels = computed(() => ({
  STILL_RETURNED: loc.bi('仍退货', 'Returned'),
  INTERCEPTED_RETURN: loc.bi('确认拦退', 'Intercepted'),
  SELF_FIXED_NO_PART: loc.bi('自行解决', 'Self-Fixed'),
  UNVERIFIED: loc.bi('待核', 'Pending'),
}))
const date = (s?: string | null) => s ? new Date(s).toLocaleDateString(loc.isEn ? 'en-US' : 'zh-CN') : loc.bi('待核', 'Pending')
const amount = (s?: number | null) => s == null ? loc.bi('待核', 'Pending') : props.currency + ' ' + s.toFixed(2)
const basis = ref<Basis>()
const busy = ref(false), error = ref(''), offset = ref(0), more = ref(false)
const rows = ref<MerchantClaimDTO[]>([])
async function load(key: Basis, skip: number) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  rows.value = []
  basis.value = key
  try {
    const list = await apiListClaims({ range: props.range, model_id: props.model, period_basis: key, offset: skip, limit: 11 })
    rows.value = list.slice(0, 10)
    more.value = list.length > 10
    offset.value = skip
  } catch { error.value = loc.bi('读取失败，请重新选择查询方式。', 'Failed to load — please retry.') }
  finally { busy.value = false }
}
</script>
<style scoped>
section{background:#fff;border:1px solid #eaecf0;border-radius:10px;padding:16px;color:#111827;display:grid;gap:12px;font-size:13px;overflow-wrap:anywhere}
h2{font-size:16px;font-weight:600}
summary{padding:12px 0;cursor:pointer}
small,p{color:#667085;line-height:1.65}
details{border-top:1px solid #eaecf0}
nav{display:flex;flex-wrap:wrap;gap:8px}
button{border:1px solid #eaecf0;padding:8px 12px;border-radius:7px}
button[aria-pressed=true]{background:#111827;color:white}
button:disabled{opacity:.5}
</style>
