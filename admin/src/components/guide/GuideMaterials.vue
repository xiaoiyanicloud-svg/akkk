<template>
  <div class="materials">
    <header v-if="product" class="context">
      <div class="pickers">
        <label class="picker">
          <Box :size="16" />
          <span>{{ product?.model_code || '选择机型' }}</span>
          <ChevronDown :size="14" />
          <select aria-label="选择机型" :value="product?.id" :disabled="busy" @change="pickProduct">
            <option v-for="p in products" :key="p.id" :value="p.id">{{ p.model_code }} · {{ p.name_i18n.zh || p.name_i18n.en }}</option>
          </select>
        </label>
        <label v-if="product && guide" class="picker">
          <span>批次 {{ guide.batch_code }}</span>
          <ChevronDown :size="14" />
          <select aria-label="选择批次" :value="guide.id" :disabled="busy" @change="pickBatch">
            <option v-for="g in product.guides" :key="g.id" :value="g.id">{{ g.batch_code }} · {{ g.batch_label_i18n.zh }}</option>
          </select>
        </label>
      </div>
      <button class="action" :disabled="busy" @click="canLeave() && emit('create')"><Plus :size="16" />新建机型</button>
    </header>

    <div ref="scrollArea" class="scroll ak-scroll">
      <div class="inner">
        <template v-if="product && guide">
          <button v-if="category" class="back" :disabled="busy" @click="navigate(null)">
            <ArrowLeft :size="16" />产品指南
          </button>
          <div class="heading">
            <div class="min-w-0">
              <h1>{{ channel?.title || '产品指南' }}</h1>
              <p>{{ product.name_i18n.zh || product.name_i18n.en || product.model_code }} · {{ guide.batch_label_i18n.zh || guide.batch_code }}</p>
            </div>
            <a v-if="previewUrl" :href="previewUrl" target="_blank" rel="noopener" class="action">
              <ExternalLink :size="15" />查看买家指南
            </a>
          </div>
          <div v-if="loadError" role="alert" class="error flex items-center gap-3">
            {{ loadError }} <button class="link" @click="refresh">重试</button>
          </div>
          <template v-if="!category">
            <div class="status-bar">
              <div class="status-info">
                <span class="status-pill" :class="guidePublished ? 'published' : 'draft'">
                  <i class="dot" />
                  <span>{{ guideStatusText }} · v{{ guide.version_no }}</span>
                </span>
                <span v-if="editorDirty" class="dirty-pill">有未保存修改</span>
              </div>
            </div>
            <div class="status-bar">
              <div>
                <strong>{{ items.length ? '整理使用指导' : '上传手头的资料' }}</strong>
                <p class="privacy">{{ items.length ? '从原件提取待核事实，或直接逐条编写买家任务。' : '从下方选一个栏目，上传说明书、图纸或现场照片。' }}</p>
              </div>
              <button v-if="items.length" class="action primary" :disabled="busy" @click="showCoach = true">
                <Sparkles :size="15" />AI 辅导整理
              </button>
              <button v-else class="action primary" :disabled="busy" @click="navigate('manual')">上传资料</button>
            </div>
            <div class="status-actions">
              <button class="mini-action" :disabled="busy" @click="showInbox = true"><Inbox :size="14" />收件箱</button>
              <button class="mini-action" :disabled="busy" @click="showArchive = true"><Database :size="14" />编辑买家任务</button>
              <button class="mini-action" :disabled="busy" @click="showRelease = true"><Send :size="14" />试走与发布</button>
              <details v-if="product.official_status === 'legacy_published' || editorDirty">
                <summary class="text-xs cursor-pointer">旧版工具</summary>
                <button class="mini-action" :disabled="busy" @click="canLeave() && emit('edit', category)">旧版编辑器</button>
              </details>
            </div>
            <div class="channels">
              <button v-for="item in channels" :key="item.key" class="channel" @click="navigate(item.key)">
                <span class="icon"><component :is="item.icon" :size="21" :stroke-width="1.8" /></span>
                <span class="grow min-w-0">
                  <strong>{{ item.title }}</strong>
                  <small>{{ item.description }}</small>
                </span>
                <span class="counter" v-if="!loading && !loadError && count(item.key)">{{ count(item.key) }} 份资料</span>
                <span class="enter">{{ count(item.key) ? '管理' : '上传资料' }} <ChevronRight :size="16" /></span>
              </button>
            </div>
            <p class="privacy"><LockKeyhole :size="14" />原件仅限本商家负责人查看。买家扫码可见的内容由厂家另行确认发布。</p>
          </template>

          <template v-else-if="channel">
            <div class="status-actions mb-3">
              <button class="mini-action" :disabled="busy" @click="showArchive = true"><PencilLine :size="14" />编辑买家任务</button>
              <button class="mini-action" :disabled="busy || !files.length" @click="showCoach = true"><Sparkles :size="14" />根据资料整理</button>
            </div>
            <div class="upload-box">
              <div class="tabs">
                <button :aria-pressed="!writing" @click="writing = false"><CloudUpload :size="16" />上传文件</button>
                <button :aria-pressed="writing" @click="writing = true"><TextCursorInput :size="16" />粘贴文字</button>
              </div>
              <form v-if="writing" class="note" @submit.prevent="submitNote">
                <input v-model="noteName" aria-label="资料名称" maxlength="100" :placeholder="channel.example" :disabled="busy" />
                <textarea v-model="note" aria-label="资料正文" rows="5" maxlength="20000"
                  :placeholder="channel.description" :disabled="busy" />
                <div class="flex justify-between items-center gap-2">
                  <small>{{ note.length }} / 20000</small>
                  <button class="action primary" :disabled="busy || uploadUnavailable || !note.trim() || !noteName.trim()">保存文字</button>
                </div>
              </form>
              <div v-else class="drop" :class="{ dragging }"
                @dragover.prevent="dragging = true" @dragleave.self="dragging = false"
                @drop.prevent="dropFiles">
                <CloudUpload :size="28" :stroke-width="1.6" class="text-[#64748B]" />
                <strong>{{ channel.tip }}</strong>
                <button class="action primary" :disabled="uploadUnavailable" @click="picker?.click()">选择文件</button>
                <input ref="picker" type="file" class="hidden" :disabled="uploadUnavailable" multiple
                  accept=".pdf,.docx,.txt,.jpg,.jpeg,.png,.webp,.mp4,.mov,.webm" @change="chooseFiles" />
                <small><span class="hidden sm:inline">可拖入多个文件 · </span>PDF、DOCX、TXT、JPG、PNG、WebP、MP4、MOV、WebM</small>
                <small>单张图片最多 10 MB，视频最多 15 MB，文档（PDF/DOCX/TXT）最多 30 MB</small>
              </div>
            </div>
            <div v-if="jobs.length" class="jobs" aria-live="polite">
              <div class="flex flex-wrap items-center justify-between gap-2">
                <strong>{{ busy ? '上传中' : '上传结果' }} · {{ summary }}</strong>
                <button v-if="!busy" class="link" @click="jobs = []">收起</button>
              </div>
              <div v-for="job in visibleJobs" :key="job.key" class="job">
                <span class="break-all">{{ job.file.name }}</span>
                <span :class="{ error: job.status === 'failed' }">{{ job.message }}</span>
                <button v-if="job.status === 'failed' && job.retryable" :disabled="busy || deleting || uploadUnavailable" class="link" @click="retry(job)">重试</button>
              </div>
            </div>
            <div class="files-heading">
              <h2>已上传{{ loading || loadError ? '' : '（' + files.length + '）' }}</h2>
              <button class="control" title="刷新列表" aria-label="刷新列表" :disabled="loading || busy" @click="refresh">
                <RefreshCw :size="15" :class="{ 'animate-spin': loading }" />
              </button>
            </div>
            <p v-if="loading" role="status">正在读取资料…</p>
            <p v-else-if="!files.length && !loadError">此机型还没有{{ channel.title }}资料。</p>
            <div v-else class="files">
              <div class="file" v-for="item in files" :key="item.id">
                <button class="open" @click="openFile(item)">
                  <component :is="fileIcon(item)" :size="20" class="shrink-0 text-[#667085]" />
                  <span class="min-w-0">
                    <strong :title="item.name">{{ item.name }}</strong>
                    <small>{{ item.source_version_id ? "标准收件箱" : "旧版批次资料" }} · {{ formatSize(item.size) }} · {{ new Date(item.created_at).toLocaleString('zh-CN', { hour12: false }) }}</small>
                  </span>
                  <span v-if="removing !== item.id" class="link ml-auto shrink-0">查看</span>
                </button>
                <template v-if="removing === item.id">
                  <button class="danger" :disabled="deleting || busy" @click="remove(item)">确认删除</button>
                  <button :disabled="deleting" @click="removing = ''">取消</button>
                </template>
                <template v-else>
                  <button class="control" title="下载原件" :aria-label="'下载 ' + item.name" @click="download(item)">
                    <Download :size="16" />
                  </button>
                  <button v-if="item.source_version_id" class="link" @click="showInbox = true">权限</button>
                  <button v-else class="link" :disabled="busy || deleting" @click="importLegacy(item)">收入收件箱</button>
                  <button v-if="!item.source_version_id" class="control" title="删除旧版原件" :aria-label="'删除 ' + item.name" :disabled="busy || deleting" @click="removing = item.id">
                    <Trash2 :size="16" />
                  </button>
                </template>
              </div>
            </div>
            <GuideMaterialPreview v-if="selected" :item="selected" :api="api" :content="content"
              @close="selected = null" @apply="applyMedia" @send-to-ai="onSendMaterialToAi" />
          </template>
        </template>
        <div v-else class="empty">
          <BookOpen :size="30" />
          <h1>先创建一个产品机型</h1>
          <p>创建后就可以按机型和栏目上传产品资料，也可先将零散资料放入标准收件箱。</p>
          <div class="flex flex-wrap gap-2 justify-center">
            <button class="action" @click="showInbox = true"><Inbox :size="15" />标准收件箱</button>
            <button class="action primary" @click="emit('create')">新建机型</button>
          </div>
        </div>
      </div>
    </div>
    <SourceInboxDrawer v-if="showInbox" :products="products" :active-product-id="product?.id || null" @close="showInbox = false; refresh()" />
    <KnowledgeArchiveDrawer v-if="showArchive && product" :product-id="product.id" :product-code="product.model_code" :initial-scene="category === 'installation' ? 'install' : category === 'troubleshooting' ? 'fault' : 'operation'" @close="showArchive = false" />
    <ReleaseCenterDrawer v-if="showRelease && product" :product-id="product.id" :product-code="product.model_code" @close="showRelease = false" @changed="emit('refresh')" />
    <ExtractionCoachDrawer v-if="showCoach" :products="products" :product-id="product?.id || null" :product-code="product?.model_code" @close="showCoach = false" />
  </div>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { onBeforeRouteLeave } from 'vue-router'
