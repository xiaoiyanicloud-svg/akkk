<template>
  <section class="ling-flow target-view" :aria-busy="busy">
    <template v-if="phase === 'done'">
      <h1>{{ readOnly ? '已查看' : target.scope === 'accessory' ? '配件已核对' : '已确认结果' }}</h1>
      <p>{{ target.title }}</p>
      <p v-if="target.scope === 'accessory'" class="ling-tip">已核对的是当前配件，整机安装进度保持不变。</p>
      <button class="ling-main" @click="emit('back')">返回指南</button>
    </template>
    <template v-else-if="phase === 'result'">
      <div class="progress"><i v-for="n in count" :key="n" class="blue"/>{{ count }} / {{ count }}　核对结果</div>
      <h1>{{ readOnly ? '已查看这项说明吗？' : '实际结果符合说明吗？' }}</h1>
      <p v-if="step?.expected_result" class="ling-quote">{{ step.expected_result }}</p>
      <div class="ling-list">
        <button class="ling-row" :disabled="busy" @click="outcome('match')"><i><GuideIcon name="check"/></i><span>{{ readOnly ? '已看完' : '符合预期' }}</span><GuideIcon name="next"/></button>
        <button class="ling-row" :disabled="busy" @click="outcome('still_failing')"><i><GuideIcon name="support"/></i><span>{{ target.failure || '试过了，仍未解决' }}<small>不用重试，请店铺接手</small></span><GuideIcon name="next"/></button>
        <button class="ling-row" :disabled="busy" @click="outcome('uncertain')"><i><GuideIcon name="help"/></i><span>无法确定，找客服核实</span><GuideIcon name="next"/></button>
        <button class="ling-row" :disabled="busy" @click="outcome('not_done')"><i><GuideIcon name="back"/></i><span>还没试，回去看看</span><GuideIcon name="next"/></button>
      </div>
    </template>
    <template v-else-if="!step">
      <h1>当前内容已变更</h1><button class="ling-alt" @click="emit('back')">返回指南重新核实</button>
    </template>
    <template v-else>
      <div v-if="!readOnly && !finding && !diagnosis" class="progress">
        <i v-for="n in count" :key="n" :class="{ blue:n <= position }"/>{{ padded(position) }} / {{ padded(count) }}　{{ progressTitle }}
      </div>
      <div v-if="!diagram && !finding" class="ling-heading">
        <h1>{{ title }}</h1>
        <p v-if="detail">{{ detail }}</p>
      </div>
      <div v-if="url" class="ling-figure">
        <button v-if="image(url)" class="open-art" aria-label="放大对照图" @click="show(url, step.title)"><img :src="image(url)" :alt="caption"/></button>
        <button v-else class="ling-alt" @click="retry">{{ image(url) === '' ? '图示未加载，点这里重试' : '正在核实图示…' }}</button>
        <template v-if="diagram && image(url)">
          <button v-for="{point, index} in hotspots" :key="point.item_id" class="spot"
            :style="pointStyle(point)" :aria-pressed="index === stepIndex" :disabled="busy" @click="select(index)">
            {{ padded(index + 1) }} {{ point.title }}
          </button>
        </template>
      </div>
      <template v-if="finding">
        <div class="ling-heading"><h1>{{ finding.location || finding.title }}</h1><p>{{ finding.instruction }}</p></div>
        <button class="ling-main" :disabled="blocked" @click="found">找到了，回到清单</button>
        <button class="ling-alt" @click="support('未找到「' + finding.title + '」，请帮我核实。')">仍未找到，请店铺核实</button>
      </template>
      <template v-else-if="checklist">
        <div v-for="(entry,index) in entries" :key="entry.item_id" class="ling-list check-line">
          <button :ref="el => rows[index] = el as HTMLButtonElement" class="ling-row" :aria-pressed="checked.includes(entry.item_id)" :disabled="blocked" @click="toggle(entry.item_id)">
            <i><GuideIcon v-if="checked.includes(entry.item_id)" name="check" :size="16"/></i>
            <span><b>{{ entry.title }}</b><small>{{ entry.instruction }}</small></span>
          </button>
          <button class="ling-link" :disabled="busy" @click="locate(entry)">{{ entry.location || entry.photo_url ? '在哪儿？' : '没找到' }}</button>
        </div>
        <button class="ling-main" :disabled="blocked || !complete" @click="emit('next-step')">
          {{ complete ? '已核齐，继续' : '核对' + entries.length + '项后继续' }}
        </button>
        <button v-if="!trial && delivered" class="ling-link" @click="emit('select-target',delivered.item_id)">已由专业人员交付，直接查看使用教程</button>
      </template>
      <template v-else-if="diagram">
        <div class="ling-box">
          <div class="ling-flex"><h2>{{ padded(stepIndex + 1) }}　{{ step.title }}</h2><small class="ling-end">{{ step.location || target.source }}</small></div>
          <p>{{ step.instruction }}</p>
          <button v-if="image(url)" class="ling-link" @click="show(url, step.title)">放大对照图 <GuideIcon name="next" :size="16"/></button>
          <button v-if="related && !trial" class="ling-link" :disabled="blocked" @click="emit('select-target', related.item_id)">查看{{ related.title }} <GuideIcon name="next" :size="16"/></button>
        </div>
        <div class="ling-list">
          <button v-for="(part,i) in target.steps" :key="part.item_id" class="ling-row" :disabled="busy || trial && i !== stepIndex" @click="select(i)">
            <GuideIcon name="zoom" :size="17"/><span><b>{{ part.title }}</b><small v-if="i === stepIndex">正在查看</small></span><GuideIcon name="next"/>
          </button>
        </div>
        <button v-if="trial" class="ling-main" :disabled="blocked" @click="emit('next-step')">已查看，继续</button>
      </template>
      <template v-else-if="diagnosis && !trial">
        <div class="ling-list">
          <button class="ling-row" @click="outcome('still_failing')"><i><GuideIcon name="support"/></i><span>{{ target.failure || '按说明试过，仍未解决' }}</span><GuideIcon name="next"/></button>
          <button class="ling-row" :disabled="blocked" @click="untried"><i><GuideIcon name="task"/></i><span>还没试过{{ related ? '，查看' + related.title : '，查看说明' }}</span><GuideIcon name="next"/></button>
          <button class="ling-row" @click="outcome('uncertain')"><i><GuideIcon name="help"/></i><span>说不准，先问店铺</span><GuideIcon name="next"/></button>
        </div>
      </template>
      <template v-else-if="precheck">
        <button class="ling-main" :disabled="blocked" @click="emit('next-step')">已确认，继续</button>
        <button class="ling-alt" @click="support('「' + target.title + '」的前提条件还不能确认。')">实物不同，或还不确定</button>
      </template>
      <template v-else>
        <p v-if="professional" class="ling-quote">{{ step.instruction }}</p>
        <p v-if="step.expected_result && (!last || readOnly || professional)" class="ling-tip">{{ step.expected_result }}</p>
        <div v-if="step.wrong_url" class="ling-buttons">
          <button class="ling-chip" @click="show(step.wrong_url, '错误示例', step.wrong_tip)">看错误示例</button>
          <button v-if="url" class="ling-chip" @click="show(url, '正确示例', step.expected_result)">看正确示例</button>
        </div>
        <div v-if="readOnly && target.source" class="ling-sub">{{ target.source }}</div>
        <button class="ling-main" :disabled="blocked" @click="next">{{ nextLabel }}</button>
        <button v-if="!readOnly || trial" :class="professional ? 'ling-alt' : 'ling-link'" @click="support('「' + step.title + '」还不能确认，请帮我核实。')">
          {{ professional ? '还没交付，联系店铺' : '做不到，请店铺协助' }}
        </button>
        <button v-if="stepIndex > 0" class="ling-link" :disabled="busy" @click="emit('prev-step')">上一步</button>
      </template>
    </template>
    <dialog ref="dialog" aria-label="说明图" @cancel.prevent="close" @click.self="close">
      <div class="ling-box">
        <h2>{{ zoom?.title }}</h2>
        <img v-if="image(zoom?.url)" :src="image(zoom?.url)" :alt="zoom?.title"/>
        <button v-else class="ling-alt" @click="retry">图示未加载，重试</button>
        <p v-if="zoom?.tip">{{ zoom.tip }}</p>
        <button class="ling-main" @click="close">回到原步骤</button>
      </div>
    </dialog>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import type { GuideOutcome, GuidePhase, GuideStep, GuideTarget, SharedTaskSnapshot } from './taskRunnerModel'
