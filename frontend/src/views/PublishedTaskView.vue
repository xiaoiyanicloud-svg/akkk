<template>
  <SharedTaskExperience
    mode="consumer"
    :model-code-fallback="shortCode"
    :snapshot="snapshot"
    :phase="phase"
    :current-task="currentTask"
    :step-idx="stepIdx"
    :loading="loading"
    :busy="busy"
    :error-status="errorStatus"
    :error-message="errorMessage"
    :action-error="actionError"
    :blocked-status="blockedStatus"
    :blocked-title="blockedTitle"
    :blocked-message="blockedMessage"
    :blocked-support-text="blockedSupportText"
    :submit-state="submitState"
    :submit-error="submitError"
    :handoff-summary="handoffSummary"
    :copied="copied"
    :copy-fallback="copyFallback"
    :bookmark-notice="bookmarkNotice"
    :can-switch-scope="hasSelectedScope"
    @back="returnHome"
    @reload="loadPublished()"
    @go-legacy="goLegacyHome"
    @clear-error="actionError = ''"
    @pick-scope="pickScope"
    @switch-scope="handleSwitchScope"
    @start-task="handleStartTask"
    @fit-choice="handleFitChoice"
    @prev-step="handlePrevStep"
    @next-step="handleNextStep"
    @choose-outcome="handleChooseOutcome"
    @retry-submit="retryEventSubmit"
    @open-handoff="goHandoff"
    @update-summary="handoffSummary = $event"
    @copy-summary="copySummary"
    @leave-bookmark="leaveAndBookmark"
    @dismiss-bookmark="dismissBookmark"
    @resume-bookmark="handleResumeBookmark"
    @return-home="returnHome"
  />
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SharedTaskExperience from '@shared/task-runner/SharedTaskExperience.vue'
import {
  buildHandoffSummary,
  fitHandoffNotes,
  type FitChoice,
  getTaskSteps,
  needsScopeSelection,
  resolveEventTypeFromScene,
  type SharedBookmarkNotice,
  type SharedKnowledgeItem,
  type SharedResultSubmitState,
  type SharedTaskPhase,
  type SharedTaskSnapshot,
} from '@shared/task-runner/taskRunnerModel'
import { apiGetPublishedModel, apiRecordH5Event, apiVerifyH5Action } from '../utils/api'

interface TaskBookmark {
  event_id: string
  release_no: number | null
  audience_key: string | null
  variant: string | null
  pack: string | null
  spec: string | null
  task_id: string
  title: string
  stepIdx: number
  saved_at: number
}

const SLOW_VERIFICATION_MS = 350
const VERIFICATION_RETRY_LIMIT_MS = 1500
const BOOKMARK_TTL_MS = 7 * 24 * 60 * 60 * 1000
const route = useRoute()
const router = useRouter()

const shortCode = computed(() => String(route.params.shortCode || '').trim())
const entryCode = computed(() => (typeof route.query.entry === 'string' ? route.query.entry.trim() : undefined))
const bookmarkKey = computed(() => `ak_task_bm_${shortCode.value}`)

const loading = ref(true)
const busy = ref(false)
const errorStatus = ref<number | null>(null)
const errorMessage = ref('')
const actionError = ref('')

const blockedStatus = ref<number | null>(null)
const blockedTitle = ref('该产品指南已暂停分发')
const blockedMessage = ref('')
const blockedSupportText = ref('')

const snapshot = ref<SharedTaskSnapshot | null>(null)
const phase = ref<SharedTaskPhase>('home')
const currentTask = ref<SharedKnowledgeItem | null>(null)
const stepIdx = ref(0)
const fitConfirmed = ref(false)
const triedStepTitles = ref<string[]>([])
const handoffSummary = ref('')
const copied = ref(false)
const copyFallback = ref(false)
const bookmarkNotice = ref<(SharedBookmarkNotice & { _raw: TaskBookmark }) | null>(null)

const selectedVariant = ref<string | undefined>(typeof route.query.variant === 'string' ? route.query.variant : undefined)
const selectedPack = ref<string | undefined>(typeof route.query.pack === 'string' ? route.query.pack : undefined)
const selectedSpec = ref<string | undefined>(typeof route.query.spec === 'string' ? route.query.spec : undefined)