import { useMessage } from 'naive-ui'
import {
  ArrowLeft, BookOpen, Box, ChevronDown, ChevronRight, CloudUpload, Database, Download, ExternalLink, FileText,
  Image, Inbox, LockKeyhole, PencilLine, Plus, RefreshCw, ScanSearch, Send, SlidersHorizontal, Sparkles, TextCursorInput,
  Trash2, Video, Wrench,
} from 'lucide-vue-next'
import type { GuideMaterial, MaterialCategory, WorkspaceGuide, WorkspaceProduct } from '../../types'
import { ApiError, guideMaterialsApi } from '../../utils/api'
import ExtractionCoachDrawer from './ExtractionCoachDrawer.vue'
import GuideMaterialPreview from './GuideMaterialPreview.vue'
import KnowledgeArchiveDrawer from './KnowledgeArchiveDrawer.vue'
import ReleaseCenterDrawer from './ReleaseCenterDrawer.vue'
import SourceInboxDrawer from './SourceInboxDrawer.vue'
import { downloadBlob, type MaterialPlacement } from './materials'

const props = defineProps<{
  products: WorkspaceProduct[]
  product: WorkspaceProduct | null
  guide: WorkspaceGuide | null
  content: Record<string, any> | null
  editorDirty: boolean
  previewUrl?: string
}>()
const emit = defineEmits<{
  create: []
  product: [id: string]
  batch: [guide: WorkspaceGuide]
  edit: [category: MaterialCategory | null]
  apply: [placement: MaterialPlacement]
  aiImport: []
  sendToAi: [payload: { category: MaterialCategory; text: string }]
  refresh: []
}>()
const guidePublished = computed(() => {
  const st = props.product?.official_status
  if (st === 'v1_published') return true
  if (st === 'v1_suspended' || st === 'v1_corrupted') return false
  return Boolean(props.guide?.content_confirmed_at && !props.guide?.has_unpublished_draft)
})
const guideStatusText = computed(() => {
  const st = props.product?.official_status
  if (st === 'v1_published') {
    return props.product?.release_no ? `已发布 · 第 ${props.product.release_no} 版` : '已发布'
  }
  if (st === 'v1_suspended') return '已暂停分发'
  if (st === 'v1_corrupted') return '状态异常已停发'
  if (st === 'legacy_published') {
    return props.guide?.has_unpublished_draft ? '有未发布草稿（旧版）' : '已发布（旧版）'
  }
  if (!props.guide?.content_confirmed_at) return '待发布草稿'
  return props.guide.has_unpublished_draft ? '有未发布草稿' : '已发布'
})
const channels = [
  { key: 'manual', title: '产品说明书', icon: BookOpen, description: '原厂说明书、产品参数、装箱清单', tip: '上传电子说明书或纸质说明书照片', example: '资料名称，如「标准版装箱清单」' },
  { key: 'installation', title: '安装指南', icon: Wrench, description: '安装步骤、接口特写、正误对照', tip: '上传安装图解、实拍照片或演示视频', example: '资料名称，如「进水口安装说明」' },
  { key: 'operation', title: '日常操作与保养', icon: SlidersHorizontal, description: '按键操作、耗材更换、清洁与复位', tip: '上传操作图示、保养说明或换芯视频', example: '资料名称，如「换芯后如何复位」' },
  { key: 'troubleshooting', title: '故障排查', icon: ScanSearch, description: '报错码、异常现象、客服排查记录', tip: '上传报错码表、面板照片或排查记录', example: '资料名称，如「红灯闪烁排查记录」' },
] as const

