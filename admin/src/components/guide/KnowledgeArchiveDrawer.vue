<template>
  <div class="archive-backdrop" role="dialog" aria-modal="true" aria-label="产品知识档案与核准" @click.self="closeArchive">
    <section class="archive-panel">
      <!-- Header -->
      <header class="archive-head">
        <div class="min-w-0">
          <div class="head-title-row">
            <button v-if="editing" type="button" class="back-btn" @click="backToList">
              <ArrowLeft :size="15" />返回列表
            </button>
            <h2 v-else>买家任务 · {{ productCode }}</h2>
            <span v-if="!editing && work" class="rev-pill">草稿 d{{ work.draft_revision }}</span>
          </div>
          <p class="head-sub">
            {{ editing ? '一次只编辑一个对象，保存仅写入私有修订，不影响买家当前线上版。' : '先查看买家能做什么，再逐项完善步骤、依据和厂家核准。' }}
          </p>
        </div>
        <button type="button" class="icon-btn" aria-label="关闭知识档案" @click="closeArchive">
          <X :size="18" />
        </button>
      </header>

      <div class="archive-body ak-scroll">
        <div v-if="loadError" role="alert" class="alert-err">
          <span>{{ loadError }}</span>
          <button type="button" class="text-btn" @click="loadWork">重试</button>
        </div>

        <!-- Secondary View: Object List -->
        <template v-if="!editing">
          <div class="toolbar">
            <div class="filter-tabs" role="tablist">
              <button v-for="tab in tabs" :key="tab.key" type="button" role="tab" :aria-selected="activeTab === tab.key" @click="activeTab = tab.key">
                {{ tab.label }}
              </button>
            </div>
            <div class="toolbar-right">
              <button type="button" class="btn" :disabled="loading" @click="loadWork">
                <RefreshCw :size="13" :class="{ 'animate-spin': loading }" />刷新
              </button>
              <select v-model="newKind" class="mini-select" aria-label="新建对象类型">
                <option v-for="k in creatableKinds" :key="k.value" :value="k.value">{{ k.label }}</option>
              </select>
              <button type="button" class="btn primary" @click="startCreate(newKind)">
                <Plus :size="14" />新建
              </button>
            </div>
          </div>

          <p v-if="loading && !work" class="muted" role="status">正在读取私有知识档案…</p>
          <div v-else-if="!loadError && !filteredItems.length" class="empty-card">
            <strong>当前分类下还没有内容</strong>
            <button v-if="work?.items.length" class="btn mini" type="button" @click="activeTab = 'all'">查看全部（{{ work.items.length }}）</button>
            <small v-else>从右上方选择要创建的内容，再点「新建」。</small>
          </div>
          <div v-else-if="!loadError" class="item-list">
            <article v-for="it in filteredItems" :key="it.item_id" class="card item-row">
              <div class="min-w-0">
                <div class="row-top">
                  <span class="kind-badge">{{ kindLabel(it.item_kind) }}</span>
                  <strong class="truncate">{{ itemTitle(it) }}</strong>
                  <span class="rev-badge">r{{ it.head_rev }}</span>
                </div>
                <div class="row-meta">
                  <span class="status-pill" :class="it.approval.status">{{ approvalLabel(it.approval.status) }}</span>
                  <span>核准 {{ it.approval.approved_count }}/{{ it.approval.required_duties.length }}</span>
                  <span>依据 {{ it.evidence.length }} 条</span>
                  <span v-if="it.refs.length">引用 {{ it.refs.length }} 项</span>
                </div>
              </div>
              <div class="flex shrink-0 flex-wrap gap-2">
                <button v-if="it.item_kind === 'task'" type="button" class="btn mini" @click="openItem(it); openTaskPreview()">查看买家内容</button>
                <button type="button" class="btn mini" @click="openItem(it)">编辑与核准</button>
              </div>
            </article>
          </div>
        </template>

        <!-- Tertiary View: Single Object Focus -->
        <template v-else-if="editor">
          <div class="editor-top">
            <div class="mode-tabs">
              <button type="button" :aria-pressed="subView === 'edit'" @click="subView = 'edit'">编辑</button>
              <button v-if="editor.item_kind === 'task' && editor.item_id" type="button" :aria-pressed="subView === 'preview'" @click="openTaskPreview">
                买家预览
              </button>
              <button v-if="editor.item_id" type="button" :aria-pressed="subView === 'evidence'" @click="subView = 'evidence'">
                资料依据 ({{ currentItem?.evidence.length || 0 }})
              </button>
              <button v-if="editor.item_id" type="button" :aria-pressed="subView === 'approve'" @click="subView = 'approve'">
                职责核准
              </button>
              <button v-if="editor.item_id" type="button" :aria-pressed="subView === 'impact'" @click="openImpact">
                影响反查
              </button>
            </div>
            <span class="kind-badge">{{ kindLabel(editor.item_kind) }}{{ editor.head_rev ? ` · r${editor.head_rev}` : ' · 新建草稿' }}</span>
          </div>

          <!-- Edit Pane -->
          <fieldset v-if="subView === 'edit'" class="card form-card" :disabled="saving">
            <label class="field">
              <span>名称 / 标题</span>
              <input v-model="editor.title" type="text" maxlength="120" placeholder="请输入真实名称，如：我要换滤芯" />
            </label>

            <label v-if="editor.item_kind === 'task'" class="field">
              <span>用户目标说明</span>
              <textarea v-model="editor.goal" rows="2" maxlength="400" placeholder="说明完成该任务后买家应能达到什么结果" />
            </label>

            <template v-if="editor.item_kind === 'task'">
              <label class="field">
                <span>任务用途</span>
                <select v-model="editor.scene">
                  <option value="install">开箱与安装</option>
                  <option value="operation">日常操作与保养</option>
                  <option value="fault">故障排查</option>
                </select>
              </label>
              <label class="field">
                <span>是否先核对耗材适配</span>
                <select v-model="editor.maintenanceMode">
                  <option value="">普通任务，直接开始</option>
                  <option value="self_service">核对适配后由买家更换</option>
                  <option value="professional">核对后联系专业人员</option>
                </select>
              </label>
              <template v-if="editor.maintenanceMode">
                <label class="field">
                  <span>适配耗材的可见标记</span>
                  <input v-model="editor.compatiblePart" maxlength="120" placeholder="填写包装或耗材上能找到的型号标记" />
                </label>
                <label class="field">
                  <span>买家怎样核对</span>
                  <textarea v-model="editor.compatibilityCue" rows="2" maxlength="300" placeholder="说明去哪里看标记，以及如何确认是一致的" />
                </label>
                <p class="mini-empty">对不上、看不清或已经换过仍亮，直接进入下面设置的人工交接。</p>
              </template>
            </template>

            <template v-if="editor.item_kind === 'step'">
              <label class="field">
                <span>具体操作指令</span>
                <textarea v-model="editor.instruction" rows="3" maxlength="1200" placeholder="用一句清晰的动词句描述操作方法" />
              </label>
              <label class="field">
                <span>完成核对依据</span>
                <input v-model="editor.success_check" type="text" maxlength="300" placeholder="如：听到咔嗒声且指示灯转蓝" />
              </label>
            </template>

            <template v-else-if="editor.item_kind === 'pack_line'">
              <div class="form-grid">
                <label class="field">
                  <span>数量（未核实请留空）</span>
                  <input v-model="editor.quantity" type="text" maxlength="32" placeholder="如：3" />
                </label>
                <label class="field">
                  <span>单位</span>
                  <input v-model="editor.unit" type="text" maxlength="24" placeholder="如：个" />
                </label>
                <label class="field">
                  <span>交付形态</span>
                  <input v-model="editor.delivery_form" type="text" maxlength="32" placeholder="如：散装 / 预装" />
                </label>
                <label class="field">
                  <span>包装位置</span>
                  <input v-model="editor.location" type="text" maxlength="64" placeholder="如：附件袋" />
                </label>
              </div>
            </template>

            <template v-else-if="editor.item_kind === 'safety' || editor.item_kind === 'service' || editor.item_kind === 'fault'">
              <label class="field">
                <span>正文 / 规则说明</span>
                <textarea v-model="editor.text" rows="3" maxlength="1200" placeholder="填写经过核实的警示、故障现象或人工交接路径" />
              </label>
            </template>

            <template v-else-if="editor.item_kind !== 'task'">
              <label class="field">
                <span>补充说明</span>
                <textarea v-model="editor.text" rows="3" maxlength="1200" placeholder="填写当前对象的关键事实说明" />
              </label>
            </template>

            <label v-if="editor.item_kind === 'media'" class="field">
              <span>原件图片</span>
              <select v-model="editor.copyKey">
                <option value="">先在收件箱授权对客展示</option>
                <option v-for="img in mediaSourceOptions" :key="img.key" :value="img.key">{{ img.label }}</option>
              </select>
            </label>
            <label v-if="editor.item_kind === 'task' || editor.item_kind === 'step'" class="field">
              <span>对照图（可选）</span>
              <select v-model="editor.imageId">
                <option value="">无对照图</option>
                <option v-for="img in mediaItems" :key="img.item_id" :value="img.item_id">{{ itemTitle(img) }}</option>
              </select>
            </label>

            <!-- Task refs picker -->
            <div v-if="editor.item_kind === 'task'" class="refs-section">
              <div class="refs-head">
                <span>关联步骤（按顺序）</span>
                <div class="flex gap-2">
                  <select v-model="addRefStepId" class="mini-select" aria-label="选择要关联的步骤">
                    <option value="">选择步骤…</option>
                    <option v-for="st in stepOptions" :key="st.item_id" :value="st.item_id">
                      {{ itemTitle(st) }} (r{{ st.head_rev }})
                    </option>
                  </select>
                  <button type="button" class="btn mini" :disabled="!addRefStepId" @click="addRef('steps', addRefStepId, 'dependency')">添加</button>
                </div>
              </div>
              <div v-if="!taskRefsBySlot('steps').length" class="mini-empty">暂未关联步骤</div>
              <div v-for="(rf, idx) in taskRefsBySlot('steps')" :key="rf.target_id + '-' + idx" class="ref-row">
                <span class="truncate">{{ idx + 1 }}. {{ refTitle(rf.target_id) }} <small class="text-muted">r{{ rf.target_rev }}</small></span>
                <div class="flex gap-1">
                  <button type="button" class="btn mini" :disabled="idx === 0" @click="moveStepRef(idx, -1)">上移</button>
                  <button type="button" class="btn mini" @click="removeRef('steps', rf.target_id)">移除</button>
                </div>
              </div>

              <div class="refs-head mt-3">
                <span>失败 / 未恢复交接出口</span>
                <div class="flex gap-2">
                  <select v-model="addRefExitId" class="mini-select" aria-label="选择交接出口">
                    <option value="">选择出口对象…</option>
                    <option v-for="sv in exitOptions" :key="sv.item_id" :value="sv.item_id">
                      {{ kindLabel(sv.item_kind) }} · {{ itemTitle(sv) }} (r{{ sv.head_rev }})
                    </option>
                  </select>
                  <button type="button" class="btn mini" :disabled="!addRefExitId" @click="addRef('failure_exit', addRefExitId, 'navigation')">添加</button>
                </div>
              </div>
              <div v-if="!taskRefsBySlot('failure_exit').length" class="mini-empty">未配置失败交接出口（建议至少关联一个人工服务对象）</div>
              <div v-for="rf in taskRefsBySlot('failure_exit')" :key="rf.target_id" class="ref-row">
                <span class="truncate">{{ refTitle(rf.target_id) }} <small class="text-muted">r{{ rf.target_rev ?? '最新' }}</small></span>
                <button type="button" class="btn mini" @click="removeRef('failure_exit', rf.target_id)">移除</button>
              </div>
            </div>

            <label class="field">
              <span>修改备注（选填）</span>
              <input v-model="editor.reason" type="text" maxlength="200" placeholder="说明本次改了什么、为何修改" />
            </label>

            <div v-if="saveError" role="alert" class="alert-err">
              <span>{{ saveError }}</span>
              <button v-if="editor.item_id" type="button" class="text-btn" @click="reloadCurrentItem">刷新最新修订</button>
            </div>

            <div class="form-foot">
              <button type="button" class="btn" :disabled="saving" @click="saveEditor(true)">暂存并返回</button>
              <button type="button" class="btn primary" :disabled="saving || !editor.title.trim()" @click="saveEditor()">
                {{ saving ? '保存中…' : '保存私有修订' }}
              </button>
            </div>
          </fieldset>

          <!-- Buyer Preview Pane (Owner Private Only) -->
          <div v-else-if="subView === 'preview'" class="card form-card">
            <div class="preview-banner">
              <span>私有试走预览 · 未发布（不计入买家统计与工单）</span>
            </div>
            <p v-if="previewLoading" class="muted">正在组装预览…</p>
            <template v-else-if="previewData">
              <h3 class="pv-title">{{ previewData.title }}</h3>
              <p v-if="previewData.goal" class="pv-sub">{{ previewData.goal }}</p>
              <div v-if="previewData.gaps.length" class="gap-box">
                <strong>当前待补缺口</strong>
                <ul>
                  <li v-for="(g, i) in previewData.gaps" :key="i">{{ g }}</li>
                </ul>
              </div>
              <div class="pv-steps">
                <div v-for="(st, i) in previewData.steps" :key="st.item_id" class="pv-step">
                  <strong>{{ i + 1 }}. {{ st.title }}</strong>
                  <p>{{ st.instruction || '待填写操作指令' }}</p>
                  <small v-if="st.success_check">核对：{{ st.success_check }}</small>
                  <span class="status-pill" :class="st.approval_status">{{ approvalLabel(st.approval_status) }}</span>
                </div>
              </div>
              <div v-if="previewData.failure_exits.length" class="pv-exit">
                <strong>未完成 / 仍异常时：</strong>
                <span>{{ previewData.failure_exits.map((e) => e.title).join(' / ') }}</span>
              </div>
            </template>
          </div>

          <!-- Evidence Pane (T13) -->
          <div v-else-if="subView === 'evidence'" class="card form-card">
            <div v-if="currentItem?.evidence.length" class="ev-list">
              <div v-for="ev in currentItem.evidence" :key="ev.evidence_id" class="ev-item">
                <div class="row-top">
                  <span class="kind-badge">{{ sourceRoleLabel(ev.source_role) }}</span>
                  <span class="rev-badge">{{ ev.field_code }}</span>
                  <small class="text-muted">{{ ev.originator || '原件绑定' }}</small>
                </div>
                <p class="ev-text">{{ ev.statement || ev.excerpt || '已关联原件版本' }}</p>
                <small v-if="ev.locator" class="text-muted">定位：{{ JSON.stringify(ev.locator) }}</small>
              </div>
            </div>
            <p v-else class="mini-empty">当前修订 r{{ editor.head_rev }} 还没有出处依据。</p>

            <div class="divider" />
            <strong class="block text-[13px] mb-2">追加一条依据（会生成新修订 r{{ editor.head_rev + 1 }}）</strong>
            <div class="form-grid">
              <label class="field">
                <span>依据来源角色</span>
                <select v-model="evDraft.source_role">
                  <option value="manufacturer_reply">厂家书面答复</option>
                  <option value="manufacturer_doc">厂家正式原件</option>
                  <option value="physical_photo">实物核对照片</option>
                  <option value="cs_note">客服笔记（不可支撑技术/仓储核准）</option>
                  <option value="customer_quote">买家原话（不可支撑技术/仓储核准）</option>
                </select>
              </label>
              <label class="field">
                <span>确认人 / 出处方</span>
                <input v-model="evDraft.originator" type="text" maxlength="120" placeholder="如：王工（研发部）" />
              </label>
            </div>
            <label v-if="productBindings.length" class="field">
              <span>可选：绑定本机型已授权原件（留空为书面陈述）</span>
              <select v-model="evDraft.bindingKey">
                <option value="">无文件（仅书面陈述）</option>
                <option v-for="pb in productBindings" :key="pb.key" :value="pb.key">{{ pb.label }}</option>
              </select>
            </label>
            <label v-if="evDraft.bindingKey" class="field">
              <span>PDF 页码（可选）</span>
              <input v-model.number="evDraft.pdfPage" type="number" min="1" placeholder="如：2" />
            </label>
            <label class="field">
              <span>陈述内容 / 原文摘录</span>
              <textarea v-model="evDraft.statement" rows="2" maxlength="1000" placeholder="记录确认原话或原文摘录，避免空泛表述" />
            </label>
            <div class="form-foot">
              <span />
              <button type="button" class="btn primary" :disabled="saving || (!evDraft.statement.trim() && !evDraft.bindingKey)" @click="appendEvidence">
                添加依据并保存修订
              </button>
            </div>
          </div>

          <!-- Decisions Pane (T14) -->
          <div v-else-if="subView === 'approve'" class="card form-card">
            <div class="duty-grid">
              <div v-for="d in currentItem?.approval.duties || []" :key="d.duty" class="duty-card">
                <span class="font-semibold text-[12px]">{{ dutyLabel(d.duty) }}</span>
                <span class="status-pill" :class="d.action === 'missing' ? 'pending' : d.action">
                  {{ d.action === 'missing' ? '待核准' : actionLabel(d.action) }}
                </span>
                <small v-if="d.business_person" class="text-muted">{{ d.business_person }}</small>
              </div>
            </div>

            <div class="divider" />
            <div class="form-grid">
              <label class="field">
                <span>核准职责</span>
                <select v-model="decDraft.duty">
                  <option value="tech">技术负责人</option>
                  <option value="warehouse">仓储负责人</option>
                  <option value="after_sales">售后负责人</option>
                  <option value="ops">运营负责人</option>
                  <option value="owner_auth">商家授权人</option>
                </select>
              </label>
              <label class="field">
                <span>决定动作</span>
                <select v-model="decDraft.action">
                  <option value="approve">核准</option>
                  <option value="conflict">标记有冲突</option>
                  <option value="reject">否决</option>
                  <option value="withdraw">撤回决定</option>
                </select>
              </label>
            </div>
            <label class="field">
              <span>实际业务确认人</span>
              <input v-model="decDraft.business_person" type="text" maxlength="100" placeholder="填写实际核对人姓名或岗位" />
            </label>
            <div v-if="currentItem?.evidence.length" class="field">
              <span>引用本修订依据（可多选）</span>
              <div class="check-col">
                <label v-for="ev in currentItem.evidence" :key="ev.evidence_id" class="check-item">
                  <input type="checkbox" :value="ev.evidence_id" v-model="decDraft.evidence_set" />
                  <span>{{ sourceRoleLabel(ev.source_role) }} · {{ (ev.statement || ev.excerpt || ev.evidence_id).slice(0, 48) }}</span>
                </label>
              </div>
            </div>
            <label class="field">
              <span>决定说明</span>
              <input v-model="decDraft.reason" type="text" maxlength="300" placeholder="如：已对照实物确认" />
            </label>
            <small v-if="decError" class="text-err">{{ decError }}</small>
            <div class="form-foot">
              <span />
              <button type="button" class="btn primary" :disabled="saving || !decDraft.business_person.trim()" @click="submitDecision">
                登记核准决定
              </button>
            </div>
          </div>

          <!-- Impact Pane (T12 reverse BFS) -->
          <div v-else-if="subView === 'impact'" class="card form-card">
            <p v-if="impactLoading" class="muted">正在反查上游依赖…</p>
            <template v-else-if="impactData">
              <div class="impact-block">
                <strong>本版引用 · {{ impactData.published_members.length }} 处</strong>
                <p v-if="!impactData.published_members.length" class="mini-empty">{{ impactData.official_status === 'v1_suspended' ? '当前已暂停，请在恢复前核对许可。' : '当前正式版未引用这份修订。' }}</p>
                <div v-for="m in impactData.published_members" :key="m.audience_key + m.item_id" class="ref-row">
                  <span>第 {{ m.release_no }} 版 · {{ refTitle(m.item_id) }} (r{{ m.rev }}) · {{ m.available ? '在用' : '已受限' }}</span>
                  <small class="text-muted">{{ m.audience_key }} · {{ m.use_mask }}</small>
                </div>
              </div>
              <div class="impact-block">
                <strong>受影响的当前草稿对象（{{ impactData.affected_draft_items.length }}）</strong>
                <p v-if="!impactData.affected_draft_items.length" class="mini-empty">没有其他当前草稿引用本修订。</p>
                <div v-for="a in impactData.affected_draft_items" :key="a.item_id + a.rev" class="ref-row">
                  <span>{{ kindLabel(a.item_kind) }} · {{ refTitle(a.item_id) }} (r{{ a.rev }})</span>
                  <small class="text-muted">经 {{ a.via_slot }}</small>
                </div>
              </div>
              <div class="impact-block mt-3">
                <strong>需要重核的已核准决定（{{ impactData.affected_approvals_to_recheck.length }}）</strong>
                <p v-if="!impactData.affected_approvals_to_recheck.length" class="mini-empty">无受影响的已核准决定。</p>
                <div v-for="ap in impactData.affected_approvals_to_recheck" :key="ap.decision_id" class="ref-row">
                  <span>{{ refTitle(ap.item_id) }} · {{ dutyLabel(ap.duty) }}</span>
                  <small class="text-muted">{{ ap.business_person }}</small>
                </div>
              </div>
            </template>
          </div>
        </template>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useMessage } from 'naive-ui'
