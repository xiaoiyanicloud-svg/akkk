<template>
  <section v-if="support" class="official-card">
    <div class="official-head">
      <strong>{{ support.label || '官方服务信息' }}</strong>
      <small>{{ support.merchant_name || '' }}</small>
    </div>
    <p v-if="restricted" class="official-line">请在亚马逊原订单消息内联系卖家，切勿使用站外联系方式。</p>
    <template v-else>
      <p v-if="support.support_channel" class="official-line">服务渠道：{{ support.support_channel }}</p>
      <div v-if="support.phone" class="official-item">
        <span>电话：<b>{{ support.phone }}</b></span>
        <button type="button" class="link" @click="copyField(String(support.phone), 'phone')">{{ copiedKey === 'phone' ? '已复制' : '复制' }}</button>
      </div>
      <div v-if="support.wechat" class="official-item">
        <span>企微/微信：<b>{{ support.wechat }}</b></span>
        <button type="button" class="link" @click="copyField(String(support.wechat), 'wechat')">{{ copiedKey === 'wechat' ? '已复制' : '复制' }}</button>
      </div>
      <div v-if="support.email" class="official-item">
        <span>邮箱：<b>{{ support.email }}</b></span>
        <button type="button" class="link" @click="copyField(String(support.email), 'email')">{{ copiedKey === 'email' ? '已复制' : '复制' }}</button>
      </div>
      <p v-if="support.service_hours" class="official-line">服务时间：{{ support.service_hours }}</p>
      <p v-if="support.note" class="official-line">{{ support.note }}</p>
    </template>
  </section>
  <section class="support-path">
    <p><GuideIcon name="box" :size="19"/>{{ model ? '找到购买 ' + model + ' 的订单' : '找到实际购买的那件商品' }}</p>
    <p><GuideIcon name="chat" :size="19"/>{{ restricted ? '在亚马逊订单消息内联系卖家' : '点「联系卖家」，发给店铺客服' }}</p>
    <button type="button" class="link" :aria-expanded="expanded" @click="expanded = !expanded">
      {{ expanded ? '收起其他联系方法' : '找不到订单，或是别人送的？' }} <GuideIcon name="next" :size="15"/>
    </button>
    <p v-if="expanded">请下单人通过原订单代问。{{ restricted ? '也可在亚马逊站内联系卖家。' : '也可以查看随箱服务卡上已有的官方联系方式，无需在这里填写个人信息。' }}</p>
  </section>
  <slot />
  <button v-if="failed" class="link correct" @click="emit('correct')">刚才选错了，我还没检查</button>
  <section class="editor">
    <div class="editor-head">
      <label :for="inputId">给客服的话</label>
      <button v-if="undo.length" type="button" class="link" @click="edit(undo.pop() ?? '')">
        <GuideIcon name="undo" :size="16" />撤销删除
      </button>
      <button type="button" class="link" :disabled="!modelValue" @click="remove()">清空</button>
    </div>
    <textarea ref="editor" :id="inputId" :value="modelValue" rows="3" maxlength="1000"
      @input="edit(($event.target as HTMLTextAreaElement).value)" placeholder="可以写下你想核实的情况" />
    <label v-if="context && !trial" class="attach">
      <input type="checkbox" v-model="attach" :disabled="working" @change="resetCopy" />
      附上当前指南信息，方便客服核对版本和步骤
    </label>
    <button v-if="observation && !modelValue.includes(observation)" class="opt-in" type="button"
      :disabled="modelValue.length + observation.length > 999"
      @click="edit([modelValue, observation].filter(Boolean).join('\n'))">
      <span>{{ observation }}</span><strong>加入我刚才的情况</strong>
    </button>
    <div v-if="modelValue" class="editor-head">
      <button v-if="lines.length > 1" type="button" class="link" :aria-expanded="removeOpen" @click="removeOpen = !removeOpen">
        <GuideIcon name="task" :size="16" />{{ removeOpen ? '收起已知情况' : '按句删减' }}
      </button>
      <button type="button" class="link" :disabled="working || trial" @click="copy()">
        <GuideIcon name="copy" :size="16" />{{ trial ? '试走不复制' : copied ? '已复制' : edited ? '复制新内容' : '复制摘要' }}
      </button>
    </div>
    <div v-if="removeOpen && lines.length > 1" class="remove-lines">
      <button v-for="(line, i) in lines" :key="i" type="button" :aria-label="'移除这句 ' + line"
        @click="remove(i)"><span>{{ line }}</span><GuideIcon name="close" :size="15" /></button>
    </div>
  </section>
  <textarea v-if="selection" ref="selectionEditor" readonly rows="5" aria-label="已核实的完整交接摘要" :value="selection" />
  <button class="select-all" type="button" :disabled="!modelValue.trim() || working || trial" @click="copy(true)">
    <GuideIcon name="copy" :size="17" />选中整段，方便复制
  </button>
  <p class="caption" role="status">{{ notice || '只在这里编辑，不会自动发送。' }}</p>
</template>

<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, ref, useId, watch } from 'vue'
import { unsafeHandoffText } from './guideSafety'
import GuideIcon from './GuideIcon.vue'

