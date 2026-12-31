<template>
  <section class="desk" :class="{ compact }">
    <header>
      <h1>{{ ticket }}<template v-if="compact"> · {{ currentCode }}</template></h1>
      <button class="link" @click="next"><ArrowRightLeft :size="15" /> {{ loc.bi('开始下一单', 'Next Case') }}</button>
    </header>
    <div v-if="!products.length" class="sheet empty" role="status">
      <p>{{ error || (busy ? loc.bi('正在读取本店指南…', 'Loading guides…') : loc.bi('本店尚无正式指南，请在原会话核实产品与需求。', 'No published guides yet. Verify in the original order chat.')) }}</p>
      <button class="link" @click="init">{{ loc.bi('重新读取', 'Reload') }}</button>
    </div>
    <template v-else>
      <div v-if="risk" class="sheet empty" role="alert">
        <strong>{{ loc.bi('请先停止操作，远离异常物品，联系专业人员处理。请勿继续尝试。', 'Stop immediately, keep away, and escalate to a qualified professional.') }}</strong>
        <p>{{ loc.bi('已停止本单指导。请在原会话转交专业人员。', 'Guidance stopped for this case. Escalate in the original chat.') }}</p>
      </div>
      <div v-else-if="!scope || !catalog" class="sheet empty">
        <label>{{ loc.bi('买家原指南', 'Buyer Guide Context') }}
          <textarea class="field" rows="3" v-model="handoff" maxlength="2400" :disabled="busy"
            :placeholder="loc.bi('粘贴买家复制的【指南上下文】一行', 'Paste the buyer’s guide context line')" autocomplete="off" spellcheck="false"/>
        </label>
        <small>{{ loc.bi('请买家在原指南的求助页勾选附带指南信息。只核对该行，不提交会话原文。', 'Ask the buyer to check “Attach guide info” on the Support screen. Only that line is verified.') }}</small>
        <button class="primary" :disabled="busy || !handoff.trim()" @click="acceptScope">{{ busy ? loc.bi('正在核对…', 'Verifying…') : loc.bi('核对原指南', 'Verify Guide') }}</button>
        <p v-if="error" class="warn" role="alert">{{ error }}</p>
        <p>{{ loc.bi('没有指南信息时，请买家从原二维码重新打开指南，核对款式后进入「找客服」，勾选「附上当前指南信息」再复制摘要。无法取得时请在原会话转交负责人核实。', 'If missing, ask the buyer to reopen the QR guide, tap Support, check “Attach guide info”, and copy the summary.') }}</p>
        <button v-if="error" type="button" class="link" :disabled="busy" @click="init">{{ loc.bi('刷新本店机型，重新核对', 'Refresh models & retry') }}</button>
      </div>
      <template v-else>
      <div v-if="!compact || scope.task_ref || scopeSummary" class="band context">
        <strong>{{ currentCode }} · {{ loc.bi(`第 ${catalog.release_no} 版`, `v${catalog.release_no}`) }}</strong>
        <span>{{ scopeSummary || loc.bi('已核对原指南', 'Original guide verified') }}</span>
        <small v-if="scope.task_ref">{{ loc.bi('当前目标 · ', 'Target · ') }}{{ catalog.targets[0]?.title }}{{ scope.step_id ? loc.bi(' · 已定位到步骤', ' · Step pinned') : '' }}</small>
        <button class="link" @click="next">{{ loc.bi('换一份指南', 'Switch Guide') }}</button>
      </div>
      <div class="band" v-if="!assist">
        <LingMark />
        <div><strong>{{ loc.bi('小灵 · 接待辅助', 'Ling · Support Assist') }}</strong><small>{{ loc.bi('按原话核对已尝试的步骤，给出下一问或回复建议。', 'Check tried steps from buyer text and draft a verified reply.') }}</small></div>
        <button class="tint" @click="changeMode(true)">{{ loc.bi('分析买家原话', 'Analyze Message') }}</button>
      </div>
      <div class="grid" :class="{ assisted: assist }">
        <div class="controls">
          <label><span v-if="!assist">{{ loc.bi('原会话渠道', 'Channel') }}</span>
            <select :aria-label="loc.bi('接待渠道', 'Support channel')" :disabled="channel === 'restricted' || risk" :value="channel" @change="selectChannel">
              <option value="unknown">{{ loc.bi('未核实 · 仅文字', 'Unverified · Text only') }}</option>
              <option value="direct">{{ loc.bi('国内直销 · 可发入口', 'Direct Store · Link OK') }}</option>
              <option value="restricted">{{ loc.bi('仅站内支持 · 仅文字', 'Platform Only · Text only') }}</option>
            </select>
          </label>
          <span v-if="assist && !compact">{{ currentCode }} · {{ loc.bi('已核对原入口', 'Entry verified') }}</span>
          <small v-if="channel === 'restricted'">{{ loc.bi('本次接待只用站内文字。', 'Text only inside platform.') }}</small>
        </div>
        <div class="case" :class="{ box: assist }">
          <template v-if="assist">
            <header><strong><LingMark />{{ loc.bi('小灵 · 接待辅助', 'Ling · Support Assist') }}</strong><small>{{ ticket }}</small></header>
            <label>{{ loc.bi('粘贴已脱敏的本次提问', 'Paste redacted buyer question') }}
              <textarea v-model.trim="question" class="field" :rows="compact ? 2 : 3" maxlength="500" :disabled="risk"
                autocomplete="off" spellcheck="false" @input="resetAnalysis()" :placeholder="loc.bi('只保留问题和已经尝试的操作', 'Keep only the issue and steps already tried')"></textarea>
            </label>
            <div v-if="catalog?.targets.length" class="pills">
              <button v-for="t in catalog.targets" :key="t.item_id" :disabled="risk" :aria-pressed="question === t.title"
                @click="question = t.title; resetAnalysis()">{{ t.title }}</button>
            </div>
            <button class="primary" :disabled="busy || !catalog || !question || risk" @click="analyze(false)">{{ loc.bi('提取本单情况', 'Extract Case Facts') }}</button>
            <small v-if="privateWarning" role="alert" class="warn">{{ loc.bi('请删除姓名、订单号、地址、联系方式或链接。', 'Remove names, order IDs, addresses, contacts, or links.') }}</small>
            <small v-if="!compact">{{ loc.bi('只用于当前接待。不要粘贴姓名、订单或联系方式。', 'For this chat only. Do not paste personal info.') }}</small>
            <button class="link" :disabled="risk" @click="changeMode(false)">{{ loc.bi('不用辅助，手动选择问题', 'Select topic manually') }}</button>
          </template>
          <template v-else-if="catalog">
            <div>
              <p>{{ loc.bi('买家问什么', 'Buyer question') }}</p>
              <div class="options">
                <button v-if="catalog.lookup_title" :aria-pressed="intent === 'lookup' && !manualTarget" @click="setIntent('lookup')">{{ catalog.lookup_title }}</button>
                <template v-if="catalog.lookup_title && !catalog.targets.length">
                  <button :aria-pressed="intent === 'light'" @click="setIntent('light')">{{ loc.bi('提示还亮', 'Light still on') }}</button>
                  <button :aria-pressed="intent === 'failed'" @click="setIntent('failed')">{{ loc.bi('已查仍亮', 'Checked, still on') }}</button>
                </template>
                <button v-for="t in catalog.targets" :key="t.item_id" :aria-pressed="manualTarget?.item_id === t.item_id" @click="pick(t)">{{ t.title }}</button>
                <button :aria-pressed="intent === 'unsure'" @click="setIntent('unsure')">{{ loc.bi('机型不明', 'Unknown model') }}</button>
              </div>
            </div>
            <div v-if="intent === 'lookup' && !manualTarget && catalog.panels.length">
              <p>{{ loc.bi('确认过的面板', 'Confirmed panel') }}</p>
              <div class="options">
                <button v-for="v in ['', ...catalog.panels]" :key="v" :aria-pressed="panel === v" @click="choose(v)">{{ v || loc.bi('未确认', 'Unconfirmed') }}</button>
              </div>
            </div>
            <div v-if="manualTarget" class="action">
              <template v-if="manualTarget.category === 'fault'">
                <p>{{ loc.bi('已按说明检查过吗？', 'Already checked per guide?') }}</p>
                <div class="pills">
                  <button v-for="a in attempts" :key="a.text" :aria-pressed="facts.attempted === a.value" @click="adjust('attempted', a.value)">{{ a.text }}</button>
                </div>
              </template>
              <button class="primary" :disabled="busy" @click="analyze(true)">{{ loc.bi('确认本单问题', 'Confirm Issue') }}</button>
            </div>
          </template>
        </div>
        <div class="result">
          <article :class="assist ? 'box' : 'sheet'" aria-live="polite">
            <header v-if="!assist">
              <strong>{{ currentCode }}</strong>
              <small v-if="catalog" class="status">{{ loc.bi(`在用 · 第 ${catalog.release_no} 版`, `Live · v${catalog.release_no}`) }}</small>
            </header>
            <header v-else>
              <h2>{{ brief ? loc.bi('在原会话回复', 'Reply in Original Chat') : loc.bi('核对小灵的理解', 'Verify Extracted Facts') }}</h2>
              <small v-if="brief">● {{ loc.bi(`第 ${catalog?.release_no} 版`, `v${catalog?.release_no}`) }}</small>
              <small v-else>● {{ channel === 'restricted' ? loc.bi('仅站内', 'Platform only') : channel === 'direct' ? loc.bi('国内直销', 'Direct store') : loc.bi('渠道未核实', 'Unverified') }}</small>
            </header>
            <div :class="assist ? 'content' : 'card'">
              <template v-if="error">
                <h2>{{ loc.bi('先在原会话核实', 'Verify in Original Chat') }}</h2>
                <p>{{ error }}</p>
                <button v-if="!risk" class="link" @click="resetProduct">{{ loc.bi('重新核对', 'Start Over') }}</button>
              </template>
              <template v-else-if="!product">
                <h2>{{ loc.bi('先核对机身铭牌', 'Check Device Label First') }}</h2>
                <p>{{ loc.bi('在原会话确认完整型号后，选择本单机型。看不清时请在原渠道交给负责人核实。', 'Confirm the full model code in chat, then select it above. Escalate if unreadable.') }}</p>
              </template>
              <template v-else-if="assist && extracted && catalog">
                <h3 v-if="!brief">{{ title }}</h3>
                <template v-if="!risk">
                  <div class="tags" v-if="tags.length">
                    <span v-for="tag in tags" :key="tag">{{ tag }}</span>
                  </div>
                  <div v-if="canCorrectPanel" class="pills">
                    <button v-for="v in variants" :key="v" :aria-pressed="v === (facts.variant || '')"
                      @click="adjust('variant', v || undefined)">{{ v || loc.bi('不确定', 'Unsure') }}</button>
                    <button v-if="editingPack || facts.marking || facts.sealed != null" class="link"
                      @click="editingPack = !editingPack">{{ editingPack ? loc.bi('收起包装信息', 'Hide box info') : loc.bi('更正包装信息', 'Edit box info') }}</button>
                  </div>
                  <template v-if="canCorrectPanel && editingPack">
                      <label>{{ loc.bi('买家确认的完整标记', 'Full box marking confirmed by buyer') }}
                        <input type="text" class="field" maxlength="64" :placeholder="loc.bi('未确认时留空', 'Leave blank if unconfirmed')" autocomplete="off"
                          :value="facts.marking" @input="changeMarking">
                      </label>
                      <div class="pills">
                        <button v-for="v in seals" :key="v.text" :aria-pressed="facts.sealed === v.value"
                          @click="adjust('sealed', v.value)">{{ v.text }}</button>
                      </div>
                  </template>
                  <div class="pills" v-if="isFault">
                    <button v-for="a in attempts" :key="a.text" :aria-pressed="facts.attempted === a.value" @click="adjust('attempted', a.value)">{{ a.text }}</button>
                  </div>
                  <small>{{ brief ? reply?.citation : loc.bi('参考 ', 'Source: ') + reference }}</small>
                  <button v-if="!reply" class="primary" :disabled="busy" @click="analyze(true)">{{ loc.bi('确认事实，生成建议', 'Confirm & Draft Reply') }}</button>
                </template>
              </template>
              <p v-else-if="!reply">{{ busy ? loc.bi('正在核对正式版本…', 'Checking live edition…') : assist ? loc.bi('请先提取本单情况，核对后再生成建议。', 'Extract case facts first before drafting a reply.') :
                manualTarget ? loc.bi('请确认买家问的是「' + manualTarget.title + '」。', `Confirm the buyer is asking about "${manualTarget.title}".`) : loc.bi('请选择本单问题。缺少依据时请在原会话继续核实。', 'Select a topic or verify directly in chat.') }}</p>
              <button v-if="risk && !reply && !error" class="primary" :disabled="busy" @click="analyze(true)">{{ loc.bi('确认风险，生成提醒', 'Confirm Risk & Draft Alert') }}</button>
              <template v-if="reply && !error">
                <header v-if="!assist">
                  <h2>{{ reply.link ? loc.bi('发一页面板比对图', 'Send Panel Comparison') : loc.bi('在原会话回复', 'Reply in Original Chat') }}</h2>
                  <small>{{ reply.link ? loc.bi('仅本店直销', 'Direct store only') : loc.bi('仅文字', 'Text only') }}</small>
                </header>
                <small v-if="!assist && reply.citation">{{ reply.citation }}</small>
                <div>
                  <p v-if="assist && !brief">{{ loc.bi('待发送文字', 'Draft reply') }}</p>
                  <div ref="copyText" :class="assist ? 'field draft' : 'reply'">{{ format(reply) }}</div>
                </div>
                <div class="buttons">
                  <button class="primary" :disabled="busy" @click="copy(false)"><Copy v-if="!assist" :size="16" />{{ loc.bi('选中回复', 'Select Reply') }}</button>
                  <button class="link" :disabled="busy" @click="copy(true)">{{ loc.bi('复制回复', 'Copy Reply') }}</button>
                  <button v-if="assist && !risk" class="link" @click="resetAnalysis">{{ loc.bi('重新核实', 'Re-verify') }}</button>
                </div>
                <header>
                  <small>{{ feedback || loc.bi('不会自动发给买家。', 'Not sent automatically.') }}</small>
                  <button class="link inline" v-if="brief && !follow" @click="handover">{{ loc.bi('交给负责人核实', 'Escalate to Owner') }}</button>
                </header>
                <small v-if="risk" class="warn">{{ loc.bi('本单已停止操作指导。请在原会话核实风险，转交专业人员。', 'Guidance stopped due to safety risk. Escalate to qualified personnel.') }}</small>
              </template>
              <small v-if="assist && !compact">{{ loc.bi('纯站内与未知渠道只给文字。核销和结果登记需单独操作。', 'Platform-only and unverified channels receive text only.') }}</small>
            </div>
          </article>
          <aside v-if="product && (follow || !brief && (reply || error || !busy && catalog && !catalog.targets.length && !catalog.lookup_title))">
            <template v-if="!follow">
              <span>{{ !assist && intent === 'lookup' && catalog?.lookup_title && !manualTarget ? loc.bi('实物与图中面板不同？', 'Physical panel differs?') : loc.bi('需要继续跟进？', 'Need follow-up?') }}</span>
              <button class="link" @click="handover">{{ loc.bi('交给负责人核实', 'Escalate to Owner') }}</button>
            </template>
            <template v-else>
              <p>{{ loc.bi('在原会话记录已核实的情况和接手人，确认接手后再结束跟进。', 'Log verified details and owner in the original chat before closing.') }}</p>
              <div class="follow-action" v-if="scope && catalog && !risk">
                <template v-if="!registered">
                  <label>{{ loc.bi('待跟进问题', 'Follow-up issue') }}
                    <select v-model="issue" :disabled="savingFollow" :aria-label="loc.bi('待跟进问题', 'Follow-up issue')">
                      <option value="tried">{{ loc.bi('已试仍未解决', 'Tried, still unresolved') }}</option>
                      <option value="different">{{ loc.bi('实物与指南不同', 'Differs from guide') }}</option>
                      <option value="verify">{{ loc.bi('需要人工核实', 'Needs verification') }}</option>
                    </select>
                  </label>
                  <button class="primary" :disabled="busy || savingFollow" @click="recordFollow">{{ loc.bi('登记待跟进', 'Log Follow-Up') }}</button>
                  <small>{{ loc.bi('仅本店可见。请在原会话备注跟进编号，不保存买家原话。', 'Store-only. Note the ref ID in chat; no buyer transcript saved.') }}</small>
                </template>
                <span v-else-if="registered === 'closed'">{{ loc.bi('本单跟进已结束。', 'Follow-up closed.') }}</span>
                <button v-else class="link" @click="emit('pending')">{{ loc.bi('查看本单跟进', 'View Follow-Up') }}</button>
                <small v-if="followError" role="alert" class="warn">{{ followError }}</small>
              </div>
              <button v-if="!gap" class="link" @click="gap = true">{{ loc.bi('记录匿名知识缺口', 'Log anonymous gap') }}</button>
              <template v-else>
                <label>{{ loc.bi('缺少哪项依据', 'Missing info type') }}
                  <select v-model="gapType" @change="gapFeedback = ''">
                    <option v-for="item in gapTypes" :key="item">{{ item }}</option>
                  </select>
                </label>
                <p ref="gapText">{{ gapSummary }}</p>
                <button class="link" @click="selectGap">{{ loc.bi('选中匿名摘要', 'Select summary') }}</button>
                <small>{{ gapFeedback || loc.bi('请手动记入原渠道。不会自动发送或补入产品资料。', 'Paste manually. Nothing is sent or added automatically.') }}</small>
              </template>
            </template>
          </aside>
        </div>
      </div>
      </template>
    </template>
  </section>
