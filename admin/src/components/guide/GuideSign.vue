<template>
  <div v-if="error" role="alert" class="warn row between">
    {{ error }}<button v-if="!receiptKey&&!receipt" class="plain" :disabled="busy" @click="load()">重新核对</button>
  </div>
  <section v-if="receipt" class="lbox">
    <div class="row between"><h2>{{ draft.model_code }} {{ draft.name }}</h2><span class="status live">第 {{ receipt.release_no }} 版 · 已签发</span></div>
    <p class="ldetail">由 {{ receipt.authorized_name }} 签发。已逐项验证 {{ receipt.check_ids.length }} 条路径。
      {{ current?'买家入口和客服按同一正式版提供内容。':'这次签发已完成，请核对当前在用版本。' }}<br/>
      发布事件号：<code>{{ receipt.event_id }}</code></p>
    <div class="row">
      <a v-if="url&&current" class="cmd main" :href="url" target="_blank" rel="noopener">打开买家入口</a>
      <button v-if="current" class="cmd" @click="emit('probe')">模拟买家提问</button>
      <RouterLink class="cmd" to="/" target="_blank">从客服核实</RouterLink>
      <button class="plain" @click="emit('close')">回产品工作台</button>
    </div>
  </section>
  <section v-else-if="receiptKey" class="lbox">
    <h2>签发结果待核实</h2>
    <small>请先按原请求核对回执，避免重新签发。</small>
    <button class="cmd" :disabled="busy" @click="recover">查询本次签发回执</button>
  </section>
  <template v-else-if="preview">
    <div v-if="blocked" class="lbox"><p class="warn">内容、授权或在线版本已变更，旧试走不能用于签发。</p>
      <button class="cmd" @click="emit('back')">回到私稿重新核对</button></div>
    <CandidateTrialRunner v-else-if="running" :key="running.case_key"
      @working="trialBusy=$event"
      :product-id="id" :model-code="draft.model_code" :snapshot-id="snapshotId" :manifest-digest="preview.snapshot.manifest_digest"
      :trial-case="running" :slice-data="preview.slices[running.audience_key]!"
      @recorded="load()" @cancel="running=undefined"/>
    <div v-else class="lpanel">
      <article v-if="!signing" class="lbox">
        <div class="row between"><h2 class="row"><LingMark/>按买家问法试用</h2><small>{{ passed }} / {{ trials.length }}</small></div>
        <p>逐条查看去向并确认结果。试走不会产生正式记录。</p>
        <small>{{ breakdown }}。本版保留的旧项也要试走，已通过的记录可以续办。</small>
        <button v-for="t in trials" :key="t.case_key" class="lcell" :disabled="busy" @click="running=t;emit('top')">
          <span class="fill"><b>{{ trialLabel(t) }}</b><small>{{ trialSubtitle(t) }}</small></span>
          <span class="status" :class="{live:t.latest_result==='pass'}">{{ t.latest_result==='pass'?'已通过':t.latest_result==='fail'?'未通过':'去试走' }}</span>
          <ChevronRight :size="16"/>
        </button>
        <button class="plain" @click="emit('back')">改初稿，重做检查</button>
      </article>
      <article class="lbox">
        <h2>{{ signing?'这次会公开':draft.model_code+' · 私下试用' }}</h2>
        <div class="ldetail">{{ draft.model_code }}　{{ draft.channel==='AMAZON_PURE_SUPPORT'?'亚马逊站内':'国内直销' }} · 中文 · 第 {{ version }} 版</div>
        <div v-for="s in sectionKeys" :key="s" class="lcell">
          <span class="fill"><b>{{ guideSections[s] }}</b><small>{{ inSection(s).join('、')||'本次没有新增内容' }}</small></span>
          <small v-if="inSection(s).length">{{ draft.state_event_id?'更新':'首发' }}</small>
        </div>
        <div v-if="warrantySummary" class="lcell">
          <span class="fill"><b>售后与质保</b><small>{{ warrantySummary }}</small></span>
          <small>随本版生效</small>
        </div>
        <p v-if="preview.snapshot.base_event_id" class="ldetail">沿用已发布且未被替换的内容。{{ retained }}</p>
        <p v-if="deferred" class="ldetail">本次暂缓 · {{ deferred }}</p>
        <small>原件、内部备注和其他型号不公开。</small>
        <button v-if="!signing" class="cmd main" :disabled="busy||!allPassed" @click="signing=true;emit('stage',4);emit('top')">核对发布范围</button>
      </article>
      <form v-if="signing" class="lbox" @submit.prevent="publish">
        <h2 class="row"><LingMark/>签发前核对</h2>
        <div class="row"><span class="status">厂家已核准</span><span class="status">{{ passed }} 条试用已通过</span></div>
        <p class="ldetail active">只改变 {{ draft.model_code }} 的指南。其他产品保持原样，未核实内容不对外提供。</p>
        <label class="field">签发负责人<input v-model.trim="name" required maxlength="60" @input="agreed=false"/></label>
        <label class="field">授权依据<input v-model.trim="reference" required maxlength="150" @input="agreed=false" placeholder="例如：2026 说明书定稿单 / 内部签发编号"/></label>
        <label class="lradio"><input type="checkbox" v-model="agreed"/>我已核对成品，以商家负责人身份授权发布本版。</label>
        <button class="cmd main" :disabled="busy||!allPassed||!name||!reference||!agreed">发布 {{ draft.model_code }} 第 {{ version }} 版</button>
        <button type="button" class="plain" :disabled="busy" @click="agreed=false;signing=false;emit('stage',3)">回到试用</button>
      </form>
    </div>
  </template>
  <button v-if="error&&!receipt&&!receiptKey" class="plain" @click="emit('back')">返回初稿</button>
