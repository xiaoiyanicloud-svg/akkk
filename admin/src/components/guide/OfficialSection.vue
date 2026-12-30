<template>
  <article class="sheet public-section" aria-label="买家看到的内容" :aria-busy="busy">
    <div class="band row between">
      <b>买家看到的内容</b>
      <a v-if="previewUrl && published" class="plain" :href="previewUrl" target="_blank" rel="noopener">查看买家指南</a>
    </div>
    <div class="pad col">
      <p v-if="!published">{{ stopped ? '当前已停发或需核实版本。' : '尚未发布。核准和试用不会改变买家页面。' }}</p>
      <p v-else-if="product.read_mode !== 'v1'">已发布旧版。请从买家指南按硬件批次查看。</p>
      <template v-else>
        <p v-if="message" role="status">{{ message }}</p>
        <p v-else-if="busy" role="status">正在核对原入口与正式版本…</p>
        <template v-else-if="snapshot">
          <small>线上第 {{ snapshot.release_no }} 版 · {{ snapshot.locked_channel === 'AMAZON_PURE_SUPPORT' ? '亚马逊站内' : '直销' }} · 中文 · 整机通用</small>
          <p v-if="!targets.length">本栏暂无已公开的通用图文。其他适用范围请从买家指南核实。</p>
          <div v-if="targets.length > 1" class="row">
            <button v-for="t in targets" :key="t.item_id" class="cmd" :aria-pressed="current?.item_id===t.item_id"
              @click="load(t.item_id)">{{ t.title }}</button>
          </div>
          <template v-if="current">
            <div class="row between"><b>{{ current.title }}</b><small>第 {{ current.rev }} 稿 · {{ current.source }}</small></div>
            <div class="row">
              <button v-if="index>0" class="plain" @click="load(current.item_id,index-1)">上一屏</button>
              <small>买家画面 · 只读 · {{ index+1 }} / {{ screens.length }}</small>
              <button v-if="index+1<screens.length" class="plain" @click="load(current.item_id,index+1)">下一屏</button>
            </div>
            <div v-if="screen" class="buyer-preview" inert>
              <GuideTargetView :key="current.item_id+':'+index" mode="consumer" :snapshot="snapshot"
                :target="current" :step-index="screen.step" :phase="screen.phase" :clarified="!screen.question"/>
            </div>
          </template>
        </template>
        <div class="row">
          <button type="button" class="plain" :disabled="busy" @click="reload">重新核实</button>
          <button v-if="changed" class="cmd" @click="emit('refresh')">刷新产品状态</button>
        </div>
      </template>
    </div>
  </article>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import GuideTargetView from '@shared/task-runner/GuideTargetView.vue'
import type { GuideCategory, GuidePhase, SharedTaskSnapshot } from '@shared/task-runner/taskRunnerModel'
import type { WorkspaceProduct } from '../../types'

const props=defineProps<{product:WorkspaceProduct, category:GuideCategory, previewUrl?:string}>()
const emit=defineEmits<{refresh:[]}>()
const snapshot=ref<SharedTaskSnapshot>()
const busy=ref(false), message=ref(''), changed=ref(false)
const selected=ref(''), index=ref(0)
const published=computed(()=>['v1_published','legacy_published'].includes(props.product.official_status||''))
const stopped=computed(()=>['v1_suspended','v1_corrupted'].includes(props.product.official_status||''))
const targets=computed(()=>snapshot.value?.directory?.targets.filter(t=>t.category===props.category)||[])
const current=computed(()=>targets.value.find(t=>t.item_id===selected.value))
type Screen={phase:GuidePhase,step:number,question?:boolean}
const screens=computed(()=>{
  const t=current.value
  const result:Screen[]=[]
  if(!t?.steps.length)return result
  if(t.kind==='diagnose')result.push({step:0,phase:'step',question:true})
  if(t.prerequisite&&['action','diagnose'].includes(t.kind))result.push({step:0,phase:'precheck'})
  t.steps.forEach((_,i)=>{if(!i||t.kind!=='checklist')result.push({step:i,phase:'step'})})
  if(['action','diagnose'].includes(t.kind))result.push({step:t.steps.length-1,phase:'result'})
  return result
})
const screen=computed(()=>screens.value[index.value])

