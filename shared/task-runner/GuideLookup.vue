<template>
  <section ref="root" class="lookup" :class="{ trial, primary, edition:!!directory, 'task-page':taskPage }" :aria-busy="locked">
    <header class="toolbar">
      <strong v-if="primary" class="brand">
        <svg v-if="lookup" viewBox="0 0 24 28" width="24" height="28" aria-hidden="true" fill="#2563EB">
          <path d="M12 1 4 11c5-5 9 3 15-1ZM2 14c6-5 11 5 19-1l1 4c-7 7-14-5-19 2 8-3 9 7 19 0A10.5 10.5 0 0 1 2 14"/>
        </svg>
        <GuideIcon v-else name="guide" :size="21" />
        {{ brandName }}<small v-if="page !== 'guide' && reason !== 'wrong_model'">{{ snapshot.model_code }}</small>
      </strong>
      <template v-else>
        <button class="back" :disabled="locked" @click="back"><GuideIcon name="back" :size="16" />返回</button>
        <strong>{{ pageTitle }}</strong>
      </template>
      <button v-if="page !== 'contact' && page !== 'service'" class="support" :disabled="locked"
        @click="talking && conversation ? conversation.handoff() : contact('help')"><GuideIcon name="support" :size="16" />找客服</button>
      <span v-else-if="page === 'service'" class="caption">店铺服务</span>
      <button v-else class="support" :disabled="locked" @click="home()"><GuideIcon name="guide" :size="16" />指南</button>
    </header>

    <div class="body" :class="{ landing: page === 'guide' && !risk }">
      <p v-if="error || notice" class="message" role="alert">{{ error || notice }}</p>

      <template v-if="risk && page !== 'contact'">
        <h1>请先停止操作</h1>
        <p>刚才描述了异常情况，暂时不要继续按指南操作。</p>
        <template v-if="correctingRisk">
          <p>仅在刚才描述有误，现场确实没有异常时继续。</p>
          <button class="row" @click="clearRisk">确认是我描述错了</button>
          <button class="link" @click="correctingRisk = false">保留提示</button>
        </template>
        <button v-else class="link" @click="correctingRisk = true">刚才描述有误</button>
        <button class="main" @click="contact('risk')">联系购买店铺</button>
      </template>

      <template v-else-if="page === 'guide'">
        <article class="product">
          <div class="identity">
            <h1><strong>{{ snapshot.model_code }}</strong>{{ displayName }}</h1>
            <button class="link" :disabled="locked" @click="contact('wrong_model')">型号不符<GuideIcon name="next" :size="13" /></button>
          </div>
          <button v-if="hero && photo(hero)" class="hero" :disabled="locked" @click="openDiagram">
            <img :src="photo(hero)" :alt="hero.label"/>
            <span><GuideIcon name="zoom" :size="14" />{{ directory ? '看图解' : '面板图解' }}</span>
          </button>
          <p v-else-if="hero && !failed(hero)" class="hero blank">正在加载图示…</p>
          <p v-else class="hero blank">暂无可用实物图<br/>请核对产品型号</p>
        </article>
        <div class="directory">
          <slot name="bookmark" />
          <button v-if="draft !== null && !trial" class="link" @click="resumeContact">继续编辑给客服的话</button>
          <GuideMenu v-if="directory" :snapshot="snapshot" :busy="locked" :examples="examples"
            @open-category="openCategory" @shortcut="shortcut" @contact="contact('help')" @ask="startQuestion" @photo="startQuestion('',true)"/>
          <h2 v-else-if="available || legacyTasks.length || showScope">常用指南</h2>
          <p v-else class="state-line">当前入口暂无可用的指南，请向购买店铺核实。</p>
          <div v-if="!directory || legacyTasks.length || showScope" class="surface menu">
            <template v-if="!directory && available">
              <button class="row entry" :disabled="locked" @click="begin('lookup')">
                <i><GuideIcon name="filter" /></i><span><b>{{ lookup?.title }}</b><small>准备购买，先看哪款适用</small></span><GuideIcon name="arrow" />
              </button>
              <button class="row" :disabled="locked" @click="begin('box')">
                <i><GuideIcon name="box" /></i><span><b>核对手里的包装</b><small>看外盒，不用拆封</small></span><GuideIcon name="next" />
              </button>
              <button class="row" :disabled="locked" @click="openLight">
                <i><GuideIcon name="bulb" /></i><span><b>换过了，提示还亮</b><small>看提示，或请客服继续处理</small></span><GuideIcon name="next" />
              </button>
            </template>
            <p v-else-if="!directory && lookup" class="blank">暂时无法确认耗材适配，请先保持原包装，联系店铺核实。</p>
            <template v-if="!trial">
              <button v-for="task in legacyTasks" :key="task.item_id" class="row" :disabled="locked"
                @click="emit('start-task', task)">
                <i><GuideIcon name="tool" /></i><span><b>{{ task.payload.title }}</b><small v-if="task.payload.goal">{{ task.payload.goal }}</small></span><GuideIcon name="next" />
              </button>
              <button v-if="showScope" class="row" :disabled="locked" @click="emit('open-scope')">
                <i><GuideIcon name="switch" /></i><span>{{ switchLabel }}</span><GuideIcon name="next" />
              </button>
            </template>
            <button v-if="!available && !snapshot.tasks.length && !showScope" class="main" @click="contact('help')">联系店铺核实</button>
          </div>
        </div>
      </template>

      <GuideMenu v-else-if="page === 'category'||page === 'care'" :snapshot="snapshot" :category="category"
        :show-care="page === 'care'" @open-care="move('care')"
        :busy="locked" :examples="examples" @open-target="openTarget" @ask="startQuestion" @danger="stop"
        @contact="contact('help')" @shortcut="shortcut"/>
      <template v-else-if="page === 'task' && activeTarget">
        <GuideTargetView ref="viewer" :key="activeTarget.item_id" mode="consumer" :snapshot="snapshot" :target="activeTarget"
          :step-index="frame.index" :phase="frame.phase" :checked-items="frame.checked" :verify="verifyCurrent" :busy="locked"
          :locating="frame.locating" :clarified="frame.clarified" @locate="frame.locating=$event" @clarified="frame.clarified=$event"
          @checked="frame.checked=$event" @select-target="openRelated" @back="taskBack"
          @next-step="next" @prev-step="goStep(frame.index-1)" @select-step="goStep" @choose-outcome="outcome"
          @danger="stop" @open-handoff="requestHelp($event || '')" />
        <button v-if="frame.phase === 'step' && activeTarget.kind === 'action'" class="link" :disabled="locked" @click="bookmark">稍后继续</button>
      </template>
      <GuideLing v-else-if="talking && request" ref="conversation" :snapshot="snapshot" :verify="verifyConversation" :request="request"
        :seed="seed" :context="talkContext" :suggestion="suggestion" :target="contextTarget" :step="contextStep"
        :examples="examples" :start-photo="photoFirst" @title="talkTitle=$event" @close="closeTalk"
        @target="openTarget($event)" @open-category="openCategory($event)" @open-parts="selectTab('parts')"
        @open-service="selectTab('service')" @open-diagram="openDiagram()" @home="home" @manual="manualLookup" @danger="stop"
        @changed="clearDraft" @handoff="requestHelp"/>
      <template v-else-if="page === 'choose' || page === 'light' || page === 'diagram'">
        <button v-if="device && photo(device)" class="surface exhibit" :disabled="locked" @click="showZoom(device)">
          <img :src="photo(device)" alt="机身面板位置图"/>
          <span>{{ page === 'light' ? snapshot.model_code + ' · 机身面板' : '找到机身上与图中对应的面板' }}</span>
        </button>
        <template v-if="page === 'light'">
          <div class="heading"><h1>换完后，检查过提示吗？</h1><p>已经查过就不用再做一遍。</p></div>
          <div class="surface">
            <button class="row" :disabled="locked" @click="contact('failed')"><i><GuideIcon name="support" /></i><span><b>查过了，还是亮</b><small>直接联系店铺</small></span><GuideIcon name="next" /></button>
            <button class="row" :disabled="locked" @click="contact('not_checked')"><i><GuideIcon name="zoom" /></i><span><b>还没有查过</b><small>向店铺核实检查方式</small></span><GuideIcon name="next" /></button>
          </div>
          <button class="link" :disabled="locked" @click="contact('not_sure')">我说不准，想请客服帮忙</button>
        </template>
        <template v-else>
          <div v-if="page === 'choose'" class="progressline">
            <span class="here"><i>1</i>选面板</span><span><i>2</i>{{ intent === 'box' ? '核对外盒' : '看型号' }}</span>
          </div>
          <div class="heading">
            <h1>{{ page === 'choose' ? lookup?.prompt || '你的面板和哪张图一样？' : '找准面板标记' }}</h1>
            <p>{{ page === 'choose' ? '请对照实物，别只看机身型号。' : '标记用来区分款式，不能用来判断耗材是否到期。' }}</p>
          </div>
          <div class="surface">
            <article v-for="panel in panels" :key="panel.variant" class="panel">
              <button v-if="photo(panel)" class="preview" :aria-label="'放大' + panel.label + '面板图'"
                :disabled="locked" @click="showZoom(panel)">
                <img :src="photo(panel)" :alt="panel.label + '面板图'" />
              </button>
              <button v-else-if="failed(panel)" class="blank" @click="retry">图片未加载，重试</button>
              <span v-else class="blank">加载中…</span>
              <button class="row" :disabled="locked || !photo(panel)" @click="page === 'choose' ? choose(panel) : showZoom(panel)">
                <span><b>{{ panel.label }}</b><small>{{ page === 'choose' ? '点击图片放大对照' : '放大查看' }}</small></span><GuideIcon name="next" />
              </button>
            </article>
          </div>
          <button v-if="page === 'diagram'" class="main" @click="begin('lookup')">{{ lookup?.title }}</button>
          <button class="row secondary" :disabled="locked" @click="contact('unknown')">都不像，或看不清</button>
        </template>
      </template>

      <template v-else-if="(page === 'answer' || page === 'compare' || page === 'checked') && selected && answer">
        <button class="marking surface" aria-label="放大包装标记" :disabled="locked" @click="showZoom('marking')">
          <PackageMark :marking="answer.marking" />
          <span><GuideIcon name="search" :size="14" />放大包装标记</span>
        </button>
        <div v-if="page !== 'checked'" class="progressline">
          <span class="past"><i><GuideIcon name="check" :size="13" /></i>选面板</span>
          <span class="here"><i>2</i>{{ page === 'answer' ? '看型号' : '核对外盒' }}</span>
        </div>
        <template v-if="page === 'answer'">
          <h1>适配的完整标记</h1>
          <div class="partmark"><strong><bdi>{{ answer.marking }}</bdi></strong><span>{{ panelName }}</span></div>
          <p class="state-line">请核对包装上的完整标记。{{ answer.professional ? '这款需要专业人员更换，请联系原店铺。' : '更换方式请向店铺核实。' }}</p>
          <button class="main" :disabled="locked" @click="compare">我有外盒，继续核对</button>
          <button class="link" :disabled="locked" @click="reselect"><GuideIcon name="switch" :size="16" />面板选错了，重新选</button>
          <button class="link" :disabled="locked" @click="home()">查完了，返回指南</button>
        </template>
        <template v-else-if="page === 'compare'">
          <div class="heading"><h1>外盒上写的是 {{ answer.marking }} 吗？</h1><p>{{ panelName }} · 请核对完整标记，先别拆封。</p></div>
          <div class="surface">
            <button class="row" :disabled="locked" @click="confirmBox"><i><GuideIcon name="check" /></i><span>完整标记一致</span><GuideIcon name="next" /></button>
            <button class="row" :disabled="locked" @click="contact('different')"><i><GuideIcon name="switch" /></i><span>不一样</span><GuideIcon name="next" /></button>
            <button class="row" :disabled="locked" @click="contact('unreadable')"><i><GuideIcon name="help" /></i><span>看不清，想请店铺核实</span><GuideIcon name="next" /></button>
          </div>
          <button class="link" :disabled="locked" @click="reselect"><GuideIcon name="switch" :size="16" />面板选错了，重新选</button>
        </template>
        <template v-else>
          <div class="heading"><h1>包装标记相符</h1><p>{{ selected.label }}对应 {{ answer.marking }}。这次只核对了包装。</p></div>
          <p class="state-line">{{ answer.professional ? '这款由专业人员更换。' : '更换前，请联系店铺核实操作方式。' }}</p>
          <button class="main" @click="contact('service')">查看联系方法</button>
          <button class="link" @click="home()">返回指南</button>
        </template>
      </template>

      <template v-else-if="page === 'parts'">
        <div class="heading"><h1>核对随箱物品</h1><p>{{ snapshot.model_code }}{{ hasListedParts ? ' · 来自已发布开箱清单，点击物品快速核实' : '' }}</p></div>
        <h2 v-if="hasListedParts">你想核对哪一件？</h2>
        <p v-else>当前指南暂未列出随箱清单，可选择下方「其他补件」说明情况并联系店铺核实。</p>
        <div class="surface">
          <button v-for="name in partNames" :key="name" class="row" :disabled="locked" @click="choosePart(name)">
            <i><GuideIcon :name="name === OTHER_PART_LABEL ? 'help' : 'box'" /></i>
            <span>{{ name }}<small v-if="partLocations.get(name)">{{ partLocations.get(name) }}</small></span><GuideIcon name="next" />
          </button>
        </div>
        <slot v-if="!trial && !risk" name="claim"/>
        <p class="state-line">{{ restricted ? '本页用于核对物品。如需补件，请在亚马逊原订单联系卖家。' : (snapshot.support_contact?.phone ? '本页用于核对物品。补件条件由店铺核实，官方支持：' + snapshot.support_contact.phone + '。' : '本页用于核对物品。补件条件由购买店铺核实。') }}</p>
        <button class="link inline" @click="contact('help')">联系店铺核实</button>
      </template>
      <template v-else-if="page === 'reason'">
        <span class="eyebrow">{{ part }}</span>
        <h1>遇到了什么情况？</h1>
        <p v-if="partLocations.get(part)">{{ partLocations.get(part) }}</p>
        <div class="surface">
          <button v-for="item in ['没有找到', '收到时有损坏', '只想核实清单']" :key="item" class="row"
            :disabled="locked" @click="contact('parts', part + '：' + item + '。请帮我核实。')">
            <span>{{ item }}</span><GuideIcon name="next" />
          </button>
        </div>
      </template>

      <template v-else-if="page === 'contact' || page === 'service'">
        <div class="heading">
          <h1>{{ risk ? '请先停止操作' : reason === 'wrong_model' ? '请店铺协助认款' : page === 'service' ? '联系购买店铺' : '回原订单找客服' }}</h1>
          <p v-if="risk">请停止操作，联系专业人员。</p>
          <p v-else-if="reason === 'different' || reason === 'unreadable' || draftMismatch">请保留现有包装，让店铺核对标记。</p>
          <p v-else-if="reason === 'failed' || failedId">不用重复检查，直接把情况告诉客服。</p>
          <p v-else>在购买平台打开订单，进入与卖家的会话。</p>
        </div>
        <GuideContact :model="reason === 'wrong_model' ? '' : snapshot.model_code" :model-value="draft ?? ''" :trial="trial" :restricted="restricted" :failed="reason === 'failed' || !!failedId"
          :support="snapshot.support_contact"
          :observation="observation" :verify="check" :context="contactContext"
          @correct="failedId ? correctFailure() : correct()" @update:model-value="draft = $event">
          <template v-if="risk">
            <template v-if="correctingRisk">
              <p>仅在刚才描述有误，现场确实没有异常时继续。</p>
              <button class="row" @click="clearRisk">确认是我描述错了</button>
              <button class="link" @click="correctingRisk = false">保留提示</button>
            </template>
            <button v-else class="link" @click="correctingRisk = true">刚才描述有误</button>
          </template>
        </GuideContact>
      </template>
      <template v-else>
        <h1>需要重新核对</h1>
        <p>这条指导暂时不可用，请回到指南重新选择。</p>
        <button class="main" @click="home()">返回指南</button>
      </template>
    </div>

    <GuideAskBar v-if="!risk && (taskPage || (page === 'parts' && targets.some(t => t.ai_citable))) && (page !== 'task' || activeTarget?.ai_citable === true)" class="ask-footer" :title="pageTitle" :question="helpPrompt"
      :busy="locked" @ask="startQuestion()"/>
    <nav v-if="primary && !trial && !risk && (targets.length || available || legacyTasks.length || showScope)" aria-label="产品服务">
      <button v-for="tab in tabs" :key="tab.name" :aria-current="page === tab.name ? 'page' : undefined"
        :disabled="locked" @click="selectTab(tab.name)"><GuideIcon :name="tab.icon" />{{ tab.label }}</button>
    </nav>

    <dialog ref="dialog" aria-label="放大查看" @cancel.prevent="back" @keydown.esc.stop.prevent="back">
      <div class="magnifier" v-if="zoom">
        <button aria-label="关闭放大图" @click="back"><GuideIcon name="back" />返回</button>
        <template v-if="zoom === 'marking' && answer">
          <PackageMark :marking="answer.marking" />
          <strong><bdi>{{ answer.marking }}</bdi></strong>
          <p>请逐位核对外盒标记。</p>
        </template>
        <template v-else-if="zoom !== 'marking'">
          <img :src="photo(zoom)" :alt="zoom.label" />
          <p>{{ zoom.label }}</p>
        </template>
      </div>
    </dialog>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import GuideLing from './GuideLing.vue'
