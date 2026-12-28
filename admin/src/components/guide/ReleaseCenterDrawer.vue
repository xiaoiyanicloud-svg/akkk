<template>
  <div class="rel-backdrop" role="dialog" aria-modal="true" aria-label="冻结与发布中心" @click.self="emit('close')">
    <section class="rel-panel">
      <header class="rel-head">
        <div class="min-w-0">
          <h2>发布中心 · {{ productCode }}</h2>
          <p>冻结候选 → 逐项真实交互试走 → 明确授权 → 原子切换。未核准对象、过期候选或未通过试走均无法发布。</p>
        </div>
        <button type="button" class="icon-btn" aria-label="关闭发布中心" @click="emit('close')">
          <X :size="18" />
        </button>
      </header>

      <div class="rel-body ak-scroll">
        <div v-if="loadError" role="alert" class="alert-err">
          <span>{{ loadError }}</span>
          <button type="button" class="text-btn" @click="loadAll">重试</button>
        </div>

        <!-- 1. Current live state -->
        <section class="card">
          <div class="card-head">
            <div>
              <strong>当前线上状态</strong>
              <div class="state-row">
                <span class="pill" :class="currentStateClass">{{ currentStateLabel }}</span>
                <small v-if="work">草稿 d{{ work.draft_revision }}</small>
              </div>
            </div>
            <button type="button" class="btn" :disabled="loading" @click="loadAll">
              <RefreshCw :size="13" :class="{ 'animate-spin': loading }" />刷新
            </button>
          </div>
          <div v-if="currentEvent && currentEvent.action === 'publish'" class="suspend-row">
            <input v-model="suspendReason" type="text" maxlength="200" placeholder="如发现错误或撤权，填写紧急暂停原因" />
            <button type="button" class="btn danger-outline" :disabled="busy || !suspendReason.trim()" @click="handleSuspend">
              紧急暂停
            </button>
          </div>
        </section>

        <!-- 2. Build frozen candidate snapshot -->
        <section class="card">
          <div class="card-head">
            <strong>1. 准备要发布的内容</strong>
            <small class="muted">勾选本次要纳入的对象</small>
          </div>
          <p v-if="!work?.items.length" class="mini-empty">知识档案中还没有可冻结的对象，请先到「知识档案」录入并核准。</p>
          <template v-else>
            <div class="pick-list">
              <label v-for="it in work.items" :key="it.item_id" class="pick-row">
                <input type="checkbox" :value="it.item_id" v-model="selectedIds" />
                <span class="min-w-0 truncate">{{ itemTitle(it) }} <small class="muted">r{{ it.head_rev }}</small></span>
                <span class="pill mini" :class="it.approval.status">{{ approvalLabel(it.approval.status) }}</span>
              </label>
            </div>
            <div class="scope-grid">
              <label class="field">
                <span>买家入口</span>
                <select v-model="buildChannel">
                  <option value="STANDARD_DIRECT">直销标准版 (STANDARD_DIRECT)</option>
                  <option value="AMAZON_PURE_SUPPORT">亚马逊纯支持 (AMAZON_PURE_SUPPORT)</option>
                </select>
              </label>
              <label class="field">
                <span>语言</span>
                <select v-model="buildLang">
                  <option value="zh">zh</option>
                  <option value="en">en</option>
                  <option value="de">de</option>
                </select>
              </label>
              <label class="field">
                <span>硬件款式</span>
                <input v-model="buildVariant" type="text" maxlength="32" placeholder="默认 default" />
              </label>
              <label class="field">
                <span>出厂包装</span>
                <input v-model="buildPack" type="text" maxlength="32" placeholder="默认 default" />
              </label>
              <label class="field">
                <span>安装规格</span>
                <input v-model="buildSpec" type="text" maxlength="32" placeholder="默认 default" />
              </label>
              <button type="button" class="btn" @click="addScopeChip">将勾选对象加入范围</button>
            </div>
            <div v-if="scopeChips.length" class="space-y-2">
              <div v-for="scope in scopeChips" :key="scope.key" class="scope-chips">
                <div class="w-full flex items-center justify-between gap-2">
                  <strong>{{ scopeLabel(scope.key) }} · {{ scope.itemIds.length }} 项</strong>
                  <button type="button" class="btn mini" @click="removeScope(scope.key)">移除范围</button>
                </div>
                <ul class="w-full space-y-1">
                  <li v-for="it in work.items.filter(it => scope.itemIds.includes(it.item_id))" :key="it.item_id">
                    {{ itemTitle(it) }}
                  </li>
                </ul>
                <details class="w-full">
                  <summary class="cursor-pointer text-[12px]">调整范围内的对象</summary>
                  <div class="pick-list mt-2">
                    <label v-for="it in work.items" :key="it.item_id" class="pick-row">
                      <input type="checkbox" :value="it.item_id" v-model="scope.itemIds" />
                      <span>{{ itemTitle(it) }}</span>
                    </label>
                  </div>
                </details>
              </div>
            </div>
            <div class="flex justify-end">
              <button type="button" class="btn primary" :disabled="busy || (scopeChips.length ? scopeChips.some(scope => !scope.itemIds.length) : !selectedIds.length)" @click="handleBuildCandidate">
                {{ busy ? '处理中…' : '生成试走版本' }}
              </button>
            </div>
          </template>
          <small v-if="buildError" class="text-err block mt-2">{{ buildError }}</small>
        </section>

        <!-- 3. Candidate list + real interactive trial checklist + publish -->
        <section class="card">
          <div class="card-head">
            <strong>2. 按买家流程试走并确认</strong>
            <small class="muted">{{ candidates.length }} 份候选</small>
          </div>
          <p v-if="!candidates.length" class="mini-empty">尚未生成任何冻结候选。</p>
          <div v-else class="cand-list">
            <article v-for="sn in candidates" :key="sn.snapshot_id" class="cand-card" :class="{ active: activeSnap?.snapshot_id === sn.snapshot_id }">
              <div class="cand-top">
                <div class="min-w-0">
                  <strong>{{ sn.snapshot_id }}</strong>
                  <small class="muted block">{{ sn.members_count }} 项内容 · {{ sn.expired ? '已过期' : '可试走' }}</small>
                  <details><summary class="muted text-[11px] cursor-pointer">排错信息</summary><small>{{ sn.manifest_digest }}</small></details>
                </div>
                <button type="button" class="btn mini" @click="selectCandidate(sn)">
                  {{ activeSnap?.snapshot_id === sn.snapshot_id ? '收起' : '打开试走与授权' }}
                </button>
              </div>

              <div v-if="activeSnap?.snapshot_id === sn.snapshot_id" class="cand-panel">
                <div v-if="previewLoading" class="mini-empty">正在加载服务端必测试走清单与冻结视图…</div>
                <template v-else-if="activePreview">
                  <!-- Stale candidate guard warning -->
                  <div v-if="activePreview.stale_items.length" role="alert" class="stale-box">
                    <strong>旧候选已失效：以下关键对象在冻结后已更新</strong>
                    <div v-for="st in activePreview.stale_items" :key="st.item_id" class="text-[12px]">
                      {{ st.item_id }}：冻结 r{{ st.frozen_rev }} → 当前 {{ st.current_rev === null ? '已删除' : `r${st.current_rev}` }}
                    </div>
                    <small>请重新生成试走版本并重新试走。</small>
                  </div>

                  <!-- Invalid approval/binding warning -->
                  <div v-if="Object.keys(activePreview.invalid_items || {}).length" role="alert" class="stale-box">
                    <strong>检测到已撤回或失效的核准/原件：</strong>
                    <div v-for="(reasons, iid) in activePreview.invalid_items" :key="iid" class="text-[12px]">
                      {{ iid }}：{{ reasons.join('；') }}
                    </div>
                  </div>

                  <!-- Interactive Trial Runner (when merchant opens a specific case) -->
                  <CandidateTrialRunner
                    v-if="runningTrial && activePreview.slices[runningTrial.audience_key]"
                    :product-id="productId"
                    :model-code="productCode"
                    :snapshot-id="sn.snapshot_id"
                    :manifest-digest="sn.manifest_digest"
                    :trial-case="runningTrial"
                    :slice-data="activePreview.slices[runningTrial.audience_key]"
                    @cancel="runningTrial = null"
                    @recorded="onTrialRecorded(sn)"
                  />

                  <!-- Server-generated Required Trial Checklist -->
                  <div v-else class="sub-box">
                    <div class="card-head">
                      <strong class="text-[12px]">必测试走清单（必须全部通过方可发布）</strong>
                      <span class="pill mini" :class="allTrialsPassed ? 'approved' : 'pending'">
                        {{ passedTrialCount }} / {{ activePreview.required_trials.length }} 通过
                      </span>
                    </div>
                    <p v-if="!activePreview.required_trials.length" class="mini-empty">该候选暂无必测路径。</p>
                    <div v-else class="trial-list">
                      <div
                        v-for="tc in activePreview.required_trials"
                        :key="`${tc.audience_key}|${tc.case_key}`"
                        class="trial-row"
                      >
                        <div class="min-w-0 flex-1">
                          <div class="flex items-center gap-2 flex-wrap">
                            <strong class="text-[12.5px]">{{ tc.path_kind === 'success' ? '成功路径' : tc.path_kind === 'handoff' ? '失败交接' : '范围辨识' }} · {{ tc.task_title }}</strong>
                            <span class="pill mini" :class="trialBadgeClass(tc.latest_result)">
                              {{ trialBadgeText(tc.latest_result) }}
                            </span>
                          </div>
                          <small class="muted block truncate">{{ scopeLabel(tc.audience_key) }}</small>
                        </div>
                        <button type="button" class="btn mini" :disabled="busy" @click="runningTrial = tc">
                          {{ tc.latest_result === 'pass' ? '重新实操试走' : '开始实操试走' }}
                        </button>
                      </div>
                    </div>
                  </div>

                  <!-- Step B: Authorize & publish -->
                  <div class="sub-box">
                    <strong class="text-[12px]">正式授权发布（每次切换需重新勾选声明）</strong>
                    <div class="form-grid">
                      <label class="field">
                        <span>厂家授权人</span>
                        <input v-model="pubAuthName" type="text" maxlength="100" placeholder="填写真实授权人姓名" />
                      </label>
                      <label class="field">
                        <span>授权依据（选填）</span>
                        <input v-model="pubAuthRef" type="text" maxlength="200" placeholder="如：书面确认单号或日期" />
                      </label>
                    </div>
                    <label class="agree-row">
                      <input type="checkbox" v-model="pubAgreed" />
                      <span>我确认以上冻结候选内容准确，同意正式切换对客生效（声明 v1.0）</span>
                    </label>
                    <small v-if="!canPublish && !pubError" class="muted block">
                      {{ publishBlockedHint }}
                    </small>
                    <small v-if="pubError" class="text-err block">{{ pubError }}</small>
                    <div class="flex justify-end mt-2">
                      <button type="button" class="btn primary" :disabled="!canPublish || busy" @click="handlePublish(sn)">
                        正式授权发布
                      </button>
                    </div>
                  </div>
                </template>
              </div>
            </article>
          </div>
        </section>

        <!-- 4. Immutable Publication Ledger -->
        <section class="card">
          <div class="card-head">
            <strong>3. 发布记录</strong>
            <small class="muted">{{ publications.length }} 条</small>
          </div>
          <p v-if="!publications.length" class="mini-empty">暂无历史发布记录。</p>
          <div v-else class="pub-list">
            <div v-for="p in publications" :key="p.event_id" class="pub-row">
              <div class="min-w-0">
                <div class="flex items-center gap-2 flex-wrap">
                  <span class="pill mini" :class="p.action === 'publish' ? 'approved' : 'conflict'">
                    {{ p.action === 'publish' ? `正式版 #${p.release_no}` : '紧急暂停' }}
                  </span>
                  <span v-if="p.event_id === stateEventId" class="pill mini linked">当前生效</span>
                  <small class="muted">{{ formatTime(p.occurred_at) }}</small>
                </div>
                <small class="muted block mt-1">
                  {{ p.action === 'publish' ? `授权人：${p.authorized_name || '-'} · 快照 ${p.snapshot_id}` : `暂停原因：${p.reason || '-'}` }}
                </small>
              </div>
              <button
                v-if="p.action === 'publish'"
                type="button"
                class="btn mini"
                :disabled="busy"
                @click="handleRestore(p)"
              >
                复制为新私稿
              </button>
            </div>
          </div>
        </section>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useMessage } from 'naive-ui'
