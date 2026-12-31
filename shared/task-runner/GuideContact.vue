<template>
  <section v-if="support" class="official-card">
    <div class="official-head">
      <strong>{{ support.label || gText('官方服务信息', 'Official Support') }}</strong>
      <small>{{ brand || support.merchant_name || '' }}</small>
    </div>
    <p v-if="restricted" class="official-line">{{ gText('请在亚马逊原订单消息内联系卖家，切勿使用站外联系方式。', 'Please contact the seller via your Amazon order messages. Do not use off-platform contacts.') }}</p>
    <template v-else>
      <p v-if="support.support_channel" class="official-line">{{ gText('服务渠道：', 'Channel: ') }}{{ support.support_channel }}</p>
      <div v-if="support.phone" class="official-item">
        <span>{{ gText('电话：', 'Phone: ') }}<b class="mono">{{ support.phone }}</b></span>
        <div class="item-actions">
          <a v-if="telHref" class="pill-btn" :href="telHref">{{ gText('拨打', 'Call') }}</a>
          <button type="button" class="pill-btn" @click="copyField(String(support.phone), 'phone')">{{ copiedKey === 'phone' ? gText('已复制', 'Copied') : gText('复制', 'Copy') }}</button>
        </div>
      </div>
      <div v-if="support.wechat" class="official-item">
        <span>{{ gText('企微/微信：', 'WeChat: ') }}<b class="mono">{{ support.wechat }}</b></span>
        <button type="button" class="pill-btn" @click="copyField(String(support.wechat), 'wechat')">{{ copiedKey === 'wechat' ? gText('已复制', 'Copied') : gText('复制', 'Copy') }}</button>
      </div>
      <div v-if="support.email" class="official-item">
        <span>{{ gText('邮箱：', 'Email: ') }}<b class="mono">{{ support.email }}</b></span>
        <button type="button" class="pill-btn" @click="copyField(String(support.email), 'email')">{{ copiedKey === 'email' ? gText('已复制', 'Copied') : gText('复制', 'Copy') }}</button>
      </div>
      <p v-if="support.service_hours" class="official-line">{{ gText('服务时间：', 'Hours: ') }}{{ support.service_hours }}</p>
      <p v-if="support.note" class="official-line">{{ support.note }}</p>
    </template>
  </section>

  <section class="support-path">
    <p><GuideIcon name="box" :size="19"/>{{ model ? gText('找到购买 ' + model + ' 的订单', 'Find your order for ' + model) : gText('找到实际购买的那件商品', 'Find the purchased item') }}</p>
    <p><GuideIcon name="chat" :size="19"/>{{ restricted ? gText('在亚马逊订单消息内联系卖家', 'Message the seller inside Amazon orders') : gText('点「联系卖家」，发给店铺客服', 'Tap Contact Seller and send the message') }}</p>
    <button type="button" class="link" :aria-expanded="expanded" @click="expanded = !expanded">
      {{ expanded ? gText('收起其他联系方法', 'Hide other options') : gText('找不到订单，或是别人送的？', "Can't find order or received as a gift?") }} <GuideIcon name="next" :size="15"/>
    </button>
    <p v-if="expanded">{{ gText(`请下单人通过原订单代问。${restricted ? '也可在亚马逊站内联系卖家。' : '也可以查看随箱服务卡上已有的官方联系方式，无需在这里填写个人信息。'}`, `Ask the buyer to message via the original order.${restricted ? ' Or contact the seller inside Amazon.' : ' You may also check the card inside the box — no personal info needed here.'}`) }}</p>
  </section>

  <slot />
  <button v-if="failed" class="link correct" @click="emit('correct')">{{ gText('刚才选错了，我还没检查', 'Selected wrong — I have not checked yet') }}</button>

  <section class="editor-shell">
    <div class="editor">
      <div class="editor-head">
        <label :for="inputId">{{ gText('给客服的话', 'Message for Support') }}</label>
        <button v-if="undo.length" type="button" class="link" @click="edit(undo.pop() ?? '')">
          <GuideIcon name="undo" :size="15" />{{ gText('撤销', 'Undo') }}
        </button>
        <button v-if="modelValue" type="button" class="link muted-link" @click="remove()">{{ gText('清空', 'Clear') }}</button>
      </div>

      <textarea
        ref="editor"
        :id="inputId"
        :value="modelValue"
        rows="3"
        maxlength="1000"
        :placeholder="gText('可以写下你想核实的情况', 'Write what you need help verifying')"
        @input="edit(($event.target as HTMLTextAreaElement).value)"
      />

      <label v-if="context && !trial" class="attach">
        <input type="checkbox" v-model="attach" :disabled="working" @change="resetCopy" />
        <span>{{ gText('附上当前指南信息，方便客服核对版本和步骤（不含个人信息）', 'Attach guide version & step code for faster verification (no personal info)') }}</span>
      </label>

      <button
        v-if="observation && !modelValue.includes(observation)"
        class="opt-in"
        type="button"
        :disabled="modelValue.length + observation.length > 999"
        @click="edit([modelValue, observation].filter(Boolean).join('\n'))"
      >
        <span>{{ observation }}</span><strong>{{ gText('加入我刚才的情况', 'Add my situation') }}</strong>
      </button>

      <div v-if="lines.length > 1" class="editor-head">
        <button type="button" class="link" :aria-expanded="removeOpen" @click="removeOpen = !removeOpen">
          <GuideIcon name="task" :size="15" />{{ removeOpen ? gText('收起已知情况', 'Hide lines') : gText('按句删减', 'Trim lines') }}
        </button>
      </div>
      <div v-if="removeOpen && lines.length > 1" class="remove-lines">
        <button v-for="(line, i) in lines" :key="i" type="button" :aria-label="gText('移除这句 ', 'Remove line ') + line" @click="remove(i)">
          <span>{{ line }}</span><GuideIcon name="close" :size="15" />
        </button>
      </div>
    </div>

    <textarea
      v-if="selection"
      ref="selectionEditor"
      readonly
      rows="5"
      :aria-label="gText('已核实的完整交接摘要', 'Verified handoff summary')"
      :value="selection"
    />

    <button
      class="primary-copy"
      type="button"
      :disabled="!modelValue.trim() || working || trial"
      @click="copy()"
    >
      <GuideIcon :name="copied ? 'check' : 'copy'" :size="18" />
      <span>{{ copyButtonLabel }}</span>
    </button>

    <p v-if="notice" class="caption" role="status">{{ notice }}</p>
  </section>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import { unsafeHandoffText } from './guideSafety'
