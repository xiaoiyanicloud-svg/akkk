<template>
  <div v-if="isGuide" class="studio" style="display: flex; flex-direction: column; gap: 12px; min-height: auto">
    <GuideTrial :product-id="productId" :snapshot-id="snapshotId" :manifest-digest="manifestDigest" :trial-case="trialCase"
      @working="emit('working',$event)"
      @cancel="emit('cancel')" @recorded="result => emit('recorded', result)" />
  </div>
  <div v-else-if="isLookup" class="studio" style="display: flex; flex-direction: column; gap: 12px; min-height: auto">
    <LookupTrial :product-id="productId" :snapshot-id="snapshotId" :manifest-digest="manifestDigest" :trial-case="trialCase"
      @cancel="emit('cancel')" @recorded="result => emit('recorded', result)" />
  </div>
  <div v-else class="runner-shell">
    <div class="runner-bar">
      <div class="min-w-0">
        <strong>私有真实试走 · {{ caseLabel }}</strong>
        <small class="muted block">{{ audienceText }} · 仅记录试走，不计买家结果或工单</small>
      </div>
      <button type="button" class="btn mini" @click="emit('cancel')">退出试走</button>
    </div>

    <div v-if="starting" class="runner-loading">正在启动服务端试走会话并加载真实冻结内容…</div>
    <div v-else-if="startError" class="text-err">{{ startError }}</div>

    <!-- Embedded REAL SharedTaskExperience component (exact same logic & options as buyer H5!) -->
    <div v-else class="phone-wrap">
      <SharedTaskExperience
        mode="trial"
        :load-private-image="apiLoadTrialImage"
        :model-code-fallback="modelCode"
        :snapshot="trialSnapshot"
        :phase="phase"
        :current-task="currentTask"
        :step-idx="stepIdx"
        :busy="submitting"
        :action-error="errText"
        :submit-state="trialDoneState"
        :handoff-summary="handoffSummary"
        :copied="copied"
        :copy-fallback="copyFallback"
        :require-safety-ack="Boolean(trialCase.requires_safety_ack)"
        :safety-ack-checked="safetyAck"
        :require-handoff-ack="trialCase.path_kind === 'handoff'"
        :handoff-ack-checked="handoffAck"
        :require-scope-ack="trialCase.path_kind === 'unknown_variant'"
        :scope-ack-checked="scopeAck"
        @clear-error="errText = ''"
        @pick-scope="onPickScope"
        @start-task="onStartTask"
        @fit-choice="onFitChoice"
        @prev-step="onPrevStep"
        @next-step="onNextStep"
        @ack-safety="onAckSafety"
        @toggle-handoff-ack="handoffAck = $event"
        @toggle-scope-ack="scopeAck = $event"
        @choose-outcome="onChooseOutcome"
        @open-handoff="onOpenHandoff"
        @update-summary="handoffSummary = $event"
        @copy-summary="copySummary"
        @back="onBack"
        @return-home="onBack"
      />

      <!-- Server-verified completion buttons -->
      <div class="runner-confirm-bar">
        <button
          v-if="trialCase.path_kind === 'handoff' && phase !== 'handoff' && !currentTask?.payload.maintenance_mode"
          type="button"
          class="btn"
          :disabled="submitting"
          @click="onOpenHandoff('still_failing')"
        >
          打开人工交接视图
        </button>

        <button
          v-if="trialCase.path_kind === 'unknown_variant'"
          type="button"
          class="btn primary"
          :disabled="submitting || !scopeAck || !canPassServer"
          @click="submitPass"
        >
          确认通过辨识回退试走
        </button>
        <button
          v-else-if="trialCase.path_kind === 'handoff'"
          type="button"
          class="btn primary"
          :disabled="submitting || !handoffAck || !canPassServer"
          @click="submitPass"
        >
          确认通过人工交接试走
        </button>
        <button
          v-else-if="phase === 'done'"
          type="button"
          class="btn primary"
          :disabled="submitting || !canPassServer"
          @click="submitPass"
        >
          登记完成路径试走通过
        </button>
        <span v-else class="muted text-[11.5px]">
          请按真实买家流程走完每一步并在终点确认结果（已访问 {{ visitedCount }}/{{ requiredStepCount }} 步）
        </span>
      </div>
    </div>

    <!-- Fail / Blocked Reporting Row -->
    <div class="fail-row">
      <input v-model="failReason" type="text" maxlength="200" placeholder="如发现问题，填写原因后标记未通过或受阻" />
      <button type="button" class="btn danger-outline mini" :disabled="submitting || !failReason.trim()" @click="submitIssue('fail')">
        标记失败
      </button>
      <button type="button" class="btn mini" :disabled="submitting || !failReason.trim()" @click="submitIssue('blocked')">
        标记受阻
      </button>
    </div>
    <small v-if="errText" class="text-err block">{{ errText }}</small>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import LookupTrial from './LookupTrial.vue'