const category = defineModel<MaterialCategory | null>('category', { required: true })
const channel = computed(() => channels.find(item => item.key === category.value))
const api = guideMaterialsApi(props.product?.id || '', props.guide?.id || '')
const message = useMessage()
const items = ref<GuideMaterial[]>([])
const files = computed(() => items.value.filter(item => item.category === category.value))
const count = (key: MaterialCategory) => items.value.filter(item => item.category === key).length
const selected = ref<GuideMaterial | null>(null)
const removing = ref('')
const deleting = ref(false)
const loading = ref(false)
const loadError = ref('')
const picker = ref<HTMLInputElement>()
const scrollArea = ref<HTMLElement>()
const dragging = ref(false)
const writing = ref(false)
const noteName = ref('')
const note = ref('')
const showInbox = ref(false)
const showArchive = ref(false)
const showRelease = ref(false)
const showCoach = ref(false)
const hasNote = computed(() => Boolean(noteName.value.trim() || note.value.trim()))
const uploadUnavailable = ref(false)
let disposed = false

function pickProduct(event: Event) {
  const select = event.target as HTMLSelectElement
  const id = select.value
  select.value = props.product?.id || ''
  if (canLeave()) emit('product', id)
}

function pickBatch(event: Event) {
  const select = event.target as HTMLSelectElement
  const guide = props.product?.guides.find(g => g.id === select.value)
  select.value = props.guide?.id || ''
  if (guide && canLeave()) emit('batch', guide)
}

