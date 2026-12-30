<template>
  <div class="lbox">
    <div class="row between"><h2>逐项核准</h2><small>待登记 {{ reviews.length }} 项 · {{ draft.can_trial?'可试用 '+publishable.length+' 项':'暂未开放试用' }}</small></div>
    <small>{{ draft.model_code }} · {{ draft.channel==='AMAZON_PURE_SUPPORT'?'亚马逊站内':'直销' }} · 中文</small>
    <div v-if="restricted" class="warn" role="status">
      {{ restricted }} 项缺少有效依据，不能编辑、核准或试用。请查收件箱的原件和图片授权，再补充有效资料。
    </div>
    <div v-for="entry in draft.targets" :key="entry.item_id" class="check-item">
      <button class="lcell" :disabled="busy||!entry.valid" :aria-expanded="expanded.has(entry.item_id)" @click="toggle(entry)">
        <span class="fill"><b>{{ entry.valid?entry.title:'依据受限' }}</b>
          <small>{{ guideSections[entry.category] }} · 第 {{ entry.rev }} 稿</small>
          <small v-if="entry.valid">{{ visibilityLabel(entry.visibility) }}</small></span>
        <span :class="{'status live':entry.online&&entry.valid}">{{ status(entry) }}</span>
        <ChevronDown v-if="entry.valid" :size="15"/>
      </button>
      <template v-if="entry.valid&&expanded.has(entry.item_id)">
        <div class="col">
          <small>{{ draft.model_code }} · {{ entry.scope==='accessory'?'配件':'本款' }} · {{ entry.source }} 第 {{ entry.line }} 行{{ entry.origin==='manual'?' · 人工录入或修订':entry.origin==='ai_adopted'?' · 由整理建议采用':'' }}</small>
          <small v-for="r in entry.context" :key="r.line">{{ r.label }} · 第 {{ r.line }} 行　{{ r.text }}</small>
          <small v-if="entry.checked_pages?.length">建稿时已人工对照第 {{ entry.checked_pages.join('、') }} 页图文。核准前请复核关键顺序。</small>
          <p class="ldetail">{{ entry.excerpt }}</p>
          <p class="ldetail active">{{ entry.steps.map(s=>s.instruction).join('\n') }}</p>
          <p v-if="entry.related_stale" class="warn">后续指南已变化，请编辑本项，重新选择或取消关联。</p>
          <small v-else-if="entry.related">后续指南 · {{ draft.targets.find(t=>t.item_id===entry.related)?.title }} · 第 {{ entry.related_rev }} 稿</small>
          <div v-if="entry.photo_id||draft.device_id" class="review-pictures">
            <figure v-for="pic in pictures(entry)" :key="pic.label">
              <figcaption>{{ pic.label }}</figcaption>
              <img v-if="urls[pic.id]" :src="urls[pic.id]" :alt="pic.label"
                @load="loaded[pic.id]=urls[pic.id]" @error="loaded[pic.id]=undefined"/>
              <button v-if="!ready(pic.id)" type="button" class="plain" @click="emit('preview',pic.id)">重新读取图片</button>
            </figure>
          </div>
          <div class="row between"><b>{{ visibilityLabel(entry.visibility) }}</b>
            <button class="plain" :disabled="busy" @click="emit('edit',entry)">修改用途并重核</button>
          </div>
          <small>{{ entry.visibility.length===2?'可用本项核准内容答疑，不外发原件。':entry.visibility.length?'仅允许目录阅读，小灵不能引用。':'只供本店核对，不能进入试用和签发。' }}</small>
          <template v-if="!entry.approved">
            <b>核对{{ entry.required_duties.map(duty).join('、') }}依据</b>
            <label class="lradio">
              <input type="radio" :name="entry.item_id" :disabled="busy||!owner" :checked="self(entry)" @change="receipt(entry)"/>
              由本人直接核准 · {{ owner||'请使用负责人账号登录' }}
            </label>
            <label v-for="r in entry.receipts" :key="r.binding_id+r.line" class="lradio">
              <input type="radio" :name="entry.item_id" :disabled="busy||!owner||!respondent(entry,r)" :checked="chosen(entry,r)" @change="receipt(entry,r)"/>
              <span>厂家确认函 · 第 {{ r.line }} 行<br/>{{ r.text }}</span>
            </label>
            <small v-if="answers[entry.item_id]?.person">答复人 · {{ answers[entry.item_id]!.person }}</small>
            <label class="lradio"><input type="checkbox" v-model="answers[entry.item_id]!.confirmed" :disabled="busy||!hasSigner(entry)"/>
              我有相应授权，已核对答复人、职责、款式和原文，同意本稿用途为「{{ visibilityLabel(entry.visibility) }}」。</label>
          </template>
          <label v-else-if="entry.visibility.length" class="lradio">
            <input type="checkbox" v-model="answers[entry.item_id]!.confirmed" :disabled="busy||entry.related_stale"/>
            {{ entry.online?'沿用线上内容':'本次试用已核准的第 '+entry.rev+' 稿' }}
          </label>
          <button class="plain" :disabled="busy" @click="answers[entry.item_id]!.confirmed=false;expanded.delete(entry.item_id)">稍后核实</button>
        </div>
      </template>
    </div>
    <small>仅登记勾选项。内部项不会进入试用。改稿、暂缓或取消勾选均不会下线现有正式版。</small>
    <p class="ldetail" v-if="!draft.can_trial">新版指南暂未开放试用与签发。可以先登记核准，线上内容保持不变。</p>
    <small v-if="draft.can_trial&&!publishable.length" class="ldetail">请先展开核对每项原文并勾选同意确认，且至少保留一项允许买家查看的内容。</small>
    <button v-if="draft.can_trial" class="cmd main" :disabled="busy||!publishable.length" @click="emit('freeze',publishable,reviews)">
      {{ reviews.length?'登记核准，进入试用':'进入试用' }}
    </button>
    <button v-if="reviews.length" :class="draft.can_trial&&publishable.length?'plain':'cmd main'" :disabled="busy" @click="emit('freeze',[],reviews)">只登记核准</button>
  </div>