import GuideMenu from './GuideMenu.vue'
import GuideTargetView from './GuideTargetView.vue'
import GuideAskBar from './GuideAskBar.vue'
import GuideContact from './GuideContact.vue'
import PackageMark from './PackageMark.vue'
import GuideIcon from './GuideIcon.vue'
import { isGuideHazard } from './guideSafety'
import { usePanelPictures } from './usePanelPictures'
import {
  getScopeDimensionLabel, lookupObservation, lookupSummary, needsScopeSelection, preassembled,
  categoryNames, type GuideTarget, type GuideStep, type GuideQuestion, type GuideReply, type GuideCategory, type GuideReference,
  type GuidePhase, type GuideOutcome, type VerifyTarget, type GuidePanel, type LookupAction, type LookupReason, type SharedKnowledgeItem, type SharedTaskSnapshot,
} from './taskRunnerModel'

const props = defineProps<{
  mode: 'consumer' | 'trial'
  snapshot: SharedTaskSnapshot
  transition: (action: LookupAction) => Promise<SharedTaskSnapshot | null>
  loadPrivateImage?: (url: string, signal: AbortSignal) => Promise<Blob>
  verify?: (variant?: string) => Promise<boolean>
  context?: (reference: GuideReference) => Promise<string | null>
  run?: VerifyTarget
  request?: (query: GuideQuestion) => Promise<GuideReply>
  busy?: boolean
  brand?: string
  productName?: string
  notice?: string
  target?: string
  canSwitchScope?: boolean
  pushView?: () => void
  popView?: () => boolean
}>()
const emit = defineEmits<{
  'start-task': [task: SharedKnowledgeItem]
  'open-scope': []
  'bookmark': [target: GuideTarget, index: number]
}>()

