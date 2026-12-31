<template>
  <section class="ling-flow target-view" :class="{outcomes:phase==='result',arrange:installation&&!trial}" :aria-busy="busy">
    <template v-if="phase === 'done'">
      <h1>{{ readOnly ? gText('已查看', 'Viewed') : target.scope === 'accessory' ? gText('配件已核对', 'Accessory checked') : gText('已确认结果', 'Confirmed') }}</h1>
      <p>{{ target.title }}</p>
      <p v-if="target.scope === 'accessory'" class="ling-tip">{{ gText('已核对的是当前配件，整机安装进度保持不变。', 'This checks the accessory only — main device progress is unchanged.') }}</p>
      <button class="ling-main" @click="emit('back')">{{ gText('返回指南', 'Back to Guide') }}</button>
    </template>
    <template v-else-if="phase === 'result'">
      <div class="progress"><i v-for="n in count" :key="n" class="blue"/>{{ padded(count) }} / {{ padded(count) }}　{{ gText('核对结果', 'Check Result') }}</div>
      <div class="ling-heading">
        <h1>{{ readOnly ? gText('已查看这项说明吗？', 'Finished reviewing?') : gText('实际结果符合说明吗？', 'Does the result match?') }}</h1>
      </div>
      <div v-if="target.scope==='accessory'&&url&&image(url)" class="ling-figure result-picture">
        <button class="open-art" :disabled="busy" :aria-label="gText('放大结果对照图', 'Zoom result photo')" @click="show(url,target.title)">
          <img :src="image(url)" :alt="caption"/>
        </button>
      </div>
      <div class="ling-list results">
        <button class="ling-row" :disabled="busy" @click="outcome('match')"><i><GuideIcon name="check"/></i><span>{{ readOnly ? gText('已看完', 'Done reading') : gText('符合预期', 'Matches expected') }}<small v-if="step?.expected_result">{{ step.expected_result }}</small></span><GuideIcon name="next"/></button>
        <button class="ling-row" :disabled="busy" @click="outcome('still_failing')"><i><GuideIcon name="support"/></i><span>{{ gText('试过了，仍未解决', 'Tried, still not working') }}<small>{{ gText('不用重试，请店铺接手', 'Contact store support') }}</small></span><GuideIcon name="next"/></button>
        <button v-if="!readOnly && !trial" class="ling-row" @click="emit('danger')">
          <i><GuideIcon name="help"/></i><span>{{ target.guidance?.stop_condition || gText('出现异常或危险', 'Abnormal or unsafe') }}<small>{{ gText('停止操作，联系店铺', 'Stop & contact support') }}</small></span><GuideIcon name="next"/>
        </button>
        <button class="ling-row" :disabled="busy" @click="outcome('uncertain')"><i><GuideIcon name="help"/></i><span>{{ gText('无法确定，找客服核实', 'Unsure — ask support') }}</span><GuideIcon name="next"/></button>
        <button class="ling-row" :disabled="busy" @click="outcome('not_done')"><i><GuideIcon name="back"/></i><span>{{ gText('还没试，回去看看', 'Not tried — go back') }}</span><GuideIcon name="next"/></button>
      </div>
    </template>
    <template v-else-if="!step">
      <h1>{{ gText('当前内容已变更', 'Content updated') }}</h1><button class="ling-alt" @click="emit('back')">{{ gText('返回指南重新核实', 'Back to guide') }}</button>
    </template>
    <template v-else>
      <div v-if="!readOnly && !finding && !diagnosis" class="progress">
        <i v-for="n in count" :key="n" :class="{ blue:n <= position }"/>{{ padded(position) }} / {{ padded(count) }}　{{ progressTitle }}
      </div>
      <div v-if="!diagram && !finding" class="ling-heading">
        <h1>{{ title }}</h1>
        <p v-if="detail && detail!==title">{{ detail }}</p>
      </div>
      <div v-if="url" class="ling-figure">
        <div v-if="image(url)" :class="{ 'diagram-art': diagram }">
          <button class="open-art" :disabled="busy" :aria-label="gText('放大对照图', 'Zoom diagram')" @click="show(url, step.title)"><img :src="image(url)" :alt="caption"/></button>
          <template v-if="diagram">
            <template v-for="{point, index} in hotspots" :key="point.item_id">
              <i class="anchor" aria-hidden="true" :style="pointStyle(point, true)"/>
              <button class="spot" :style="pointStyle(point)" :aria-pressed="index === stepIndex" :disabled="busy" @click="select(index)">
                {{ padded(index + 1) }} {{ point.title }}
              </button>
            </template>
          </template>
        </div>
        <button v-else class="ling-alt" @click="retry">{{ image(url) === '' ? gText('图示未加载，点这里重试', 'Diagram failed — tap to retry') : gText('正在核实图示…', 'Verifying diagram…') }}</button>
      </div>
      <template v-if="finding">
        <div class="ling-heading"><h1>{{ finding.location || finding.title }}</h1><p>{{ finding.instruction }}</p></div>
        <p v-if="preassembled(finding)" class="ling-box">{{ gText('请在已装好的组件上核对，不用拆下或另找散件。', 'Check on the pre-assembled part — do not remove it.') }}</p>
        <button class="ling-main" :disabled="blocked" @click="found">{{ preassembled(finding) ? gText('已核对，回到清单', 'Checked — back to list') : gText('找到了，回到清单', 'Found — back to list') }}</button>
        <button class="ling-alt" @click="support(gText('未找到「' + finding.title + '」，请帮我核实。', 'Missing “' + finding.title + '”. Please verify.'))">{{ gText('仍未找到，请店铺核实', 'Still missing — ask store') }}</button>
      </template>
      <template v-else-if="checklist">
        <div v-for="(entry,index) in entries" :key="entry.item_id" class="ling-list check-line">
          <button :ref="el => rows[index] = el as HTMLButtonElement" class="ling-row" :aria-pressed="checked.includes(entry.item_id)" :disabled="blocked" @click="toggle(entry.item_id)">
            <i><GuideIcon v-if="checked.includes(entry.item_id)" name="check" :size="16"/></i>
            <span><b>{{ entry.title }}</b><small v-if="entry.instruction!==entry.title">{{ entry.instruction }}</small></span>
          </button>
          <button class="ling-link" :disabled="busy" @click="locate(entry)">{{ preassembled(entry) ? gText('核对预装', 'Pre-fitted') : entry.location || entry.photo_url ? gText('在哪儿？', 'Where?') : gText('没找到', 'Missing') }}</button>
        </div>
        <button class="ling-main" :disabled="blocked || !complete" @click="emit('next-step')">
          {{ complete ? gText('已核齐，继续', 'All checked — continue') : gText('核对' + entries.length + '项后继续', `Check ${entries.length} items to continue`) }}
        </button>
        <button v-if="!trial && delivered && related" class="ling-link" @click="emit('select-target',related.item_id)">{{ gText('已安装，去核对交付', 'Installed — verify handover') }}</button>
      </template>
      <template v-else-if="diagram">
        <div class="ling-box">
          <div class="ling-flex"><h2>{{ padded(stepIndex + 1) }}　{{ step.title }}</h2><small class="ling-end">{{ step.location || target.source }}</small></div>
          <p>{{ step.instruction }}</p>
          <button v-if="image(url)" class="ling-link" :disabled="busy" @click="show(url, step.title)">{{ gText('放大对照图', 'Zoom diagram') }} <GuideIcon name="next" :size="16"/></button>
          <button v-if="related && !trial" class="ling-link" :disabled="blocked" @click="emit('select-target', related.item_id)">{{ viewTitle(related.title) }} <GuideIcon name="next" :size="16"/></button>
        </div>
        <div class="ling-list">
          <button v-for="(part,i) in target.steps" :key="part.item_id" class="ling-row" :disabled="busy || trial && i !== stepIndex" @click="select(i)">
            <GuideIcon name="zoom" :size="17"/><span><b>{{ part.title }}</b><small v-if="i === stepIndex">{{ gText('正在查看', 'Viewing') }}</small></span><GuideIcon name="next"/>
          </button>
        </div>
        <button v-if="trial" class="ling-main" :disabled="blocked" @click="emit('next-step')">{{ gText('已查看，继续', 'Viewed — continue') }}</button>
      </template>
      <template v-else-if="diagnosis && !trial">
        <div class="ling-list">
          <button class="ling-row" @click="outcome('still_failing')"><i><GuideIcon name="support"/></i><span>{{ gText('按说明试过，仍未解决', 'Tried per guide, still unresolved') }}<small>{{ gText('不再重复操作，联系店铺', 'Stop repeating — contact store') }}</small></span><GuideIcon name="next"/></button>
          <button class="ling-row" :disabled="blocked" @click="untried"><i><GuideIcon name="task"/></i><span>{{ gText('还没试过', 'Not tried yet') }}{{ related ? gText('，' + viewTitle(related.title), ' — ' + viewTitle(related.title)) : gText('，查看说明', ' — view guide') }}</span><GuideIcon name="next"/></button>
          <button class="ling-row" @click="outcome('uncertain')"><i><GuideIcon name="help"/></i><span>{{ gText('说不准，先问店铺', 'Unsure — ask store') }}</span><GuideIcon name="next"/></button>
        </div>
      </template>
      <template v-else-if="precheck">
        <button class="ling-main" :disabled="blocked" @click="emit('next-step')">{{ gText('已确认，继续', 'Confirmed — continue') }}</button>
        <button class="ling-alt" @click="support(gText('「' + target.title + '」的前提条件还不能确认。', 'Cannot confirm prerequisites for \u201C' + target.title + '\u201D.'))">{{ gText('实物不同，或还不确定', 'Different item or unsure') }}</button>
      </template>
      <template v-else>
        <div v-if="professional && !trial" class="ling-box preparation">
          <h2>{{ installation ? gText('安装前请备好', 'Prepare before install') : gText('请由专业人员处理', 'Professional service required') }}</h2>
          <p v-if="target.prerequisite">{{ target.prerequisite }}</p>
          <template v-if="installation && supplies.length">
            <label v-for="part in supplies" :key="part"><input type="checkbox" v-model="prepared" :value="part" :disabled="busy"/> {{ part }}</label>
          </template>
          <label v-else-if="installation"><input type="checkbox" v-model="ready" :disabled="busy"/> {{ gText('已核对上方准备要求', 'I have checked the preparation requirements') }}</label>
          <p v-if="installation" class="ling-tip">{{ gText('服务范围、费用与时间请向购买店铺核实。', 'Confirm coverage, fees, and scheduling with the store.') }}</p>
          <button class="ling-link" :disabled="busy" @click="support(gText('请核实「' + target.title + '」的' + (preparedAll ? '服务时间与预约方式' : '准备条件与预约方式') + '。', 'Please confirm ' + (preparedAll ? 'scheduling' : 'requirements and scheduling') + ' for \u201C' + target.title + '\u201D.'))">
            {{ gText('向店铺咨询预约', 'Ask store to schedule') }}
          </button>
          <small>{{ gText('预约由店铺确认。此处不会下单或登记完成。', 'Scheduling is confirmed by the store. No order is placed here.') }}</small>
          <label v-if="installation"><input type="checkbox" v-model="accepted" :disabled="!preparedAll||busy"/> {{ gText('专业人员已交付，我已核对现场结果', 'Installation delivered and verified on site') }}</label>
        </div>
        <p v-if="professional && step.instruction !== detail" class="ling-quote">{{ step.instruction }}</p>
        <p v-if="step.expected_result && (!last || readOnly || professional)" class="ling-tip">{{ step.expected_result }}</p>
        <div v-if="step.wrong_url" class="ling-buttons">
          <button class="ling-chip" :disabled="busy" @click="show(step.wrong_url, gText('错误示例', 'Wrong example'), step.wrong_tip)">{{ gText('看错误示例', 'Wrong example') }}</button>
          <button v-if="url" class="ling-chip" :disabled="busy" @click="show(url, gText('正确示例', 'Correct example'), step.expected_result)">{{ gText('看正确示例', 'Correct example') }}</button>
        </div>
        <div v-if="readOnly && target.source" class="ling-sub">{{ target.source }}</div>
        <button class="ling-main" :disabled="blocked || (installation && !trial && last && !(preparedAll && accepted))" @click="next">{{ nextLabel }}</button>
        <button v-if="!readOnly || trial" :class="professional || accessoryStart ? 'ling-alt' : 'ling-link'" @click="support(gText('「' + step.title + '」还不能确认，请帮我核实。', 'Need help confirming “' + step.title + '”.'))">
          {{ installation ? gText('还没交付，联系店铺', 'Not delivered — ask store') : professional ? gText('请店铺核实维护要求', 'Confirm service with store') : accessoryStart ? gText('实物不一样或有缺件', 'Item mismatch or missing') : gText('做不到，请店铺协助', 'Stuck — ask store') }}
        </button>
        <button v-if="stepIndex > 0" class="ling-link" :disabled="busy" @click="emit('prev-step')">{{ gText('上一步', 'Previous') }}</button>
      </template>
    </template>
    <dialog ref="dialog" :aria-label="gText('说明图', 'Diagram')" @cancel.prevent="close" @click.self="close">
      <div class="ling-box">
        <h2>{{ zoom?.title }}</h2>
        <img v-if="image(zoom?.url)" :src="image(zoom?.url)" :alt="zoom?.title"/>
        <button v-else class="ling-alt" @click="retry">{{ gText('图示未加载，重试', 'Image failed — retry') }}</button>
        <p v-if="zoom?.tip">{{ zoom.tip }}</p>
        <button class="ling-main" @click="close">{{ gText('回到原步骤', 'Back to step') }}</button>
      </div>
    </dialog>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import type { GuideOutcome, GuidePhase, GuideStep, GuideTarget, SharedTaskSnapshot } from './taskRunnerModel'
