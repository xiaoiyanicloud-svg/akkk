<template>
  <div class="row between"><h1>私下试走</h1><button class="cmd" :disabled="busy" @click="emit('cancel')">退出本次试走</button></div>
  <div class="hand">
    <article class="sheet">
      <div class="band"><b>请按这张任务单操作</b></div>
      <div class="pad col">
        <h2>{{ trialCase.task_title }}</h2>
        <div class="copy">{{ instruction }}</div>
        <small>使用冻结的内容。试走不保存买家结果，不受理真实申请。</small>
        <div v-if="error" class="warn stack" role="alert">{{ error }}<button class="plain" :disabled="busy" @click="start">重新试走</button></div>
        <div v-if="canPass" class="note stack" role="status">已走到任务终点，请确认实际去向与预期一致。
          <button class="cmd main" :disabled="busy" @click="check('pass')">确认此项通过</button>
        </div>
        <details v-if="session && (error || canPass)"><summary>记录问题</summary>
          <div class="stack"><input v-model.trim="reason" aria-label="试走问题" maxlength="180" placeholder="请说明实际看到的问题" />
            <button class="cmd" :disabled="busy || !reason" @click="check('fail')">标记未通过</button></div>
        </details>
      </div>
    </article>
    <div class="trial-body">
      <GuideLookup v-if="view" :key="generation" mode="trial" :snapshot="view" :busy="busy" :transition="transition"
        :target="String(trialCase.path_kind) === 'lookup_failed' ? undefined : 'lookup'" :load-private-image="apiLoadTrialImage" />
      <p v-else-if="busy">正在载入私有指南…</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import GuideLookup from '@shared/task-runner/GuideLookup.vue'
import type { SharedTaskSnapshot, LookupAction } from '@shared/task-runner/taskRunnerModel'
import { ApiError, apiStartTrialSession, apiLoadTrialImage, apiRecordReleaseCheck } from '../../utils/api'
import type { RequiredTrialDTO } from '../../types'
import { trialLookupEvent, lookupKey } from './lookupStudio'
const props = defineProps<{productId:string,snapshotId:string,manifestDigest:string,trialCase:RequiredTrialDTO}>()
const emit = defineEmits<{cancel:[], recorded:[result:string]}>()
const view = ref<SharedTaskSnapshot>()
const busy = ref(false)
const session = ref('')
const error = ref('')
const reason = ref('')
const canPass = ref(false)
const generation = ref(0)
const expected = ref('')
const instruction = computed(()=> String(props.trialCase.path_kind) === 'lookup_failed' ? '选择换后提示仍亮，已查过就直接交给客服。'
  : String(props.trialCase.path_kind) === 'lookup_unknown' ? '看不清面板时交给客服，不展示任一专用标记。' : expected.value || '核对完整包装标记与服务方式。')
const params = {manifest_digest:props.manifestDigest,audience_key:props.trialCase.audience_key,case_key:props.trialCase.case_key}
async function begin(){
  canPass.value = false
  session.value = ''
  const res = await apiStartTrialSession(props.productId,props.snapshotId,{...params,request_key:lookupKey()})
  session.value = res.session_id
  const snapshot = res.trial_view as SharedTaskSnapshot
  const answer = snapshot.lookup?.answer
  if (answer) expected.value = '显示 '+answer.marking+(answer.professional?'，由专业人员处理':'，不给更换结论')
  return snapshot
}
async function start(){
  busy.value = true
  error.value = ''
  view.value = undefined
  generation.value++
  try {view.value = await begin()}
  catch(e) {error.value = e instanceof Error ? e.message : '无法读取试走版本'}
  finally {busy.value = false}
}
async function transition(action:LookupAction):Promise<SharedTaskSnapshot|null>{
  if (busy.value || !session.value || !view.value || error.value) return null
  busy.value = true
  canPass.value = false
  const send = (type:Parameters<typeof trialLookupEvent>[3],payload:object)=>trialLookupEvent(props.productId,props.snapshotId,session.value,type,payload)
  try {
    if (action.type === 'reset') {
      const fresh = await begin()
      view.value = fresh
      return fresh
    }
    let result
    if (action.type === 'answer') {
      const selected = await send('select_panel',{variant:action.variant})
      const answer = (selected.trial_view || view.value).lookup?.answer
      if (!answer || answer.variant !== action.variant) throw new Error('所选面板不属于本次任务。')
      const {variant, marking, item_id, rev} = answer
      result = await send('read_answer',{variant,marking,item_id,rev})
    } else {
      if (action.type === 'failed') await send('report_failed',{})
      else await send('select_panel',{variant:'unknown'})
      result = await send('lookup_handoff',{reason:action.type})
    }
    if (result.trial_view) view.value = result.trial_view
    canPass.value = result.progress.can_pass === true
    return view.value
  } catch(e) {
    if (e instanceof ApiError && [403,409,423].includes(e.status)) {
      view.value = undefined
      expected.value = ''
      session.value = ''
    }
    error.value = e instanceof Error ? e.message : '试走记录未完成，请重新试走。'
    return null
  } finally {busy.value = false}
}
async function check(result:'fail'|'pass'){
  if (busy.value || (result==='pass' && !canPass.value)) return
  busy.value = true
  try {
    await apiRecordReleaseCheck(props.productId,props.snapshotId,{...params,request_key:lookupKey(),
      result,trial_session_id:session.value,executor_kind:'human_trial',observed:result==='pass'?{external_links_count:0}:{reason:reason.value}})
    emit('recorded',result)
  } catch(e) {
    error.value = e instanceof Error ? e.message : '未记录试走结果'
    canPass.value = false
  } finally {busy.value=false}
}
onMounted(start)
</script>
<style scoped>
.trial-body { width: 100%; border: 1px solid #eaecf0; border-radius: 14px; overflow: clip; background: #fff; }
</style>
