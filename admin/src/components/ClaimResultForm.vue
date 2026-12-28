<template>
  <details class="result-card">
    <summary>核对处理结果{{ owner ? '与经营凭据' : '' }}</summary>
    <form @submit.prevent="save" @keydown.enter.prevent>
      <label>实际结果
        <select v-model="choice" required>
          <option value="" disabled>选择已核实的结果</option>
          <option value="STILL_RETURNED">仍退货</option>
          <option v-if="!claim.dispatched" value="SELF_FIXED_NO_PART">自行解决，未补件</option>
          <option v-if="owner" value="INTERCEPTED_RETURN">已核实拦退</option>
          <option value="UNVERIFIED">结果待核</option>
        </select>
      </label>
      <template v-if="owner">
        <small>只填内部凭据编号。不要录入买家原文或个人信息。金额未知请留空。</small>
        <template v-if="choice==='INTERCEPTED_RETURN'">
          <label v-for="(label,key) in refs" :key="key">{{ label }}
            <input v-model.trim="values[key]" maxlength="96" required/>
          </label>
        </template>
        <label v-if="choice!=='SELF_FIXED_NO_PART'">寄出凭据（可选）
          <input v-model.trim="values.dispatch_ref" maxlength="96"/>
        </label>
        <div v-for="field in amounts" :key="field.key" class="pair">
          <label>{{ field.name }} · {{ currency }}
            <input type="number" min="0" step="0.01" v-model="values[field.key]" :required="!!values[field.key+'_ref']"/>
          </label>
          <label>{{ field.name }}凭据
            <input v-model.trim="values[field.key+'_ref']" :required="filled(field.key)" maxlength="96"/>
          </label>
        </div>
        <small>更正保留原核销与已核实成本。改为仍退货将撤销本单拦退收益。</small>
      </template>
      <label class="verify"><input type="checkbox" required v-model="confirmed"/> 已核实 {{ claim.code }} 的本次处理记录</label>
      <button class="cmd main" type="submit" :disabled="busy || !choice || !confirmed">确认登记 {{ claim.code }}</button>
    </form>
  </details>
</template>
<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import type { ClaimOutcome, MerchantClaimDTO, OutcomeSubmission } from '../types'
const props=defineProps<{ claim:MerchantClaimDTO; busy:boolean; owner:boolean; currency:string }>()
const emit=defineEmits<{save:[data:OutcomeSubmission]}>()
const choice=ref<ClaimOutcome | ''>('')
const confirmed=ref(false)
const values=reactive<Record<string, string|number>>({...props.claim.evidence})
const refs={return_intent_ref:'退货意向凭据', intervention_ref:'干预凭据', retention_ref:'买家保留凭据'}
const amounts=computed(()=>[{key:'actual_cost',name:'实际成本'},...(choice.value==='INTERCEPTED_RETURN'?[{key:'avoided_loss',name:'避免损失'}]:[])])
const filled=(key:string)=>values[key] != null && values[key] !== ''
watch([choice,values],()=>{confirmed.value=false},{deep:true})
function save(){
  if (!choice.value || !confirmed.value || props.busy) return
  const data:OutcomeSubmission={outcome:choice.value}
  if(props.owner){
    const keys=amounts.value.flatMap(f=>[f.key,f.key+'_ref'])
    if(choice.value==='INTERCEPTED_RETURN')keys.push(...Object.keys(refs))
    if(choice.value!=='SELF_FIXED_NO_PART')keys.push('dispatch_ref')
    data.evidence=Object.fromEntries(keys.filter(filled).map(k=>[k,values[k]]))
    data.currency=props.currency
  }
  emit('save',data)
}
</script>
<style scoped>
.result-card{border:1px solid #eaecf0;background:white;padding:12px;border-radius:9px;font-size:13px}
summary{cursor:pointer;color:#2563eb;font-weight:600}
form,label{display:grid;gap:7px;min-width:0}
form{margin-top:14px;gap:12px}
input:not([type=checkbox]),select{box-sizing:border-box;width:100%;min-width:0;border:1px solid #d1d5db;border-radius:7px;padding:9px;color:#111827;background:#fff}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}
.verify{display:flex;align-items:center;gap:8px;min-height:36px;cursor:pointer}
.result-card .verify input[type=checkbox]{width:18px;height:18px;flex:0 0 18px;cursor:pointer;padding:0;accent-color:#2563eb}
small{color:#667085;line-height:1.6}
.result-card button.cmd.main{display:flex;align-items:center;justify-content:center;min-height:44px;width:100%;padding:10px;background:#111827;color:#fff;border:0;border-radius:7px;font-weight:600}
.result-card button.cmd.main:hover:not(:disabled){background:#1f2937;color:white}
button:disabled{opacity:.5}
</style>
