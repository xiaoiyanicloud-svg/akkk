<template>
  <div class="lpanel">
    <article class="lbox">
      <div class="row between"><h2>核对原文</h2>
        <button type="button" class="plain" :disabled="busy" @click="emit('cancel')">回到初稿</button></div>
      <b>{{ evidence?.source||file?.name||'选择原文位置' }} · 第 {{ form.line }} 行</b>
      <small>{{ guideSections[form.category] }} · {{ kinds[form.kind] }} · 第 {{ idx + 1 }} / {{ form.steps.length }} 步</small>
      <template v-if="photo&&urls[photo]">
        <div class="lmedia"><img :src="urls[photo]" alt="对应展示图，点击图中位置进行标记" @click="locate"/>
          <i v-if="step?.x!=null&&step.y!=null" :style="{top:step.y+'%',left:step.x+'%'}"></i>
        </div>
        <small v-if="replacing">旧热点和用途已清除。先存为私稿，再打开新稿标记部件、选择用途。</small>
        <small v-else>点选图中位置可标出部件。图上位置仅对应当前一步。</small>
      </template>
      <template v-if="!evidence">
        <label class="field">依据
          <select v-model="form.binding_id" :disabled="locked" @change="form.line=file?.lines[0]?.line||1">
            <option v-for="f in files.filter(f=>f.status==='read')" :key="f.binding_id" :value="f.binding_id">{{ f.name }}</option>
          </select>
        </label>
        <label v-if="!file?.lines.length" class="field">原件行号<input type="number" min="1" v-model.number="form.line"/></label>
        <div v-else class="lreading" ref="reading">
          <button type="button" v-for="l in file.lines" :key="l.line" :disabled="locked" :class="{active:l.line===form.line}" @click="form.line=l.line">
            <small>{{ l.position||(l.page?'第 '+l.page+' 页 · ':'')+'第 '+l.line+' 行' }}</small><br/>{{ l.text }}</button>
        </div>
      </template>
      <template v-else>
        <button type="button" class="plain" :disabled="busy||!!latest" @click="emit('replace')">更换本项依据</button>
        <small v-for="r in evidence.context" :key="r.line">{{ r.label }} · 第 {{ r.line }} 行　{{ r.text }}</small>
        <p class="ldetail">{{ evidence.excerpt||'原件受限，请返回检查授权。' }}</p>
      </template>
    </article>
    <form class="lbox" @submit.prevent="save()">
      <div class="row between"><h2>买家视角</h2><small>私有预览 · 未发布</small></div>
      <div v-if="step" class="buyer-preview" inert>
        <GuideTargetView mode="preview" :snapshot="{}" :target="buyer" :step-index="idx"
          :phase="phase" :preview-url="previewUrl"/>
      </div>
      <div v-if="form.kind==='action'||form.kind==='diagnose'" class="row">
        <button type="button" class="plain" @click="phase=phase==='step'?'result':'step'">{{ phase==='step'?'预览结果反馈':'返回步骤预览' }}</button>
      </div>
      <small>{{ form.visibility.length ? '拟公开，待厂家核准及发布' : '仅内部，买家不可见' }}</small>
      <p v-if="latest" class="warn">有更新 · 当前第 {{ latest.rev }} 稿</p>
      <template v-if="latest">
        <h2>{{ latest.title }}</h2>
        <p class="ldetail" v-for="s in latest.steps" :key="s.title">{{ s.instruction }}</p>
        <button type="button" class="cmd" @click="emit('latest')">放弃本地输入，采用最新稿</button>
      </template>

      <h2 class="row"><LingMark/>核对本项内容和用途</h2>
      <fieldset class="col" :disabled="busy||!!latest||replacing">
        <legend>本稿用途 · {{ visibilityLabel(form.visibility) }}</legend>
        <label class="lradio"><input type="checkbox" :checked="form.visibility.length>0"
          @change="form.visibility=visibilityChange(form.visibility,'public',$event)"/>允许买家查看</label>
        <label class="lradio"><input type="checkbox" :checked="form.visibility.length===2" :disabled="!form.visibility.length"
          @change="form.visibility=visibilityChange(form.visibility,'assistant',$event)"/>允许小灵引用已核准内容</label>
        <small v-if="evidence">第 {{ evidence.rev }} 稿为「{{ visibilityLabel(evidence.visibility) }}」。存回后须重新核准。改为内部不会下线已发布内容，紧急停用请暂停发布或撤回原核准。</small>
        <small v-else>更换依据、栏目、适用范围或图片后，请重新选择用途。原件不会对外发送。</small>
      </fieldset>
      <label v-if="titleOptions.length" class="field">标题
        <select v-model="form.title" @change="syncTitle"><option v-for="title in titleOptions" :key="title">{{ title }}</option></select>
      </label>
      <label v-else class="field">标题 · 从原文中选取<input v-model.trim="form.title" @change="syncTitle" required maxlength="90"/></label>
      <div class="row">
        <small>保留原文名称，核准前可选用已核实的页码。</small>
        <button type="button" class="plain" @click="reset">撤销改写</button>
      </div>
      <label v-if="nextTargets.length||form.related||evidence?.related_stale" class="field">后续指南
        <select v-model="form.related" @change="form.visibility=[]">
          <option :value="undefined">不关联</option>
          <option v-for="t in nextTargets" :key="t.key" :value="t.key">{{ guideSections[t.category] }} · {{ t.title }}</option>
        </select>
        <small v-if="evidence?.related_stale">原关联已有变化，请重新选择。未选择会取消原关联。</small>
        <small v-else>仅引导到同款的已核准内容，进入后仍须确认操作前提。</small>
      </label>
      <details :open="!original.title">
        <summary>所属栏目和用途</summary>
        <div class="col">
          <select aria-label="所属栏目" v-model="form.category" :disabled="locked" @change="form.kind=form.category==='manual'?'reference':'action'"><option v-for="s in sectionKeys" :key="s" :value="s" :disabled="!locked&&s==='fault'">{{ guideSections[s] }}</option></select>
          <small>指南类型 · {{ kinds[form.kind] }}</small>
          <select aria-label="适用范围" v-model="form.scope" :disabled="locked"><option value="product">整机</option><option value="accessory">配件</option></select>
          <label class="field">简述<input readonly :value="form.summary"/></label>
          <label class="field">适用条件<input v-model.trim="form.prerequisite"/></label>
          <label class="field">常用说法，用顿号隔开<input v-model="aliases"/></label>
        </div>
      </details>
      <div v-if="form.steps.length>1" class="row">
        <button v-for="(_,i) in form.steps" type="button" class="cmd" :key="i" :class="{main:idx===i}" @click="idx=i">第 {{ i+1 }} 步</button>
      </div>
      <template v-if="step">
        <label class="field">步骤名称<input readonly :value="step.title" /></label>
        <label class="field">操作或说明<textarea readonly :value="step.instruction" rows="3" required/></label>
        <label class="field">如何核对结果<input readonly :value="step.expected_result"/></label>
        <details open>
          <summary>展示图、错图对照与常见疑问</summary>
          <div class="col">
            <label v-if="!evidence||form.kind==='diagram'" class="field">本项展示图<select v-model="form.photo_id" @change="clearPoints">
              <option v-if="!evidence?.photo_id" :value="undefined">不用图片</option><option v-for="p in images" :key="p.grant.binding_id" :value="p.grant.binding_id">{{ fileLabel(p) }}</option>
            </select></label>
            <small v-else>{{ form.photo_id?'本项沿用已核对的展示图。':'本项没有展示图。' }}更换图片请重新交资料。</small>
            <div v-if="!evidence||form.kind==='diagram'" class="col" style="padding:10px;border:1px dashed #a3bcff;border-radius:8px;background:#f9fafb">
              <input ref="stepImgInput" hidden style="display:none" type="file" accept="image/png,image/jpeg,image/webp" @change="onUpload($event, 'photo')"/>
              <input ref="wrongImgInput" hidden style="display:none" type="file" accept="image/png,image/jpeg,image/webp" @change="onUpload($event, 'wrong')"/>
              <label class="lradio"><input type="checkbox" v-model="allowUploadDisplay"/>允许制作展示副本用于买家指南</label>
              <div class="row" style="flex-wrap:wrap">
                <button type="button" class="plain" :disabled="busy||!allowUploadDisplay" @click="stepImgInput?.click()">上传新图并设为展示图</button>
                <button v-if="form.kind==='action'&&form.photo_id&&!evidence" type="button" class="plain" :disabled="busy||!allowUploadDisplay" @click="wrongImgInput?.click()">上传错误示例图</button>
              </div>
              <small v-if="uploadNote">{{ uploadNote }}</small>
            </div>
            <label class="field" v-if="form.kind==='action'&&form.photo_id&&!evidence">错误示例 · 对照当前步骤
              <select v-model="form.wrong_id" @change="chooseWrong">
                <option :value="undefined">不作对照</option>
                <option v-for="p in images.filter(p=>p.grant.binding_id!==form.photo_id)"
                  :key="p.grant.binding_id" :value="p.grant.binding_id">{{ fileLabel(p) }}</option>
              </select>
            </label>
            <div v-if="form.wrong_id" class="ldetail">第 {{ (form.wrong_step??0)+1 }} 步 · 错误示例
              <img v-if="urls[form.wrong_id]" :src="urls[form.wrong_id]" alt="错误示例核对图"/>
            </div>
            <label class="field">位置说明<input v-model.trim="step.location"/></label>
            <label class="field">常见问题<input v-model.trim="step.help_question"/></label>
            <label class="lradio"><input type="checkbox" :checked="!!step.help_text" @change="step.help_text=step.help_text?'':step.instruction"/>用本步原文答复</label>
          </div>
        </details>
      </template>
      <small>动作和结果沿用原文。带连续序号的操作按原件顺序展示。</small>
      <label class="lradio"><input type="checkbox" v-model="form.failure" true-value="不能确认时请保留现状，联系原店铺核实。" false-value=""/>无法确认时引导联系原店铺</label>
      <p v-if="validation" class="warn" role="alert">{{ validation }}</p>
      <small>保留原文的型号后缀、数值、单位和方向。修改事实请先补齐依据，修改私稿后需重新核准和试走。</small>
      <small v-if="!evidence&&!canAdopt">请先回到初稿核对型号、名称、品牌与资料冲突。</small>
      <button v-if="!evidence" class="cmd main" type="button" :disabled="busy||!canAdopt" @click="save(true)">只保存这一项到私稿</button>
      <button class="cmd" :class="{main:evidence}" :disabled="busy||!!latest">存回初稿</button>
    </form>
  </div>
