<template>
  <div class="row between"><h2>{{ trialCase.task_title }} · 私下试走</h2>
    <button class="plain" @click="emit('cancel')">退出本次试走</button>
  </div>
  <div class="lpanel">
    <article class="lbox">
      <h2>按买家路径试一遍</h2>
      <p>{{ instructions }}</p>
      <small>使用本次冻结的资料。不会创建工单、买家事件或经营结果。</small>
      <p v-if="error" class="warn" role="alert">{{ error }}</p>
      <div v-if="canPass" class="col">
        <p class="ldetail active">{{ outcomeText }}。请对照原文确认内容和最终去向。</p>
        <button class="cmd main" :disabled="busy" @click="record('pass')">确认此项通过</button>
      </div>
      <button class="plain" :disabled="busy" @click="start">重新试走</button>
      <details v-if="session"><summary>记录问题</summary>
        <input v-model.trim="reason" placeholder="请描述实际结果" maxlength="180"/>
        <button class="cmd" :disabled="!reason||busy" @click="record('fail')">标记未通过</button>
      </details>
    </article>
    <form v-if="questionMode" class="lbox" @submit.prevent="ask">
      <h2 class="row"><LingMark/>小灵 · 私稿试问</h2>
      <template v-if="answer">
        <p class="lturn">{{ question }}</p>
        <p>{{ typeof answer==='string'?answer:answer.answer }}</p>
        <div v-if="typeof answer!=='string'&&answer.citation" class="ldetail">
          <b>{{ answer.citation.title }}</b><br/>{{ answer.citation.text }}
        </div>
      </template>
      <textarea rows="3" aria-label="试问内容" v-model.trim="question"
        :placeholder="handoff ? '例如：可以机洗吗？或：支持防水浸泡吗？（请输入本版未提及的问题）' : '请输入买家可能会问的问题'"
        @input="answer=undefined;canPass=false" :disabled="busy"/>
      <button class="cmd main" :disabled="busy||!question||!session||canPass">试问小灵</button>
    </form>
    <div v-else-if="view&&target" :class="{'trial-body':phase!=='precheck'}">
      <article v-if="phase==='precheck'" class="lbox">
        <h2>先确认使用条件</h2>
        <p class="ldetail">{{ target.prerequisite }}</p>
        <button class="cmd main" :disabled="busy" @click="next">已确认，继续</button>
        <button class="plain" :disabled="busy" @click="choose('uncertain')">实物不同，或还不确定</button>
      </article>
      <GuideTargetView v-else-if="!canPass" :snapshot="view" :target="target" :load-private-image="apiLoadTrialImage"
        :step-index="index" :phase="phase" :busy="busy" :checked-items="checked" mode="trial"
        @checked="items=>checked=items" @next-step="next" @prev-step="index=Math.max(0,index-1)"
        @open-handoff="choose('still_failing')" @choose-outcome="choose" @back="emit('cancel')"/>
      <div v-else class="lbox">
        <h2>{{ outcomeText }}</h2><p>{{ target.title }}</p>
        <p class="ldetail">{{ handoff?target.failure||'请店铺进一步核实。':target.steps[index]?.expected_result||target.summary }}</p>
        <small v-if="handoff">仅预览交接，未向店铺发送任何内容。</small>
      </div>
    </div>
  </div>
</template>
<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref, watch } from 'vue'
import GuideTargetView from '@shared/task-runner/GuideTargetView.vue'
import type { GuideOutcome, GuidePhase, SharedTaskSnapshot } from '@shared/task-runner/taskRunnerModel'
import { apiLoadTrialImage, apiRecordReleaseCheck, apiStartTrialSession } from '../../utils/api'
import { readableError, trialEvent, type PublicAnswer, type GuideTrial } from './guideIntake'
import { lookupKey } from './lookupStudio'
import LingMark from './LingMark.vue'
const props=defineProps<{productId:string,snapshotId:string,manifestDigest:string,trialCase:GuideTrial}>()
const emit=defineEmits<{recorded:[result:string],cancel:[],working:[value:boolean]}>()
const c=props.trialCase
const handoff=c.path_kind==='guide_handoff'||c.expected_terminal==='handoff'
const questionMode=c.path_kind==='guide_question'
const instructions=questionMode?'用买家的说法试问，确认'+(handoff?'缺少依据时只交给店铺。':'回答与本款指南相符。')
  :handoff?'从第一步选择还不能确认，检查能否顺利交给店铺。':'逐步核对说明，再选择符合预期或已看完。'
