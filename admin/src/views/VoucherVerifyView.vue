<template>
  <Teleport v-if="mounted" to="#service-nav">
    <button :aria-pressed="!showClaims && !showFollow" @click="switchTab(false)">{{ loc.bi('当前接待', 'Live Support') }}</button>
    <button :aria-pressed="showClaims" @click="switchTab(true)">{{ loc.bi('查口令', 'Claim Lookup') }}</button>
    <button :aria-pressed="showFollow" @click="switchTab(false,true)">{{ loc.bi('待跟进', 'Follow-Ups') }}{{ followCount ? ' · ' + followCount : '' }}</button>
  </Teleport>
  <div v-show="!showClaims && !showFollow" class="flex-1 min-h-0 overflow-y-auto bg-[#F5F6F8]">
    <SupportDesk ref="desk" :active="!showClaims && !showFollow" @pending="switchTab(false,true)" />
  </div>
  <div v-show="showFollow" class="flex-1 min-h-0 overflow-y-auto bg-[#F5F6F8]">
    <SupportFollow :active="showFollow" :ticket="desk?.ticket || loc.bi('当前接待', 'Live Support')" @back="switchTab(false)"
      @count="followCount=$event" @closed="desk?.markClosed($event)" />
  </div>
  <div v-if="showClaims" class="flex-1 min-h-0 overflow-y-auto bg-[#F5F6F8]">
    <section class="voucher flow" :inert="!!previewPhotoUrl">
      <header class="row apart">
        <h1>{{ loc.bi('查口令', 'Claim Lookup') }}</h1>
        <button class="muted" :aria-expanded="queueOpen" @click="toggleQueue">
          {{ queueOpen ? loc.bi('收起工单队列', 'Hide Queue') : loc.bi('本店工单队列', 'Store Claim Queue') }} {{ queueOpen ? '−' : '+' }}
        </button>
      </header>
      <section v-if="queueOpen" class="sheet flow">
        <div class="row">
          <button v-for="opt in filters" :key="opt.value" :aria-pressed="status === opt.value" @click="status = opt.value">
            {{ opt.label }} {{ summary?.[opt.count] ?? '' }}
          </button>
          <button class="link" :disabled="loadingList" @click="loadList()">{{ loc.bi('刷新', 'Refresh') }}</button>
          <button v-if="auth.isOwner" class="link" @click="download">{{ loc.bi('导出 CSV', 'Export CSV') }}</button>
        </div>
        <div class="query">
          <select v-model="model" :aria-label="loc.bi('按机型筛选', 'Filter by model')">
            <option value="">{{ loc.bi('全部机型', 'All Models') }}</option>
            <option v-for="m in models" :key="m.id" :value="m.id">{{ m.code }} · {{ m.name }}</option>
          </select>
          <input v-model="keyword" maxlength="40" :aria-label="loc.bi('筛选工单', 'Filter claims')" :placeholder="loc.bi('搜配件、单号或备注', 'Search part, order, or note')" />
        </div>
        <small v-if="listError" role="alert">{{ listError }}</small>
        <small v-else-if="!loadingList && !items.length">{{ loc.bi('当前筛选下暂无工单。', 'No claims match this filter.') }}</small>
        <div ref="listEl" class="queue">
          <button v-for="item in items" :key="item.id" class="record" :aria-pressed="item.code === activeClaim?.code"
            :data-claim-code="item.code" @click="chooseCode(item.code)">
            <b>{{ item.code }}</b>
            <span class="fill">{{ item.model_code }} · {{ item.part_name }}
              <small v-if="item.remark">{{ item.remark }}</small>
              <small v-if="item.dup_claim_count">{{ loc.bi(`同设备近期另有 ${item.dup_claim_count} 笔申请`, `${item.dup_claim_count} other recent claim(s) from same device`) }}</small>
            </span>
            <small>{{ statusText(item) }}</small>
          </button>
        </div>
        <button v-if="hasMore" class="link" :disabled="loadingList" @click="loadList(true)">{{ loc.bi('加载更多', 'Load more') }}</button>
      </section>
      <article class="sheet flow">
        <form class="query" @submit.prevent="submitQuery">
          <input ref="search" :value="input" autocomplete="off" autocapitalize="characters" enterkeyhint="search"
            :aria-label="loc.bi('本次核销口令', 'Claim code')" maxlength="200" :placeholder="loc.bi('输四位口令或粘贴买家原话', 'Enter 4-digit code or paste buyer message')"
            @input="onInput" @paste.prevent="paste" @keydown.enter="guardComposition" />
          <button class="cmd main" type="submit" :disabled="looking">{{ looking ? loc.bi('查询中', 'Searching') : loc.bi('查询', 'Search') }}</button>
        </form>
        <div v-if="candidates.length" class="flow" aria-live="polite">
          <h2>{{ candidates.length === 1 ? loc.bi('找到一个口令，请先确认', 'Found 1 code — confirm first') : loc.bi('这段话里有多个口令', 'Multiple codes found') }}</h2>
          <small>{{ loc.bi('请根据当前会话选一个，只查这一笔。', 'Choose one matching the current chat.') }}</small>
          <div class="row">
            <button v-for="code in candidates" :key="code" class="cmd" @click="chooseCode(code)">{{ code }}</button>
          </div>
        </div>
        <div v-else-if="lookupError" class="query-error" role="alert">{{ lookupError }}</div>
        <div v-else-if="activeClaim" class="flow" aria-live="polite">
          <div class="row apart">
            <button class="ticket" :title="loc.bi('复制本单口令', 'Copy claim code')" @click="copy(activeClaim.code)">{{ activeClaim.code }}</button>
            <small class="state">{{ statusText(activeClaim) }}</small>
          </div>
          <div class="record">
            <div class="fill">
              <b>{{ activeClaim.model_code }} · {{ activeClaim.part_name }}</b>
              <small>{{ loc.bi('受理于 ', 'Submitted ') }}{{ date(activeClaim.created_at) }}{{ activeClaim.consent_at ? loc.bi(' / 已同意提交', ' / Consented') : '' }}{{ activeClaim.verified_at ? ' / ' + (activeClaim.verified_by || loc.bi('本店', 'Store')) + loc.bi(' 已核销', ' verified') : '' }}</small>
            </div>
            <button class="link" :aria-expanded="expanded" @click="expanded = !expanded">{{ expanded ? loc.bi('收起详情', 'Hide details') : loc.bi('实拍与备注', 'Photo & note') }}</button>
          </div>
          <small v-if="activeClaim.dup_claim_count" class="warning">
            {{ loc.bi(`同一设备近 30 天另有 ${activeClaim.dup_claim_count} 笔申请，请在原渠道核对是否重复。`, `${activeClaim.dup_claim_count} other claim(s) from this device in 30 days. Check for duplicates.`) }}
          </small>
          <div v-if="expanded" class="flow">
            <div class="row">
              <button ref="photoButton" class="photo" :aria-label="loc.bi('放大买家实拍图', 'Zoom buyer photo')" @click="openLightbox">
                <img v-if="claimPhoto" :src="claimPhoto" :alt="loc.bi('买家实拍凭证', 'Buyer photo')" />
                <span v-else>{{ photoFailed ? loc.bi('重新加载实拍图', 'Reload photo') : loc.bi('读取中…', 'Loading…') }}</span>
              </button>
              <div class="fill">
                <b>{{ activeClaim.product_name }}</b>
                <small>{{ loc.bi('工单 ', 'Ticket ') }}{{ activeClaim.id }}</small>
                <small v-if="activeClaim.publication_id">{{ loc.bi('受理时的发布记录 ', 'Edition at filing ') }}{{ activeClaim.publication_id }}</small>
                <small v-if="activeClaim.policy_ref">{{ loc.bi('受理政策 ', 'Policy ') }}{{ activeClaim.policy_ref }} · {{ loc.bi('发货包 ', 'Bundle ') }}{{ activeClaim.bundle_ref || loc.bi('待核', 'TBD') }}</small>
                <small v-if="activeClaim.handoff_summary">{{ loc.bi('买家说明 ', 'Buyer note: ') }}{{ activeClaim.handoff_summary }}</small>
                <small v-if="activeClaim.fault_trace">{{ loc.bi('来源 ', 'Source: ') }}{{ activeClaim.fault_trace }}</small>
                <small v-if="activeClaim.ai_audit_note">{{ loc.bi('AI 初审仅供参考 ', 'AI check (reference only): ') }}{{ activeClaim.ai_audit_note }}</small>
                <small v-if="activeClaim.verified_at">{{ loc.bi('核销于 ', 'Verified ') }}{{ date(activeClaim.verified_at) }}</small>
                <small v-if="auth.isOwner">{{ loc.bi('本单实际成本 ', 'Cost ') }}{{ money(activeClaim.spare_part_cost) }} · {{ loc.bi('净额 ', 'Net ') }}{{ money(activeClaim.net_saved_amount) }}</small>
              </div>
            </div>
            <form class="query" @submit.prevent="saveRemark">
              <input v-model="remark" :placeholder="loc.bi('可选，物流单号或备注', 'Optional tracking # or note')" maxlength="200" :disabled="saving" :aria-label="loc.bi('物流单号或备注', 'Tracking # or note')" @keydown.enter="guardComposition" />
              <button class="cmd" type="submit" :disabled="saving">{{ loc.bi('保存备注', 'Save Note') }}</button>
              <button v-if="activeClaim.remark" class="link" type="button" @click="copy(activeClaim.remark)">{{ loc.bi('复制', 'Copy') }}</button>
            </form>
          </div>
          <template v-if="activeClaim.status === 'PENDING'">
            <div class="copy">{{ loc.bi('请先在原渠道核实物品和处理记录，不能根据口令直接承诺补寄。', 'Verify the item and order record first. Do not promise free replacement from a code alone.') }}</div>
            <div v-if="confirm === 'verify'" class="row note">
              <span class="fill">{{ loc.bi('确认本店已有实际处理记录？核销不表示已寄出或已拦退。', 'Confirm a real handling record exists? Verifying does not mean dispatched or saved.') }}</span>
              <button class="cmd main" :disabled="saving" @keydown.enter.prevent @click="verify">
                {{ saving ? loc.bi('核销中', 'Verifying') : loc.bi('确认核销 ', 'Confirm ') + activeClaim.code }}
              </button>
              <button class="link" :disabled="saving" @click="confirm = null">{{ loc.bi('取消', 'Cancel') }}</button>
            </div>
            <div v-else class="row">
              <button class="cmd main" :disabled="saving" @click="confirm = 'verify'">{{ loc.bi('核对实际处理', 'Verify Handling') }}</button>
              <button class="link" @click="reset('')">{{ loc.bi('暂不处理', 'Skip') }}</button>
            </div>
          </template>
          <template v-else>
            <div class="copy">{{ loc.bi('已登记处理记录。', 'Handling recorded. ') }}{{ activeClaim.dispatched ? loc.bi('已有寄出凭据。', 'Dispatch ref recorded. ') : loc.bi('尚未核实寄出。', 'Dispatch not verified. ') }}{{ loc.bi('请在原渠道核对实际结果。', 'Confirm final outcome in the original channel.') }}</div>
            <ClaimResultForm v-if="canCorrect && !confirm" :key="activeClaim.id + ':' + activeClaim.result_revision"
              :claim="activeClaim" :owner="auth.isOwner" :currency="auth.merchant?.currency || ''"
              :busy="saving" @save="updateCurrent('outcome', $event)" />
            <div ref="replyEl" class="copy">{{ reply }}</div>
            <div class="row">
              <button class="cmd main" @click="copy(reply, true)">{{ loc.bi('复制本单回复', 'Copy Reply') }}</button>
              <button v-if="canCorrect" class="link" @click="confirm = activeClaim.outcome === 'UNVERIFIED' ? 'return' : 'correct'">
                {{ activeClaim.outcome === 'UNVERIFIED' ? loc.bi('登记后续结果', 'Record Outcome') : loc.bi('登记有误，申请更正', 'Correct Record') }}
              </button>
              <small v-else>{{ loc.bi('已超出纠错范围，请联系负责人核对。', 'Past correction window. Contact owner.') }}</small>
              <button class="link" @click="english = !english">{{ english ? '中文' : 'EN' }}</button>
            </div>
            <div v-if="confirm === 'return' || confirm === 'correct'" class="row note">
              <span class="fill" v-if="confirm === 'return'">
                {{ loc.bi(`确认已核实 ${activeClaim.code} ${activeClaim.part_name} 的最终退货凭据？将登记“仍退货”，该笔不计拦退收入。`, `Confirm final return record for ${activeClaim.code} (${activeClaim.part_name})? It will be marked returned with zero saved value.`) }}
              </span>
              <span class="fill" v-else>{{ loc.bi(`确认 ${activeClaim.code} ${activeClaim.part_name} 的结果凭据与本单不符？将退回结果待核，保留核销记录。`, `Confirm outcome for ${activeClaim.code} (${activeClaim.part_name}) needs correction? Reverts to pending verification.`) }}</span>
              <button class="cmd main" :disabled="saving" @click="changeOutcome">
                {{ confirm === 'return' ? loc.bi('确认 ' + activeClaim.code + ' 仍退货', 'Mark Returned') : loc.bi('确认更正', 'Confirm Correction') }}
              </button>
              <button class="link" :disabled="saving" @click="confirm = null">{{ loc.bi('取消', 'Cancel') }}</button>
            </div>
          </template>
        </div>
        <small v-else>{{ looking ? loc.bi('正在查询本店申请…', 'Searching claims…') : loc.bi('还未选中申请。', 'No claim selected.') }}</small>
      </article>
      <small>{{ loc.bi('修改输入即收起旧详情。只查本店，不会自动核销。', 'Editing clears previous details. Store-scoped; never auto-verifies.') }}</small>
    </section>
    <!-- 4. Professional Photo Inspection Lightbox -->
    <div
      v-if="previewPhotoUrl"
      role="dialog"
      aria-modal="true"
      :aria-label="loc.bi('核验买家实拍图', 'Inspect buyer photo')"
      @keydown.esc.prevent.stop="closeLightbox"
      class="fixed inset-0 z-50 bg-black/88 backdrop-blur-xs flex flex-col select-none"
      @click.self="closeLightbox"
    >
      <!-- Lightbox Top Control Bar -->
      <div class="shrink-0 min-h-13 pt-[max(0.5rem,env(safe-area-inset-top))] pb-2 min-[600px]:py-2 px-3 min-[600px]:px-4 border-b border-white/10 bg-black/50 flex flex-wrap items-center justify-between gap-2 text-white">
        <div class="flex items-center gap-2 min-w-0">
          <span class="text-xs font-semibold truncate">
            {{ loc.bi('核验实拍图', 'Buyer Photo') }}{{ activeClaim ? ` · ${activeClaim.code}` : '' }}
          </span>
          <span class="text-[11px] ak-num text-white/60 hidden sm:inline">
            {{ Math.round(lightboxZoom * 100) }}% · {{ ((lightboxRotation % 360) + 360) % 360 }}°
          </span>
        </div>

        <div class="flex items-center gap-1.5 flex-wrap">
          <button
            type="button"
            :title="loc.bi('逆时针旋转 90°', 'Rotate left 90°')"
            :aria-label="loc.bi('逆时针旋转 90°', 'Rotate left 90°')"
            class="h-11 min-w-[44px] min-[600px]:h-8 min-[600px]:min-w-0 px-2.5 rounded-[6px] bg-white/10 hover:bg-white/20 text-xs text-white inline-flex items-center justify-center gap-1 cursor-pointer"
            @click="rotateLightbox(-90)"
          >
            <RotateCcw class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5" />
            <span class="hidden sm:inline">{{ loc.bi('左转90°', 'Left') }}</span>
          </button>
          <button
            type="button"
            :title="loc.bi('顺时针旋转 90°', 'Rotate right 90°')"
            :aria-label="loc.bi('顺时针旋转 90°', 'Rotate right 90°')"
            class="h-11 min-w-[44px] min-[600px]:h-8 min-[600px]:min-w-0 px-2.5 rounded-[6px] bg-white/10 hover:bg-white/20 text-xs text-white inline-flex items-center justify-center gap-1 cursor-pointer"
            @click="rotateLightbox(90)"
          >
            <RotateCw class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5" />
            <span class="hidden sm:inline">{{ loc.bi('右转90°', 'Right') }}</span>
          </button>

          <div class="inline-flex items-center bg-white/10 rounded-[6px] p-0.5 h-11 min-[600px]:h-8">
            <button
              v-for="scale in [1, 1.5, 2]"
              :key="scale"
              type="button"
              class="h-10 min-w-[42px] min-[600px]:h-7 min-[600px]:min-w-0 px-2 rounded text-[11px] ak-num transition cursor-pointer inline-flex items-center justify-center"
              :class="Math.abs(lightboxZoom - scale) < 0.05 ? 'bg-white text-[#111827] font-semibold' : 'text-white/80 hover:text-white'"
              @click="setLightboxZoom(scale)"
            >
              {{ scale * 100 }}%
            </button>
          </div>

          <button
            type="button"
            class="h-11 min-w-[44px] min-[600px]:h-8 min-[600px]:min-w-0 px-2.5 rounded-[6px] bg-white/10 hover:bg-white/20 text-xs text-white inline-flex items-center justify-center cursor-pointer"
            @click="resetLightboxView"
          >
            {{ loc.bi('复位', 'Reset') }}
          </button>

          <a
            :href="previewPhotoUrl"
            target="_blank"
            rel="noopener noreferrer"
            :aria-label="loc.bi('查看原图', 'Open original')"
            class="h-11 min-w-[44px] min-[600px]:h-8 min-[600px]:min-w-0 px-2.5 rounded-[6px] bg-white/10 hover:bg-white/20 text-xs text-white inline-flex items-center justify-center gap-1 no-underline"
          >
            <ExternalLink class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5" />
            <span class="hidden sm:inline">{{ loc.bi('原图', 'Original') }}</span>
          </a>

          <button
            type="button"
            ref="closePhotoButton"
            :aria-label="loc.bi('关闭大图', 'Close photo')"
            class="h-11 w-11 min-[600px]:h-8 min-[600px]:w-8 rounded-[6px] bg-white/15 hover:bg-white/25 text-white inline-flex items-center justify-center cursor-pointer ml-0.5 min-[600px]:ml-1"
            @click="closeLightbox"
          >
            <X class="w-4 h-4" />
          </button>
        </div>
      </div>

      <!-- Lightbox Center Stage (Wheel Zoom + Drag Pan) -->
      <div
        class="flex-1 min-h-0 flex items-center justify-center overflow-hidden p-4 relative"
        @wheel.prevent="onLightboxWheel"
        @click.self="closeLightbox"
      >
        <img
          :src="previewPhotoUrl"
          alt="买家实拍凭证大图"
          draggable="false"
          class="max-w-full max-h-full object-contain rounded shadow-2xl transition-transform duration-150 touch-none"
          :class="lightboxZoom > 1 ? 'cursor-grab active:cursor-grabbing' : 'cursor-default'"
          :style="{
            transform: `translate(${lightboxPan.x}px, ${lightboxPan.y}px) scale(${lightboxZoom}) rotate(${lightboxRotation}deg)`,
          }"
          @pointerdown="startLightboxPan"
          @pointermove="moveLightboxPan"
          @pointerup="endLightboxPan"
          @pointercancel="endLightboxPan"
        />
      </div>

      <!-- Lightbox Bottom Verification Context Bar -->
      <div
        v-if="activeClaim"
        class="shrink-0 border-t border-white/10 bg-black/70 px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] min-[600px]:py-3 flex flex-col min-[600px]:flex-row min-[600px]:flex-wrap items-stretch min-[600px]:items-center justify-between gap-2.5 min-[600px]:gap-3 text-white"
      >
        <div class="min-w-0 flex-1 space-y-0.5">
          <div class="flex items-center gap-2 flex-wrap text-xs">
            <span class="ak-num font-bold text-sm tracking-wider text-white">{{ activeClaim.code }}</span>
            <span class="px-1.5 py-0.5 rounded bg-white/15 text-white/90 text-[11px]">
              {{ activeClaim.part_name }}
            </span>
            <span
              v-if="(activeClaim.dup_claim_count ?? 0) > 0"
              class="px-1.5 py-0.5 rounded bg-[#D97706]/90 text-white text-[11px] font-medium"
            >
              同设备近 30 天第 {{ (activeClaim.dup_claim_count || 0) + 1 }} 次申领
            </span>
          </div>
          <p v-if="activeClaim.ai_audit_note" class="text-[11px] text-white/75 m-0 truncate">
            AI 初审：{{ activeClaim.ai_audit_note }}
          </p>
        </div>

      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ExternalLink, RotateCcw, RotateCw, X } from 'lucide-vue-next'