import { ArrowLeft, Plus, RefreshCw, X } from 'lucide-vue-next'
import type {
  EvidenceSourceRole,
  PrivateTaskPreviewResponse,
  ProductImpactResponse,
  ProductWorkResponse,
  ProfileItemKind,
  ProfileItemWorkDTO,
  ReviewAction,
  ReviewDuty,
  RevisionRefDTO,
} from '../../types'
import {
  ApiError,
  apiApplyProductChanges,
  apiGetProductImpact,
  apiGetProductWork,
  apiListSources,
  apiPreviewPrivateTask,
  apiRecordProductDecisions,
} from '../../utils/api'

const props = defineProps<{ productId: string; productCode: string; initialScene?: string }>()
const emit = defineEmits<{ close: [] }>()
const message = useMessage()

const work = ref<ProductWorkResponse | null>(null)
const loading = ref(false)
const loadError = ref('')
const activeTab = ref<'all' | 'tasks' | 'steps' | 'parts' | 'support'>('tasks')
const newKind = ref<ProfileItemKind>('task')

const editing = ref(false)
const subView = ref<'edit' | 'preview' | 'evidence' | 'approve' | 'impact'>('edit')
const saving = ref(false)
const initialEditor = ref('')
const unsaved = computed(() => !!editor.value && JSON.stringify(editor.value) !== initialEditor.value)
const saveError = ref('')
const decError = ref('')

