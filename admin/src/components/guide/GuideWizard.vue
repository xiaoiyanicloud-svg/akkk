<template>
  <div class="product-frame ak-scroll" ref="frame">
    <div class="studio wizard"><main class="studio-page">
      <div class="row between">
        <button class="plain" :disabled="busy&&!reading||packet.uploading" @click="close"><ChevronLeft :size="15"/>产品工作台</button>
        <div class="row">
          <small>{{ probe?'仅根据当前正式版答复':signed?'已签发':'本次暂存 · 仅本店可见' }}</small>
          <button v-if="!probe&&!receiptKey&&!signed&&(saved||packet.selected.length)" :disabled="busy||packet.uploading" @click="forget">清除续办位置</button>
        </div>
      </div>
      <div class="row between">
        <h1>{{ probe?'模拟买家提问':signed?'已发布':product?'整理本款资料':'发布新产品' }}</h1>
        <small>{{ model.code?[model.brand,model.code,'中文'].filter(Boolean).join(' · '):'从已有资料开始' }}</small>
      </div>
      <GuideProgress v-if="!probe" :step="stage" intake/>
      <div v-if="message" role="status" class="ldetail active">{{ message }}</div>
      <div v-if="error" role="alert" class="warn row between">{{ error }}
        <button v-if="!ready" class="plain" :disabled="busy" @click="init">重新读取</button>
        <button v-else-if="intake&&!editing" class="plain" :disabled="busy" @click="recheck">重新核对原件与用途</button>
      </div>
      <template v-if="probe">
        <div class="lband"><LingMark/><div class="fill"><b>只看买家可见的内容</b><small>公开试问不记录试走，也不能用于签发。</small></div>
          <button v-if="signed" class="plain" @click="probe=false">查看回执</button></div>
        <GuideProbe v-if="productId" :product-id="productId" :event-id="publicEvent"/>
      </template>
      <template v-else-if="!ready"><p v-if="busy">正在核对资料和授权…</p></template>
      <GuideSign v-else-if="draft&&snapshotId" :draft="draft" :snapshot-id="snapshotId" :receipt-key="receiptKey"
        @pending="pending" @back="back" @stage="i=>stage=i" @top="top" @signed="finish" @probe="probe=true" @close="close"/>
      <GuideTargetEditor v-else-if="editing" :key="editing.key" :original="editing" :files="intake?.files||[]" :images="images"
        :urls="packet.urls" :latest="conflictHead?.targets.find(t=>t.key===editing?.key)" :busy="busy"
        @latest="adoptHead" @save="saveEdit" @cancel="editing=undefined;conflictHead=undefined;top()" @preview="preview"/>
      <div v-else-if="trace&&intake" class="lbox">
        <div class="row between"><h2>核对整理结果</h2><button class="plain" @click="trace=false">返回上一步</button></div>
        <div v-for="f in intake.files" :key="f.binding_id" class="col">
          <div class="row between"><b>{{ f.name }}</b>
            <small>{{ f.status==='image'?'图片 · 未识别技术事实':f.status==='unread'?'未读':f.lines.length+' 行可定位' }}</small>
          </div>
          <p v-if="f.reason" class="ldetail">{{ f.reason }}</p>
          <div class="lreading">
            <p v-for="l in f.lines" :key="l.line" class="ldetail">
              <small>{{ l.page?'第 '+l.page+' 页 · ':'' }}第 {{ l.line }} 行</small>　{{ l.text }}</p>
          </div>
          <button v-if="f.status==='unread'" class="plain" @click="adjust">补充清晰原件或粘贴原文</button>
        </div>
      </div>
      <IntakeFiles v-else-if="stage===1&&!intake" :packet="packet" :current="!!productId" :consent="consent" :busy="busy"
        @dirty="value=>unsubmitted=value" @purpose="(p,tags)=>act(()=>packet.changeGrant(p,tags))"
        :reading="reading" @error="s=>error=s" @consent="toggle" @cancel="cancel" @authorize="p=>act(()=>packet.authorize(p))" @close="close" @inspect="inspect"/>
      <template v-else-if="needChoice&&intake">
        <div class="lband"><LingMark :size="31"/><div class="fill"><b>小灵找到 {{ intake.models.length }} 个完整型号</b>
          <small>只需确认本次产品。其他款式暂不采用，之后可另建产品。</small></div></div>
        <div class="lpanel">
          <article class="lbox"><div class="row between"><h2>原件中的型号</h2><button class="plain" @click="trace=true">查看原文</button></div>
            <p v-for="m in intake.models" :key="m.code" class="ldetail active">{{ m.code }} · {{ origin(m.code) }}</p>
            <small>后缀不同可能改变操作方式。不能将不同型号合并。</small></article>
          <article class="lbox"><h2>这次发布哪一款？</h2>
            <button class="cmd" v-for="(m,i) in intake.models" :class="{main:i===0}" :key="m.code" :disabled="busy" @click="inspect(true,m.code)">
              只做 {{ m.code }}，排除 {{ intake.models.filter(t=>t.code!==m.code).map(t=>t.code).join('、') }}</button>
            <button class="plain" @click="close">还不确定，先暂存</button>
          </article>
        </div>
      </template>
      <template v-else>
        <div v-if="conflictHead" class="lbox">
          <h2>已有更新，输入仍保留</h2>
          <p>新稿与本次操作可能重叠。请核对两边依据，确认后再重新取用资料。</p>
          <div class="lpanel">
            <div>
              <b>正在整理</b>
              <p v-for="t in rows" :key="t.key" class="ldetail">
                {{ t.title }} · {{ intake?.files.find(f=>f.binding_id===t.binding_id)?.name }} 第 {{ t.line }} 行<br/>
                {{ t.steps.map(s=>s.instruction).join(' ') }}
              </p>
            </div>
            <div>
              <b>本店最新保存</b>
              <p v-for="t in conflictHead.targets" :key="t.item_id" class="ldetail active">
                {{ t.title }} · {{ t.source }} 第 {{ t.line }} 行<br/>
                {{ t.valid?t.excerpt:'依据已受限' }}
              </p>
            </div>
          </div>
          <button class="cmd" @click="recheck">保留所选原件，重新整理</button>
        </div>
        <template v-if="intake">
          <p v-for="notice in intake.notices" :key="notice" class="ldetail">{{ notice }}</p>
          <article v-if="unresolved" class="lbox">
            <h2>{{ unresolved.title }} · 同一范围有不同依据</h2>
            <small>请核对双方出处。只采用适用的原文，未确认可暂缓。</small>
            <button v-for="option in unresolved.options" :key="option" class="cmd" @click="resolve(option)">{{ option }}</button>
            <div class="row between"><button class="plain" @click="trace=true">查看原文</button>
              <button class="plain" @click="resolve()">暂缓这一项</button></div>
          </article>
        </template>
        <div class="lband">
          <LingMark :size="31"/><div class="fill"><b>{{ intake?'已整理好 '+model.code+' 的产品初稿':model.code+' 的产品私稿' }}</b>
            <small>{{ intake?'来自 '+intake.files.length+' 份资料。':'' }}{{ rows.length }} 项内容，未核实的事实暂不公开。</small>
          </div>
          <button v-if="intake" class="plain" @click="trace=true">核对整理结果</button>
          <button class="plain" @click="adjust">{{ intake?'调整资料':'新增资料' }}</button>
        </div>
        <div class="lpanel">
          <article class="lbox">
            <div class="row between"><h2>买家视角</h2><small>仅自己可见</small></div>
            <div class="row">
              <img v-if="device&&packet.urls[device]" class="lthumb" :src="packet.urls[device]" alt="产品图"/>
              <span class="fill"><h2>{{ model.code }} {{ model.name }}</h2><small>{{ model.brand }} · 中文</small></span>
            </div>
            <button v-for="t in rows" :key="t.key" class="lcell" :disabled="busy" @click="editing=t;top()">
              <span class="fill"><b>{{ t.title }}</b><small>{{ t.steps[0]?.instruction||t.summary }}</small>
                <small>{{ guideSections[t.category] }} · 原件第 {{ t.line }} 行</small></span>
              <ChevronRight :size="16"/>
            </button>
            <p v-if="!rows.length" class="ldetail">没有能直接采用的内容。可补充资料，或按原件手工整理。</p>
            <p v-else class="ldetail active">可展示{{ visible.join('、') }}。没有适用内容的栏目暂不显示。</p>
            <button class="plain" v-if="intake" @click="add">手动补一项</button>
            <template v-if="draft&&intake">
              <small>本次会影响 {{ draft.model_code }} 的以下内容，线上版在重新签发前保持不变。</small>
              <p class="ldetail">{{ rows.map(t=>t.title).join('、') }}</p>
            </template>
          </article>
          <article v-if="intake" class="lbox">
            <h2>需要你确认的内容</h2>
            <label v-if="!model.code||manualCode" class="field">完整型号<input v-model.trim="model.code" maxlength="80"/></label>
            <label v-if="!model.name||manualName" class="field">产品名称<input v-model.trim="model.name" maxlength="100"/></label>
            <label v-if="!model.brand||manualBrand" class="field">品牌<input v-model.trim="model.brand" maxlength="80"/></label>
            <label v-if="images.length" class="field">整机图
              <select v-model="device" @change="preview(device)"><option :value="undefined">暂不指定</option>
                <option v-for="p in images" :key="p.grant.binding_id" :value="p.grant.binding_id">{{ fileLabel(p) }}</option>
              </select>
            </label>
            <div v-for="c in sectionKeys" :key="c" class="lcell">
              <span class="fill"><b>{{ guideSections[c] }}</b><small>{{ by(c).map(t=>t.title).join('、')||'当前没有适用内容' }}</small></span>
              <button v-if="by(c).length" class="plain" @click="editing=by(c)[0];top()">看原文</button>
              <small v-else>暂不显示</small>
            </div>
            <button class="cmd main" :disabled="busy||!rows.length||!model.code||!model.name||!!unresolved||!!conflictHead" @click="adopt">
              {{ draft?'保存到已有产品私稿':'保存为产品私稿' }}</button>
            <button class="plain" :disabled="busy" @click="close">暂存原件，稍后建档</button>
          </article>
          <GuideReview v-else-if="draft" :draft="draft" :busy="busy" @freeze="freeze"/>
        </div>
      </template>
    </main></div>
  </div>
