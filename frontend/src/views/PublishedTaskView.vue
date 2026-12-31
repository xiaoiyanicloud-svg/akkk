<template>
  <aside v-if="scanCode && snapshot && !blockedStatus && !loading" class="bg-white p-3 text-center text-sm">
    {{ gText('厂家样贴复核码 ', 'Sample sticker verification code ') }}<strong>{{ scanCode }}</strong>{{ gText(' · 普通使用可忽略', ' · Safe to ignore for regular use') }}
  </aside>
  <GuideLookup
    v-if="snapshot && phase === 'home' && !loading && !blockedStatus"
    ref="guide"
    :key="JSON.stringify([snapshot.event_id, snapshot.audience_key, bookmarkKey])"
    mode="consumer"
    :snapshot="snapshot"
    :brand="store.tText(store.product?.brand_name)"
    :product-name="store.tText(store.product?.product_name)"
    :transition="onLookupTransition"
    :verify="verifyLookup"
    :target="target"
    :request="requestGuide"
    :context="entryCode && reqLang ? resolveContact : undefined"
    :run="runTarget"
    @bookmark="bookmarkTarget"
    :busy="busy"
    :notice="actionError"
    :can-switch-scope="hasSelectedScope"
    :push-view="pushView"
    :pop-view="popView"
    @open-scope="openScope"
    @start-task="handleStartTask"
    @switch-lang="handleSwitchLang"
  >
    <template #claim>
      <PublishedClaim v-if="snapshot.entry_code && snapshot.event_id && snapshot.scope_matched && snapshot.audience_key && !needsScopeSelection(snapshot)"
        :snapshot="snapshot" :lang="guideUiLang" />
    </template>
    <template #service-progress>
      <ServiceClaimLookup
        v-if="snapshot.entry_code && snapshot.event_id"
        :snapshot="snapshot"
        :lang="guideUiLang"
      />
    </template>
    <template v-if="bookmarkNotice" #bookmark>
      <section class="bookmark">
        <p v-if="bookmarkNotice.stale">{{ gText('指南或适用范围已变，请重新选择。', 'Guide or selection changed. Please choose again.') }}</p>
        <p v-else>{{ gText(`上次看到「${bookmarkNotice.title}」第 ${bookmarkNotice.stepIdx + 1} 步`, `Last viewed: “${bookmarkNotice.title}” Step ${bookmarkNotice.stepIdx + 1}`) }}</p>
        <button v-if="!bookmarkNotice.stale" :disabled="busy" @click="handleResumeBookmark">{{ gText('继续', 'Continue') }}</button>
        <button @click="dismissBookmark">{{ bookmarkNotice.stale ? gText('知道了', 'Got it') : gText('从头选择', 'Start over') }}</button>
      </section>
    </template>
  </GuideLookup>
  <SharedTaskExperience
    v-else
    mode="consumer"
    :model-code-fallback="store.product?.model_code || gText('产品指南', 'Product Guide')"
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
    @update-summary="handoffSummary = $event; copied = false"
    @copy-summary="copySummary"
    @leave-bookmark="leaveAndBookmark"
    @dismiss-bookmark="dismissBookmark"
    @resume-bookmark="handleResumeBookmark"
    @return-home="returnHome"
    @switch-lang="handleSwitchLang"
  />
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PublishedClaim from '../components/PublishedClaim.vue'
import ServiceClaimLookup from '../components/ServiceClaimLookup.vue'
import GuideLookup from '@shared/task-runner/GuideLookup.vue'
import SharedTaskExperience from '@shared/task-runner/SharedTaskExperience.vue'
import {
  buildHandoffSummary,
  fitHandoffNotes,
  type GuideTarget, type GuideQuestion, type GuideReference, type GuideReply, type VerifyTarget,
  type FitChoice,
  type LookupAction,
  getTaskSteps,
  needsScopeSelection,
  resolveEventTypeFromScene,
  type SharedBookmarkNotice,
  type SharedKnowledgeItem,
  type SharedResultSubmitState,
  type SharedTaskPhase,
  type SharedTaskSnapshot,
} from '@shared/task-runner/taskRunnerModel'
import { apiGetPublishedModel, apiH5AiAssist, apiRecordH5Event, apiVerifyH5Action } from '../utils/api'
import { useGuideStore } from '../stores/useGuideStore'
import { unsafeHandoffText } from '@shared/task-runner/guideSafety'
import { gText, guideUiLang, setGuideUiLang } from '@shared/task-runner/guideI18n'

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
const store = useGuideStore()
const guide = ref<InstanceType<typeof GuideLookup> | null>(null)
const initialTarget = typeof route.query.target === 'string' ? route.query.target : ''
const target = ref(initialTarget)
function option(name: string) {
  const value = route.query[name]
  return typeof value === 'string' ? value.trim() : undefined
}
function language(value: unknown): 'zh' | 'en' | 'de' | undefined {
  return value === 'zh' || value === 'en' || value === 'de' ? value : undefined
}
// 只锁定原入口明确要求的语言，或首次正式读取实际返回的语言。
const scanCode = computed(() => /^[A-F0-9]{10}$/.test(option('sample_receipt') || '') ? option('sample_receipt') : '')
const reqLang = ref(language(option('lang')))
const malformed = ['entry', 'lang', 'variant', 'pack', 'spec'].some(key =>
  route.query[key] !== undefined && !option(key)) || (option('lang') !== undefined && !reqLang.value)

