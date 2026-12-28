<template>
  <div class="inbox-backdrop" role="dialog" aria-modal="true" aria-label="标准资料收件箱" @click.self="emit('close')">
    <section class="inbox-panel">
      <header class="inbox-head">
        <div class="min-w-0">
          <h2>标准资料收件箱</h2>
          <p>无需先选机型或分类，先收件留回执，再按需归属机型与授权用途。</p>
        </div>
        <button type="button" class="icon-btn" aria-label="关闭收件箱" @click="emit('close')">
          <X :size="18" />
        </button>
      </header>

      <div class="inbox-body ak-scroll">
        <!-- Upload / Paste Block -->
        <div class="card upload-card">
          <div class="mode-tabs">
            <button type="button" :aria-pressed="uploadMode === 'file'" @click="uploadMode = 'file'">
              <CloudUpload :size="15" />上传原件
            </button>
            <button type="button" :aria-pressed="uploadMode === 'paste'" @click="uploadMode = 'paste'">
              <TextCursorInput :size="15" />粘贴文字
            </button>
          </div>

          <div v-if="uploadMode === 'file'" class="drop-area" @dragover.prevent @drop.prevent="onDrop">
            <input
              ref="fileInput"
              type="file"
              multiple
              class="hidden"
              accept=".pdf,.docx,.txt,.jpg,.jpeg,.png,.webp,.mp4,.mov,.webm"
              @change="onFilePick"
            />
            <div class="drop-row">
              <div class="min-w-0">
                <strong>混传说明书、图片、排查表或短视频</strong>
                <small>文档 ≤ 30 MB · 视频 ≤ 15 MB · 图片 ≤ 10 MB · 默认仅商家负责人内部可读</small>
              </div>
              <button type="button" class="btn primary" :disabled="uploading" @click="fileInput?.click()">
                选择文件
              </button>
            </div>
          </div>

          <form v-else class="paste-form" @submit.prevent="submitPaste">
            <input v-model="pasteName" type="text" maxlength="100" placeholder="资料标题，如「售后常见问答整理」" :disabled="uploading" />
            <textarea v-model="pasteText" rows="4" maxlength="50000" placeholder="粘贴说明书片段、报错码表或客服排查记录…" :disabled="uploading" />
            <div class="paste-foot">
              <small>{{ pasteText.length }} 字 · 入库后默认关闭 AI 读取与对外展示</small>
              <button type="submit" class="btn primary" :disabled="uploading || !pasteText.trim()">保存收件</button>
            </div>
          </form>

          <!-- Per-file receipt jobs -->
          <div v-if="jobs.length" class="job-list" aria-live="polite">
            <div class="job-head">
              <span>{{ uploading ? '收件处理中…' : '本次收件回执' }}</span>
              <button v-if="!uploading" type="button" class="text-btn" @click="jobs = []">清空记录</button>
            </div>
            <div v-for="job in jobs" :key="job.receiptKey" class="job-item">
              <div class="min-w-0">
                <strong class="truncate block">{{ job.label }}</strong>
                <small :class="{ 'text-err': job.status === 'failed', 'text-ok': job.status === 'done' }">
                  {{ job.message }}
                </small>
                <small v-if="job.duplicateHint" class="text-warn">{{ job.duplicateHint }}</small>
              </div>
              <button
                v-if="job.status === 'failed' && job.retryable"
                type="button"
                class="text-btn"
                :disabled="uploading"
                @click="retryJob(job)"
              >
                用原回执键重试
              </button>
            </div>
          </div>
        </div>

        <!-- Filters -->
        <div class="toolbar">
          <div class="filter-tabs" role="tablist">
            <button type="button" role="tab" :aria-selected="filter === 'all'" @click="setFilter('all')">全部</button>
            <button type="button" role="tab" :aria-selected="filter === 'unfiled'" @click="setFilter('unfiled')">未归属</button>
            <button
              v-if="activeProductId"
              type="button"
              role="tab"
              :aria-selected="filter === 'current'"
              @click="setFilter('current')"
            >
              当前机型
            </button>
          </div>
          <button type="button" class="btn" :disabled="loading" @click="loadSources">
            <RefreshCw :size="14" :class="{ 'animate-spin': loading }" />刷新
          </button>
        </div>

        <div v-if="loadError" role="alert" class="alert-err">
          <span>{{ loadError }}</span>
          <button type="button" class="text-btn" @click="loadSources">重试</button>
        </div>

        <p v-if="loading && !items.length" class="muted" role="status">正在读取收件箱…</p>
        <p v-else-if="!loadError && !items.length" class="muted">当前筛选下还没有标准原件。</p>

        <div v-else-if="!loadError" class="source-list">
          <article v-for="sv in items" :key="sv.source_version_id" class="card source-card">
            <div class="source-main">
              <div class="min-w-0">
                <div class="source-title-row">
                  <strong class="truncate" :title="sv.original_name">{{ sv.original_name }}</strong>
                  <span class="badge">v{{ sv.version_no }}</span>
                  <span v-if="sv.ingest_state === 'quarantined'" class="badge danger">已隔离</span>
                  <span v-else-if="sv.ingest_state !== 'ready'" class="badge warn">{{ sv.ingest_state }}</span>
                </div>
                <small class="meta">
                  {{ formatSize(sv.bytes) }} · {{ sv.origin === 'paste' ? '粘贴文本' : '上传原件' }} · {{ formatTime(sv.created_at) }}
                </small>
                <div class="tag-row">
                  <span class="pill" :class="primaryBinding(sv)?.product_id ? 'linked' : 'unfiled'">
                    {{ bindingProductLabel(primaryBinding(sv)) }}
                  </span>
                  <span v-if="primaryBinding(sv)?.decision === 'revoke'" class="pill revoked">已撤销授权</span>
                  <span v-else-if="primaryBinding(sv)?.ai_allowed" class="pill ai">允许 AI 读取</span>
                  <span v-else class="pill muted-pill">AI 关闭</span>
                  <span v-if="primaryBinding(sv)?.rights?.includes('display_copy')" class="pill ok">允许展示副本</span>
                  <span v-for="tag in primaryBinding(sv)?.purpose_tags || []" :key="tag" class="pill tag">
                    {{ tagLabel(tag) }}
                  </span>
                </div>
              </div>
              <div class="source-actions">
                <button
                  type="button"
                  class="btn mini"
                  :disabled="sv.ingest_state !== 'ready'"
                  @click="downloadSource(sv)"
                >
                  <Download :size="13" />下载
                </button>
                <button type="button" class="btn mini" @click="toggleManage(sv)">
                  {{ managingId === sv.source_version_id ? '收起' : '归属与权限' }}
                </button>
              </div>
            </div>

            <!-- Inline Permission & Binding Editor (one expanded item at a time) -->
            <div v-if="managingId === sv.source_version_id && editState" class="manage-box">
              <div class="form-grid">
                <label class="field">
                  <span>归属机型</span>
                  <select v-model="editState.product_id" :disabled="Boolean(editState.binding_id && editState.originalProductId)">
                    <option value="">暂不归属（留在收件箱）</option>
                    <option v-for="p in products" :key="p.id" :value="p.id">
                      {{ p.model_code }} · {{ p.name_i18n.zh || p.name_i18n.en }}
                    </option>
                  </select>
                  <small v-if="editState.binding_id && editState.originalProductId" class="field-hint">
                    已有归属绑定不可改绑；如需关联其他机型，请新增绑定。
                  </small>
                </label>
                <label class="field">
                  <span>脱敏状态</span>
                  <select v-model="editState.redaction_state">
                    <option value="not_applicable">无需脱敏</option>
                    <option value="redacted">已核对脱敏</option>
                    <option value="pending">待核对脱敏（禁止 AI/展示）</option>
                  </select>
                </label>
              </div>

              <div class="field">
                <span>资料用途标签</span>
                <div class="check-row">
                  <label v-for="opt in purposeOptions" :key="opt.value" class="check-item">
                    <input type="checkbox" :value="opt.value" v-model="editState.purpose_tags" />
                    <span>{{ opt.label }}</span>
                  </label>
                </div>
              </div>

              <div class="field">
                <span>使用权限（默认仅内部可读）</span>
                <div class="check-row">
                  <label class="check-item">
                    <input type="checkbox" v-model="editState.ai_allowed" />
                    <span>允许 AI 读取分析</span>
                  </label>
                  <label class="check-item">
                    <input type="checkbox" v-model="editState.display_copy" />
                    <span>允许生成展示副本</span>
                  </label>
                  <label class="check-item">
                    <input type="checkbox" v-model="editState.public_display" :disabled="!editState.display_copy" />
                    <span>允许厂家核准后展示选中的图片</span>
                  </label>
                </div>
              </div>

              <label class="field">
                <span>变更备注（选填）</span>
                <input v-model="editState.reason" type="text" maxlength="200" placeholder="如：已确认不含客户隐私，可用于提取安装步骤" />
              </label>

              <div class="manage-foot">
                <button
                  v-if="editState.binding_id && editState.originalDecision !== 'revoke'"
                  type="button"
                  class="btn danger-outline"
                  :disabled="savingBinding"
                  @click="saveBinding(sv, 'revoke')"
                >
                  撤销授权
                </button>
                <span v-else />
                <div class="flex gap-2">
                  <button type="button" class="btn" :disabled="savingBinding" @click="managingId = ''">取消</button>
                  <button type="button" class="btn primary" :disabled="savingBinding" @click="saveBinding(sv, 'grant')">
                    {{ savingBinding ? '保存中…' : '保存归属与权限' }}
                  </button>
                </div>
              </div>
              <small v-if="bindingError" class="text-err block mt-2">{{ bindingError }}</small>
            </div>
          </article>
        </div>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useMessage } from 'naive-ui'