const previewData = ref<PrivateTaskPreviewResponse | null>(null)
const previewLoading = ref(false)
const impactData = ref<ProductImpactResponse | null>(null)
const impactLoading = ref(false)
const addRefStepId = ref('')
const addRefExitId = ref('')

const productBindings = ref<Array<{ key: string; binding_id: string; grant_rev: number; label: string; display?: boolean }>>([])

const tabs = [
  { key: 'all', label: '全部' },
  { key: 'tasks', label: '任务' },
  { key: 'steps', label: '步骤' },
  { key: 'parts', label: '实物与装箱' },
  { key: 'support', label: '风险与服务' },
] as const

const creatableKinds: Array<{ value: ProfileItemKind; label: string }> = [
  { value: 'task', label: '用户任务' },
  { value: 'step', label: '操作步骤' },
  { value: 'media', label: '买家对照图' },
  { value: 'part', label: '实物部件' },
  { value: 'pack_line', label: '装箱行' },
  { value: 'fault', label: '故障现象' },
  { value: 'safety', label: '安全限制' },
  { value: 'service', label: '人工/服务政策' },
]

function newKey(prefix: string): string {
  const rand = typeof crypto !== 'undefined' && crypto.randomUUID
    ? crypto.randomUUID().replace(/-/g, '')
    : `${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`
  return `${prefix}_${rand}`
}