const shortCode = computed(() => String(route.params.shortCode || '').trim())
const entryCode = computed(() => (typeof route.query.entry === 'string' ? route.query.entry.trim() : undefined))
const effectiveEntryCode = computed(() => entryCode.value || snapshot.value?.entry_code?.trim() || undefined)
const bookmarkKey = computed(() => 'ak_task_bm_v2_' + JSON.stringify([
  shortCode.value, entryCode.value, reqLang.value || snapshot.value?.lang, snapshot.value?.locked_channel,
  selectedVariant.value || snapshot.value?.variant, selectedPack.value || snapshot.value?.pack,
  selectedSpec.value || snapshot.value?.spec,
]))

const loading = ref(true)
const busy = ref(false)
const errorStatus = ref<number | null>(null)
const errorMessage = ref('')
const actionError = ref('')

const blockedStatus = ref<number | null>(null)
const blockedTitle = ref(gText('该产品指南已暂停分发', 'Guide Temporarily Suspended'))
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

const selectedVariant = ref(option('variant'))
const selectedPack = ref(option('pack'))
const selectedSpec = ref(option('spec'))

function selection(variant = selectedVariant.value) {
  return { variant, pack: selectedPack.value, spec: selectedSpec.value }
}
function matchesOrigin(view: SharedTaskSnapshot, variant?: string) {
  const dims = selection(variant)
  return !!view.event_id && !!language(view.lang) && (!reqLang.value || reqLang.value === view.lang)
    && (!entryCode.value || view.entry_code === entryCode.value)
    && (view.scope_matched === false || (!dims.variant || view.variant === dims.variant)
      && (!dims.pack || view.pack === dims.pack) && (!dims.spec || view.spec === dims.spec))
}

const submitState = ref<SharedResultSubmitState>('idle')
const submitError = ref('')
const pendingEventPayload = ref<Record<string, any> | null>(null)

let reqSeq = 0
let didScan = false

const hasSelectedScope = computed(() =>
  Boolean(selectedVariant.value || selectedPack.value || selectedSpec.value),
)

const taskSteps = computed(() => getTaskSteps(snapshot.value, currentTask.value))
const activeStep = computed(() => taskSteps.value[stepIdx.value] || null)