import { RefreshCw, X } from 'lucide-vue-next'
import CandidateTrialRunner from './CandidateTrialRunner.vue'
import type {
  CandidatePreviewResponse,
  ProductWorkResponse,
  ProfileItemWorkDTO,
  PublicationDTO,
  ReleaseSnapshotDTO,
  RequiredTrialDTO,
} from '../../types'
import {
  ApiError,
  apiCreateCandidate,
  apiGetProductWork,
  apiListCandidates,
  apiListPublications,
  apiPreviewCandidate,
  apiPublishCandidate,
  apiRestorePublication,
  apiSuspendProduct,
} from '../../utils/api'

const props = defineProps<{ productId: string; productCode: string }>()
const emit = defineEmits<{ close: []; changed: [] }>()
const message = useMessage()

const loading = ref(false)
const previewLoading = ref(false)
const busy = ref(false)
const loadError = ref('')
const buildError = ref('')
const pubError = ref('')

const work = ref<ProductWorkResponse | null>(null)
const candidates = ref<ReleaseSnapshotDTO[]>([])
const publications = ref<PublicationDTO[]>([])
const stateEventId = ref<string | null>(null)

const selectedIds = ref<string[]>([])
const buildChannel = ref<'STANDARD_DIRECT' | 'AMAZON_PURE_SUPPORT'>('STANDARD_DIRECT')
const buildLang = ref<'zh' | 'en' | 'de'>('zh')
const buildVariant = ref('default')
const buildPack = ref('default')
const buildSpec = ref('default')
const scopeChips = ref<Array<{ key: string; itemIds: string[] }>>([])
const activeSnap = ref<ReleaseSnapshotDTO | null>(null)
const activePreview = ref<CandidatePreviewResponse | null>(null)
const runningTrial = ref<RequiredTrialDTO | null>(null)
const pubAuthName = ref('')
const pubAuthRef = ref('')
const pubAgreed = ref(false)
const suspendReason = ref('')

