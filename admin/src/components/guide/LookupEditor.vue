<template>
  <GuideProgress :step="mode === 'edit' ? 1 : 2" />
  <div v-if="stale" role="alert" class="warn stack">
    <b>工作稿已更新，保留了你刚才的选择。</b>
    <p>打开时为修订 {{ initialRev }}，当前为修订 {{ draft?.rev || 0 }} · {{ draft?.marking }}，{{ draft?.tech ? '技术已登记' : '技术待核准' }}。</p>
    <div class="row"><button class="cmd" @click="adopt(false)">使用最新稿</button>
      <button v-if="mode === 'edit'" class="plain" @click="adopt(true)">保留选择，按最新稿重新核对</button></div>
  </div>
  <div v-if="error" class="warn row between" role="alert">{{ error }}<button class="plain" @click="emit('reload')">重新核对状态</button></div>
  <template v-if="mode === 'edit'">
    <div class="row between"><h1>核对{{ variant }}款的耗材</h1><button class="plain" @click="emit('navigate','operation')">回看买家答案</button></div>
    <div class="cols2">
      <article class="work">
        <div class="band row between"><b>厂家原表</b><button class="plain" @click="showPhotos = !showPhotos">{{ showPhotos ? '收起' : '看实物' }}</button></div>
        <div class="pad col">
          <button v-if="photo && urls[photo.binding_id]" class="drawing" @click="emit('inspect',photo)">
            <img :src="urls[photo.binding_id]" :alt="variant+'款面板实物图'" />
          </button>
          <div v-if="showPhotos || !photo || !photo.display_allowed" class="stack">
            <label class="field">面板实拍图<select v-model="selection.photo" aria-label="面板实拍图">
              <option value="">请选择</option>
              <option v-for="s in images" :key="s.binding_id" :value="s.binding_id">{{ s.name }}{{ s.display_allowed ? '' : ' · 仅内部' }}</option>
            </select></label>
            <label class="field">整机图（选填）<select v-model="selection.device" aria-label="整机图">
              <option value="">不指定</option>
              <option v-for="s in images" :key="s.binding_id" :value="s.binding_id">{{ s.name }}{{ s.display_allowed ? '' : ' · 仅内部' }}</option>
            </select></label>
            <button class="plain" @click="emit('inbox')">上传与授权</button>
          </div>
          <div v-if="!authorized" class="warn">{{ !photo ? '请选择面板实拍图。' : '请检查图片的展示副本和对客展示许可。' }}</div>
          <button v-if="tables.length === 1" class="row" @click="emit('inspect',tables[0])"><small>{{ tables[0].name }}　/　{{ product.model_code }} · 原文行号</small></button>
          <select v-else-if="tables.length" v-model="tableId" aria-label="厂家原表" @change="selection.key = ''">
            <option v-for="s in tables" :key="s.binding_id" :value="s.binding_id">{{ s.name }}</option>
          </select>
          <div v-if="rows.length">
            <div class="register"><small>行</small><span>面板</span><b>包装标记</b><span>依据</span></div>
            <button v-for="r in rows" :key="r.key" class="register" :aria-pressed="selection.key === r.key" @click="selection.key = r.key">
              <small>{{ String(r.line).padStart(2,'0') }}</small><span>{{ r.cells[1] }}</span><b>{{ r.cells[2] }}</b>
              <span>{{ selection.key === r.key ? '已选' : '选这行' }}</span>
            </button>
          </div>
          <div v-else class="warn">没有适用的原文行。<button class="plain" @click="emit('navigate','source')">核对资料格式</button></div>
          <button class="plain" @click="locating = !locating"><FileText :size="15" />定位{{ variant }}款原文</button>
          <div v-if="locating" class="ov"><b>定位结果 · 仅本表</b>
            <small>符合当前机型与面板的原文共 {{ matches.length }} 行，请核对后选择。</small>
            <button v-for="r in matches" :key="r.key" class="plain" @click="selection.key = r.key; locating = false">选中第 {{ r.line }} 行 · {{ r.cells[2] }}</button>
          </div>
        </div>
      </article>
      <article class="work">
        <div class="band"><b>这一行能用吗？</b></div>
        <div class="pad col">
          <small>适用对象　{{ product.model_code }} {{ variant }}面板 · {{ channelName }} · 中文</small>
          <template v-if="picked">
            <div class="drawing">
              <svg viewBox="0 0 217 116" role="img" :aria-label="'外盒完整印字 '+picked.cells[2]">
                <path d="M32 20 50 8h134l-18 12Z" fill="#f8fafc" stroke="#b9c1cd"/><path d="M166 20l18-12v82l-18 14Z" fill="#9ca8b8" stroke="#b0b8c3"/><path d="M32 20h134v84H32Z" fill="#fff" stroke="#bdc5ce"/><path d="M32 20h134v18H32Z" fill="#222c39"/>
                <text x="40" y="32" font-size="9" letter-spacing="1" fill="white">{{ product.model_code.slice(0,12) }}</text>
                <rect x="44" y="48" width="89" height="35" stroke="#2563EB" fill="#eff5ff"/>
                <text x="88" y="71" font-family="Consolas" :font-size="Math.min(18,125/picked.cells[2].length)" font-weight="bold" text-anchor="middle" fill="#162236">{{ picked.cells[2] }}</text>
                <path d="M44 92h33m3 0h22" stroke="#a8b1bf" stroke-width="3"/>
              </svg>
            </div>
            <div v-if="picked.cells[1] !== variant" class="warn" role="alert">第 {{ picked.line }} 行只适用于{{ picked.cells[1] }}。{{ variant }}款不应使用 {{ picked.cells[2] }}。</div>
            <div v-else class="quiet"><b>{{ variant }}款对应 {{ picked.cells[2] }}</b>
              <small>保留其他款原答复。下一步单独登记厂家确认。</small>
            </div>
          </template>
          <div v-else class="quiet">在原表中选择与实物对应的一行。</div>
          <small v-if="draft">当前工作稿为 {{ draft.marking }}。更换依据后须重新登记回执。</small>
          <div class="row">
            <button class="cmd main" :disabled="!canSave || busy" @click="save">保存{{ variant }}款私稿</button>
            <button class="plain" :disabled="busy" @click="emit('park',{ ...selection, rev:initialRev })">稍后再核</button>
          </div>
          <small>暂缓仅在本次编辑中保留选择。未核准的内容不公开。</small>
          <button v-if="draft" class="plain" @click="emit('navigate','receipt')">查看已有回执</button>
        </div>
      </article>
    </div>
  </template>
  <template v-else-if="draft">
    <div class="row between"><h1>核对厂家回执</h1><small>{{ product.brand_name_i18n.zh }} {{ product.model_code }} · {{ variant }}款私稿</small></div>
    <article v-for="d in duties" :key="d.key" class="sheet reply-sheet">
      <div class="band row between"><b>{{ d.name }}确认</b><span class="status" :class="{live: !!d.receipt}">
        {{ d.locked ? '沿用正式版' : d.receipt ? '已登记' : d.key === 'tech' ? '适配必需' : '可稍后补充' }}</span></div>
      <div class="pad col">
        <div class="row between">
          <div class="stack"><b>{{ d.key === 'tech' ? variant + '款对应 ' + draft.marking : '由谁更换' }}</b>
            <small>回执 {{ d.line?.source.name || '待补充' }}　/　{{ d.receipt?.person || d.name+'负责人' }}</small>
          </div>
          <button class="cmd" @click="toggle(d.key)">{{ open === d.key ? '收起' : '核对'+d.name+'回执' }} <ChevronDown :size="15" /></button>
        </div>
        <div v-if="open === d.key" class="citation">
          <b>{{ product.brand_name_i18n.zh }} {{ product.model_code }}　·　{{ variant }}款</b>
          <small>{{ channelName }}　/　简体中文</small>
          <template v-if="d.line">
            <div class="copy">{{ d.line.raw }}</div>
            <div class="row">
              <button class="plain" @click="emit('inspect',d.line.source)">查看完整回执行</button>
              <button class="plain" @click="emit('navigate','edit')">核对实拍与原表</button>
              <select v-if="d.options.length > 1 && !d.receipt" :value="d.line.key" :aria-label="d.name+'原文行'" @change="changeLine(d.key,$event)">
                <option v-for="r in d.options" :key="r.key" :value="r.key">{{ r.source.name }} · 第 {{ r.line }} 行 · {{ r.cells[1] }}</option>
              </select>
            </div>
            <div v-if="!d.correct" class="warn" role="alert">回执的面板、完整标记或结论不符，不能用于本次核准。</div>
            <small v-else-if="d.locked">本次沿用线上已发布的确认。若有误，请先在版本记录中检查停发范围。</small>
            <template v-else-if="d.receipt">
              <button class="plain" :disabled="busy || stale || (d.key === 'tech' && hasService)" @click="record(d.key,d.line,true)">撤回本次登记</button>
              <small v-if="d.key === 'tech' && hasService">需先撤回依赖此适配的售后答复。</small>
            </template>
            <template v-else>
              <label class="tick"><input v-model="confirmed" type="checkbox" />我已核对答复人、适用范围与实拍图，确认可展示。</label>
              <label v-if="d.key === 'after_sales'" class="tick"><input v-model="summary" type="checkbox" />允许交接摘要带入已知的机型、面板和用户观察。</label>
              <button class="cmd main" :disabled="busy || stale || !confirmed || (d.key === 'after_sales' && (!summary || !draft.tech))" @click="record(d.key,d.line,false)">
                {{ d.key === 'tech' ? '登记'+variant+'款技术确认' : '登记售后确认' }}
              </button>
            </template>
          </template>
          <p v-else class="warn">缺少仍可核对的{{ d.name }}回执。<button class="plain" @click="emit('inbox')">上传与授权</button></p>
        </div>
        <small v-else>{{ d.key === 'tech' ? '只确认适用型号，不包含更换方式。' : '未登记时，更换方式交由店铺核实。' }}</small>
      </div>
    </article>
    <div class="note row between"><span class="fill">{{ !draft.tech ? '先核对技术回执。' : hasService ? '两项已登记，下一步核对发布范围。' : online?.rev === draft.rev ? '适配已发布，补齐售后确认后才能更新服务说明。' : '可以只发布适配查询，服务说明留到下次。' }}</span>
      <button class="cmd main" :disabled="busy || stale || !draft.tech || (online?.rev === draft.rev && !draft.deferred_service)" @click="emit('navigate','release')">{{ hasService ? '确认本次发布范围' : '只发适配查询' }}</button>
    </div>
  </template>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { FileText, ChevronDown } from 'lucide-vue-next'