function formatSupportText(sc?: Record<string, any> | null): string {
  return sc?.channel === 'AMAZON_PURE_SUPPORT'
    ? gText('请在亚马逊原订单内联系卖家。没有订单时可请下单人代问。', 'Please contact the seller via your Amazon order messages. If gifted, ask the buyer.')
    : gText('请回到购买平台联系店铺客服。没有订单时可请下单人代问。', 'Please contact official support via your original purchase platform. If gifted, ask the buyer.')
}

function readBookmark(): TaskBookmark | null {
  try {
    const raw = localStorage.getItem(bookmarkKey.value)
    if (!raw) return null
    const parsed = JSON.parse(raw) as TaskBookmark
    if (!parsed?.event_id || !Number.isInteger(parsed.stepIdx) || parsed.stepIdx < 0
        || !Number.isFinite(parsed.saved_at) || parsed.saved_at > Date.now()
        || Date.now() - parsed.saved_at > BOOKMARK_TTL_MS) {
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
    status === 404 ? gText('当前入口暂无公开指南', 'No Public Guide Available') : status === 503 ? gText('暂时无法核实当前版本', 'Unable to Verify Edition') : status === 423
      ? gText('该产品指南已暂停分发', 'Guide Temporarily Suspended')
      : status === 410
        ? gText('该二维码入口已停用', 'QR Entry Retired')
        : gText('当前版本待重新确认', 'Edition Pending Verification')
  blockedMessage.value = message || gText('为避免误导，已停止当前操作，请联系原下单渠道客服。', 'To avoid confusion, this action was stopped. Please contact support via your original order.')
  blockedSupportText.value = formatSupportText(support ?? snapshot.value?.support_contact)
  currentTask.value = null
  stepIdx.value = 0
  clearBookmark()
  bookmarkNotice.value = null
  pendingEventPayload.value = null
  target.value = ''
  phase.value = 'home'
  snapshot.value = null
}

// 浏览器历史只保存页面序号。型号选择、交接正文、核对结果仅在当前页面内存中。
const visit = Date.now().toString(36)
const entryPath = window.location.pathname + window.location.search
let position = 0
function pushView() {
  void router.push({
    path: route.path, query: route.query, hash: '#view-' + (++position),
    state: { guideVisit: visit },
  })
}
function popView() {
  if (window.history.state?.guideVisit !== visit) return false
  router.back()
  return true
}
function handlePop() {
  if (window.location.pathname + window.location.search !== entryPath) return
  if (guide.value) void guide.value.onBack()
  else handleRestoreEvent()
}
function openScope() {
  if (hasSelectedScope.value) void handleSwitchScope()
  else phase.value = 'scope'
}

async function fetchLookup(variant?: string, preserve = false): Promise<SharedTaskSnapshot | null> {
  const previous = snapshot.value
  if (!previous) return null
  const mySeq = ++reqSeq
  busy.value = true
  actionError.value = ''
  try {
    const get = () => apiGetPublishedModel(shortCode.value, {
      entry: entryCode.value, lang: reqLang.value,
      target: variant ? 'lookup' : undefined,
      ...selection(variant),
    })
    const started = performance.now()
    let data = await get()
    if (mySeq !== reqSeq) return null
    if (performance.now() - started > SLOW_VERIFICATION_MS) {
      const retry = performance.now()
      data = await get()
      if (performance.now() - retry > VERIFICATION_RETRY_LIMIT_MS) throw new Error('Delayed response')
    }
    if (mySeq !== reqSeq) return null
    if (!matchesOrigin(data, variant) || data.entry_code !== previous.entry_code) {
      applyBlocked(409, gText('入口、语言或适用范围已变，请回原入口重新核实。', 'Entry, language, or variant changed. Please rescan the original QR code.'))
      return null
    }
    const changed = data.event_id !== previous.event_id || data.locked_channel !== previous.locked_channel
      || data.product_id !== previous.product_id || data.lang !== previous.lang
    if (changed) {
      target.value = ''
      clearBookmark()
      returnHome()
      await loadPublished()
      return null
    }
    const answer = data.lookup?.answer
    const prior = previous.lookup?.answer
    if (variant && (data.lookup?.state !== 'answer' || !answer || answer.variant !== variant
      || (prior?.variant === variant && (prior.rev !== answer.rev || prior.item_id !== answer.item_id)))) {
      applyBlocked(409, gText('面板或适配依据已变，请重新核实后再查看。', 'Panel or compatibility info changed. Please re-verify.'))
      return null
    }
    if (!variant && previous.lookup?.panels.length && !data.lookup?.panels.length) {
      applyBlocked(409, gText('面板图暂时不可用，请先联系店铺核实。', 'Panel diagram is temporarily unavailable. Please contact the store.'))
      return null
    }
    // 认款只用于当前只读问题，不能顺带选中操作任务的范围。
    snapshot.value = variant ? { ...previous, lookup: data.lookup } : data
    return data
  } catch (err: any) {
    if (mySeq !== reqSeq) return null
    const status = Number(err?.status || 0)
    if ([403, 404, 409, 410, 423].includes(status)) {
      applyBlocked(status, err?.message || gText('这条指导已失效，请先联系店铺。', 'This guide item is no longer active. Please contact the store.'))
    } else if (preserve) {
      actionError.value = gText('网络暂不可用，已保留当前内容。请联网后重新核对，暂时不要继续操作。', 'Offline — current view kept. Reconnect to verify before continuing.')
    } else {
      applyBlocked(503, gText('网络暂不可用，请联网后重新核对，或直接联系店铺。', 'Network unavailable. Reconnect to verify or contact the store.'))
    }
    return null
  } finally {
    if (mySeq === reqSeq) busy.value = false
  }
}

function onLookupTransition(action: LookupAction) {
  return fetchLookup(action.type === 'answer' ? action.variant : undefined)
}
async function verifyLookup(variant?: string) {
  return Boolean(await fetchLookup(variant, !!snapshot.value?.directory && !variant))
}

// 复制当下才取凭据。选择面板仅核实本次查询，不改写正在进行的操作任务。
async function resolveContact(ref: GuideReference): Promise<string | null> {
  const entry = entryCode.value
  const before = snapshot.value
  if (!before?.event_id || !entry || !reqLang.value || busy.value || navigator.onLine === false) return null
  if (ref.step_id && !ref.task_ref || ref.variant && selectedVariant.value && ref.variant !== selectedVariant.value) return null
  const view = await fetchLookup(ref.variant, true)
  if (!view || view.event_id !== before.event_id || view.entry_code !== entry || view.lang !== reqLang.value
    || view.scope_matched !== true || needsScopeSelection(view) || !view.variant || !view.pack || !view.spec
    || view.audience_key !== [view.locked_channel, view.lang, view.variant, view.pack, view.spec].join('|')) return null
  const dims = selection(ref.variant)
  if ((view.variant !== 'default' && dims.variant !== view.variant)
    || (view.pack !== 'default' && dims.pack !== view.pack) || (view.spec !== 'default' && dims.spec !== view.spec)) return null
  const target = view.directory?.targets.find(item => item.item_id === ref.task_ref)
  if (ref.task_ref && (!target || !before.directory?.targets.some(t => t.item_id === target.item_id && t.rev === target.rev))) return null
  const proof = ref.step_id ? target?.steps.find(step => step.item_id === ref.step_id)?.support_proof
    : ref.task_ref ? target?.support_proof : view.support_proof
  if (!proof || !/^[a-f0-9]{64}$/.test(proof)) return null
  const fields = { model_id: view.product_id, entry_code: entry, event_id: view.event_id, lang: view.lang,
    variant: view.variant, pack: view.pack, spec: view.spec, task_ref: ref.task_ref, step_id: ref.step_id }
  if (unsafeHandoffText(JSON.stringify(fields))) return null
  return '【指南上下文】' + JSON.stringify({ ...fields, proof })
}
async function requestGuide(query: GuideQuestion): Promise<GuideReply> {
  const view = snapshot.value
  const entry = effectiveEntryCode.value
  const lang = reqLang.value || (view?.supported_langs?.length === 1 ? language(view.lang) : undefined)
  if (!view?.event_id || !entry || !lang || !matchesOrigin(view) || view.scope_matched === false) {
    return { status: 'ANSWERED', source: 'rule_fallback', event_id: view?.event_id || undefined,
      result: 'handoff', reason: 'scope', answer: gText('缺少原入口或语言，请重新扫码，或直接联系购买店铺核实。', 'Missing entry or language context. Please rescan the QR code or contact the store.') }
  }
  const current = reqSeq
  try {
    const response = await apiH5AiAssist({
      ...query, event_id: view.event_id, model_id: view.product_id,
      entry_code: entry, lang, ui_lang: guideUiLang.value, ...selection(),
    })
    if (response.status === 'HAZARD_ABORT' || response.result === 'hazard') return response
    if (current !== reqSeq || snapshot.value !== view || response.event_id !== view.event_id) {
      throw new Error(gText('指南已更新，请重新核实', 'Guide updated — please re-verify'))
    }
    return response
  } catch (error: any) {
    if ([403, 409, 410, 423].includes(error?.status) && current === reqSeq && snapshot.value === view) {
      applyBlocked(error.status, error.message)
    }
    throw error
  }
}

const runTarget: VerifyTarget = async (item, operation, index, next) => {
  const view = snapshot.value
  const step = item.steps[index]
  if (busy.value || !view?.event_id || !step) return false
  if (operation === 'read' || item.category === 'manual' || item.kind === 'reference' || item.kind === 'diagram') {
    const latest = await fetchLookup(undefined, true)
    if (!latest) return false
    if (!latest.directory?.targets.some(t => t.item_id === item.item_id && t.rev === item.rev && t.steps[index]?.item_id === step.item_id)) {
      applyBlocked(409, gText('当前说明或图示已更新，请重新核对。', 'This guide or diagram was updated. Please review again.'))
      return false
    }
    return true
  }
  const result = operation === 'finish'
  const action = operation === 'open' ? 'start_task' : operation === 'resume' ? 'resume_bookmark' : result ? 'submit_result' : 'advance_step'
  const ok = await verifyActionOnServer({
    action, taskId: item.item_id, stepId: operation === 'open' ? null : step.item_id,
    nextStepId: next === undefined ? null : item.steps[next]?.item_id,
  })
  if (!ok || !result) return ok
  dismissBookmark()
  if (!effectiveEntryCode.value || !item.recordable || item.scope !== 'product' || item.kind !== 'action') return true
  const task = view.tasks.find(t => t.item_id === item.item_id && t.rev === item.rev)
  const type = resolveEventTypeFromScene(task?.payload.scene)
  if (!type) return true
  if (pendingEventPayload.value?.task_ref !== item.item_id) {
    pendingEventPayload.value = {
      model_id: view.product_id, event_type: type, entry_code: effectiveEntryCode.value,
      publication_id: view.event_id, audience_key: view.audience_key, lang: view.lang,
      variant: selectedVariant.value || view.variant, pack: selectedPack.value || view.pack, spec: selectedSpec.value || view.spec,
      task_ref: item.item_id, result_basis: 'user_explicit_confirmed',
      client_event_id: 'ev_' + view.event_id + '_' + item.item_id + '_' + Date.now(),
    }
  }
  await sendPendingEvent()
  if (submitState.value === 'blocked') applyBlocked(409, submitError.value)
  else if (submitState.value === 'submit_failed') actionError.value = submitError.value
  return submitState.value === 'recorded'
}

function bookmarkTarget(item: GuideTarget, index: number) {
  const view = snapshot.value
  if (!view) return
  const bm: TaskBookmark = {
    event_id: view.event_id || '', release_no: view.release_no ?? null, audience_key: view.audience_key,
    variant: selectedVariant.value || view.variant, pack: selectedPack.value || view.pack || null, spec: selectedSpec.value || view.spec || null,
    task_id: item.item_id, title: item.title, stepIdx: index, saved_at: Date.now(),
  }
  saveBookmark(bm)
  bookmarkNotice.value = { task_id: item.item_id, title: item.title, stepIdx: index, stale: false, _raw: bm }
}

async function recordScan(view: SharedTaskSnapshot) {
  if (didScan || !view.event_id || !effectiveEntryCode.value || initialTarget || route.query.preview || route.query.demo) return
  didScan = true
  try {
    await apiRecordH5Event({
      model_id: view.product_id,
      event_type: 'SCAN',
      entry_code: effectiveEntryCode.value,
      publication_id: view.event_id,
      lang: view.lang, audience_key: view.audience_key, ...selection(),
      client_event_id: 'scan_' + visit + '_' + Math.random().toString(36).slice(2),
    })
  } catch (err: any) {
    if (snapshot.value?.event_id === view.event_id && [403, 409, 410, 423].includes(err?.status)) {
      applyBlocked(err.status, err.message)
    }
  }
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
    // 动作重验携带刚才已读到的完整范围。未认款的目录不得从候选项补齐。
    const confirmed = snapshot.value.scope_matched && !needsScopeSelection(snapshot.value)
      && snapshot.value.directory?.targets.length ? snapshot.value : undefined
    const payload = {
      action: params.action,
      event_id: snapshot.value.event_id,
      entry_code: effectiveEntryCode.value,
      audience_key: snapshot.value.audience_key,
      lang: reqLang.value,
      variant: selectedVariant.value || confirmed?.variant,
      pack: selectedPack.value || confirmed?.pack,
      spec: selectedSpec.value || confirmed?.spec,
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
      applyBlocked(409, res.message || gText('当前内容核准已撤回，已停止继续操作。', 'Approval for this item was withdrawn. Action stopped.'), res.support_contact)
      return false
    }
    return true
  } catch (err: any) {
    if (mySeq !== reqSeq) return false
    const st = Number(err?.status || 0)
    if (st === 404 && store.product?.read_mode === 'v1') {
      applyBlocked(st, gText('目前没有可在此入口查看的指导，请向购买店铺核实。', 'No guide is available at this entry. Please contact the store.'))
    } else if (st === 423 || st === 409 || st === 410 || st === 403) {
      applyBlocked(st, err?.message || gText('当前内容已暂停或授权已变更', 'Content is paused or authorization changed'))
      return false
    }
    actionError.value = gText('网络暂不可用，无法确认当前版本是否仍然有效，请恢复联网后重试。', 'Offline — cannot verify guide status. Reconnect and retry.')
    return false
  } finally {
    if (mySeq === reqSeq) busy.value = false
  }
}

async function handleStartTask(task: SharedKnowledgeItem) {
  if (busy.value) return
  const ok = await verifyActionOnServer({ action: 'start_task', taskId: task.item_id })
  if (!ok) return
  target.value = ''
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
  const view = snapshot.value
  if (bm.event_id !== view.event_id || bm.audience_key !== view.audience_key || !matchesOrigin(view)
      || (bm.variant || null) !== (view.variant || null) || (bm.pack || null) !== (view.pack || null)
      || (bm.spec || null) !== (view.spec || null) || view.scope_matched === false) {
    dismissBookmark()
    actionError.value = gText('适用范围已变，请重新选择任务。', 'Selected scope changed. Please choose a task again.')
    return
  }
  if (snapshot.value.directory?.targets.some(t => t.item_id === bm.task_id)) {
    await guide.value?.resume(bm.task_id, bm.stepIdx)
    if (!actionError.value) dismissBookmark()
    return
  }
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
  } else if (dim === 'pack') {
    selectedPack.value = value
  } else if (dim === 'spec') {
    selectedSpec.value = value
  }
  currentTask.value = null
  target.value = ''
  stepIdx.value = 0
  await loadPublished(true)
}