import { useMessage } from 'naive-ui'
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import ClaimResultForm from '../components/ClaimResultForm.vue'
import type { OutcomeSubmission } from '../types'
import SupportDesk from '../components/SupportDesk.vue'
import SupportFollow from '../components/SupportFollow.vue'
import { useAuthStore } from '../stores/useAuthStore'
import { useLocaleStore } from '../stores/useLocaleStore'
import type { ClaimsFilterStatus, MerchantClaimDTO, MerchantClaimsSummaryResponse, MerchantModelOption } from '../types'
import {
  ApiError, apiExportClaimsCsv, apiGetClaimsSummary, apiListClaims, apiListMerchantModels,
  apiLoadClaimPhoto, apiLookupClaim, apiPatchClaimOutcome, apiUpdateClaimRemark, apiVerifyClaim,
} from '../utils/api'

const auth = useAuthStore()
const loc = useLocaleStore()
const route = useRoute()
const message = useMessage()
const mounted = ref(false)
const showClaims = ref(false)
const desk = ref<InstanceType<typeof SupportDesk>>()
const showFollow = ref(false)
const followCount = ref(0)
const search = ref<HTMLInputElement>()
const replyEl = ref<HTMLElement>()
const activeClaim = ref<MerchantClaimDTO | null>(null)
const input = ref('')
const looking = ref(false)
const lookupError = ref('')
const candidates = ref<string[]>([])
const expanded = ref(false)
const saving = ref(false)
const remark = ref('')
const english = ref(false)
const confirm = ref<'verify' | 'return' | 'correct' | null>(null)
const reply = computed(() => (english.value ? activeClaim.value?.reply_script_en : activeClaim.value?.reply_script_zh) || '')
const canCorrect = computed(() => {
  const ticket = activeClaim.value
  if (!ticket?.verified_at || (ticket.outcome === 'INTERCEPTED_RETURN' && !auth.isOwner)) return false
  return Date.now() - Date.parse(ticket.verified_at) <= 7 * 86400000
})

