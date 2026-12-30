<template>
  <form class="lbox" @submit.prevent="ask()">
    <div v-if="eventId" class="row">
      <select v-model="entry" aria-label="试问入口" @change="clearAnswer" :disabled="busy">
        <option disabled value="">选择正式入口</option>
        <option v-for="e in entries" :key="e.entry_id" :value="e.token_key">{{ e.kind==='primary' ? '机身主码' : e.kind==='channel_entry' ? '客服入口' : '历史别名' }} · {{ e.token_key }} · {{ !e.channel_limit ? '随产品渠道' : e.channel_limit==='AMAZON_PURE_SUPPORT' ? '亚马逊站内' : e.channel_limit==='STANDARD_DIRECT' ? '直销' : '渠道待核' }}</option>
      </select>
      <select v-model="lang" aria-label="试问语言" @change="clearAnswer" :disabled="busy">
        <option disabled value="">选择语言</option><option value="zh">中文</option><option value="en">English</option><option value="de">Deutsch</option>
      </select>
    </div>
    <template v-if="answer">
      <p class="lturn">{{ query }}</p>
      <p>{{ answer.answer }}</p>
      <div v-if="answer.facts?.variant||answer.facts?.marking" class="row">
        <span v-if="answer.facts?.variant" class="status">{{ answer.facts.variant }}面板</span>
        <span v-if="answer.facts?.marking" class="status">外盒 {{ answer.facts.marking }}</span>
      </div>
      <div v-if="answer.missing==='variant'" class="row">
        <button v-for="panel in panels" :key="panel.variant" type="button" class="cmd" :disabled="!photo(panel)"
          @click="ask({...answer.facts,variant:panel.variant})">
          <img v-if="photo(panel)" :src="photo(panel)" alt="" class="lthumb"/>
          <span>{{ panel.variant }}</span>
        </button>
      </div>
      <div v-else-if="answer.missing==='attempted'" class="row">
        <button type="button" class="cmd" @click="ask({attempted:true})">已查过，仍未解决</button>
        <button type="button" class="cmd" @click="ask({attempted:false})">还没查过</button>
      </div>
      <div v-else-if="answer.result==='confirm'" class="row">
        <img v-if="selected&&photo(selected)" :src="photo(selected)" :alt="selected.label" class="lthumb"/>
        <button type="button" class="cmd" :disabled="!!answer.facts?.variant&&(!selected||!photo(selected))" @click="ask(answer.facts,true)">已核实，继续</button>
        <button type="button" class="plain" @click="clearAnswer">更正描述</button>
      </div>
      <button v-if="panels.some(failed)" type="button" class="plain" @click="retry">正式图片未加载，重新读取</button>
      <div v-if="answer.citation" class="ldetail"><b>{{ answer.citation.title }}</b><br/>{{ answer.citation.text }}</div>
      <small v-else-if="answer.result==='handoff'">交给店铺核实，不提供未经确认的结论。</small>
    </template>
    <div v-if="error" role="alert" class="warn">{{ error }}</div>
    <label class="field">换个说法试问<input v-model.trim="query" @input="clearAnswer" placeholder="输入买家可能会问的问题" maxlength="500"/></label>
    <button v-if="eventId" class="cmd main" :disabled="busy||!query||!entry||!lang">问小灵</button>
    <p v-else class="ldetail">本款没有可用的正式版。请从产品初稿进入私有试走。</p>
  </form>
</template>
<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from 'vue'
import { apiListProductEntries } from '../../utils/api'
import type { ProductEntryDTO } from '../../types'
import { isGuideHazard } from '@shared/task-runner/guideSafety'
import type { GuideFacts, GuidePanel } from '@shared/task-runner/taskRunnerModel'
import { usePanelPictures } from '@shared/task-runner/usePanelPictures'
import { askOfficial, readOfficial, readableError, type PublicAnswer } from './guideIntake'
const props=defineProps<{productId:string,eventId?:string|null}>()
const answer=ref<PublicAnswer>()
const query=ref('')
const busy=ref(false)
const error=ref('')
const panels=ref<GuidePanel[]>([])
const selected=computed(()=>panels.value.find(p=>p.variant===answer.value?.facts?.variant))
const {photo,retry,failed}=usePanelPictures(()=>panels.value,false)
const entries=ref<ProductEntryDTO[]>([])
const entry=ref('')
const lang=ref<''|'zh'|'en'|'de'>('')
let turn=0
watch(()=>[props.productId,props.eventId],async(_,__,cleanup)=>{
  let active=true
  cleanup(()=>{active=false})
  clearAnswer()
  entries.value=[]
  entry.value=lang.value=''
  if(!props.eventId)return
  try{
    const {items}=await apiListProductEntries(props.productId)
    if(active)entries.value=items.filter(e=>e.status==='active'&&e.product_id===props.productId)
  }catch{if(active)error.value='无法核实正式入口，请重新打开。'}
},{immediate:true})
function clearAnswer(){
  turn++
  answer.value=undefined
  panels.value=[]
  error.value=''
}
async function ask(facts?:GuideFacts,confirmed=false){
  if(busy.value||!props.eventId||!query.value||!entry.value||!lang.value)return
  if(isGuideHazard(query.value)){clearAnswer();error.value='请先停止操作，联系专业人员。';return}
  clearAnswer()
  busy.value=true
  const revision=turn
  const stale='正式版已更换，请返回工作台重新核实。'
  try{
    const res=await askOfficial(props.productId,props.eventId,entry.value,lang.value,query.value,facts,confirmed)
    if(revision!==turn)return
    if(res.event_id&&res.event_id!==props.eventId)throw new Error(stale)
    if(res.missing==='variant'||res.result==='confirm'&&res.facts?.variant){
      const scope=await readOfficial(props.productId,entry.value,lang.value)
      if(revision!==turn)return
      if(scope.event_id!==props.eventId||scope.entry_code!==entry.value||scope.lang!==lang.value)throw new Error(stale)
      panels.value=scope.lookup?.panels.filter(p=>res.options?.includes(p.variant))||[]
      if(!panels.value.length)throw new Error('没有可核实的正式图片，请交店铺确认。')
    }
    answer.value=res
  }catch(e){
    if(revision===turn)error.value=readableError(e)
  }finally{busy.value=false}
}
onBeforeUnmount(()=>{turn++})
</script>