const currentEvent = computed(() => publications.value.find((p) => p.event_id === stateEventId.value) || null)
const currentStateLabel = computed(() => {
  if (!currentEvent.value) return '尚未通过快照发布'
  return currentEvent.value.action === 'suspend'
    ? '已紧急暂停分发'
    : `已发布 · 第 ${currentEvent.value.release_no} 版`
})
const currentStateClass = computed(() => {
  if (!currentEvent.value) return 'pending'
  return currentEvent.value.action === 'suspend' ? 'conflict' : 'approved'
})

const passedTrialCount = computed(() =>
  (activePreview.value?.required_trials || []).filter((t) => t.latest_result === 'pass').length,
)
const allTrialsPassed = computed(() => {
  const list = activePreview.value?.required_trials || []
  return list.length > 0 && list.every((t) => t.latest_result === 'pass')
})
const hasStaleOrInvalid = computed(() => {
  if (!activePreview.value) return true
  return (
    activePreview.value.stale_items.length > 0 ||
    Object.keys(activePreview.value.invalid_items || {}).length > 0
  )
})
const canPublish = computed(() =>
  Boolean(activePreview.value && allTrialsPassed.value && !hasStaleOrInvalid.value && pubAgreed.value && pubAuthName.value.trim()),
)
const publishBlockedHint = computed(() => {
  if (!activePreview.value) return '请先加载候选预览'
  if (activePreview.value.stale_items.length > 0) return '候选已过期，请重新生成候选并试走'
  if (Object.keys(activePreview.value.invalid_items || {}).length > 0) return '存在已撤回的核准或原件，禁止发布'
  if (!allTrialsPassed.value) return '请先完成并全部通过上方必测试走项'
  if (!pubAuthName.value.trim()) return '请填写厂家授权人姓名'
  if (!pubAgreed.value) return '请勾选授权声明'
  return ''
})