function kindLabel(k: string): string {
  const map: Record<string, string> = {
    identity: '身份', variant: '款式', scope: '适用范围', part: '实物', pack_line: '装箱行',
    spare: '发货包', claim_rule: '补件规则', feature: '功能', spec: '参数', task: '任务',
    step: '步骤', block: '图文块', fault: '故障', safety: '安全', service: '服务',
    manual: '手册', media: '媒体', presentation: '展示', translation: '译文',
  }
  return map[k] || k
}

function approvalLabel(s: string): string {
  return ({ approved: '已核准', pending: '待核准', conflict: '有冲突', rejected: '已否决', withdrawn: '已撤回' } as Record<string, string>)[s] || s
}

function dutyLabel(d: string): string {
  return ({ tech: '技术负责人', warehouse: '仓储负责人', after_sales: '售后负责人', ops: '运营负责人', owner_auth: '商家授权人' } as Record<string, string>)[d] || d
}

function actionLabel(a: string): string {
  return ({ pending: '待答复', approve: '已核准', reject: '已否决', conflict: '有冲突', withdraw: '已撤回' } as Record<string, string>)[a] || a
}

function sourceRoleLabel(r: string): string {
  return ({ manufacturer_doc: '厂家原件', manufacturer_reply: '厂家答复', physical_photo: '实物照片', cs_note: '客服笔记', customer_quote: '买家原话' } as Record<string, string>)[r] || r
}

