<template>
  <div class="lpanel">
    <article class="lbox">
      <div class="row between"><h2>{{ evidence?.source||file?.name||'选择原文位置' }} · 第 {{ form.line }} 行</h2>
        <button class="plain" @click="emit('cancel')">回到初稿</button></div>
      <template v-if="!evidence">
        <label class="field">依据
          <select v-model="form.binding_id" @change="form.line=file?.lines[0]?.line||1">
            <option v-for="f in files" :key="f.binding_id" :value="f.binding_id">{{ f.name }}</option>
          </select>
        </label>
        <label v-if="!file?.lines.length" class="field">原件行号<input type="number" min="1" v-model.number="form.line"/></label>
        <div v-else class="lreading" ref="reading">
          <button v-for="l in file.lines" :key="l.line" :class="{active:l.line===form.line}" @click="form.line=l.line">
            <small>{{ l.page?'第 '+l.page+' 页 · ':'' }}第 {{ l.line }} 行</small><br/>{{ l.text }}</button>
        </div>
      </template>
      <p v-else class="ldetail">{{ evidence.excerpt||'原件受限，请返回检查授权。' }}</p>
      <template v-if="photo&&urls[photo]">
        <div class="lmedia"><img :src="urls[photo]" alt="对应展示图，点击图中位置进行标记" @click="locate"/>
          <i v-if="step?.x!=null&&step.y!=null" :style="{top:step.y+'%',left:step.x+'%'}"></i>
        </div>
        <small>点选图中位置可标出部件。图上位置仅对应当前一步。</small>
      </template>
      <p v-if="latest" class="warn">有更新 · 当前第 {{ latest.rev }} 稿</p>
      <template v-if="latest">
        <h2>{{ latest.title }}</h2>
        <p class="ldetail" v-for="s in latest.steps" :key="s.title">{{ s.instruction }}</p>
        <button class="cmd" @click="emit('latest')">放弃本地输入，采用最新稿</button>
      </template>
    </article>
    <form class="lbox" @submit.prevent="save">
      <h2 class="row"><LingMark/>核对买家看到的内容</h2>
      <label class="field">标题<input v-model.trim="form.title" required maxlength="90"/></label>
      <div class="row">
        <button type="button" class="plain" @click="form.title=form.title.replace(/^(请问|请先|请您|如何|怎样|关于)/,'').replace(/[。？?！!]$/,'').trim()||original.title">小灵帮我精简</button>
        <button type="button" class="plain" @click="reset">撤销改写</button>
      </div>
      <details :open="!original.title">
        <summary>所属栏目和用途</summary>
        <div class="col">
          <select aria-label="所属栏目" v-model="form.category"><option v-for="s in sectionKeys" :key="s" :value="s">{{ guideSections[s] }}</option></select>
          <select aria-label="指南类型" v-model="form.kind"><option v-for="(name,k) in kinds" :key="k" :value="k">{{ name }}</option></select>
          <select aria-label="适用范围" v-model="form.scope"><option value="product">整机</option><option value="accessory">配件</option></select>
          <label class="field">简述<input v-model.trim="form.summary"/></label>
          <label class="field">适用条件<input v-model.trim="form.prerequisite"/></label>
          <label class="field">常用说法，用顿号隔开<input v-model="aliases"/></label>
        </div>
      </details>
      <div v-if="form.steps.length>1" class="row">
        <button v-for="(_,i) in form.steps" type="button" class="cmd" :key="i" :class="{main:idx===i}" @click="idx=i">第 {{ i+1 }} 步</button>
      </div>
      <template v-if="step">
        <label class="field">步骤名称<input v-model.trim="step.title" /></label>
        <label class="field">操作或说明<textarea v-model.trim="step.instruction" rows="3" required/></label>
        <label class="field">如何核对结果<input v-model.trim="step.expected_result"/></label>
        <details>
          <summary>示意图、正误对照与常见疑问</summary>
          <div class="col">
            <label class="field">展示图<select v-model="step.photo_id" @change="step.x=step.y=undefined">
              <option :value="undefined">不用图片</option><option v-for="p in images" :key="p.grant.binding_id" :value="p.grant.binding_id">{{ fileLabel(p) }}</option>
            </select></label>
            <label class="field">位置说明<input v-model.trim="step.location"/></label>
            <label v-if="step.photo_id" class="field">错误示例<select v-model="step.wrong_id">
              <option :value="undefined">不作对照</option><option v-for="p in images" :key="p.grant.binding_id" :value="p.grant.binding_id">{{ fileLabel(p) }}</option>
            </select></label>
            <label v-if="step.wrong_id" class="field">易错提醒<input v-model.trim="step.wrong_tip"/></label>
            <label class="field">常见问题<input v-model.trim="step.help_question"/></label>
            <label class="field">依据原件答复<input v-model.trim="step.help_text"/></label>
          </div>
        </details>
      </template>
      <div class="row">
        <button type="button" class="plain" @click="newStep">＋ 加一步</button>
        <button v-if="form.steps.length>1" type="button" class="plain" @click="form.steps.splice(idx,1);idx=Math.max(0,idx-1)">移除这一步</button>
      </div>
      <label class="field">未解决时<input v-model.trim="form.failure"/></label>
      <small>保留原文的型号后缀、数值、单位和方向。修改事实请先补齐依据，修改私稿后需重新核准和试走。</small>
      <button class="cmd main" :disabled="busy||!!latest">存回初稿</button>
    </form>
  </div>
</template>
<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { draftPayload, guideSections, sectionKeys, type DraftTarget, type RecordTarget, type SourceFile, type Packet } from './guideIntake'
import { fileLabel } from './useGuidePacket'
import LingMark from './LingMark.vue'
const props=defineProps<{original:DraftTarget,files:SourceFile[],images:Packet[],busy:boolean,latest?:RecordTarget,urls:Record<string,string>}>()
const emit=defineEmits<{save:[target:DraftTarget],cancel:[],latest:[],preview:[id:string]}>()
const kinds={action:'操作',checklist:'清单',professional:'专业人员处理',diagram:'图解',reference:'资料查阅',diagnose:'故障排查'}
const evidence=computed(()=>'item_id' in props.original?props.original as RecordTarget:undefined)
const form=ref(draftPayload(props.original))
const aliases=ref(form.value.aliases.join('、'))
const file=computed(()=>props.files.find(f=>f.binding_id===form.value.binding_id))
const idx=ref(0)
const step=computed(()=>form.value.steps[idx.value])
const photo=computed(()=>step.value?.photo_id||form.value.photo_id)
const reading=ref<HTMLElement>()
watch(photo,id=>{if(id)emit('preview',id)},{immediate:true})
onMounted(()=>reading.value?.querySelector('.active')?.scrollIntoView({block:'nearest'}))
function reset(){
  form.value=draftPayload(props.original)
  aliases.value=form.value.aliases.join('、')
  idx.value=0
}
function newStep(){
  form.value.steps.push({title:'',instruction:'',expected_result:''})
  idx.value=form.value.steps.length-1
}
function locate(e:MouseEvent){
  if(!step.value)return
  const r=(e.target as HTMLImageElement).getBoundingClientRect()
  step.value.x=Math.round(100*(e.clientX-r.left)/r.width)
  step.value.y=Math.round(100*(e.clientY-r.top)/r.height)
}
function save(){
  const target=draftPayload(form.value)
  target.aliases=aliases.value.split(/[、,，]/).map(s=>s.trim()).filter(Boolean)
  target.steps.forEach(s=>{s.title ||= target.title})
  target.summary ||= target.steps[0]?.instruction||target.title
  emit('save',target)
}
</script>