let active:AbortController|undefined
function clear(){
  active?.abort()
  active=undefined
  snapshot.value=undefined
  busy.value=false
  message.value=''
  changed.value=false
}
async function load(id='',page=0){
  clear()
  selected.value=id
  index.value=page
  if(props.product.official_status!=='v1_published'||document.hidden)return
  const p=props.product, channel=p.channels[0], entry=channel?.short_code
  if(!entry || !p.state_event_id){message.value='没有可核实的正式入口。请先核对发布记录。';return}
  const c=active=new AbortController()
  const timeout=window.setTimeout(()=>c.abort(),12000)
  busy.value=true
  try{
    const query=new URLSearchParams({entry,lang:'zh',variant:'default',pack:'default',spec:'default'})
    // 公开入口与买家同源读取，不携带负责人身份，也不产生扫码或完成事件。
    const response=await fetch('/api/h5/models/'+encodeURIComponent(p.id)+'/published?'+query,
      {signal:c.signal,credentials:'omit',cache:'no-store',redirect:'error'})
    if(active!==c)return
    if(!response.ok){
      if([403,404,409,410,423].includes(response.status)){
        changed.value=true
        message.value='入口、发布或授权状态已变化，已收起原画面。'
        return
      }
      throw new Error()
    }
    const view=await response.json() as SharedTaskSnapshot
    if(active!==c)return
    if(view.product_id!==p.id || view.event_id!==p.state_event_id || view.entry_code!==entry ||
        view.locked_channel!==channel.channel_compliance_profile || view.release_no!==p.release_no){
      changed.value=true
      message.value='当前入口或版本与工作台不同，请先刷新产品状态。'
      return
    }
    if(!view.scope_matched||view.needs_scope_selection||view.lang!=='zh'||
        [view.variant,view.pack,view.spec].some(v=>v!=='default')){
      message.value='此入口需先核对款式、包装、规格或语言，请从买家指南选择。'
      return
    }
    const list=view.directory?.targets.filter(t=>t.category===props.category)||[]
    if(id&&!list.some(t=>t.item_id===id)){
      message.value='本项已无法核实，请重新读取本栏。'
      selected.value=''
      return
    }
    selected.value=id||list[0]?.item_id||''
    snapshot.value=view
    if(index.value>=screens.value.length)index.value=0
  }catch{
    if(active===c)message.value='暂时无法核实正式内容，请检查网络后重试。'
  }finally{
    window.clearTimeout(timeout)
    if(active===c){busy.value=false;active=undefined}
  }
}
function reload(){if(!busy.value)void load(selected.value,index.value)}
function offline(){clear();message.value='网络已断开，已收起正式内容。请联网后重新核实。'}
function visibility(){if(document.hidden)clear();else reload()}
watch(()=>[props.product.id,props.product.state_event_id,props.product.official_status,props.category,
  props.product.channels[0]?.short_code,props.product.channels[0]?.channel_compliance_profile],()=>void load(),{immediate:true})
onMounted(()=>{
  window.addEventListener('focus',reload)
  window.addEventListener('offline',offline)
  document.addEventListener('visibilitychange',visibility)
})
onBeforeUnmount(()=>{
  clear()
  window.removeEventListener('focus',reload)
  window.removeEventListener('offline',offline)
  document.removeEventListener('visibilitychange',visibility)
})
</script>

<style scoped>
.public-section { overflow-wrap: anywhere }
.public-section .row { flex-wrap: wrap }
.public-section .buyer-preview { width: 100%; max-width: 390px; box-sizing: border-box; margin: 0 auto; padding: 14px; border: 1px solid #eaecf0; border-radius: 12px; overflow: hidden }
.public-section .cmd[aria-pressed="true"] { color: white; background: #111827 }
</style>
