<template>
  <section v-if="code || unresolved || parts.length" class="claim-review">
    <template v-if="code">
      <h2>{{ label('已有申请', 'Existing request', 'Bestehende Anfrage') }} · {{ code }}</h2>
      <p>{{ progress }}</p>
      <button :disabled="busy" @click="refresh">{{ label('查看处理进度', 'Check status', 'Status prüfen') }}</button>
    </template>
    <template v-else-if="unresolved">
      <p role="alert">{{ label('没有收到申请回执，请在原订单向店铺核实，暂勿重复提交。', 'No receipt received. Check with the seller on your original order before submitting again.', 'Kein Beleg erhalten. Bitte zuerst beim Händler in der ursprünglichen Bestellung nachfragen.') }}</p>
      <button @click="confirmAbsent">{{ label('店铺已确认没有收到，重新核对', 'Seller confirmed no request. Check again', 'Händler bestätigt keinen Eingang. Erneut prüfen') }}</button>
    </template>
    <template v-else>
      <h2>{{ label('补件核实', 'Check replacement eligibility', 'Ersatzteil prüfen') }}</h2>
      <select :aria-label="label('核实补件范围', 'Select an item', 'Teil auswählen')" v-model="part" :disabled="busy" @change="check">
        <option value="">{{ label('请选择实物', 'Select the item', 'Bitte Teil auswählen') }}</option>
        <option v-for="item in parts" :key="item.id" :value="item.id">{{ item.name }}</option>
      </select>
      <template v-if="eligible">
        <label>{{ label('现场照片', 'Photo of the item', 'Foto des Artikels') }}<input type="file" accept="image/*" :disabled="busy" @change="pick"/></label>
        <label><input type="checkbox" v-model="consent" :disabled="busy || !photo"/> {{ label('同意将照片和所选配件提交给购买店铺核实。是否补发及费用待店铺确认。', 'I agree to share the photo and selected item with the seller. The seller will confirm availability and cost.', 'Ich stimme der Weitergabe von Foto und Teileauswahl an den Händler zu. Dieser prüft Ersatz und Kosten.') }}</label>
        <button :disabled="busy || !photo || !consent" @click="apply">{{ busy ? label('正在核对…', 'Checking…', 'Wird geprüft…') : label('提交给店铺', 'Submit to seller', 'An Händler senden') }}</button>
      </template>
    </template>
    <p role="status" v-if="notice">{{ notice }}</p>
  </section>