function newKey(prefix: string): string {
  const rand = typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID().replace(/-/g, '')
    : `${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`
  return `${prefix}_${rand}`
}

function itemTitle(it: ProfileItemWorkDTO): string {
  return it.revision?.payload?.title || it.stable_key
}

function approvalLabel(s: string): string {
  return ({ approved: '已核准', pending: '待核准', conflict: '有冲突', rejected: '已否决', withdrawn: '已撤回' } as Record<string, string>)[s] || s
}

function trialBadgeClass(r?: string): string {
  if (r === 'pass') return 'approved'
  if (r === 'fail' || r === 'blocked') return 'conflict'
  return 'pending'
}

function trialBadgeText(r?: string): string {
  if (r === 'pass') return '已通过'
  if (r === 'fail') return '未通过'
  if (r === 'blocked') return '受阻'
  return '待试走'
}

function formatTime(iso: string | null): string {
  return iso ? new Date(iso).toLocaleString('zh-CN', { hour12: false }) : '-'
}

function formatPublishErr(err: unknown): string {
  if (err instanceof ApiError) {
    const raw = err.data?.detail
    if (raw && typeof raw === 'object' && 'message' in raw) return String(raw.message)
    return err.message
  }
  return '正式发布失败'
}

async function loadAll() {
  loading.value = true
  loadError.value = ''
  try {
    const [w, c, p] = await Promise.all([
      apiGetProductWork(props.productId),
      apiListCandidates(props.productId),
      apiListPublications(props.productId),
    ])
    work.value = { ...w, items: w.items.filter(it => !it.revision?.payload?.lookup_kind) }
    candidates.value = c.items.filter(sn => {
      const cases = sn.scope_plan.required_trials as Array<{ path_kind: string }> | undefined
      return !cases?.length || cases.some(item => !item.path_kind.startsWith('lookup_'))
    })
    publications.value = p.items
    stateEventId.value = p.state_event_id
  } catch (err) {
    loadError.value = err instanceof ApiError ? err.message : '读取发布数据失败'
  } finally {
    loading.value = false
  }
}

