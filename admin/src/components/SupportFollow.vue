<template>
  <section class="follow-desk">
    <header>
      <h1>待跟进</h1>
      <div class="actions">
        <button @click="reload" :disabled="busy">刷新清单</button>
        <button @click="emit('back')">返回{{ ticket }}</button>
      </div>
    </header>
    <p role="status" v-if="notice">{{ notice }}</p>
    <article v-if="!rows.length && !notice" class="empty">
      <strong>{{ busy ? '正在读取本店跟进…' : '没有待跟进的接待' }}</strong>
      <p>遇到实物差异或操作未解决时，可在当前接待中登记。</p>
    </article>
    <article v-for="row in rows" :key="row.id" class="follow-card" :aria-label="'跟进 '+tag(row)">
      <header>
        <strong>跟进 {{ tag(row) }}　/　{{ row.code }} · {{ labels[row.issue] }}</strong>
        <small>{{ row.mine ? '本人登记' : '本店同事登记' }}</small>
      </header>
      <div class="detail">
        <small>接待 {{ String(row.session_no).padStart(2,'0') }}　·　{{ channels[row.channel] }}　·　登记时第 {{ row.release_no }} 版　·　{{ new Date(row.created).toLocaleString('zh-CN') }}</small>
        <p class="summary">{{ directions[row.issue] }}</p>
        <template v-if="selected === row.id">
          <p class="error" role="alert" v-if="error">{{ error }}</p>
          <template v-if="review">
            <p>已核对第 {{ review.release_no }} 版 · {{ channels[review.channel] }}<template v-if="review.title"> · {{ review.title }}</template></p>
            <p v-if="review.answer" class="summary read-only" @copy.prevent>新版依据 · {{ review.answer }}</p>
            <p v-if="review.updated">已换版。需复制正式回复时，请在接待页按新版指南重新核对。</p>
            <p>请确认已在原会话答复「{{ tag(row) }}」，不会发送消息或更改当前接待。</p>
            <div class="actions">
              <button class="primary" :disabled="busy" @click="finish(row)">确认结束 {{ tag(row) }}</button>
              <button :disabled="busy" @click="reset">暂不结束</button>
            </div>
          </template>
          <template v-else-if="!busy">
            <label>买家重新分享的指南信息
              <textarea v-model="updated" autocomplete="off" spellcheck="false" rows="2" maxlength="2400"
                placeholder="仅核对【指南上下文】一行，不提交对话原文" />
            </label>
            <label v-if="row.issue === 'different'">
              <input type="checkbox" v-model="verifiedItem" /> 已回本次原会话确认买家重新核对了实物和款式
            </label>
            <div class="actions">
              <button class="primary" @click="check(row)" :disabled="!updated.trim() || (row.issue === 'different' && !verifiedItem)">核对新版答案</button>
              <button @click="reset">保留待跟进</button>
            </div>
          </template>
          <p v-else>正在复核本单…</p>
        </template>
        <button v-else class="primary" :disabled="busy" @click="check(row)">
          {{ row.issue === 'different' ? '核对新版答案' : '登记已在原会话答复' }}
        </button>
      </div>
    </article>
  </section>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onBeforeUnmount } from 'vue'
import { ApiError, authFetch } from '../utils/api'
import { parseHandoff, type GuideScope } from './supportContext'
import { isGuideHazard } from '@shared/task-runner/guideSafety'

const labels = { tried:'已试仍未解决', different:'实物与指南不同', verify:'需要人工核实' }
const directions = {
  tried:'已尝试过，仍未解决。请按编号回原会话接手，不要重复要求买家操作。',
  different:'实物与指南不一致。等待负责人核实并发布后，用买家重新分享的指南核对。不要推断型号。',
  verify:'回原会话核对疑问和接手人，缺少依据请继续交负责人核实。',
}
const channels = { unknown:'渠道未核实 · 仅文字', restricted:'仅站内支持', direct:'国内直销' }
type Row = { id:string; issue:keyof typeof labels; channel:keyof typeof channels; code:string
  mine:boolean; release_no:number; session_no:number; created:string }
type Review = { review:string; release_no:number; title:string; answer:string; updated:boolean; channel:keyof typeof channels }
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
      notice.value = '未能读取本店清单，请联网后刷新。'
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
    error.value = '请先停止操作，回原会话转交专业人员。'
    return
  }
  if (pasted) {
    newScope = parseHandoff(pasted)
    if (!newScope) {
      error.value = '未找到完整的指南信息，请重新复制。'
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
      ? e.message : '当前指南暂不能核对，请联系负责人，稍后刷新。'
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
    notice.value = '已结束 '+tag(row)+'，当前接待未更改。'
  } catch {
    if (id === request) {
      reset()
      notice.value = '结束结果未确认。请先刷新清单，核对本单与在用版本后再处理。'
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