const date = (value: string) => new Date(value).toLocaleString('zh-CN', {hour12:false})
const money = (value?: number | null) => value == null ? '待核' : (auth.merchant?.currency || '') + ' ' + value.toFixed(2)
function statusText(c: MerchantClaimDTO) {
  if (c.status === 'PENDING') return loc.bi('待核销', 'Pending')
  if (c.needs_review) return loc.bi('已核销 · 历史待复核', 'Verified · Review')
  const outcomes = {
    INTERCEPTED_RETURN: loc.bi('有据拦截', 'Intercepted'), STILL_RETURNED: loc.bi('最终仍退货', 'Returned'),
    SELF_FIXED_NO_PART: loc.bi('自行解决未补件', 'Self-Fixed'), UNVERIFIED: loc.bi('结果待核', 'Unconfirmed'),
  }
  return '已核销 · ' + outcomes[c.outcome || 'UNVERIFIED']
}

// 仅凭口令相等不能区分 A → B → A，所有异步操作都绑定当次选择。
let current = 0
function reset(text: string) {
  ++current
  input.value = text
  activeClaim.value = null
  confirm.value = null
  remark.value = lookupError.value = ''
  candidates.value = []
  looking.value = saving.value = expanded.value = english.value = false
  closeLightbox()
}
function switchTab(toClaims: boolean, toFollow = false) {
  if (showClaims.value === toClaims && showFollow.value === toFollow) return
  reset('')
  queueOpen.value = false
  showClaims.value = toClaims
  showFollow.value = toFollow
  if (toClaims) nextTick(() => search.value?.focus())
}
function guardComposition(event: KeyboardEvent) {
  if (event.isComposing || event.keyCode === 229) event.preventDefault()
}
function onInput(e: Event) {
  reset((e.target as HTMLInputElement).value)
}
function paste(e: ClipboardEvent) {
  const text = e.clipboardData?.getData('text') || ''
  reset(text)
  submitQuery()
}
function retry(reason: string) {
  lookupError.value = reason
  search.value?.focus()
  search.value?.select()
}
function submitQuery() {
  if (looking.value || saving.value) return
  const text = input.value.trim().toUpperCase()
  reset(text)
  if (/^[A-Z0-9]{4}$/.test(text)) {
    void chooseCode(text)
    return
  }
  // 粘贴的聊天仅在当前输入事件内提取候选，任何请求都只携带选定的四位口令。
  candidates.value = [...new Set(text.match(/(?<![A-Z0-9])[A-Z0-9]{4}(?![A-Z0-9])/g) || [])]
  input.value = candidates.value.join(' ')
  if (!candidates.value.length) {
    if (/^[A-Z0-9]{1,8}$/.test(text)) input.value = text
    nextTick(() => retry('请核对四位口令，或返回原会话确认。'))
  }
}
async function chooseCode(code: string) {
  reset(code)
  queueOpen.value = false
  const seq = current
  looking.value = true
  try {
    const ticket = await apiLookupClaim(code)
    if (seq !== current) return
    if (ticket.code !== code || ticket.merchant_id !== auth.merchant?.id) {
      retry('返回的申请不匹配，请重新核对。')
      return
    }
    activeClaim.value = ticket
    remark.value = ticket.remark || ''
  } catch (err) {
    if (seq !== current) return
    retry(err instanceof ApiError && err.status === 404
      ? '本店未找到唯一申请。请核对四位口令和物品，或回原会话人工核实。'
      : '暂时无法查询，请检查连接后重新查询。')
  } finally {
    if (seq === current) looking.value = false
  }
}