async function handleSwitchScope() {
  if (busy.value) return
  selectedVariant.value = undefined
  selectedPack.value = undefined
  selectedSpec.value = undefined
  currentTask.value = null
  stepIdx.value = 0
  clearBookmark()
  await loadPublished(true)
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
      submitError.value = err?.message || gText('当前版本已暂停或无权记录该结果', 'Edition is paused or unauthorized to record results')
    } else {
      submitState.value = 'submit_failed'
      submitError.value = gText('还没收到服务器的确认。你可以重试，已收到的结果不会重复计数。', 'No server confirmation yet. You can retry safely without double-counting.')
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
  if (!evType || !effectiveEntryCode.value) {
    submitState.value = 'ended_local'
    return
  }
  const cid = `ev_${snapshot.value.event_id}_${currentTask.value.item_id}_${Date.now()}`
  pendingEventPayload.value = {
    model_id: snapshot.value.product_id || shortCode.value,
    event_type: evType,
    entry_code: effectiveEntryCode.value,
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
  target.value = ''
  currentTask.value = null
  stepIdx.value = 0
  submitState.value = 'idle'
  submitError.value = ''
  pendingEventPayload.value = null
  phase.value = 'home'
  window.scrollTo({ top: 0 })
}

function goLegacyHome() {
  router.push({ path: `/s/${shortCode.value}`, query: route.query })
}

async function copySummary() {
  copied.value = false
  copyFallback.value = false
  const text = handoffSummary.value
  if (unsafeHandoffText(text)) {
    actionError.value = gText('请先移除链接或粘贴的指南信息。', 'Please remove links or pasted guide metadata first.')
    return
  }
  if (!await verifyActionOnServer({ action: currentTask.value ? 'resume_bookmark' : 'restore_page' })
    || phase.value !== 'handoff' || text !== handoffSummary.value) return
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

function handleSwitchLang(next: 'zh' | 'en') {
  setGuideUiLang(next)
  store.setLanguage(next)
  const view = snapshot.value
  // Only switch content slice lang when the product actually published that language;
  // otherwise keep reqLang on the real published slice so verify-action & support_proof stay valid.
  if (view?.supported_langs?.includes(next) && reqLang.value !== next) {
    const activeTab = guide.value?.currentTab?.() || 'guide'
    target.value = activeTab === 'guide' ? '' : activeTab
    reqLang.value = next
    const nextQuery: Record<string, any> = { ...route.query, lang: next }
    if (activeTab === 'guide') delete nextQuery.target
    else nextQuery.target = activeTab
    if (route.query.lang === next) {
      currentTask.value = null
      stepIdx.value = 0
      void loadPublished()
    } else {
      void router.replace({ path: route.path, query: nextQuery })
    }
  }
}

async function loadPublished(picking = false) {
  const mySeq = ++reqSeq
  loading.value = true
  errorStatus.value = null
  errorMessage.value = ''
  blockedStatus.value = null
  actionError.value = ''
  try {
    if (malformed) return applyBlocked(409, gText('入口或范围参数有误，请从原入口重新扫码。', 'Invalid entry or scope parameters. Please rescan the original QR code.'))
    const data = await apiGetPublishedModel(shortCode.value, {
      entry: entryCode.value,
      lang: reqLang.value,
      variant: selectedVariant.value,
      pack: selectedPack.value,
      spec: selectedSpec.value,
    })
    if (mySeq !== reqSeq) return
    if (!matchesOrigin(data)) return applyBlocked(409, gText('此入口没有对应语言或适用范围的有效指南，请联系购买店铺。', 'No valid guide for this language or scope at this entry. Contact the store.'))
    // If the user already chose a UI language (e.g. EN) and this bilingual product has that published slice, load it automatically.
    if (!reqLang.value && data.supported_langs?.includes(guideUiLang.value) && data.lang !== guideUiLang.value) {
      const nextQuery = { ...route.query, lang: guideUiLang.value }
      void router.replace({ path: route.path, query: nextQuery })
      return
    }
    // 可阅读服务端默认语言，但多语种且未选择时不据此生成交接凭据。
    if (!reqLang.value && data.supported_langs.length === 1 && data.supported_langs[0] === data.lang)
      reqLang.value = language(data.lang)
    try {
      if (!window.localStorage.getItem('akkk_ui_lang') && (data.lang === 'en' || data.lang === 'zh')) {
        setGuideUiLang(data.lang, false)
      }
    } catch { /* ignore storage errors */ }
    const changed = snapshot.value && snapshot.value.event_id !== data.event_id
    if (changed) {
      returnHome()
      clearBookmark()
    }
    snapshot.value = data
    void recordScan(data)
    if (changed) actionError.value = gText('产品指南已更新，请重新选择任务。', 'Product guide updated. Please select a task again.')
    if (submitState.value === 'submitting' && pendingEventPayload.value) {
      submitState.value = 'submit_failed'
      submitError.value = gText('还没收到服务器的确认。你可以重试，已收到的结果不会重复计数。', 'No server confirmation yet. You can retry safely without double-counting.')
    }
    if (needsScopeSelection(data) && (picking || phase.value === 'scope') && (!currentTask.value || !data.items[currentTask.value.item_id])) {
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
        stale: bm.event_id !== data.event_id || bm.audience_key !== data.audience_key ||
          !(data.tasks.some(t => t.item_id === bm.task_id && !t.payload.guide_kind)
            || data.directory?.targets.some(t => t.item_id === bm.task_id && t.kind === 'action' && !!t.steps[bm.stepIdx])),
        _raw: bm,
      }
    } else {
      bookmarkNotice.value = null
    }
  } catch (err: any) {
    if (mySeq !== reqSeq) return
    const st = Number(err?.status || 0) || null
    if (st === 404 && store.product?.read_mode === 'v1') {
      applyBlocked(st, gText('目前没有可在此入口查看的指导，请向购买店铺核实。', 'No guide is available at this entry. Please contact the store.'))
    } else if (st === 423 || st === 409 || st === 410 || st === 403) {
      applyBlocked(st, err?.message || gText('该产品指南已暂停或授权变更', 'Product guide is paused or authorization changed'))
    } else {
      errorStatus.value = st
      errorMessage.value = err?.message || gText('读取失败，请检查网络后重试', 'Failed to load — check your connection and retry')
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
    if (guide.value) void verifyLookup(guide.value.variant())
    else void loadPublished()
  }
}

function handlePageShow(e: PageTransitionEvent) {
  if (e.persisted) handleRestoreEvent()
}

onMounted(() => {
  void loadPublished()
  document.addEventListener('visibilitychange', handleRestoreEvent)
  window.addEventListener('pageshow', handlePageShow)
  window.addEventListener('online', handleRestoreEvent)
  window.addEventListener('popstate', handlePop)
})

onUnmounted(() => {
  ++reqSeq
  document.removeEventListener('visibilitychange', handleRestoreEvent)
  window.removeEventListener('pageshow', handlePageShow)
  window.removeEventListener('online', handleRestoreEvent)
  window.removeEventListener('popstate', handlePop)
})
</script>

<style scoped>
.bookmark { background: white; padding: 14px; border: 1px solid #EAECF0; border-radius: 14px; font-size: 14px; }
.bookmark button { color: #2563EB; margin-right: 16px; min-height: 44px; font-weight: 600; }
</style>
