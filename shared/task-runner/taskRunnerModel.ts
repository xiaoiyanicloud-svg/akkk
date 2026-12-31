// Shared deterministic task runner types & helpers for BOTH Consumer H5 and Merchant Private Trial.
import { gText, guideUiLang } from './guideI18n'

export interface SharedRefItem {
  slot: string
  target_id: string
  position: number
}

export interface SharedKnowledgeItem {
  item_id: string
  item_kind: string
  rev: number
  payload: Record<string, any>
  refs: SharedRefItem[]
}

export interface SharedScopeOption {
  dimension?: 'variant' | 'pack' | 'spec' | string
  value?: string
  variant_key: string
  label: string
  visual_cue: string
  photo_url: string
}

export interface SharedTaskSnapshot {
  support_proof?: string
  brand_i18n?: Record<string, string>
  product_name_i18n?: Record<string, string>
  directory?: GuideDirectory | null
  lookup?: GuideLookupData | null
  has_scoped_tasks?: boolean
  read_mode: 'v1'
  product_id: string
  model_code: string
  event_id?: string | null
  release_no?: number | null
  occurred_at?: string | null
  locked_channel: string
  entry_code?: string | null
  audience_key: string | null
  lang: string | null
  variant: string | null
  pack?: string | null
  spec?: string | null
  supported_langs: string[]
  needs_scope_selection?: boolean
  needs_variant_selection: boolean
  scope_dimension?: 'variant' | 'pack' | 'spec' | string | null
  scope_prompt?: string
  scope_options?: SharedScopeOption[]
  variant_options: SharedScopeOption[]
  scope_matched?: boolean
  variant_matched: boolean
  tasks: SharedKnowledgeItem[]
  items: Record<string, SharedKnowledgeItem>
  support_contact: Record<string, any>
  expired_policy_ids?: string[]
}

export type GuideCategory = 'install' | 'use' | 'manual' | 'fault'
export function viewTitle(title: string, lang?: string) {
  if (gText('zh', 'en', lang) === 'en') {
    return /^view\b/i.test(title) ? title : `View ${title}`
  }
  return title.startsWith('查看') ? title : '查看' + title
}

export const categoryNames = {
  install: '安装教程', use: '使用教程', manual: '产品说明书', fault: '故障排查',
} as const

export const categoryNamesEn = {
  install: 'Setup', use: 'Use & Care', manual: 'Manual', fault: 'Fix Issues',
} as const

export function getCategoryName(category: GuideCategory, lang?: string): string {
  return gText(categoryNames[category], categoryNamesEn[category], lang)
}

// 只在厂家明确记载整组已接好时改变核对提示，部分预装或不确定仍展示原文。
export function preassembled(step: GuideStep): boolean {
  const text = step.instruction
  return /(?:出厂时?|整组)?已(?:预装|接好|装好|装在|固定在|连接好)/.test(text)
    && !/是否|可能|部分|尚未|并非|未必|如果|不一定|若|按需|有的|仅限|[?？]/.test(text)
}
export interface GuideStep {
  support_proof?: string
  item_id: string
  title: string
  instruction: string
  expected_result: string
  photo_url?: string
  wrong_url?: string
  wrong_tip?: string
  location?: string
  help_question?: string
  help_text?: string
  x?: number
  y?: number
}

export interface GuideGuidance {
  care?: 'personal' | 'professional'
  preparation?: string[]
  stop_condition?: string
}

export interface GuideTarget {
  guidance?: GuideGuidance
  ai_citable?: boolean
  support_proof?: string
  item_id: string
  rev: number
  category: GuideCategory
  kind: 'action' | 'checklist' | 'professional' | 'diagram' | 'reference' | 'diagnose'
  title: string
  summary: string
  prerequisite: string
  aliases: string[]
  steps: GuideStep[]
  failure: string
  source: string
  related_id?: string
  photo_url?: string
  scope: 'product' | 'accessory'
  recordable: boolean
}