import GuideIcon from './GuideIcon.vue'
import { gText } from './guideI18n'

const props = defineProps<{
  model: string
  modelValue: string
  restricted: boolean
  failed: boolean
  trial: boolean
  brand?: string
  observation?: string
  support?: Record<string, any> | null
  verify?: () => Promise<boolean>
  context?: () => Promise<string | null>
}>()
const emit = defineEmits<{ 'update:modelValue': [value: string]; correct: [] }>()

const inputId = useId()
const editor = ref<HTMLTextAreaElement>()
const selectionEditor = ref<HTMLTextAreaElement>()
const selection = ref('')
const attach = ref(Boolean(props.context && !props.trial))
const expanded = ref(false)
const removeOpen = ref(false)
const copied = ref(false)
const copiedKey = ref('')
const edited = ref(false)
const notice = ref('')
const working = ref(false)
const undo = ref<string[]>([])

const lines = computed(() => props.modelValue.split(/(?<=[。？！])[ \t]*\n?|\n+/).filter(Boolean))
const telHref = computed(() => {
  if (props.restricted) return ''
  const digits = String(props.support?.phone || '').replace(/[^\d+]/g, '')
  return digits.length >= 6 ? `tel:${digits}` : ''
})
const copyButtonLabel = computed(() => {
  if (props.trial) return gText('试走模式不复制', 'Copy disabled in trial')
  if (working.value) return gText('正在核对当前版本…', 'Verifying version…')
  if (copied.value) return gText('已复制，去原订单粘贴发送', 'Copied — paste in order chat')
  if (edited.value) return gText('重新复制，发给店铺客服', 'Copy updated message')
  return gText('一键复制，发给店铺客服', 'Copy Message for Support')
})

let active = true
onBeforeUnmount(() => { active = false })

async function copyField(value: string, key: string) {
  try {
    await navigator.clipboard.writeText(value)
    copiedKey.value = key
    notice.value = gText('已复制联系方式。', 'Contact copied.')
    setTimeout(() => { if (copiedKey.value === key) copiedKey.value = '' }, 1600)
  } catch {
    notice.value = gText('请长按选中上方联系方式进行复制。', 'Long-press the contact above to copy.')
  }
}

function resetCopy() {
  selection.value = ''
  if (copied.value) edited.value = true
  copied.value = false
  notice.value = edited.value ? gText('文字有修改，请重新复制。', 'Text changed — copy again.') : ''
}

watch(() => props.context, (next) => {
  attach.value = Boolean(next && !props.trial)
  resetCopy()
})

function edit(value: string) {
  resetCopy()
  emit('update:modelValue', value)
}

function remove(index?: number) {
  undo.value = [...undo.value.slice(-9), props.modelValue]
  edit(index === undefined ? '' : lines.value.filter((_, i) => i !== index).join('\n'))
}

async function fallbackSelect(message: string) {
  selection.value = message
  await nextTick()
  selectionEditor.value?.focus()
  selectionEditor.value?.select()
  notice.value = gText('浏览器限制自动复制，已为你全选下方文字，请长按复制后发给客服。', 'Clipboard blocked — text selected below. Long-press to copy.')
}