import GuideTrial from './GuideTrial.vue'
import SharedTaskExperience from '@shared/task-runner/SharedTaskExperience.vue'
import {
  buildHandoffSummary,
  fitHandoffNotes,
  type FitChoice,
  getTaskSteps,
  needsScopeSelection,
  type SharedKnowledgeItem,
  type SharedResultSubmitState,
  type SharedTaskPhase,
  type SharedTaskSnapshot,
} from '@shared/task-runner/taskRunnerModel'
import type { RequiredTrialDTO } from '../../types'
import {
  ApiError,
  apiLoadTrialImage,
  apiPostTrialSessionEvent,
  apiRecordReleaseCheck,
  apiStartTrialSession,
} from '../../utils/api'

const props = defineProps<{
  productId: string
  modelCode: string
  snapshotId: string
  manifestDigest: string
  trialCase: RequiredTrialDTO
  sliceData: {
    channel: string
    tasks: any[]
    items: Record<string, any>
  }
}>()

const emit = defineEmits<{
  working: [value: boolean]
  cancel: []
  recorded: [result: string]
}>()

const starting = ref(true)
const audienceText = computed(() => {
  const [channel, lang, ...scope] = props.trialCase.audience_key.split('|')
  const language = lang === 'de' ? '德语' : lang === 'en' ? '英语' : lang === 'zh' ? '中文' : ''
  const fields = scope.map((v, i) => v && v !== 'default' ? (['款式 ', '包装 ', '规格 '][i] || '') + v : '')
  return [channel === 'AMAZON_PURE_SUPPORT' ? '亚马逊站内支持' : channel === 'STANDARD_DIRECT' ? '直销渠道' : '', language, ...fields].filter(Boolean).join(' · ')
})
const isLookup = computed(() => String(props.trialCase.path_kind).startsWith('lookup_'))
const isGuide = computed(() => String(props.trialCase.path_kind).startsWith('guide_'))
const startError = ref('')
const submitting = ref(false)
const errText = ref('')

const sessionId = ref('')
const trialSnapshot = ref<SharedTaskSnapshot | null>(null)
const serverProgress = ref<Record<string, any>>({})

const phase = ref<SharedTaskPhase>('step')
const currentTask = ref<SharedKnowledgeItem | null>(null)
const stepIdx = ref(0)
const triedStepTitles = ref<string[]>([])
const safetyAck = ref(false)
const handoffAck = ref(false)
const scopeAck = ref(false)
const handoffSummary = ref('')
const copied = ref(false)
const copyFallback = ref(false)
const failReason = ref('')
const trialDoneState = ref<SharedResultSubmitState>('idle')

const caseLabel = computed(() => {
  if (props.trialCase.path_kind === 'success') return `成功路径 · ${props.trialCase.task_title}`
  if (props.trialCase.path_kind === 'handoff') return `失败交接 · ${props.trialCase.task_title}`
  return `未知${props.trialCase.scope_dimension === 'pack' ? '包装' : props.trialCase.scope_dimension === 'spec' ? '规格' : '款式'}辨识回退`
})