function navigate(next: MaterialCategory | null) {
  if (!canLeave()) return
  category.value = next
  note.value = ''
  noteName.value = ''
  writing.value = false
  removing.value = ''
  jobs.value = []
  scrollArea.value?.scrollTo(0, 0)
}

async function refresh() {
  if (!props.guide || !props.product || loading.value) return
  loading.value = true
  loadError.value = ''
  try {
    const previous = revision
    const result = await api.list()
    if (previous === revision) {
      items.value = result
      uploadUnavailable.value = false
    }
    else {
      loading.value = false
      await refresh()
    }
  } catch (error) {
    uploadUnavailable.value = error instanceof ApiError && error.status === 404
    loadError.value = materialError(error, '读取资料失败，请检查网络后重试')
  } finally {
    loading.value = false
  }
}

function materialError(error: unknown, fallback: string) {
  if (!(error instanceof ApiError)) return fallback
  if (error.status === 404 && error.message === 'Not Found') {
    return '资料接口尚不可用，请联系管理员检查后台服务版本。'
  }
  if (error.status >= 500) return '资料服务暂不可用，请稍后重试。'
  return error.message
}

function fileIcon(item: GuideMaterial) {
  if (item.media_type.startsWith('image/')) return Image
  if (item.media_type.startsWith('video/')) return Video
  return FileText
}