async function updateCurrent(action: 'verify' | 'outcome' | 'remark', data?: OutcomeSubmission) {
  const c = activeClaim.value
  if (!c || c.code !== input.value || c.merchant_id !== auth.merchant?.id || saving.value) return
  if (action === 'verify' && (c.status !== 'PENDING' || confirm.value !== 'verify')) return
  if (action === 'outcome' && (c.status !== 'VERIFIED' || !canCorrect.value || !data && !['correct','return'].includes(confirm.value || ''))) return
  const seq = current
  saving.value = true
  try {
    const result = action === 'verify'
      ? await apiVerifyClaim(c.code, remark.value === (c.remark || '') ? undefined : remark.value)
      : action === 'outcome'
        ? await apiPatchClaimOutcome(c.code, { ...(data || { outcome: confirm.value === 'return' ? 'STILL_RETURNED' : 'UNVERIFIED' }), expected_revision: c.result_revision })
        : await apiUpdateClaimRemark(c.code, remark.value)
    if (seq !== current) return
    if (result.id !== c.id || result.merchant_id !== c.merchant_id || result.code !== c.code) throw new Error('工单不匹配')
    activeClaim.value = result
    if (action !== 'outcome') remark.value = result.remark || ''
    confirm.value = null
    if (action === 'remark') message.success(loc.bi('已保存本单备注', 'Note saved'))
    if (queueOpen.value) void loadList()
  } catch (err) {
    if (seq !== current) return
    if (action === 'outcome' && err instanceof ApiError && [400,403,422].includes(err.status)) {
      message.error(err.status === 422 ? loc.bi('请核实金额和对应凭据。', 'Check amounts and reference IDs.') : err.message)
      return
    }
    if (action === 'remark') {
      message.error(loc.bi('备注未保存，请核实后重试', 'Note not saved. Retry.'))
      return
    }
    // 同事处理或回执丢失时先重读当前单。重新查询失败则撤去全部旧操作。
    message.warning(err instanceof ApiError && err.status === 409 ? loc.bi('处理状态已变化，正在重新查单', 'Status changed — refreshing claim') : loc.bi('未能确认结果，已重新发起查询，请核对后再处理', 'Result unconfirmed — refreshing'))
    await chooseCode(c.code)
  } finally {
    if (seq === current) saving.value = false
  }
}
const verify = () => updateCurrent('verify')
const changeOutcome = () => updateCurrent('outcome')
const saveRemark = () => updateCurrent('remark')
async function copy(text: string, selectReply = false) {
  if (!text || !activeClaim.value) return
  const seq = current
  if (selectReply && replyEl.value) window.getSelection()?.selectAllChildren(replyEl.value)
  try {
    await navigator.clipboard.writeText(text)
    if (seq === current) message.success(selectReply ? loc.bi('已复制，返回原会话核对后发送', 'Copied — verify before sending') : loc.bi('已复制', 'Copied'))
  } catch {
    if (seq === current) message.warning(loc.bi('浏览器未允许复制，请手动选择文字复制', 'Copy blocked — select text manually'))
  }
}