async function copy() {
  const text = props.modelValue
  if (!text.trim() || props.trial || working.value) return
  selection.value = ''
  if (unsafeHandoffText(text)) {
    notice.value = gText('请移除正文中的链接或粘贴的指南信息，再试一次。', 'Please remove any links or pasted guide metadata and try again.')
    return
  }
  const ctxLoader = attach.value ? props.context : undefined
  working.value = true
  let message = text
  try {
    const line = await ctxLoader?.()
    if (ctxLoader && !line) {
      notice.value = gText('无法核实这次指南信息。请从原入口重新核对，或取消附加后只复制正文。', 'Unable to verify guide context. Uncheck attach to copy message only.')
      return
    }
    if (!ctxLoader && props.verify && !(await props.verify())) return
    if (!active || props.modelValue !== text || ctxLoader !== (attach.value ? props.context : undefined)) return
    message = line ? text.trimEnd() + '\n' + line : text
    try {
      await navigator.clipboard.writeText(message)
      if (!active) return
      copied.value = props.modelValue === text
      edited.value = !copied.value
      notice.value = copied.value
        ? gText('已复制，请回到原订单会话粘贴并发送。', 'Copied. Paste and send in your original order chat.')
        : gText('文字有修改，请重新复制。', 'Text changed — copy again.')
    } catch {
      if (!active) return
      await fallbackSelect(message)
    }
  } finally {
    working.value = false
  }
}
</script>

<style scoped>
.official-card { display:grid; gap:8px; padding:14px; background:#fff; border:1px solid #EAECF0; border-radius:12px; font-size:13px; color:#111827; }
.official-head { display:flex; justify-content:space-between; align-items:center; gap:8px; }
.official-head small { color:#6B7280; font-size:12px; }
.official-line { margin:0; color:#4B5563; line-height:1.5; }
.official-item { display:flex; justify-content:space-between; align-items:center; gap:8px; flex-wrap:wrap; }
.item-actions { display:flex; align-items:center; gap:6px; }
.mono { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-weight:600; }
.pill-btn { display:inline-flex; align-items:center; justify-content:center; min-height:30px; padding:0 11px; border-radius:999px; border:1px solid #EAECF0; background:#F9FAFB; color:#111827; font-size:12px; font-weight:500; text-decoration:none; }
.support-path { border-top: 1px solid #EAECF0; padding: 8px 0 4px; }
.support-path p { display: flex; gap: 10px; padding: 6px 0; align-items: center; margin-bottom: 2px; }
.support-path svg { color: #566070; }
.support-path button svg { color: #2563EB; transform: rotate(90deg); }
.editor-shell { display: grid; grid-template-columns: minmax(0,1fr); gap: 10px; }
.editor { display: grid; grid-template-columns: minmax(0,1fr); padding: 13px 14px; gap: 10px; background: white; border: 1px solid #EAECF0; border-radius: 12px; }
.editor-head, .link, .primary-copy { display: flex; align-items: center; }
.editor-head { gap: 12px; justify-content: space-between; }
.editor-head label { flex: 1; font-weight: 650; font-size: 14px; color: #111827; }
.attach { display: flex; align-items: flex-start; gap: 7px; font-size: 12.5px; color: #4B5563; line-height: 1.4; min-height: 28px; }
.attach input[type='checkbox'] { margin-top: 1px; width: 15px; height: 15px; accent-color: #2563EB; flex-shrink: 0; }
.link { gap: 4px; min-height: 30px; color: #2563EB; font-size: 12.5px; background: transparent; padding: 0; }
.muted-link { color: #6B7280; }
.correct { justify-content: center; }
textarea { box-sizing: border-box; width: 100%; min-width: 0; min-height: 92px; field-sizing: content; max-height: 35dvh; padding: 10px; font-size: 16px; line-height: 1.55; resize: vertical; border: 1px solid #EAECF0; border-radius: 8px; scroll-margin-block: 90px; color: #111827; background: #F9FAFB; }
.remove-lines { display: grid; }
.remove-lines button { display: flex; align-items: center; gap: 8px; text-align: left; justify-content: space-between; padding: 8px 0; border-top: 1px solid #EAECF0; font-size: 13px; color: #111827; background: transparent; }
.opt-in { display: grid; gap: 2px; color: #566070; text-align: left; font-size: 13px; background: #F9FAFB; border: 1px dashed #CBD5E1; border-radius: 8px; padding: 9px 10px; }
.opt-in strong { color: #2563EB; font-weight: 500; }
.primary-copy { justify-content: center; gap: 8px; min-height: 56px; padding: 0 16px; font-size: 16px; font-weight: 600; border-radius: 10px; background: #111827; color: white; }
.primary-copy:disabled { opacity: 0.45; cursor: default; }
.caption { margin: 0; font-size: 12px; text-align: center; color: #2563EB; line-height: 1.45; }
</style>