import type { WorkspaceProduct } from '../../types'
import { ApiError } from '../../utils/api'
import GuideProgress from './GuideProgress.vue'
import { lookupKey, recordReply, saveRow, type Duty, type EvidenceLine, type EvidenceSelection, type LookupRow, type LookupSource, type DeskSection, type Studio } from './lookupStudio'

const props = defineProps<{
  mode:'edit'|'receipt', studio:Studio, product:WorkspaceProduct, variant:string, channelName:string, draft?:LookupRow, online?:LookupRow,
  urls:Record<string,string>, lines:EvidenceLine[], images:LookupSource[], saved?:EvidenceSelection
}>()
const emit = defineEmits<{
  navigate:[section:DeskSection], inspect:[source:LookupSource], reload:[], inbox:[], saved:[row:LookupRow], park:[data:EvidenceSelection]
}>()
const locating = ref(false)
const busy = ref(false)
const error = ref('')
const showPhotos = ref(false)
const initialRev = ref(props.saved?.rev ?? props.draft?.rev ?? 0)
const stale = computed(() => initialRev.value !== (props.draft?.rev || 0))
function initialSelection():EvidenceSelection {
  return { rev:props.draft?.rev || 0, key:props.draft ? props.draft.table_id+':'+props.draft.line : '',
    photo:props.draft?.photo_id || '',
    device:props.draft ? props.draft.device_id || '' : props.studio.online.find(r=>r.device_id)?.device_id || '' }
}
const selection = ref({...props.saved || initialSelection()})
const tableLines = computed(()=> props.lines.filter(l=>l.cells.length === 3))
const tables = computed(()=>[...new Set(tableLines.value.map(l=>l.source))])
const initialTable = () => tableLines.value.find(r=>r.key===selection.value.key)?.source.binding_id
  || tableLines.value.find(l=>l.cells[1]===props.variant)?.source.binding_id || ''