const filters = computed(() => [
  { value: 'ALL', label: loc.bi('全部', 'All'), count: 'total' },
  { value: 'PENDING', label: loc.bi('待核销', 'Pending'), count: 'pending' },
  { value: 'VERIFIED', label: loc.bi('已核销', 'Verified'), count: 'verified' },
  { value: 'STILL_RETURNED', label: loc.bi('仍退货', 'Returned'), count: 'still_returned' },
] as const)
const queueOpen = ref(false)
const models = ref<MerchantModelOption[]>([])
const listEl = ref<HTMLElement>()
const items = ref<MerchantClaimDTO[]>([])
const summary = ref<MerchantClaimsSummaryResponse>()
const status = ref<ClaimsFilterStatus>('ALL')
const keyword = ref('')
const model = ref('')
const loadingList = ref(false)
const listError = ref('')
const hasMore = ref(false)
let listSeq = 0
let timer: ReturnType<typeof setTimeout> | undefined

function toggleQueue() {
  queueOpen.value = !queueOpen.value
  if (queueOpen.value) {
    reset('')
    void loadList()
  }
}
async function loadList(more = false) {
  const seq = ++listSeq
  loadingList.value = true
  listError.value = ''
  const params = {model_id: model.value || undefined, q: keyword.value.trim() || undefined}
  try {
    const [list, counts, options] = await Promise.allSettled([
      apiListClaims({...params, status: status.value, offset: more ? items.value.length : 0, limit:20}),
      apiGetClaimsSummary(params),
      apiListMerchantModels(),
    ])
    if (seq !== listSeq) return
    summary.value = counts.status === 'fulfilled' ? counts.value : undefined
    if (options.status === 'fulfilled') models.value = options.value
    if (list.status !== 'fulfilled') {
      listError.value = loc.bi('工单队列暂不可用，请刷新。', 'Claims queue unavailable. Refresh.')
      if (!more) items.value = []
      hasMore.value = false
      return
    }
    if (counts.status !== 'fulfilled') listError.value = loc.bi('汇总暂不可用。', 'Summary unavailable.')
    if (options.status !== 'fulfilled') listError.value += loc.bi(' 机型列表暂不可用。', ' Model list unavailable.')
    items.value = more ? [...items.value, ...list.value.filter(c => !items.value.some(i=>i.id===c.id))] : list.value
    hasMore.value = list.value.length === 20
  } finally {
    if (seq === listSeq) loadingList.value = false
  }
}
async function download() {
  if (!auth.isOwner) return
  try {
    await apiExportClaimsCsv({status: status.value === 'ALL' ? undefined : status.value, model_id:model.value, q:keyword.value})
  } catch {
    message.error(loc.bi('导出失败，请重试', 'Export failed. Retry.'))
  }
}
watch([status,keyword,model], () => {
  clearTimeout(timer)
  ++listSeq
  items.value = []
  summary.value = undefined
  hasMore.value = false
  if (queueOpen.value) timer = setTimeout(() => void loadList(),230)
})
function routeChanged() {
  const q = route.query
  const code = typeof q.code === 'string' ? q.code.trim() : ''
  if (!code && !q.model_id && !q.status) {
    switchTab(false)
    return
  }
  switchTab(true)
  reset(code)
  model.value = typeof q.model_id === 'string' ? q.model_id : ''
  status.value = filters.value.find(o=>o.value===q.status)?.value || 'ALL'
  queueOpen.value = !code
  if (code) submitQuery()
  else void loadList()
}
watch(() => route.fullPath, routeChanged)
function keydown(e: KeyboardEvent) {
  if (!showClaims.value || e.isComposing || e.keyCode === 229) return
  if (previewPhotoUrl.value) {
    if (e.key === 'Escape') closeLightbox()
    return
  }
  if (document.querySelector('[aria-modal="true"]')) return
  if (e.key === 'Escape') {
    if (confirm.value) confirm.value = null
    else if (expanded.value) expanded.value = false
    else if (queueOpen.value) queueOpen.value = false
    else search.value?.blur()
    return
  }
  if ((e.target as HTMLElement)?.matches('input,textarea,select,[contenteditable=true]')) return
  if (e.key === '/' || ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k')) {
    e.preventDefault()
    search.value?.focus()
    search.value?.select()
  }
  if (queueOpen.value && ['ArrowUp','ArrowDown'].includes(e.key)) {
    e.preventDefault()
    const nodes = [...(listEl.value?.querySelectorAll<HTMLButtonElement>('button') ?? [])]
    const at = nodes.indexOf(document.activeElement as HTMLButtonElement)
    nodes[Math.max(0,Math.min(nodes.length-1, at + (e.key === 'ArrowUp' ? -1 : 1)))]?.focus()
  }
}
function foreground() {
  if (showClaims.value && queueOpen.value && !document.hidden) void loadList()
}
onMounted(() => {
  mounted.value = true
  routeChanged()
  window.addEventListener('keydown', keydown)
  document.addEventListener('visibilitychange', foreground)
})
onUnmounted(() => {
  ++current
  ++listSeq
  clearTimeout(timer)
  window.removeEventListener('keydown', keydown)
  document.removeEventListener('visibilitychange', foreground)
})

