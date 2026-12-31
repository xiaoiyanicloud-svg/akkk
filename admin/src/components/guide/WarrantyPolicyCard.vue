<template>
  <article class="sheet">
    <div class="band row between">
      <div class="row" style="gap:8px;flex-wrap:wrap">
        <b>{{ loc.bi('售后质保政策（买家“服务”页，可选）', 'Warranty & After-Sales Policy (Buyer Service Tab, Optional)') }}</b>
        <span class="status" :class="{ live: item?.approval.status === 'approved' }">{{ statusLabel }}</span>
      </div>
      <button type="button" class="plain" :disabled="busy" @click="editing = !editing">
        {{ editing ? loc.bi('收起', 'Close') : item ? loc.bi('编辑 / 核准', 'Edit / Approve') : loc.bi('配置质保', 'Configure') }}
      </button>
    </div>

    <div class="pad col">
      <small v-if="error" role="alert" class="warn">{{ error }}</small>
      <small v-else-if="notice" role="status">{{ notice }}</small>

      <template v-if="loading && !item">
        <small>{{ loc.bi('正在读取质保政策…', 'Loading warranty policy…') }}</small>
      </template>

      <template v-else-if="!editing">
        <template v-if="item">
          <small v-if="form.policy_summary">{{ loc.bi('质保范围：', 'Coverage: ') }}{{ form.policy_summary }}</small>
          <small v-if="form.claim_notice">{{ loc.bi('补件说明：', 'Parts: ') }}{{ form.claim_notice }}</small>
          <small v-if="form.return_channel_guide">{{ loc.bi('退换渠道：', 'Returns: ') }}{{ form.return_channel_guide }}</small>
          <small v-if="form.valid_until">{{ loc.bi('有效期至：', 'Valid until: ') }}{{ form.valid_until }}</small>
        </template>
        <small v-else>{{ loc.bi('未配置电子质保卡；买家服务页显示“随订单保障”。', 'No electronic warranty configured; buyer Service tab displays “Order Coverage”.') }}</small>
      </template>

      <form v-else class="col" @submit.prevent="saveDraft">
        <small v-if="channel === 'AMAZON_PURE_SUPPORT'" class="warn">
          {{ loc.bi('亚马逊站内支持模式严禁在质保说明中填写电话、邮箱、微信或任何站外链接。', 'Amazon Support mode forbids phones, emails, WeChat, or external links in warranty text.') }}
        </small>
        <label class="field">
          {{ loc.bi('质保期限与范围', 'Warranty Coverage') }}
          <textarea
            v-model.trim="form.policy_summary"
            rows="2"
            maxlength="300"
            :disabled="busy || disabled"
            :placeholder="loc.bi('例如：整机 1 年质保，非人为质量问题免费检修或换新', 'e.g., 1-year warranty for manufacturing defects')"
          />
        </label>
        <label class="field">
          {{ loc.bi('补件与受理说明', 'Parts Claim Notice') }}
          <textarea
            v-model.trim="form.claim_notice"
            rows="2"
            maxlength="300"
            :disabled="busy || disabled"
            :placeholder="loc.bi('例如：收货 7 日内缺件或破损，可凭开箱实拍在「补件」页提交核实', 'e.g., Report missing or damaged parts within 7 days of delivery')"
          />
        </label>
        <label class="field">
          {{ loc.bi('退换渠道说明', 'Return Channel Guide') }}
          <textarea
            v-model.trim="form.return_channel_guide"
            rows="2"
            maxlength="240"
            :disabled="busy || disabled"
            :placeholder="loc.bi('例如：请通过原购买平台订单发起退换或售后申请', 'e.g., Initiate returns via your original order platform')"
          />
        </label>
        <label class="field" style="max-width:220px">
          {{ loc.bi('政策有效期（可选）', 'Valid Until (Optional)') }}
          <input v-model="form.valid_until" type="date" :disabled="busy || disabled" />
        </label>

        <div class="row" style="flex-wrap:wrap;gap:8px">
          <button type="submit" class="cmd main" :disabled="busy || disabled || !hasContent">
            {{ saving ? loc.bi('保存中…', 'Saving…') : loc.bi('保存质保草稿', 'Save Draft') }}
          </button>
          <button type="button" class="plain" :disabled="busy" @click="loadPolicy">{{ loc.bi('重新读取', 'Reload') }}</button>
        </div>

        <div v-if="item && item.approval.status !== 'approved'" class="approve-box col">
          <b>{{ loc.bi(`售后职责核准（r${item.head_rev}）`, `After-Sales Approval (r${item.head_rev})`) }}</b>
          <label class="field">
            {{ loc.bi('售后确认人', 'Approver Name') }}
            <input v-model.trim="signer" maxlength="60" :disabled="busy || disabled" :placeholder="loc.bi('请输入售后负责人姓名', 'Enter approver name')" />
          </label>
          <label class="lradio">
            <input v-model="agreed" type="checkbox" :disabled="busy || disabled || !signer" />
            {{ loc.bi('我以售后负责人身份确认以上售后与质保政策属实，同意随下一次指南发布生效。', 'I confirm this policy is accurate and approve it for the next release.') }}
          </label>
          <button
            type="button"
            class="cmd"
            :disabled="busy || disabled || !agreed || !signer || !item.evidence.length"
            @click="approvePolicy"
          >
            {{ deciding ? loc.bi('核准中…', 'Approving…') : loc.bi('核准本版质保政策', 'Approve Policy') }}
          </button>
          <small v-if="!item.evidence.length">{{ loc.bi('请先保存一次质保草稿以生成确认依据。', 'Save a draft first to generate evidence.') }}</small>
        </div>

        <div v-else-if="item && item.approval.status === 'approved'" class="approve-box row between" style="flex-wrap:wrap;gap:8px">
          <small>{{ loc.bi(`当前修订 r${item.head_rev} 已获售后核准，随下一次指南发布生效。`, `Revision r${item.head_rev} approved for the next release.`) }}</small>
          <button type="button" class="plain warn" :disabled="busy || disabled" @click="withdrawPolicy">
            {{ deciding ? loc.bi('处理中…', 'Processing…') : loc.bi('撤回核准', 'Withdraw Approval') }}
          </button>
        </div>

        <small>{{ loc.bi('保存并核准后，随下一次指南试走发布生效；不设置不影响正常发布指南。', 'Takes effect upon the next guide trial & publish; optional.') }}</small>
      </form>
    </div>
  </article>
