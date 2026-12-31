<template>
  <section ref="root" class="lookup" :class="{ trial, primary, edition:!!directory, 'task-page':taskPage }" :aria-busy="locked">
    <header class="toolbar">
      <strong v-if="primary" class="brand">
        <svg v-if="lookup" viewBox="0 0 24 28" width="24" height="28" aria-hidden="true" fill="#2563EB">
          <path d="M12 1 4 11c5-5 9 3 15-1ZM2 14c6-5 11 5 19-1l1 4c-7 7-14-5-19 2 8-3 9 7 19 0A10.5 10.5 0 0 1 2 14"/>
        </svg>
        <GuideIcon v-else name="guide" :size="21" />
        <span class="brand-text">{{ brandName }}</span><small v-if="page !== 'guide' && reason !== 'wrong_model'">{{ snapshot.model_code }}</small>
      </strong>
      <template v-else>
        <button class="back" :disabled="locked" @click="back"><GuideIcon name="back" :size="16" />{{ gText('返回', 'Back') }}</button>
        <strong>{{ pageTitle }}</strong>
      </template>
      <div class="toolbar-actions">
        <button v-if="!trial && primary" type="button" class="lang-btn" :aria-label="gText('Switch to English', '切换中文')" @click="switchLang">
          {{ isGuideEn ? '中' : 'EN' }}
        </button>
        <button v-if="page !== 'contact'" class="support" :disabled="locked"
          @click="talking && conversation ? conversation.handoff() : contact('help')"><GuideIcon name="support" :size="16" />{{ gText('找客服', 'Support') }}</button>
        <button v-else class="support" :disabled="locked" @click="home()"><GuideIcon name="guide" :size="16" />{{ gText('指南', 'Guide') }}</button>
      </div>
    </header>

    <div class="body" :class="{ landing: page === 'guide' && !risk }">
      <p v-if="error || notice" class="message" role="alert">{{ error || notice }}</p>

      <template v-if="risk && page !== 'contact'">
        <h1>{{ gText('请先停止操作', 'Stop Immediately') }}</h1>
        <p>{{ gText('刚才描述了异常情况，暂时不要继续按指南操作。', 'An abnormal or unsafe condition was described. Do not continue following the guide.') }}</p>
        <template v-if="correctingRisk">
          <p>{{ gText('仅在刚才描述有误，现场确实没有异常时继续。', 'Only continue if your description was a mistake and no hazard exists.') }}</p>
          <button class="row" @click="clearRisk">{{ gText('确认是我描述错了', 'Confirm I mistyped') }}</button>
          <button class="link" @click="correctingRisk = false">{{ gText('保留提示', 'Keep warning') }}</button>
        </template>
        <button v-else class="link" @click="correctingRisk = true">{{ gText('刚才描述有误', 'I described it wrong') }}</button>
        <button class="main" @click="contact('risk')">{{ gText('联系购买店铺', 'Contact Store') }}</button>
      </template>

      <template v-else-if="page === 'guide'">
        <article class="product" :class="{ 'no-photo': !(hero && photo(hero)) }">
          <div class="identity">
            <div class="identity-text">
              <strong>{{ snapshot.model_code }}</strong>
              <h1>{{ displayName }}</h1>
            </div>
            <button class="link wrong-model-btn" :disabled="locked" @click="contact('wrong_model')">{{ gText('型号不符', 'Wrong model') }}<GuideIcon name="next" :size="13" /></button>
          </div>
          <button v-if="hero && photo(hero)" class="hero" :disabled="locked" @click="openDiagram">
            <img :src="photo(hero)" :alt="hero.label"/>
            <span><GuideIcon name="zoom" :size="14" />{{ directory ? gText('看图解', 'Diagram') : gText('面板图解', 'Panel Diagram') }}</span>
          </button>
          <p v-else-if="hero && !failed(hero)" class="hero blank">{{ gText('正在加载图示…', 'Loading diagram…') }}</p>
          <p v-else class="hero blank">{{ gText('暂无可用实物图', 'No product photo') }}<br/>{{ gText('请核对产品型号', 'Check model code') }}</p>
        </article>
        <div class="directory">
          <slot name="bookmark" />
          <button v-if="draft !== null && !trial" class="link" @click="resumeContact">{{ gText('继续编辑给客服的话', 'Resume support message') }}</button>
          <GuideMenu v-if="directory" :snapshot="snapshot" :busy="locked" :examples="examples"
            @open-category="openCategory" @shortcut="shortcut" @contact="contact('help')" @ask="startQuestion" @photo="startQuestion('',true)"/>
          <h2 v-else-if="available || legacyTasks.length || showScope">{{ gText('常用指南', 'Common Guides') }}</h2>
          <p v-else class="state-line">{{ gText('当前入口暂无可用的指南，请向购买店铺核实。', 'No guide is available for this entry. Please contact the store.') }}</p>
          <div v-if="!directory || legacyTasks.length || showScope" class="surface menu">
            <template v-if="!directory && available">
              <button class="row entry" :disabled="locked" @click="begin('lookup')">
                <i><GuideIcon name="filter" /></i><span><b>{{ lookup?.title }}</b><small>{{ gText('准备购买，先看哪款适用', 'Check which variant fits') }}</small></span><GuideIcon name="arrow" />
              </button>
              <button class="row" :disabled="locked" @click="begin('box')">
                <i><GuideIcon name="box" /></i><span><b>{{ gText('核对手里的包装', 'Check Your Box') }}</b><small>{{ gText('看外盒，不用拆封', 'Check before unsealing') }}</small></span><GuideIcon name="next" />
              </button>
              <button class="row" :disabled="locked" @click="openLight">
                <i><GuideIcon name="bulb" /></i><span><b>{{ gText('换过了，提示还亮', 'Light Still On') }}</b><small>{{ gText('看提示，或请客服继续处理', 'Check status or contact support') }}</small></span><GuideIcon name="next" />
              </button>
            </template>
            <p v-else-if="!directory && lookup" class="blank">{{ gText('暂时无法确认耗材适配，请先保持原包装，联系店铺核实。', 'Compatibility unavailable. Keep packaging sealed and contact the store.') }}</p>
            <template v-if="!trial">
              <button v-for="task in legacyTasks" :key="task.item_id" class="row" :disabled="locked"
                @click="emit('start-task', task)">
                <i><GuideIcon name="tool" /></i><span><b>{{ task.payload.title }}</b><small v-if="task.payload.goal">{{ task.payload.goal }}</small></span><GuideIcon name="next" />
              </button>
              <button v-if="showScope" class="row" :disabled="locked" @click="emit('open-scope')">
                <i><GuideIcon name="switch" /></i><span>{{ switchLabel }}</span><GuideIcon name="next" />
              </button>
            </template>
            <button v-if="!available && !snapshot.tasks.length && !showScope" class="main" @click="contact('help')">{{ gText('联系店铺核实', 'Contact Store') }}</button>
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
        <button v-if="frame.phase === 'step' && activeTarget.kind === 'action'" class="link" :disabled="locked" @click="bookmark">{{ gText('稍后继续', 'Save & continue later') }}</button>
      </template>
      <GuideLing v-else-if="talking && request" ref="conversation" :snapshot="snapshot" :verify="verifyConversation" :request="request"
        :seed="seed" :context="talkContext" :suggestion="suggestion" :target="contextTarget" :step="contextStep"
        :examples="examples" :start-photo="photoFirst" @title="talkTitle=$event" @close="closeTalk"
        @target="openTarget($event)" @open-category="openCategory($event)" @open-parts="selectTab('parts')"
        @open-service="selectTab('service')" @open-diagram="openDiagram()" @home="home" @manual="manualLookup" @danger="stop"
        @changed="clearDraft" @handoff="requestHelp"/>
      <template v-else-if="page === 'choose' || page === 'light' || page === 'diagram'">
        <button v-if="device && photo(device)" class="surface exhibit" :disabled="locked" @click="showZoom(device)">
          <img :src="photo(device)" :alt="gText('机身面板位置图', 'Panel location')"/>
          <span>{{ page === 'light' ? snapshot.model_code + gText(' · 机身面板', ' · Panel') : gText('找到机身上与图中对应的面板', 'Find the matching panel on your device') }}</span>
        </button>
        <template v-if="page === 'light'">
          <div class="heading"><h1>{{ gText('换完后，检查过提示吗？', 'Checked the indicator after replacement?') }}</h1><p>{{ gText('已经查过就不用再做一遍。', 'No need to repeat if already checked.') }}</p></div>
          <div class="surface">
            <button class="row" :disabled="locked" @click="contact('failed')"><i><GuideIcon name="support" /></i><span><b>{{ gText('查过了，还是亮', 'Checked, still on') }}</b><small>{{ gText('直接联系店铺', 'Contact store') }}</small></span><GuideIcon name="next" /></button>
            <button class="row" :disabled="locked" @click="contact('not_checked')"><i><GuideIcon name="zoom" /></i><span><b>{{ gText('还没有查过', 'Not checked yet') }}</b><small>{{ gText('向店铺核实检查方式', 'Ask store how to check') }}</small></span><GuideIcon name="next" /></button>
          </div>
          <button class="link" :disabled="locked" @click="contact('not_sure')">{{ gText('我说不准，想请客服帮忙', 'Unsure — ask support') }}</button>
        </template>
        <template v-else>
          <div v-if="page === 'choose'" class="progressline">
            <span class="here"><i>1</i>{{ gText('选面板', 'Panel') }}</span><span><i>2</i>{{ intent === 'box' ? gText('核对外盒', 'Check Box') : gText('看型号', 'Model') }}</span>
          </div>
          <div class="heading">
            <h1>{{ page === 'choose' ? lookup?.prompt || gText('你的面板和哪张图一样？', 'Which panel matches yours?') : gText('找准面板标记', 'Locate panel marking') }}</h1>
            <p>{{ page === 'choose' ? gText('请对照实物，别只看机身型号。', 'Compare with the physical panel, not just model code.') : gText('标记用来区分款式，不能用来判断耗材是否到期。', 'Markings identify variant only, not part lifespan.') }}</p>
          </div>
          <div class="surface">
            <article v-for="panel in panels" :key="panel.variant" class="panel">
              <button v-if="photo(panel)" class="preview" :aria-label="gText('放大', 'Zoom ') + panel.label"
                :disabled="locked" @click="showZoom(panel)">
                <img :src="photo(panel)" :alt="panel.label" />
              </button>
              <button v-else-if="failed(panel)" class="blank" @click="retry">{{ gText('图片未加载，重试', 'Failed — retry') }}</button>
              <span v-else class="blank">{{ gText('加载中…', 'Loading…') }}</span>
              <button class="row" :disabled="locked || !photo(panel)" @click="page === 'choose' ? choose(panel) : showZoom(panel)">
                <span><b>{{ panel.label }}</b><small>{{ page === 'choose' ? gText('点击图片放大对照', 'Tap image to zoom') : gText('放大查看', 'Zoom in') }}</small></span><GuideIcon name="next" />
              </button>
            </article>
          </div>
          <button v-if="page === 'diagram'" class="main" @click="begin('lookup')">{{ lookup?.title }}</button>
          <button class="row secondary" :disabled="locked" @click="contact('unknown')">{{ gText('都不像，或看不清', 'None match / unclear') }}</button>
        </template>
      </template>

      <template v-else-if="(page === 'answer' || page === 'compare' || page === 'checked') && selected && answer">
        <button class="marking surface" :aria-label="gText('放大包装标记', 'Zoom box marking')" :disabled="locked" @click="showZoom('marking')">
          <PackageMark :marking="answer.marking" />
          <span><GuideIcon name="search" :size="14" />{{ gText('放大包装标记', 'Zoom box marking') }}</span>
        </button>
        <div v-if="page !== 'checked'" class="progressline">
          <span class="past"><i><GuideIcon name="check" :size="13" /></i>{{ gText('选面板', 'Panel') }}</span>
          <span class="here"><i>2</i>{{ page === 'answer' ? gText('看型号', 'Model') : gText('核对外盒', 'Check Box') }}</span>
        </div>
        <template v-if="page === 'answer'">
          <h1>{{ gText('适配的完整标记', 'Compatible Full Marking') }}</h1>
          <div class="partmark"><strong><bdi>{{ answer.marking }}</bdi></strong><span>{{ panelName }}</span></div>
          <p class="state-line">{{ gText('请核对包装上的完整标记。', 'Verify the full marking on the box. ') }}{{ answer.professional ? gText('这款需要专业人员更换，请联系原店铺。', 'Professional replacement required — contact store.') : gText('更换方式请向店铺核实。', 'Confirm replacement steps with the store.') }}</p>
          <button class="main" :disabled="locked" @click="compare">{{ gText('我有外盒，继续核对', 'I have the box — verify') }}</button>
          <button class="link" :disabled="locked" @click="reselect"><GuideIcon name="switch" :size="16" />{{ gText('面板选错了，重新选', 'Wrong panel — reselect') }}</button>
          <button class="link" :disabled="locked" @click="home()">{{ gText('查完了，返回指南', 'Done — back to guide') }}</button>
        </template>
        <template v-else-if="page === 'compare'">
          <div class="heading"><h1>{{ gText(`外盒上写的是 ${answer.marking} 吗？`, `Does the box read ${answer.marking}?`) }}</h1><p>{{ panelName }} · {{ gText('请核对完整标记，先别拆封。', 'Check full marking before opening.') }}</p></div>
          <div class="surface">
            <button class="row" :disabled="locked" @click="confirmBox"><i><GuideIcon name="check" /></i><span>{{ gText('完整标记一致', 'Exact match') }}</span><GuideIcon name="next" /></button>
            <button class="row" :disabled="locked" @click="contact('different')"><i><GuideIcon name="switch" /></i><span>{{ gText('不一样', 'Different') }}</span><GuideIcon name="next" /></button>
            <button class="row" :disabled="locked" @click="contact('unreadable')"><i><GuideIcon name="help" /></i><span>{{ gText('看不清，想请店铺核实', 'Unclear — ask store') }}</span><GuideIcon name="next" /></button>
          </div>
          <button class="link" :disabled="locked" @click="reselect"><GuideIcon name="switch" :size="16" />{{ gText('面板选错了，重新选', 'Wrong panel — reselect') }}</button>
        </template>
        <template v-else>
          <div class="heading"><h1>{{ gText('包装标记相符', 'Box Marking Matches') }}</h1><p>{{ selected.label }} → {{ answer.marking }}</p></div>
          <p class="state-line">{{ answer.professional ? gText('这款由专业人员更换。', 'Professional replacement required.') : gText('更换前，请联系店铺核实操作方式。', 'Verify replacement steps with the store first.') }}</p>
          <button class="main" @click="contact('service')">{{ gText('查看联系方法', 'View contact options') }}</button>
          <button class="link" @click="home()">{{ gText('返回指南', 'Back to guide') }}</button>
        </template>
      </template>

      <template v-else-if="page === 'parts'">
        <div class="heading"><h1>{{ gText('核对随箱物品', 'Verify Box Items') }}</h1></div>
        <p v-if="!hasListedParts">{{ gText('暂未列出随箱清单', 'No box checklist listed') }}</p>
        <div class="surface">
          <button v-for="name in partNames" :key="name" class="row" :disabled="locked" @click="choosePart(name)">
            <i :class="{ 'part-accent': name !== OTHER_PART_KEY }"><GuideIcon :name="name === OTHER_PART_KEY ? 'help' : 'box'" /></i>
            <span>{{ partDisplayName(name) }}<small v-if="partLocations.get(name)">{{ partLocations.get(name) }}</small></span><GuideIcon name="next" />
          </button>
        </div>
        <slot v-if="!trial && !risk" name="claim"/>
        <p v-if="restricted" class="state-line">{{ gText('补件请在亚马逊原订单联系卖家。', 'Request parts via your Amazon order messages.') }}</p>
        <p v-else-if="snapshot.support_contact?.phone" class="state-line">{{ gText('官方支持：', 'Official Support: ') }}{{ snapshot.support_contact.phone }}</p>
        <button class="link inline" @click="contact('help')">{{ gText('联系店铺核实', 'Contact store to verify') }}</button>
      </template>
      <template v-else-if="page === 'reason'">
        <span class="eyebrow">{{ partDisplayName(part) }}</span>
        <h1>{{ gText('遇到了什么情况？', 'What happened?') }}</h1>
        <p v-if="partLocations.get(part)">{{ partLocations.get(part) }}</p>
        <div class="surface">
          <button v-for="item in partReasons" :key="item.zh" class="row"
            :disabled="locked" @click="contact('parts', gText(partDisplayName(part) + '：' + item.zh + '。请帮我核实。', partDisplayName(part) + ': ' + item.en + '. Please help verify.'))">
            <span>{{ gText(item.zh, item.en) }}</span><GuideIcon name="next" />
          </button>
        </div>
      </template>

      <template v-else-if="page === 'service'">
        <GuideServiceHub
          :snapshot="snapshot"
          :restricted="restricted"
          :trial="trial"
          :show-scope="Boolean(showScope)"
          :has-context="Boolean(contactContext)"
          :locked="Boolean(locked)"
          :brand="brandName"
          :product-name="displayName"
          :hero-url="hero && photo(hero) ? photo(hero) : ''"
          @open-contact="contact('help')"
          @wrong-model="contact('wrong_model')"
          @open-scope="emit('open-scope')"
        >
          <template #progress>
            <slot name="service-progress" />
          </template>
        </GuideServiceHub>
      </template>
      <template v-else-if="page === 'contact'">
        <div class="heading">
          <h1>{{ risk ? gText('请先停止操作', 'Stop Immediately') : reason === 'wrong_model' ? gText('请店铺协助认款', 'Ask Store to Identify Model') : gText('回原订单找客服', 'Contact Seller via Order') }}</h1>
          <p v-if="risk">{{ gText('请停止操作，联系专业人员。', 'Stop using and contact a qualified professional.') }}</p>
          <p v-else-if="reason === 'different' || reason === 'unreadable' || draftMismatch">{{ gText('请保留现有包装，让店铺核对标记。', 'Keep the original box so the store can verify the marking.') }}</p>
          <p v-else-if="reason === 'failed' || failedId">{{ gText('不用重复检查，直接把情况告诉客服。', 'No need to repeat checks — share this with support.') }}</p>
          <p v-else>{{ gText('在购买平台打开订单，进入与卖家的会话。', 'Open your order on the platform and message the seller.') }}</p>
        </div>
        <GuideContact
          :brand="brandName"
          :model="reason === 'wrong_model' ? '' : snapshot.model_code"
          :model-value="draft ?? ''"
          :trial="trial"
          :restricted="restricted"
          :failed="reason === 'failed' || !!failedId"
          :support="snapshot.support_contact"
          :observation="observation"
          :verify="check"
          :context="contactContext"
          @correct="failedId ? correctFailure() : correct()"
          @update:model-value="draft = $event"
        >
          <template v-if="risk">
            <template v-if="correctingRisk">
              <p>{{ gText('仅在刚才描述有误，现场确实没有异常时继续。', 'Only continue if your description was a mistake and no hazard exists.') }}</p>
              <button class="row" @click="clearRisk">{{ gText('确认是我描述错了', 'Confirm I mistyped') }}</button>
              <button class="link" @click="correctingRisk = false">{{ gText('保留提示', 'Keep warning') }}</button>
            </template>
            <button v-else class="link" @click="correctingRisk = true">{{ gText('刚才描述有误', 'I described it wrong') }}</button>
          </template>
        </GuideContact>
      </template>
      <template v-else>
        <h1>{{ gText('需要重新核对', 'Verification Required') }}</h1>
        <p>{{ gText('这条指导暂时不可用，请回到指南重新选择。', 'This guide item is unavailable. Return to the guide menu.') }}</p>
        <button class="main" @click="home()">{{ gText('返回指南', 'Back to Guide') }}</button>
      </template>
    </div>

    <GuideAskBar v-if="!risk && (taskPage || (page === 'parts' && targets.some(t => t.ai_citable))) && (page !== 'task' || activeTarget?.ai_citable === true)" class="ask-footer" :title="pageTitle" :question="helpPrompt"
      :busy="locked" @ask="startQuestion()"/>
    <nav v-if="primary && !trial && !risk && (targets.length || available || legacyTasks.length || showScope)" :aria-label="gText('产品服务', 'Product navigation')">
      <button v-for="tab in tabs" :key="tab.name" :aria-current="page === tab.name ? 'page' : undefined"
        :disabled="locked" @click="selectTab(tab.name)"><GuideIcon :name="tab.icon" />{{ tab.label }}</button>
    </nav>

    <dialog ref="dialog" :aria-label="gText('放大查看', 'Zoom view')" @cancel.prevent="back" @keydown.esc.stop.prevent="back">
      <div class="magnifier" v-if="zoom">
        <button :aria-label="gText('关闭放大图', 'Close zoom')" @click="back"><GuideIcon name="back" />{{ gText('返回', 'Back') }}</button>
        <template v-if="zoom === 'marking' && answer">
          <PackageMark :marking="answer.marking" />
          <strong><bdi>{{ answer.marking }}</bdi></strong>
          <p>{{ gText('请逐位核对外盒标记。', 'Check every character on the box.') }}</p>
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
import GuideServiceHub from './GuideServiceHub.vue'
import PackageMark from './PackageMark.vue'
import GuideIcon from './GuideIcon.vue'
import { isGuideHazard } from './guideSafety'
import { usePanelPictures } from './usePanelPictures'
import {
  getScopeDimensionLabel, lookupObservation, lookupSummary, needsScopeSelection, preassembled,
  categoryNames, getCategoryName, type GuideTarget, type GuideStep, type GuideQuestion, type GuideReply, type GuideCategory, type GuideReference,
  type GuidePhase, type GuideOutcome, type VerifyTarget, type GuidePanel, type LookupAction, type LookupReason, type SharedKnowledgeItem, type SharedTaskSnapshot,
} from './taskRunnerModel'
import { gText, isGuideEn, toggleGuideUiLang } from './guideI18n'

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
  'switch-lang': [lang: 'zh' | 'en']
}>()