// Lightbox states
const previewPhotoUrl = ref('')
const lightboxRotation = ref(0)
const lightboxZoom = ref(1)
const lightboxPan = ref({ x: 0, y: 0 })
let panDragging = false
let panStart = { x: 0, y: 0 }
let panOrigin = { x: 0, y: 0 }

const photoButton = ref<HTMLButtonElement>()
const closePhotoButton = ref<HTMLButtonElement>()
const claimPhoto = ref('')
const photoFailed = ref(false)
const photoAttempt = ref(0)
watch([() => activeClaim.value?.id, () => activeClaim.value?.photo_url, expanded, () => auth.token, photoAttempt],
  ([id, url, open, token], _, onCleanup) => {
    claimPhoto.value = ''
    previewPhotoUrl.value = ''
    photoFailed.value = false
    if (!id || !url || !open || !token) return
    const controller = new AbortController()
    let objectUrl = ''
    onCleanup(() => {
      controller.abort()
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    })
    void apiLoadClaimPhoto(url, controller.signal).then(blob => {
      if (controller.signal.aborted || id !== activeClaim.value?.id || token !== auth.token) return
      objectUrl = URL.createObjectURL(blob)
      claimPhoto.value = objectUrl
    }).catch(() => {
      if (!controller.signal.aborted) photoFailed.value = true
    })
  })