</template>

<script setup lang="ts">
import LingMark from './guide/LingMark.vue'
import { ArrowRightLeft, Copy } from 'lucide-vue-next'
import { computed, onMounted, onUnmounted, ref, watch } from 'vue'
import { useLocaleStore } from '../stores/useLocaleStore'
import { authFetch } from '../utils/api'

type Product = { id: string; code: string; restricted: boolean }
type Target = { item_id: string; title: string; category: string; rev: number; ai_citable: boolean }
type Facts = { variant?: string; marking?: string; sealed?: boolean; attempted?: boolean }
type Reply = {
  product_id: string; entry_code: string; lang: string; variant: string; pack: string; spec: string
  scope_matched: boolean; audience_key: string; locked_channel: string; context_ref?: string; step_id?: string
  event_id: string; brand: string; release_no: number; reply: string; panels: string[]
  restricted: boolean; link: string | null; targets: Target[]; lookup_title: string
  result?: string; facts?: Facts; task_ref?: string; reason?: string; citation?: string
}
type Intent = 'lookup' | 'light' | 'failed' | 'unsure' | 'different'
type Check = { url: string; body?: string; proof?: string }
import { parseHandoff, matchesScope, sameReply, type GuideScope } from './supportContext'
import { isGuideHazard, unsafeHandoffText } from '@shared/task-runner/guideSafety'
const scope = ref<GuideScope>()
const handoff = ref('')
const props = defineProps<{ active: boolean }>()
const emit = defineEmits<{ pending: [] }>()
const products = ref<Product[]>([])
const product = ref('')
const currentCode = computed(() => products.value.find(p => p.id === product.value)?.code || '')
const number = ref(1)
const loc = useLocaleStore()
const ticket = computed(() => loc.bi('接待 ', 'Case ') + String(number.value).padStart(2, '0'))
const channel = ref('unknown')
const intent = ref<Intent>('lookup')
const panel = ref('')
const catalog = ref<Reply>()
const reply = ref<Reply>()
const manualTarget = ref<Target>()
const busy = ref(false)
const error = ref('')
const follow = ref(false)
const issue = ref<'tried'|'different'|'verify'>('verify')
const registered = ref('')
const savingFollow = ref(false)
const followError = ref('')
let followKey = ''
function markClosed(id:string) {
  if (registered.value === id) registered.value = 'closed'
}
defineExpose({ ticket, markClosed })
const feedback = ref('')
const copyText = ref<HTMLElement>()
const assist = ref(false)
const compact = computed(() => assist.value && !!catalog.value?.targets?.length && !catalog.value.lookup_title)
const scopeSummary = computed(() => {
  const v = scope.value
  if (!v) return ''
  return [v.lang === 'de' ? 'Deutsch' : v.lang === 'en' ? 'English' : '',
    v.variant !== 'default' ? loc.bi('款式 ', 'Variant ') + v.variant : '',
    v.pack !== 'default' ? loc.bi('包装 ', 'Pack ') + v.pack : '',
    v.spec !== 'default' ? loc.bi('规格 ', 'Spec ') + v.spec : ''].filter(Boolean).join(' · ')
})
const brief = computed(() => compact.value && reply.value?.reason === 'guide' && !!reply.value.citation)
const risk = ref(false)
const question = ref('')
const extracted = ref<Reply>()
const facts = ref<Facts>({})
const changed = ref(false)
const privateWarning = ref(false)
const editingPack = ref(false)
const seals = computed(() => [
  { text: loc.bi('未拆封', 'Unopened'), value: true },
  { text: loc.bi('已拆封', 'Opened'), value: false },
  { text: loc.bi('未核实', 'Unverified'), value: undefined },
])
const gap = ref(false)
const gapText = ref<HTMLElement>()
const gapTypes = computed(() => [
  loc.bi('适用款式或包装', 'Variant or packaging'),
  loc.bi('使用步骤', 'Usage steps'),
  loc.bi('部件位置', 'Part location'),
  loc.bi('异常处理', 'Troubleshooting'),
  loc.bi('其他未覆盖问题', 'Other uncovered topic'),
])
const gapType = ref('')
const gapFeedback = ref('')
const gapSummary = computed(() => {
  const productCode = currentCode.value || loc.bi('型号待核实', 'Model TBD')
  const topic = manualTarget.value?.title || target.value?.title || (canCorrectPanel.value ? catalog.value?.lookup_title : '')
  const chosenGap = gapType.value || gapTypes.value[0]
  return [productCode, topic].filter(Boolean).join(' · ') + ' · ' + chosenGap + loc.bi('缺少可用依据。请负责人核对厂家资料和适用范围。', ' lacks approved evidence. Owner to verify source and scope.')
})
const attempts = computed(() => [
  { text: loc.bi('没查过', 'Not checked'), value: false },
  { text: loc.bi('已尝试', 'Tried'), value: true },
  { text: loc.bi('不确定', 'Unsure'), value: undefined },
])
const target = computed(() => catalog.value?.targets.find(t => t.item_id === extracted.value?.task_ref))
const variants = computed(() => [...new Set([...(catalog.value?.panels || []), facts.value.variant || '', ''])])
const canCorrectPanel = computed(() => catalog.value?.lookup_title && !extracted.value?.task_ref &&
  (facts.value.variant || facts.value.marking || ['ask_variant', 'confirm', 'unknown_variant'].includes(extracted.value?.reason || '')))
