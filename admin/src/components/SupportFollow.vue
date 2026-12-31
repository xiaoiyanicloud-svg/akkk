<template>
  <section class="follow-desk">
    <header>
      <h1>{{ loc.bi('待跟进', 'Follow-Ups') }}</h1>
      <div class="actions">
        <button @click="reload" :disabled="busy">{{ loc.bi('刷新清单', 'Refresh') }}</button>
        <button @click="emit('back')">{{ loc.bi('返回' + ticket, 'Back to ' + ticket) }}</button>
      </div>
    </header>
    <p role="status" v-if="notice">{{ notice }}</p>
    <article v-if="!rows.length && !notice" class="empty">
      <strong>{{ busy ? loc.bi('正在读取本店跟进…', 'Loading follow-ups…') : loc.bi('没有待跟进的接待', 'No open follow-ups') }}</strong>
      <p>{{ loc.bi('遇到实物差异或操作未解决时，可在当前接待中登记。', 'Log a follow-up from Live Support when an issue needs verification.') }}</p>
    </article>
    <article v-for="row in rows" :key="row.id" class="follow-card" :aria-label="loc.bi('跟进 ', 'Follow-up ') + tag(row)">
      <header>
        <strong>{{ loc.bi('跟进 ', 'Follow-up ') }}{{ tag(row) }} / {{ row.code }} · {{ labels[row.issue] }}</strong>
        <small>{{ row.mine ? loc.bi('本人登记', 'Created by you') : loc.bi('本店同事登记', 'Created by teammate') }}</small>
      </header>
      <div class="detail">
        <small>{{ loc.bi('接待 ', 'Session ') }}{{ String(row.session_no).padStart(2,'0') }} · {{ channels[row.channel] }} · {{ loc.bi(`登记时第 ${row.release_no} 版`, `v${row.release_no}`) }} · {{ new Date(row.created).toLocaleString(loc.isEn ? 'en-US' : 'zh-CN') }}</small>
        <p class="summary">{{ directions[row.issue] }}</p>
        <template v-if="selected === row.id">
          <p class="error" role="alert" v-if="error">{{ error }}</p>
          <template v-if="review">
            <p>{{ loc.bi(`已核对第 ${review.release_no} 版`, `Verified v${review.release_no}`) }} · {{ channels[review.channel] }}<template v-if="review.title"> · {{ review.title }}</template></p>
            <p v-if="review.answer" class="summary read-only" @copy.prevent>{{ loc.bi('新版依据 · ', 'Updated basis · ') }}{{ review.answer }}</p>
            <p v-if="review.updated">{{ loc.bi('已换版。需复制正式回复时，请在接待页按新版指南重新核对。', 'Edition updated. Re-verify in Live Support before copying an official reply.') }}</p>
            <p>{{ loc.bi(`请确认已在原会话答复「${tag(row)}」，不会发送消息或更改当前接待。`, `Confirm you replied to "${tag(row)}" in the original chat. No message is sent here.`) }}</p>
            <div class="actions">
              <button class="primary" :disabled="busy" @click="finish(row)">{{ loc.bi('确认结束 ', 'Close ') }}{{ tag(row) }}</button>
              <button :disabled="busy" @click="reset">{{ loc.bi('暂不结束', 'Keep open') }}</button>
            </div>
          </template>
          <template v-else-if="!busy">
            <label>{{ loc.bi('买家重新分享的指南信息', 'Updated guide context from buyer') }}
              <textarea v-model="updated" autocomplete="off" spellcheck="false" rows="2" maxlength="2400"
                :placeholder="loc.bi('仅核对【指南上下文】一行，不提交对话原文', 'Paste only the guide context line, no chat transcript')" />
            </label>
            <label v-if="row.issue === 'different'">
              <input type="checkbox" v-model="verifiedItem" /> {{ loc.bi('已回本次原会话确认买家重新核对了实物和款式', 'Confirmed buyer re-checked physical item and variant') }}
            </label>
            <div class="actions">
              <button class="primary" @click="check(row)" :disabled="!updated.trim() || (row.issue === 'different' && !verifiedItem)">{{ loc.bi('核对新版答案', 'Verify Updated Answer') }}</button>
              <button @click="reset">{{ loc.bi('保留待跟进', 'Keep Open') }}</button>
            </div>
          </template>
          <p v-else>{{ loc.bi('正在复核本单…', 'Verifying…') }}</p>
        </template>
        <button v-else class="primary" :disabled="busy" @click="check(row)">
          {{ row.issue === 'different' ? loc.bi('核对新版答案', 'Verify Updated Answer') : loc.bi('登记已在原会话答复', 'Mark Replied in Chat') }}
        </button>
      </div>
    </article>
  </section>