import GuideIcon from './GuideIcon.vue'
import { gText } from './guideI18n'
import { preassembled, viewTitle } from './taskRunnerModel'
import { usePanelPictures } from './usePanelPictures'

const props = defineProps<{
  mode: 'trial' | 'consumer' | 'preview'
  target: GuideTarget
  snapshot: Pick<SharedTaskSnapshot, 'directory'>
  previewUrl?: string
  stepIndex: number
  phase: GuidePhase
  busy?: boolean
  loadPrivateImage?: (url: string, signal: AbortSignal) => Promise<Blob>
  verify?: () => Promise<boolean>
  checkedItems?: string[]
  locating?: string
  clarified?: boolean
}>()
const emit = defineEmits<{
  'back': []
  'next-step': []
  'prev-step': []
  'choose-outcome': [choice: GuideOutcome]
  danger: []
  'open-handoff': [message?: string]
  'select-target': [id: string]
  'select-step': [index: number]
  'checked': [items: string[]]
  'locate': [item?: string]
  'clarified': [value: boolean]
}>()
const trial = props.mode === 'trial'
const step = computed(() => props.target.steps[props.stepIndex])
const last = computed(() => props.stepIndex === props.target.steps.length - 1)
const precheck = computed(() => props.phase === 'precheck')
const checklist = computed(() => props.target.kind === 'checklist')
const diagram = computed(() => props.target.kind === 'diagram')
const professional = computed(() => props.target.kind === 'professional')
const installation = computed(() => professional.value && props.target.category === 'install')
const supplies = computed(() => props.target.guidance?.preparation || [])
const prepared = ref<string[]>([])
const preparedAll = computed(() => supplies.value.length ? supplies.value.every(v => prepared.value.includes(v)) : ready.value)
const ready = ref(false)
const accepted = ref(false)
watch(preparedAll, ok => { if (!ok) accepted.value = false }, { flush: 'sync' })
const accessoryStart = computed(() => !trial && props.target.scope === 'accessory' && props.stepIndex === 0 && !precheck.value)
const readOnly = computed(() => diagram.value || props.target.kind === 'reference')
const clarified = ref(!!props.clarified)
const diagnosis = computed(() => props.target.kind === 'diagnose' && !clarified.value && !trial)
const targets = computed(() => props.snapshot.directory?.targets || [])
const related = computed(() => targets.value.find(t => t.item_id === props.target.related_id))
const delivered = computed(() => targets.value.find(t => t.item_id === related.value?.related_id && t.category === 'use'))
const checked = ref<string[]>(props.checkedItems || [])
const rows: HTMLButtonElement[] = []
const entries = computed(() => trial ? [step.value] : props.target.steps)
const complete = computed(() => entries.value.every(item => checked.value.includes(item.item_id)))
const finding = ref<GuideStep | undefined>(props.target.steps.find(s => s.item_id === props.locating))
watch(finding, value => emit('locate', value?.item_id))
watch(clarified, value => emit('clarified', value))
const zoom = ref<{ url: string; title: string; tip?: string }>()
const dialog = ref<HTMLDialogElement>()
const url = computed(() => finding.value?.photo_url || (checklist.value || precheck.value ? props.target.photo_url : step.value?.photo_url) || props.target.photo_url || step.value?.photo_url || '')
const { image: loaded, retry } = usePanelPictures(() => props.mode === 'preview' ? [] : [url.value, step.value?.wrong_url].filter((u): u is string => !!u).map(photo_url => ({ photo_url })), trial, props.loadPrivateImage)
const image = (path?: string) => props.mode === 'preview' && path && path === props.previewUrl && path.startsWith('blob:') ? path : loaded(path)
const caption = computed(() => finding.value?.title || (checklist.value ? props.target.title : step.value?.title))
const blocked = computed(() => props.busy || Boolean(url.value && !image(url.value)))
const count = computed(() => {
  if (checklist.value) return 1 + Number(!!related.value) + Number(!!delivered.value)
  if (professional.value) return 1 + props.target.steps.length + Number(!!related.value)
  return props.target.steps.length + Number(!!props.target.prerequisite) + Number(!readOnly.value)
})
const position = computed(() => props.phase === 'precheck' || checklist.value ? 1 : props.stepIndex + 1 + Number(professional.value || !!props.target.prerequisite))
const progressTitle = computed(() => precheck.value ? gText('确认条件', 'Check requirements') : checklist.value ? gText('开箱点检', 'Unboxing Check') : professional.value ? installation.value ? gText('安装交付', 'Installation Handover') : gText('专业服务', 'Professional Service') : accessoryStart.value ? gText('核对配件', 'Verify Accessory') : gText('操作说明', 'Instructions'))
const title = computed(() => precheck.value ? gText('先确认使用条件', 'Check prerequisites first') : checklist.value ? gText('先看箱里有什么', 'Check box contents') : diagnosis.value ? gText('刚才试过了吗？', 'Already tried this?') : step.value?.title)
const detail = computed(() => precheck.value ? props.target.prerequisite : checklist.value || diagnosis.value || professional.value ? props.target.summary : step.value?.instruction)
const nextLabel = computed(() => {
  if (accessoryStart.value && !last.value) return gText('配件一致，下一步', 'Matches — Next')
  if (!last.value) return gText('已核对，下一步', 'Next Step')
  if (trial) return gText('已查看，核对结果', 'Check Result')
  if (professional.value && !installation.value) return related.value ? viewTitle(related.value.title) : gText('返回指南', 'Back to Guide')
  if (professional.value) return related.value ? gText('已确认交付，查看' + related.value.title, 'Confirmed — View ' + related.value.title) : gText('已确认交付，返回指南', 'Confirmed — Back to Guide')
  if (readOnly.value) return related.value ? viewTitle(related.value.title) : gText('返回目录', 'Back to Menu')
  return gText('我试过了，核对结果', 'Done — Check Result')
})
const hotspots = computed(() => props.target.steps.map((point, index) => ({ point, index })).filter(({ point }) =>
  Number.isFinite(point.x) && Number.isFinite(point.y) && (!point.photo_url || point.photo_url === url.value)
))
const padded = (n: number) => String(n).padStart(2, '0')
function pointStyle(p: GuideStep, anchor = false) {
  // 与商家编辑器一致，用实际图片上的百分数定位。只移动标签，锚点始终贴着原部件。
  const x = Math.max(0, Math.min(100, p.x!))
  const y = Math.max(0, Math.min(100, p.y!))
  if (anchor) return { left: x + '%', top: y + '%' }
  const offset = y < 28 ? '+ 26px' : '- 26px'
  return { left: 'clamp(48px,' + x + '%,100% - 48px)', top: 'clamp(18px,' + y + '% ' + offset + ',100% - 18px)' }
}
function toggle(id: string) {
  checked.value = checked.value.includes(id) ? checked.value.filter(x => x !== id) : [...checked.value, id]
  emit('checked', checked.value)
}
function select(index: number) {
  if (index !== props.stepIndex && !trial) emit('select-step', index)
}
function outcome(choice: GuideOutcome) { emit('choose-outcome', choice) }
function support(note: string) { emit('open-handoff', note) }
function next() {
  if (installation.value && !trial && last.value && !(preparedAll.value && accepted.value)) return
  if (!trial && last.value && (professional.value || readOnly.value)) {
    if (related.value) emit('select-target', related.value.item_id)
    else emit('back')
  } else emit('next-step')
}
async function untried() {
  if (related.value) emit('select-target', related.value.item_id)
  else if (!props.verify || await props.verify()) clarified.value = true
}
async function locate(item: GuideStep) {
  if (!props.verify || await props.verify()) finding.value = item
}
async function found() {
  if (!finding.value || props.verify && !(await props.verify())) return
  const index = entries.value.findIndex(s => s.item_id === finding.value?.item_id)
  if (!checked.value.includes(finding.value.item_id)) toggle(finding.value.item_id)
  finding.value = undefined
  await nextTick()
  rows[index]?.focus()
}
async function show(path: string, name: string, tip?: string) {
  if (!path || props.verify && !(await props.verify())) return
  zoom.value = { url: path, title: name, tip }
  dialog.value?.showModal()
}
async function close() {
  dialog.value?.close()
  zoom.value = undefined
  await props.verify?.()
}
function innerBack() {
  if (zoom.value) { void close(); return true }
  if (finding.value) { finding.value = undefined; return true }
  if (clarified.value) { clarified.value = false; return true }
  return false
}
watch(() => props.target.item_id, () => {
  checked.value = props.checkedItems || []
  finding.value = undefined
  clarified.value = false
})
defineExpose({ innerBack, finding })
</script>
<style scoped src="./ling.css"></style>
<style scoped>
.preparation { display:grid; gap:6px; }
.arrange { gap:9px; }
.arrange .preparation { padding-block:10px; gap:3px; }
.arrange .preparation .ling-tip { margin-top:4px; }
.preparation label { display:flex; align-items:center; gap:10px; min-height:44px; font-size:14px; }
.preparation input { width:18px; height:18px; flex:none; accent-color:#2563eb; }
.progress { display:flex; align-items:center; gap:8px; color:var(--sub); font-size:12px; }
.progress i { flex:1; border-radius:3px; height:3px; background:var(--border); }
.progress i.blue { background:var(--blue); }
.check-line { display:flex; align-items:center; }
.check-line .ling-row { flex:1; padding:15px 12px; font-size:14px; font-weight:550; }
.check-line .ling-link { padding:0 12px; }
.check-line i { border-radius:50%; background:white; width:24px; height:24px; border:1px solid var(--border); }
.check-line [aria-pressed=true] i { background:var(--blue); color:white; }
.ling-figure { position:relative; }
.result-picture img { height:clamp(78px,15dvh,160px); }
.results .ling-row { padding-block:8px; }
@media (max-height:555px) {
  .outcomes { gap:8px; }
  .results .ling-row { padding-block:4px; }
  .results .ling-row small { line-height:1.3; margin-top:1px; }
}
.open-art { display:block; width:100%; }
.diagram-art { position:relative; margin:auto; width:fit-content; max-width:100%; }
.diagram-art .open-art { width:auto; max-width:100%; margin:auto; padding:0; border:0; }
.ling-figure .diagram-art img { display:block; width:auto; height:auto; max-width:100%; max-height:min(42dvh,320px); }
.anchor { position:absolute; transform:translate(-50%,-50%); width:12px; height:12px; background:var(--blue); border:2px solid white; box-shadow:0 0 0 1px var(--blue); border-radius:50%; pointer-events:none; }
.spot { position:absolute; transform:translate(-50%,-50%); background:white; border:1px solid var(--border); border-radius:26px; padding:6px 9px; font-size:12px; max-width:95px; overflow:hidden; white-space:nowrap; text-overflow:ellipsis; box-shadow:0 2px 8px #1118270e; }
.ling-box .ling-link { justify-self:start; min-height:34px; }
.spot[aria-pressed=true] { background:var(--ink); color:white; font-weight:600; }
dialog { margin:auto; padding:0; border:0; background:transparent; width:min(100%,700px); max-height:100dvh; overflow:auto; }
dialog::backdrop { background:#1118279c; }
dialog img { width:100%; }
</style>