let previewRequest = 0
async function refreshPreview(sn: ReleaseSnapshotDTO) {
  if (activeSnap.value?.snapshot_id !== sn.snapshot_id) return
  const turn = ++previewRequest
  const current = () => turn === previewRequest && activeSnap.value?.snapshot_id === sn.snapshot_id
  activePreview.value = null
  pubAgreed.value = false
  previewLoading.value = true
  try {
    const result = await apiPreviewCandidate(props.productId, sn.snapshot_id)
    if (current()) activePreview.value = result
  } catch (err) {
    if (!current()) return
    activePreview.value = null
    pubError.value = err instanceof ApiError ? err.message : '读取试走预览失败'
  } finally {
    if (current()) previewLoading.value = false
  }
}

function currentScopeKey(): string {
  const v = buildVariant.value.trim() || 'default'
  const p = buildPack.value.trim() || 'default'
  const s = buildSpec.value.trim() || 'default'
  return `${buildChannel.value}|${buildLang.value}|${v}|${p}|${s}`
}

function scopeLabel(key: string) {
  const [channel, lang, variant, pack, spec] = key.split('|')
  return [
    channel === 'STANDARD_DIRECT' ? '直销' : '亚马逊',
    ({ zh: '中文', en: '英文', de: '德文' } as Record<string, string>)[lang] || lang,
    ...[variant, pack, spec].filter(value => value !== 'default'),
  ].join(' · ')
}

function addScopeChip() {
  if (!selectedIds.value.length) {
    buildError.value = '请先勾选当前范围需要发布的对象。'
    return
  }
  const key = currentScopeKey()
  const existing = scopeChips.value.find(scope => scope.key === key)
  if (existing) existing.itemIds = [...selectedIds.value]
  else scopeChips.value.push({ key, itemIds: [...selectedIds.value] })
  selectedIds.value = []
  buildError.value = ''
}

function removeScope(key: string) {
  scopeChips.value = scopeChips.value.filter(scope => scope.key !== key)
}

async function handleBuildCandidate() {
  if (scopeChips.value.length && selectedIds.value.length) {
    buildError.value = '还有勾选的对象未加入范围，请先点「加入范围」。'
    return
  }
  busy.value = true
  buildError.value = ''
  try {
    const scopes = scopeChips.value.length
      ? scopeChips.value
      : [{ key: currentScopeKey(), itemIds: selectedIds.value }]
    const auds = scopes.map(scope => scope.key)
    const itemScopes = new Map<string, string[]>()
    for (const scope of scopes) {
      for (const id of scope.itemIds) {
        itemScopes.set(id, [...(itemScopes.get(id) ?? []), scope.key])
      }
    }
    const res = await apiCreateCandidate(props.productId, {
      request_key: newKey('snp'),
      base_event_id: stateEventId.value,
      selected_items: Array.from(itemScopes, ([id, audience_keys]) => {
        const it = work.value?.items.find((x) => x.item_id === id)
        return { item_id: id, rev: it?.head_rev, audience_keys }
      }),
      audience_keys: auds,
      retain_from_base: true,
    })
    message.success('已生成试走版本快照')
    await loadAll()
    await selectCandidate(res.snapshot)
  } catch (err) {
    buildError.value = err instanceof ApiError ? err.message : '构建候选失败'
  } finally {
    busy.value = false
  }
}