const tabs = [
  { name: 'guide', icon: 'guide', label: '指南' },
  { name: 'ai', icon: 'chat', label: 'AI助手' },
  { name: 'parts', icon: 'box', label: '补件' },
  { name: 'service', icon: 'support', label: '服务' },
] as const
type Tab = typeof tabs[number]['name']
type Page = Tab | 'category' | 'care' | 'task' | 'talk' | 'diagram' | 'choose' | 'answer' | 'compare' | 'checked' | 'light' | 'contact' | 'reason'
const trial = props.mode === 'trial'

const directory = computed(() => trial ? undefined : props.snapshot.directory)
const targets = computed(() => directory.value?.targets || [])
const legacyTasks = computed(() => props.snapshot.tasks.filter(t => !t.payload.guide_kind && !targets.value.some(g => g.item_id === t.item_id)))
const category = ref<GuideCategory>()
interface Frame {
  id: string
  index: number
  phase: GuidePhase
  checked: string[]
  locating?: string
  clarified?: boolean
}
const emptyFrame = (): Frame => ({ id: '', index: 0, phase: 'step', checked: [] })
const frame = ref<Frame>(emptyFrame())
const parents: Frame[] = []
const viewer = ref<InstanceType<typeof GuideTargetView>>()
const conversation = ref<InstanceType<typeof GuideLing>>()
const activeTarget = computed(() => targets.value.find(t => t.item_id === frame.value.id))
const selectedStep = computed(() => viewer.value?.finding || activeTarget.value?.steps[frame.value.index])
const talkContext = ref('')
const talkTitle = ref('')
const contextTarget = ref<GuideTarget>()
const contextStep = ref<GuideStep>()
const beforeTalk = ref<Page>('guide')
const seed = ref('')
const photoFirst = ref(false)
const talking = computed(() => page.value === 'talk' || page.value === 'ai')
const taskPage = computed(() => page.value === 'task' || page.value === 'category' || page.value === 'care')
const examples = computed(() => {
  const citable = targets.value.filter(t => t.ai_citable === true)
  const picked: string[] = []
  for (const cat of ['fault', 'install', 'use', 'manual'] as const) {
    const match = citable.find(t => t.category === cat && !picked.includes(t.title))
    if (match) picked.push(match.title)
  }
  const rest = [
    ...citable.map(t => t.title),
    ...(lookup.value?.title ? [lookup.value.title] : []),
    ...legacyTasks.value.map(t => t.payload.title as string),
  ]
  for (const label of rest) {
    if (label && !picked.includes(label)) picked.push(label)
  }
  return picked.slice(0, 3)
})
const helpPrompt = computed(() => {
  if (page.value === 'care') return '保养前要注意什么？'
  if (page.value === 'parts') return '找不到随箱物品怎么办？'
  if (page.value === 'category' && category.value === 'fault') return '说说你看到的现象'
  if (page.value !== 'task') return '说说你想了解的情况'
  if (selectedStep.value?.help_question) return selectedStep.value.help_question
  if (activeTarget.value?.kind === 'diagram') return '这里指什么？'
  if (activeTarget.value?.kind === 'professional') return '这一步指什么？'
  return '这一步怎么做？'
})
const suggestion = ref('')
const failedTasks = new Map<string, string>()
// 仅在当前会话、同一正式版本和适用范围保存已试失败的目标 ID，不存买家文字。
const failureKey = 'ak_guide_failed_' + JSON.stringify([
  props.snapshot.product_id, props.snapshot.entry_code, props.snapshot.event_id, props.snapshot.audience_key,
  props.snapshot.lang, props.snapshot.variant, props.snapshot.pack, props.snapshot.spec,
])
if (!trial) try {
  const ids: unknown = JSON.parse(sessionStorage.getItem(failureKey) || '[]')
  if (Array.isArray(ids)) for (const task of targets.value) {
    if (ids.includes(task.item_id)) failedTasks.set(task.item_id, '「' + task.title + '」，我按说明试过，仍未解决。')
  }
} catch { /* 禁用存储时仅保留当前页面状态 */ }
function saveFailures() {
  if (!trial) try {
    if (failedTasks.size) sessionStorage.setItem(failureKey, JSON.stringify([...failedTasks.keys()]))
    else sessionStorage.removeItem(failureKey)
  } catch { /* 会话存储不可用 */ }
}
const originKey = 'akkk_guide_risk_' + props.snapshot.product_id
const deviceUrl = computed(() => directory.value?.device_url || lookup.value?.device_url)
function resetTask() {
  frame.value = emptyFrame()
  parents.length = 0
  category.value = undefined
}
function shortcut(type: 'lookup' | 'box' | 'light') {
  if (type === 'light') openLight()
  else begin(type)
}
async function openCategory(key: GuideCategory) {
  // 列表摘要本身可能含操作指令，在展开前核验正式版，不能等到点击步骤才核验。
  if (locked.value || !(await check()) || !active) return
  resetTask()
  clearDraft()
  selected.value = undefined
  category.value = key
  move('category')
}
async function openTarget(id: string, index = 0, related = false, resume = false) {
  const task = targets.value.find(t => t.item_id === id)
  if (!task || locked.value || risk.value || !task.steps[index]) return
  if (failedTasks.has(id)) {
    await requestHelp(failedTasks.get(id) || '', false, id)
    return
  }
  if (!props.run || !(await props.run(task, resume ? 'resume' : 'open', index)) || !active) return
  if (related && frame.value.id) parents.push({ ...frame.value })
  else parents.length = 0
  category.value = task.category
  selected.value = undefined
  const precheck = task.kind === 'action' && task.prerequisite
  frame.value = { id, index, phase: precheck ? 'precheck' : 'step', checked: [] }
  clearDraft()
  if (page.value === 'task') props.pushView?.()
  move('task')
}
async function openRelated(id: string) {
  if (await verifyCurrent()) await openTarget(id, 0, true)
}
async function verifyCurrent() {
  const current = activeTarget.value
  return !!current && !!props.run && await props.run(current, 'read', frame.value.index)
}
async function goStep(index: number) {
  const current = activeTarget.value
  if (!current || !current.steps[index] || locked.value || !props.run) return
  if (!(await props.run(current, 'move', frame.value.index, index===frame.value.index ? undefined : index))) return
  frame.value.index = index
  frame.value.phase = 'step'
  clearDraft()
}
async function next() {
  const current = activeTarget.value
  if (!current || locked.value || !props.run) return
  if (frame.value.phase === 'precheck') return goStep(frame.value.index)
  if (current.kind === 'checklist') {
    if (!current.steps.every(s => frame.value.checked.includes(s.item_id))) return
    if (current.related_id) return openRelated(current.related_id)
    if (await verifyCurrent()) frame.value.phase = 'done'
    return
  }
  if (frame.value.index < current.steps.length - 1) return goStep(frame.value.index + 1)
  if (await props.run(current, 'move', frame.value.index)) frame.value.phase = 'result'
}
async function outcome(result: GuideOutcome) {
  const current = activeTarget.value
  if (!current || locked.value || !props.run) return
  if (result === 'not_done') return goStep(frame.value.index)
  if (result === 'still_failing') {
    const note = '「' + current.title + '」，我按说明试过，' + (current.failure || '仍未解决') + '。'
    return requestHelp(note, false, current.item_id)
  }
  if (result === 'uncertain') return requestHelp('「' + current.title + '」的结果还不能确认，请帮我核实。')
  if (frame.value.phase === 'result' && await props.run(current, 'finish', frame.value.index)) frame.value.phase = 'done'
}
async function taskBack() {
  if (viewer.value?.innerBack()) return
  if (frame.value.phase === 'done') return home()
  if (frame.value.phase === 'result') return goStep(frame.value.index)
  const current = activeTarget.value
  if (current?.kind === 'action' && frame.value.phase === 'step') {
    if (frame.value.index > 0) return goStep(frame.value.index - 1)
    if (current.prerequisite) { frame.value.phase = 'precheck'; return }
  }
  const prev = parents.pop()
  if (prev) {
    const item = targets.value.find(t => t.item_id === prev.id)
    if (item && await props.run?.(item, 'read', prev.index)) {
      frame.value = prev
      category.value = item.category
    }
    return
  }
  frame.value = emptyFrame()
  move(current?.category==='use' && (current.kind==='professional' || current.guidance?.care==='personal') ? 'care' : 'category', false)
}
function startQuestion(text = '', photo = false) {
  if (isGuideHazard(text)) return stop()
  if (locked.value || risk.value) return
  selected.value = undefined
  beforeTalk.value = page.value
  talkContext.value = taskPage.value || page.value === 'parts' ? pageTitle.value : ''
  contextTarget.value = page.value === 'task' ? activeTarget.value : undefined
  contextStep.value = page.value === 'task' && frame.value.phase !== 'precheck' ? selectedStep.value : undefined
  suggestion.value = contextStep.value ? helpPrompt.value : ''
  talkTitle.value = ''
  seed.value = text
  photoFirst.value = photo
  clearDraft()
  move('talk')
}
async function closeTalk() {
  if (beforeTalk.value === 'task' && !(await verifyCurrent())) return
  move(beforeTalk.value, false)
}
async function verifyConversation() {
  if (contextTarget.value && beforeTalk.value === 'task') return verifyCurrent()
  return check()
}
const failedId = ref('')
const draftMismatch = ref(false)
function currentReference(): GuideReference {
  if (page.value === 'task') return {
    task_ref: frame.value.id,
    step_id: frame.value.phase === 'precheck' ? undefined : selectedStep.value?.item_id,
  }
  return { variant: selected.value?.variant }
}
async function requestHelp(note: string, wrong = false, failure?: string, mismatch = false,
                           reference?: GuideReference | null) {
  selected.value = undefined
  if (failure) { failedTasks.set(failure, note); saveFailures() }
  const nextRef = reference === undefined ? currentReference() : reference
  if (draft.value === null || wrong || reason.value !== 'context' || failedId.value !== (failure || '')
    || JSON.stringify(draftRef.value) !== JSON.stringify(nextRef)) {
    clearDraft()
    draft.value = note || '请帮我核实一下。'
    draftMismatch.value = mismatch
    failedId.value = failure || ''
    reason.value = wrong ? 'wrong_model' : 'context'
    draftRef.value = nextRef
    if (failure && draftRef.value && draftRef.value.task_ref !== failure) draftRef.value = { task_ref: failure }
    draftVariant.value = draftRef.value?.variant
  }
  await resumeContact()
}
function correctFailure() {
  failedTasks.delete(failedId.value)
  saveFailures()
  failedId.value = ''
  clearDraft()
  move(from.value, false)
}
function stop() {
  risk.value = true
  selected.value = undefined
  resetTask()
  clearDraft()
  if (!trial) try { sessionStorage.setItem(originKey, 'stop') } catch { /* 当前页面内阻断 */ }
  void contact('risk')
}
function bookmark() {
  if (locked.value || risk.value) return
  if (activeTarget.value) emit('bookmark', activeTarget.value, frame.value.index)
  void home()
}
function resume(id: string, index: number) {
  return openTarget(id, index, false, true)
}
watch(() => [frame.value.id, frame.value.phase, frame.value.index], () => {
  if (!trial && page.value === 'task') window.scrollTo({ top: 0 })
})