import GuideIcon from './GuideIcon.vue'
import { usePanelPictures } from './usePanelPictures'

const props = defineProps<{
  mode: 'trial' | 'consumer'
  target: GuideTarget
  snapshot: SharedTaskSnapshot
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
const { image, retry } = usePanelPictures(() => [url.value, step.value?.wrong_url].filter((u): u is string => !!u).map(photo_url => ({ photo_url })), trial, props.loadPrivateImage)
const caption = computed(() => finding.value?.title || (checklist.value ? props.target.title : step.value?.title))
const blocked = computed(() => props.busy || Boolean(url.value && !image(url.value)))
const count = computed(() => checklist.value ? 3 : props.target.steps.length + (props.target.prerequisite && !professional.value ? 1 : 0) + (professional.value || !readOnly.value ? 1 : 0))
const position = computed(() => props.phase === 'precheck' || checklist.value ? 1 : props.stepIndex + 1 + Number(professional.value || !!props.target.prerequisite))
const progressTitle = computed(() => precheck.value ? '确认条件' : checklist.value ? '开箱点检' : professional.value ? '安装交付' : '操作说明')
const title = computed(() => precheck.value ? '先确认使用条件' : checklist.value ? '先看箱里有什么' : diagnosis.value ? '刚才试过了吗？' : step.value?.title)
const detail = computed(() => precheck.value ? props.target.prerequisite : checklist.value || diagnosis.value || professional.value ? props.target.summary : step.value?.instruction)
const nextLabel = computed(() => {
  if (!last.value) return '已核对，下一步'
  if (trial) return '已查看，核对结果'
  if (professional.value) return related.value ? '已确认交付，查看' + related.value.title : '已确认交付，返回指南'
  if (readOnly.value) return related.value ? '查看' + related.value.title : '返回目录'
  return '我试过了，核对结果'
})
const hotspots = computed(() => props.target.steps.map((point, index) => ({ point, index })).filter(({ point }) =>
  Number.isFinite(point.x) && Number.isFinite(point.y) && (!point.photo_url || point.photo_url === url.value)
))
const padded = (n: number) => String(n).padStart(2, '0')
function pointStyle(p: GuideStep) {
  const pct = (n: number) => Math.max(0, Math.min(100, n <= 1 ? n * 100 : n))
  return { left: 'clamp(48px,' + pct(p.x!) + '%,100% - 48px)', top: 'clamp(18px,' + pct(p.y!) + '%,100% - 18px)' }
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
.progress { display:flex; align-items:center; gap:8px; color:var(--sub); font-size:12px; }
.progress i { flex:1; border-radius:3px; height:3px; background:var(--border); }
.progress i.blue { background:var(--blue); }
.check-line { display:flex; align-items:center; }
.check-line .ling-row { flex:1; padding:15px 12px; font-size:14px; font-weight:550; }
.check-line .ling-link { padding:0 12px; }
.check-line i { border-radius:50%; background:white; width:24px; height:24px; border:1px solid var(--border); }
.check-line [aria-pressed=true] i { background:var(--blue); color:white; }
.ling-figure { position:relative; }
.open-art { display:block; width:100%; }
.spot { position:absolute; transform:translate(-50%,-50%); background:white; border:1px solid var(--border); border-radius:26px; padding:6px 9px; font-size:12px; max-width:95px; overflow:hidden; white-space:nowrap; text-overflow:ellipsis; box-shadow:0 2px 8px #1118270e; }
.ling-box .ling-link { justify-self:start; min-height:34px; }
.spot[aria-pressed=true] { background:var(--ink); color:white; font-weight:600; }
dialog { margin:auto; padding:0; border:0; background:transparent; width:min(100%,700px); max-height:100dvh; overflow:auto; }
dialog::backdrop { background:#1118279c; }
dialog img { width:100%; }
</style>