async function selectCandidate(sn: ReleaseSnapshotDTO) {
  ++previewRequest
  previewLoading.value = false
  pubAgreed.value = false
  pubAuthName.value = ''
  pubAuthRef.value = ''
  pubError.value = ''
  runningTrial.value = null
  if (activeSnap.value?.snapshot_id === sn.snapshot_id) {
    activeSnap.value = null
    activePreview.value = null
    return
  }
  activeSnap.value = sn
  await refreshPreview(sn)
}

async function onTrialRecorded(sn: ReleaseSnapshotDTO) {
  runningTrial.value = null
  message.success('已记录真实交互试走结果')
  await refreshPreview(sn)
  await loadAll()
}

async function handlePublish(sn: ReleaseSnapshotDTO) {
  if (busy.value || !canPublish.value || activeSnap.value?.snapshot_id !== sn.snapshot_id) return
  busy.value = true
  pubError.value = ''
  try {
    const res = await apiPublishCandidate(props.productId, {
      request_key: newKey('pub'),
      snapshot_id: sn.snapshot_id,
      manifest_digest: sn.manifest_digest,
      base_event_id: stateEventId.value,
      authorized_name: pubAuthName.value.trim(),
      authorization_ref: pubAuthRef.value.trim(),
      statement_version: 'v1.0',
      agreed: pubAgreed.value,
    })
    pubAgreed.value = false
    message.success(`正式版 #${res.publication.release_no} 已原子生效`)
    activeSnap.value = null
    activePreview.value = null
    await loadAll()
    emit('changed')
  } catch (err) {
    pubError.value = formatPublishErr(err)
  } finally {
    busy.value = false
  }
}

async function handleSuspend() {
  if (busy.value || !window.confirm('将暂停该机型全部正式指南。买家和客服都将无法继续使用当前指导，确定暂停吗？')) return
  busy.value = true
  try {
    await apiSuspendProduct(props.productId, {
      request_key: newKey('sus'),
      expected_event_id: stateEventId.value,
      reason: suspendReason.value.trim(),
    })
    suspendReason.value = ''
    message.success('已执行紧急暂停，线上分发已立即停止')
    await loadAll()
    emit('changed')
  } catch (err) {
    message.error(err instanceof ApiError ? err.message : '暂停失败')
  } finally {
    busy.value = false
  }
}

async function handleRestore(p: PublicationDTO) {
  busy.value = true
  try {
    await apiRestorePublication(props.productId, { request_key: newKey('rst'), event_id: p.event_id })
    message.success(`已将 #${p.release_no} 复制为新私有草稿（未改变线上版）`)
    await loadAll()
  } catch (err) {
    message.error(err instanceof ApiError ? err.message : '恢复私稿失败')
  } finally {
    busy.value = false
  }
}

onMounted(() => {
  void loadAll()
})
</script>