const isFault = computed(() => target.value?.category === 'fault' || ['ask_attempted', 'tried'].includes(extracted.value?.reason || ''))
const title = computed(() => {
  if (changed.value) return loc.bi('已更正，请再次核对', 'Updated — re-verify')
  const labels: Record<string, string> = {
    tried: loc.bi('已试过，无需重复', 'Already tried'),
    ask_attempted: loc.bi('先问是否已检查', 'Ask if checked first'),
    risk: loc.bi('先停止操作', 'Stop immediately'),
    unknown_variant: loc.bi('资料还不完整', 'Incomplete info'),
    different: loc.bi('外盒标记不一致', 'Box marking differs'),
    fit: loc.bi('核对适配标记', 'Check fit marking'),
    model: loc.bi('先核对机身型号', 'Verify device model'),
    ask_variant: loc.bi('先确认款式', 'Confirm variant first'),
    confirm: loc.bi('核对款式与包装', 'Confirm variant & box'),
    conflict: loc.bi('描述有矛盾', 'Conflicting details'),
    denied: loc.bi('需要重新确认款式', 'Re-confirm variant'),
  }
  return labels[extracted.value?.reason || ''] || target.value?.title || loc.bi('需要人工核实', 'Manual review needed')
})
const tags = computed(() => {
  const f = facts.value
  return [f.variant && (f.variant + loc.bi('面板', ' panel')), f.marking && (loc.bi('买家提到 ', 'Buyer noted ') + f.marking),
    f.sealed != null && (f.sealed ? loc.bi('未拆封', 'Unopened') : loc.bi('已拆封', 'Opened')),
    f.attempted != null && (f.attempted ? loc.bi('已尝试', 'Tried') : loc.bi('未尝试', 'Untried'))].filter(Boolean) as string[]
})
const reference = computed(() => {
  if (!catalog.value || changed.value) return loc.bi('待重新确认', 'Pending re-check')
  const name = reply.value?.citation || target.value?.title ||
    (extracted.value?.result !== 'handoff' && canCorrectPanel.value ? catalog.value.lookup_title : '')
  return name ? name + loc.bi(` · 第 ${catalog.value.release_no} 版`, ` · v${catalog.value.release_no}`) : loc.bi('没有当前可用依据', 'No current basis')
})
const base = '/api/merchant/support/products'
const url = () => base + '/' + encodeURIComponent(product.value)
let request = 0
let lastCheck: Check | undefined
let suspended: { check: Check; reply: Reply } | undefined