const lookup = computed(() => props.snapshot.lookup)
const available = computed(() => Boolean(lookup.value && lookup.value.state !== 'unavailable' && lookup.value.panels.length))
const panels = computed(() => available.value ? lookup.value!.panels : [])
const device = computed<GuidePanel | null>(() => deviceUrl.value
  ? { variant: '', label: '产品实物图', photo_url: deviceUrl.value } : null)
const { photo, failed, retry } = usePanelPictures(
  () => device.value ? [device.value, ...panels.value] : panels.value,
  trial, props.loadPrivateImage,
)
const hero = computed(() => device.value || panels.value.find(p => photo(p)) || panels.value[0])
const displayName = computed(() => {
  const title = directory.value?.product_name || lookup.value?.product_name || (restricted.value ? '' : props.productName)
  return title && title !== props.snapshot.model_code ? title : '产品指南'
})
const restricted = computed(() => props.snapshot.locked_channel === 'AMAZON_PURE_SUPPORT')
const brandName = computed(() => directory.value?.brand || lookup.value?.brand || props.brand || '产品指南')
const showScope = computed(() => props.canSwitchScope || (
  needsScopeSelection(props.snapshot) && (!available.value || props.snapshot.has_scoped_tasks)
))
const switchLabel = computed(() => props.canSwitchScope
  ? '重新核对款式'
  : '按' + getScopeDimensionLabel(props.snapshot.scope_dimension) + '查看其他指导')