function openLightbox() {
  if (photoFailed.value) {
    photoAttempt.value++
    return
  }
  if (!claimPhoto.value) return
  previewPhotoUrl.value = claimPhoto.value
  resetLightboxView()
  nextTick(() => closePhotoButton.value?.focus())
}

function closeLightbox() {
  if (!previewPhotoUrl.value) return
  previewPhotoUrl.value = ''
  panDragging = false
  resetLightboxView()
  nextTick(() => photoButton.value?.focus())
}

function resetLightboxView() {
  lightboxRotation.value = 0
  lightboxZoom.value = 1
  lightboxPan.value = { x: 0, y: 0 }
}

function rotateLightbox(delta: number) {
  lightboxRotation.value += delta
}

function setLightboxZoom(scale: number) {
  lightboxZoom.value = scale
  if (scale <= 1) {
    lightboxPan.value = { x: 0, y: 0 }
  }
}

function onLightboxWheel(e: WheelEvent) {
  const delta = e.deltaY < 0 ? 0.25 : -0.25
  const next = Math.min(3, Math.max(0.5, Number((lightboxZoom.value + delta).toFixed(2))))
  setLightboxZoom(next)
}

function startLightboxPan(e: PointerEvent) {
  if (lightboxZoom.value <= 1) return
  panDragging = true
  panStart = { x: e.clientX, y: e.clientY }
  panOrigin = { ...lightboxPan.value }
  ;(e.currentTarget as HTMLElement | null)?.setPointerCapture?.(e.pointerId)
}