const taskSteps = computed(() => getTaskSteps(trialSnapshot.value, currentTask.value))
const requiredStepCount = computed(() => (props.trialCase.required_step_ids || []).length)
const visitedCount = computed(() => (Array.isArray(serverProgress.value?.visited_steps) ? serverProgress.value.visited_steps.length : 0))
const canPassServer = computed(() => Boolean(serverProgress.value?.can_pass))

function newKey(prefix: string): string {
  const rand = typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID().replace(/-/g, '')
    : `${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`
  return `${prefix}_${rand}`
}

async function initSession() {
  starting.value = true
  startError.value = ''
  try {
    const res = await apiStartTrialSession(props.productId, props.snapshotId, {
      request_key: newKey('trs'),
      manifest_digest: props.manifestDigest,
      audience_key: props.trialCase.audience_key,
      case_key: props.trialCase.case_key,
    })
    sessionId.value = res.session_id
    trialSnapshot.value = res.trial_view as SharedTaskSnapshot
    serverProgress.value = res.progress || {}

    if (props.trialCase.path_kind === 'unknown_variant') {
      phase.value = 'scope'
      currentTask.value = null
      // Explicitly confirm scope options viewed on server
      const ev = await apiPostTrialSessionEvent(props.productId, props.snapshotId, sessionId.value, {
        event_type: 'view_scope_options',
      })
      serverProgress.value = ev.progress || {}
      if (ev.trial_view) {
        trialSnapshot.value = ev.trial_view as SharedTaskSnapshot
      }
    } else {
      const targetTask = (trialSnapshot.value?.tasks || []).find((t) => t.item_id === props.trialCase.task_id) || null
      currentTask.value = targetTask
      stepIdx.value = 0
      phase.value = targetTask?.payload.maintenance_mode ? 'precheck' : 'step'
      if (phase.value === 'precheck') return
      // Record initial step visited ONLY if no safety ack is required first
      const firstStep = getTaskSteps(trialSnapshot.value, targetTask)[0]
      if (firstStep && !props.trialCase.requires_safety_ack) {
        const ev = await apiPostTrialSessionEvent(props.productId, props.snapshotId, sessionId.value, {
          event_type: 'advance_step',
          payload: { step_id: firstStep.item_id },
        })
        serverProgress.value = ev.progress || {}
      }
    }
  } catch (err) {
    startError.value = err instanceof ApiError ? err.message : '启动试走会话失败'
  } finally {
    starting.value = false
  }
}

async function onFitChoice(choice: FitChoice) {
  if (submitting.value || !currentTask.value) return
  if (choice !== 'match') {
    await onOpenHandoff(choice === 'already_tried' ? 'still_failing' : 'uncertain', choice)
    if (phase.value === 'handoff') handoffSummary.value += `
${fitHandoffNotes[choice]}`
    return
  }
  if (currentTask.value.payload.maintenance_mode !== 'self_service') return
  submitting.value = true
  try {
    await apiPostTrialSessionEvent(props.productId, props.snapshotId, sessionId.value, { event_type: 'confirm_fit' })
    const first = taskSteps.value[0]
    if (first && !props.trialCase.requires_safety_ack) await visitStep(first)
    phase.value = 'step'
  } catch (err) {
    reportTrialError(err, '无法确认耗材适配')
  } finally {
    submitting.value = false
  }
}

async function onAckSafety(checked: boolean) {
  safetyAck.value = checked
  if (!checked || !sessionId.value) return
  errText.value = ''
  submitting.value = true
  try {
    const ev = await apiPostTrialSessionEvent(props.productId, props.snapshotId, sessionId.value, {
      event_type: 'ack_safety',
    })
    serverProgress.value = ev.progress || {}
    // Automatically record step 0 after safety acknowledgement
    const curStep = taskSteps.value[stepIdx.value]
    if (curStep) {
      const ev2 = await apiPostTrialSessionEvent(props.productId, props.snapshotId, sessionId.value, {
        event_type: 'advance_step',
        payload: { step_id: curStep.item_id },
      })
      serverProgress.value = ev2.progress || {}
    }
  } catch (err) {
    errText.value = err instanceof ApiError ? err.message : '记录安全确认失败'
    safetyAck.value = false
  } finally {
    submitting.value = false
  }
}