const tabs = computed(() => [
  { name: 'guide', icon: 'guide', label: gText('指南', 'Guide') },
  { name: 'ai', icon: 'chat', label: gText('AI助手', 'AI') },
  { name: 'parts', icon: 'box', label: gText('补件', 'Parts') },
  { name: 'service', icon: 'support', label: gText('服务', 'Service') },
] as const)
type Tab = 'guide' | 'ai' | 'parts' | 'service'
const tabNames: readonly Tab[] = ['guide', 'ai', 'parts', 'service']
function switchLang() {
  const next = toggleGuideUiLang()
  emit('switch-lang', next)
}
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
  if (page.value === 'care') return gText('保养前要注意什么？', 'What to note before care?')
  if (page.value === 'parts') return gText('找不到随箱物品怎么办？', 'Missing something in the box?')
  if (page.value === 'category' && category.value === 'fault') return gText('说说你看到的现象', 'Describe the issue')
  if (page.value !== 'task') return gText('说说你想了解的情况', 'Ask a question')
  if (selectedStep.value?.help_question) return selectedStep.value.help_question
  if (activeTarget.value?.kind === 'diagram') return gText('这里指什么？', 'What does this show?')
  if (activeTarget.value?.kind === 'professional') return gText('这一步指什么？', 'What is this step?')
  return gText('这一步怎么做？', 'How to do this step?')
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
    if (ids.includes(task.item_id)) failedTasks.set(task.item_id, gText('「' + task.title + '」，我按说明试过，仍未解决。', `I tried "${task.title}" per the guide, still unresolved.`))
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
    const note = gText('「' + current.title + '」，我按说明试过，' + (current.failure || '仍未解决') + '。', `I tried "${current.title}" per the guide. ${current.failure || 'Still unresolved.'}`)
    return requestHelp(note, false, current.item_id)
  }
  if (result === 'uncertain') return requestHelp(gText('「' + current.title + '」的结果还不能确认，请帮我核实。', `I cannot confirm the result of "${current.title}". Please help verify.`))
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
    draft.value = note || gText('请帮我核实一下。', 'Please help verify this.')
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
  ? { variant: '', label: gText('产品实物图', 'Product photo'), photo_url: deviceUrl.value } : null)