const page = ref<Page>(props.target === 'lookup' && available.value ? 'choose' : 'guide')
const pageTitle = computed(() => ({
  parts: '核对随箱物品',
  task: frame.value.phase === 'result' ? '核对结果' : activeTarget.value?.title,
  category: category.value ? categoryNames[category.value] : '',
  care: '日常保养',
  ai: talkTitle.value, talk: talkTitle.value || '问小灵',
  choose: intent.value === 'lookup' ? lookup.value?.title : '核对手里的包装',
  answer: '适配结果', compare: '确认包装', checked: '核对结果', light: '换后提示仍亮',
  contact: '联系店铺', diagram: '面板图解', reason: '核对物品',
} as Partial<Record<Page, string>>)[page.value] || props.snapshot.model_code)
const primary = computed(() => tabs.some(tab => page.value === tab.name) && !(page.value === 'ai' && talkTitle.value))
const intent = ref<'lookup' | 'box'>('lookup')
const selected = ref<GuidePanel>()
const panelName = computed(() => selected.value?.label.replace(/款?$/, '款'))
const answer = computed(() => {
  const value = lookup.value?.answer
  return lookup.value?.state === 'answer' && value && value.variant === selected.value?.variant ? value : undefined
})
const root = ref<HTMLElement>()
const dialog = ref<HTMLDialogElement>()
const zoom = ref<'marking' | GuidePanel>()
const draft = ref<string | null>(null)
const draftVariant = ref<string>()
const draftRef = ref<GuideReference | null>(null)
const contactContext = computed(() => {
  const request = props.context
  const ref = draftRef.value
  if (!request || !ref || trial || risk.value || reason.value === 'wrong_model' || reason.value === 'unknown') return
  return () => request(ref)
})
const observation = ref('')
const reason = ref<LookupReason>('help')
const from = ref<Page>('guide')
const failedOnce = ref(false)
const checkedFromLookup = ref(false)
const part = ref('')
const partLocations = computed(() => {
  const locations = new Map<string, string>()
  for (const item of targets.value.filter(t => t.kind === 'checklist').flatMap(t => t.steps)) {
    const place = preassembled(item) ? '已预装，请在组件上核对' : item.location || ''
    // 同名物品存在不同位置时，只展示名称，避免替用户猜测包装。
    if (!locations.has(item.title)) locations.set(item.title, place)
    else if (locations.get(item.title) !== place) locations.set(item.title, '')
  }
  return locations
})
const OTHER_PART_LABEL = '其他补件 / 不在清单里'
const listedPartNames = computed(() => {
  const names = Object.values(props.snapshot.items)
    .filter(item => ['box_item', 'pack_line'].includes(item.item_kind))
    .map(item => item.payload.name).filter((v): v is string => typeof v === 'string' && !!v)
  const listed = targets.value.filter(t => t.kind === 'checklist').flatMap(t => t.steps.map(s => s.title))
  // 兼容旧版在“说明书”下以参考项发布的「开箱清单 / 随箱清单」（如 L3-PRO）
  const refChecklist = targets.value
    .filter(t => t.kind !== 'checklist' && ['开箱清单', '随箱清单'].includes(t.title))
    .flatMap(t => (t.summary || '').split(/[、,，]/).map(s => s.trim()).filter(Boolean))
  return Array.from(new Set([...listed, ...names, ...refChecklist]))
})
const hasListedParts = computed(() => listedPartNames.value.length > 0)
const partNames = computed(() => [...listedPartNames.value, OTHER_PART_LABEL])
const risk = ref(false)
if (!trial) try { risk.value = sessionStorage.getItem(originKey) === 'stop' } catch { /* 会话存储不可用 */ }
const correctingRisk = ref(false)
const error = ref('')
const reading = ref(false)
const locked = computed(() => reading.value || props.busy)
let active = true
onBeforeUnmount(() => { active = false })
watch(page, async () => {
  await nextTick()
  if (trial || !root.value) return
  window.scrollTo({ top: 0 })
  const heading = root.value.querySelector('h1')
  if (heading) {
    heading.tabIndex = -1
    heading.focus({ preventScroll: true })
  }
})
function move(to: Page, forward = true) {
  if (forward && to !== page.value) props.pushView?.()
  error.value = ''
  page.value = to
}
function clearDraft() {
  failedId.value = ''
  draftMismatch.value = false
  draft.value = null
  draftVariant.value = undefined
  draftRef.value = null
  observation.value = ''
  reason.value = 'help'
}
function activeVariant() {
  return selected.value?.variant || (page.value === 'service' || page.value === 'contact' ? draftVariant.value : undefined)
}
async function check() {
  if (risk.value) return true // 仅有停止提示和中性求助，不需要网络即可复制
  if (!props.verify) return true
  return await props.verify(activeVariant())
}
async function advance(action: LookupAction) {
  if (locked.value) return null
  reading.value = true
  error.value = ''
  try {
    const data = await props.transition(action)
    if (!data || !active) return null
    if (action.type === 'answer' && (
      data.lookup?.state !== 'answer' || data.lookup.answer?.variant !== action.variant || !data.lookup.answer.marking
    )) {
      error.value = '这款面板的适配信息暂时无法核实，请联系店铺。'
      return null
    }
    return data
  } catch {
    error.value = '暂时无法核实这条信息，请稍后重试或联系店铺。'
    return null
  } finally {
    reading.value = false
  }
}
function openDiagram() {
  clearDraft()
  const diagram = targets.value.find(t => t.kind === 'diagram')
  if (diagram) return void openTarget(diagram.item_id)
  if (!available.value && hero.value) return showZoom(hero.value)
  move('diagram')
}
function begin(type: 'lookup' | 'box') {
  if (!available.value) return
  clearDraft()
  selected.value = undefined
  checkedFromLookup.value = false
  intent.value = type
  move('choose')
}
async function manualLookup(variant?: string) {
  const panel = panels.value.find(p => p.variant === variant)
  begin(panel ? 'box' : 'lookup')
  if (panel && photo(panel)) await choose(panel)
}
async function choose(panel: GuidePanel) {
  if (!photo(panel) || !(await advance({ type: 'answer', variant: panel.variant }))) return
  clearDraft()
  selected.value = panel
  move(intent.value === 'lookup' ? 'answer' : 'compare')
}
async function compare() {
  if (!(await check())) return
  intent.value = 'box'
  checkedFromLookup.value = true
  move('compare')
}
async function confirmBox() {
  if (await check()) move('checked')
}
async function reselect() {
  selected.value = undefined
  clearDraft()
  checkedFromLookup.value = false
  move('choose', false)
  await advance({ type: 'reset' })
}
function openLight() {
  if (failedOnce.value) {
    if (reason.value === 'failed' && draft.value !== null) resumeContact()
    else void contact('failed')
    return
  }
  clearDraft()
  move('light')
}
async function contact(type: LookupReason, note = '') {
  if (locked.value) return
  if (risk.value) type = 'risk'
  if (selected.value && !(await check())) return
  if ((type === 'unknown' || type === 'failed') && !(await advance({ type }))) return
  if (type === 'failed') failedOnce.value = true
  if (type === 'wrong_model' || type === 'unknown') selected.value = undefined
  if (type !== reason.value || draft.value === null || type === 'parts'
    || JSON.stringify(draftRef.value) !== JSON.stringify(currentReference())) {
    draftRef.value = currentReference()
    draftVariant.value = draftRef.value.variant
    draft.value = lookupSummary(props.snapshot, type, selected.value, note)
      || (type === 'risk' ? '可能有异常情况，需要专业人员协助。' : '请帮我核实一下。')
    observation.value = type === 'help' ? '' : lookupObservation(type, note)
  }
  reason.value = type
  resumeContact()
}
async function resumeContact() {
  if (draftVariant.value && !selected.value && props.verify && !(await props.verify(draftVariant.value))) return
  from.value = page.value
  move('contact')
}
async function correct() {
  failedOnce.value = false
  clearDraft()
  move('light', false)
  if (trial) await advance({ type: 'reset' })
}
function choosePart(name: string) {
  part.value = name
  clearDraft()
  move('reason')
}
function clearRisk() {
  if (!trial) try { sessionStorage.removeItem(originKey) } catch { /* 当前页已更正 */ }
  risk.value = false
  correctingRisk.value = false
  clearDraft()
  void home()
}
async function home() {
  resetTask()
  const reset = Boolean(selected.value || trial && !primary.value)
  selected.value = undefined
  move('guide', false)
  if (reset) await advance({ type: 'reset' })
}
async function selectTab(tab: Tab) {
  if (page.value === tab || locked.value) return
  if (tab === 'guide') return home()
  if (!risk.value && props.verify && !(await props.verify(tab === 'service' ? draftVariant.value : undefined))) return
  if (!active) return
  if (tab === 'service' && draft.value === null) {
    draftRef.value = currentReference()
    draftVariant.value = draftRef.value.variant
    draft.value = lookupSummary(props.snapshot, 'help', undefined) || '请帮我核实一下。'
  }
  if (tab === 'parts') part.value = ''
  if (tab === 'ai') {
    beforeTalk.value = 'guide'
    talkContext.value = seed.value = talkTitle.value = suggestion.value = ''
    photoFirst.value = false
    contextTarget.value = undefined
    contextStep.value = undefined
    clearDraft()
  }
  move(tab)
}
async function showZoom(item: GuidePanel | 'marking') {
  if (!(await check()) || !active) return
  zoom.value = item
  props.pushView?.()
  await nextTick()
  dialog.value?.showModal()
}
function back() {
  if (props.popView?.()) return
  void onBack()
}
async function onBack() {
  if (locked.value) return
  if (zoom.value) {
    dialog.value?.close()
    zoom.value = undefined
    await check()
    return
  }
  if (talking.value && props.request) {
    if (!conversation.value?.innerBack()) await closeTalk()
  } else if (page.value === 'task') {
    await taskBack()
  } else if (page.value === 'care') {
    move('category', false)
  } else if (page.value === 'contact') {
    if (from.value === 'task' && !(await verifyCurrent())) return
    if (selected.value && !(await check())) return
    if (trial && !(await advance({ type: 'reset' }))) return
    if (from.value === 'talk' || from.value === 'ai') {
      seed.value = ''
      photoFirst.value = false
      if (beforeTalk.value === 'task' && !(await verifyCurrent())) return
      move(beforeTalk.value, false)
    } else if (failedId.value) {
      resetTask()
      move('guide', false)
    } else move(from.value, false)
  } else if (page.value === 'reason') {
    move('parts', false)
  } else if (page.value === 'checked') {
    if (await check()) move('compare', false)
  } else if (page.value === 'compare' && checkedFromLookup.value) {
    if (!(await check())) return
    intent.value = 'lookup'
    move('answer', false)
  } else if (page.value === 'answer' || page.value === 'compare') {
    await reselect()
  } else {
    await home()
  }
}
if (!trial && !risk.value && (targets.value.length || available.value || legacyTasks.value.length || showScope.value) && tabs.some(tab => tab.name === props.target)) selectTab(props.target as Tab)