const outcomeText=handoff?'已到人工核实':questionMode?'已得到有依据的答复':'已确认查看结果'
const params={case_key:c.case_key,audience_key:c.audience_key,manifest_digest:props.manifestDigest}
const view=ref<SharedTaskSnapshot>()
const target=computed(()=>view.value?.directory?.targets.find(t=>t.item_id===c.task_id))
const answer=ref<PublicAnswer|string>()
const question=ref(c.question||'')
const checked=ref<string[]>([])
const index=ref(0)
const phase=ref<GuidePhase>('step')
const canPass=ref(false)
const session=ref('')
const reason=ref('')
const busy=ref(false)
watch(busy,value=>emit('working',value),{flush:'sync'})
onBeforeUnmount(()=>emit('working',false))
const error=ref('')
let visited=-1
async function act(fn:()=>Promise<void>){
  if(busy.value)return
  busy.value=true
  error.value=''
  try{await fn()}catch(e){
    canPass.value=false
    error.value=readableError(e)
  }finally{busy.value=false}
}
function start(){
  return act(async()=>{
    session.value=''
    view.value=undefined
    canPass.value=false
    checked.value=[]
    answer.value=undefined
    index.value=0
    visited=-1
    phase.value='step'
    const result=await apiStartTrialSession(props.productId,props.snapshotId,{...params,request_key:lookupKey()})
    view.value=result.trial_view as SharedTaskSnapshot
    if(!questionMode&&!target.value)throw new Error('当前目标已失效，请重新冻结本次内容。')
    if(!questionMode){
      if(Boolean(target.value?.prerequisite)!==Boolean(c.requires_safety_ack)){
        view.value=undefined
        throw new Error('本次检查与使用条件不一致，退出后请重新冻结。')
      }
      if(c.requires_safety_ack)phase.value='precheck'
    }
    session.value=result.session_id
  })
}
const send=(type:string,payload:object)=>trialEvent(props.productId,props.snapshotId,session.value,type,payload)
async function visit(){
  if(visited<index.value){
    const step=target.value!.steps[index.value]!
    await send('guide_step',{step_id:step.item_id})
    visited=index.value
  }
}
function next(){
  return act(async()=>{
    if(phase.value==='precheck'){
      await send('ack_safety',{})
      phase.value='step'
      return
    }
    await visit()
    if(index.value===target.value!.steps.length-1)phase.value='result'
    else index.value++
  })
}
function choose(outcome:GuideOutcome){
  return act(async()=>{
    if(phase.value==='precheck')throw new Error('前提未确认，不能进入操作。请记录问题或退出试走，核对资料。')
    if(outcome==='not_done'){phase.value='step';return}
    const isHandoff=outcome!=='match'
    if(isHandoff!==handoff)throw new Error('本次任务要验证另一条路径。'+instructions)
    await visit()
    const {item_id,rev}=target.value!
    const res=await send(isHandoff?'guide_handoff':'guide_finish',{item_id,rev})
    canPass.value=res.progress.can_pass
    if(!canPass.value)error.value='尚未走到本次要求的终点，请重新试走。'
  })
}
function ask(){
  return act(async()=>{
    answer.value=undefined
    canPass.value=false
    const res=await send('guide_ask',{question:question.value})
    answer.value=res.answer
    canPass.value=!!answer.value&&res.progress.can_pass
    if(!canPass.value)error.value='还没有到达预期结果，请检查试问和依据。'
  })
}
function record(result:'pass'|'fail'){
  if(!session.value||result==='pass'&&!canPass.value)return
  return act(async()=>{
    await apiRecordReleaseCheck(props.productId,props.snapshotId,{...params,request_key:lookupKey(),result,trial_session_id:session.value,
      executor_kind:'human_trial',observed:result==='pass'?{external_links_count:0}:{reason:reason.value}})
    emit('recorded',result)
  })
}
onMounted(start)
</script>