export interface GuideDirectory {
  brand: string
  product_name: string
  device_url?: string
  targets: GuideTarget[]
}
export type GuidePhase = 'precheck' | 'step' | 'result' | 'done'
export type GuideOutcome = 'match' | 'still_failing' | 'uncertain' | 'not_done'
export type GuideOperation = 'open' | 'move' | 'read' | 'finish' | 'resume'
export type VerifyTarget = (target: GuideTarget, operation: GuideOperation, index: number, next?: number) => Promise<boolean>
export interface GuideFacts {
  variant?: string
  marking?: string
  sealed?: boolean
  attempted?: boolean
}
export interface GuideTurn {
  role: 'user' | 'assistant'
  text: string
}
export interface GuideAction {
  type: 'open_target' | 'open_category' | 'open_parts' | 'open_service' | 'open_diagram' | 'open_handoff'
  label: string
  target_id?: string | null
  category?: GuideCategory | null
}
export interface GuideQuestion {
  question: string
  task_ref?: string
  step_id?: string
  facts?: GuideFacts
  confirmed?: boolean
  mode?: 'local' | 'manual'
  history?: GuideTurn[]
}
export type GuideReference = { task_ref?: string; step_id?: string; variant?: string }
export interface GuideReply {
  status: 'ANSWERED' | 'HAZARD_ABORT'
  answer: string
  source: string
  result?: 'answer' | 'clarify' | 'confirm' | 'mismatch' | 'handoff' | 'hazard' | 'manual'
  event_id?: string
  facts?: GuideFacts
  missing?: 'variant' | 'attempted' | 'confirm'
  options?: string[]
  suggestions?: string[]
  citation?: { title: string; text: string }
  task_ref?: string
  expected_marking?: string
  reason?: string
  actions?: GuideAction[]
}

// 入口仅定位问题。面板只能由用户比对实物后选定，答案由当前版本返回。
export interface GuidePanel {
  variant: string
  label: string
  photo_url: string
}

export interface GuideLookupData {
  state: 'identify' | 'answer' | 'unavailable'
  product_name?: string
  device_url?: string
  brand: string
  model: string
  title: string
  prompt: string
  panels: GuidePanel[]
  answer?: {
    variant: string
    item_id: string
    rev: number
    marking: string
    professional: boolean
  } | null
  summary_fields?: string[]
}

export type LookupAction =
  | { type: 'answer'; variant: string }
  | { type: 'unknown' }
  | { type: 'failed' }
  | { type: 'reset' }

export type LookupReason =
  | 'context' | 'help' | 'wrong_model' | 'unknown' | 'different' | 'unreadable'
  | 'failed' | 'not_checked' | 'not_sure' | 'service' | 'parts' | 'risk'

export function lookupSummary(
  snapshot: SharedTaskSnapshot,
  reason: LookupReason,
  panel: GuidePanel | undefined,
  observation = '',
  lang?: string,
): string {
  const isEn = gText('zh', 'en', lang) === 'en'
  const fields = new Set(snapshot.lookup?.summary_fields || [])
  const statements: string[] = []
  if (fields.has('model') && reason !== 'wrong_model' && snapshot.model_code) {
    statements.push(isEn ? `Model: ${snapshot.model_code}.` : `机型是 ${snapshot.model_code}。`)
  }
  if (fields.has('panel') && panel) {
    statements.push(isEn ? `Panel matches “${panel.label}”.` : `面板与「${panel.label}」一致。`)
  }
  const note = lookupObservation(reason, observation, lang)
  if (fields.has('observation') && note) statements.push(note)
  return statements.join('\n')
}

export function lookupObservation(reason: LookupReason, observation = '', lang?: string) {
  if (gText('zh', 'en', lang) === 'en') {
    const notesEn: Record<LookupReason, string> = {
      context: observation,
      help: 'Please help me verify this.',
      wrong_model: 'The model on my device does not match this page. Please help confirm.',
      unknown: 'I have not confirmed the panel variant yet. Please help identify it.',
      different: 'The box marking differs from the compatible marking. Please verify.',
      unreadable: 'The box marking is unclear. Please help verify.',
      failed: 'I checked according to the guide, but the indicator is still on. What should I do next?',
      not_checked: 'The indicator is still on and I have not checked yet. How should I proceed?',
      not_sure: 'The indicator is still on and I am unsure if I checked it. Please help verify.',
      service: 'I would like to ask about replacement service.',
      parts: observation,
      risk: 'There may be an abnormal condition. Professional assistance is needed.',
    }
    return notesEn[reason]
  }
  const notes: Record<LookupReason, string> = {
    context: observation,
    help: '请帮我核实一下。',
    wrong_model: '机身型号与页面不一致，请帮我确认是哪款。',
    unknown: '面板款式还没确认，请帮我辨认。',
    different: '外盒标记与适配标记不同，请帮我核实。',
    unreadable: '外盒标记看不清，请帮我核实。',
    failed: '我已按说明检查过，提示仍亮。请帮我确认下一步。',
    not_checked: '提示还亮，我还没检查过。请问该怎么处理？',
    not_sure: '提示还亮，我不确定是否检查过。请帮我核实。',
    service: '我想问一下更换服务的安排。',
    parts: observation,
    risk: '可能有异常情况，需要专业人员协助。',
  }
  return notes[reason]
}

