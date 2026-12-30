<template>
  <div v-if="error" class="warn stack" role="alert">{{ error }}
    <button v-if="pending" class="plain" :disabled="busy" @click="recover">查询本次签发回执</button>
    <button v-else class="plain" :disabled="busy" @click="retry">重新核对</button>
  </div>
  <template v-if="history || receipt">
    <div v-if="receipt" class="note row between" role="status">第 {{ receipt.release_no }} 版已签发，{{ receipt.check_ids.length }} 条路径已核对。
      <button class="plain" @click="emit('navigate','home')">返回产品总览</button></div>
    <div class="row between"><h1>版本记录</h1><span class="status" :class="{live:current?.action === 'publish'}">{{ current?.action === 'suspend' ? '暂停分发' : current?.release_no ? '线上第 '+current.release_no+' 版' : edition }}</span></div>
    <article class="sheet">
      <div class="band row between"><b>正式入口　/　{{ product.model_code }}</b><small>{{ channelName }}</small></div>
      <div class="pad col">
        <h2>{{ current?.action === 'suspend' ? '已暂停所有正式指导' : studio.online.length ? studio.online.map(formatRow).join('，') : edition }}</h2>
        <small>机身码与客服入口共用当下的有效内容。已受理的记录仍保留。</small>
        <div v-if="current?.action === 'suspend'" class="row"><small>恢复前需重新核对范围、试走并签发。</small><button class="cmd" @click="emit('legacy')">检查历史版本</button></div>
        <div v-else-if="ask" class="note stack">
          <b>将停止整款分发。原聊天和买家本地保存的内容无法收回。</b>
          <input v-model.trim="reason" maxlength="200" placeholder="填写暂停原因" aria-label="暂停原因" />
          <div class="row"><button class="cmd main" :disabled="!reason || busy" @click="suspend">确认暂停</button>
            <button class="plain" :disabled="busy" @click="ask = false">取消</button></div>
        </div>
        <div v-else class="row">
          <a v-if="previewUrl && current" class="cmd main" :href="previewUrl" target="_blank" rel="noopener">回读买家页面</a>
          <button v-if="studio.drafts.length||studio.online.length" class="cmd" @click="emit('navigate','operation')">查看适配差异</button>
          <button v-if="current" class="plain" @click="ask=true">暂停分发</button>
        </div>
      </div>
      <ProductEntryPanel v-if="!ask" :key="JSON.stringify([id, current?.event_id, studio.channel, verified])" @verify="verifyCurrent"
        :product-id="id" :model="product.model_code" :channel="studio.channel"
        :event-id="current?.action === 'publish' ? current.event_id : undefined" />
    </article>
    <div v-if="available && !available.service && current?.action==='publish'" class="note row between">
      适配查询已发布。专业服务仍需单独发布。<button class="plain" @click="emit('navigate','receipt')">补齐售后依据</button>
    </div>
    <article class="sheet">
      <div class="band row between"><b>操作记录</b><button class="plain" @click="emit('legacy')">其他任务与恢复</button></div>
      <p v-if="!events.length" class="pad">还没有发布记录。</p>
      <div v-for="e in events" :key="e.event_id" class="listrow"><History :size="16" />
        <div class="fill"><b>{{ e.action === 'suspend' ? '暂停整款' : '第 '+e.release_no+' 版 · '+ e.authorized_name+'授权' }}</b>
          <small>{{ e.occurred_at ? new Date(e.occurred_at).toLocaleString('zh-CN',{hour12:false}) : '' }}　{{ e.reason || e.authorization_ref }} {{ e.check_ids.length ? e.check_ids.length+' 条已试走' : '' }}</small>
        </div>
        <span class="status" :class="{live:e.event_id===stateId}">{{ e.event_id===stateId ? '当前' : '历史' }}</span>
      </div>
    </article>
  </template>
  <template v-else-if="running && preview">
    <LookupTrial v-if="String(running.path_kind).startsWith('lookup_')" :trial-case="running" :product-id="product.id"
      :snapshot-id="preview.snapshot.snapshot_id" :manifest-digest="preview.snapshot.manifest_digest"
      @cancel="running = undefined" @recorded="recorded" />
    <CandidateTrialRunner v-else :product-id="product.id" :model-code="product.model_code" :snapshot-id="preview.snapshot.snapshot_id"
      :manifest-digest="preview.snapshot.manifest_digest" :trial-case="running" :slice-data="preview.slices[running.audience_key]"
      @cancel="running = undefined" @recorded="recorded" />
  </template>
  <template v-else-if="!preview && (!draft?.tech || (draft.rev===available?.rev && !draft.deferred_service))">
    <h1>试走与发布</h1>
    <div class="note row between">{{ !draft ? '没有待发布的适配私稿。' : !draft.tech ? '请先登记技术适配。' : '本款当前内容已发布。' }}
      <button class="cmd main" @click="emit('navigate',draft?'receipt':'operation')">{{ draft ? '查看回执' : '准备资料' }}</button></div>
    <div class="row"><button class="cmd" @click="emit('legacy')">其他任务试走与发布</button></div>
  </template>
  <template v-else-if="draft">
    <GuideProgress :step="signing ? 4 : 3" />
    <template v-if="!preview">
      <h1>确认本次发布范围</h1>
      <article class="sheet">
        <div class="band"><b>本次带给买家的内容</b></div>
        <div class="pad col">
          <div v-if="canChoose" class="seg">
            <button :disabled="busy" :aria-pressed="includeService" @click="includeService = true">适配与服务</button>
            <button :disabled="busy" :aria-pressed="!includeService" @click="includeService = false">仅适配查询</button>
          </div>
          <span v-else class="status live">{{ includeService ? available ? '补充专业服务' : '适配与服务' : '仅适配查询' }}</span>
          <div class="copy">{{ releaseText }}</div>
          <div class="row">
            <button v-if="!draft.service && !draft.deferred_service" class="plain" @click="emit('navigate','receipt')">补充售后依据</button>
            <button class="plain" @click="emit('navigate','receipt')">返回核准记录</button>
          </div>
        </div>
      </article>
      <article class="sheet">
        <div class="band row between"><b>{{ product.model_code }}　/　{{ channelName }} · 中文</b><small>基于{{ edition }}</small></div>
        <button class="listrow" @click="emit('navigate','operation')"><Droplet :size="17" /><span class="fill"><b>适配查询</b>
          <small>{{ retained.map(r=>r.variant+'沿用 '+r.marking+'。').join('') }}{{ draft.variant }}查 {{ draft.marking }}。</small></span>
          <span class="status live">{{ available?.marking === draft.marking ? '沿用' : available ? '更新' : '新增' }}</span><ChevronRight :size="15" />
        </button>
        <div class="listrow"><CircleHelp :size="17" /><span class="fill"><b>换后提示仍亮</b>
          <small>{{ includeService ? draft.variant+'款由专业人员处理。' : draft.variant+'款只给通用人工核实入口。' }}</small></span>
          <span class="status" :class="{live:includeService}">{{ includeService ? '更新' : '本次不发' }}</span>
        </div>
        <div class="listrow"><BookOpen :size="17" /><span class="fill"><b>面板图解</b><small>未认款时不提供对应耗材结论。</small></span><span class="status">共同依据</span></div>
        <div v-for="r in deferred" :key="r.item_id" class="listrow"><span class="fill"><b>{{ r.variant }}款工作稿</b></span><span class="status">本次不发</span></div>
      </article>
      <div v-if="retainLocked" class="warn stack" role="status">
        <b>暂不能合并试走</b>
        本款已发布新版指南，新增适配查询需保留并复核原指南。当前环境未开放新版试走，已登记的回执仍在私稿中，买家继续使用原版。
        <button class="plain" @click="emit('navigate','receipt')">回到本款回执</button>
      </div>
      <div v-else-if="!authorized" class="warn row between">面板或整机图缺少展示许可，暂不能开始试走。<button class="plain" @click="emit('navigate','source')">查看图片许可</button></div>
      <div v-else class="note row between"><span class="fill">不会覆盖其他私稿。试走期间依据有变化，须重新准备。</span>
        <button class="cmd main" :disabled="busy || !!error" @click="freeze">冻结内容并试走</button>
      </div>
      <div class="row"><button v-if="resume && authorized && !retainLocked" class="plain" :disabled="busy" @click="resumeTrial(resume)">继续上次冻结的试走</button>
        <button class="plain" @click="emit('legacy')">其他任务发布</button></div>
    </template>
    <template v-else-if="blocked">
      <h1>这份试走内容已失效</h1>
      <div class="warn stack" role="alert">发布范围、原件授权或工作稿已经变化。请核对后重新冻结并逐项试走。
        <p v-for="(reasons,id) in preview.invalid_items" :key="id">{{ reasons.join('，') }}</p>
        <p v-for="stale in preview.stale_items" :key="stale.item_id">冻结时为修订 {{ stale.frozen_rev }}，当前为 {{ stale.current_rev || '已删除' }}</p>
      </div>
      <button class="cmd" @click="reset">重新确认发布范围</button>
    </template>
    <template v-else-if="!signing">
      <div class="row between"><h1>按买家路径试走</h1><small>已通过 {{ passed }} / {{ trials.length }}</small></div>
      <article class="sheet">
        <div class="band row between"><b>本次必须检查</b><small>私有试走</small></div>
        <button v-for="t in trials" :key="t.case_key" class="listrow" :disabled="busy || !!error" @click="running = t; emit('top')">
          <CirclePlay :size="17" /><span class="fill"><b>{{ t.task_title }}</b><small>{{ trialLabel(t) }}</small></span>
          <span class="status" :class="{live:t.latest_result === 'pass'}">{{ t.latest_result === 'pass' ? '已通过' : t.latest_result === 'fail' ? '重新试走' : '去试走' }}</span><ChevronRight :size="16" />
        </button>
      </article>
      <div class="row"><button class="cmd main" :disabled="!allPassed || busy || !!error" @click="signing = true">查看并授权发布</button>
        <button class="plain" :disabled="busy" @click="reset">重新选范围</button></div>
    </template>
    <template v-else>
      <h1>授权本次发布</h1>
      <article class="sheet">
        <div class="band row between"><b>负责人确认</b><small>{{ trials.length }} 条路径已核对</small></div>
        <div class="pad col">
          <h2>{{ product.model_code }}　/　{{ channelName }} · 中文</h2>
          <div class="copy">{{ releaseText }}</div>
          <small>入口地址不变。无法确认款式时只提供人工核实。</small>
          <div class="cols2">
            <label class="field">厂家授权人<input v-model.trim="name" maxlength="64" :disabled="busy || !!pending" /></label>
            <label class="field">授权凭据编号（选填）<input v-model.trim="reference" maxlength="128" :disabled="busy || !!pending" /></label>
          </div>
          <label class="tick"><input v-model="agreed" type="checkbox" :disabled="busy || !!pending" />我已核对适用范围、厂家依据与服务方式，确认内容准确并授权发布。</label>
          <div class="row"><button class="cmd main" :disabled="!name || !agreed || busy || !allPassed || !!error || !!pending" @click="publish">授权发布</button>
            <button class="plain" :disabled="busy || !!pending" @click="signing = false; agreed = false">再看一次</button></div>
        </div>
      </article>
    </template>
  </template>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { BookOpen, ChevronRight, Droplet, CircleHelp, History, CirclePlay } from 'lucide-vue-next'