function moveLightboxPan(e: PointerEvent) {
  if (!panDragging) return
  lightboxPan.value = {
    x: panOrigin.x + (e.clientX - panStart.x),
    y: panOrigin.y + (e.clientY - panStart.y),
  }
}

function endLightboxPan() {
  panDragging = false
}

</script>

<style scoped>
.voucher { width:100%; max-width:930px; padding:22px; margin:0 auto; color:#111827; font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif; overflow-wrap:anywhere }
.voucher * { min-width:0; box-sizing:border-box }
.voucher h1 { margin:0; font-size:23px; line-height:1.35; font-weight:650; letter-spacing:-.5px }
.voucher h2 { margin:0; font-size:17px; line-height:1.5; font-weight:650 }
.voucher :is(button,input,select) { font:inherit; font-size:13px; line-height:1.45; border:0; color:inherit; background:none; cursor:pointer; padding:0; text-align:left }
.voucher button:disabled { cursor:default; opacity:.5 }
.voucher button:hover:not(:disabled), .voucher .link { color:#2563eb }
.voucher :focus-visible { outline:2px solid #2563eb; outline-offset:2px }
.voucher button[aria-pressed=true] { color:#2563eb; font-weight:600 }
.voucher :is(input,select) { flex:1; background:white; border-radius:6px; border:1px solid #cdd0d5; padding:9px 12px; height:40px }
.voucher input { cursor:text }
.voucher small,.voucher .muted { display:block; color:#566070; font-size:12px; line-height:1.65 }
.flow { display:flex; flex-direction:column; gap:14px }
.row,.query { display:flex; gap:10px; align-items:center }
.row { flex-wrap:wrap }
.apart { justify-content:space-between }
.fill { flex:1 1 180px }
.sheet { background:white; border:1px solid #eaecf0; border-radius:8px; padding:16px }
.voucher .cmd { display:inline-flex; align-items:center; gap:6px; justify-content:center; border:1px solid #d4d6da; background:white; padding:8px 13px; border-radius:6px; font-weight:550; min-height:40px }
.voucher .main { color:white; background:#111827; border-color:#111827 }
.voucher .main:hover:not(:disabled) { background:#142345; color:white }
.voucher .query .main { min-width:66px }
.voucher .ticket { font:600 26px/1.55 Consolas,monospace; letter-spacing:3px }
.state { display:inline-flex!important; align-items:center; gap:6px }
.state::before { content:""; width:6px; height:6px; border-radius:50%; background:#2563eb }
.voucher .record { display:flex; align-items:center; gap:12px; padding:12px 16px; width:100%; border-bottom:1px solid #eaecf0 }
.record b { display:block; font-size:14px; font-weight:600 }
.record small { margin-top:2px }
.queue { max-height:280px; overflow-y:auto }
.note,.warning { padding:12px 16px; font-size:13px; background:#edf3ff; border-left:3px solid #2563eb; border-radius:6px }
.query-error { padding:11px; font-size:13px; background:#f9fafb; border-left:3px solid #111827 }
.copy { background:#f9fafb; line-height:1.8; border-left:2px solid #eaecf0; padding:13px 15px; user-select:text }
.photo img { max-width:145px; height:105px; object-fit:contain; cursor:zoom-in }
@media(max-width:720px) {
  .voucher h1 { font-size:20px }
}
@media(max-width:560px) {
  .voucher { padding:12px; gap:12px }
  .voucher .record { flex-wrap:wrap; padding:12px 0 }
  .fill { flex-basis:140px }
}
@media(pointer:coarse) {
  .voucher button:not(:disabled) { min-height:44px }
  .voucher input,.voucher select { font-size:16px; height:46px }
}
</style>
