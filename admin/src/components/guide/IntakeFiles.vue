<template>
  <section class="lband">
    <LingMark :size="31" /><div class="fill"><b>把现成资料交给小灵</b><small>不用手填产品表。小灵先看资料，只请你确认关键差异。</small></div>
  </section>
  <div class="lpanel">
    <article class="lbox">
      <div class="row between"><h2>{{ current?'新增资料':'产品资料' }}</h2><small>原件仅供本店核对</small></div>
      <input hidden style="display:none" ref="picker" type="file" :multiple="!replacement" @change="onPick"/>
      <div class="wzone" :class="{compactFiles:inboxOpen||packet.selection.length}" @dragover.prevent @drop.prevent="sendFiles($event.dataTransfer?.files)">
        <template v-if="!inboxOpen&&!packet.selection.length">
          <FileText :size="24" color="#2563eb"/>
          <b>说明书、图片、清单可以一起交</b>
          <p>拖到这里，或从电脑选择。请先遮盖个人信息。</p>
        </template>
        <button class="cmd main" :disabled="busy||packet.uploading||packet.loading" @click="pick()">{{ packet.uploading?'正在收件…':'选择文件' }}</button>
        <button class="plain" :disabled="busy||packet.uploading" @click="toggleInbox">{{ inboxOpen?'收起收件箱':'从本店收件箱选择' }}</button>
      </div>
      <small>文档 PDF、DOCX、TXT ≤ 30 MiB　图片 JPG、PNG、WebP ≤ 10 MiB　视频 MP4、MOV、WebM ≤ 15 MiB</small>
      <div v-if="packet.queue.length" role="status">
        <div v-for="(row,i) in packet.queue" :key="row.receipt" class="lcell">
          <span class="fill">{{ row.name }} · {{ sizeLabel(row.bytes) }}
            <small>{{ i?'排队中':row.percent>=99?'正在核对回执':'传输中 '+row.percent+'%' }}</small>
            <progress v-if="!i" :value="row.percent" max="100" :aria-label="row.name+' 上传进度'"/>
          </span>
          <button v-if="!i" class="plain" @click="packet.cancel()">取消本件</button>
        </div>
      </div>
      <div v-if="inboxOpen" class="lreading">
        <button v-for="p in packet.inbox" :key="p.source.source_version_id" :disabled="busy||packet.uploading||packet.selected.includes(p.source.source_version_id)"
          @click="packet.include(p)">{{ fileLabel(p) }}　{{ packet.selected.includes(p.source.source_version_id)?'已选择':'＋ 加入' }}</button>
        <button v-if="packet.next" class="plain" :disabled="packet.loading||packet.uploading" @click="more">加载更早的原件</button>
        <small v-if="!packet.inbox.length&&!packet.loading">本店还没有可用于本款的原件。</small>
      </div>
      <p v-if="packet.info" role="status" class="ldetail active">{{ packet.info }}</p>
      <div v-for="job in packet.errors" :key="job.receipt" class="warn">
        {{ job.file?.name||'粘贴资料' }} · {{ job.error }}
        <div class="row">
          <button v-if="!job.reselect" class="plain" :disabled="busy||packet.uploading" @click="packet.send([job])">仅重试这份</button>
          <button v-if="job.file" class="plain" :disabled="busy||packet.uploading" @click="reselect(job)">重新选文件</button>
          <button v-if="job.text" class="plain" :disabled="busy||packet.uploading||!!paste" @click="paste=job.text;packet.dismiss(job)">改回原文</button>
          <button class="plain" :disabled="busy||packet.uploading" @click="packet.dismiss(job)">忽略本件</button>
        </div>
      </div>
      <details v-if="packet.outcomes.length" open>
        <summary>{{ packet.outcomes.length }} 件已收，未加入本轮</summary>
        <p v-for="row in packet.outcomes" :key="row.id" class="ldetail">{{ row.name }} · {{ row.reason }}</p>
      </details>
      <div v-if="packet.selection.length" class="row between"><b>本次整理 {{ packet.selection.length }}/16 件</b><small>移除只改变本次选择</small></div>
      <div v-for="p in packet.selection" :key="p.grant.binding_id">
        <div class="lcell">
          <ImageIcon v-if="isImage(p)" :size="16"/><FileText v-else :size="16"/>
          <span class="fill"><b>{{ p.source.original_name }}</b><small>已收 · {{ sizeLabel(p.source.bytes) }} · v{{ p.source.version_no }} · {{ displayable(p)?'有展示许可':'内部核对' }} · 用途：{{ purposeLabel(p) }}</small>
            <small v-if="p.source.duplicate_candidates.length">发现相同原件 · 本次只整理一份</small></span>
          <div class="inline-ops">
            <button class="plain" :disabled="locked" @click="purpose(p)">用途</button>
            <button class="plain" @click="preview(p)" :disabled="busy||packet.uploading">预览</button>
            <button class="plain" :disabled="busy||packet.uploading" @click="pick(p.source)">替换</button>
            <button class="plain" :disabled="busy||packet.uploading" @click="packet.remove(p)">移除</button>
          </div>
        </div>
        <label v-if="isImage(p)&&!displayable(p)" class="lradio" style="margin-top:9px">
          <input type="checkbox" :disabled="busy||packet.uploading" :checked="false" @change="allow(p,$event)"/>允许制作图片副本，用于买家指南展示
        </label>
      </div>
      <label class="field">也可以粘贴说明书原文
        <textarea v-model="paste" rows="3" placeholder="粘贴包含完整型号的产品说明。顾客猜测不能作为技术依据。"></textarea>
      </label>
      <button class="plain" :disabled="!paste.trim()||busy||packet.uploading" @click="addText">加入本次资料</button>
    </article>
    <article class="lbox">
      <h2 class="row"><LingMark />小灵会帮你做什么？</h2>
      <p class="ldetail">识别产品与型号 → 生成可预览的指南 → 标出依据和缺口。</p>
      <details><summary>哪些内容能在本地整理？</summary>
        <p>每轮最多 16 件。每份文档最多 16 万字符、1 万行，每行最多 1800 字符。PDF 最多 200 页，逐页需要文字层，图中步骤请对照原件。</p>
        <p>Word 仅支持简单段落和表格。含图片、批注、页眉页脚或附件时，请保留原件，核实后按章节粘贴文字。图片和视频不会自动生成产品事实。</p>
        <p>完整型号下的编号小节可以直接跟一段说明。没有核对结果的段落会保留为查阅原文。不同包装、替换装请分开核实，不能作为整机通用内容。</p>
        <p>原件里应有完整型号。支持说明书、安装教程、使用教程和故障排查等栏目，栏目下用“标题：正文”分行。表格可按“栏目｜标题｜正文｜核对结果”排列。</p>
        <p>同一型号的中英德说明书可按三列核对容量、净重、管长或包装数量。例如“说明书｜容量｜250 毫升”和“Manual｜Capacity｜250 mL”。按原单位比较，不自动翻译或换算。</p>
        <p>型号下可注明“适用性｜安装指南｜不适用”或“适用性｜故障排查｜适用”。仅随同份原件中采用的内容保存，供本店核对。</p>
        <p>保养可标为“日常保养”或“专业维护”。专业安装的结果后可加“｜准备：物品一、物品二”，使用教程的结果后可加“｜异常：无法停止”。仅使用厂家原件中的明确条件。</p>
        <p>开箱清单用顿号分隔，多步操作可标 ①、②。暂时无法读取的内容可手工定位，不会替你补写。</p>
      </details>
      <label class="lradio"><input type="checkbox" :checked="consent" :disabled="packet.uploading||busy&&!reading" @change="toggle"/>
        仅允许本次在本地读取所选资料，整理私有初稿。不会自动对外发布。</label>
      <button v-if="reading" class="cmd" @click="emit('cancel')">正在整理，取消本次读取</button>
      <button v-else class="cmd main" :disabled="locked||!consent||!packet.selection.length" @click="emit('inspect',true)">生成产品初稿</button>
      <small>收件和读取分开。未同意时可暂存，或自行标注原件位置。此处使用本地规则，不会发送给外部模型。</small>
      <button class="plain" :disabled="locked" @click="emit('close')">先存起来，稍后继续</button>
      <button v-if="packet.selection.length" class="plain" :disabled="locked" @click="emit('inspect',false)">关闭整理，手动标注原文</button>
      <button v-else class="plain" :disabled="locked" @click="emit('manualCreate')">无现成资料，先手动建档</button>
    </article>
  </div>
  <dialog ref="viewer" @close="endView">
    <template v-if="viewing">
      <div class="row between"><b>{{ fileLabel(viewing) }}</b><button class="cmd" @click="viewer?.close()">返回</button></div>
      <template v-if="!tagMode">
        <p v-if="pending" role="status">读取本件原文…</p>
        <template v-else-if="isImage(viewing)">
          <img :src="packet.urls[viewing.grant.binding_id]" alt="内部原件"/>
          <div class="row between" v-if="pictures.length>1">
            <button class="plain" :disabled="pictureIndex<=0" @click="movePhoto(-1)">上一张</button>
            <span>{{ pictureIndex+1 }} / {{ pictures.length }}</span>
            <button class="plain" :disabled="pictureIndex+1>=pictures.length" @click="movePhoto(1)">下一张</button>
          </div>
          <small>请对照同组图片中的括线、数量和预装位置。没有明确依据时先保留原件。</small>
        </template>
        <video v-else-if="viewing.source.mime.startsWith('video/')" :src="packet.urls[viewing.grant.binding_id]" controls preload="metadata"/>
        <div v-else-if="documentText" class="lreading">
          <p v-if="documentText.reason" class="ldetail">{{ documentText.reason }}</p>
          <small v-if="documentText.visual_pages?.length">第 {{ documentText.visual_pages.join('、') }} 页含图形，请下载原件核对。</small>
          <p v-for="l in documentText.lines" :key="l.line" class="ldetail">
            <small>{{ l.position||(l.page?'第 '+l.page+' 页 · ':'')+'第 '+l.line+' 行' }}</small>　{{ l.text }}
          </p>
        </div>
        <small>仅供本店核对。文档显示可定位文字，不含自动认图或技术结论。</small>
        <button class="plain" :disabled="pending" @click="download(viewing)">下载原件核对</button>
      </template>
      <div v-else class="lbox">
        <b>用途标签</b><small>未指定时按原文整理，设置标签不会增加读取或展示许可。</small>
        <label class="lradio" v-for="(s,key) in materialSections" :key="key">
          <input type="checkbox" v-model="tags" :value="key"/>{{ guideSections[s] }}
        </label>
        <button class="cmd" :disabled="busy" @click="emit('purpose',viewing,tags);viewer?.close()">保存用途</button>
      </div>
    </template>
  </dialog>