defineExpose({ onBack, resume, variant: activeVariant })
</script>

<style scoped>
.lookup {
  --ink: #111827;
  --blue: #2563EB;
  --muted: #566070;
  --border: #EAECF0;
  color: var(--ink);
  background: #F5F6F8;
  min-width: 0;
  width: 100%;
  margin: 0 auto;
  font: 14px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
  overflow-wrap: anywhere;
  container-type: inline-size;
}
.lookup.trial { max-width: 390px; border: 1px solid var(--border); border-radius: 14px; overflow: hidden; }
.lookup :deep(button) { cursor: pointer; touch-action: manipulation; line-height: 1.45; }
.lookup :deep(button:disabled) { opacity: .5; cursor: default; }
.lookup :deep(svg) { flex-shrink: 0; }
.lookup :deep(button:focus-visible), .lookup :deep(textarea:focus-visible) { outline: 2px solid var(--blue); outline-offset: -3px; }
.toolbar { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 4px; background: #fff; padding: 7px 18px; border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 3; }
.primary .toolbar { display: flex; gap: 12px; justify-content: space-between; }
.toolbar strong { font-size: 15px; font-weight: 650; }
.toolbar .brand { display: flex; align-items: center; gap: 5px; font-size: 16px; font-weight: 650; letter-spacing: 1px; }
.toolbar button, .link { display: inline-flex; gap: 5px; align-items: center; justify-content: center; min-height: 40px; font-size: 13px; font-weight: 500; }
.back { justify-self: start; }
.support, .link { color: var(--blue); }
.support { justify-self: end; }
.primary .support { border: 1px solid var(--border); color: var(--ink); border-radius: 22px; padding: 5px 12px; gap: 7px; flex-shrink: 0; min-height: 36px; }
.primary .toolbar { padding-block: 9px; }
.body, .directory { display: grid; gap: 10px; padding: 18px 16px 20px; grid-template-columns: minmax(0, 1fr); }
.primary:not(.trial) .body { padding-bottom: calc(86px + env(safe-area-inset-bottom)); }
.body.landing { padding: 0; gap: 0; }
.link { min-height: 48px; font-size: 14px; gap: 6px; }
h1, h2 { color: var(--ink); font-size: 21px; font-weight: 650; line-height: 1.35; margin: 0; letter-spacing: -.5px; }
h1:focus { outline: none; }
h2 { font-size: 16px; font-weight: 620; line-height: 1.55; letter-spacing: .2px; }
p { color: var(--muted); line-height: 1.65; margin: 0; }
.heading { display: grid; gap: 6px; }
.state-line { color: var(--ink); }
.message { padding: 12px; background: #fff; border-left: 3px solid var(--blue); color: var(--ink); }
.surface, .secondary { background: #fff; border: 1px solid var(--border); border-radius: 12px; }
.surface { overflow: clip; }
.product { position: relative; min-height: 198px; overflow: hidden; background: linear-gradient(118deg, white, #F1F3F6); }
.product::before { content: ''; position: absolute; inset: 0; background-image: linear-gradient(90deg,var(--border) 1px,transparent 1px),linear-gradient(var(--border) 1px,transparent 1px); background-size: 24px 24px; mask-image: linear-gradient(90deg,transparent 12%,black); opacity: .8; }
.identity { display: inline-flex; position: relative; z-index: 1; flex-direction: column; align-items: flex-start; gap: 10px; padding: 28px 0 10px 20px; max-width: 40%; pointer-events: none; }
.identity button { pointer-events: auto; font-size: 13px; color: var(--muted); min-height: 35px; gap: 0; }
.identity h1 { font-size: 18px; font-weight: 600; letter-spacing: 0; }
.identity strong { font: 700 44px/1 Arial, sans-serif; display: block; letter-spacing: -1.5px; margin-bottom: 9px; }
.hero { position: absolute; inset: 0 0 0 33%; width: 67%; display: flex; justify-content: center; align-items: center; }
.hero img { width: 100%; max-height: 175px; object-fit: contain; transform: translateY(-6px); mix-blend-mode: multiply; }
.hero span { position: absolute; bottom: 7px; right: 9px; display: flex; align-items: center; gap: 5px; font-weight: 550; color: var(--ink); font-size: 12px; background: white; border: 1px solid var(--border); border-radius: 20px; padding: 6px 10px; box-shadow: 0 1px 3px #1118270c; }
.hero span svg { color: var(--blue); }
.blank { color: var(--muted); text-align: center; padding: 12px; }
.directory { align-content: start; padding: 17px 16px 19px; }
.row, .main { width: 100%; min-height: 56px; padding: 12px 15px; display: flex; align-items: center; gap: 13px; text-align: left; font-size: 16px; font-weight: 600; }
.row > span { flex: 1; min-width: 0; line-height: 1.5; letter-spacing: .1px; }
.row i { display: grid; place-items: center; width: 38px; height: 38px; border-radius: 10px; background: #F5F6F8; flex: none; }
.row b { font-weight: inherit; }
.row small { display: block; color: var(--muted); font-size: 13px; font-weight: 400; line-height: 1.5; margin-top: 2px; }
.row > svg:last-child { color: var(--muted); width: 17px; }
.row + .row, .panel + .panel { border-top: 1px solid var(--border); }
.row.entry + .row { border-top: 0; }
.row:active { background: #EDF3FF; }
.entry, .main { color: white; background: var(--ink); }
.entry { min-height: 72px; padding-block: 15px; }
.entry small, .entry > svg:last-child { color: #CFD1D5; }
.entry i { background: #353B48; }
.main { border-radius: 10px; justify-content: center; text-align: center; gap: 8px; }
.secondary { justify-content: center; }
.main:active, .entry:active { background: #314057; }
.panel { display: grid; grid-template-columns: minmax(0, 41%) minmax(0, 1fr); align-items: center; min-height: 84px; padding: 0 15px; }
.panel .row { min-height: 82px; padding: 10px 0 10px 13px; }
.preview { min-height: 56px; }
.preview img { width: 100%; max-height: 105px; object-fit: contain; }
.exhibit img { width: 100%; height: 145px; object-fit: contain; background: #F9FAFB; }
.exhibit span, .marking > span { display: flex; align-items: center; justify-content: center; gap: 5px; color: var(--muted); font-size: 13px; padding: 10px; line-height: 1.5; }
.marking { display: grid; justify-items: center; padding-top: 14px; }
.marking > span { color: var(--blue); }
.marking > svg { width: 100%; max-width: 206px; }
.partmark { display: flex; align-items: center; gap: 15px; }
.partmark strong { font: 650 36px/1.15 Arial, sans-serif; letter-spacing: .5px; }
.partmark span { font-size: 13px; color: var(--muted); border-left: 1px solid var(--border); padding-left: 14px; }
.progressline { display: flex; align-items: center; gap: 10px; color: var(--muted); font-size: 12px; margin-top: 4px; }
.progressline span { display: inline-flex; align-items: center; gap: 6px; }
.progressline span:first-child::after { content: ''; height: 1px; width: 42px; background: var(--border); margin-left: 4px; }
.progressline i { font: 600 11px/1 Arial; width: 19px; height: 19px; background: var(--border); display: grid; place-items: center; border-radius: 50%; }
.progressline .here { color: var(--blue); font-weight: 600; }
.progressline :is(.here,.past) i { background: var(--blue); color: white; }
.brand small { border-left: 1px solid var(--border); padding-left: 12px; margin-left: 7px; font-size: 13px; letter-spacing: 0; color: var(--muted); }
.caption { color: var(--muted); font-size: 12px; text-align: center; }
.compact .row { font-size: 15px; font-weight: 550; }
.inline { text-align: left; justify-content: start; }
nav { display: grid; grid-template-columns: repeat(4, 1fr); position: fixed; bottom: 0; left: 0; right: 0; max-width: 900px; margin: auto; padding: 2px 6px calc(2px + env(safe-area-inset-bottom)); z-index: 2; border-top: 1px solid var(--border); background: #fff; }
nav button { display: grid; position: relative; gap: 3px; align-content: center; justify-items: center; color: var(--muted); min-height: 58px; font-size: 12px; }
nav button[aria-current] { color: var(--blue); font-weight: 600; }
nav button[aria-current]::before { content: ''; position: absolute; top: -3px; height: 3px; width: 24px; background: var(--blue); border-radius: 0 0 4px 4px; }
dialog { width: min(100%, 700px); max-width: 100%; max-height: 100dvh; margin: auto; border: 0; border-radius: 12px; padding: 0; background: #fff; color: var(--ink); }
dialog::backdrop { background: #111827DD; }
.magnifier { display: grid; gap: 18px; min-width: 0; padding: 0 12px 22px; overflow: auto; }
.magnifier button { display: flex; align-items: center; justify-self: start; min-height: 56px; padding-right: 25px; }
.magnifier img { width: 100%; max-height: 70dvh; object-fit: contain; }
.magnifier strong { font: 700 clamp(34px, 14vw, 78px)/1.25 Consolas,monospace; text-align: center; }
.magnifier em { color: var(--blue); font-style: normal; }
.magnifier p { text-align: center; }
@container (min-width: 640px) {
  .body { padding: 28px; max-width: 560px; margin: auto; }
  .body.landing { grid-template-columns: 1.05fr 1fr; max-width: none; }
  .body.landing .message { grid-column: 1/-1; }
  .product { min-height: 414px; border-right: 1px solid var(--border); }
  .identity { max-width: none; padding: 24px; display: flex; flex-direction: row; justify-content: space-between; }
  .identity h1 { display: flex; gap: 10px; align-items: center; }
  .identity strong { font-size: 29px; margin: 0; }
  .hero { inset: 60px 0 0; width: 100%; }
  .hero img { max-height: 300px; }
  .directory { padding: 26px 28px; align-content: center; }
}
@container (max-width: 354px) {
  .body:not(.landing) { padding-inline: 12px; padding-top: 14px; }
  .toolbar { padding: 6px 10px; }
  .toolbar button { min-height: 36px; }
  .primary .toolbar { padding-inline: 18px; }
  .progressline { gap: 6px; }
  .progressline span:first-child::after { width: 16px; margin-left: 0; }
  h1 { font-size: 19px; }
  .product { min-height: 173px; }
  .identity { padding: 25px 0 10px 14px; }
  .identity h1 { font-size: 16px; }
  .identity strong { font-size: 37px; }
  .hero img { max-height: 148px; transform: translateY(-10px); }
  .directory { padding: 12px 11px 15px; }
  .row { font-size: 15px; padding: 12px 11px; gap: 9px; }
  .row small { font-size: 12px; }
  .row i { width: 32px; height: 32px; }
}
.ask-footer { position:sticky; bottom:0; z-index:2; }
.task-page { display:flex; flex-direction:column; min-height:100dvh; }
.task-page .body { flex:1; width:100%; align-content:start; }
.edition .body:not(.landing) { padding:15px 16px 18px; gap:14px; }
.edition .directory { padding:14px 16px 18px; gap:11px; }
.edition .hero img { max-height:157px; transform:none; }
.edition .hero span { bottom:4px; right:16px; font-size:11px; padding:4px 8px; color:var(--muted); }
.edition .identity { gap:5px; }
.edition .identity strong { font-size:37px; letter-spacing:-1.4px; margin-bottom:5px; }
.edition .identity h1 { font-size:17px; }
.edition .identity button { min-height:27px; font-size:12px; }
.edition .product { min-height:157px; }
@container (max-width:355px) {
  .edition .product { min-height:133px; }
  .edition .hero img { max-height:130px; }
  .edition .identity strong { font-size:31px; }
  .edition .directory,.edition .body:not(.landing) { padding:12px; gap:12px; }
}
@media (max-height: 520px) { nav { position: static; } }
</style>