</template>
<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { draftPayload, guideSections, sectionKeys, visibilityChange, visibilityLabel, type DraftTarget, type RecordTarget, type SourceFile, type Packet } from './guideIntake'
import { fileLabel } from './useGuidePacket'
import LingMark from './LingMark.vue'
import GuideTargetView from '@shared/task-runner/GuideTargetView.vue'
import type { GuideTarget } from '@shared/task-runner/taskRunnerModel'
const props=defineProps<{original:DraftTarget,targets:DraftTarget[],files:SourceFile[],images:Packet[],busy:boolean,canAdopt:boolean,latest?:RecordTarget,urls:Record<string,string>}>()
const emit=defineEmits<{save:[target:DraftTarget],adopt:[target:DraftTarget],cancel:[],latest:[],replace:[],preview:[id:string],uploadImage:[file:File,slot:'photo'|'wrong',done:(bindingId?:string)=>void]}>()
const stepImgInput=ref<HTMLInputElement>()
const wrongImgInput=ref<HTMLInputElement>()
const allowUploadDisplay=ref(false)
const uploadNote=ref('')
function onUpload(e:Event,slot:'photo'|'wrong'){
  const input=e.target as HTMLInputElement
  const file=input.files?.[0]
  input.value=''
  if(!file||!allowUploadDisplay.value)return
  uploadNote.value='正在上传并授权展示…'
  const index=idx.value
  emit('uploadImage',file,slot,(bindingId?:string)=>{
    if(!bindingId){uploadNote.value='图片未采用，编辑中的正文已保留。请核对上方提示。';return}
    allowUploadDisplay.value=false
    if(slot==='photo'){clearPoints();form.value.photo_id=bindingId}
    else{form.value.wrong_id=bindingId;form.value.wrong_step=index}
    form.value.visibility=[]
    emit('preview',bindingId)
    uploadNote.value='已上传并选用，请重新核对用途。'
  })
}
const kinds={action:'操作',checklist:'清单',professional:'专业人员处理',diagram:'图解',reference:'资料查阅',diagnose:'故障排查'}
const evidence=computed(()=>'item_id' in props.original?props.original as RecordTarget:undefined)
function initialForm(){
  const value=draftPayload(props.original)
  if(evidence.value?.related_stale){value.related=undefined;value.visibility=[]}
  return value
}
const form=ref(initialForm())
const replacing=computed(()=>!!evidence.value&&form.value.photo_id!==props.original.photo_id)
const nextTargets=computed(()=>props.targets.filter(t=>{
  const src=form.value
  if(src.key===t.key||src.scope!=='product'||t.scope!=='product')return false
  if(src.category==='install'&&src.kind==='checklist')return t.category==='install'&&t.kind==='professional'
  return (src.category==='install'&&src.kind==='professional'||src.category==='manual'&&['diagram','reference'].includes(src.kind)
    ||src.category==='fault'&&src.kind==='diagnose')&&t.category==='use'&&t.kind==='action'
}))
const aliases=ref(form.value.aliases.join('、'))
const file=computed(()=>props.files.find(f=>f.binding_id===form.value.binding_id))
const idx=ref(0)
const step=computed(()=>form.value.steps[idx.value])
const locked=computed(()=>!!props.original.title)
const titleOptions=computed(()=>evidence.value?.titles|| (locked.value?[props.original.title]:[]))
const originalText=computed(()=>evidence.value?.excerpt||file.value?.lines.find(l=>l.line===form.value.line)?.text.trim()||'')
const validation=ref('')
function syncTitle(){
  if(form.value.kind!=='checklist')form.value.steps.forEach(s=>s.title=form.value.title)
}
watch(originalText,text=>{
  if(locked.value||!step.value)return
  form.value.summary=step.value.instruction=text
  step.value.expected_result=''
  step.value.title=form.value.title=''
  validation.value=''
},{immediate:true})
const photo=computed(()=>form.value.photo_id)
const phase=ref<'step'|'result'>('step')
watch(idx,()=>{phase.value='step'})
const previewUrl=computed(()=>photo.value?props.urls[photo.value]:undefined)
const buyer=computed<GuideTarget>(()=>({
  ...form.value,item_id:form.value.key,rev:evidence.value?.rev||0,recordable:false,
  source:'厂家资料 · 第 '+form.value.line+' 行',guidance:props.original.guidance,photo_url:previewUrl.value,
  steps:form.value.steps.map((s,i)=>({...s,item_id:form.value.key+'-'+i})),
}))
const reading=ref<HTMLElement>()
watch(()=>[form.value.binding_id,form.value.line,form.value.category,form.value.scope,form.value.photo_id],
  ()=>{form.value.visibility=[]},{flush:'sync'})