import { apiCreateCandidate, apiPreviewCandidate, apiListPublications, apiListCandidates, apiPublishCandidate, apiSuspendProduct, ApiError } from '../../utils/api'
import type { WorkspaceProduct, RequiredTrialDTO, CandidatePreviewResponse, ReleaseSnapshotDTO, PublicationDTO } from '../../types'
import { lookupKey, publicationReceipt, trialLabel, chooseScope, type LookupRow, type Studio, type DeskSection } from './lookupStudio'
import LookupTrial from './LookupTrial.vue'
import CandidateTrialRunner from './CandidateTrialRunner.vue'
import GuideProgress from './GuideProgress.vue'
import ProductEntryPanel from './ProductEntryPanel.vue'

const props = defineProps<{product:WorkspaceProduct,studio:Studio,draft?:LookupRow,history:boolean,edition:string,channelName:string,previewUrl?:string,retainLocked:boolean}>()
const emit = defineEmits<{navigate:[section:DeskSection], changed:[], scoped:[row:LookupRow], finished:[], legacy:[], top:[]}>()
const id = props.product.id
const busy = ref(false)
const error = ref('')
const pending = ref('')
const preview = ref<CandidatePreviewResponse>()
const resume = ref<ReleaseSnapshotDTO>()
const running = ref<RequiredTrialDTO>()
const signing = ref(false)
const agreed = ref(false)
const name = ref('')
const reference = ref('')
const ask = ref(false)
const reason = ref('')
const events = ref<PublicationDTO[]>([])
const receipt = ref<PublicationDTO>()
const stateId = ref(props.studio.state_event_id)
const verified = ref(0)
function verifyCurrent() {
  return act(async () => {
    await load()
    if (receipt.value?.event_id !== stateId.value) receipt.value = undefined
    verified.value++
    emit('changed')
  })
}
const current = computed(()=>events.value.find(e=>e.event_id === stateId.value))
const available = computed(()=>props.studio.online.find(r=>r.item_id===props.draft?.item_id))
const includeService = ref(Boolean(props.draft?.service || props.draft?.deferred_service))
const canChoose = computed(()=>!available.value && !!(props.draft?.service || props.draft?.deferred_service))
const retained = computed(()=>props.studio.online.filter(r=>r.item_id!==props.draft?.item_id))
const deferred = computed(()=>props.studio.drafts.filter(r=>r.item_id!==props.draft?.item_id && !retained.value.some(x=>x.item_id===r.item_id && x.rev===r.rev)))
const authorized = computed(()=>[props.draft?.photo_id,props.draft?.device_id].filter(Boolean).every(id=>props.studio.sources.some(s=>s.binding_id===id && s.display_allowed)))
function formatRow(r:LookupRow){ return r.variant+'款对应 '+r.marking+(r.service?'，由专业人员处理':'，更换方式向店铺核实') }
const releaseText = computed(()=>retained.value.map(r=>r.variant+'款仍为 '+r.marking+'。').join('')+
  (props.draft ? props.draft.variant+'款对应 '+props.draft.marking+(includeService.value ? '，由专业人员处理。':'，更换方式向店铺核实。') : ''))