export type SharedTaskPhase = 'scope' | 'home' | 'precheck' | 'step' | 'result' | 'done' | 'handoff'
export type SharedResultSubmitState =
  | 'idle'
  | 'submitting'
  | 'recorded'
  | 'ended_local'
  | 'submit_failed'
  | 'blocked'

export interface SharedBookmarkNotice {
  task_id: string
  title: string
  stepIdx: number
  stale: boolean
}

export function getScopeOptions(snapshot: SharedTaskSnapshot | null): SharedScopeOption[] {
  if (!snapshot) return []
  const list = Array.isArray(snapshot.scope_options) && snapshot.scope_options.length
    ? snapshot.scope_options
    : snapshot.variant_options || []
  return list.map(option => {
    if (option.label !== 'default' || (option.value || option.variant_key) !== 'default') return option
    // 保留提交值，避免把内部范围代号展示成买家应在实物上寻找的标记。
    return { ...option, label: gText('未单独标明', 'Unspecified ') + getScopeDimensionLabel(option.dimension || snapshot.scope_dimension) }
  })
}

export function needsScopeSelection(snapshot: SharedTaskSnapshot | null): boolean {
  if (!snapshot) return false
  return Boolean(snapshot.needs_scope_selection ?? snapshot.needs_variant_selection)
}

export function getScopeDimensionLabel(dim?: string | null, lang?: string): string {
  const isEn = gText('zh', 'en', lang) === 'en'
  if (dim === 'pack') return isEn ? 'pack' : '包装'
  if (dim === 'spec') return isEn ? 'spec' : '规格'
  return isEn ? 'variant' : '款式'
}

export function getScopePrompt(snapshot: SharedTaskSnapshot | null, lang?: string): string {
  const isEn = gText('zh', 'en', lang) === 'en'
  if (!isEn && snapshot?.scope_prompt) return snapshot.scope_prompt
  const dim = snapshot?.scope_dimension || 'variant'
  if (dim === 'pack') return isEn ? 'Select the factory packaging you received' : '请选择你收到的出厂包装'
  if (dim === 'spec') return isEn ? 'Select your installation specification' : '请选择你的安装规格'
  return isEn ? 'Select your hardware variant' : '请选择你手里的硬件款式'
}

export function getTaskSteps(
  snapshot: SharedTaskSnapshot | null,
  task: SharedKnowledgeItem | null,
): SharedKnowledgeItem[] {
  if (!snapshot || !task) return []
  return (task.refs || [])
    .filter((r) => r.slot === 'steps')
    .sort((a, b) => Number(a.position || 0) - Number(b.position || 0))
    .map((r) => snapshot.items[r.target_id])
    .filter((x): x is SharedKnowledgeItem => Boolean(x))
}

export function getTaskSafety(
  snapshot: SharedTaskSnapshot | null,
  task: SharedKnowledgeItem | null,
): SharedKnowledgeItem[] {
  if (!snapshot || !task) return []
  return (task.refs || [])
    .filter((r) => r.slot === 'safety' || r.slot === 'safety_warnings')
    .map((r) => snapshot.items[r.target_id])
    .filter((x): x is SharedKnowledgeItem => Boolean(x))
}

export function getTaskPackItems(
  snapshot: SharedTaskSnapshot | null,
  task: SharedKnowledgeItem | null,
): SharedKnowledgeItem[] {
  if (!snapshot || !task) return []
  return (task.refs || [])
    .filter((r) => r.slot === 'pack_lines' || r.slot === 'parts')
    .map((r) => snapshot.items[r.target_id])
    .filter((x): x is SharedKnowledgeItem => Boolean(x))
}

export function getTaskExits(
  snapshot: SharedTaskSnapshot | null,
  task: SharedKnowledgeItem | null,
): SharedKnowledgeItem[] {
  if (!snapshot || !task) return []
  return (task.refs || [])
    .filter((r) => r.slot === 'failure_exit')
    .map((r) => snapshot.items[r.target_id])
    .filter((x): x is SharedKnowledgeItem => Boolean(x))
}

export function getStepMedia(
  snapshot: SharedTaskSnapshot | null,
  step: SharedKnowledgeItem | null,
): SharedKnowledgeItem[] {
  if (!snapshot || !step) return []
  const mids = Array.isArray(step.payload?.media_ids) ? step.payload.media_ids : []
  return mids
    .map((id: string) => snapshot.items[id])
    .filter((it): it is SharedKnowledgeItem => Boolean(it && it.item_kind === 'media' && it.payload?.public_url))
}