function itemTitle(it: ProfileItemWorkDTO): string {
  const p = it.revision?.payload || {}
  return p.title || p.name || (it.item_kind === 'pack_line' ? `${p.location || '装箱'} ${p.quantity ?? '待核'}${p.unit || ''}` : it.stable_key)
}

function refTitle(id: string): string {
  const found = work.value?.items.find((x) => x.item_id === id)
  return found ? itemTitle(found) : id
}

const filteredItems = computed(() => {
  const list = work.value?.items || []
  if (activeTab.value === 'all') return list
  if (activeTab.value === 'tasks') return list.filter((x) => x.item_kind === 'task')
  if (activeTab.value === 'steps') return list.filter((x) => x.item_kind === 'step')
  if (activeTab.value === 'parts') return list.filter((x) => ['part', 'pack_line', 'spare', 'claim_rule'].includes(x.item_kind))
  return list.filter((x) => ['fault', 'safety', 'service'].includes(x.item_kind))
})

const stepOptions = computed(() => (work.value?.items || []).filter((x) => x.item_kind === 'step'))
const exitOptions = computed(() => (work.value?.items || []).filter((x) => ['service', 'fault', 'safety'].includes(x.item_kind)))

const mediaSourceOptions = computed(() => productBindings.value.filter(source => source.display))
const mediaItems = computed(() => (work.value?.items || []).filter(item => item.item_kind === 'media'))

interface EditorState {
  item_id: string | null
  item_kind: ProfileItemKind
  head_rev: number
  title: string
  goal: string
  scene: string
  maintenanceMode: string
  compatiblePart: string
  compatibilityCue: string
  basePayload: Record<string, any>
  copyKey: string
  imageId: string
  instruction: string
  success_check: string
  quantity: string
  unit: string
  delivery_form: string
  location: string
  text: string
  reason: string
  refs: RevisionRefDTO[]
}

const editor = ref<EditorState | null>(null)
const currentItem = computed(() =>
  editor.value?.item_id ? work.value?.items.find((x) => x.item_id === editor.value?.item_id) || null : null,
)

const evDraft = ref<{ source_role: EvidenceSourceRole; originator: string; bindingKey: string; pdfPage: number | undefined; statement: string }>({
  source_role: 'manufacturer_reply',
  originator: '',
  bindingKey: '',
  pdfPage: undefined,
  statement: '',
})

const decDraft = ref<{ duty: ReviewDuty; action: ReviewAction; business_person: string; evidence_set: string[]; reason: string }>({
  duty: 'tech',
  action: 'approve',
  business_person: '',
  evidence_set: [],
  reason: '',
})

function taskRefsBySlot(slot: string) {
  return (editor.value?.refs || []).filter((r) => r.slot === slot).sort((a, b) => a.position - b.position)
}

function addRef(slot: string, targetId: string, role: 'dependency' | 'navigation') {
  if (!editor.value || !targetId) return
  const target = work.value?.items.find((x) => x.item_id === targetId)
  if (!target) return
  if (editor.value.refs.some((r) => r.slot === slot && r.target_id === targetId)) return
  const pos = taskRefsBySlot(slot).length
  editor.value.refs.push({
    slot,
    target_id: targetId,
    target_rev: target.head_rev,
    role,
    position: pos,
  })
  if (slot === 'steps') addRefStepId.value = ''
  if (slot === 'failure_exit') addRefExitId.value = ''
}

function removeRef(slot: string, targetId: string) {
  if (!editor.value) return
  editor.value.refs = editor.value.refs.filter((r) => !(r.slot === slot && r.target_id === targetId))
  let p = 0
  for (const r of editor.value.refs) {
    if (r.slot === slot) r.position = p++
  }
}

function moveStepRef(idx: number, delta: number) {
  if (!editor.value) return
  const steps = taskRefsBySlot('steps')
  const swap = idx + delta
  if (swap < 0 || swap >= steps.length) return
  const tmp = steps[idx].position
  steps[idx].position = steps[swap].position
  steps[swap].position = tmp
}

function startCreate(kind: ProfileItemKind) {
  saveError.value = ''
  decError.value = ''
  editor.value = {
    item_id: null,
    item_kind: kind,
    head_rev: 0,
    title: '',
    goal: '',
    scene: props.initialScene || 'operation',
    maintenanceMode: '', compatiblePart: '', compatibilityCue: '', basePayload: {}, copyKey: '', imageId: '',
    instruction: '',
    success_check: '',
    quantity: '',
    unit: '',
    delivery_form: '',
    location: '',
    text: '',
    reason: '',
    refs: [],
  }
  subView.value = 'edit'
  initialEditor.value = JSON.stringify(editor.value)
  editing.value = true
}