</template>
<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, reactive, ref, watch } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import { ChevronLeft, ChevronRight } from 'lucide-vue-next'
import type { WorkspaceProduct, PublicationDTO } from '../../types'
import GuideProbe from './GuideProbe.vue'
import { apiCreateCandidate, ApiError } from '../../utils/api'
import { lookupKey } from './lookupStudio'
import GuideProgress from './GuideProgress.vue'
import GuideReview from './GuideReview.vue'
import GuideTargetEditor from './GuideTargetEditor.vue'
import GuideSign from './GuideSign.vue'
import IntakeFiles from './IntakeFiles.vue'
import LingMark from './LingMark.vue'
import { fileLabel, useGuidePacket } from './useGuidePacket'
import {
  guideSections, sectionKeys, adoptIntake, getDraft, reviewDraft, editDraft, inspectIntake, readPending,
  writePending, pendingKey, replayKey, draftPayload, readableError, type DraftTarget, type Draft, type Review, type Intake,
  type IntakeRequest, type GuideModel, type WizardMode, type RecordTarget, type Section,
} from './guideIntake'
import './ling.css'
const props=defineProps<{mode:WizardMode,product?:WorkspaceProduct}>()
const emit=defineEmits<{close:[id?:string]}>()
const key=props.product?.id
const frame=ref<HTMLElement>()
const stage=ref(1)
const error=ref('')
const ready=ref(false)
const busy=ref(false)
const message=ref('')
const saved=readPending(key)
const productId=ref(key||saved?.product_id)
const intake=ref<Intake>()
const draft=ref<Draft>()
const editing=ref<DraftTarget>()
const conflictHead=ref<Draft>()
const snapshotId=ref('')
const signed=ref(false)
const unsubmitted=ref(false)
const changedPreview=ref(false)
const identity=pendingKey(key)
const receiptKey=ref('')
const probe=ref(props.mode==='probe')
const publicEvent=computed(()=>signed.value?draft.value?.state_event_id
  :props.product?.official_status==='v1_published'?props.product.state_event_id:undefined)