import { CloudUpload, Download, RefreshCw, TextCursorInput, X } from 'lucide-vue-next'
import type {
  MaterialCategory,
  SourceBindingDTO,
  SourceRedactionState,
  SourceRight,
  SourceVersionDTO,
  WorkspaceProduct,
} from '../../types'
import { ApiError, apiBindSource, apiDownloadSource, apiListSources, apiUploadSource } from '../../utils/api'

const props = defineProps<{
  products: WorkspaceProduct[]
  activeProductId?: string | null
}>()
const emit = defineEmits<{ close: [] }>()

const message = useMessage()
const uploadMode = ref<'file' | 'paste'>('file')
const fileInput = ref<HTMLInputElement>()
const pasteName = ref('')
const pasteText = ref('')
const filter = ref<'all' | 'unfiled' | 'current'>('all')
const items = ref<SourceVersionDTO[]>([])
const loading = ref(false)
const loadError = ref('')
const uploading = ref(false)
const managingId = ref('')
const savingBinding = ref(false)
const bindingError = ref('')

const purposeOptions: Array<{ value: MaterialCategory; label: string }> = [
  { value: 'manual', label: '产品说明书' },
  { value: 'installation', label: '安装指南' },
  { value: 'operation', label: '日常保养' },
  { value: 'troubleshooting', label: '故障排查' },
]