<style scoped>
.rel-backdrop { position: fixed; inset: 0; z-index: 60; background: rgba(17, 24, 39, 0.42); display: flex; justify-content: flex-end; }
.rel-panel { width: min(760px, 100vw); height: 100%; background: #F5F6F8; display: flex; flex-direction: column; border-left: 1px solid #EAECF0; overflow-x: hidden; }
.rel-head { padding: 14px 20px; background: #fff; border-bottom: 1px solid #EAECF0; display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
.rel-head h2 { margin: 0; font-size: 17px; font-weight: 650; color: #111827; }
.rel-head p { margin: 4px 0 0; font-size: 12px; color: #667085; }
.icon-btn { width: 34px; height: 34px; border-radius: 8px; border: 1px solid #EAECF0; background: #fff; display: grid; place-items: center; color: #475467; cursor: pointer; flex-shrink: 0; }
.rel-body { flex: 1; min-height: 0; overflow-y: auto; padding: 16px 20px 28px; display: flex; flex-direction: column; gap: 12px; }
.card { background: #fff; border: 1px solid #EAECF0; border-radius: 12px; padding: 14px 16px; display: grid; gap: 10px; min-width: 0; }
.card-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 14px; color: #111827; }
.state-row { display: flex; align-items: center; gap: 8px; margin-top: 6px; flex-wrap: wrap; }
.suspend-row, .row-actions { display: flex; align-items: flex-end; gap: 8px; flex-wrap: wrap; }
.suspend-row input, .field input, .field select { flex: 1; min-width: 0; width: 100%; border: 1px solid #D8DDE6; border-radius: 8px; padding: 7px 10px; font-size: 13px; background: #fff; color: #111827; box-sizing: border-box; }
.scope-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; align-items: end; }
.scope-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.chip-x { border: 0; background: transparent; color: #1D4ED8; font-weight: 700; cursor: pointer; margin-left: 4px; padding: 0 2px; }
.field { display: grid; gap: 4px; font-size: 12px; color: #344054; font-weight: 500; min-width: 0; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }
.pick-list, .cand-list, .pub-list, .trial-list { display: grid; gap: 8px; }
.pick-row { display: flex; align-items: center; gap: 8px; padding: 8px 10px; border: 1px solid #EAECF0; border-radius: 8px; font-size: 13px; cursor: pointer; min-width: 0; }
.pick-row input[type='checkbox'] { width: 15px; height: 15px; flex-shrink: 0; accent-color: #111827; }
.pick-row .pill { margin-left: auto; }
.cand-card { border: 1px solid #EAECF0; border-radius: 10px; padding: 10px 12px; display: grid; gap: 8px; min-width: 0; }
.cand-card.active { border-color: #2563EB; background: #FBFCFE; }
.cand-top, .pub-row, .trial-row { display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap; font-size: 13px; min-width: 0; }
.pub-row, .trial-row { padding: 8px 10px; background: #F9FAFB; border-radius: 8px; border: 1px solid #EAECF0; }
.cand-panel { border-top: 1px solid #EAECF0; padding-top: 10px; display: grid; gap: 10px; min-width: 0; }
.sub-box { background: #fff; border: 1px solid #EAECF0; border-radius: 8px; padding: 10px; display: grid; gap: 8px; min-width: 0; }
.stale-box { background: #FEF2F2; border: 1px solid #FECACA; color: #991B1B; border-radius: 8px; padding: 10px; display: grid; gap: 4px; font-size: 12.5px; }
.agree-row { display: inline-flex; align-items: flex-start; gap: 6px; font-size: 12px; color: #344054; cursor: pointer; margin-top: 2px; }
.agree-row input[type='checkbox'] { width: 15px; height: 15px; margin-top: 2px; flex-shrink: 0; accent-color: #111827; }
.pill { font-size: 11px; padding: 2px 8px; border-radius: 999px; font-weight: 600; white-space: nowrap; }
.pill.mini { font-size: 11px; padding: 1px 7px; }
.pill.approved { background: #ECFDF5; color: #047857; }
.pill.pending { background: #FFFBEB; color: #B45309; }
.pill.conflict, .pill.rejected, .pill.withdrawn { background: #FEF2F2; color: #B42318; }
.pill.linked { background: #EFF6FF; color: #1D4ED8; }
.btn { display: inline-flex; align-items: center; gap: 5px; height: 32px; padding: 0 11px; border-radius: 8px; border: 1px solid #E0E4EB; background: #fff; color: #111827; font-size: 12px; font-weight: 500; cursor: pointer; white-space: nowrap; }
.btn.mini { height: 28px; padding: 0 9px; }
.btn.primary { background: #111827; border-color: #111827; color: #fff; }
.btn.danger-outline { border-color: #FECACA; color: #B42318; background: #fff; }
.btn:disabled { opacity: .5; cursor: default; }
.alert-err { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 8px; background: #FEF2F2; border: 1px solid #FECACA; color: #B42318; font-size: 12px; }
.text-btn { color: #2563EB; font-size: 12px; cursor: pointer; }
.text-err { color: #B42318; font-size: 12px; }
.muted { color: #667085; font-size: 12px; }
.mini-empty { color: #667085; font-size: 12px; margin: 0; }
@media (max-width: 640px) {
  .rel-head { padding: 12px 14px; }
  .rel-body { padding: 12px 14px 24px; }
  .form-grid, .scope-grid { grid-template-columns: 1fr; }
}
</style>