const submitState = ref<SharedResultSubmitState>('idle')
const submitError = ref('')
const pendingEventPayload = ref<Record<string, any> | null>(null)

let reqSeq = 0

const hasSelectedScope = computed(() =>
  Boolean(selectedVariant.value || selectedPack.value || selectedSpec.value),
)

const taskSteps = computed(() => getTaskSteps(snapshot.value, currentTask.value))
const activeStep = computed(() => taskSteps.value[stepIdx.value] || null)

function formatSupportText(sc?: Record<string, any> | null): string {
  if (!sc) return ''
  const parts: string[] = []
  if (sc.support_channel) parts.push(`支持渠道：${sc.support_channel}`)
  if (sc.email) parts.push(`邮箱：${sc.email}`)
  if (sc.wechat) parts.push(`微信：${sc.wechat}`)
  if (sc.phone) parts.push(`电话：${sc.phone}`)
  return parts.join(' · ')
}

function readBookmark(): TaskBookmark | null {
  try {
    const raw = localStorage.getItem(bookmarkKey.value)
    if (!raw) return null
    const parsed = JSON.parse(raw) as TaskBookmark
    if (!parsed?.event_id || Date.now() - Number(parsed.saved_at || 0) > BOOKMARK_TTL_MS) {
      localStorage.removeItem(bookmarkKey.value)
      return null
    }
    return parsed
  } catch {
    return null
  }
}

function saveBookmark(bm: TaskBookmark) {
  try {
    localStorage.setItem(bookmarkKey.value, JSON.stringify(bm))
  } catch {
    // ignore storage errors
  }
}

function clearBookmark() {
  try {
    localStorage.removeItem(bookmarkKey.value)
  } catch {
    // ignore
  }
}

function dismissBookmark() {
  clearBookmark()
  bookmarkNotice.value = null
}

function applyBlocked(status: number, message: string, support?: Record<string, any> | null) {
  blockedStatus.value = status
  blockedTitle.value =
    status === 423
      ? '该产品指南已暂停分发'
      : status === 410
        ? '该二维码入口已停用'
        : '当前版本待重新确认'
  blockedMessage.value = message || '为避免误导，已停止当前操作，请联系原下单渠道客服。'
  blockedSupportText.value = formatSupportText(support ?? snapshot.value?.support_contact)
  currentTask.value = null
  stepIdx.value = 0
  clearBookmark()
  bookmarkNotice.value = null
  pendingEventPayload.value = null
  snapshot.value = null
}

async function verifyActionOnServer(params: {
  action: 'start_task' | 'advance_step' | 'resume_bookmark' | 'switch_scope' | 'restore_page' | 'submit_result'
  taskId?: string | null
  stepId?: string | null
  nextStepId?: string | null
}): Promise<boolean> {
  if (!snapshot.value) return false
  const mySeq = ++reqSeq
  const startedAt = performance.now()
  busy.value = true
  actionError.value = ''
  try {
    const modelId = snapshot.value.product_id || shortCode.value
    const payload = {
      action: params.action,
      event_id: snapshot.value.event_id,
      entry_code: entryCode.value || snapshot.value.entry_code || undefined,
      audience_key: snapshot.value.audience_key,
      lang: snapshot.value.lang || (typeof route.query.lang === 'string' ? route.query.lang : undefined),
      variant: selectedVariant.value,
      pack: selectedPack.value,
      spec: selectedSpec.value,
      task_id: params.taskId ?? currentTask.value?.item_id ?? null,
      step_id: params.stepId ?? activeStep.value?.item_id ?? null,
      next_step_id: params.nextStepId ?? null,
      compatible_confirmed: fitConfirmed.value,
    }
    let res = await apiVerifyH5Action(modelId, payload)
    if (mySeq !== reqSeq) return false
    // Recheck a delayed positive response before exposing a new instruction.
    if (res.valid && performance.now() - startedAt > SLOW_VERIFICATION_MS) {
      const retryAt = performance.now()
      res = await apiVerifyH5Action(modelId, payload)
      if (res.valid && performance.now() - retryAt > VERIFICATION_RETRY_LIMIT_MS) {
        throw new Error('Delayed validity response')
      }
    }
    if (mySeq !== reqSeq) return false
    if (!res.valid) {
      if (res.reason_code === 'version_changed') {
        await loadPublished()
        return false
      }
      applyBlocked(409, res.message || '当前内容核准已撤回，已停止继续操作。', res.support_contact)
      return false
    }
    return true
  } catch (err: any) {
    if (mySeq !== reqSeq) return false
    const st = Number(err?.status || 0)
    if (st === 423 || st === 409 || st === 410) {
      applyBlocked(st, err?.message || '当前内容已暂停或授权已变更')
      return false
    }
    actionError.value = '网络暂不可用，无法确认当前版本是否仍然有效，请恢复联网后重试。'
    return false
  } finally {
    if (mySeq === reqSeq) busy.value = false
  }
}