</template>

<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import type { ProfileItemWorkDTO } from '../../types'
import { useAuthStore } from '../../stores/useAuthStore'
import { useLocaleStore } from '../../stores/useLocaleStore'
import {
  ApiError,
  apiApplyProductChanges,
  apiGetProductWork,
  apiRecordProductDecisions,
} from '../../utils/api'

const STABLE_KEY = 'warranty_policy'

const props = defineProps<{
  productId: string
  channel?: string
  disabled?: boolean
}>()

const emit = defineEmits<{ changed: [] }>()
const auth = useAuthStore()
const loc = useLocaleStore()

const loading = ref(false)
const saving = ref(false)
const deciding = ref(false)
const editing = ref(false)
const error = ref('')
const notice = ref('')
const agreed = ref(false)
const signer = ref(auth.user?.username || '')
const item = ref<ProfileItemWorkDTO | null>(null)

const form = ref({
  policy_summary: '',
  claim_notice: '',
  return_channel_guide: '',
  valid_until: '',
})

const busy = computed(() => loading.value || saving.value || deciding.value)
const hasContent = computed(() =>
  Boolean(form.value.policy_summary || form.value.claim_notice || form.value.return_channel_guide),
)
const statusLabel = computed(() => {
  if (!item.value) return loc.bi('未设置', 'Not Set')
  if (item.value.approval.status === 'approved') return loc.bi(`已核准 r${item.value.head_rev} · 随新版生效`, `Approved r${item.value.head_rev}`)
  if (item.value.approval.status === 'withdrawn') return loc.bi(`已撤回 r${item.value.head_rev}`, `Withdrawn r${item.value.head_rev}`)
  return loc.bi(`待售后核准 r${item.value.head_rev}`, `Pending r${item.value.head_rev}`)
})

function randomKey(prefix: string) {
  return `${prefix}_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`
}

function hydrate(found: ProfileItemWorkDTO | null) {
  item.value = found
  const p = found?.revision.payload || {}
  form.value = {
    policy_summary: typeof p.policy_summary === 'string' ? p.policy_summary : '',
    claim_notice: typeof p.claim_notice === 'string' ? p.claim_notice : '',
    return_channel_guide: typeof p.return_channel_guide === 'string' ? p.return_channel_guide : '',
    valid_until: typeof p.valid_until === 'string' ? p.valid_until.slice(0, 10) : '',
  }
  agreed.value = false
}