function formatSize(bytes: number) {
  return bytes < 1024 * 1024 ? Math.ceil(bytes / 1024) + ' KB' : (bytes / 1024 / 1024).toFixed(1) + ' MB'
}

async function download(item: GuideMaterial) {
  try {
    downloadBlob(item, await api.download(item))
  } catch (error) {
    message.error(error instanceof ApiError ? error.message : '下载失败，请重试')
  }
}

function openFile(item: GuideMaterial) {
  if (canLeave()) selected.value = item
}

function applyMedia(placement: MaterialPlacement) {
  selected.value = null
  emit('apply', placement)
}

function onSendMaterialToAi(text: string) {
  if (selected.value?.source_version_id) {
    selected.value = null
    showCoach.value = true
    return
  }
  const cat = selected.value?.category || category.value || 'manual'
  selected.value = null
  emit('sendToAi', { category: cat, text })
}

async function importLegacy(item: GuideMaterial) {
  deleting.value = true
  try {
    await api.importLegacy(item)
    revision++
    await refresh()
    message.success('已收入标准收件箱，仅供内部读取')
  } catch (error) {
    message.error(materialError(error, '迁入失败，可安全重试'))
  } finally {
    deleting.value = false
  }
}

async function remove(item: GuideMaterial) {
  deleting.value = true
  try {
    await api.remove(item)
    revision++
    items.value = items.value.filter(entry => entry.id !== item.id || entry.category !== item.category)
    removing.value = ''
    jobs.value = []
  } catch (error) {
    message.error(error instanceof ApiError ? error.message : '删除失败，请重试')
  } finally {
    deleting.value = false
  }
}

interface Job {
  key: number
  receiptKey: string
  file: File
  status: 'waiting' | 'uploading' | 'saved' | 'duplicate' | 'failed'
  message: string
  retryable: boolean
  note?: boolean
}