function openItem(it: ProfileItemWorkDTO) {
  saveError.value = ''
  decError.value = ''
  const p = it.revision?.payload || {}
  editor.value = {
    item_id: it.item_id,
    item_kind: it.item_kind,
    head_rev: it.head_rev,
    title: p.title || p.name || '',
    goal: p.goal || '',
    scene: ({ unboxing_install: 'install', fault_diagnosis: 'fault', daily_operation: 'operation' } as Record<string, string>)[p.scene] || p.scene || 'operation',
    maintenanceMode: p.maintenance_mode || '', compatiblePart: p.compatible_part || '', compatibilityCue: p.compatibility_cue || '', basePayload: p,
    imageId: p.media_ids?.[0] || '',
    copyKey: it.revision.copy_binding_id ? `${it.revision.copy_binding_id}@${it.revision.copy_grant_rev}` : '', 
    instruction: p.instruction || '',
    success_check: p.success_check || p.expected_result || '',
    quantity: p.quantity !== undefined && p.quantity !== null ? String(p.quantity) : '',
    unit: p.unit || '',
    delivery_form: p.delivery_form || '',
    location: p.location || '',
    text: p.text || p.message || '',
    reason: '',
    refs: it.refs.map((r) => ({ ...r })),
  }
  decDraft.value.duty = it.approval.required_duties[0] || 'tech'
  decDraft.value.evidence_set = it.evidence.filter((e) => e.stance === 'support').map((e) => e.evidence_id)
  subView.value = 'edit'
  initialEditor.value = JSON.stringify(editor.value)
  editing.value = true
}

function canLeaveEditor() {
  return !saving.value && (!unsaved.value || window.confirm('当前修改尚未暂存，确定放弃这次输入吗？'))
}

function closeArchive() {
  if (canLeaveEditor()) emit('close')
}

function backToList() {
  if (!canLeaveEditor()) return
  resetEditor()
}

function resetEditor() {
  editing.value = false
  editor.value = null
  previewData.value = null
  impactData.value = null
  saveError.value = ''
  decError.value = ''
}

function buildPayload(ed: EditorState): Record<string, any> {
  if (ed.item_kind === 'task') {
    const content = { ...ed.basePayload, title: ed.title.trim(), goal: ed.goal.trim(), scene: ed.scene, media_ids: ed.imageId ? [ed.imageId] : [] }
    if (ed.maintenanceMode) {
      return {
        ...content, maintenance_mode: ed.maintenanceMode, compatible_part: ed.compatiblePart.trim(),
        compatibility_cue: ed.compatibilityCue.trim(),
      }
    }
    const { maintenance_mode, compatible_part, compatibility_cue, ...ordinary } = content as Record<string, any>
    return ordinary
  }
  if (ed.item_kind === 'step') {
    return { ...ed.basePayload, title: ed.title.trim(), instruction: ed.instruction.trim(), media_ids: ed.imageId ? [ed.imageId] : [], expected_result: ed.success_check.trim(), success_check: ed.success_check.trim() }
  }
  if (ed.item_kind === 'media') return { title: ed.title.trim(), media_type: 'image', caption: ed.text.trim() }
  if (ed.item_kind === 'pack_line') {
    return {
      title: ed.title.trim(),
      quantity: ed.quantity.trim() === '' ? null : ed.quantity.trim(),
      unit: ed.unit.trim(),
      delivery_form: ed.delivery_form.trim(),
      location: ed.location.trim(),
    }
  }
  return { ...ed.basePayload, title: ed.title.trim(), text: ed.text.trim(), ...(ed.item_kind === 'service' ? { message: ed.text.trim() } : {}) }
}

async function saveEditor(andReturn = false) {
  if (!editor.value || saving.value) return
  if (!editor.value.title.trim()) {
    saveError.value = '请先填写名称或标题，再暂存这份草稿。'
    return
  }
  if (andReturn && editor.value.item_id && !unsaved.value) return resetEditor()
  saving.value = true
  saveError.value = ''
  try {
    const ed = editor.value
    const image = mediaItems.value.find(item => item.item_id === ed.imageId)
    const source = mediaSourceOptions.value.find(option => option.key === ed.copyKey)
    if (ed.item_kind === 'media' && !source) {
      saveError.value = '先在收件箱为该机型授权图片展示，再选用图片。'
      return
    }
    const refs = ed.item_kind === 'task' || ed.item_kind === 'step'
      ? [...ed.refs.filter(ref => ref.slot !== 'media'), ...(image ? [{
        slot: 'media', target_id: image.item_id, target_rev: image.head_rev, role: 'dependency', position: 0,
      }] : [])]
      : ed.refs
    const res = await apiApplyProductChanges(props.productId, {
      request_key: newKey('chg'),
      reason: ed.reason.trim() || undefined,
      operations: [{
        item_id: ed.item_id || undefined,
        item_kind: ed.item_kind,
        expected_rev: ed.item_id ? ed.head_rev : 0,
        payload: buildPayload(ed),
        ...(source ? {
          copy_binding_id: source.binding_id, copy_grant_rev: source.grant_rev,
        } : {}),
        refs: refs.map((r) => ({
          slot: r.slot,
          target_id: r.target_id,
          target_rev: r.target_rev,
          role: r.role,
          position: r.position,
        })),
      }],
    })
    message.success(res.applied.length ? '已保存私有修订（不影响线上版）' : '内容无变化，未产生新修订')
    initialEditor.value = JSON.stringify(ed)
    if (andReturn) resetEditor()
    await loadWork()
    if (andReturn || loadError.value) return
    const targetId = res.applied[0]?.item_id || ed.item_id
    const updated = work.value?.items.find((x) => x.item_id === targetId)
    if (updated) openItem(updated)
  } catch (err) {
    if (err instanceof ApiError && err.status === 409) {
      await loadWork()
      const latest = currentItem.value
      const title = latest?.revision.payload?.title || latest?.revision.payload?.name || ''
      saveError.value = latest && latest.head_rev !== editor.value?.head_rev
        ? `此处编辑的是 r${editor.value?.head_rev}，最新为 r${latest.head_rev}「${title}」。已保留你的输入，请先复制需要的内容再刷新。`
        : err.message + '。已保留你的输入。'
    } else saveError.value = err instanceof ApiError ? err.message : '保存失败，当前输入已保留'
  } finally {
    saving.value = false
  }
}

async function reloadCurrentItem() {
  if (!canLeaveEditor()) return
  await loadWork()
  if (loadError.value) return
  const id = editor.value?.item_id
  const updated = id ? work.value?.items.find((x) => x.item_id === id) : null
  if (updated) openItem(updated)
}

