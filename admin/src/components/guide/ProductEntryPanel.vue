<template>
  <details class="entries" @toggle="toggle">
    <summary>机身码与客服入口</summary>
    <div class="box">
      <p>机身只贴原来的主码。附加入口沿用本款的正式内容，换版或暂停时一同生效。</p>
      <p v-if="channel === 'AMAZON_PURE_SUPPORT'">仅供站内核对，不生成外发链接。</p>
      <div v-if="error" role="alert" class="warn">
        {{ error }}
        <button v-if="conflict" class="plain" type="button" :disabled="busy" @click="emit('verify')">重新核对版本</button>
      </div>
      <div v-if="notice" role="status" class="note">{{ notice }}</div>
      <div class="row between">
        <b>{{ model }} · {{ loaded ? rows.length + ' 个入口' : '入口清单' }}</b>
        <button v-if="!conflict" class="plain" type="button" :disabled="busy" @click="refresh">{{ busy ? '正在核对…' : '刷新入口' }}</button>
      </div>
      <ul v-if="loaded">
        <li v-for="entry of rows" :key="entry.entry_id">
          <span><b>{{ kindLabel(entry) }}</b>　{{ entry.token_key }}</span>
          <small>{{ scopeLabel(entry.channel_limit) }} · {{ statusLabel(entry) }}</small>
        </li>
      </ul>
      <p v-if="loaded && !eventId">正式版本签发后可登记新的客服入口。停发期间所有入口均不提供指导。</p>
      <p v-else-if="loaded && !canCreate">需要先核对主码和发布渠道，请重新进入版本记录。</p>
      <button v-else-if="canCreate && !editing && !conflict" class="cmd" type="button" :disabled="busy" @click="begin">登记客服入口</button>
      <form v-if="editing && canCreate" @submit.prevent="submit">
        <label>客服入口短码
          <input v-model.trim="token" aria-label="客服入口短码" placeholder="字母、数字、下划线或短横线" maxlength="96"
            :disabled="busy || !!pending" autocapitalize="off" autocomplete="off" spellcheck="false" />
        </label>
        <p v-if="token && !valid">短码只支持英文字母、数字、下划线或短横线。</p>
        <p v-else-if="taken">本款已有这个短码，可直接核对上方入口。</p>
        <p v-else>仅用于{{ scopeLabel(channel) }}，按小写保存。登记后永久占用，不替换主码。</p>
        <label class="consent"><input type="checkbox" v-model="agreed" :disabled="busy || !!pending" />已核对机型、渠道和短码</label>
        <div class="row">
          <button v-if="pending" type="button" class="cmd" :disabled="busy" @click="refresh">核对登记结果</button>
          <button v-else type="submit" class="cmd main" :disabled="busy || conflict || !valid || !agreed || taken">确认登记</button>
          <button type="button" class="plain" :disabled="busy" @click="cancel">取消</button>
        </div>
      </form>
    </div>
  </details>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { apiListProductEntries, apiRegisterChannelEntry, ApiError } from '../../utils/api'
import type { ProductEntryDTO } from '../../types'

const props = defineProps<{ productId: string, model: string, channel: string, eventId?: string }>()
const emit = defineEmits<{ verify: [] }>()
const conflict = ref(false)
const rows = ref<ProductEntryDTO[]>([])
const token = ref('')
const pending = ref('')
const notice = ref('')
const error = ref('')
const loaded = ref(false)
const busy = ref(false)
const agreed = ref(false)
const editing = ref(false)
const normalized = computed(() => token.value.toLowerCase())
const valid = computed(() => /^[a-zA-Z0-9_-]{1,96}$/.test(token.value))
const taken = computed(() => rows.value.some(row => row.token_key === normalized.value))
const canCreate = computed(() => loaded.value && !!props.eventId &&
  ['STANDARD_DIRECT', 'AMAZON_PURE_SUPPORT'].includes(props.channel) &&
  rows.value.filter(row => row.kind === 'primary' && row.status === 'active').length === 1)
watch(token, () => { agreed.value = false })
function scopeLabel(value: string | null) {
  return !value ? '随本款渠道' : value === 'STANDARD_DIRECT' ? '直销' :
    value === 'AMAZON_PURE_SUPPORT' ? '亚马逊站内' : '渠道待核'
}
function kindLabel(row: ProductEntryDTO) {
  return row.kind === 'primary' ? '机身主码' : row.kind === 'legacy_alias' ? '历史别名' : '客服入口'
}
function statusLabel(row: ProductEntryDTO) {
  return row.status === 'retired' ? '已停用' : row.status === 'reserved' ? '已预留' : '已登记'
}
function toggle(e: Event) {
  if ((e.target as HTMLDetailsElement).open && !busy.value && !conflict.value) void refresh()
}
function begin() {
  error.value = notice.value = ''
  editing.value = true
}
function cancel() {
  editing.value = agreed.value = false
  pending.value = token.value = ''
}
async function readBack() {
  const response = await apiListProductEntries(props.productId)
  rows.value = response.items.filter(e => e.product_id === props.productId)
  loaded.value = true
  if (!pending.value) return
  const match = rows.value.find(e => e.token_key === pending.value && e.kind === 'channel_entry' &&
    e.channel_limit === props.channel && e.status === 'active')
  if (match) {
    notice.value = '已核对客服入口 ' + match.token_key + '。可在模拟买家提问中选择此入口。'
    error.value = ''
    cancel()
  } else {
    pending.value = ''
    agreed.value = false
    error.value ||= '尚未查到匹配的登记，请核对版本与短码再试。'
  }
}
async function refresh() {
  if (busy.value) return
  busy.value = true
  error.value = notice.value = ''
  try { await readBack() }
  catch { error.value = '无法核对入口清单，请刷新入口后再操作。'; loaded.value = false }
  finally { busy.value = false }
}
async function submit() {
  const { eventId, channel, productId } = props
  if (!canCreate.value || conflict.value || !eventId || !agreed.value || busy.value || pending.value || !valid.value || taken.value ||
      (channel !== 'STANDARD_DIRECT' && channel !== 'AMAZON_PURE_SUPPORT')) return
  busy.value = true
  error.value = notice.value = ''
  pending.value = normalized.value
  try {
    try {
      await apiRegisterChannelEntry(productId, { token_key: pending.value, expected_event_id: eventId, channel_limit: channel })
    } catch (err) {
      if (err instanceof ApiError && err.status < 500) {
        pending.value = ''
        agreed.value = false
        conflict.value = err.status === 409
        error.value = err.message
        return
      }
    }
    await readBack()
  } catch {
    error.value = '登记结果未确认，请先核对登记结果。'
  } finally { busy.value = false }
}
</script>

<style scoped>
.entries{border-top:1px solid #EAECF0;font-size:13px;min-width:0}
summary{padding:13px 16px;cursor:pointer;font-weight:600;color:#111827}
.box,form{display:grid;gap:10px;grid-template-columns:minmax(0,1fr)}
.box{padding:0 16px 16px}
p,small{margin:0;color:#475467;line-height:1.6}
ul{margin:0;padding:0;list-style:none}
li{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:4px 14px;padding:9px 0;border-bottom:1px solid #EAECF0;overflow-wrap:anywhere}
label{display:grid;gap:5px;min-width:0}
label input:not([type=checkbox]){border:1px solid #D0D5DD;border-radius:6px;min-width:0;padding:10px;font-size:14px}
.consent{display:flex;align-items:center;min-height:36px}
.consent input{width:16px;height:16px;accent-color:#2563EB}
button{justify-self:start}
</style>