const jobs = ref<Job[]>([])
const busy = ref(false)
const visibleJobs = computed(() => jobs.value.filter(job => job.status !== 'saved'))
const summary = computed(() => {
  const total = (status: Job['status']) => jobs.value.filter(job => job.status === status).length
  const parts = busy.value
    ? [`第 ${jobs.value.length - total('waiting')} / ${jobs.value.length} 份`]
    : total('saved') ? [`已保存 ${total('saved')} 份`] : []
  if (total('duplicate')) parts.push(`${total('duplicate')} 份重复`)
  if (total('failed')) parts.push(`${total('failed')} 份失败`)
  return parts.join(' · ')
})
let nextJob = 0
let revision = 0
let currentRequest: AbortController | undefined

function chooseFiles(event: Event) {
  const input = event.target as HTMLInputElement
  if (input.files) enqueue(Array.from(input.files))
  input.value = ''
}

function dropFiles(event: DragEvent) {
  dragging.value = false
  if (event.dataTransfer) enqueue(Array.from(event.dataTransfer.files))
}

function submitNote() {
  const file = new File([note.value], noteName.value.trim() + '.txt', { type: 'text/plain' })
  enqueue([file], true)
}

function enqueue(files: File[], isNote = false) {
  if (!category.value || !files.length || deleting.value || uploadUnavailable.value) return
  if (!busy.value) jobs.value = jobs.value.filter(job => job.status === 'failed')
  for (const file of files) {
    let error = ''
    if (!file.size) error = '空文件，请重新选择'
    else if (/\.(jpe?g|png|webp)$/i.test(file.name) && file.size > 10 * 1024 * 1024) error = '图片超过 10 MB，请压缩后重新选择'
    else if (/\.(mp4|mov|webm)$/i.test(file.name) && file.size > 15 * 1024 * 1024) error = '视频超过 15 MB，请压缩后重新选择'
    else if (file.size > 30 * 1024 * 1024) error = '文档超过 30 MB，请压缩后重新选择'
    else if (!/\.(pdf|docx|txt|jpe?g|png|webp|mp4|mov|webm)$/i.test(file.name)) error = '格式不支持，请重新选择'
    jobs.value.push({ key: nextJob++, receiptKey: `guide_${crypto.randomUUID()}`, file, status: error ? 'failed' : 'waiting', message: error || '等待上传', retryable: false, note: isNote })
  }
  void processQueue()
}

function retry(job: Job) {
  job.status = 'waiting'
  job.message = '等待上传'
  void processQueue()
}

async function processQueue() {
  if (busy.value || !category.value) return
  const destination = category.value
  busy.value = true
  try {
    for (const job of jobs.value) {
      if (disposed || job.status !== 'waiting') continue
      job.status = 'uploading'
      job.message = '上传中…'
      const request = new AbortController()
      currentRequest = request
      const timeout = window.setTimeout(() => request.abort(), 120000)
      try {
        const { item, duplicate } = await api.upload(destination, job.file, job.receiptKey, request.signal)
        revision++
        if (!items.value.some(entry => entry.id === item.id && entry.category === destination)) items.value.unshift(item)
        job.status = duplicate ? 'duplicate' : 'saved'
        job.message = duplicate ? `已存在 · ${item.name}` : '已保存'
        if (job.note && job.file.name === noteName.value.trim() + '.txt' && note.value === await job.file.text()) {
          note.value = ''
          noteName.value = ''
        }
      } catch (error) {
        job.status = 'failed'
        job.retryable = !(error instanceof ApiError) || error.status >= 500
        job.message = materialError(error, '上传连接中断或超时，请重试。')
      } finally {
        window.clearTimeout(timeout)
      }
    }
  } finally {
    busy.value = false
  }
}

function canLeave() {
  if (busy.value || deleting.value) {
    message.info('正在处理资料，请稍候')
    return false
  }
  return !hasNote.value || window.confirm('文字还未保存，放弃这次输入？')
}