function format(data: Reply) {
  return data.link ? data.reply + '\n' + data.link : data.reply
}
function invalidate() {
  followError.value = ''
  request++
  suspended = lastCheck = undefined
  reply.value = undefined
  feedback.value = error.value = gapFeedback.value = ''
  busy.value = gap.value = follow.value = false
  gapType.value = gapTypes.value[0]
}
function resetAnalysis() {
  invalidate()
  extracted.value = undefined
  facts.value = {}
  changed.value = privateWarning.value = editingPack.value = false
}
async function init() {
  invalidate()
  const id = request
  busy.value = true
  try {
    const rows = await authFetch<Product[]>(base, { cache: 'no-store' })
    if (id !== request) return
    products.value = rows
    product.value = ''
  } catch {
    if (id === request) error.value = '本店指南读取失败，请稍后重试。'
  } finally {
    if (id === request) busy.value = false
  }
}
function haltRisk() {
  risk.value = true
  resetAnalysis()
  catalog.value = manualTarget.value = scope.value = undefined
  handoff.value = question.value = ''
}
watch([handoff,question], values => {
  if (!risk.value && values.some(isGuideHazard)) haltRisk()
}, { flush: 'sync' })
function acceptScope() {
  if (busy.value || risk.value) return
  const parsed = parseHandoff(handoff.value)
  if (!parsed || !products.value.some(p => p.id === parsed.model_id)) {
    error.value = '无法核实本店原指南，请买家从原入口重新复制完整的指南信息。'
    return
  }
  scope.value = parsed
  product.value = parsed.model_id
  handoff.value = ''
  resetProduct()
}
function selectChannel(e: Event) {
  if (channel.value === 'restricted' || risk.value) return
  channel.value = (e.target as HTMLSelectElement).value
  resetProduct()
}
function changeMode(value: boolean) {
  if (risk.value) return
  assist.value = value
  resetProduct()
}
function next() {
  number.value++
  followKey = registered.value = ''
  savingFollow.value = false
  channel.value = 'unknown'
  product.value = handoff.value = ''
  scope.value = undefined
  risk.value = assist.value = false
  resetProduct()
  void init()
}
function resetProduct() {
  if (products.value.find(p => p.id === product.value)?.restricted) channel.value = 'restricted'
  catalog.value = manualTarget.value = undefined
  question.value = ''
  setIntent('lookup')
}
function setIntent(value: Intent) {
  intent.value = value
  manualTarget.value = undefined
  choose('')
}
function pick(t: Target) {
  resetAnalysis()
  panel.value = ''
  manualTarget.value = t
}
function choose(value: string) {
  resetAnalysis()
  panel.value = value
  if (!props.active || !scope.value || !product.value || risk.value) return
  const { model_id, proof, ...fields } = scope.value
  if (value && value !== fields.variant) return stop()
  const params = new URLSearchParams({ ...fields, channel: channel.value, intent: intent.value })
  void load({ url: url() + '?' + params, proof })
}
function adjust<K extends keyof Facts>(key: K, value: Facts[K]) {
  invalidate()
  facts.value[key] = value
  changed.value = true
}
function changeMarking(e: Event) {
  adjust('marking', (e.target as HTMLInputElement).value.trim() || undefined)
  privateWarning.value = false
}
function analyze(confirmed: boolean) {
  if (!catalog.value || !scope.value || risk.value) return
  const raw = assist.value ? question.value.trim() : manualTarget.value?.title
  if (!raw) return
  if (isGuideHazard(raw) || isGuideHazard(facts.value.marking || '')) return haltRisk()
  if (unsafeHandoffText(raw)) { privateWarning.value = true; return }
  if (!confirmed) resetAnalysis()
  if (/(?:https?[:/]|www\.|[\w.-]+@[\w.-]+\.\w+|(?<!\d)\+?\d(?:[ -]?\d){9,}(?!\d)|(?:微信|手机|订单号|收货地址|联系电话|身份证|姓名|收件人)(?:号|是|为|[:：]|\s)*[\w\u4e00-\u9fff-]{2,})/i.test([raw, facts.value.marking].join(' ').normalize('NFKC'))) {
    privateWarning.value = true
    return
  }
  const { model_id, ...fields } = scope.value
  const body = JSON.stringify({
    ...fields, channel: channel.value, question: raw,
    mode: assist.value ? 'local' : 'manual', confirmed, facts: facts.value,
    selected_ref: assist.value ? extracted.value?.task_ref : manualTarget.value?.item_id,
  })
  void load({ url: url() + '/assist', body })
}
function read(check: Check) {
  return authFetch<Reply>(check.url, check.body ?
    { method: 'POST', body: check.body, headers: { 'Content-Type': 'application/json' }, cache: 'no-store' } :
    { headers: { 'X-Guide-Proof': check.proof! }, cache: 'no-store' })
}
function usable(data: Reply) {
  return props.active && !document.hidden && !!scope.value && !risk.value && matchesScope(scope.value,data,channel.value)
    && !unsafeHandoffText(data.reply || '')
}
function stop(cause?: unknown) {
  resetAnalysis()
  catalog.value = manualTarget.value = undefined
  panel.value = ''
  scope.value = undefined
  handoff.value = question.value = ''
  error.value = risk.value ? loc.bi('本单涉及风险，请先停止操作，并在原会话交由专业人员处理。', 'Safety risk detected. Stop guidance and escalate to qualified staff.') :
    (cause as {status?:number})?.status === 423 ? loc.bi('指南已暂停，请交负责人核实，恢复正式发布后再获取新摘要。', 'Guide is paused. Contact owner to re-publish.') :
    loc.bi('原入口、版本或依据暂时无法核实，旧答复已清除。请联网后重新粘贴买家最新的指南信息。', 'Cannot verify entry or edition. Reconnect and paste the latest buyer guide context.')
}
async function load(check: Check, previous?: Reply) {
  invalidate()
  const id = request
  busy.value = true
  try {
    const data = await read(check)
    if (id !== request) return
    if (data.result === 'hazard') return haltRisk()
    if (!usable(data) || (previous && !sameReply(previous,data))) return stop()
    if (data.restricted) channel.value = 'restricted'
    catalog.value = data
    if (assist.value && check.body) {
      extracted.value = data
      facts.value = { ...data.facts }
      changed.value = editingPack.value = false
    }
    if (data.reply && (check.body || (!assist.value && (panel.value || intent.value !== 'lookup')))) {
      reply.value = data
      if (!check.body) {
        const query = new URL(check.url, window.location.origin)
        query.searchParams.set('event_id', data.event_id)
        check.url = query.pathname + query.search
      }
      lastCheck = check
      follow.value = ['handoff', 'hazard'].includes(data.result || '') || ['failed', 'different'].includes(intent.value)
      issue.value = intent.value === 'failed' || data.reason === 'tried' ? 'tried' :
        intent.value === 'different' || data.reason === 'different' ? 'different' : 'verify'
    }
  } catch (err) {
    if (id === request) stop(err)
  } finally {
    if (id === request) busy.value = false
  }
}
function handover() {
  if (!assist.value && intent.value === 'lookup' && catalog.value?.lookup_title && !manualTarget.value) setIntent('different')
  else follow.value = true
}
async function recordFollow() {
  if (!scope.value || busy.value || risk.value || !props.active || savingFollow.value || registered.value) return
  const session = number.value
  const seq = request
  savingFollow.value = true
  followError.value = ''
  try {
    followKey ||= Array.from(crypto.getRandomValues(new Uint8Array(16)), n => n.toString(16).padStart(2,'0')).join('')
    const record = await authFetch<{id:string}>('/api/merchant/support/follow-ups',{
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({request_key:followKey, session_no:session, channel:channel.value, scope:scope.value, issue:issue.value}),
    })
    if (session !== number.value) return
    registered.value = record.id
    if (props.active && seq === request) emit('pending')
  } catch {
    if (session === number.value) followError.value = loc.bi('登记结果未确认。请先查看待跟进，未登记时重新核对原指南。', 'Follow-up not confirmed. Check Follow-Ups tab before retrying.')
  } finally {
    if (session === number.value) savingFollow.value = false
  }
}
function selectText(node?: HTMLElement) {
  if (!node) return
  const range = document.createRange()
  range.selectNodeContents(node)
  window.getSelection()?.removeAllRanges()
  window.getSelection()?.addRange(range)
}
function selectGap() {
  selectText(gapText.value)
  gapFeedback.value = loc.bi('已选中。请复制到原渠道，由负责人核实。', 'Selected — copy to original channel for owner review.')
}
function onCopy(e: ClipboardEvent) {
  const selection = window.getSelection()
  if (!copyText.value || !selection?.containsNode(copyText.value,true)) return
  e.preventDefault()
  void copy(true)
}
async function copy(clipboard: boolean) {
  const current = reply.value
  if (!current || busy.value || !props.active || !lastCheck) return
  const id = ++request
  busy.value = true
  try {
    const latest = await read(lastCheck)
    if (id !== request) return
    if (!usable(latest) || !sameReply(current,latest)) return stop()
    selectText(copyText.value)
    feedback.value = loc.bi('已选中文字，请核对原会话后复制粘贴。', 'Selected — verify chat before pasting.')
    if (clipboard) {
      try {
        await navigator.clipboard.writeText(format(latest))
        if (id === request) feedback.value = loc.bi('已复制，请回到原会话核对收件人后发送。', 'Copied — verify recipient before sending.')
      } catch {
        if (id === request) {
          feedback.value = loc.bi('浏览器未允许写入剪贴板，请允许后重试。', 'Clipboard access denied. Allow and retry.')
        }
      }
    }
  } catch (err) {
    if (id === request) stop(err)
  } finally {
    if (id === request) busy.value = false
  }
}
function refresh() {
  if (!props.active || document.hidden) {
    const pending = lastCheck && reply.value ? { check: lastCheck, reply: reply.value } : suspended
    invalidate()
    suspended = pending
    return
  }
  if (suspended) return void load(suspended.check, suspended.reply)
  if (!products.value.length) return void init()
  if (!scope.value) return
  if (product.value && !catalog.value) return resetProduct()
  if (product.value && !assist.value && !manualTarget.value && !reply.value) choose(panel.value)
}
watch(() => props.active, refresh)
onMounted(() => {
  refresh()
  document.addEventListener('copy', onCopy, true)
  document.addEventListener('visibilitychange', refresh)
  window.addEventListener('offline', stop)
})
onUnmounted(() => {
  invalidate()
  document.removeEventListener('copy', onCopy, true)
  document.removeEventListener('visibilitychange', refresh)
  window.removeEventListener('offline', stop)
})
</script>