</template>
<script setup lang="ts">
import { computed, onBeforeUnmount, ref,watch } from 'vue'
import { FileText, Image as ImageIcon } from 'lucide-vue-next'
import type { MaterialCategory, SourceVersionDTO } from '../../types'
import { fileLabel,isImage,displayable,sizeLabel,type UploadJob,type useGuidePacket } from './useGuidePacket'
import { lookupKey } from './lookupStudio'
import { guideSections, materialSections, readableError, inspectIntake, type SourceFile, type Packet } from './guideIntake'
import LingMark from './LingMark.vue'
import type { UnwrapNestedRefs } from 'vue'
const props=defineProps<{packet:UnwrapNestedRefs<ReturnType<typeof useGuidePacket>>,current:boolean,modelCode?:string,reading:boolean,busy:boolean,consent:boolean}>()
const emit=defineEmits<{close:[],cancel:[],inspect:[allowed:boolean],manualCreate:[],consent:[value:boolean],authorize:[p:Packet],error:[text:string],
  purpose:[p:Packet,tags:MaterialCategory[]],dirty:[hasInput:boolean]}>()
const locked=computed(()=>props.busy||props.packet.uploading||props.packet.loading)
const paste=ref('')
watch(paste,value=>emit('dirty',!!value.trim()))
const tags=ref<MaterialCategory[]>([])
const replacement=ref<SourceVersionDTO>()
const replacingError=ref<UploadJob>()
const documentText=ref<SourceFile>()
const tagMode=ref(false)
const pending=ref(false)
let viewRequest:AbortController|undefined
const picker=ref<HTMLInputElement>()
const viewer=ref<HTMLDialogElement>()
const viewing=ref<Packet>()
const pictures=computed(()=>props.packet.selection.filter(isImage))
const pictureIndex=computed(()=>pictures.value.findIndex(p=>p.grant.binding_id===viewing.value?.grant.binding_id))
function movePhoto(direction:number){
  const p=pictures.value[pictureIndex.value+direction]
  if(p&&!pending.value)preview(p)
}
const inboxOpen=ref(false)
function purposeLabel(p:Packet){
  return p.grant.purpose_tags.length
    ? '仅限：'+p.grant.purpose_tags.map(t=>guideSections[materialSections[t]]||t).join('、')
    : '全部栏目'
}
async function toggleInbox(){
  inboxOpen.value=!inboxOpen.value
  if(inboxOpen.value){
    try{await props.packet.load()}catch(e){emit('error',readableError(e))}
  }
}
function toggle(e:Event){emit('consent',(e.target as HTMLInputElement).checked)}
async function more(){
  try{await props.packet.load(true)}catch(e){emit('error',readableError(e))}
}
function reselect(job:UploadJob){pick(job.replace,job)}
function pick(source?:SourceVersionDTO,job?:UploadJob){
  replacingError.value=job
  replacement.value=source
  if(picker.value){
    picker.value.multiple=!source&&!job
    picker.value.click()
  }
}
function sendFiles(files?:FileList|null,replace?:SourceVersionDTO){
  if(!files||locked.value)return
  props.packet.send(Array.from(files).map(file=>({file,replace,receipt:lookupKey()})))
}
function onPick(e:Event){
  const input=e.target as HTMLInputElement
  if(replacingError.value&&input.files?.length&&!locked.value)props.packet.dismiss(replacingError.value)
  replacingError.value=undefined
  sendFiles(input.files,replacement.value)
  input.value=''
  replacement.value=undefined
}
function allow(p:Packet,e:Event){
  const target=e.target as HTMLInputElement
  target.checked=false
  emit('authorize',p)
}
function addText(){
  props.packet.send([{text:paste.value,receipt:lookupKey()}])
  paste.value=''
}
function endView(){
  viewRequest?.abort()
  viewRequest=undefined
  viewing.value=undefined
  documentText.value=undefined
  pending.value=false
}
onBeforeUnmount(endView)
function purpose(p:Packet){
  tagMode.value=true
  tags.value=[...p.grant.purpose_tags]
  viewing.value=p
  viewer.value?.showModal()
}
async function preview(p:Packet){
  tagMode.value=false
  pending.value=true
  viewing.value=p
  const signal=(viewRequest=new AbortController()).signal
  if(!viewer.value?.open)viewer.value?.showModal()
  try{
    if(isImage(p)||p.source.mime.startsWith('video/'))await props.packet.preview(p,true)
    else{
      const {binding_id,grant_rev}=p.grant
      const result=await inspectIntake({bindings:[{binding_id,grant_rev}],model_code:props.modelCode,consent:false},signal)
      if(!signal.aborted)documentText.value=result.files[0]
    }
  }catch(e){
    if(!signal.aborted){emit('error',readableError(e));viewer.value?.close()}
  }finally{if(!signal.aborted)pending.value=false}
}
async function download(p:Packet){
  try{
    await props.packet.preview(p,true)
    const link=document.createElement('a')
    const url=props.packet.urls[p.grant.binding_id]
    if(!url||viewing.value!==p)return
    link.href=url
    link.download=p.source.original_name
    link.click()
  }catch(e){emit('error',readableError(e));viewer.value?.close()}
}
</script>
<style scoped>
dialog { width:min(620px,94%); max-height:85vh; overflow:auto; padding:18px; border:1px solid #eaecf0; border-radius:10px; color:#111827; overflow-wrap:anywhere; }
dialog > *+* { margin-top:12px; }
dialog :is(img,video) { max-height:52vh; max-width:100%; }
progress{width:100%; height:6px; accent-color:#2563eb}
.lcell span,.warn{overflow-wrap:anywhere}
dialog::backdrop{background:#11182755}
.wzone.compactFiles { display:flex; flex-wrap:wrap; justify-content:space-between; padding:10px 12px; gap:8px; }
</style>