async function handleStartTask(task: SharedKnowledgeItem) {
  if (busy.value) return
  const ok = await verifyActionOnServer({ action: 'start_task', taskId: task.item_id })
  if (!ok) return
  currentTask.value = task
  stepIdx.value = 0
  triedStepTitles.value = []
  submitState.value = 'idle'
  submitError.value = ''
  fitConfirmed.value = false
  phase.value = task.payload.maintenance_mode ? 'precheck' : 'step'
  window.scrollTo({ top: 0 })
}

async function handleFitChoice(choice: FitChoice) {
  if (busy.value || !currentTask.value || phase.value !== 'precheck') return
  if (choice !== 'match') {
    goHandoff(choice === 'already_tried' ? 'still_failing' : 'uncertain')
    handoffSummary.value += `
${fitHandoffNotes[choice]}`
    return
  }
  if (currentTask.value.payload.maintenance_mode !== 'self_service') return
  fitConfirmed.value = true
  const ok = await verifyActionOnServer({ action: 'advance_step', nextStepId: activeStep.value?.item_id })
  if (ok) phase.value = 'step'
  else fitConfirmed.value = false
}

async function handlePrevStep() {
  if (busy.value || stepIdx.value <= 0 || !currentTask.value) return
  const previous = taskSteps.value[stepIdx.value - 1]
  if (!previous) return
  const ok = await verifyActionOnServer({
    action: 'advance_step', nextStepId: previous.item_id,
  })
  if (!ok) return
  stepIdx.value -= 1
  window.scrollTo({ top: 0 })
}

async function handleNextStep() {
  if (busy.value || !currentTask.value) return
  const isLast = stepIdx.value >= taskSteps.value.length - 1
  const nextItem = isLast ? null : taskSteps.value[stepIdx.value + 1]
  const ok = await verifyActionOnServer({
    action: 'advance_step',
    taskId: currentTask.value.item_id,
    stepId: activeStep.value?.item_id || null,
    nextStepId: nextItem?.item_id || null,
  })
  if (!ok) return
  const title = activeStep.value?.payload?.title
  if (title && !triedStepTitles.value.includes(title)) {
    triedStepTitles.value.push(title)
  }
  if (!isLast) {
    stepIdx.value += 1
  } else {
    phase.value = 'result'
  }
  window.scrollTo({ top: 0 })
}

async function handleResumeBookmark() {
  if (busy.value || !bookmarkNotice.value || bookmarkNotice.value.stale || !snapshot.value) return
  const bm = bookmarkNotice.value._raw
  const task = snapshot.value.tasks.find((t) => t.item_id === bm.task_id)
  if (!task) {
    dismissBookmark()
    return
  }
  if (task.payload.maintenance_mode) {
    await handleStartTask(task)
    if (phase.value === 'precheck') dismissBookmark()
    return
  }
  const steps = getTaskSteps(snapshot.value, task)
  const targetStep = steps[Math.max(0, bm.stepIdx)]
  const ok = await verifyActionOnServer({
    action: 'resume_bookmark',
    taskId: task.item_id,
    stepId: targetStep?.item_id || null,
  })
  if (!ok) return
  currentTask.value = task
  stepIdx.value = targetStep ? Math.max(0, bm.stepIdx) : 0
  bookmarkNotice.value = null
  phase.value = 'step'
  window.scrollTo({ top: 0 })
}