<style scoped>
.desk{max-width:930px;margin:auto;padding:22px;color:#111827;font-size:14px;min-height:480px;line-height:1.5}
header,.buttons,aside,.band,.pills,.tags{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
h1,h3{font-size:26px;font-weight:680;margin:0;line-height:1.4}
h2{font-size:16px;font-weight:650}
strong{display:inline-flex;align-items:center;gap:10px}
button,select,textarea{font:inherit;cursor:pointer}
button:disabled,select:disabled{opacity:.55;cursor:default}
button:focus-visible,select:focus-visible,textarea:focus-visible,input:focus-visible{outline:2px solid #2563eb;outline-offset:2px}
.link,.primary,.tint{display:inline-flex;align-items:center;justify-content:center;gap:6px;min-height:32px;font-size:13px}
.link{color:#2563eb}
.link{justify-self:start}
.primary{background:#111827;color:white;padding:0 15px;min-height:40px;border-radius:6px;font-weight:600}
.band{background:#fff;border:1px solid #eaecf0;border-radius:10px;justify-content:flex-start;margin-top:12px;padding:14px 16px;gap:12px}
.context{overflow-wrap:anywhere;flex-wrap:wrap;font-size:13px}
.context .link{margin-left:auto}
.band small{display:block;margin-top:4px}
.tint{color:#2563eb;background:#eff5ff;border-radius:6px;padding:9px 13px;margin-left:auto;font-weight:600}
.grid{margin-top:14px;display:grid;grid-template-columns:minmax(238px,.8fr) minmax(0,1.22fr);gap:18px 20px;align-items:start;grid-template-rows:auto 1fr}
.grid:not(.assisted) .result{grid-area:1/2/3/3}
.case,.action{display:grid;gap:18px}
.case p,label,small{color:#475569;font-size:13px}
small{font-size:12px}
select{border:1px solid #d1d5db;border-radius:6px;background:#fff;padding:0 10px;color:#111827}
label select,.controls>select{width:100%;height:40px;margin:5px 0 0}
.options{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin-top:5px}
.options:has(>:nth-child(3):last-child){grid-template-columns:repeat(3,minmax(0,1fr))}
.options button,.pills button{background:white;border:1px solid #eaecf0;border-radius:6px;min-height:42px;padding:6px;overflow-wrap:anywhere}
.options button:hover,.options [aria-pressed=true],.pills button:hover,.pills [aria-pressed=true]{border-color:#2563eb}
.options [aria-pressed=true],.pills [aria-pressed=true]{background:#eff5ff;color:#2563eb;font-weight:600}
.sheet{background:#fff;border:1px solid #eaecf0;border-radius:8px;overflow:hidden}
.sheet>header{background:#f9fafb;padding:10px 16px;border-bottom:1px solid #eaecf0}
.sheet select{background:transparent;max-width:60%;height:26px;padding:0;border:none;font-size:16px;font-weight:650}
.status::before{content:'●';color:#2563eb;margin-right:5px}
.card,.empty{padding:16px;display:grid;gap:14px}
.reply{background:#f5f6f8;border-radius:6px;white-space:pre-line;overflow-wrap:anywhere;font-size:16px;line-height:1.7;padding:14px;user-select:text}
.buttons,.pills,.tags{justify-content:start}
aside{background:#eff5ff;border-radius:6px;padding:7px 14px;font-size:13px;border-left:3px solid #2563eb;margin-top:14px}
aside label{width:100%}
.follow-action{display:flex;align-items:center;gap:10px;flex-wrap:wrap;width:100%}
.follow-action label{flex:1;min-width:155px}
.follow-action small{width:100%}
.assisted{grid-template-columns:minmax(0,1.02fr) minmax(0,1fr);gap:15px}
.assisted .controls{grid-column:1/-1;display:grid;gap:12px;grid-template-columns:minmax(0,1fr) minmax(120px,30%)}
.controls small{display:block;grid-column:1/-1;margin-top:5px}
.assisted .controls select{margin:0;font-size:13px}
.box,.content{display:grid;gap:13px;align-content:start;overflow-wrap:anywhere}
.box{background:#fff;border:1px solid #eaecf0;border-radius:12px;padding:18px}
.box label,.content p{color:#111827;font-size:13px}
.box small{font-size:13px;line-height:1.75}
.box header small{font-size:12px}
.pills{gap:8px}
.pills button{font-size:13px;min-height:36px;padding:6px 10px;border-radius:22px}.pills .link{border:0;border-radius:0;padding:0;min-height:28px}
.tags{gap:6px}
.tags span{display:inline-block;background:#f5f6f8;border-radius:5px;font-size:13px;padding:5px 8px}
.field{display:block;font:inherit;background:#f9fafb;color:#111827;border:1px solid #eaecf0;border-radius:8px;padding:12px;width:100%;resize:vertical;line-height:1.7;cursor:text;margin-top:5px}
.draft{min-height:115px;white-space:pre-line;user-select:text;overflow:auto;font-size:13px}
.warn{color:#9a3412}
.compact .inline{min-height:20px}.compact .controls small{display:none}
.compact .pills{grid-row:2}
.compact .case .pills button{max-width:100%;overflow-wrap:anywhere}
.compact .content .pills{grid-row:auto}
.compact .buttons .primary{flex:1}
.compact .case .field{border:0;border-left:2px solid #eaecf0;border-radius:0;padding:9px 12px}
.compact h1{font-size:23px;overflow-wrap:anywhere}
@media(min-width:661px){.compact h1{max-width:calc(100% - 428px)}}
@media(min-width:560px){
  .desk.compact{position:relative;min-height:auto;padding:16px 22px}
  .compact .controls{position:absolute;top:15px;right:135px;display:flex;gap:8px;align-items:center}
  .compact .controls select{width:auto;max-width:165px;background:transparent;border:0;height:32px;padding:0 4px}
  .compact .controls>select{max-width:118px}
}
@media(max-width:870px){.grid{gap:14px}}
@media(max-width:610px){.grid:not(.assisted){grid-template-columns:minmax(222px,1fr) minmax(0,1.35fr);gap:12px}.reply{font-size:15px}h1,h3{font-size:20px}.box{padding:13px;gap:11px}.content{gap:11px}.assisted{gap:10px}.band{gap:8px;padding:12px}.band div{flex:1}}
@media(min-width:560px) and (max-width:660px){
  .desk.compact{padding:13px}
  .compact .controls{right:126px;top:12px;gap:4px}
  .compact .controls select{max-width:153px;font-size:12px}
  .compact .controls>select{max-width:80px}
  .compact h1{font-size:19px;max-width:24%;overflow-wrap:anywhere}
  .compact .grid{margin-top:7px}
  .compact .box,.compact .content{gap:10px}
  .compact .buttons{gap:7px}
}
@media(max-width:559px){.grid,.grid:not(.assisted){grid-template-columns:1fr}.grid:not(.assisted) .result{grid-area:auto}.case{gap:12px}}
</style>