const consent=ref(false)
const trace=ref(false)
const reading=ref(false)
const manualCode=ref(false)
const manualName=ref(false)
const manualBrand=ref(false)
const model=ref<GuideModel>({code:'',name:'',brand:''})
const device=ref<string>()
const packet=reactive(useGuidePacket(()=>productId.value,changed))
const images=computed(()=>packet.images.filter(p=>!intake.value||packet.selected.includes(p.source.source_version_id)))
const rows=computed<DraftTarget[]>(()=>intake.value?.targets||draft.value?.targets||[])
const by=(s:Section)=>rows.value.filter(t=>t.category===s)
const visible=computed(()=>sectionKeys.filter(s=>by(s).length).map(s=>guideSections[s]))
const needChoice=computed(()=>intake.value&&!intake.value.selected&&intake.value.models.length>1)
const unresolved=computed(()=>intake.value?.conflicts[0])
const saveToken=replayKey(),reviewToken=replayKey(),freezeToken=replayKey()
let controller:AbortController|undefined
let alive=true
function top(){frame.value?.scrollTo(0,0)}
async function act(fn:()=>Promise<void>){
  if(busy.value)return
  busy.value=true
  error.value=''
  try{await fn()}catch(e){
    if(alive){error.value=readableError(e);top()}
  }finally{busy.value=false}
}
function persist(){
  if(!alive||identity!==pendingKey(key))return
  const stored=writePending(key,packet.selected.length||snapshotId.value?{
    sources:packet.selected,product_id:productId.value,snapshot_id:snapshotId.value||undefined,
    stage:snapshotId.value?'trial':stage.value===1?'files':'work',receipt_key:receiptKey.value||undefined,
  }:undefined)
  if(!stored)message.value='浏览器无法暂存位置，已收原件可从本店收件箱重新选择。'
}
function forget(){
  if(!window.confirm('只清除本次续办位置，已存入本店的原件与私稿会保留。确定退出吗？'))return
  writePending(key)
  emit('close',draft.value?.product_id)
}
const dirty=computed(()=>!!editing.value||unsubmitted.value||changedPreview.value)
const allowLeave=()=>!dirty.value||window.confirm('尚未保存到私稿的改写或未提交的文字会丢失，确定退出吗？')
function beforeUnload(e:BeforeUnloadEvent){
  if(!dirty.value&&!packet.uploading&&!busy.value)return
  e.preventDefault()
  e.returnValue=''
}
function close(){
  if(!allowLeave())return
  if(!probe.value&&!signed.value)persist()
  cancel()
  emit('close',draft.value?.product_id)
}
function setDraft(d:Draft){
  draft.value=d
  productId.value=d.product_id
  model.value={code:d.model_code,brand:d.brand,name:d.name,product_id:d.product_id}
  device.value=d.device_id
  preview(device.value)
}
async function preview(id?:string){
  const p=packet.images.find(p=>p.grant.binding_id===id)
  if(p)try{await packet.preview(p)}catch{error.value='图片无法读取，请检查原件和展示许可。'}
}
function init(){
  return act(async()=>{
    if(probe.value&&props.product){
      const p=props.product
      model.value={code:p.model_code,name:p.name_i18n.zh,brand:p.brand_name_i18n.zh}
    }else{
      if(productId.value)setDraft(await getDraft(productId.value))
      await packet.load()
      packet.restore(saved?.sources||[])
      await preview(device.value)
      if(draft.value&&saved?.snapshot_id){
        stage.value=3
        snapshotId.value=saved.snapshot_id
        receiptKey.value=saved.receipt_key||''
      }else if(draft.value&&props.mode!=='current'&&saved?.stage!=='files'){
        stage.value=2
      }
    }
    ready.value=true
  })
}
function cancel(){
  controller?.abort()
  controller=undefined
  consent.value=false
  reading.value=false
  if(alive)message.value='本次读取已取消，原件保留在本店收件箱。'
}
function toggle(value:boolean){
  consent.value=value
  if(!value&&reading.value)cancel()
}
function changed(){
  if(reading.value)cancel()
  consent.value=false
  intake.value=undefined
  error.value=''
  message.value=''
  persist()
}
function adjust(){
  if(changedPreview.value&&!allowLeave())return
  changedPreview.value=false
  stage.value=1
  conflictHead.value=undefined
  trace.value=false
  changed()
  top()
}
function recheck(){
  if(changedPreview.value&&!allowLeave())return
  return act(async()=>{
    changedPreview.value=false
    if(productId.value)setDraft(await getDraft(productId.value))
    await packet.load()
    packet.restore(packet.selected)
    adjust()
    message.value='资料与权限已更新。请核对本次选择并重新允许读取。'
  })
}
function origin(code:string){
  for(const file of intake.value?.files||[]){
    const line=file.lines.find(l=>l.text.split(/[|\t：:，。、\s]/).includes(code))
    if(line)return file.name+' 第 '+line.line+' 行 · '+line.text
  }
  return '查看原件核对完整型号'
}
let lastRequest:IntakeRequest
function inspect(allowed:boolean,code?:string){
  if(allowed&&!consent.value)return
  if(unsubmitted.value&&!window.confirm('粘贴文字还未加入资料，本次不使用这段文字吗？'))return
  return act(async()=>{
    const signal=(controller=new AbortController()).signal
    reading.value=true
    lastRequest={consent:allowed,bindings:packet.selection.map(({grant:g})=>({binding_id:g.binding_id,grant_rev:g.grant_rev})),model_code:code||draft.value?.model_code}
    try{
      const d=await inspectIntake(lastRequest,signal)
      if(signal.aborted)return
      const choice=d.models.find(t=>t.code===(d.selected||code))||(d.models.length===1?d.models[0]:undefined)
      if(choice?.product_id&&!draft.value)setDraft(await getDraft(choice.product_id))
      if(signal.aborted)return
      if(choice&&draft.value&&choice.code!==draft.value.model_code)throw new Error('原件型号与正在整理的产品不一致，请更换资料或另建产品。')
      model.value=choice||model.value
      manualCode.value=!model.value.code
      manualName.value=!model.value.name
      manualBrand.value=!model.value.brand
      intake.value=d
      unsubmitted.value=false
      stage.value=needChoice.value?1:2
      message.value=code?'只保留 '+code+' 的依据，其他款式已排除。':''
      device.value=images.value.find(p=>p.grant.binding_id===device.value)?.grant.binding_id
      await preview(device.value)
      top()
    }catch(e){if(!signal.aborted)throw e}
    finally{reading.value=false;controller=undefined}
  })
}
function resolve(option?:string){
  if(!intake.value||!unresolved.value)return
  const c=unresolved.value
  intake.value.targets=intake.value.targets.filter(t=>t.title!==c.title||!!option&&option.includes(t.steps[0]?.instruction||t.summary))
  intake.value.conflicts.shift()
}
function add(){
  const f=intake.value?.files.find(f=>f.status!=='image')
  if(!f){error.value='请先选择一份文字原件。';top();return}
  editing.value={
    key:lookupKey(),binding_id:f.binding_id,line:f.lines[0]?.line||1,category:'use',kind:'action',scope:'product',
    title:'',summary:'',prerequisite:'',aliases:[],failure:'',steps:[{title:'',instruction:'',expected_result:''}],
  }
  top()
}
function adoptHead(){
  if(conflictHead.value)setDraft(conflictHead.value)
  editing.value=undefined
  conflictHead.value=undefined
  top()
}
function saveEdit(target:DraftTarget){
  return act(async()=>{
    if(intake.value){
      const list=intake.value.targets
      const index=list.findIndex(t=>t.key===target.key)
      if(index===-1)list.push(target)
      else list[index]=target
      changedPreview.value=true
    }else if(draft.value){
      const d=draft.value
      try{
        setDraft(await editDraft(d.product_id,target,d.revision,saveToken({revision:d.revision,target})))
        message.value='已保存新修订。请重新核准并试走，线上内容仍按已发布版提供。'
      }catch(e){
        if(e instanceof ApiError&&e.status===409)conflictHead.value=await getDraft(d.product_id)
        throw e
      }
    }
    editing.value=undefined
    top()
  })
}
function adopt(){
  return act(async()=>{
    const d=intake.value!
    const body={...lastRequest,digest:d.digest,model_code:model.value.code,name:model.value.name,brand:model.value.brand,
      targets:d.targets.map(draftPayload),product_id:productId.value,expected_revision:draft.value?.revision,device_id:device.value}
    try{
      setDraft(await adoptIntake({...body,request_key:saveToken(body)}))
    }catch(e){
      if(draft.value&&e instanceof ApiError&&e.status===409){
        const current=await getDraft(draft.value.product_id)
        if(current.revision!==draft.value.revision)conflictHead.value=current
      }
      throw e
    }
    intake.value=undefined
    changedPreview.value=false
    consent.value=false
    message.value='已保存到本店私稿，请展开核对每项的原文和答复。'
    persist()
    top()
  })
}
function freeze(items:RecordTarget[],reviews:Review[]){
  return act(async()=>{
    let d=draft.value!
    if(reviews.length){
      d=await reviewDraft(d.product_id,reviews,reviewToken({reviews}))
      setDraft(d)
      message.value='已按职责登记本次核准。'
    }
    if(!items.length)return
    const selected_items=items.map(t=>{
      const current=d.targets.find(r=>r.item_id===t.item_id&&r.rev===t.rev)
      if(!current?.approved||!current.valid)throw new Error('本次核准范围已改变，请对照新稿重新选择。')
      return {item_id:t.item_id,rev:t.rev,audience_keys:d.audience_keys}
    })
    const body={base_event_id:d.state_event_id,retain_from_base:true,selected_items}
    const result=await apiCreateCandidate(d.product_id,{...body,request_key:freezeToken({...body,revision:d.revision})})
    snapshotId.value=result.snapshot.snapshot_id
    stage.value=3
    message.value=''
    persist()
    top()
  })
}
function pending(value:string){receiptKey.value=value;persist()}
function back(){
  return act(async()=>{
    setDraft(await getDraft(productId.value!))
    snapshotId.value=''
    receiptKey.value=''
    stage.value=2
    persist()
    top()
  })
}
function finish(receipt:PublicationDTO){
  signed.value=true
  draft.value!.state_event_id=receipt.event_id
  writePending(key)
  if(productId.value!==key)writePending(productId.value)
  stage.value=5
  top()
}
watch(()=>pendingKey(key),value=>{
  if(value===identity)return
  alive=false
  cancel()
  emit('close')
})
onBeforeRouteLeave(allowLeave)
onMounted(()=>{window.addEventListener('beforeunload',beforeUnload);void init()})
onBeforeUnmount(()=>{alive=false;cancel();window.removeEventListener('beforeunload',beforeUnload)})
</script>
