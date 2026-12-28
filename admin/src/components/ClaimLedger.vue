<template>
  <section>
    <h2>本期工单明细</h2>
    <small>按当前时间与机型筛选。核销看处理日期，结果看确认日期。周报使用全店近七天。</small>
    <nav>
      <button v-for="(title,k) in titles" :key="k" :disabled="busy" :aria-pressed="basis===k" @click="load(k,0)">{{ title }}</button>
    </nav>
    <p v-if="error" role="alert">{{ error }}</p>
    <template v-else-if="basis">
      <p v-if="busy">正在读取…</p>
      <p v-else-if="!rows.length">当前期间没有匹配记录。</p>
      <details v-for="row in rows" :key="row.id">
        <summary>{{ row.code }} · {{ row.model_code }} · {{ labels[row.outcome || 'UNVERIFIED'] }} · {{ date(basis==='verified'?row.verified_at:row.outcome_at) }}</summary>
        <p>{{ row.part_name }} · {{ row.dispatched?'已有寄出凭据':'寄出待核' }}</p>
        <p>核销 {{ date(row.verified_at) }}　结果 {{ date(row.outcome_at) }}</p>
        <p>避损 {{ amount(row.return_loss_avoided) }}　成本 {{ amount(row.spare_part_cost) }}　净额 {{ amount(row.net_saved_amount) }}</p>
      </details>
      <nav v-if="offset || more">
        <button :disabled="!offset || busy" @click="load(basis,offset-10)">上一页</button>
        <button :disabled="!more || busy" @click="load(basis,offset+10)">下一页</button>
      </nav>
    </template>
  </section>
</template>
<script setup lang="ts">
import {ref} from 'vue'
import type {DashboardRange, MerchantClaimDTO} from '../types'
import {apiListClaims} from '../utils/api'
const props=defineProps<{model:string;range:DashboardRange;currency:string}>()
const titles={verified:'按核销查看',outcome:'按最终结果查看'}
type Basis=keyof typeof titles
const labels={STILL_RETURNED:'仍退货',INTERCEPTED_RETURN:'确认拦退',SELF_FIXED_NO_PART:'自行解决',UNVERIFIED:'待核'}
const date=(s?:string|null)=>s?new Date(s).toLocaleDateString('zh-CN'):'待核'
const amount=(s?:number|null)=>s==null?'待核':props.currency+' '+s.toFixed(2)
const basis=ref<Basis>()
const busy=ref(false), error=ref(''), offset=ref(0), more=ref(false)
const rows=ref<MerchantClaimDTO[]>([])
async function load(key:Basis,skip:number){
  if(busy.value)return
  busy.value=true
  error.value=''
  rows.value=[]
  basis.value=key
  try{
    const list=await apiListClaims({range:props.range,model_id:props.model,period_basis:key,offset:skip,limit:11})
    rows.value=list.slice(0,10)
    more.value=list.length>10
    offset.value=skip
  }catch{error.value='读取失败，请重新选择查询方式。'}
  finally{busy.value=false}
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