function reportTrialError(error: unknown, fallback: string) {
  const message = error instanceof ApiError ? error.message : fallback
  if (error instanceof ApiError && error.status === 409) {
    startError.value = message
    currentTask.value = null
    trialSnapshot.value = null
  } else {
    errText.value = message
  }
}

async function onPickScope(dim: string, value: string) {
  if (!sessionId.value) return
  errText.value = ''
  submitting.value = true
  try {
    const ev = await apiPostTrialSessionEvent(props.productId, props.snapshotId, sessionId.value, {
      event_type: 'test_scope_choice',
      payload: { dimension: dim, value },
    })
    serverProgress.value = ev.progress || {}
    if (ev.trial_view) {
      trialSnapshot.value = ev.trial_view as SharedTaskSnapshot
      phase.value = needsScopeSelection(trialSnapshot.value) ? 'scope' : 'home'
    }
  } catch (err) {
    reportTrialError(err, '切换辨识选项失败')
  } finally {
    submitting.value = false
  }
}

function onStartTask(task: SharedKnowledgeItem) {
  currentTask.value = task
  stepIdx.value = 0
  phase.value = task.payload.maintenance_mode ? 'precheck' : 'step'
}

async function onBack() {
  if (props.trialCase.path_kind !== 'unknown_variant') {
    phase.value = currentTask.value?.payload.maintenance_mode ? 'precheck' : 'step'
    return
  }
  if (submitting.value) return
  submitting.value = true
  try {
    const ev = await apiPostTrialSessionEvent(props.productId, props.snapshotId, sessionId.value, {
      event_type: 'view_scope_options',
    })
    serverProgress.value = ev.progress || {}
    trialSnapshot.value = ev.trial_view as SharedTaskSnapshot
    currentTask.value = null
    phase.value = 'scope'
    scopeAck.value = false
  } catch (err) {
    reportTrialError(err, '重新读取辨识选项失败')
  } finally {
    submitting.value = false
  }
}

async function visitStep(step: SharedKnowledgeItem): Promise<void> {
  const event = await apiPostTrialSessionEvent(props.productId, props.snapshotId, sessionId.value, {
    event_type: 'advance_step',
    payload: { step_id: step.item_id },
  })
  serverProgress.value = event.progress || {}
}

async function onPrevStep() {
  if (submitting.value || stepIdx.value <= 0) return
  const previous = taskSteps.value[stepIdx.value - 1]
  if (!previous) return
  submitting.value = true
  try {
    await visitStep(previous)
    stepIdx.value -= 1
  } catch (err) {
    reportTrialError(err, '无法返回上一步')
  } finally {
    submitting.value = false
  }
}

async function onNextStep() {
  if (submitting.value || !sessionId.value || !currentTask.value) return
  const current = taskSteps.value[stepIdx.value]
  const next = taskSteps.value[stepIdx.value + 1]
  if (!current) return
  errText.value = ''
  submitting.value = true
  try {
    await visitStep(current)
    if (next) await visitStep(next)
    const title = current.payload?.title
    if (title && !triedStepTitles.value.includes(title)) triedStepTitles.value.push(title)
    if (next) stepIdx.value += 1
    else phase.value = 'result'
  } catch (err) {
    reportTrialError(err, '推进试走步骤失败')
  } finally {
    submitting.value = false
  }
}

async function onChooseOutcome(_outcome: 'resolved') {
  if (!sessionId.value) return
  errText.value = ''
  submitting.value = true
  try {
    const ev = await apiPostTrialSessionEvent(props.productId, props.snapshotId, sessionId.value, {
      event_type: 'confirm_result',
      payload: { result_choice: 'completed' },
    })
    serverProgress.value = ev.progress || {}
    trialDoneState.value = 'idle'
    phase.value = 'done'
  } catch (err) {
    reportTrialError(err, '提交终点核对失败')
  } finally {
    submitting.value = false
  }
}