async function pickScope(dim: string, value: string) {
  if (busy.value) return
  if (dim === 'variant') {
    selectedVariant.value = value
    selectedPack.value = undefined
    selectedSpec.value = undefined
  } else if (dim === 'pack') {
    selectedPack.value = value
    selectedSpec.value = undefined
  } else if (dim === 'spec') {
    selectedSpec.value = value
  }
  currentTask.value = null
  stepIdx.value = 0
  await loadPublished()
}

async function handleSwitchScope() {
  if (busy.value) return
  selectedVariant.value = undefined
  selectedPack.value = undefined
  selectedSpec.value = undefined
  currentTask.value = null
  stepIdx.value = 0
  clearBookmark()
  await loadPublished()
}

async function sendPendingEvent() {
  if (!pendingEventPayload.value) return
  const mySeq = ++reqSeq
  busy.value = true
  submitState.value = 'submitting'
  submitError.value = ''
  try {
    await apiRecordH5Event(pendingEventPayload.value as any)
    if (mySeq !== reqSeq) return
    submitState.value = 'recorded'
    pendingEventPayload.value = null
  } catch (err: any) {
    if (mySeq !== reqSeq) return
    const st = Number(err?.status || 0)
    if (st === 423 || st === 409 || st === 410 || st === 403) {
      submitState.value = 'blocked'
      submitError.value = err?.message || '当前版本已暂停或无权记录该结果'
    } else {
      submitState.value = 'submit_failed'
      submitError.value = '还没收到服务器的确认。你可以重试，已收到的结果不会重复计数。'
    }
  } finally {
    if (mySeq === reqSeq) busy.value = false
  }
}

async function handleChooseOutcome(_outcome: 'resolved') {
  if (busy.value || !snapshot.value || !currentTask.value) return
  const ok = await verifyActionOnServer({
    action: 'submit_result',
    taskId: currentTask.value.item_id,
    stepId: activeStep.value?.item_id || null,
  })
  if (!ok) return
  clearBookmark()
  phase.value = 'done'
  window.scrollTo({ top: 0 })

  const evType = resolveEventTypeFromScene(currentTask.value.payload?.scene)
  if (!evType) {
    submitState.value = 'ended_local'
    return
  }
  const cid = `ev_${snapshot.value.event_id}_${currentTask.value.item_id}_${Date.now()}`
  pendingEventPayload.value = {
    model_id: snapshot.value.product_id || shortCode.value,
    event_type: evType,
    entry_code: entryCode.value || snapshot.value.entry_code || null,
    publication_id: snapshot.value.event_id,
    audience_key: snapshot.value.audience_key,
    lang: snapshot.value.lang,
    variant: selectedVariant.value || snapshot.value.variant,
    pack: selectedPack.value || snapshot.value.pack,
    spec: selectedSpec.value || snapshot.value.spec,
    task_ref: currentTask.value.item_id,
    result_basis: currentTask.value.payload.maintenance_mode ? 'user_confirmed_compatible' : 'user_explicit_confirmed',
    client_event_id: cid,
  }
  await sendPendingEvent()
}

async function retryEventSubmit() {
  if (busy.value || !pendingEventPayload.value) return
  await sendPendingEvent()
}

function leaveAndBookmark() {
  if (snapshot.value && currentTask.value) {
    saveBookmark({
      event_id: snapshot.value.event_id || '',
      release_no: snapshot.value.release_no ?? null,
      audience_key: snapshot.value.audience_key,
      variant: selectedVariant.value || snapshot.value.variant,
      pack: selectedPack.value || snapshot.value.pack || null,
      spec: selectedSpec.value || snapshot.value.spec || null,
      task_id: currentTask.value.item_id,
      title: currentTask.value.payload?.title || currentTask.value.item_id,
      stepIdx: stepIdx.value,
      saved_at: Date.now(),
    })
  }
  returnHome()
}