interface UploadJob {
  receiptKey: string
  label: string
  file?: File
  pastedText?: string
  pastedName?: string
  status: 'waiting' | 'uploading' | 'done' | 'failed'
  message: string
  retryable: boolean
  duplicateHint?: string
}

const jobs = ref<UploadJob[]>([])

interface EditState {
  binding_id?: string
  expected_grant_rev?: number
  originalProductId: string
  originalDecision: string
  product_id: string
  purpose_tags: MaterialCategory[]
  redaction_state: SourceRedactionState
  ai_allowed: boolean
  display_copy: boolean
  public_display: boolean
  original?: SourceBindingDTO
  reason: string
}

const editState = ref<EditState | null>(null)

function newKey(prefix: string): string {
  const rand = typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID().replace(/-/g, '')
    : `${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`
  return `${prefix}_${rand}`
}

function formatSize(bytes: number): string {
  return bytes < 1024 * 1024 ? `${Math.max(1, Math.ceil(bytes / 1024))} KB` : `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleString('zh-CN', { hour12: false })
}

function tagLabel(tag: string): string {
  return purposeOptions.find((o) => o.value === tag)?.label || tag
}

function primaryBinding(sv: SourceVersionDTO): SourceBindingDTO | undefined {
  const current = sv.bindings.filter(b => b.product_id === props.activeProductId && b.decision !== 'revoke')
  return (
    current.find(b => b.rights.includes('public_display')) ||
    current[0] ||
    sv.bindings.find((b) => Boolean(b.product_id) && b.decision !== 'revoke') ||
    sv.bindings.find((b) => Boolean(b.product_id)) ||
    sv.bindings.find((b) => b.decision !== 'revoke') ||
    sv.bindings[0]
  )
}

function bindingProductLabel(b?: SourceBindingDTO): string {
  if (!b || !b.product_id) return '未归属'
  const found = props.products.find((p) => p.id === b.product_id)
  return found ? found.model_code : b.product_id
}

function validateFileClient(file: File): string {
  if (!file.size) return '空文件，请重新选择'
  if (!/\.(pdf|docx|txt|jpe?g|png|webp|mp4|mov|webm)$/i.test(file.name)) {
    return '格式不支持（仅 PDF/DOCX/TXT/图片/短视频）'
  }
  if (/\.(jpe?g|png|webp)$/i.test(file.name) && file.size > 10 * 1024 * 1024) {
    return '图片超过 10 MB 上限'
  }
  if (/\.(mp4|mov|webm)$/i.test(file.name) && file.size > 15 * 1024 * 1024) {
    return '视频超过 15 MB 上限'
  }
  if (file.size > 30 * 1024 * 1024) {
    return '文档超过 30 MB 上限'
  }
  return ''
}

function onFilePick(event: Event) {
  const input = event.target as HTMLInputElement
  if (input.files) enqueueFiles(Array.from(input.files))
  input.value = ''
}

function onDrop(event: DragEvent) {
  if (event.dataTransfer) enqueueFiles(Array.from(event.dataTransfer.files))
}

function enqueueFiles(files: File[]) {
  if (!files.length) return
  for (const file of files) {
    const err = validateFileClient(file)
    jobs.value.unshift({
      receiptKey: newKey('rcpt'),
      label: file.name,
      file,
      status: err ? 'failed' : 'waiting',
      message: err || '等待上传…',
      retryable: false,
    })
  }
  void runQueue()
}

function submitPaste() {
  const text = pasteText.value.trim()
  if (!text) return
  const title = pasteName.value.trim() || '粘贴资料'
  jobs.value.unshift({
    receiptKey: newKey('rcpt'),
    label: `${title}.txt`,
    pastedText: text,
    pastedName: title,
    status: 'waiting',
    message: '等待入库…',
    retryable: false,
  })
  pasteName.value = ''
  pasteText.value = ''
  void runQueue()
}

function retryJob(job: UploadJob) {
  job.status = 'waiting'
  job.message = '准备用原回执键重试…'
  void runQueue()
}

async function runQueue() {
  if (uploading.value) return
  uploading.value = true
  try {
    for (const job of jobs.value) {
      if (job.status !== 'waiting') continue
      job.status = 'uploading'
      job.message = '正在上传并校验完整性…'
      try {
        const res = await apiUploadSource({
          receipt_key: job.receiptKey,
          file: job.file,
          pasted_text: job.pastedText,
          pasted_name: job.pastedName,
        })
        const sv = res.receipt
        job.status = 'done'
        job.message = res.idempotent_replay
          ? `已确认历史回执 · ${sv.source_id} v${sv.version_no}`
          : `已收件 · ${sv.source_id} v${sv.version_no}（默认仅内部可读）`
        if (sv.duplicate_candidates?.length) {
          job.duplicateHint = `发现本店相同内容文件：${sv.duplicate_candidates[0].original_name} (v${sv.duplicate_candidates[0].version_no})`
        }
        await loadSources()
      } catch (err) {
        job.status = 'failed'
        job.retryable = !(err instanceof ApiError) || err.status >= 500 || err.status === 409
        job.message = err instanceof ApiError ? err.message : '网络中断，可使用原回执键安全重试'
      }
    }
  } finally {
    uploading.value = false
  }
}

async function loadSources() {
  loading.value = true
  loadError.value = ''
  try {
    const res = await apiListSources({
      unfiled: filter.value === 'unfiled',
      product_id: filter.value === 'current' ? props.activeProductId || undefined : undefined,
    })
    items.value = res.items
  } catch (err) {
    loadError.value = err instanceof ApiError ? err.message : '读取收件箱失败，请检查网络后重试'
  } finally {
    loading.value = false
  }
}

function setFilter(next: 'all' | 'unfiled' | 'current') {
  filter.value = next
  managingId.value = ''
  void loadSources()
}

async function downloadSource(sv: SourceVersionDTO) {
  try {
    const blob = await apiDownloadSource(sv.source_version_id)
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = sv.original_name
    document.body.appendChild(a)
    a.click()
    a.remove()
    window.setTimeout(() => URL.revokeObjectURL(url), 1000)
  } catch (err) {
    message.error(err instanceof ApiError ? err.message : '下载失败，请重试')
    await loadSources()
  }
}

function toggleManage(sv: SourceVersionDTO) {
  bindingError.value = ''
  if (managingId.value === sv.source_version_id) {
    managingId.value = ''
    editState.value = null
    return
  }
  const b = primaryBinding(sv)
  managingId.value = sv.source_version_id
  editState.value = {
    binding_id: b?.binding_id,
    expected_grant_rev: b?.grant_rev,
    originalProductId: b?.product_id || '',
    originalDecision: b?.decision || 'grant',
    product_id: b?.product_id || props.activeProductId || '',
    purpose_tags: [...(b?.purpose_tags || [])],
    redaction_state: b?.redaction_state || 'not_applicable',
    ai_allowed: Boolean(b?.ai_allowed),
    display_copy: Boolean(b?.rights?.includes('display_copy')),
    public_display: Boolean(b?.rights?.includes('public_display')),
    original: b,
    reason: '',
  }
}

async function saveBinding(sv: SourceVersionDTO, decision: 'grant' | 'revoke') {
  if (!editState.value) return
  savingBinding.value = true
  bindingError.value = ''
  try {
    const st = editState.value
    const useNewBinding = Boolean(st.binding_id && !st.originalProductId && st.product_id)
    const rights: SourceRight[] = ['internal_read']
    if (decision !== 'revoke') {
      if (st.ai_allowed) rights.push('ai_extract')
      if (st.display_copy) rights.push('display_copy')
      if (st.display_copy && st.public_display) rights.push('public_display')
    }
    await apiBindSource(sv.source_id, {
      version_no: sv.version_no,
      request_key: newKey('bind'),
      decision,
      binding_id: useNewBinding ? undefined : st.binding_id,
      expected_grant_rev: useNewBinding ? undefined : st.expected_grant_rev,
      product_id: st.product_id || null,
      purpose_tags: st.purpose_tags,
      redaction_state: st.redaction_state,
      ai_allowed: decision === 'revoke' ? false : st.ai_allowed,
      rights: decision === 'revoke' ? [] : rights,
      allowed_channels: st.original?.allowed_channels,
      allowed_locales: st.original?.allowed_locales,
      valid_from: st.original?.valid_from,
      valid_until: st.original?.valid_until,
      permitted_ranges: st.original?.permitted_ranges,
      allowed_run_id: st.original?.allowed_run_id,
      reason: st.reason.trim() || (decision === 'revoke' ? '负责人手动撤销授权' : '更新归属与用途授权'),
    })
    message.success(decision === 'revoke' ? '已撤销该绑定授权' : '已保存归属与权限')
    managingId.value = ''
    editState.value = null
    await loadSources()
  } catch (err) {
    bindingError.value = err instanceof ApiError ? err.message : '保存失败，请重试'
  } finally {
    savingBinding.value = false
  }
}

onMounted(() => {
  void loadSources()
})
</script>

<style scoped>
.inbox-backdrop {
  position: fixed;
  inset: 0;
  z-index: 60;
  background: rgba(17, 24, 39, 0.42);
  display: flex;
  justify-content: flex-end;
}
.inbox-panel {
  width: min(680px, 100vw);
  height: 100%;
  background: #F5F6F8;
  display: flex;
  flex-direction: column;
  border-left: 1px solid #EAECF0;
}
.inbox-head {
  padding: 16px 20px;
  background: #fff;
  border-bottom: 1px solid #EAECF0;
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
}
.inbox-head h2 { margin: 0; font-size: 17px; font-weight: 650; color: #111827; }
.inbox-head p { margin: 4px 0 0; font-size: 12px; color: #667085; }
.icon-btn { width: 34px; height: 34px; border-radius: 8px; border: 1px solid #EAECF0; background: #fff; display: grid; place-items: center; color: #475467; cursor: pointer; flex-shrink: 0; }
.inbox-body { flex: 1; min-height: 0; overflow-y: auto; padding: 16px 20px 28px; display: flex; flex-direction: column; gap: 14px; }
.card { background: #fff; border: 1px solid #EAECF0; border-radius: 12px; }
.upload-card { padding: 0 16px 16px; }
.mode-tabs { display: flex; gap: 18px; border-bottom: 1px solid #EAECF0; margin-bottom: 12px; }
.mode-tabs button { display: inline-flex; align-items: center; gap: 6px; height: 42px; font-size: 13px; color: #667085; border-bottom: 2px solid transparent; cursor: pointer; }
.mode-tabs button[aria-pressed='true'] { color: #111827; border-color: #111827; font-weight: 600; }
.drop-area { border: 1px dashed #CBD5E1; border-radius: 10px; padding: 14px; background: #FBFCFE; }
.drop-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.drop-row strong { display: block; font-size: 13px; font-weight: 600; color: #111827; }
.drop-row small, .paste-foot small, .meta, .field-hint { display: block; font-size: 12px; color: #667085; margin-top: 2px; }
.paste-form { display: grid; gap: 10px; }
.paste-form input, .paste-form textarea, .field select, .field input:not([type='checkbox']) {
  width: 100%; min-width: 0; border: 1px solid #D8DDE6; border-radius: 8px; padding: 8px 10px; font-size: 13px; background: #fff; color: #111827;
}
.check-item input[type='checkbox'] {
  width: 15px; height: 15px; margin: 0; flex-shrink: 0; accent-color: #111827;
}
.paste-foot { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.job-list { margin-top: 12px; border-top: 1px solid #EAECF0; padding-top: 10px; display: grid; gap: 8px; }
.job-head { display: flex; justify-content: space-between; font-size: 12px; font-weight: 600; color: #344054; }
.job-item { display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; font-size: 12px; background: #F9FAFB; border-radius: 8px; padding: 8px 10px; }
.text-err { color: #B42318; }
.text-ok { color: #047857; }
.text-warn { color: #B45309; }
.toolbar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; }
.filter-tabs { display: inline-flex; background: #fff; border: 1px solid #EAECF0; border-radius: 8px; padding: 2px; }
.filter-tabs button { padding: 5px 12px; border-radius: 6px; font-size: 12px; color: #475467; cursor: pointer; }
.filter-tabs button[aria-selected='true'] { background: #111827; color: #fff; font-weight: 600; }
.alert-err { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 10px 14px; border-radius: 10px; background: #FEF2F2; border: 1px solid #FECACA; color: #B42318; font-size: 13px; }
.muted { font-size: 13px; color: #667085; text-align: center; padding: 24px 0; margin: 0; }
.source-list { display: flex; flex-direction: column; gap: 10px; }
.source-card { padding: 12px 14px; }
.source-main { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.source-title-row { display: flex; align-items: center; gap: 6px; min-width: 0; font-size: 14px; color: #111827; }
.badge { font-size: 11px; padding: 1px 6px; border-radius: 6px; background: #F2F4F7; color: #344054; font-weight: 600; flex-shrink: 0; }
.badge.danger { background: #FEF2F2; color: #B42318; }
.badge.warn { background: #FFFBEB; color: #B45309; }
.tag-row { display: flex; flex-wrap: wrap; gap: 5px; margin-top: 6px; }
.pill { font-size: 11px; padding: 2px 7px; border-radius: 999px; font-weight: 500; }
.pill.linked { background: #EFF6FF; color: #1D4ED8; }
.pill.unfiled { background: #F3F4F6; color: #4B5563; }
.pill.ai, .pill.ok { background: #ECFDF5; color: #047857; }
.pill.revoked { background: #FEF2F2; color: #B42318; }
.pill.muted-pill { background: #F9FAFB; color: #6B7280; border: 1px solid #EAECF0; }
.pill.tag { background: #fff; color: #374151; border: 1px solid #E5E7EB; }
.source-actions { display: flex; align-items: center; gap: 6px; flex-shrink: 0; }
.btn { display: inline-flex; align-items: center; gap: 5px; height: 34px; padding: 0 12px; border-radius: 8px; border: 1px solid #E0E4EB; background: #fff; color: #111827; font-size: 12px; font-weight: 500; cursor: pointer; white-space: nowrap; }
.btn.mini { height: 30px; padding: 0 9px; }
.btn.primary { background: #111827; border-color: #111827; color: #fff; }
.btn.danger-outline { border-color: #FECACA; color: #B42318; background: #fff; }
.btn:disabled { opacity: .5; cursor: default; }
.text-btn { color: #2563EB; font-size: 12px; font-weight: 500; cursor: pointer; white-space: nowrap; }
.manage-box { margin-top: 12px; padding-top: 12px; border-top: 1px solid #EAECF0; display: grid; gap: 10px; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.field { display: grid; gap: 4px; font-size: 12px; color: #344054; font-weight: 500; }
.check-row { display: flex; flex-wrap: wrap; gap: 12px; padding-top: 2px; }
.check-item { display: inline-flex; align-items: center; gap: 6px; font-weight: 400; color: #344054; cursor: pointer; }
.manage-foot { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
@media (max-width: 640px) {
  .form-grid { grid-template-columns: 1fr; }
  .inbox-body { padding: 14px; }
  .inbox-head { padding: 14px; }
}
</style>