function beforeUnload(event: BeforeUnloadEvent) {
  if (!busy.value && !hasNote.value) return
  event.preventDefault()
  event.returnValue = ''
}

onBeforeRouteLeave(canLeave)
onMounted(() => {
  window.addEventListener('beforeunload', beforeUnload)
  void refresh()
})
onBeforeUnmount(() => {
  disposed = true
  currentRequest?.abort()
  window.removeEventListener('beforeunload', beforeUnload)
})
</script>

<style scoped>
.materials { flex: 1; min-height: 0; display: flex; flex-direction: column; background: #F5F6F8; font-size: 14px; }
.context, .pickers, .picker, .heading, .action, .back, .channel, .enter, .privacy, .tabs, .tabs button,
.files-heading, .file, .open, .job, .control, .empty, .drop { display: flex; align-items: center; }
.context, .heading, .files-heading { justify-content: space-between; gap: 14px; }
.context { padding: 9px 24px; background: white; border-bottom: 1px solid #EAECF0; }
.pickers { min-width: 0; gap: 10px; }
.picker, .action { gap: 7px; height: 36px; font-size: 13px; font-weight: 500; border: 1px solid #E0E4EB; border-radius: 8px; padding: 0 12px; background: #fff; }
.picker { min-width: 0; position: relative; max-width: 250px; }
.picker span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.picker select { position: absolute; inset: 0; width: 100%; opacity: 0; cursor: pointer; }
.picker:focus-within { outline: 2px solid #2563EB; }
button { cursor: pointer; }
button:disabled { opacity: .5; cursor: default; }
button:not(.channel, .open), svg { flex-shrink: 0; }
.action:hover, .picker:hover, .channel:hover, .control:hover { background: #F8FAFC; }
.action.primary { background: #111827; border-color: #111827; color: white; height: 40px; padding: 0 20px; }
.action.primary:hover { background: #253041; }
.scroll { overflow-y: auto; flex: 1; min-height: 0; }
.inner { max-width: 876px; margin: 0 auto; padding: clamp(26px, 5vw, 60px) 32px 48px; }
.back { gap: 7px; color: #475467; font-size: 13px; margin-bottom: 16px; min-height: 28px; }
h1 { font-size: 26px; font-weight: 650; line-height: 1.4; letter-spacing: -.6px; }
h2 { font-size: 15px; font-weight: 600; }
p, small, .counter { font-size: 13px; line-height: 1.65; color: #667085; overflow-wrap: anywhere; }
small { display: block; margin-top: 3px; }
.heading p { margin-top: 6px; }
.channels, .files, .upload-box, .jobs, .status-bar { background: #fff; border: 1px solid #EAECF0; border-radius: 12px; }
.status-bar { margin-top: 18px; padding: 11px 16px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px; }
.status-info, .status-actions { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; }
.status-pill, .dirty-pill { display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; white-space: nowrap; }
.status-pill.published { background: #ECFDF5; color: #047857; border: 1px solid #A7F3D0; }
.status-pill.draft { background: #EFF6FF; color: #2563EB; border: 1px solid #BFDBFE; }
.status-pill .dot { width: 6px; height: 6px; border-radius: 999px; background: currentColor; }
.dirty-pill { background: #FFFBEB; color: #B45309; border: 1px solid #FDE68A; }
.mini-action { display: inline-flex; align-items: center; gap: 5px; height: 32px; padding: 0 11px; border-radius: 8px; border: 1px solid #E0E4EB; background: #fff; color: #344054; font-size: 12px; font-weight: 500; text-decoration: none; white-space: nowrap; }
.mini-action:hover { background: #F8FAFC; }
.mini-action.ai { border-color: #BFDBFE; background: #EFF6FF; color: #1D4ED8; }
.mini-action.ai:hover { background: #DBEAFE; }
.channels, .upload-box { margin-top: 14px; overflow: hidden; }
.channel { width: 100%; text-align: left; gap: 18px; padding: 24px 26px; }
.channel + .channel, .file + .file { border-top: 1px solid #EAECF0; }
.icon, .control { display: grid; place-items: center; width: 44px; height: 44px; flex-shrink: 0; }
.icon { color: #2563EB; background: #EFF5FF; border-radius: 10px; }
.channel strong { font-size: 16px; font-weight: 600; }
.counter, .enter { flex-shrink: 0; }
.enter, .link, .back:hover, .open:hover { color: #2563EB; }
.enter, .link { font-size: 13px; font-weight: 500; gap: 5px; }
.privacy { gap: 7px; margin-top: 16px; font-size: 12px; }
.upload-box { padding: 0 22px 22px; }
.tabs { gap: 24px; margin-bottom: 16px; border-bottom: 1px solid #EAECF0; }
.tabs button { gap: 7px; height: 52px; border-bottom: 2px solid transparent; color: #667085; }
.tabs button[aria-pressed=true] { border-color: #111827; font-weight: 600; color: #111827; }
.drop { flex-direction: column; justify-content: center; border: 1px dashed #CCD3DE; border-radius: 10px; background: #FBFCFE; text-align: center; padding: 28px 14px; }
.drop.dragging { border-color: #2563EB; background: #EFF6FF; }
.drop strong { margin-top: 10px; font-weight: 500; }
.drop .action { margin: 16px 0 10px; }
.drop small, .file small { font-size: 12px; }
.note { display: grid; gap: 12px; }
.note input, .note textarea { width: 100%; min-width: 0; border: 1px solid #D8DDE6; border-radius: 8px; padding: 10px 12px; }
.note textarea { resize: vertical; }
.jobs { margin-top: 12px; padding: 14px 18px; font-size: 13px; }
.job { flex-wrap: wrap; justify-content: space-between; gap: 4px 12px; padding-top: 10px; overflow-wrap: anywhere; }
.error, .danger { color: #B42318; }
.files-heading { margin: 22px 0 6px; }
.file { padding: 10px 15px 10px 22px; font-size: 13px; }
.open { gap: 14px; flex: 1; min-width: 0; text-align: left; margin-right: 12px; }
.open strong { display: block; font-weight: 500; font-size: 14px; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
.control { color: #667085; border-radius: 8px; }
.danger { margin-right: 10px; }
.empty { flex-direction: column; gap: 16px; }
@media (max-width: 760px) {
  .inner { padding: 24px 16px 36px; }
  .context { gap: 8px; padding: 8px 14px; }
  .channel { padding: 18px 15px; gap: 12px; }
  .counter { display: none; }
  .file { padding: 9px 6px 9px 14px; }
  .open { gap: 8px; }
  .upload-box { padding: 0 14px 14px; }
}
@media (max-width: 540px) {
  .picker, .action { height: 40px; padding: 0 8px; font-size: 12px; gap: 4px; }
  .pickers { gap: 6px; }
  .picker:first-child svg:first-child { display: none; }
  .heading { gap: 8px; }
  h1 { font-size: 22px; }
  .channels, .upload-box { margin-top: 16px; }
  .channel { display: grid; grid-template-columns: 34px 1fr auto; column-gap: 10px; row-gap: 5px; }
  .icon { width: 34px; height: 34px; grid-row: 1 / 3; align-self: start; }
  .channel > .grow { display: contents; }
  .channel strong { font-size: 15px; }
  .channel small { grid-row: 2; grid-column: 2 / 4; margin: 0; }
  .enter { grid-area: 1 / 3; font-size: 12px; }
  .privacy { align-items: flex-start; }
  .privacy svg { margin-top: 3px; }
  .back, .link, .danger { min-height: 40px; }
  .back { margin-bottom: 8px; }
  .note input, .note textarea { font-size: 16px; }
  .drop { padding: 20px 10px; }
}
</style>
