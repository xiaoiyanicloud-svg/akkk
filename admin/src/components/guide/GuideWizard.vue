<template>
  <div class="product-frame ak-scroll" ref="frame">
    <div class="studio wizard">
    <p v-if="checking" role="status">正在重新核对原件授权…</p>
    <main v-show="!checking" class="studio-page">
      <div class="row between">
        <button class="plain" :disabled="busy&&!reading||packet.uploading||signBusy" @click="close"><ChevronLeft :size="15"/>产品工作台</button>
        <div class="row">
          <small>{{ probe?'仅根据当前正式版答复':signed?'已签发':'本次暂存 · 仅本店可见' }}</small>
          <button v-if="!probe&&!receiptKey&&!signed&&(saved||packet.selected.length)" :disabled="signBusy||busy||packet.uploading" @click="forget">清除续办位置</button>
        </div>
      </div>
      <div class="row between">
        <h1>{{ probe?'模拟买家提问':signed?'已发布':product?'整理本款资料':'发布新产品' }}</h1>
        <small>{{ model.code?[model.brand,model.code,'中文'].filter(Boolean).join(' · '):'从已有资料开始' }}</small>
      </div>
      <GuideProgress v-if="!probe" :step="stage" intake/>
      <p v-if="!probe&&stage===1&&!(draft?.can_trial??canTrial)" class="ldetail">当前可整理资料、保存私稿和登记核准。新版指南试用与签发尚未开放。</p>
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
        @working="signBusy=$event"
        @pending="pending" @back="back" @stage="i=>stage=i" @top="top" @signed="finish" @probe="probe=true" @close="close"/>
      <GuideTargetEditor v-else-if="editing" :key="editing.key" :original="editing" :files="intake?.files||[]" :images="images"
        :targets="linkTargets"
        :urls="packet.urls" :latest="conflictHead?.targets.find(t=>t.key===editing?.key)" :busy="busy"
        :can-adopt="!!(intake&&model.code&&model.name&&model.brand&&!unresolved&&!conflictHead&&layoutReady([editing]))"
        @adopt="adopt($event)" @latest="adoptHead" @save="saveEdit" @cancel="editing=undefined;conflictHead=undefined;top()" @preview="preview"
        @replace="replaceEvidence" @upload-image="uploadStepImage"/>
      <div v-else-if="trace&&intake" class="lbox">
        <div class="row between"><h2>核对整理结果</h2><button class="plain" @click="trace=false">返回上一步</button></div>
        <div v-for="f in intake.files" :key="f.binding_id" class="col">
          <div class="row between"><b>{{ f.name }}</b>
            <small v-if="f.page_count">文字层可读 {{ f.read_pages?.length||0 }} / {{ f.page_count }} 页</small>
            <small>{{ f.status==='image'?'图片 · 未识别技术事实':f.status==='unread'?'未读':f.lines.length+' 行可定位' }}</small>
          </div>
          <p v-if="f.reason" class="ldetail">{{ f.reason }}</p>
          <small v-if="f.visual_pages?.length">第 {{ f.visual_pages.join('、') }} 页含图形。此处只显示文字，原图和先后顺序需人工核对。</small>
          <button v-if="f.visual_pages?.length" class="plain" :disabled="busy" @click="downloadSource(f.binding_id)">下载原件核对</button>
          <div class="lreading">
            <p v-for="l in f.lines" :key="l.line" class="ldetail">
              <small>{{ l.position||(l.page?'第 '+l.page+' 页 · ':'')+'第 '+l.line+' 行' }}</small>　{{ l.text }}</p>
          </div>
          <button v-if="f.status==='unread'" class="plain" @click="adjust">补充清晰原件或粘贴原文</button>
        </div>
      </div>
      <IntakeFiles v-else-if="stage===1&&!intake" :packet="packet" :current="!!productId" :model-code="draft?.model_code" :consent="consent" :busy="busy"
        @dirty="value=>unsubmitted=value" @purpose="(p,tags)=>act(()=>packet.changeGrant(p,tags))"
        @manual-create="emit('manualCreate')"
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
        <div v-if="draft?.pending_trial&&!intake" class="lbox">
          <div class="row between">
            <b>本稿已完成 {{ draft.pending_trial.passed }} / {{ draft.pending_trial.total }} 条试用</b>
            <button type="button" class="cmd main" :disabled="busy" @click="resumeTrial">继续上次试用</button>
          </div>
          <small>有效至 {{ new Date(draft.pending_trial.expires_at).toLocaleString('zh-CN') }}。修改内容、授权或发布版本后须重新核对。</small>
        </div>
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
          <button v-if="intake" class="cmd main" @click="rebase">保留输入，对照最新稿重选</button>
          <button class="cmd" @click="recheck">保留所选原件，重新整理</button>
        </div>
        <article v-if="flags.length" class="lbox">
          <div class="row between"><b>另行核实 · {{ flags.length }} 行</b>
            <button v-if="draft&&!intake" class="plain" :disabled="busy" @click="toLookup">进入适配核实</button>
          </div>
          <p v-for="p in flags" :key="p.binding_id+p.line" class="ldetail">{{ p.source }} · 第 {{ p.line }} 行　{{ p.codes.join('、') }} · {{ p.reason==='accessory'?'需核对配件与本机的适配依据':'需确定是否为其他机型' }}</p>
          <p v-if="!intake&&(draft?.pending_codes_total||0)>flags.length" class="warn">同一原件最多保留前 40 行提示。共发现 {{ draft?.pending_codes_total }} 行，请打开原件核对其余代号。</p>
          <small>这些行不进入指南。可以先保存独立内容，再按机型、面板和完整盒标核实。只保留随已采用原件的待核提示。</small>
        </article>
        <template v-if="intake">
          <p v-for="notice in intake.notices" :key="notice" class="ldetail">{{ notice }}</p>
          <details v-for="c in intake.comparisons" :key="c.title" class="lbox" :open="c.conflict">
            <summary>{{ c.title }} · {{ c.total }} 处记录 · {{ c.conflict?'数值或单位待核':'译文数值一致，无需重复选择' }}</summary>
            <p v-for="o in c.origins" :key="o.binding_id+':'+o.line" class="ldetail">{{ o.source }} · 第 {{ o.line }} 行　{{ o.label }}　{{ o.value }}</p>
            <small v-if="c.total>c.origins.length">已优先列出差异，可在整理结果中查看其他原文。</small>
            <small v-if="c.conflict">同款译文与原文数值不同，或单位无法直接比较。这一项暂不采用，其他独立内容仍可保存。</small>
            <small v-else>仅比较明确标注的数值和单位。请按中文原件核准，不会采用译文作为依据。</small>
            <button v-if="c.conflict" class="plain" :disabled="busy" @click="adjust">核对或更正原件</button>
          </details>
          <article v-for="f in layoutFiles(rows)" :key="f.binding_id" class="lbox">
            <div class="row between"><h2>对照图文顺序</h2>
              <button class="plain" :disabled="busy" @click="downloadSource(f.binding_id)">下载原件核对</button>
            </div>
            <p class="ldetail">{{ f.name }} · 第 {{ f.visual_pages?.join('、') }} 页含图形。已读文字可能与图示顺序不同，请对照箭头、步骤和对应机型。</p>
            <label class="lradio"><input type="checkbox" v-model="checkedLayouts" :value="f.binding_id" :disabled="busy"/>我已对照原图，本次采用的文字顺序和范围均正确</label>
            <small>有出入请点“调整资料”，补交核实过的原文。可先单独保存其他资料中的项目。</small>
          </article>
          <article v-if="unresolved" class="lbox">
            <h2>{{ unresolved.title }} · 同一范围有不同依据</h2>
            <small>请核对双方出处。只采用适用的原文，未确认可暂缓。</small>
            <button v-for="(option,i) in unresolved.options" :key="unresolved.keys[i]" class="cmd" @click="resolve(unresolved.keys[i])">{{ option }}</button>
            <div class="row between"><button class="plain" @click="trace=true">查看原文</button>
              <button class="plain" @click="resolve()">暂缓这一项</button></div>
          </article>
        </template>
        <div class="lband">
          <LingMark :size="31"/><div class="fill"><b>{{ intake?(intake.source==='manual'?'手动标注原文':rows.length?'已整理好 '+model.code+' 的产品初稿':'待核对原件'):model.code+' 的产品私稿' }}</b>
            <small>{{ intake?'已定位文字 '+intake.files.filter(f=>f.status==='read').length+' / '+intake.files.length+' 份。':'' }}{{ rows.length }} 项内容，未核实的事实暂不公开。</small>
          </div>
          <button v-if="intake" class="plain" @click="trace=true">核对整理结果</button>
          <button class="plain" :disabled="busy" @click="adjust">{{ intake?'调整资料':'新增资料' }}</button>
        </div>
        <div class="lpanel">
          <article class="lbox sticky-preview">
            <div class="row between"><h2>本次私稿</h2><small>仅本店可见</small></div>
            <div class="row">
              <img v-if="device&&packet.urls[device]" class="lthumb" :src="packet.urls[device]" alt="产品图"/>
              <span class="fill"><h2>{{ model.code }} {{ model.name }}</h2><small>{{ model.brand }} · 中文</small></span>
            </div>
            <button v-for="t in rows" :key="t.key" class="lcell" :disabled="busy" @click="openEditor(t)">
              <span class="fill"><b>{{ t.title }}</b><small>{{ t.steps[0]?.instruction||t.summary }}</small>
                <small>{{ guideSections[t.category] }} · 原件第 {{ t.line }} 行 · {{ visibilityLabel(t.visibility) }}<template v-if="t.photo_id"> · 已配展示图</template><template v-if="t.wrong_id"> · 含错图对照</template><template v-if="t.aliases.length"> · 别名 {{ t.aliases.length }} 条</template></small></span>
              <ChevronRight :size="16"/>
            </button>
            <p v-if="!rows.length" class="ldetail">没有可用的内容。请核对原件授权或补充资料。</p>
            <p v-else-if="visible.length" class="ldetail active">核准、试用和签发后可展示{{ visible.join('、') }}。</p>
            <p v-else class="ldetail">本稿只供内部核对，可先保存，之后逐项调整用途。</p>
            <small v-for="h in gaps" :key="h.title">{{ h.title }} · {{ h.status }}　{{ h.text }}</small>
            <button v-if="draft&&!intake" class="plain" :disabled="busy" @click="refreshAccess">刷新授权和稿件</button>
            <button class="plain" v-if="intake" @click="add">手动补一项</button>
            <template v-if="draft&&intake">
              <small>本次会影响 {{ draft.model_code }} 的以下内容，线上版在重新签发前保持不变。</small>
              <p class="ldetail">{{ rows.map(t=>t.title).join('、') }}</p>
            </template>
          </article>
          <article v-if="intake" class="lbox">
            <h2>需要你确认的内容</h2>
            <p v-if="model.code&&intake.source!=='manual'" class="ldetail">机型依据 · {{ origin(model.code) }}</p>
            <small v-if="intake.source==='manual'">已关闭自动整理。请填写完整机型并选择同份原件中有该机型依据的正文。</small>
            <small v-if="rows.some(t=>t.kind==='reference')">查阅内容沿用原文。要引导操作，请补充有明确操作与核对结果的依据。</small>
            <label v-if="!model.code||manualCode" class="field">完整型号<input v-model.trim="model.code" maxlength="80"/></label>
            <label v-if="!model.name||manualName" class="field">产品名称<input v-model.trim="model.name" maxlength="100"/></label>
            <label v-if="!model.brand||manualBrand" class="field">品牌<input v-model.trim="model.brand" maxlength="80"/></label>
            <label v-if="images.length" class="field">整机图
              <select v-model="device" @change="preview(device)"><option :value="undefined">暂不指定</option>
                <option v-for="p in images" :key="p.grant.binding_id" :value="p.grant.binding_id">{{ fileLabel(p) }}</option>
              </select>
            </label>
            <div v-if="restrictedDeviceImage" class="warn row between">
              <span>当前整机图限定用途，可能无法用于全部栏目。</span>
              <button type="button" class="plain" :disabled="busy" @click="allowDeviceAll">改为全部栏目可用</button>
            </div>
            <h2>逐项选择用途</h2>
            <small>默认仅供内部核对。只选买家查看时，小灵不能引用。原件不会对外发送。</small>
            <div v-if="rows.length" class="row" style="flex-wrap:wrap">
              <button type="button" class="plain" :disabled="busy" @click="setAllVisibility(['public','assistant'])">全部设为买家查看 + 小灵引用</button>
              <button type="button" class="plain" :disabled="busy" @click="setAllVisibility([])">全部仅内部核对</button>
            </div>
            <fieldset v-for="t in rows" :key="t.key" class="col" :disabled="busy">
              <legend>{{ t.title }} · {{ visibilityLabel(t.visibility) }}</legend>
              <TargetReplacement v-if="draft?.targets.length" :target="t" :previous="draft.targets"
                :file="intake.files.find(f=>f.binding_id===t.binding_id)" :selection="replacements[t.key]"
                @choose="pickReplacement(t,$event)"/>
              <div class="row between"><small>{{ guideSections[t.category] }} · 原件第 {{ t.line }} 行</small>
                <button class="plain" @click="openEditor(t)">配图与细节</button>
                <button class="plain" :disabled="!!unresolved" @click="defer(t)">本轮暂缓</button>
              </div>
              <label class="lradio"><input type="checkbox" :checked="t.visibility.length>0"
                @change="changePurpose(t,'public',$event)"/>允许买家查看</label>
              <label class="lradio"><input type="checkbox" :disabled="!t.visibility.length" :checked="t.visibility.length===2"
                @change="changePurpose(t,'assistant',$event)"/>允许小灵引用已核准内容</label>
            </fieldset>
            <details v-if="deferred.length" open>
              <summary>暂缓 {{ deferred.length }} 项 · 不随本轮保存</summary>
              <button class="lcell" v-for="t in deferred" :key="t.key" @click="resume(t)"><span class="fill">{{t.title}}</span>恢复本项</button>
            </details>
            <small v-if="rows.length>40" class="warn">每次最多保存 40 项，请先暂缓部分内容或进入单项保存。</small>
            <p v-if="changeWarning" class="warn">{{ changeWarning }}</p>
            <button class="cmd main" :disabled="busy||!!changeWarning||!rows.length||rows.length>40||!model.code||!model.name||!model.brand||!!unresolved||!!conflictHead||!layoutReady(rows)" @click="adopt()">
              {{ draft?'保存到已有产品私稿':'保存为产品私稿' }}</button>
            <button class="plain" :disabled="busy" @click="close">暂存原件，稍后建档</button>
          </article>
          <GuideReview v-else-if="draft" :draft="draft" :busy="busy" :urls="packet.urls"
            @preview="preview" @freeze="freeze" @edit="openEditor"/>
        </div>
        <details v-if="draft&&!intake" class="lbox" style="margin-top:12px">
          <summary>官方服务联系（展示在买家“服务”页，可选）</summary>
          <p v-if="draft.channel==='AMAZON_PURE_SUPPORT'" class="ldetail">亚马逊站内支持模式仅展示站内订单消息入口，严禁填写电话、邮箱或站外联系方式。</p>
          <SupportContactForm v-else :key="draft.product_id" :product-id="draft.product_id" :contact="draft.live_contact"
            :version="draft.contact_version" :disabled="busy" @saved="contactSaved"/>
        </details>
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
import { apiCreateCandidate, apiGetProductWork, ApiError } from '../../utils/api'
import SupportContactForm from './SupportContactForm.vue'
import { lookupKey } from './lookupStudio'
import GuideProgress from './GuideProgress.vue'
import GuideReview from './GuideReview.vue'
import GuideTargetEditor from './GuideTargetEditor.vue'
import GuideSign from './GuideSign.vue'
import IntakeFiles from './IntakeFiles.vue'
import TargetReplacement from './TargetReplacement.vue'
import LingMark from './LingMark.vue'
import { BATCH_LIMIT, displayable, fileLabel, isImage, useGuidePacket } from './useGuidePacket'
import {
  guideSections, sectionKeys, sectionStatus, adoptIntake, getDraft, reviewDraft, editDraft, inspectIntake, readPending,
  writePending, pendingKey, pendingAt, replayKey, requestLookup, draftPayload, readableError, type DraftTarget, type Draft, type Review, type Intake,
  visibilityChange, visibilityLabel, visibilityOf, type Replacement, type IntakeRequest, type GuideModel, type WizardMode, type RecordTarget,
} from './guideIntake'
import './productDesk.css'
import './ling.css'
const props=defineProps<{mode:WizardMode,product?:WorkspaceProduct,canTrial?:boolean,targetId?:string}>()
const emit=defineEmits<{close:[id?:string],manualCreate:[]}>()
const key=props.product?.id
const frame=ref<HTMLElement>()
const stage=ref(1)
const error=ref('')
const ready=ref(false)
const checking=ref(false)
const busy=ref(false)
const signBusy=ref(false)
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
const checkedLayouts=ref<string[]>([])
function layoutFiles(chosen:DraftTarget[]){
  const ids=new Set(chosen.map(t=>t.binding_id))
  return (intake.value?.files||[]).filter(f=>f.visual_pages?.length&&ids.has(f.binding_id))
}
function layoutReady(chosen:DraftTarget[]){
  return layoutFiles(chosen).every(f=>checkedLayouts.value.includes(f.binding_id))
}
function downloadSource(id:string){
  return act(async()=>{
    const p=packet.selection.find(x=>x.grant.binding_id===id)
    if(!p)throw new Error('请重新选择原件。')
    await packet.preview(p,true)
    if(!alive)return
    const url=packet.urls[id]
    if(!url)throw new Error('原件暂不可读，请刷新权限再试。')
    const link=document.createElement('a')
    link.href=url
    link.download=p.source.original_name
    link.click()
  })
}
const reading=ref(false)
const manualCode=ref(false)
const manualName=ref(false)
const manualBrand=ref(false)
const model=ref<GuideModel>({code:'',name:'',brand:''})
const device=ref<string>()
const packet=reactive(useGuidePacket(()=>productId.value,changed,()=>draft.value?.image_sources||{}))
const images=computed(()=>packet.images.filter(p=>!intake.value||packet.selected.includes(p.source.source_version_id)))
const purposeTagMap={install:'installation',use:'operation',manual:'manual',fault:'troubleshooting'} as const
const selectedDeviceImage=computed(()=>device.value?images.value.find(p=>p.grant.binding_id===device.value):undefined)
const restrictedDeviceImage=computed(()=>{
  const p=selectedDeviceImage.value
  if(!p||!p.grant.purpose_tags.length||p.grant.purpose_tags.includes('manual'))return undefined
  const needed=new Set(rows.value.map(t=>purposeTagMap[t.category]))
  return [...needed].some(tag=>!p.grant.purpose_tags.includes(tag))?p:undefined
})
function setAllVisibility(next:[]|['public','assistant']){
  if(!intake.value)return
  for(const t of intake.value.targets)t.visibility=next.length?['public','assistant']:[]
  changedPreview.value=true
}
function allowDeviceAll(){
  const p=restrictedDeviceImage.value
  if(!p)return
  return act(()=>packet.changeGrant(p,[]))
}
const rows=computed<DraftTarget[]>(()=>intake.value?.targets||draft.value?.targets.filter(t=>t.valid)||[])
const gaps=computed(()=>sectionKeys.flatMap(category=>{
  const packet=intake.value??draft.value
  if(!packet)return []
  const hint=sectionStatus(category,packet.applicability,packet.targets.some(t=>t.category===category))
  return hint?[{title:guideSections[category],...hint}]:[]
}))
const linkTargets=computed(()=>[...intake.value?.targets||[],...draft.value?.targets.filter(t=>t.valid)||[]])
const visible=computed(()=>sectionKeys.filter(s=>rows.value.some(t=>t.category===s&&t.visibility.length)).map(s=>guideSections[s]))
const needChoice=computed(()=>intake.value&&!intake.value.selected&&intake.value.models.length>1)
const unresolved=computed(()=>intake.value?.conflicts[0])
const flags=computed(()=>(intake.value||draft.value)?.pending_codes||[])
const deferred=ref<DraftTarget[]>([])
const replacements=ref<Record<string,Replacement>>({})
function pickReplacement(t:DraftTarget,r?:Replacement){
  if(r)replacements.value[t.key]=r
  else delete replacements.value[t.key]
  t.visibility=[]
  changedPreview.value=true
}
function invalidChanges(list:DraftTarget[]){
  if(!draft.value||!intake.value)return ''
  const ids=new Set<string>()
  for(const t of list){
    const r=replacements.value[t.key]
    if(draft.value.targets.some(p=>p.valid&&p.item_id!==r?.item_id&&(t.title===p.title||
      p.binding_id===t.binding_id&&p.line===t.line)))return '请为「'+t.title+'」指定原稿，或先暂缓本项。'
    if(!r)continue
    const p=draft.value.targets.find(p=>p.item_id===r.item_id)
    if(!p||r.expected_rev!==p.rev||p.category!==t.category||p.valid&&(p.scope!==t.scope||p.kind!==t.kind))
      return '原稿的修订或范围已变化，请重新选择。'
    if(ids.has(r.item_id))return '同一原稿只能替换一次，请核对选择。'
    if(r.replace_restricted&&(t.visibility.length||t.related||t.photo_id||device.value))
      return '受限目标需要先补交不含图片、关联的纯文字内部稿。'
    ids.add(r.item_id)
  }
  return ''
}
const changeWarning=computed(()=>invalidChanges(rows.value))
function rebase(){
  if(!intake.value||!conflictHead.value)return
  draft.value=conflictHead.value
  conflictHead.value=undefined
  replacements.value={}
  rows.value.forEach(t=>{t.visibility=[]})
  message.value='保留了本次文字和选图，请按新修订重新指定原稿、关联和用途。'
  top()
}
function replaceEvidence(){
  if(!draft.value||!editing.value||intake.value||!window.confirm('先保留已保存的原稿。编辑中尚未保存的变动会丢失，继续补交新依据吗？'))return
  editing.value=undefined
  conflictHead.value=undefined
  packet.selected=[]
  adjust()
  message.value='请交包含完整型号和新依据的资料。保存前选择对应原稿并核对差异。'
}
const manualKeys=new Set<string>()
function toLookup(){
  if(!draft.value||intake.value)return
  requestLookup(draft.value.product_id)
  close()
}
function defer(t:DraftTarget){
  const d=intake.value
  if(!d||unresolved.value)return
  if(d.targets.some(x=>x.related===t.key)){
    error.value='其他内容仍关联本项，请先解除关联或先暂缓引用它的内容。'
    top()
    return
  }
  d.targets=d.targets.filter(x=>x.key!==t.key)
  deferred.value.push({...t,visibility:[]})
}
function resume(t:DraftTarget){
  if(!intake.value)return
  intake.value.targets.push(t)
  deferred.value=deferred.value.filter(x=>x.key!==t.key)
}
const saveToken=replayKey(),reviewToken=replayKey(),freezeToken=replayKey()
let controller:AbortController|undefined
let alive=true
function contactSaved(contact:Record<string,string>,version:string){
  if(draft.value)Object.assign(draft.value,{live_contact:contact,contact_version:version})
}
function uploadStepImage(file:File,slot:'photo'|'wrong',done:(bindingId?:string)=>void){
  return act(async()=>{
    const context=intake.value, row=editing.value, receipt=lookupKey()
    try{
      if(context&&lastRequest.bindings.length>=BATCH_LIMIT)throw new Error('本轮已满 16 件。可先存回初稿，下一轮再添加图片。')
      if(!/\.(?:png|webp|jpe?g)$/i.test(file.name))throw new Error('请选用 JPG、PNG 或 WebP 图片。')
      // 附件收件独立于更换文字来源。只接受此请求的实收回执，不回退到之前的图。
      const [uploaded]=await packet.send([{file,receipt}],true)
      const failed=packet.errors.find(j=>j.receipt===receipt)
      if(failed){packet.dismiss(failed);throw new Error(failed.error||'上传失败，请检查图片格式与大小。')}
      if(!uploaded||!isImage(uploaded))throw new Error('未能确认本次图片，原稿未改变。')
      if(!alive||editing.value!==row)return
      const same=packet.selection.find(p=>p.source.digest===uploaded.source.digest)
      if(same&&!displayable(same))throw new Error('同一张图已在本轮，尚无展示许可。请在资料中单独核对用途。')
      if(same&&slot==='wrong')throw new Error('错误示例需选用不同图片，请核对后重试。')
      const image=same||uploaded
      if(!same)await packet.authorize(image,true)
      if(!displayable(image))throw new Error('取得展示许可后才能使用。')
      await packet.preview(image)
      if(!alive||editing.value!==row||intake.value!==context)return
      if(!packet.urls[image.grant.binding_id])throw new Error('图片无法核对，请重新选择。')
      if(context&&!same){
        const {binding_id,grant_rev}=image.grant
        const next={...lastRequest,bindings:[...lastRequest.bindings,{binding_id,grant_rev}]}
        const result=await inspectIntake(next,new AbortController().signal)
        if(!alive||editing.value!==row||intake.value!==context)return
        if(result.selected!==context.selected||!result.files.some(f=>f.binding_id===binding_id&&f.status==='image')
            ||!context.files.every(f=>result.files.some(n=>n.binding_id===f.binding_id&&n.status===f.status
              &&JSON.stringify(n.lines)===JSON.stringify(f.lines))))throw new Error('文字依据或适用机型已变化，请重新核对。')
        context.digest=result.digest
        context.files=result.files
        lastRequest=next
        packet.selected.push(image.source.source_version_id)
        persist()
      }
      done(image.grant.binding_id)
    }catch(e){done();throw e}
  })
}
function top(){frame.value?.scrollTo(0,0)}
function changePurpose(t:DraftTarget,permission:'public'|'assistant',event:Event){
  t.visibility=visibilityChange(t.visibility,permission,event)
  changedPreview.value=true
}
watch([()=>model.value.code,()=>model.value.brand,()=>model.value.name,device],()=>{
  if(!intake.value?.targets.some(t=>t.visibility.length))return
  intake.value.targets.forEach(t=>{t.visibility=[]})
  changedPreview.value=true
  message.value='产品或整机图已变，请重新核对每项用途。'
},{flush:'sync'})
async function act(fn:()=>Promise<void>){
  if(busy.value)return
  busy.value=true
  error.value=''
  try{await fn()}catch(e){
    if(alive&&ready.value&&stage.value===2&&!snapshotId.value&&e instanceof ApiError&&[401,403,404,409,410,423].includes(e.status)){
      try{await checkAccess()}catch{ /* 已清空无法继续核验的页面，保留原始请求的错误提示。 */ }
    }
    if(alive){error.value=readableError(e);top()}
  }finally{busy.value=false}
}
function persist(){
  if(!alive||identity!==pendingKey(key))return
  const previous=pendingAt()
  const stored=writePending(productId.value,packet.selected.length||snapshotId.value||packet.unconfirmed.length?{
    sources:packet.selected,unconfirmed:packet.unconfirmed,product_id:productId.value,snapshot_id:snapshotId.value||undefined,
    stage:snapshotId.value?'trial':stage.value===1?'files':'work',receipt_key:receiptKey.value||undefined,
  }:undefined)
  if(stored&&productId.value&&previous&&(previous.product_id===productId.value||
      (!key&&!previous.product_id&&previous.sources.every(id=>packet.selected.includes(id))&&
        (previous.unconfirmed||[]).every(id=>packet.unconfirmed.includes(id)))))writePending(undefined)
  if(!stored)message.value='浏览器无法暂存位置，已收原件可从本店收件箱重新选择。'
}
watch(()=>packet.unconfirmed.join(','),()=>{if(ready.value&&!signed.value&&!probe.value)persist()},{flush:'sync'})
function forget(){
  if(!window.confirm('只清除本次续办位置，已存入本店的原件与私稿会保留。确定退出吗？'))return
  clearPending()
  emit('close',draft.value?.product_id)
}
const dirty=computed(()=>!!editing.value||unsubmitted.value||changedPreview.value)
const allowLeave=()=>!signBusy.value&&(!dirty.value||window.confirm('尚未保存到私稿的改写或未提交的文字会丢失，确定退出吗？'))
function beforeUnload(e:BeforeUnloadEvent){
  if(!dirty.value&&!packet.uploading&&!busy.value&&!signBusy.value)return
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
function closePrivateView(){
  editing.value=undefined
  conflictHead.value=undefined
  changedPreview.value=false
  trace.value=false
  consent.value=false
  intake.value=undefined
  device.value=undefined
  for(const url of Object.values(packet.urls))URL.revokeObjectURL(url)
  packet.urls={}
  packet.inbox=[]
}
async function checkAccess(){
  checking.value=true
  try{
    if(intake.value){
      // 只核对原许可头，不用旧同意再次解析资料。
      await packet.load()
      const current=lastRequest.bindings.every(b=>packet.selection.some(p=>
        p.grant.binding_id===b.binding_id&&p.grant.grant_rev===b.grant_rev))
      if(current)return
      const selected=[...packet.selected]
      closePrivateView()
      await packet.load()
      packet.restore(selected)
      stage.value=1
      message.value='授权已变化，已关闭旧预览。请重新选择有效原件。'
      return
    }
    if(!draft.value)return
    const current=await getDraft(draft.value.product_id)
    if(!alive||JSON.stringify(current)===JSON.stringify(draft.value))return
    const old=editing.value&&draft.value.targets.find(t=>t.key===editing.value?.key)
    const next=old&&current.targets.find(t=>t.item_id===old.item_id)
    if(old&&(!next?.valid||next.binding_id!==old.binding_id||next.line!==old.line)){
      closePrivateView()
      message.value='编辑依据已变或受限，已关闭旧稿。请核对授权。'
      await packet.load()
      packet.restore(packet.selected)
    }else if(old&&next&&old.rev!==next.rev){
      conflictHead.value=current
      message.value='本项已有新修订，请核对最新稿和用途。'
    }else{
      message.value='稿件或授权已更新，请重新核对本次选择。'
    }
    setDraft(current)
  }catch(e){
    closePrivateView()
    draft.value=undefined
    ready.value=false
    throw e
  }finally{checking.value=false}
}
function refreshAccess(){
  if(!ready.value||probe.value||snapshotId.value||stage.value!==2||document.hidden)return
  return act(checkAccess)
}
function openEditor(t:DraftTarget){
  return act(async()=>{
    if(intake.value)editing.value=t
    else{
      await checkAccess()
      const current=draft.value?.targets.find(r=>r.key===t.key)
      if(!current?.valid||!('rev' in t)||current.rev!==t.rev)return
      editing.value=current
    }
    top()
  })
}
async function preview(id?:string){
  const p=packet.images.find(p=>p.grant.binding_id===id)
  if(p)try{await packet.preview(p)}catch{error.value='图片无法读取，请检查原件和展示许可。'}
}
function resumeTrial(){
  const pending=draft.value?.pending_trial
  if(!pending||!draft.value?.can_trial)return
  snapshotId.value=pending.snapshot_id
  stage.value=3
  persist()
  top()
}
function init(){
  return act(async()=>{
    if(probe.value&&props.product){
      const p=props.product
      model.value={code:p.model_code,name:p.name_i18n.zh,brand:p.brand_name_i18n.zh}
    }else{
      if(productId.value)setDraft(await getDraft(productId.value))
      const pinned=[...saved?.sources||[]]
      if(draft.value?.device_source_id)pinned.push(draft.value.device_source_id)
      await packet.load(false,pinned)
      if(props.mode!=='current'||saved?.stage==='files'&&!props.targetId)packet.restore(saved?.sources||[])
      await packet.reconcile(saved?.unconfirmed||[])
      await preview(device.value)
      if(draft.value&&saved?.snapshot_id&&saved.receipt_key){
        stage.value=3
        snapshotId.value=saved.snapshot_id
        receiptKey.value=saved.receipt_key
      }else if(draft.value&&props.mode==='edit'&&props.targetId){
        stage.value=2
        editing.value=draft.value.targets.find(t=>t.item_id===props.targetId&&t.valid)
        if(!editing.value)message.value='本项的依据已变化，请先检查原件。'
      }else if(draft.value?.pending_trial&&(props.mode==='trial'||(
          props.mode!=='current'&&saved?.snapshot_id===draft.value.pending_trial.snapshot_id))){
        resumeTrial()
      }else if(draft.value&&props.mode!=='current'&&saved?.stage!=='files'){
        if(saved?.snapshot_id||props.mode==='trial')message.value='原清单已变更、过期或试用暂未开放。请重新核对本稿。'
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
  const src=intake.value?.models.find(m=>m.code===code)?.origin
  const doc=intake.value?.files.find(f=>f.binding_id===src?.binding_id)
  const row=doc?.lines.find(l=>l.line===src?.line)
  if(doc&&row)return doc.name+' · '+(row.position||'第 '+row.line+' 行')+' · '+row.text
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
      const existing=choice?.product_id&&!draft.value?await getDraft(choice.product_id):undefined
      if(signal.aborted||!alive||identity!==pendingKey(key))return
      if(existing)setDraft(existing)
      if(choice&&draft.value&&choice.code!==draft.value.model_code)throw new Error('原件型号与正在整理的产品不一致，请更换资料或另建产品。')
      deferred.value=[]
      replacements.value={}
      manualKeys.clear()
      checkedLayouts.value=[]
      model.value=choice?{...choice,name:choice.name||draft.value?.name||'',brand:choice.brand||draft.value?.brand||''}:
        draft.value?{code:draft.value.model_code,name:draft.value.name,brand:draft.value.brand}:{code:'',name:'',brand:''}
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
function resolve(key?:string){
  if(!intake.value||!unresolved.value)return
  const c=unresolved.value
  intake.value.targets=intake.value.targets.filter(t=>t.title!==c.title||t.key===key)
  intake.value.conflicts.shift()
}
function add(){
  const f=intake.value?.files.find(f=>f.status==='read'&&f.lines.length)
  if(!f){error.value='请先选择一份文字原件。';top();return}
  const temp=lookupKey()
  manualKeys.add(temp)
  editing.value={
    key:temp,binding_id:f.binding_id,line:f.lines[0]?.line||1,category:'manual',kind:'reference',scope:'product',visibility:[],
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
      else list[index]={...target,guidance:list[index]?.guidance}
      changedPreview.value=true
    }else if(draft.value){
      const d=draft.value
      if(conflictHead.value||!d.targets.some(t=>t.key===target.key&&t.valid))throw new Error('原件或修订已变化，请核对最新稿。')
      const current=d.targets.find(t=>t.key===target.key)!
      const grant=target.photo_id!==current.photo_id?images.value.find(p=>p.grant.binding_id===target.photo_id)?.grant:undefined
      const replacement=grant?{binding_id:grant.binding_id,grant_rev:grant.grant_rev}:undefined
      const updated=await editDraft(d.product_id,target,d.revision,saveToken({revision:d.revision,target,replacement}),replacement)
      if(!alive||identity!==pendingKey(key))return
      setDraft(updated)
      message.value='已保存新修订，请重新核准本项及用途。线上内容仍按已发布版提供。'
    }
    editing.value=undefined
    top()
  })
}
function adopt(only?:DraftTarget){
  return act(async()=>{
    const d=intake.value!
    if(only&&(only.related||d.targets.some(t=>t.related===only.key))){
      throw new Error('这项与其他指南有关联。请先回到初稿核对并一起保存，或取消关联后单独保存。')
    }
    const chosen=only?[only]:d.targets
    if(!layoutReady(chosen))throw new Error('请先对照原图核实顺序。')
    const layouts=layoutFiles(chosen)
    const layout_checks=layouts.length?Object.fromEntries(layouts.map(f=>[f.binding_id,f.visual_pages!])):undefined
    const problem=invalidChanges(chosen)
    if(problem)throw new Error(problem)
    const choices=Object.fromEntries(chosen.filter(t=>replacements.value[t.key]).map(t=>[t.key,replacements.value[t.key]!]))
    const marked=chosen.filter(t=>manualKeys.has(t.key)).map(t=>t.key)
    const body={...lastRequest,layout_checks,replacements:Object.keys(choices).length?choices:undefined,manual_keys:marked.length?marked:undefined,digest:d.digest,model_code:model.value.code,name:model.value.name,brand:model.value.brand,
      targets:(only?[only]:d.targets).map(draftPayload),product_id:productId.value,expected_revision:draft.value?.revision,device_id:device.value}
    try{
      const saved=await adoptIntake({...body,request_key:saveToken(body)})
      if(!alive||identity!==pendingKey(key))return
      setDraft(saved)
    }catch(e){
      if(draft.value&&e instanceof ApiError&&e.status===409){
        const current=await getDraft(draft.value.product_id)
        if(current.revision!==draft.value.revision)conflictHead.value=current
      }
      throw e
    }
    editing.value=undefined
    if(only){
      d.targets=d.targets.filter(t=>t.key!==only.key)
      if(d.targets.length){
        changedPreview.value=true
        message.value='已单独保存「'+only.title+'」到私稿。其余 '+d.targets.length+' 项仍待采纳。'
        persist()
        top()
        return
      }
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
    if(items.some(t=>t.related&&!items.some(dest=>dest.item_id===t.related&&dest.rev===t.related_rev))){
      throw new Error('还需勾选对应修订的后续指南，或先编辑本项取消关联。')
    }
    if(reviews.length){
      for(const r of reviews){
        const row=d.targets.find(t=>t.item_id===r.item_id&&t.rev===r.rev)
        if(!row?.valid||!r.confirmed||JSON.stringify(row.visibility)!==JSON.stringify(r.visibility)){
          throw new Error('用途、依据或修订已变，请重新核对。')
        }
      }
      d=await reviewDraft(d.product_id,reviews,reviewToken({reviews}))
      setDraft(d)
      message.value='已按职责登记本次核准。'
    }else if(items.length){
      d=await getDraft(d.product_id)
      if(JSON.stringify(d)!==JSON.stringify(draft.value)){
        setDraft(d)
        throw new Error('稿件或授权已变化，请重新勾选本次试用内容。')
      }
    }
    if(!items.length){top();return}
    const selected_items=items.map(t=>{
      const current=d.targets.find(r=>r.item_id===t.item_id&&r.rev===t.rev)
      if(!current?.approved||!current.valid||!visibilityOf(current.visibility).length
          ||JSON.stringify(current.visibility)!==JSON.stringify(t.visibility)){
        throw new Error('仅可试用已核准且允许买家查看的当前修订，请重新核对。')
      }
      return {item_id:t.item_id,rev:t.rev,audience_keys:d.audience_keys}
    })
    const svcWork=await apiGetProductWork(d.product_id,{item_kind:'service'}).catch(()=>null)
    const wp=svcWork?.items.find(it=>it.stable_key==='warranty_policy'&&!it.archived_at)
    const remove_items:Array<{item_id:string;audience_key:string}>=[]
    if(wp){
      if(wp.approval.status==='approved'){
        selected_items.push({item_id:wp.item_id,rev:wp.head_rev,audience_keys:d.audience_keys})
      }else if(d.state_event_id){
        for(const audience_key of d.audience_keys){
          remove_items.push({item_id:wp.item_id,audience_key})
        }
      }
    }
    const body={
      base_event_id:d.state_event_id,
      retain_from_base:true,
      selected_items,
      ...(remove_items.length?{remove_items}:{}),
    }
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
function clearPending(){
  writePending(productId.value)
  if(productId.value&&pendingAt()?.product_id===productId.value)writePending(undefined)
}
function finish(receipt:PublicationDTO){
  signed.value=true
  draft.value!.state_event_id=receipt.event_id
  clearPending()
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
onMounted(()=>{
  window.addEventListener('beforeunload',beforeUnload)
  document.addEventListener('visibilitychange',refreshAccess)
  void init()
})
onBeforeUnmount(()=>{
  alive=false
  cancel()
  window.removeEventListener('beforeunload',beforeUnload)
  document.removeEventListener('visibilitychange',refreshAccess)
})
</script>
<style scoped>
fieldset{min-width:0;margin:0;padding:12px;border:1px solid var(--line);border-radius:8px}
legend{max-width:100%;overflow-wrap:anywhere;font-size:13px;font-weight:600}
</style>