const { photo, failed, retry } = usePanelPictures(
  () => device.value ? [device.value, ...panels.value] : panels.value,
  trial, props.loadPrivateImage,
)
const hero = computed(() => device.value || panels.value.find(p => photo(p)) || panels.value[0])
const uiLocaleKey = computed(() => isGuideEn.value ? 'en' : 'zh')
const displayName = computed(() => {
  const localized = props.snapshot.product_name_i18n?.[uiLocaleKey.value]?.trim()
  if (localized && localized !== props.snapshot.model_code) return localized
  const title = directory.value?.product_name || lookup.value?.product_name || (restricted.value ? '' : props.productName)
  return title && title !== props.snapshot.model_code ? title : gText('产品指南', 'Product Guide')
})
const restricted = computed(() => props.snapshot.locked_channel === 'AMAZON_PURE_SUPPORT')
const brandName = computed(() => {
  const localized = props.snapshot.brand_i18n?.[uiLocaleKey.value]?.trim()
  if (localized) return localized
  return directory.value?.brand || lookup.value?.brand || props.brand || gText('产品指南', 'Product Guide')
})
const showScope = computed(() => props.canSwitchScope || (
  needsScopeSelection(props.snapshot) && (!available.value || props.snapshot.has_scoped_tasks)
))
const switchLabel = computed(() => props.canSwitchScope
  ? gText('重新核对款式', 'Re-check variant')
  : gText('按' + getScopeDimensionLabel(props.snapshot.scope_dimension) + '查看其他指导', 'Switch ' + getScopeDimensionLabel(props.snapshot.scope_dimension)))