</template>
<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { ChevronDown } from 'lucide-vue-next'
import { useAuthStore } from '../../stores/useAuthStore'
import { guideSections, visibilityOf, visibilityLabel, type Draft, type RecordTarget, type Review, type Receipt } from './guideIntake'
const props=defineProps<{draft:Draft,busy:boolean,urls:Record<string,string>}>()
const emit=defineEmits<{freeze:[items:RecordTarget[],reviews:Review[]],edit:[item:RecordTarget],preview:[id:string]}>()
const loaded=ref<Record<string,string|undefined>>({})
function ready(id:string){return !!props.urls[id]&&loaded.value[id]===props.urls[id]}
function pictures(t:RecordTarget){
  const list:{id:string,label:string}[]=[]
  if(props.draft.device_id)list.push({id:props.draft.device_id,label:'产品图'})
  if(t.photo_id)list.push({id:t.photo_id,label:t.wrong_id?'正确示例':'展示图'})
  if(t.wrong_id&&t.wrong_step!=null)list.push({id:t.wrong_id,label:'第 '+(t.wrong_step+1)+' 步 · 错误示例'})
  return list
}
const auth=useAuthStore()
const owner=computed(()=>auth.user?.role==='owner'?auth.user.username:'')
const expanded=ref(new Set<string>())
const answers=ref<Record<string,Review>>({})
const restricted=computed(()=>props.draft.targets.filter(t=>!t.valid).length)
function duty(k:string){return ({ops:'运营',tech:'技术',after_sales:'售后',warehouse:'仓库',owner_auth:'负责人'} as Record<string,string>)[k]||k}
function status(t:RecordTarget){
  return !t.valid?'已受限':answers.value[t.item_id]?.confirmed?'已选':t.online?'在用':t.approved?'已核准':t.receipts.length?'核对确认函':'待核准'
}
watch([()=>props.draft,owner],()=>{
  expanded.value.clear()
  answers.value=Object.fromEntries(props.draft.targets.map(t=>[t.item_id,{
    item_id:t.item_id,rev:t.rev,person:!t.approved&&t.receipts.length===0&&owner.value?owner.value:'',
    confirmed:false,duties:[...t.required_duties],visibility:visibilityOf(t.visibility),
  }]))
},{immediate:true,deep:true})
function self(t:RecordTarget){
  const form=answers.value[t.item_id]!
  return !!owner.value&&!form.receipt_id&&form.person===owner.value
}
function respondent(t:RecordTarget,r:Receipt){
  const cells=r.text.split(/[|\t]/).map(s=>s.trim())
  const duties=t.required_duties.map(duty).sort().join('+')
  return r.binding_id===t.binding_id&&r.line>0&&cells.length===6&&cells[0]===props.draft.model_code&&cells[1]===t.title
    &&cells[2]!.split('+').sort().join('+')===duties&&cells[4]==='确认'&&cells[5]===String(t.line)?cells[3]!:''
}
function hasSigner(t:RecordTarget){
  return !t.related_stale&&!!owner.value&&!!t.required_duties.length&&pictures(t).every(pic=>ready(pic.id))&&(self(t)||t.receipts.some(r=>chosen(t,r)
    &&!!respondent(t,r)&&respondent(t,r)===answers.value[t.item_id]?.person))
}
function chosen(t:RecordTarget,r:Receipt){
  const form=answers.value[t.item_id]!
  return form.receipt_id===r.binding_id&&form.receipt_line===r.line
}
function receipt(t:RecordTarget,r?:Receipt){
  const form=answers.value[t.item_id]!
  form.confirmed=false
  form.person=r?respondent(t,r):owner.value
  form.receipt_id=r?.binding_id
  form.receipt_line=r?.line
}
function toggle(t:RecordTarget){
  const id=t.item_id
  if(expanded.value.has(id))expanded.value.delete(id)
  else {
    expanded.value.add(id)
    for(const pic of pictures(t))emit('preview',pic.id)
  }
}
const included=computed(()=>props.draft.targets.filter(t=>t.valid&&answers.value[t.item_id]?.confirmed&&(t.approved||hasSigner(t))))
const publishable=computed(()=>included.value.filter(t=>visibilityOf(t.visibility).length>0))
const reviews=computed(()=>included.value.filter(t=>!t.approved).map(t=>answers.value[t.item_id]!))
</script>
<style scoped>
.check-item>.col{padding-top:12px}
.review-pictures{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,150px),1fr));gap:12px}
figure{margin:0}
figcaption{font-size:13px;font-weight:600;margin-bottom:6px}
figure img{width:100%;max-height:240px;object-fit:contain;background:#F5F6F8;border-radius:8px}
</style>