async function appendEvidence() {
  if (unsaved.value) return message.warning('请回到编辑页保存修改，再添加依据。')
  if (!editor.value?.item_id || !currentItem.value) return
  saving.value = true
  saveError.value = ''
  try {
    const picked = productBindings.value.find((b) => b.key === evDraft.value.bindingKey)
    const evObj: Record<string, any> = {
      field_code: 'ROOT',
      member_key: 'root',
      source_role: evDraft.value.source_role,
      originator: evDraft.value.originator.trim() || (picked ? '厂家原件' : ''),
      statement: evDraft.value.statement.trim() || undefined,
      excerpt: picked ? evDraft.value.statement.trim() || undefined : undefined,
      stance: 'support',
    }
    if (picked) {
      evObj.binding_id = picked.binding_id
      evObj.grant_rev = picked.grant_rev
      if (evDraft.value.pdfPage && evDraft.value.pdfPage >= 1) {
        evObj.locator = { type: 'pdf', page: Math.floor(evDraft.value.pdfPage) }
      }
    }
    const ed = editor.value
    await apiApplyProductChanges(props.productId, {
      request_key: newKey('evchg'),
      operations: [{
        item_id: ed.item_id,
        item_kind: ed.item_kind,
        expected_rev: ed.head_rev,
        payload: currentItem.value.revision.payload,
        copy_binding_id: currentItem.value.revision.copy_binding_id || undefined,
        copy_grant_rev: currentItem.value.revision.copy_grant_rev || undefined,
        refs: currentItem.value.refs,
        evidence: [evObj],
      }],
    })
    evDraft.value.statement = ''
    message.success('已添加依据并生成新修订')
    await loadWork()
    const updated = work.value?.items.find((x) => x.item_id === ed.item_id)
    if (updated) {
      openItem(updated)
      subView.value = 'evidence'
    }
  } catch (err) {
    message.error(err instanceof ApiError ? err.message : '添加依据失败')
  } finally {
    saving.value = false
  }
}

async function submitDecision() {
  if (unsaved.value) return message.warning('请回到编辑页保存修改，再核准对应修订。')
  if (!editor.value?.item_id || !currentItem.value) return
  saving.value = true
  decError.value = ''
  try {
    const existing = currentItem.value.approval.duties.find((d) => d.duty === decDraft.value.duty)
    await apiRecordProductDecisions(props.productId, {
      request_key: newKey('dec'),
      decisions: [{
        item_id: editor.value.item_id,
        rev: editor.value.head_rev,
        duty: decDraft.value.duty,
        action: decDraft.value.action,
        business_person: decDraft.value.business_person.trim(),
        evidence_set: decDraft.value.evidence_set,
        expected_prev_decision_id: existing?.decision_id || null,
        reason: decDraft.value.reason.trim() || undefined,
      }],
    })
    message.success('已登记核准决定')
    await loadWork()
    const updated = work.value?.items.find((x) => x.item_id === editor.value?.item_id)
    if (updated) {
      openItem(updated)
      subView.value = 'approve'
    }
  } catch (err) {
    decError.value = err instanceof ApiError ? err.message : '登记决定失败'
  } finally {
    saving.value = false
  }
}

async function openTaskPreview() {
  if (!editor.value?.item_id) return
  subView.value = 'preview'
  previewLoading.value = true
  try {
    previewData.value = await apiPreviewPrivateTask(props.productId, editor.value.item_id)
  } catch (err) {
    message.error(err instanceof ApiError ? err.message : '读取私有预览失败')
  } finally {
    previewLoading.value = false
  }
}

async function openImpact() {
  if (!editor.value?.item_id) return
  subView.value = 'impact'
  impactLoading.value = true
  try {
    impactData.value = await apiGetProductImpact(props.productId, {
      item_id: editor.value.item_id,
      rev: editor.value.head_rev,
    })
  } catch (err) {
    message.error(err instanceof ApiError ? err.message : '反查影响失败')
  } finally {
    impactLoading.value = false
  }
}

async function loadWork() {
  loading.value = true
  loadError.value = ''
  try {
    const data = await apiGetProductWork(props.productId)
    const firstLoad = !work.value
    work.value = { ...data, items: data.items.filter(it => !it.revision?.payload?.lookup_kind) }
    if (firstLoad && work.value.items.length && !filteredItems.value.length) activeTab.value = 'all'
  } catch (err) {
    loadError.value = err instanceof ApiError ? err.message : '读取知识档案失败，请重试'
  } finally {
    loading.value = false
  }
}

async function loadProductBindings() {
  try {
    const res = await apiListSources({ product_id: props.productId })
    const out: Array<{ key: string; binding_id: string; grant_rev: number; label: string; display?: boolean }> = []
    for (const sv of res.items) {
      for (const b of sv.bindings) {
        if (b.product_id === props.productId && b.decision !== 'revoke') {
          out.push({
            key: `${b.binding_id}@${b.grant_rev}`,
            binding_id: b.binding_id,
            grant_rev: b.grant_rev,
            label: `${sv.original_name} (v${sv.version_no} · r${b.grant_rev})`,
            display: sv.ingest_state === 'ready' && sv.mime.startsWith('image/')
              && b.rights.includes('display_copy') && b.rights.includes('public_display'),
          })
        }
      }
    }
    productBindings.value = out
  } catch {
    productBindings.value = []
  }
}

onMounted(() => {
  void loadWork()
  void loadProductBindings()
})
</script>