const initialRisk = (() => {
  if (trial) return false
  try { return sessionStorage.getItem(originKey) === 'stop' } catch { return false }
})()
const initialTab = !trial && !initialRisk && (targets.value.length || available.value || legacyTasks.value.length || showScope.value) && tabNames.includes(props.target as Tab)
  ? (props.target as Page)
  : (props.target === 'lookup' && available.value ? 'choose' : 'guide')
const page = ref<Page>(initialTab)
const pageTitle = computed(() => ({
  parts: gText('核对随箱物品', 'Verify Box Items'),
  task: frame.value.phase === 'result' ? gText('核对结果', 'Check Result') : activeTarget.value?.title,
  category: category.value ? getCategoryName(category.value) : '',
  care: gText('日常保养', 'Daily Care'),
  ai: talkTitle.value, talk: talkTitle.value || gText('问小灵', 'Ask Ling'),
  choose: intent.value === 'lookup' ? lookup.value?.title : gText('核对手里的包装', 'Check Box'),
  answer: gText('适配结果', 'Compatibility'), compare: gText('确认包装', 'Confirm Box'), checked: gText('核对结果', 'Check Result'), light: gText('换后提示仍亮', 'Light Still On'),
  contact: gText('联系店铺', 'Contact Store'), diagram: gText('面板图解', 'Diagram'), reason: gText('核对物品', 'Verify Item'),
} as Partial<Record<Page, string>>)[page.value] || props.snapshot.model_code)
const primary = computed(() => tabNames.includes(page.value as Tab) && !(page.value === 'ai' && talkTitle.value))
const intent = ref<'lookup' | 'box'>('lookup')
const selected = ref<GuidePanel>()
const panelName = computed(() => isGuideEn.value ? selected.value?.label : selected.value?.label.replace(/款?$/, '款'))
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
  if (!request || trial || risk.value || reason.value === 'wrong_model' || reason.value === 'unknown') return
  const ref = draftRef.value ?? (page.value === 'service' ? currentReference() : null)
  if (!ref) return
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
    const place = preassembled(item) ? gText('已预装，请在组件上核对', 'Pre-assembled — check on unit') : item.location || ''
    // 同名物品存在不同位置时，只展示名称，避免替用户猜测包装。
    if (!locations.has(item.title)) locations.set(item.title, place)
    else if (locations.get(item.title) !== place) locations.set(item.title, '')
  }
  return locations
})
const OTHER_PART_KEY = '__other_part__'
const partReasons = [
  { zh: '没有找到', en: 'Missing' },
  { zh: '收到时有损坏', en: 'Arrived damaged' },
  { zh: '只想核实清单', en: 'Just checking list' },
]
function partDisplayName(name: string): string {
  return name === OTHER_PART_KEY ? gText('其他补件 / 不在清单里', 'Other / Not Listed') : name
}
const listedPartNames = computed(() => {
  const names = Object.values(props.snapshot.items)
    .filter(item => ['box_item', 'pack_line'].includes(item.item_kind))
    .map(item => item.payload.name).filter((v): v is string => typeof v === 'string' && !!v)
  const listed = targets.value.filter(t => t.kind === 'checklist').flatMap(t => t.steps.map(s => s.title))
  // 兼容在“说明书”下以参考项发布的「开箱清单 / 随箱清单 / Box Contents」
  const refChecklist = targets.value
    .filter(t => t.kind !== 'checklist' && /^(开箱清单|随箱清单|box contents|in the box|packing list)$/i.test(t.title.trim()))
    .flatMap(t => (t.summary || '').split(/[、,，]/).map(s => s.trim()).filter(Boolean))
  return Array.from(new Set([...listed, ...names, ...refChecklist]))
})
const hasListedParts = computed(() => listedPartNames.value.length > 0)
const partNames = computed(() => [...listedPartNames.value, OTHER_PART_KEY])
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
      error.value = gText('这款面板的适配信息暂时无法核实，请联系店铺。', 'Compatibility for this panel is unavailable. Please contact the store.')
      return null
    }
    return data
  } catch {
    error.value = gText('暂时无法核实这条信息，请稍后重试或联系店铺。', 'Unable to verify right now. Please retry or contact the store.')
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
      || (type === 'risk' ? gText('可能有异常情况，需要专业人员协助。', 'Abnormal condition detected — professional help needed.') : gText('请帮我核实一下。', 'Please help verify this.'))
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
defineExpose({
  onBack,
  resume,
  variant: activeVariant,
  currentTab: (): Tab => (tabNames.includes(page.value as Tab) ? (page.value as Tab) : 'guide'),
})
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
.lookup :deep(button:focus:not(:focus-visible)) { outline: none; }
.lookup :deep(button:focus-visible), .lookup :deep(textarea:focus-visible) { outline: 2px solid var(--blue); outline-offset: -3px; }
.lookup :deep(h1:focus), .lookup :deep(h1:focus-visible) { outline: none; }
.toolbar { display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 4px; background: #fff; padding: 7px 18px; border-bottom: 1px solid var(--border); position: sticky; top: 0; z-index: 3; }
.primary .toolbar { display: flex; gap: 8px; justify-content: space-between; padding: 8px 14px; }
.toolbar strong { font-size: 15px; font-weight: 650; }
.toolbar .brand { display: flex; align-items: center; gap: 5px; font-size: 15px; font-weight: 650; letter-spacing: 0.2px; min-width: 0; flex: 1; }
.brand .brand-text { min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
.toolbar-actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
.toolbar .lang-btn { display: inline-flex; align-items: center; justify-content: center; width: auto; min-width: 34px; height: 34px; min-height: 34px; padding: 0 10px; border-radius: 999px; border: 1px solid var(--border); background: #F8FAFC; color: #374151; font-size: 12px; font-weight: 600; line-height: 1; flex-shrink: 0; }
.toolbar .lang-btn:active { background: #EEF2F7; }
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
.row i.part-accent { background: #EFF6FF; color: #2563EB; }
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
.brand small { border-left: 1px solid var(--border); padding-left: 8px; margin-left: 4px; font-size: 12px; letter-spacing: 0; color: var(--muted); flex-shrink: 0; white-space: nowrap; }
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
  .product.no-photo { min-height: 220px; }
  .identity { max-width: none; padding: 24px; display: flex; flex-direction: row; align-items: flex-start; justify-content: space-between; gap: 16px; }
  .identity-text { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
  .identity h1 { display: block; font-size: 16px; font-weight: 500; color: var(--muted); line-height: 1.45; margin: 0; overflow-wrap: break-word; }
  .identity strong { font-size: 28px; line-height: 1.15; letter-spacing: -0.02em; margin: 0; white-space: nowrap; word-break: keep-all; }
  .identity .wrong-model-btn { white-space: nowrap; flex-shrink: 0; align-self: flex-start; }
  .hero { inset: 96px 0 0; width: 100%; }
  .product.no-photo .hero { inset: 88px 0 0; }
  .hero img { max-height: 290px; }
  .directory { padding: 26px 28px; align-content: center; }
}
@container (max-width: 354px) {
  .body:not(.landing) { padding-inline: 12px; padding-top: 14px; }
  .toolbar { padding: 6px 10px; }
  .toolbar button { min-height: 36px; }
  .primary .toolbar { padding-inline: 12px; gap: 6px; }
  .toolbar .brand { font-size: 14px; letter-spacing: 0.2px; }
  .primary .support { padding: 4px 9px; gap: 4px; min-height: 32px; font-size: 12px; }
  .toolbar .lang-btn { min-width: 30px; min-height: 30px; height: 30px; padding: 0 8px; font-size: 11.5px; }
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