const tableId = ref(initialTable())
const rows = computed(()=> tableLines.value.filter(l=>l.source.binding_id===tableId.value))
const matches = computed(()=> rows.value.filter(l=>l.cells[1]===props.variant))
const picked = computed(()=> rows.value.find(l=>l.key === selection.value.key))
const photo = computed(()=>props.images.find(s=>s.binding_id === selection.value.photo))
const authorized = computed(()=>photo.value?.display_allowed && (!selection.value.device || props.images.some(s=>s.binding_id === selection.value.device && s.display_allowed)))
const canSave = computed(()=>!stale.value && picked.value?.cells[1] === props.variant && authorized.value && (!props.draft
  || picked.value.key !== props.draft.table_id+':'+props.draft.line || selection.value.photo !== props.draft.photo_id
  || selection.value.device !== (props.draft.device_id || '')))
const open = ref<Duty | ''>(props.draft?.tech ? 'after_sales' : 'tech')
const confirmed = ref(false)
const summary = ref(false)
const reply = ref<Record<Duty,string>>({tech:'',after_sales:''})
const hasService = computed(()=> Boolean(props.draft?.service || props.draft?.deferred_service))
function changeLine(duty:Duty,e:Event){reply.value[duty]=(e.target as HTMLSelectElement).value;clearChecks()}
const duties = computed(()=>(['tech','after_sales'] as const).map(key=>{
  const tech = key === 'tech'
  const name = tech ? '技术' : '售后'
  const receipt = tech ? props.draft?.tech : props.draft?.service || props.draft?.deferred_service
  const target = tech ? 'fit' : 'service'
  const locked = Boolean(receipt && props.online?.targets[target]?.rev === props.draft?.targets[target]?.rev
    && props.online?.targets[target]?.item_id === props.draft?.targets[target]?.item_id)
  const options = props.lines.filter(r=>r.cells.length===6 && r.cells[3]===name)
  const valid = (r:EvidenceLine)=>r.cells[1]===props.variant && r.cells[2]===props.draft?.marking && !!r.cells[4] && r.cells[5]===(tech?'确认适配':'专业人员更换')
  const line = receipt ? options.find(r=>r.source.binding_id===receipt.binding_id && r.line===receipt.line)
    : options.find(r=>r.key===reply.value[key]) || options.find(valid) || options[0]
  return {key,name,receipt,locked,options,line,correct:line && valid(line)}
}))
function clearChecks(){ confirmed.value=false; summary.value=false }
function toggle(key:Duty){ open.value = open.value===key ? '' : key; clearChecks() }
function adopt(keep:boolean) {
  if (!keep) {
    selection.value = initialSelection()
    tableId.value = initialTable()
    reply.value = {tech:'',after_sales:''}
  }
  initialRev.value = props.draft?.rev || 0
  clearChecks()
  error.value = ''
}
let last = { payload:'',key:'' }
function requestKey(payload:object){
  const text = JSON.stringify(payload)
  if (last.payload !== text) last = {payload:text,key:lookupKey()}
  return last.key
}
async function submit(call:()=>Promise<LookupRow>){
  if (busy.value || stale.value) return
  busy.value = true
  error.value = ''
  try {
    const row = await call()
    initialRev.value = row.rev
    clearChecks()
    emit('saved',row)
  } catch (e) {
    error.value = e instanceof Error ? e.message : '本次未收到保存结果，请重试'
    if (e instanceof ApiError && e.status === 409) emit('reload')
  } finally {busy.value = false}
}
function save(){
  if (!canSave.value || !picked.value) return
  const payload = {expected_rev:initialRev.value,variant:props.variant,table_id:tableId.value,line:picked.value.line,
    photo_id:selection.value.photo,device_id:selection.value.device || null}
  return submit(()=> saveRow(props.product.id,{...payload, request_key:requestKey(payload)}))
}
function record(duty:Duty,line:EvidenceLine,withdraw:boolean){
  if (!props.draft || (withdraw && !window.confirm('撤回这次厂家登记？对应私稿将需要重新核准和试走。'))) return
  const id = props.draft.item_id
  const payload = {expected_rev:initialRev.value,duty,binding_id:line.source.binding_id,line:line.line,
    action:withdraw ? 'withdraw' as const : 'approve' as const,confirmed_display:confirmed.value || withdraw,confirmed_summary:summary.value}
  return submit(()=>recordReply(props.product.id,id,{...payload,request_key:requestKey(payload)}))
}
</script>