</template>
<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import type {SharedTaskSnapshot} from '@shared/task-runner/taskRunnerModel'
import type {LangCode} from '../types/guide'
import {apiClaimEligibility, apiCreateH5Claim, apiGetH5Claim, apiUploadH5Photo, pendingClaim, clearPendingClaim} from '../utils/api'
import {guardAndCompressImage} from '../utils/imageHeicExifGuard'
const props=defineProps<{snapshot:SharedTaskSnapshot;lang?:LangCode}>()
const view=props.snapshot
function label(zh:string, en:string, de:string){
  return props.lang==='zh' ? zh : props.lang==='de' ? de : en
}
const key='ak_claim_view_'+JSON.stringify([view.product_id,view.entry_code,view.audience_key])
const parts=computed(()=>{
  const candidates=new Map<string,string>()
  for(const item of Object.values(view.items)){
    const id=item.item_kind==='part'?item.item_id:['pack_line','box_item'].includes(item.item_kind)?item.payload.part_ref:null
    const label=item.payload.name || item.payload.title
    if(typeof id==='string' && id && typeof label==='string' && label) candidates.set(id,label)
  }
  return Array.from(candidates,([id,name])=>({id,name}))
})
const part=ref(''), notice=ref(''), code=ref(''), progress=ref('')
const eligible=ref(false), busy=ref(false), consent=ref(false), unresolved=ref(pendingClaim(view.product_id))
const photo=ref<File>()
let active=true
onBeforeUnmount(()=>{active=false})
onMounted(()=>{
  try{code.value=sessionStorage.getItem(key)||''}catch{ /* 会话存储不可用 */ }
  if(code.value)void refresh()
})
function context(){
  return {model_id:view.product_id,entry_code:view.entry_code!,publication_id:view.event_id,
    audience_key:view.audience_key,part_ref:part.value}
}
async function refresh(){
  busy.value=true
  try{
    const row=await apiGetH5Claim(view.product_id,code.value,props.lang)
    progress.value=row.status==='PENDING'?label('等待店铺处理', 'Awaiting seller review', 'Prüfung ausstehend'):label('店铺已登记处理，寄送情况请回原订单核实', 'The seller reviewed your request. Check the original order for shipping details.', 'Anfrage bearbeitet. Versandstatus in der ursprünglichen Bestellung prüfen.')
  }catch{progress.value=label('暂时无法查询，请保留口令联系购买店铺。', 'Status unavailable. Save your code and contact the seller.', 'Status nicht verfügbar. Code aufbewahren und Händler kontaktieren.')}
  finally{busy.value=false}
}
function confirmAbsent(){
  clearPendingClaim(view.product_id)
  unresolved.value=consent.value=eligible.value=false
  part.value=notice.value=''
  photo.value=undefined
}
function pick(e:Event){
  consent.value=false
  photo.value=(e.target as HTMLInputElement).files?.[0]
}
async function check(){
  eligible.value=consent.value=false
  photo.value=undefined
  notice.value=''
  if(!part.value)return
  busy.value=true
  try{await apiClaimEligibility(context(),props.lang);eligible.value=true}
  catch{notice.value=label('当前范围未核实到有效补件资格，请联系店铺。', 'Eligibility unconfirmed for this item. Contact the seller.', 'Berechtigung nicht bestätigt. Händler kontaktieren.')}
  finally{busy.value=false}
}
async function apply(){
  const selected=parts.value.find(item=>item.id===part.value)
  if(busy.value || !eligible.value || !consent.value || !photo.value || !selected)return
  busy.value=true
  try{
    const checked=await guardAndCompressImage(photo.value)
    if(!checked.ok || !active){notice.value=label('请重新选择清晰的实物照片。', 'Choose a clear photo of the item.', 'Bitte ein deutliches Foto auswählen.');return}
    await apiClaimEligibility(context(),props.lang)
    if(!active)return
    const picture=await apiUploadH5Photo(checked.fileToUpload,props.lang)
    if(!active)return
    const ticket=await apiCreateH5Claim({...context(),part_name:selected.name,photo_url:picture.photo_url,consent:true}, props.lang)
    code.value=ticket.code
    try{sessionStorage.setItem(key,ticket.code)}catch{ /* 仍展示本页回执 */ }
    notice.value=label('请保存口令，回原订单联系店铺。', 'Save the code and contact the seller through your original order.', 'Code speichern und Händler über die Bestellung kontaktieren.')
    progress.value=label('等待店铺处理', 'Awaiting seller review', 'Prüfung ausstehend')
  }catch{
    unresolved.value=pendingClaim(view.product_id)
    notice.value=unresolved.value?'':label('未能提交，请核对照片及指南版本，或联系店铺。', 'Request failed. Check the photo and guide version or contact the seller.', 'Senden fehlgeschlagen. Foto und Version prüfen oder Händler kontaktieren.')
  }finally{busy.value=false}
}
</script>
<style scoped>
.claim-review{display:grid;gap:12px;padding:14px;background:#fff;border:1px solid #eaecf0;border-radius:12px;min-width:0;font-size:14px;line-height:1.55}
select,button{border:1px solid #eaecf0;border-radius:9px;padding:10px;min-width:0;width:100%}
button{background:#111827;color:white;min-height:56px}
button:disabled{opacity:.5}
label{min-width:0}
input[type=file]{display:block;max-width:100%;width:100%;margin-top:8px}
</style>
