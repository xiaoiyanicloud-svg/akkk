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
        <button class="cmd main" :disabled="busy" @click="pick()">{{ packet.uploading?'正在收件…':'选择文件' }}</button>
        <button class="plain" @click="toggleInbox">{{ inboxOpen?'收起收件箱':'从本店收件箱选择' }}</button>
      </div>
      <div v-if="inboxOpen" class="lreading">
        <button v-for="p in packet.inbox" :key="p.source.source_version_id" :disabled="busy||packet.selected.includes(p.source.source_version_id)"
          @click="packet.include(p)">{{ fileLabel(p) }}　{{ packet.selected.includes(p.source.source_version_id)?'已选择':'＋ 加入' }}</button>
        <small v-if="!packet.inbox.length">本店还没有可用于本款的原件。</small>
      </div>
      <p v-if="packet.info" role="status" class="ldetail active">{{ packet.info }}</p>
      <div v-for="job in packet.errors" :key="job.receipt" class="warn">
        {{ job.file?.name||'粘贴资料' }} · {{ job.error }}
        <button class="plain" :disabled="busy" @click="packet.send([job])">仅重试这份</button>
      </div>
      <div v-for="p in packet.selection" :key="p.grant.binding_id">
        <div class="lcell">
          <ImageIcon v-if="isImage(p)" :size="16"/><FileText v-else :size="16"/>
          <span class="fill"><b>{{ p.source.original_name }}</b><small>已收 · v{{ p.source.version_no }} · {{ displayable(p)?'有展示许可':'内部核对' }} · 用途：{{ purposeLabel(p) }}</small>
            <small v-if="p.source.duplicate_candidates.length">发现相同原件 · 本次只整理一份</small></span>
          <div class="inline-ops">
            <button class="plain" @click="preview(p)">用途</button>
            <button class="plain" @click="preview(p)">预览</button>
            <button class="plain" :disabled="busy" @click="pick(p.source)">替换</button>
            <button class="plain" :disabled="busy" @click="packet.remove(p)">移除</button>
          </div>
        </div>
        <label v-if="isImage(p)&&!displayable(p)" class="lradio" style="margin-top:9px">
          <input type="checkbox" :disabled="busy" :checked="false" @change="allow(p,$event)"/>允许制作图片副本，用于买家指南展示
        </label>
      </div>
      <label class="field">也可以粘贴说明书原文
        <textarea v-model="paste" rows="3" placeholder="粘贴包含完整型号的产品说明。顾客猜测不能作为技术依据。"></textarea>
      </label>
      <button class="plain" :disabled="!paste.trim()||busy" @click="addText">加入本次资料</button>
    </article>
    <article class="lbox">
      <h2 class="row"><LingMark />小灵会帮你做什么？</h2>
      <p class="ldetail">识别产品与型号 → 生成可预览的指南 → 标出依据和缺口。</p>
      <details><summary>哪些内容能在本地整理？</summary>
        <p>原件里应有完整型号。支持说明书、安装教程、使用教程和故障排查等栏目，栏目下用“标题：正文”分行。表格可按“栏目｜标题｜正文｜核对结果”排列。</p>
        <p>型号下可注明“适用性｜安装指南｜不适用”或“适用性｜故障排查｜适用”。仅随同份原件中采用的内容保存，供本店核对。</p>
        <p>保养可标为“日常保养”或“专业维护”。专业安装的结果后可加“｜准备：物品一、物品二”，使用教程的结果后可加“｜异常：无法停止”。仅使用厂家原件中的明确条件。</p>
        <p>开箱清单用顿号分隔，多步操作可标 ①、②。暂时无法读取的内容可手工定位，不会替你补写。</p>
      </details>
      <label class="lradio"><input type="checkbox" :checked="consent" :disabled="packet.uploading||busy&&!reading" @change="toggle"/>
        仅允许本次在本地读取所选资料，整理私有初稿。不会自动对外发布。</label>
      <button v-if="reading" class="cmd" @click="emit('cancel')">正在整理，取消本次读取</button>
      <button v-else class="cmd main" :disabled="busy||!consent||!packet.selection.length" @click="emit('inspect',true)">生成产品初稿</button>
      <small>收件和读取分开。未同意时可暂存，或自行标注原件位置。此处使用本地规则，不会发送给外部模型。</small>
      <button class="plain" :disabled="busy" @click="emit('close')">先存起来，稍后继续</button>
      <button class="plain" :disabled="busy||!packet.selection.length" @click="emit('inspect',false)">关闭整理，手动建稿</button>
    </article>
  </div>
  <dialog ref="viewer" @close="viewing=undefined">
    <template v-if="viewing">
      <div class="row between"><b>{{ fileLabel(viewing) }}</b><button class="cmd" @click="viewer?.close()">返回</button></div>
      <img v-if="isImage(viewing)" :src="packet.urls[viewing.grant.binding_id]" alt="内部原件"/>
      <a v-else class="plain" :download="viewing.source.original_name" :href="packet.urls[viewing.grant.binding_id]">下载原件核对</a>
      <small>本次读取前不解析文档内容。</small>
      <div class="lbox">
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
import { ref,watch } from 'vue'
import { FileText, Image as ImageIcon } from 'lucide-vue-next'
import type { MaterialCategory, SourceVersionDTO } from '../../types'
import { fileLabel,isImage,displayable,type useGuidePacket } from './useGuidePacket'
import { lookupKey } from './lookupStudio'
import { guideSections, materialSections, readableError, type Packet } from './guideIntake'
import LingMark from './LingMark.vue'
import type { UnwrapNestedRefs } from 'vue'
const props=defineProps<{packet:UnwrapNestedRefs<ReturnType<typeof useGuidePacket>>,current:boolean,reading:boolean,busy:boolean,consent:boolean}>()
const emit=defineEmits<{close:[],cancel:[],inspect:[allowed:boolean],consent:[value:boolean],authorize:[p:Packet],error:[text:string],
  purpose:[p:Packet,tags:MaterialCategory[]],dirty:[hasInput:boolean]}>()
const paste=ref('')
watch(paste,value=>emit('dirty',!!value.trim()))
const tags=ref<MaterialCategory[]>([])
const replacement=ref<SourceVersionDTO>()
const picker=ref<HTMLInputElement>()
const viewer=ref<HTMLDialogElement>()
const viewing=ref<Packet>()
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
function pick(source?:SourceVersionDTO){
  replacement.value=source
  if(picker.value){
    picker.value.multiple=!source
    picker.value.click()
  }
}
function sendFiles(files?:FileList|null,replace?:SourceVersionDTO){
  if(!files||props.busy)return
  props.packet.send(Array.from(files).map(file=>({file,replace,receipt:lookupKey()})))
}
function onPick(e:Event){
  const input=e.target as HTMLInputElement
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
async function preview(p:Packet){
  try{
    await props.packet.preview(p)
    tags.value=[...p.grant.purpose_tags]
    viewing.value=p
    viewer.value?.showModal()
  }catch(e){emit('error',readableError(e))}
}
</script>
<style scoped>
.wzone.compactFiles { display:flex; flex-wrap:wrap; justify-content:space-between; padding:10px 12px; gap:8px; }
</style>
