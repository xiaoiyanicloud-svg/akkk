<template>
  <section class="ling-flow">
    <template v-if="stage === 'ask'">
      <div class="ling-head"><GuideMark/>{{ gText('小灵', 'Ling') }}</div>
      <div v-if="context" class="ling-box">
        <small>{{ gText('你正在看 · ', 'Viewing · ') }}{{ context }}</small>
        <h1>{{ gText('这一步想问什么？', 'What would you like to ask?') }}</h1>
        <button v-if="suggestion" class="suggest" @click="submit(suggestion)">{{ suggestion }}　→</button>
        <button class="ling-link left" @click="emit('close')">{{ gText('返回当前步骤', 'Back to step') }}</button>
      </div>
      <div v-else class="ling-heading">
        <h1>{{ gText(`${snapshot.model_code}，哪里需要帮忙？`, `How can I help with ${snapshot.model_code}?`) }}</h1>
      </div>
      <GuideInput :initial="input" :photo="hasPanels" :busy="waiting" @ask="submit($event)" @photo="photoStart"/>
      <div v-if="!context && examples.length" class="ling-list">
        <button v-for="text in examples" :key="text" class="ling-row question" @click="submit(text)">
          <GuideIcon name="chat" :size="17"/><span>{{ text }}</span><GuideIcon name="next"/>
        </button>
      </div>
    </template>
    <template v-else-if="stage === 'photo'">
      <div class="ling-heading"><h1>{{ gText('看图认款', 'Identify by Photo') }}</h1><p>{{ gText('正对面板拍清完整标记，尽量与对照图保持相同比例。也可随时改为手动认款。', 'Take a clear front photo of the panel. You can also choose manually anytime.') }}</p></div>
      <div v-if="device" class="ling-figure"><img :src="device" :alt="gText('产品实物图', 'Product photo')"/></div>
      <div class="ling-box">
        <p>{{ gText('只在本页与已发布的面板图比对。图片不会上传或保存，结果只作候选。', 'Compared locally with published panel images. Nothing is uploaded or saved.') }}</p>
        <label class="consent"><input v-model="consent" type="checkbox"/>{{ gText('同意在本机比对本次选择的图片', 'I agree to compare this photo locally') }}</label>
        <input hidden ref="picker" type="file" accept="image/png,image/jpeg,image/webp" @change="compare"/>
        <button class="ling-main" :disabled="!consent || waiting" @click="picker?.click()">{{ gText('选择面板照片', 'Choose Photo') }}</button>
        <small>{{ gText('支持 JPG、PNG、WebP，最多 8 MB。', 'JPG, PNG, WebP up to 8 MB.') }}</small>
      </div>
      <button class="ling-alt" @click="resetSelection">{{ gText('手动选择面板', 'Select manually') }}</button>
    </template>
    <template v-else-if="stage === 'source' && reply?.citation">
      <div class="ling-heading"><h1>{{ panel ? gText('厂家发布的适配信息', 'Official Compatibility') : gText('厂家发布的指南', 'Official Guide') }}</h1><p>{{ version }}</p></div>
      <div class="ling-box">
        <div class="ling-head">{{ panel ? gText('适用款式', 'Compatible Variant') : gText('已发布的说明', 'Published Reference') }}<small>{{ gText('正式指南', 'Official') }}</small></div>
        <div v-if="picture" class="ling-figure"><img :src="picture" :alt="gText('正式图示', 'Official diagram')"/></div>
        <p class="ling-quote">{{ reply.citation.text }}</p>
        <small v-if="panel">{{ gText('本项仅确认适配关系，不能据此推断安装、费用或服务承诺。', 'Confirms compatibility only — not installation, pricing, or service promises.') }}</small>
      </div>
      <button class="ling-main" @click="returnAnswer">{{ gText('回到核对结果', 'Back to result') }}</button>
    </template>
    <template v-else>
      <div v-if="previousTurns.length" class="history-strip" :aria-label="gText('本轮已问内容', 'Conversation history')">
        <div v-for="(turn, i) in previousTurns" :key="i" class="history-item" :class="turn.role">
          <small>{{ turn.role === 'user' ? gText('我', 'Me') : gText('小灵', 'Ling') }}</small>
          <span>{{ turn.text }}</span>
        </div>
      </div>
      <div v-if="question" class="turn"><p>{{ question }}</p><button v-if="!waiting" class="ling-link" @click="modify">{{ gText('修改描述', 'Edit') }}</button></div>
      <div v-if="waiting" role="status" class="ling-box">{{ gText('正在核对当前指南…', 'Checking official guide…') }}</div>
      <template v-else>
        <div class="ling-box">
          <div class="ling-head"><GuideMark/>{{ gText('小灵', 'Ling') }}<small>{{ version }}</small></div>
          <template v-if="stage === 'blur'">
            <h1>{{ gText('看不清图案，暂不判断', 'Photo unclear — unable to match') }}</h1>
            <p class="ling-quote">{{ gText('换个角度避开反光，或直接对照实物。', 'Try another angle without glare, or match manually.') }}</p>
            <button class="ling-alt" @click="photoStart">{{ gText('重新选图', 'Retake / Choose again') }}</button>
          </template>
          <template v-else-if="stage === 'candidate' || reply?.result === 'confirm'">
            <h1>{{ stage === 'candidate' ? gText('看起来像' + (panel?.label || '这个款式') + '，请你核实', 'Looks like “' + (panel?.label || 'this variant') + '” — please verify') : gText('我理解的是这台和这个包装，对吗？', 'Is this your device and box?') }}</h1>
            <div class="facts"><span v-for="text in tags" :key="text">{{ text }}</span></div>
            <div v-if="picture" class="ling-figure">
              <img :src="picture" :alt="panel?.label"/><small>{{ stage === 'candidate' ? gText('图像只提供候选，先对照实物', 'Photo suggests a candidate — check physical unit') : panel?.label }}</small>
            </div>
            <button v-else class="ling-alt" @click="retry">{{ gText('图片未加载，重试', 'Image failed — retry') }}</button>
            <button class="ling-main" :disabled="!picture || !panel" @click="confirm">{{ stage === 'candidate' ? gText('我确认是' + panel?.label, 'Confirm: ' + panel?.label) : gText('对，按这个核对', 'Yes, check this') }}</button>
          </template>
          <template v-else-if="reply?.result === 'clarify'">
            <h1>{{ reply.missing === 'variant' ? gText('还差一个面板特征', 'One more panel detail needed') : reply.answer }}</h1>
            <div v-if="tags.length" class="facts"><span v-for="text in tags" :key="text">{{ text }}</span></div>
            <template v-if="reply.missing === 'variant'">
              <div class="ling-list">
                <button v-for="item in options" :key="item.variant" class="ling-row question" :disabled="!photo(item)" @click="submit(item.label,{...facts, variant:item.variant})">
                  <img v-if="photo(item)" :src="photo(item)" alt=""/><span>{{ item.label }}</span><GuideIcon name="next"/>
                </button>
              </div>
              <p class="ling-sub">{{ gText('也可以补上一句，我会保留刚才的外盒标记。', 'Or add a short description — your box marking is kept.') }}</p>
              <GuideInput :label="gText('补充面板特征', 'Panel details')" :placeholder="gText('描述面板上的图案', 'Describe the panel marking')" @ask="submit($event,facts)"/>
            </template>
            <template v-else>
              <button class="ling-alt" @click="submit(gText('已查过，仍未解决', 'Already checked, still not working'),{attempted:true})">{{ gText('查过了，还是一样', 'Already checked, still failing') }}</button>
              <button class="ling-alt" @click="submit(gText('还没检查过', 'Not checked yet'),{attempted:false})">{{ gText('还没检查过', 'Not checked yet') }}</button>
            </template>
          </template>
          <template v-else-if="reply?.expected_marking && panel">
            <h1>{{ mismatch ? (facts.sealed === false ? gText('两个标记不同', 'Markings differ') : gText('先别拆封，两个标记不同', 'Do not unseal — markings differ')) : (facts.marking ? gText('两个标记一致', 'Markings match') : gText('查到适配标记', 'Compatible marking found')) }}</h1>
            <div class="compare">
              <div><img :src="picture" :alt="panel.label"/><small>{{ panel.label }} · {{ gText('厂家标记', 'Official') }}</small><strong>{{ reply.expected_marking }}</strong></div>
              <div v-if="facts.marking"><PackageMark :marking="facts.marking"/><small>{{ gText('你提供的外盒标记', 'Your box') }}</small><strong>{{ facts.marking }}</strong></div>
            </div>
            <p class="ling-quote">{{ reply.answer }}</p>
          </template>
          <template v-else-if="reply?.result === 'answer'">
            <h1>{{ responseTarget?.title || gText('正式指南', 'Official Guide') }}</h1>
            <p class="ling-quote">{{ reply.answer }}</p>
            <div v-if="picture" class="ling-figure"><img :src="picture" :alt="responseTarget?.title"/></div>
          </template>
          <template v-else>
            <h1>{{ stage === 'offline' ? gText('等待重新核实', 'Re-verification needed') : stage === 'manual' ? gText('小灵暂时不可用', 'Ling unavailable') : reply?.reason === 'tried' ? gText('请店铺接手', 'Contact store support') : gText('这款目前没有可靠答案', 'No verified answer found') }}</h1>
            <p>{{ issue || reply?.answer || gText('请手动查阅已发布的指南，或联系店铺核实。', 'Browse the published guide or contact the store.') }}</p>
            <template v-if="confirmedFacts?.variant && panel && (stage === 'manual' || stage === 'offline')">
              <div class="facts"><span v-for="text in tags" :key="text">{{ text }}</span></div>
              <button class="ling-main" @click="emit('manual',panel.variant)">{{ gText('按已选款式核对包装', 'Verify box for selected variant') }}</button>
            </template>
            <button v-if="stage === 'offline'" class="ling-alt" @click="modify">{{ gText('重新核实问题', 'Try again') }}</button>
          </template>
          <div v-if="actionButtons.length && !issue && !waiting" class="ling-buttons action-pills">
            <button v-for="(act, i) in actionButtons" :key="i" type="button" class="ling-chip action-pill" @click="runAction(act)">
              {{ act.label }} <GuideIcon name="next" :size="14"/>
            </button>
          </div>
          <button v-if="reply?.citation && !issue" class="ling-link left" @click="source"><GuideIcon name="guide" :size="16"/>{{ gText('查看依据 · ', 'Source · ') }}{{ reply.citation.title }} {{ gText('第 ' + snapshot.release_no + ' 版', 'v' + snapshot.release_no) }}</button>
        </div>
        <GuideInput v-if="stage === 'answer' && !waiting && !mismatch && reply?.result !== 'confirm'"
          :label="gText('继续问小灵', 'Follow up with Ling')" :placeholder="gText('继续问安装、参数、保养、补件或客服…', 'Ask about setup, specs, care, parts, or support…')" :photo="hasPanels" :busy="waiting"
          @ask="submitFollowUp($event)" @photo="photoStart"/>
        <button v-if="context && !mismatch && !denied" class="ling-main" @click="emit('close')">{{ gText('回到「' + context + '」', 'Back to ' + context) }}</button>
        <button v-if="!context && reply?.result === 'answer' && !reply.expected_marking" class="ling-main" @click="emit('close')">{{ gText('返回刚才的页面', 'Back') }}</button>
        <button v-if="nextTarget && reply?.result === 'answer'" class="ling-alt" @click="emit('target',nextTarget.item_id)">{{ viewTitle(nextTarget.title) }}</button>
        <button v-if="mismatch || reply?.result === 'handoff'" class="ling-main" @click="handoff">{{ gText('整理给客服', 'Prepare for Support') }}</button>
        <button v-if="panel || stage === 'blur' || denied && hasPanels" class="ling-link" @click="resetSelection">
          {{ reply?.expected_marking ? gText('改选面板，清除旧结论', 'Change panel & clear result') : stage === 'candidate' || stage === 'blur' ? gText('手动认款', 'Select manually') : gText('面板选错了，重新认款', 'Wrong panel — reselect') }}
        </button>
        <button v-if="!mismatch && reply?.result !== 'handoff'" class="ling-link" @click="handoff">{{ gText('不确定，请店铺帮我看', 'Unsure — ask the store') }}</button>
      </template>
    </template>
    <div v-if="stage === 'manual' || stage === 'offline'" class="ling-buttons">
      <button class="ling-chip" @click="emit('home')">{{ gText('手动查指南', 'Browse guide') }}</button>
      <button class="ling-chip" @click="handoff">{{ gText('联系店铺', 'Contact store') }}</button>
    </div>
    <small v-if="reply && stage !== 'ask' && stage !== 'source'">{{ reply.source === 'live_llm' ? gText('模型辅助理解，依据正式指南核实。', 'AI-assisted, verified against the official guide.') : gText('本次由本地规则核对正式指南。', 'Checked locally against the official guide.') }}</small>
  </section>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import GuideInput from './GuideInput.vue'