</template>

<script setup lang="ts">
import { computed, ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { ApiError, authFetch } from '../utils/api'
import { useLocaleStore } from '../stores/useLocaleStore'
import { parseHandoff, type GuideScope } from './supportContext'
import { isGuideHazard } from '@shared/task-runner/guideSafety'

const loc = useLocaleStore()
const labels = computed(() => ({
  tried: loc.bi('已试仍未解决', 'Tried, still unresolved'),
  different: loc.bi('实物与指南不同', 'Differs from guide'),
  verify: loc.bi('需要人工核实', 'Needs verification'),
}))
const directions = computed(() => ({
  tried: loc.bi('已尝试过，仍未解决。请按编号回原会话接手，不要重复要求买家操作。', 'Already tried and unresolved. Take over in the original chat without repeating steps.'),
  different: loc.bi('实物与指南不一致。等待负责人核实并发布后，用买家重新分享的指南核对。不要推断型号。', 'Physical item differs from guide. Wait for updated release and re-verify with fresh context.'),
  verify: loc.bi('回原会话核对疑问和接手人，缺少依据请继续交负责人核实。', 'Verify the question in the original chat; escalate to the owner if evidence is missing.'),
}))
const channels = computed(() => ({
  unknown: loc.bi('渠道未核实 · 仅文字', 'Unverified · Text only'),
  restricted: loc.bi('仅站内支持', 'Platform only'),
  direct: loc.bi('国内直销', 'Direct store'),
}))
type IssueKey = 'tried' | 'different' | 'verify'
type ChannelKey = 'unknown' | 'restricted' | 'direct'
type Row = { id:string; issue:IssueKey; channel:ChannelKey; code:string
  mine:boolean; release_no:number; session_no:number; created:string }
type Review = { review:string; release_no:number; title:string; answer:string; updated:boolean; channel:ChannelKey }
const props = defineProps<{active:boolean; ticket:string}>()
const emit = defineEmits<{back:[]; closed:[id:string]; count:[n:number]}>()
const rows = ref<Row[]>([])
const busy = ref(false), selected = ref(''), notice = ref(''), error = ref(''), updated = ref('')
const review = ref<Review>()
const verifiedItem = ref(false)
watch(updated, () => { verifiedItem.value = false }, {flush:'sync'})
let newScope: GuideScope | undefined
let request = 0
const endpoint = '/api/merchant/support/follow-ups'
const tag = (row:Row) => (row.issue === 'different' ? 'B' : 'F') + row.id.slice(0,8).toUpperCase()
function reset() {
  ++request
  selected.value = error.value = updated.value = ''
  verifiedItem.value = false
  busy.value = false
  review.value = newScope = undefined
}
async function reload() {
  reset()
  notice.value = ''
  const id = request
  busy.value = true
  rows.value = []
  try {
    const list = await authFetch<Row[]>(endpoint, {cache:'no-store'})
    if (id !== request) return
    rows.value = list
    emit('count', list.length)
  } catch {
    if (id === request) {
      notice.value = loc.bi('未能读取本店清单，请联网后刷新。', 'Failed to load follow-ups. Reconnect and refresh.')
      emit('count', 0)
    }
  } finally {
    if (id === request) busy.value = false
  }
}
function post<T>(row:Row, action:string, body:unknown) {
  return authFetch<T>(endpoint+'/'+row.id+'/'+action,{
    method:'POST', headers:{'Content-Type':'application/json'}, body:JSON.stringify(body),
  })
}
async function check(row:Row) {
  if (busy.value || !props.active) return
  const pasted = selected.value === row.id ? updated.value.trim() : ''
  const verified = verifiedItem.value
  reset()
  notice.value = ''
  selected.value = row.id
  if (pasted && isGuideHazard(pasted)) {
    error.value = loc.bi('请先停止操作，回原会话转交专业人员。', 'Stop immediately and escalate to a qualified professional.')
    return
  }
  if (pasted) {
    newScope = parseHandoff(pasted)
    if (!newScope) {
      error.value = loc.bi('未找到完整的指南信息，请重新复制。', 'No complete guide context found. Please copy again.')
      return
    }
  }
  busy.value = true
  const id = request
  try {
    const result = await post<Review>(row,'review',{updated:newScope,verified_item:verified})
    if (id === request) {
      verifiedItem.value = verified
      review.value = result
    }
  } catch (e) {
    if (id === request) error.value = e instanceof ApiError && [409,404].includes(e.status)
      ? e.message : loc.bi('当前指南暂不能核对，请联系负责人，稍后刷新。', 'Cannot verify this guide right now. Contact the owner and refresh later.')
  } finally {
    if (id === request) busy.value = false
  }
}
async function finish(row:Row) {
  if (busy.value || !props.active || !review.value || selected.value !== row.id) return
  busy.value = true
  const id = request
  try {
    const result = await post<{closed:string}>(row,'close',{
      review:review.value.review,updated:newScope,verified_item:verifiedItem.value,confirmed:true,
    })
    if (id !== request || result.closed !== row.id) return
    reset()
    rows.value = rows.value.filter(r => r.id !== row.id)
    emit('closed',row.id)
    emit('count',rows.value.length)
    notice.value = loc.bi('已结束 ', 'Closed ') + tag(row) + loc.bi('，当前接待未更改。', '. Active session unchanged.')
  } catch {
    if (id === request) {
      reset()
      notice.value = loc.bi('结束结果未确认。请先刷新清单，核对本单与在用版本后再处理。', 'Close not confirmed. Refresh and verify before retrying.')
    }
  }
}
function refresh() {
  if (!props.active || document.hidden) reset()
  else void reload()
}
watch(() => props.active, refresh)
onMounted(() => {
  void reload()
  document.addEventListener('visibilitychange', refresh)
  window.addEventListener('offline', reset)
})
onBeforeUnmount(() => {
  reset()
  document.removeEventListener('visibilitychange', refresh)
  window.removeEventListener('offline', reset)
})
</script>

<style scoped>
.follow-desk{max-width:930px;margin:auto;padding:22px;color:#111827;font-size:14px;line-height:1.6;display:grid;gap:14px;overflow-wrap:anywhere}
header,.actions{display:flex;gap:12px;align-items:center;justify-content:space-between;flex-wrap:wrap}
h1{font-size:24px;font-weight:650;margin:0}
article{background:white;border:1px solid #eaecf0;border-radius:9px;overflow:hidden;min-width:0}
article header{background:#f9fafb;padding:11px 16px;border-bottom:1px solid #eaecf0}
.detail,.empty{display:grid;gap:13px;padding:16px}
.summary{background:#f9fafb;border-left:2px solid #eaecf0;padding:14px}
.read-only{user-select:none}
.error{color:#9a3412}
small,label{font-size:13px;color:#475569}
textarea{display:block;resize:vertical;width:100%;border:1px solid #cdd0d5;padding:8px 12px;border-radius:6px;margin-top:6px}
button{font:inherit;font-size:13px;min-height:36px;cursor:pointer;color:#2563eb}
.primary{background:#111827;color:white;min-height:42px;padding:8px 14px;border-radius:6px;font-weight:600;flex:1}
button:disabled{opacity:.5;cursor:default}
button:focus-visible,textarea:focus-visible{outline:2px solid #2563eb;outline-offset:2px}
@media(max-width:640px){.follow-desk{padding:14px}.detail{padding:13px}}
</style>