async function onOpenHandoff(reason: 'still_failing' | 'uncertain' | 'unknown', fitChoice?: FitChoice) {
  if (!sessionId.value) return
  errText.value = ''
  handoffSummary.value = buildHandoffSummary({
    snapshot: trialSnapshot.value,
    modelCodeFallback: props.modelCode,
    task: currentTask.value,
    triedStepTitles: triedStepTitles.value,
    reason,
  })
  if (props.trialCase.path_kind === 'handoff') {
    submitting.value = true
    try {
      const ev = await apiPostTrialSessionEvent(props.productId, props.snapshotId, sessionId.value, {
        event_type: 'open_handoff',
        payload: fitChoice ? { fit_choice: fitChoice } : undefined,
      })
      serverProgress.value = ev.progress || {}
    } catch (err) {
      reportTrialError(err, '记录人工交接试走失败')
      submitting.value = false
      return
    } finally {
      submitting.value = false
    }
  }
  phase.value = 'handoff'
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

async function submitPass() {
  if (!sessionId.value) return
  submitting.value = true
  errText.value = ''
  try {
    await apiRecordReleaseCheck(props.productId, props.snapshotId, {
      request_key: newKey('chk'),
      manifest_digest: props.manifestDigest,
      audience_key: props.trialCase.audience_key,
      case_key: props.trialCase.case_key,
      executor_kind: 'human_trial',
      result: 'pass',
      trial_session_id: sessionId.value,
      observed: {
        external_links_count: 0,
      },
    })
    emit('recorded', 'pass')
  } catch (err) {
    reportTrialError(err, '提交试走结果失败')
  } finally {
    submitting.value = false
  }
}

async function submitIssue(result: 'fail' | 'blocked') {
  submitting.value = true
  errText.value = ''
  try {
    await apiRecordReleaseCheck(props.productId, props.snapshotId, {
      request_key: newKey('chk'),
      manifest_digest: props.manifestDigest,
      audience_key: props.trialCase.audience_key,
      case_key: props.trialCase.case_key,
      executor_kind: 'human_trial',
      result,
      trial_session_id: sessionId.value || null,
      observed: {
        trial_mode: 'private_interactive',
        reason: failReason.value.trim(),
      },
    })
    emit('recorded', result)
  } catch (err) {
    reportTrialError(err, '提交问题记录失败')
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  if (!isLookup.value&&!isGuide.value) void initSession()
})
</script>

<style scoped>
.runner-shell { display: grid; gap: 10px; background: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 12px; padding: 12px; }
.runner-bar { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13px; color: #0F172A; }
.runner-loading { padding: 20px; text-align: center; font-size: 13px; color: #475569; }
.phone-wrap { display: grid; gap: 10px; justify-items: center; }
.runner-confirm-bar { width: 100%; max-width: 390px; display: flex; justify-content: flex-end; align-items: center; gap: 8px; flex-wrap: wrap; }
.fail-row { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
.fail-row input { flex: 1; min-width: 160px; border: 1px solid #CBD5E1; border-radius: 8px; padding: 6px 9px; font-size: 12px; background: #fff; color: #111827; }
.btn { display: inline-flex; align-items: center; gap: 4px; height: 30px; padding: 0 11px; border-radius: 8px; border: 1px solid #D1D5DB; background: #fff; color: #111827; font-size: 12px; font-weight: 500; cursor: pointer; white-space: nowrap; }
.btn.mini { height: 28px; padding: 0 9px; }
.btn.primary { background: #111827; border-color: #111827; color: #fff; }
.btn.danger-outline { border-color: #FECACA; color: #B42318; }
.btn:disabled { opacity: 0.5; cursor: default; }
.muted { color: #64748B; font-size: 12px; }
.text-err { color: #B42318; font-size: 12px; }
</style>