function clearPoints(){
  for(const s of form.value.steps)s.x=s.y=undefined
  form.value.wrong_id=form.value.wrong_step=undefined
}
function chooseWrong(){
  form.value.visibility=[]
  form.value.wrong_step=form.value.wrong_id?idx.value:undefined
  if(form.value.wrong_id)emit('preview',form.value.wrong_id)
}
watch(photo,id=>{if(id)emit('preview',id)},{immediate:true})
onMounted(()=>reading.value?.querySelector('.active')?.scrollIntoView({block:'nearest'}))
function reset(){
  form.value=initialForm()
  aliases.value=form.value.aliases.join('、')
  idx.value=0
}
function locate(e:MouseEvent){
  if(!step.value||replacing.value)return
  const r=(e.target as HTMLImageElement).getBoundingClientRect()
  step.value.x=Math.round(100*(e.clientX-r.left)/r.width)
  step.value.y=Math.round(100*(e.clientY-r.top)/r.height)
}
function save(single=false){
  if(props.busy||props.latest||(single&&!props.canAdopt))return
  const target=draftPayload(form.value)
  target.aliases=aliases.value.split(/[、,，]/).map(s=>s.trim()).filter(Boolean)
  const text=originalText.value
  if(!text||!target.title||(!locked.value&&(!text.includes(target.title)||/[|｜\t]/.test(text)))){
    validation.value='手工整理请选择完整正文行，标题须来自该行。带栏目的表格请返回原件整理。'
    return
  }
  if(!locked.value&&text.length>500){validation.value='这一行超过 500 字符，请保留上下文分段后重新交资料。';return}
  if([target.prerequisite,...target.aliases,step.value?.location].some(v=>v&&!text.includes(v))){
    validation.value='适用条件、常用说法和位置说明须能在本行原文中逐字核对。'
    return
  }
  validation.value=''
  target.steps.forEach(s=>{s.title ||= target.title})
  target.summary ||= target.steps[0]?.instruction||target.title
  if(single)emit('adopt',target)
  else emit('save',target)
}
</script>
<style scoped>
.buyer-preview{padding:14px;background:#f5f6f8;border-radius:14px;min-width:0;overflow-wrap:anywhere}
</style>
