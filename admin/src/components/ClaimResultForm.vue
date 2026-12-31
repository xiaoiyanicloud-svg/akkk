<template>
  <details class="result-card">
    <summary>{{ loc.bi('核对处理结果', 'Verify Outcome') }}{{ owner ? loc.bi('与经营凭据', ' & Evidence') : '' }}</summary>
    <form @submit.prevent="save" @keydown.enter.prevent>
      <label>{{ loc.bi('实际结果', 'Actual Outcome') }}
        <select v-model="choice" required>
          <option value="" disabled>{{ loc.bi('选择已核实的结果', 'Select verified outcome') }}</option>
          <option value="STILL_RETURNED">{{ loc.bi('仍退货', 'Still returned') }}</option>
          <option v-if="!claim.dispatched" value="SELF_FIXED_NO_PART">{{ loc.bi('自行解决，未补件', 'Self-resolved (no part)') }}</option>
          <option v-if="owner" value="INTERCEPTED_RETURN">{{ loc.bi('已核实拦退', 'Verified saved return') }}</option>
          <option value="UNVERIFIED">{{ loc.bi('结果待核', 'Pending verification') }}</option>
        </select>
      </label>
      <template v-if="owner">
        <small>{{ loc.bi('只填内部凭据编号。不要录入买家原文或个人信息。金额未知请留空。', 'Enter internal reference IDs only. Do not include buyer text or personal info.') }}</small>
        <template v-if="choice==='INTERCEPTED_RETURN'">
          <label v-for="(label,key) in refs" :key="key">{{ label }}
            <input v-model.trim="values[key]" maxlength="96" required/>
          </label>
        </template>
        <label v-if="choice!=='SELF_FIXED_NO_PART'">{{ loc.bi('寄出凭据（可选）', 'Dispatch ref (optional)') }}
          <input v-model.trim="values.dispatch_ref" maxlength="96"/>
        </label>
        <div v-for="field in amounts" :key="field.key" class="pair">
          <label>{{ field.name }} · {{ currency }}
            <input type="number" min="0" step="0.01" v-model="values[field.key]" :required="!!values[field.key+'_ref']"/>
          </label>
          <label>{{ field.name }}{{ loc.bi('凭据', ' Ref') }}
            <input v-model.trim="values[field.key+'_ref']" :required="filled(field.key)" maxlength="96"/>
          </label>
        </div>
        <small>{{ loc.bi('更正保留原核销与已核实成本。改为仍退货将撤销本单拦退收益。', 'Corrections retain verified cost. Changing to returned reverses saved value.') }}</small>
      </template>
      <label class="verify"><input type="checkbox" required v-model="confirmed"/> {{ loc.bi(`已核实 ${claim.code} 的本次处理记录`, `I verified the record for ${claim.code}`) }}</label>
      <button class="cmd main" type="submit" :disabled="busy || !choice || !confirmed">{{ loc.bi(`确认登记 ${claim.code}`, `Record ${claim.code}`) }}</button>
    </form>
  </details>
</template>
<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { useLocaleStore } from '../stores/useLocaleStore'
import type { ClaimOutcome, MerchantClaimDTO, OutcomeSubmission } from '../types'
const loc = useLocaleStore()
const props=defineProps<{ claim:MerchantClaimDTO; busy:boolean; owner:boolean; currency:string }>()
const emit=defineEmits<{save:[data:OutcomeSubmission]}>()
const choice=ref<ClaimOutcome | ''>('')
const confirmed=ref(false)
const values=reactive<Record<string, string|number>>({...props.claim.evidence})
const refs = computed(() => ({
  return_intent_ref: loc.bi('退货意向凭据', 'Return Intent Ref'),
  intervention_ref: loc.bi('干预凭据', 'Intervention Ref'),
  retention_ref: loc.bi('买家保留凭据', 'Retention Ref'),
}))
const amounts = computed(() => [
  { key: 'actual_cost', name: loc.bi('实际成本', 'Actual Cost') },
  ...(choice.value === 'INTERCEPTED_RETURN' ? [{ key: 'avoided_loss', name: loc.bi('避免损失', 'Avoided Loss') }] : []),
])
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