export function resolveEventTypeFromScene(sceneRaw: unknown): 'INSTALL_DONE' | 'FAULT_SOLVED' | null {
  const sc = String(sceneRaw || '').trim().toLowerCase()
  if (['install', 'unboxing_install', 'setup', 'installation'].includes(sc)) return 'INSTALL_DONE'
  if (['fault', 'fault_diagnosis', 'troubleshooting', 'repair'].includes(sc)) return 'FAULT_SOLVED'
  return null
}

export function formatChannelLabel(snapshot: SharedTaskSnapshot | null, langOverride?: string): string {
  if (!snapshot) return ''
  const isEn = gText('zh', 'en', langOverride) === 'en'
  const ch = snapshot.locked_channel === 'AMAZON_PURE_SUPPORT'
    ? (isEn ? 'Amazon Support' : '亚马逊纯支持')
    : (isEn ? 'Official Direct' : '官方直连')
  const lang = snapshot.lang === 'en' ? 'English' : snapshot.lang === 'de' ? 'Deutsch' : (isEn ? 'Chinese' : '中文')
  const tags: string[] = []
  if (snapshot.variant && snapshot.variant !== 'default') tags.push(snapshot.variant)
  if (snapshot.pack && snapshot.pack !== 'default') tags.push(isEn ? `Pack:${snapshot.pack}` : `包装:${snapshot.pack}`)
  if (snapshot.spec && snapshot.spec !== 'default') tags.push(isEn ? `Spec:${snapshot.spec}` : `规格:${snapshot.spec}`)
  return `${ch} · ${lang}${tags.length ? ` · ${tags.join(' / ')}` : ''}`
}

export type FitChoice = 'match' | 'mismatch' | 'unclear' | 'professional' | 'already_tried'

export const fitHandoffNotes = {
  mismatch: '实物标记与适配说明不一致，尚未继续安装。',
  unclear: '耗材标记看不清，需要人工核对适配。',
  professional: '本任务需要专业人员处理，尚未自行拆装。',
  already_tried: '我已经换过耗材，指示灯仍亮，请协助判断后续处理。',
}

export const fitHandoffNotesEn = {
  mismatch: 'The physical marking does not match compatibility specs. Installation has not started.',
  unclear: 'The marking is unreadable. Manual compatibility verification is needed.',
  professional: 'This task requires a qualified professional. Self-disassembly has not been attempted.',
  already_tried: 'I already replaced the part, but the indicator is still on. Please advise.',
}

export function getFitHandoffNote(choice: keyof typeof fitHandoffNotes, lang?: string): string {
  return gText(fitHandoffNotes[choice], fitHandoffNotesEn[choice], lang)
}

export function buildHandoffSummary(params: {
  snapshot: SharedTaskSnapshot | null
  modelCodeFallback: string
  task: SharedKnowledgeItem | null
  triedStepTitles: string[]
  reason: 'still_failing' | 'uncertain' | 'unknown'
  lang?: string
}): string {
  const isEn = gText('zh', 'en', params.lang ?? guideUiLang.value) === 'en'
  const model = params.snapshot?.model_code || params.modelCodeFallback
  if (isEn) {
    const ver = params.snapshot?.release_no ? `v${params.snapshot.release_no}` : 'Trial'
    const taskName = params.task?.payload?.title || 'No specific task selected'
    const tried = params.triedStepTitles.length ? params.triedStepTitles.join(' → ') : 'No confirmed steps yet'
    const outcomeText =
      params.reason === 'still_failing'
        ? 'Still unresolved after following steps'
        : params.reason === 'uncertain'
          ? 'Unclear or uncertain result (not marked complete)'
          : 'Unsure about applicable version / needs human help'
    return [
      '[AKKK Support Handoff]',
      `Model: ${model} (${ver})`,
      `Task: ${taskName}`,
      `Steps tried: ${tried}`,
      `Result: ${outcomeText}`,
      'Note: (Optional details — order number or photos not required)',
    ].join('\n')
  }
  const ver = params.snapshot?.release_no ? `第 ${params.snapshot.release_no} 版` : '候选试走'
  const taskName = params.task?.payload?.title || '未选定具体任务'
  const tried = params.triedStepTitles.length ? params.triedStepTitles.join(' → ') : '暂未确认已执行步骤'
  const outcomeText =
    params.reason === 'still_failing'
      ? '按步骤操作后仍异常 / 未解决'
      : params.reason === 'uncertain'
        ? '现象看不清或不确定（未宣称完成）'
        : '不确定适用版本或需要人工协助'
  return [
    '【一物一灵 · 人工支持交接】',
    `型号：${model}（${ver}）`,
    `当前需求：${taskName}`,
    `已尝试步骤：${tried}`,
    `当前结果：${outcomeText}`,
    '备注：（可自行补充实际情况，无需强制附订单号或照片）',
  ].join('\n')
}