async function loadPolicy() {
  if (!props.productId) return
  loading.value = true
  error.value = ''
  try {
    const work = await apiGetProductWork(props.productId, { item_kind: 'service' })
    const found = work.items.find(it => it.stable_key === STABLE_KEY && !it.archived_at) || null
    hydrate(found)
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : '读取质保政策失败，请稍后重试。'
  } finally {
    loading.value = false
  }
}

async function saveDraft() {
  if (busy.value || props.disabled || !hasContent.value) return
  saving.value = true
  error.value = ''
  notice.value = ''
  try {
    const payload: Record<string, any> = {
      title: '官方售后质保卡',
      policy_summary: form.value.policy_summary,
      claim_notice: form.value.claim_notice,
      return_channel_guide: form.value.return_channel_guide,
    }
    if (form.value.valid_until) {
      payload.valid_until = `${form.value.valid_until}T23:59:59Z`
    }
    const summaryText = (form.value.policy_summary || form.value.claim_notice || form.value.return_channel_guide).slice(0, 200)
    const op: Record<string, any> = {
      item_kind: 'service',
      stable_key: STABLE_KEY,
      payload,
      evidence: [
        {
          field_code: 'ROOT',
          member_key: 'root',
          source_role: 'manufacturer_reply',
          originator: signer.value || auth.user?.username || 'owner',
          statement: `商家售后质保政策确认：${summaryText}`,
        },
      ],
    }
    if (item.value) {
      op.item_id = item.value.item_id
      op.expected_rev = item.value.head_rev
    }
    await apiApplyProductChanges(props.productId, {
      request_key: randomKey('wp_save'),
      reason: '维护售后质保政策',
      operations: [op],
    })
    await loadPolicy()
    notice.value = loc.bi('已保存质保草稿，请由售后负责人确认核准。', 'Warranty draft saved. After-sales owner must approve.')
    emit('changed')
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : '保存失败，请核对内容后重试。'
  } finally {
    saving.value = false
  }
}

async function approvePolicy() {
  if (!item.value || busy.value || props.disabled || !agreed.value || !signer.value) return
  const evIds = item.value.evidence.map(ev => ev.evidence_id).filter(Boolean)
  if (!evIds.length) {
    error.value = '缺少确认依据，请重新保存质保草稿后再核准。'
    return
  }
  deciding.value = true
  error.value = ''
  notice.value = ''
  try {
    await apiRecordProductDecisions(props.productId, {
      request_key: randomKey('wp_ok'),
      decisions: [
        {
          item_id: item.value.item_id,
          rev: item.value.head_rev,
          field_code: 'ROOT',
          member_key: 'root',
          duty: 'after_sales',
          action: 'approve',
          business_person: signer.value,
          evidence_set: evIds,
          reason: '售后负责人核准质保政策',
        },
      ],
    })
    await loadPolicy()
    notice.value = loc.bi('售后核准已完成，将在下次指南试走发布时随新版生效。', 'Approved. Takes effect on next trial & publish.')
    emit('changed')
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : '核准失败，请稍后重试。'
  } finally {
    deciding.value = false
  }
}

async function withdrawPolicy() {
  if (!item.value || busy.value || props.disabled) return
  deciding.value = true
  error.value = ''
  notice.value = ''
  try {
    await apiRecordProductDecisions(props.productId, {
      request_key: randomKey('wp_wd'),
      decisions: [
        {
          item_id: item.value.item_id,
          rev: item.value.head_rev,
          field_code: 'ROOT',
          member_key: 'root',
          duty: 'after_sales',
          action: 'withdraw',
          business_person: signer.value || auth.user?.username || 'owner',
          evidence_set: [],
          reason: '商家撤回售后质保政策核准',
        },
      ],
    })
    await loadPolicy()
    notice.value = loc.bi('已撤回核准，线上对应质保条款将立即停止展示。', 'Approval withdrawn. Live warranty terms stopped immediately.')
    emit('changed')
  } catch (e) {
    error.value = e instanceof ApiError ? e.message : '撤回失败，请稍后重试。'
  } finally {
    deciding.value = false
  }
}

watch(() => props.productId, () => {
  editing.value = false
  notice.value = ''
  void loadPolicy()
})

onMounted(() => { void loadPolicy() })
</script>

<style scoped>
.approve-box {
  border-top: 1px solid #EAECF0;
  padding-top: 10px;
  gap: 8px;
}
</style>