function goHandoff(reason: 'still_failing' | 'uncertain' | 'unknown') {
  copied.value = false
  copyFallback.value = false
  if (reason === 'unknown') {
    currentTask.value = null
    triedStepTitles.value = []
  }
  handoffSummary.value = buildHandoffSummary({
    snapshot: snapshot.value,
    modelCodeFallback: shortCode.value,
    task: currentTask.value,
    triedStepTitles: triedStepTitles.value,
    reason,
  })
  phase.value = 'handoff'
  window.scrollTo({ top: 0 })
}

function returnHome() {
  currentTask.value = null
  stepIdx.value = 0
  submitState.value = 'idle'
  submitError.value = ''
  pendingEventPayload.value = null
  phase.value = needsScopeSelection(snapshot.value) ? 'scope' : 'home'
  window.scrollTo({ top: 0 })
}

function goLegacyHome() {
  router.push(`/s/${shortCode.value}`)
}

async function copySummary() {
  copied.value = false
  copyFallback.value = false
  try {
    if (navigator.clipboard?.writeText) {
      await navigator.clipboard.writeText(handoffSummary.value)
      copied.value = true
      return
    }
    copyFallback.value = true
  } catch {
    copyFallback.value = true
  }
}

async function loadPublished() {
  const mySeq = ++reqSeq
  loading.value = true
  errorStatus.value = null
  errorMessage.value = ''
  blockedStatus.value = null
  actionError.value = ''
  try {
    const reqLang = typeof route.query.lang === 'string' ? route.query.lang : undefined
    const data = await apiGetPublishedModel(shortCode.value, {
      entry: entryCode.value,
      lang: reqLang,
      variant: selectedVariant.value,
      pack: selectedPack.value,
      spec: selectedSpec.value,
    })
    if (mySeq !== reqSeq) return
    const changed = snapshot.value && snapshot.value.event_id !== data.event_id
    if (changed) {
      returnHome()
      clearBookmark()
    }
    snapshot.value = data
    if (changed) actionError.value = '产品指南已更新，请重新选择任务。'
    if (submitState.value === 'submitting' && pendingEventPayload.value) {
      submitState.value = 'submit_failed'
      submitError.value = '还没收到服务器的确认。你可以重试，已收到的结果不会重复计数。'
    }
    if (needsScopeSelection(data) && (!currentTask.value || !data.items[currentTask.value.item_id])) {
      phase.value = 'scope'
      currentTask.value = null
    } else if (phase.value === 'scope' || phase.value === 'home') {
      phase.value = 'home'
    } else if (currentTask.value && !data.items[currentTask.value.item_id]) {
      currentTask.value = null
      phase.value = 'home'
    }

    if (currentTask.value) {
      currentTask.value = data.items[currentTask.value.item_id] || null
    }
    const bm = readBookmark()
    if (bm) {
      bookmarkNotice.value = {
        task_id: bm.task_id,
        title: bm.title,
        stepIdx: bm.stepIdx,
        stale: bm.event_id !== data.event_id,
        _raw: bm,
      }
    } else {
      bookmarkNotice.value = null
    }
  } catch (err: any) {
    if (mySeq !== reqSeq) return
    const st = Number(err?.status || 0) || null
    if (st === 423 || st === 409 || st === 410) {
      applyBlocked(st, err?.message || '该产品指南已暂停或授权变更')
    } else {
      errorStatus.value = st
      errorMessage.value = err?.message || '读取失败，请检查网络后重试'
      snapshot.value = null
    }
  } finally {
    if (mySeq === reqSeq) {
      loading.value = false
      busy.value = false
    }
  }
}

function handleRestoreEvent() {
  if (document.visibilityState === 'visible') {
    void loadPublished()
  }
}

function handlePageShow(e: PageTransitionEvent) {
  if (e.persisted || snapshot.value) {
    void loadPublished()
  }
}

onMounted(() => {
  void loadPublished()
  document.addEventListener('visibilitychange', handleRestoreEvent)
  window.addEventListener('pageshow', handlePageShow)
  window.addEventListener('popstate', handleRestoreEvent)
})

onUnmounted(() => {
  document.removeEventListener('visibilitychange', handleRestoreEvent)
  window.removeEventListener('pageshow', handlePageShow)
  window.removeEventListener('popstate', handleRestoreEvent)
})
</script>