<style scoped>
.archive-backdrop { position: fixed; inset: 0; z-index: 60; background: rgba(17, 24, 39, 0.42); display: flex; justify-content: flex-end; }
.archive-panel { width: min(760px, 100vw); height: 100%; background: #F5F6F8; display: flex; flex-direction: column; border-left: 1px solid #EAECF0; }
.archive-head { padding: 14px 20px; background: #fff; border-bottom: 1px solid #EAECF0; display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; }
.head-title-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.archive-head h2 { margin: 0; font-size: 17px; font-weight: 650; color: #111827; }
.head-sub { margin: 4px 0 0; font-size: 12px; color: #667085; }
.back-btn { display: inline-flex; align-items: center; gap: 4px; font-size: 13px; color: #2563EB; font-weight: 500; cursor: pointer; }
.icon-btn { width: 34px; height: 34px; border-radius: 8px; border: 1px solid #EAECF0; background: #fff; display: grid; place-items: center; color: #475467; cursor: pointer; flex-shrink: 0; }
.archive-body { flex: 1; min-height: 0; overflow-y: auto; padding: 16px 20px 28px; display: flex; flex-direction: column; gap: 12px; }
.toolbar, .toolbar-right, .editor-top, .form-foot, .refs-head, .ref-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; flex-wrap: wrap; }
.filter-tabs { display: inline-flex; background: #fff; border: 1px solid #EAECF0; border-radius: 8px; padding: 2px; flex-wrap: wrap; }
.filter-tabs button { padding: 5px 10px; border-radius: 6px; font-size: 12px; color: #475467; cursor: pointer; }
.filter-tabs button[aria-selected='true'] { background: #111827; color: #fff; font-weight: 600; }
.mode-tabs { display: flex; gap: 14px; border-bottom: 1px solid #EAECF0; flex-wrap: wrap; }
.mode-tabs button { padding: 6px 2px 8px; font-size: 13px; color: #667085; border-bottom: 2px solid transparent; cursor: pointer; }
.mode-tabs button[aria-pressed='true'] { color: #111827; border-color: #111827; font-weight: 600; }
.card { background: #fff; border: 1px solid #EAECF0; border-radius: 12px; }
.form-card { padding: 16px; display: grid; gap: 12px; }
.item-list { display: grid; gap: 8px; }
.item-row { padding: 12px 14px; display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.row-top { display: flex; align-items: center; gap: 6px; min-width: 0; font-size: 14px; }
.row-meta { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; margin-top: 5px; font-size: 12px; color: #667085; }
.rev-pill, .rev-badge, .kind-badge, .status-pill { font-size: 11px; padding: 2px 7px; border-radius: 999px; font-weight: 600; white-space: nowrap; }
.rev-pill, .rev-badge { background: #F2F4F7; color: #344054; }
.kind-badge { background: #EFF6FF; color: #1D4ED8; }
.status-pill.approved, .status-pill.approve { background: #ECFDF5; color: #047857; }
.status-pill.pending { background: #FFFBEB; color: #B45309; }
.status-pill.conflict, .status-pill.rejected, .status-pill.reject, .status-pill.withdrawn, .status-pill.withdraw { background: #FEF2F2; color: #B42318; }
.btn { display: inline-flex; align-items: center; gap: 5px; height: 32px; padding: 0 11px; border-radius: 8px; border: 1px solid #E0E4EB; background: #fff; color: #111827; font-size: 12px; font-weight: 500; cursor: pointer; white-space: nowrap; }
.btn.mini { height: 28px; padding: 0 9px; }
.btn.primary { background: #111827; border-color: #111827; color: #fff; }
.btn:disabled { opacity: .5; cursor: default; }
.mini-select { height: 32px; border: 1px solid #D8DDE6; border-radius: 8px; padding: 0 8px; font-size: 12px; background: #fff; color: #111827; max-width: 180px; }
.field { display: grid; gap: 4px; font-size: 12px; font-weight: 500; color: #344054; }
.field input:not([type='checkbox']), .field textarea, .field select { width: 100%; min-width: 0; border: 1px solid #D8DDE6; border-radius: 8px; padding: 8px 10px; font-size: 13px; background: #fff; color: #111827; }
.form-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
.refs-section { border-top: 1px solid #EAECF0; padding-top: 12px; display: grid; gap: 6px; }
.ref-row { padding: 7px 10px; border-radius: 8px; background: #F9FAFB; font-size: 12px; }
.mini-empty { font-size: 12px; color: #667085; margin: 2px 0; }
.empty-card { background: #fff; border: 1px dashed #CBD5E1; border-radius: 12px; padding: 28px 16px; text-align: center; display: grid; gap: 4px; color: #344054; font-size: 13px; }
.empty-card small { color: #667085; font-size: 12px; }
.alert-err { display: flex; justify-content: space-between; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 8px; background: #FEF2F2; border: 1px solid #FECACA; color: #B42318; font-size: 12px; }
.text-btn { color: #2563EB; font-size: 12px; font-weight: 500; cursor: pointer; }
.text-muted { color: #667085; }
.text-err { color: #B42318; font-size: 12px; }
.muted { text-align: center; color: #667085; font-size: 13px; padding: 20px 0; margin: 0; }
.divider { height: 1px; background: #EAECF0; margin: 4px 0; }
.ev-list { display: grid; gap: 8px; }
.ev-item { padding: 10px; border-radius: 8px; background: #F9FAFB; border: 1px solid #EAECF0; }
.ev-text { margin: 4px 0; font-size: 13px; color: #111827; }
.duty-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 8px; }
.duty-card { padding: 10px; border: 1px solid #EAECF0; border-radius: 8px; display: flex; flex-direction: column; gap: 4px; background: #FBFCFE; }
.check-col { display: grid; gap: 6px; }
.check-item { display: inline-flex; align-items: flex-start; gap: 6px; font-weight: 400; font-size: 12px; color: #344054; cursor: pointer; }
.check-item input[type='checkbox'] { width: 15px; height: 15px; margin-top: 2px; flex-shrink: 0; accent-color: #111827; }
.preview-banner { background: #FFFBEB; border: 1px solid #FDE68A; color: #B45309; font-size: 12px; padding: 7px 10px; border-radius: 8px; }
.pv-title { margin: 0; font-size: 18px; font-weight: 700; color: #111827; }
.pv-sub { margin: 0; font-size: 13px; color: #475467; }
.gap-box { background: #FEF2F2; border: 1px solid #FECACA; border-radius: 8px; padding: 10px 12px; font-size: 12px; color: #B42318; }
.gap-box ul { margin: 4px 0 0 18px; padding: 0; }
.pv-steps { display: grid; gap: 8px; }
.pv-step { border: 1px solid #EAECF0; border-radius: 10px; padding: 10px 12px; background: #FBFCFE; display: grid; gap: 4px; }
.pv-step .status-pill { justify-self: start; }
.pv-step p { margin: 0; font-size: 13px; color: #344054; }
.pv-exit { font-size: 12px; color: #344054; background: #F2F4F7; padding: 8px 10px; border-radius: 8px; }
.impact-block { display: grid; gap: 6px; font-size: 13px; }
@media (max-width: 640px) {
  .form-grid { grid-template-columns: 1fr; }
  .archive-body, .archive-head { padding: 12px 14px; }
}
</style>