const blocked = computed(()=>!!preview.value && (preview.value.snapshot.expired || preview.value.snapshot.base_event_id!==props.studio.state_event_id
  || preview.value.stale_items.length || Object.keys(preview.value.invalid_items).length))
const trials = computed(()=>preview.value?.required_trials || [])
const passed = computed(()=>trials.value.filter(t=>t.latest_result==='pass').length)
const allPassed = computed(()=>!blocked.value && !!trials.value.length && passed.value === trials.value.length)
async function act(fn:()=>Promise<void>){
  if (busy.value) return
  busy.value = true
  error.value = ''
  try { await fn() }
  catch(e){error.value = e instanceof Error ? e.message : '未收到结果，请重试';emit('top')}
  finally {busy.value = false}
}
async function load(){
  const res = await apiListPublications(id)
  events.value = res.items
  stateId.value = res.state_event_id
  if (!props.history && !receipt.value) {
    const {items} = await apiListCandidates(id)
    resume.value = items.find(s=>!s.expired && s.base_event_id===props.studio.state_event_id &&
      s.scope_plan.selected?.length===1 && s.scope_plan.selected[0].item_id===props.draft?.item_id && s.scope_plan.selected[0].rev===props.draft?.rev
      && !s.scope_plan.removed?.length && s.scope_plan.retained_from_event_id===props.studio.state_event_id)
  }
}
async function show(s:ReleaseSnapshotDTO){
  preview.value = await apiPreviewCandidate(id,s.snapshot_id)
  includeService.value = Boolean(props.draft?.service)
  agreed.value = false
  signing.value = false
  emit('top')
}
function resumeTrial(s:ReleaseSnapshotDTO){ return act(()=>show(s)) }
function freeze(){
  if(props.retainLocked)return
  return act(async()=>{
    let row = props.draft!
    if (Boolean(row.service)!==includeService.value) {
      row = await chooseScope(id,row,includeService.value,lookupKey())
      emit('scoped',row)
    }
    const audience_keys = [row.audience_key]
    const payload = {request_key:lookupKey(),base_event_id:props.studio.state_event_id,retain_from_base:true,
      selected_items:[{item_id:row.item_id,rev:row.rev,audience_keys}]}
    const res = await apiCreateCandidate(id,payload)
    await show(res.snapshot)
  })
}
function recorded(){running.value = undefined;return resumeTrial(preview.value!.snapshot)}
function reset(){
  preview.value = undefined
  signing.value = false
  agreed.value = false
  emit('changed')
  emit('top')
}
function retry(){
  if (preview.value) return resumeTrial(preview.value.snapshot)
  emit('changed')
  return act(load)
}
async function finish(e:PublicationDTO){
  receipt.value = e
  pending.value = ''
  preview.value = undefined
  emit('finished')
  emit('changed')
  emit('top')
  await load()
}
function recover(){
  return act(async()=>{
    try {await finish(await publicationReceipt(id,pending.value))}
    catch (e) {
      if (e instanceof ApiError && e.status===404) {
        pending.value = ''
        agreed.value = false
        error.value = '未找到这次回执，请重新核对版本后再签发。'
      } else throw e
    }
  })
}
function publish(){
  return act(async()=>{
    const sn = preview.value!.snapshot
    const key = lookupKey()
    pending.value = key
    try {
      const res = await apiPublishCandidate(id,{request_key:key,base_event_id:sn.base_event_id,snapshot_id:sn.snapshot_id,
        manifest_digest:sn.manifest_digest,authorized_name:name.value,authorization_ref:reference.value,statement_version:'v1.0',agreed:agreed.value})
      await finish(res.publication)
    } catch(e) {
      if (e instanceof ApiError && e.status<500) {
        pending.value = ''
        agreed.value = false
        throw e
      }
      if (!pending.value) throw e
      throw new Error('未收到签发结果，请先查回执。')
    }
  })
}
function suspend(){
  return act(async()=>{
    await apiSuspendProduct(id,{expected_event_id:stateId.value,request_key:lookupKey(),reason:reason.value})
    receipt.value = undefined
    ask.value = false
    emit('changed')
    emit('navigate','history')
    await load()
  })
}
onMounted(()=>act(load))
</script>