import { viewTitle } from './taskRunnerModel'
import { gText, isGuideEn } from './guideI18n'
import GuideMark from './GuideMark.vue'
import GuideIcon from './GuideIcon.vue'
import PackageMark from './PackageMark.vue'
import { compareGuidePhoto } from './compareGuidePhoto'
import { isGuideHazard, unsafeHandoffText } from './guideSafety'
import { usePanelPictures } from './usePanelPictures'
import type { GuideAction, GuideCategory, GuideFacts, GuidePanel, GuideQuestion, GuideReference, GuideReply, GuideStep, GuideTarget, GuideTurn, SharedTaskSnapshot } from './taskRunnerModel'

const props = defineProps<{
  snapshot: SharedTaskSnapshot
  seed?: string
  startPhoto?: boolean
  context?: string
  target?: GuideTarget
  step?: GuideStep
  examples: string[]
  suggestion?: string
  request: (query: GuideQuestion) => Promise<GuideReply>
  verify: () => Promise<boolean>
}>()
const emit = defineEmits<{
  title: [title: string]
  danger: []
  target: [id: string]
  'open-category': [category: GuideCategory]
  'open-parts': []
  'open-service': []
  'open-diagram': []
  close: []
  home: []
  manual: [variant?: string]
  handoff: [note: string, wrong: boolean, failedId?: string, mismatch?: boolean, reference?: GuideReference | null]
  changed: []
}>()
type Stage = 'ask' | 'photo' | 'answer' | 'candidate' | 'blur' | 'source' | 'manual' | 'offline'
const stage = ref<Stage>('ask')
const consent = ref(false)
const picker = ref<HTMLInputElement>()
const input = ref('')
const question = ref('')
const history = ref<GuideTurn[]>([])
const previousTurns = computed(() => history.value.slice(-4))
const waiting = ref(false)
const issue = ref('')
const reply = ref<GuideReply>()
const actionButtons = computed<GuideAction[]>(() => reply.value?.actions || [])
const variant = ref('')
const confirmedFacts = ref<GuideFacts>()
const facts = computed(() => reply.value?.facts || confirmedFacts.value || {})
const panels = computed(() => props.snapshot.lookup?.panels || [])
const hasPanels = computed(() => panels.value.length > 0 && props.snapshot.lookup?.state !== 'unavailable')
const version = computed(() => [props.snapshot.directory?.brand, props.snapshot.model_code].filter(Boolean).join(' ') + (isGuideEn.value ? ' · v' : ' · 第 ') + props.snapshot.release_no + (isGuideEn.value ? '' : ' 版'))
const options = computed(() => panels.value.filter(p => reply.value?.options?.includes(p.variant)))
const panel = computed(() => panels.value.find(p => p.variant === (variant.value || facts.value.variant)))
const responseTarget = computed(() => props.snapshot.directory?.targets.find(t => t.item_id === reply.value?.task_ref))
const nextTarget = computed(() => {
  const t = responseTarget.value
  const candidate = reply.value?.reason === 'try_once' && t?.related_id
    ? props.snapshot.directory?.targets.find(n => n.item_id === t.related_id) : t
  if (!candidate || candidate.item_id === props.target?.item_id
    || actionButtons.value.some(a => a.type === 'open_target' && a.target_id === candidate.item_id)) return
  return candidate
})
const deviceUrl = computed(() => props.snapshot.directory?.device_url || props.snapshot.lookup?.device_url)
const stepUrl = computed(() => responseTarget.value?.item_id === props.target?.item_id ? props.step?.photo_url || props.target?.photo_url : responseTarget.value?.photo_url)
const { photo, image, retry } = usePanelPictures(() => [...panels.value, ...[deviceUrl.value, stepUrl.value].filter((url): url is string => !!url).map(photo_url => ({ photo_url }))], false)
const device = computed(() => image(deviceUrl.value))
const picture = computed(() => panel.value ? photo(panel.value) : image(stepUrl.value))
const mismatch = computed(() => reply.value?.result === 'mismatch')
const denied = computed(() => ['model', 'denied', 'conflict', 'unknown_variant', 'scope'].includes(reply.value?.reason || ''))
const tags = computed(() => [
  panel.value?.label,
  facts.value.marking && (isGuideEn.value ? 'Box ' + facts.value.marking : '外盒 ' + facts.value.marking),
  facts.value.sealed === false ? gText('已拆封', 'Opened') : facts.value.sealed ? gText('尚未拆封', 'Unopened') : '',
].filter(Boolean))
let seq = 0
onBeforeUnmount(() => { seq++ })
watch([stage, reply, isGuideEn], () => {
  const title = stage.value === 'ask' ? (props.context ? gText('问小灵', 'Ask Ling') : '')
    : stage.value === 'photo' ? gText('看图认款', 'Photo ID')
      : stage.value === 'source' ? gText('官方依据', 'Official Source')
        : stage.value === 'candidate' || stage.value === 'blur' ? gText('确认面板', 'Confirm Panel')
          : reply.value?.expected_marking ? gText('核对结果', 'Check Result')
            : reply.value?.result === 'answer' ? gText('小灵答疑', 'Ling Answer')
              : gText('核对你的描述', 'Check Details')
  emit('title', title)
  window.scrollTo({ top: 0 })
}, { immediate: true })
onMounted(() => {
  if (props.startPhoto) photoStart()
  else if (props.seed) void submit(props.seed)
})
function reset() {
  seq++
  variant.value = ''
  issue.value = ''
  reply.value = undefined
  confirmedFacts.value = undefined
  waiting.value = false
  emit('changed')
}
function submitFollowUp(text: string) {
  if (!text.trim()) return
  if (question.value && reply.value?.answer) {
    history.value = [
      ...history.value,
      { role: 'user' as const, text: question.value.slice(0, 240) },
      { role: 'assistant' as const, text: reply.value.answer.slice(0, 240) },
    ].slice(-6)
  }
  void submit(text)
}
function runAction(act: GuideAction) {
  if (act.type === 'open_target' && act.target_id) emit('target', act.target_id)
  else if (act.type === 'open_category' && act.category) emit('open-category', act.category)
  else if (act.type === 'open_parts') emit('open-parts')
  else if (act.type === 'open_service') emit('open-service')
  else if (act.type === 'open_diagram') emit('open-diagram')
  else if (act.type === 'open_handoff') handoff()
}
function modify() {
  input.value = question.value
  reset()
  question.value = ''
  stage.value = 'ask'
}
function photoStart() {
  reset()
  consent.value = false
  question.value = ''
  stage.value = 'photo'
}
async function compare() {
  const file = picker.value?.files?.[0]
  if (!file || !consent.value) return
  const id = ++seq
  waiting.value = true
  try {
    const candidates = panels.value.filter(p => photo(p)).map(p => ({ variant: p.variant, src: photo(p) }))
    const result = candidates.length === panels.value.length && await compareGuidePhoto(file, candidates)
    if (id !== seq || !consent.value) return
    variant.value = result || ''
    stage.value = result ? 'candidate' : 'blur'
  } catch {
    if (id === seq) stage.value = 'blur'
  } finally {
    if (id === seq) waiting.value = false
  }
}
async function submit(text: string, observations?: GuideFacts, confirmed = false) {
  if (isGuideHazard(text)) {
    reset()
    emit('danger')
    return
  }
  if (waiting.value || !text.trim()) return
  const previous = reply.value
  const follow = !!observations && !confirmed
  const query: GuideQuestion = {
    question: text, confirmed, facts: observations || {},
    task_ref: follow && previous?.missing === 'attempted' ? previous.task_ref : props.target?.item_id,
    step_id: props.step?.item_id,
    history: history.value.slice(-6),
  }
  if (query.task_ref !== props.target?.item_id) delete query.step_id
  const next = follow && question.value ? question.value.replace(/[？?。，,]+$/, '') + '，' + text : text
  reset()
  if (confirmed && observations) confirmedFacts.value = { ...observations }
  question.value = next
  const id = seq
  stage.value = 'answer'
  waiting.value = true
  try {
    const response = await props.request(query)
    if (id !== seq) return
    if (response.status === 'HAZARD_ABORT' || response.result === 'hazard') { emit('danger'); return }
    if (response.event_id !== props.snapshot.event_id) throw new Error('version')
    if (response.expected_marking && (!confirmed || !observations?.variant || response.facts?.variant !== observations.variant)) throw new Error('scope')
    reply.value = response
    if (response.result === 'manual') stage.value = 'manual'
  } catch {
    if (id !== seq) return
    if (!navigator.onLine || !(await props.verify())) {
      stage.value = 'offline'
      issue.value = gText('网络暂不可用，联网后请重新核对，暂时不要继续操作。', 'Offline — reconnect to verify before continuing.')
    } else {
      stage.value = 'manual'
      issue.value = gText('已确认当前版本可用。请手动查看正式指南，或请店铺协助。', 'Version verified. Please browse the guide or contact the store.')
    }
  } finally {
    if (id === seq) waiting.value = false
  }
}
function confirm() {
  if (!picture.value || !panel.value) return
  const item: GuidePanel = panel.value
  const prompt = stage.value === 'candidate' ? gText('核对适配', 'Check fit') : question.value || item.variant
  void submit(prompt, { ...facts.value, variant: item.variant }, true)
}
async function source() {
  if (await props.verify()) stage.value = 'source'
}
async function returnAnswer() {
  if (await props.verify()) stage.value = 'answer'
}
function resetSelection() {
  reset()
  emit('manual')
}
function handoff() {
  const lines: string[] = []
  if (confirmedFacts.value && panel.value && !denied.value) {
    lines.push(gText('我确认面板是「' + panel.value.label + '」。', `I confirm my panel is "${panel.value.label}".`))
    if (facts.value.marking) lines.push(gText('外盒标记为 ' + facts.value.marking + '。', `Box marking is ${facts.value.marking}.`))
    if (facts.value.sealed) lines.push(gText('还没拆封。', 'Unopened.'))
    if (mismatch.value) lines.push(gText('外盒与适配标记不同，请帮我核实。', 'Box marking differs from compatible marking. Please verify.'))
  } else if (reply.value?.reason === 'tried') {
    lines.push(gText((responseTarget.value?.title || props.target?.title || '这个问题') + '，我按说明试过，仍未解决。', `I tried "${responseTarget.value?.title || props.target?.title || 'this issue'}" per the guide, still unresolved.`))
  } else if (denied.value) lines.push(gText('机型或款式还不能确认，请帮我核实。', 'Model or variant not yet confirmed. Please help verify.'))
  if (!lines.length) {
    const latestQ = (question.value || [...previousTurns.value].reverse().find(t => t.role === 'user')?.text || '')
      .replace(/\s+/g, ' ').trim().slice(0, 120)
    if (latestQ && !unsafeHandoffText(latestQ) && !isGuideHazard(latestQ)) {
      lines.push(
        responseTarget.value?.title
          ? gText('我刚咨询了「' + latestQ + '」，查看了「' + responseTarget.value.title + '」仍需人工确认。', `I asked "${latestQ}" and checked "${responseTarget.value.title}" — still need human verification.`)
          : gText('我刚咨询了「' + latestQ + '」，想请客服协助核实。', `I asked "${latestQ}" and would like support to verify.`),
      )
    }
  }
  const task = reply.value?.task_ref || props.target?.item_id
  const reference = denied.value || waiting.value || issue.value || (panel.value && !reply.value?.expected_marking)
    ? null : reply.value?.expected_marking
      ? { variant: confirmedFacts.value?.variant }
      : { task_ref: task, step_id: task && task === props.target?.item_id ? props.step?.item_id : undefined }
  emit('handoff', lines.join('\n'), denied.value, reply.value?.reason === 'tried' ? reply.value.task_ref : undefined,
    mismatch.value, reference)
}
function innerBack() {
  if (stage.value === 'source') { void returnAnswer(); return true }
  if (stage.value === 'ask') return false
  modify()
  return true
}
defineExpose({ innerBack, handoff })
</script>
<style scoped src="./ling.css"></style>
<style scoped>
.suggest { border-radius:8px; padding:11px; background:var(--soft); color:var(--blue); font-weight:600; }
.turn { display:flex; flex-direction:column; align-items:flex-end; gap:5px; }
.turn > p { white-space:pre-wrap; background:var(--soft); border-radius:15px 15px 2px 15px; max-width:94%; padding:11px 15px; font-size:15px; }
.left { justify-content:flex-start; text-align:left; }
.question { font-size:14px; }
.question img { width:38%; max-height:74px; object-fit:contain; }
.facts { display:flex; gap:6px; flex-wrap:wrap; }
.facts span { background:#F5F6F8; font-size:13px; padding:5px 8px; border-radius:6px; }
.compare { display:flex; justify-content:space-evenly; align-items:center; border-block:1px solid var(--border); padding:14px 0; text-align:center; }
.compare > div { flex:1; min-width:0; padding:0 6px; }
.compare > div + div { border-left:1px solid var(--border); }
.compare img,.compare :deep(svg) { width:100%; height:86px; object-fit:contain; background:#F8F9FB; border-radius:6px; }
.compare strong { display:block; font-size:24px; }
.compare > div:first-child strong { color:var(--blue); }
.consent { display:flex; align-items:center; gap:8px; min-height:40px; }
.history-strip { display:grid; gap:6px; padding:10px 12px; border:1px solid var(--border); border-radius:10px; background:#F9FAFB; font-size:12px; color:#4B5563; }
.history-item { display:flex; gap:6px; align-items:baseline; }
.history-item small { flex:none; font-weight:600; color:#6B7280; }
.history-item span { display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }
.action-pills { margin-top:4px; }
.action-pill { display:inline-flex; align-items:center; gap:4px; border-color:var(--blue); color:var(--blue); background:var(--soft); font-weight:600; }
</style>
