<template>
  <div class="lbox">
    <div class="row between"><h2>需要你确认的内容</h2><small>已选 {{ included.length }} 项</small></div>
    <div v-for="entry in draft.targets" :key="entry.item_id" class="check-item">
      <button class="lcell" :aria-expanded="expanded.has(entry.item_id)" @click="toggle(entry)">
        <span class="fill"><b>{{ entry.title }}</b><small>{{ guideSections[entry.category] }} · 第 {{ entry.rev }} 稿</small></span>
        <span :class="{'status live':entry.online&&entry.valid}">{{ status(entry) }}</span>
        <ChevronDown :size="15"/>
      </button>
      <template v-if="expanded.has(entry.item_id)">
        <p v-if="!entry.valid" class="warn">依据受限。请检查权限并重新取证，这项不会发布。</p>
        <div v-else class="col">
          <small>{{ draft.model_code }} · {{ entry.scope==='accessory'?'配件':'本款' }} · {{ entry.source }} 第 {{ entry.line }} 行</small>
          <p class="ldetail">{{ entry.excerpt }}</p>
          <p class="ldetail active">{{ entry.steps.map(s=>s.instruction).join('\n') }}</p>
          <template v-if="!entry.approved">
            <b>核对{{ entry.required_duties.map(duty).join('、') }}依据</b>
            <label v-for="r in entry.receipts" :key="r.binding_id+r.line" class="lradio">
              <input type="radio" :name="entry.item_id" :checked="chosen(entry,r)" @change="receipt(entry,r)"/>
              <span>厂家确认函 · 第 {{ r.line }} 行<br/>{{ r.text }}</span>
            </label>
            <label class="lradio">
              <input type="radio" :name="entry.item_id" :checked="!answers[entry.item_id]?.receipt_id" @change="receipt(entry)"/>
              由本人直接核准
            </label>
            <label class="field">答复人姓名
              <input v-model.trim="answers[entry.item_id]!.person" @input="answers[entry.item_id]!.confirmed=false" maxlength="60"/>
            </label>
            <label class="lradio"><input type="checkbox" v-model="answers[entry.item_id]!.confirmed" :disabled="!answers[entry.item_id]!.person"/>
              我有相应职责授权，已核对答复人、款式、原文与展示范围，登记本项核准。</label>
          </template>
          <label v-else class="lradio">
            <input type="checkbox" v-model="answers[entry.item_id]!.confirmed"/>
            {{ entry.online?'沿用线上内容':'本次试用已核准的第 '+entry.rev+' 稿' }}
          </label>
          <button class="plain" @click="answers[entry.item_id]!.confirmed=false;expanded.delete(entry.item_id)">稍后核实</button>
        </div>
      </template>
    </div>
    <small>只登记勾选的修订。暂缓项不会替换线上内容，其他已发布内容继续沿用。</small>
    <button class="cmd main" :disabled="busy||!included.length" @click="emit('freeze',included,reviews)">
      {{ reviews.length?'登记核准，进入试用':'进入试用' }}
    </button>
    <button v-if="reviews.length" class="plain" :disabled="busy" @click="emit('freeze',[],reviews)">只登记核准</button>
  </div>
</template>
<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { ChevronDown } from 'lucide-vue-next'
import { guideSections, type Draft, type RecordTarget, type Review, type Receipt } from './guideIntake'
const props=defineProps<{draft:Draft,busy:boolean}>()
const emit=defineEmits<{freeze:[items:RecordTarget[],reviews:Review[]]}>()
const expanded=ref(new Set<string>())
const answers=ref<Record<string,Review>>({})
function duty(k:string){return ({ops:'运营',tech:'技术',after_sales:'售后',warehouse:'仓库'} as Record<string,string>)[k]||k}
function status(t:RecordTarget){
  return !t.valid?'已受限':answers.value[t.item_id]?.confirmed?'已选':t.online?'在用':t.approved?'已核准':t.receipts.length?'核对确认函':'待核准'
}
watch(()=>props.draft,()=>{
  expanded.value.clear()
  answers.value=Object.fromEntries(props.draft.targets.map(t=>[t.item_id,{
    item_id:t.item_id,rev:t.rev,person:'',confirmed:false,duties:[...t.required_duties],
  }]))
},{immediate:true})
function chosen(t:RecordTarget,r:Receipt){
  const form=answers.value[t.item_id]!
  return form.receipt_id===r.binding_id&&form.receipt_line===r.line
}
function receipt(t:RecordTarget,r?:Receipt){
  const form=answers.value[t.item_id]!
  form.confirmed=false
  form.person=r?.text.split(/[|\t]/)[3]?.trim()||''
  form.receipt_id=r?.binding_id
  form.receipt_line=r?.line
}
function toggle(t:RecordTarget){
  const id=t.item_id
  if(expanded.value.has(id))expanded.value.delete(id)
  else{
    expanded.value.add(id)
    if(!answers.value[id]?.person&&t.receipts.length===1)receipt(t,t.receipts[0])
  }
}
const included=computed(()=>props.draft.targets.filter(t=>t.valid&&answers.value[t.item_id]?.confirmed&&(t.approved||answers.value[t.item_id]?.person)))
const reviews=computed(()=>included.value.filter(t=>!t.approved).map(t=>answers.value[t.item_id]!))
</script>
<style scoped>.check-item>.col{padding-top:12px}</style>