const props = defineProps<{
  model: string
  modelValue: string
  restricted: boolean
  failed: boolean
  trial: boolean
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
const attach = ref(false)
const expanded = ref(false)
const removeOpen = ref(false)
const copied = ref(false)
const copiedKey = ref('')
const edited = ref(false)
async function copyField(value: string, key: string) {
  try {
    await navigator.clipboard.writeText(value)
    copiedKey.value = key
    setTimeout(() => { if (copiedKey.value === key) copiedKey.value = '' }, 1600)
  } catch {
    notice.value = '请长按选中上方联系方式进行复制。'
  }
}
const notice = ref('')
const working = ref(false)
const undo = ref<string[]>([])
const lines = computed(() => props.modelValue.split(/(?<=[。？！])[ \t]*\n?|\n+/).filter(Boolean))
let active = true
onBeforeUnmount(() => { active = false })

function resetCopy() {
  selection.value = ''
  if (copied.value) edited.value = true
  copied.value = false
  notice.value = edited.value ? '文字有修改，之前的剪贴板内容不会更新。' : ''
}
watch(() => props.context, () => { attach.value = false; resetCopy() })
function edit(value: string) {
  resetCopy()
  emit('update:modelValue', value)
}
function remove(index?: number) {
  undo.value = [...undo.value.slice(-9), props.modelValue]
  edit(index === undefined ? '' : lines.value.filter((_, i) => i !== index).join('\n'))
}
async function copy(selectOnly = false) {
  const text = props.modelValue
  if (!text.trim() || props.trial || working.value) return
  selection.value = ''
  if (unsafeHandoffText(text)) {
    notice.value = '请移除正文中的链接或粘贴的指南信息，再试一次。'
    return
  }
  const context = attach.value ? props.context : undefined
  working.value = true
  try {
    const line = await context?.()
    if (context && !line) {
      notice.value = '无法核实这次指南信息。请从原入口重新核对，或取消附加后只复制正文。'
      return
    }
    if (!context && props.verify && !(await props.verify())) return
    if (!active || props.modelValue !== text || context !== (attach.value ? props.context : undefined)) return
    const message = line ? text.trimEnd() + '\n' + line : text
    if (selectOnly) {
      if (line) selection.value = message
      await nextTick()
      const field = line ? selectionEditor.value : editor.value
      field?.focus()
      field?.select()
      notice.value = '已选中，请长按选择复制。'
      return
    }
    await navigator.clipboard.writeText(message)
    if (!active) return
    copied.value = props.modelValue === text
    edited.value = !copied.value
    notice.value = copied.value ? '已复制，请回到原会话粘贴并发送。' : '文字有修改，请重新复制。'
  } catch {
    notice.value = '没能自动复制，请选中文字后长按复制。'
  } finally {
    working.value = false
  }
}
</script>

<style scoped>
.attach { display:flex; align-items:center; gap:8px; font-size:13px; color:#374151; min-height:44px; }
.official-card { display:grid; gap:6px; padding:12px 14px; background:#fff; border:1px solid #EAECF0; border-radius:12px; font-size:13px; color:#111827; }
.official-head { display:flex; justify-content:space-between; align-items:center; gap:8px; }
.official-head small { color:#6B7280; font-size:12px; }
.official-line { margin:0; color:#4B5563; line-height:1.5; }
.official-item { display:flex; justify-content:space-between; align-items:center; gap:8px; }
.official-item .link { min-height:28px; }
.support-path { border-top: 1px solid #EAECF0; padding: 8px 0 4px; }
.support-path p { display: flex; gap: 10px; padding: 6px 0; align-items: center; margin-bottom: 2px; }
.support-path svg { color: #566070; }
.support-path button svg { color: #2563EB; transform: rotate(90deg); }
.editor { display: grid; grid-template-columns: minmax(0,1fr); padding: 14px; gap: 10px; background: white; border: 1px solid #EAECF0; border-radius: 12px; }
.editor-head, .link, .select-all { display: flex; align-items: center; }
.editor-head { gap: 12px; justify-content: space-between; }
.editor-head label { flex: 1; font-weight: 650; }
.link { gap: 4px; min-height: 40px; color: #2563EB; font-size: 13px; }
.correct { justify-content: center; }
textarea { box-sizing: border-box; width: 100%; min-width: 0; min-height: 105px; field-sizing: content; max-height: 35dvh; padding: 10px; font-size: 16px; line-height: 1.6; resize: vertical; border: 1px solid #EAECF0; border-radius: 6px; scroll-margin-block: 90px; color: #111827; background: #F9FAFB; }
.remove-lines { display: grid; }
.remove-lines button { display: flex; align-items: center; gap: 8px; text-align: left; justify-content: space-between; padding: 8px 0; border-top: 1px solid #EAECF0; font-size: 13px; }
.opt-in { display: grid; gap: 2px; color: #566070; text-align: left; font-size: 13px; }
.opt-in strong { color: #2563EB; font-weight: 500; }
.select-all { justify-content: center; gap: 8px; min-height: 56px; font-size: 16px; font-weight: 600; border-radius: 10px; background: #111827; color: white; }
.caption { font-size: 12px; text-align: center; color: #566070; }
</style>