</template>
<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { ChevronRight } from 'lucide-vue-next'
import type { CandidatePreviewResponse, PublicationDTO, RequiredTrialDTO } from '../../types'
import { ApiError, apiPreviewCandidate, apiPublishCandidate, apiGetWorkspace, apiListPublications } from '../../utils/api'
import { useAuthStore } from '../../stores/useAuthStore'
import { lookupKey, publicationReceipt, trialLabel, trialSubtitle } from './lookupStudio'
import { guideSections, sectionKeys, readableError, type Draft, type Section } from './guideIntake'
import LingMark from './LingMark.vue'
import CandidateTrialRunner from './CandidateTrialRunner.vue'
const props=defineProps<{draft:Draft,snapshotId:string,receiptKey:string}>()
const emit=defineEmits<{working:[value:boolean],stage:[i:number],pending:[key:string],signed:[p:PublicationDTO],close:[],top:[],back:[],probe:[]}>()
const id=props.draft.product_id
const preview=ref<CandidatePreviewResponse>()
const running=ref<RequiredTrialDTO>()
const error=ref('')
const busy=ref(false)
const trialBusy=ref(false)
watch(()=>trialBusy.value||busy.value,v=>emit('working',v),{flush:'sync'})
onBeforeUnmount(()=>emit('working',false))
const signing=ref(false)
const name=ref(useAuthStore().user?.username || '')
const reference=ref('')
const agreed=ref(false)
const current=ref(false)
const url=ref('')
const version=ref(1)
const receipt=ref<PublicationDTO>()
const blocked=computed(()=>!preview.value||preview.value.snapshot.expired||preview.value.snapshot.base_event_id!==props.draft.state_event_id
  ||preview.value.stale_items.length||Object.keys(preview.value.invalid_items).length)
const selected=computed(()=>props.draft.targets.filter(t=>preview.value?.snapshot.scope_plan.selected?.some((s:{item_id:string,rev:number})=>s.item_id===t.item_id&&s.rev===t.rev)))
const retained=computed(()=>props.draft.targets.filter(t=>!selected.value.includes(t)&&t.online).map(t=>t.title).join('、'))
const deferred=computed(()=>props.draft.targets.filter(t=>!selected.value.includes(t)&&!t.online).map(t=>t.title).join('、'))
const inSection=(s:Section)=>selected.value.filter(t=>t.category===s).map(t=>t.title)
const warrantySummary=computed(()=>{
  const slices=preview.value?.slices||{}
  for(const sl of Object.values(slices)){
    const items=sl?.items||{}
    for(const it of Object.values(items) as Array<Record<string,any>>){
      if(it?.item_kind!=='service'&&it?.item_kind!=='claim_rule')continue
      const p=it?.payload||{}
      if(p.policy_summary||p.claim_notice||p.return_channel_guide){
        return '已核准（将随本版生效）'
      }
    }
  }
  return ''
})
const trials=computed(()=>preview.value?.required_trials||[])
const breakdown=computed(()=>{
  const counts:Record<string,number>={}
  for(const t of trials.value){
    const kind=String(t.path_kind)
    const name=kind==='guide_success'?'查看并完成':kind==='guide_handoff'?'未解决转店铺':
      kind==='guide_question'?(t.task_id?'有据试问':'无据试问'):'其他路径'
    counts[name]=(counts[name]||0)+1
  }
  return Object.entries(counts).map(([label,n])=>label+' '+n+' 条').join('，')
})
const passed=computed(()=>trials.value.filter(t=>t.latest_result==='pass').length)
const allPassed=computed(()=>!blocked.value&&trials.value.length>0&&passed.value===trials.value.length)
async function act(fn:()=>Promise<void>){
  if(busy.value)return
  busy.value=true
  error.value=''
  try{await fn()}catch(e){error.value=readableError(e);emit('top')}finally{busy.value=false}
}
function load(){
  return act(async()=>{
    agreed.value=false
    signing.value=false
    running.value=undefined
    preview.value=undefined
    const {items}=await apiListPublications(id)
    version.value=1+Math.max(0,...items.map(t=>t.release_no||0))
    preview.value=await apiPreviewCandidate(id,props.snapshotId,true)
    emit('stage',3)
    emit('top')
  })
}
async function finish(e:PublicationDTO){
  receipt.value=e
  emit('signed',e)
  const p=(await apiGetWorkspace()).products.find(p=>p.id===id)
  current.value=p?.state_event_id===e.event_id&&p?.official_status==='v1_published'
  url.value=p?.channels[0]?.entry_url || ''
}
function recover(){
  return act(async()=>{
    try{await finish(await publicationReceipt(id,props.receiptKey))}
    catch(e){
      if(!receipt.value&&e instanceof ApiError&&e.status===404){
        emit('pending','')
        signing.value=false
        agreed.value=false
        throw new Error('未查到回执，请重新核对线上版本与试走结果。')
      }
      throw e
    }
  })
}
function publish(){
  return act(async()=>{
    if(!agreed.value||!allPassed.value||props.receiptKey)return
    const sn=preview.value!.snapshot
    const request_key=lookupKey()
    emit('pending',request_key)
    try{
      const response=await apiPublishCandidate(id,{request_key,snapshot_id:props.snapshotId,base_event_id:sn.base_event_id,
        manifest_digest:sn.manifest_digest,authorized_name:name.value,authorization_ref:reference.value,agreed:true,statement_version:'v1.0'})
      await finish(response.publication)
    }catch(e){
      if(!receipt.value&&e instanceof ApiError&&e.status<500){emit('pending','');agreed.value=false}
      throw e
    }
  })
}
onMounted(()=>props.receiptKey?recover():load())
</script>
