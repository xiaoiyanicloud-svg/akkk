<template>
  <div class="service-hub">
    <!-- 1. 官方产品服务档案卡（Passport） -->
    <section
      v-if="showTopCard"
      class="card passport-card"
      :aria-label="gText('官方产品服务档案与售后质保', 'Official Product Service Passport & Warranty')"
    >
      <div class="passport-head">
        <div class="passport-thumb" :class="{ fallback: !showHero }">
          <img
            v-if="showHero"
            :src="heroUrl"
            :alt="productHeading"
            @error="imgFailed = true"
          />
          <GuideIcon v-else name="shield" :size="24" />
        </div>
        <div class="passport-meta">
          <div class="badge-row">
            <span class="auth-badge" :class="{ restricted }">
              <GuideIcon name="shield" :size="12" />
              {{ restricted ? gText('亚马逊站内支持', 'Amazon Support') : gText('官方认证档案', 'Official Record') }}
            </span>
            <span v-if="!restricted && snapshot.release_no" class="ver-tag">
              {{ gText(`第 ${snapshot.release_no} 版`, `v${snapshot.release_no}`) }}
            </span>
          </div>
          <div class="passport-title">
            <strong class="title-text">{{ productHeading }}</strong>
            <span v-if="showModelTag" class="model-tag">{{ snapshot.model_code }}</span>
          </div>
          <p v-if="entityLine" class="passport-entity">{{ entityLine }}</p>
        </div>
      </div>

      <div class="passport-body">
        <!-- 官方联系方式块 -->
        <div v-if="restricted" class="info-box amazon-box">
          <span class="box-icon"><GuideIcon name="support" :size="15" /></span>
          <span class="amazon-text">{{ gText('请在亚马逊原订单消息内联系卖家，切勿使用站外联系方式。', 'Please contact the seller via your Amazon order messages. Do not use off-platform contact details.') }}</span>
        </div>
        <div v-else-if="hasDirectFields" class="info-box contact-box">
          <div v-if="support?.phone" class="contact-item">
            <div class="contact-lead">
              <span class="box-icon"><GuideIcon name="phone" :size="15" /></span>
              <div class="contact-val">
                <b class="mono">{{ support.phone }}</b>
                <small v-if="support.service_hours" class="hours">{{ formatHours(support.service_hours) }}</small>
              </div>
            </div>
            <div class="contact-actions">
              <a v-if="telHref" class="pill-btn primary" :href="telHref">{{ gText('拨打', 'Call') }}</a>
              <button type="button" class="pill-btn" @click="copyField(String(support.phone), 'phone')">
                {{ copiedKey === 'phone' ? gText('已复制', 'Copied') : gText('复制', 'Copy') }}
              </button>
            </div>
          </div>

          <div v-if="support?.wechat" class="contact-item" :class="{ separated: Boolean(support?.phone) }">
            <div class="contact-lead">
              <span class="box-icon"><GuideIcon name="chat" :size="15" /></span>
              <div class="contact-val">
                <span class="k">{{ gText('微信', 'WeChat') }}</span>
                <b class="mono sub">{{ support.wechat }}</b>
              </div>
            </div>
            <button type="button" class="pill-btn" @click="copyField(String(support.wechat), 'wechat')">
              {{ copiedKey === 'wechat' ? gText('已复制', 'Copied') : gText('复制', 'Copy') }}
            </button>
          </div>

          <div v-if="support?.email" class="contact-item" :class="{ separated: Boolean(support?.phone || support?.wechat) }">
            <div class="contact-lead">
              <span class="box-icon"><GuideIcon name="mail" :size="15" /></span>
              <div class="contact-val">
                <span class="k">{{ gText('邮箱', 'Email') }}</span>
                <b class="mono sub">{{ support.email }}</b>
              </div>
            </div>
            <button type="button" class="pill-btn" @click="copyField(String(support.email), 'email')">
              {{ copiedKey === 'email' ? gText('已复制', 'Copied') : gText('复制', 'Copy') }}
            </button>
          </div>

          <small v-if="!support?.phone && support?.service_hours" class="hours padded">{{ formatHours(support.service_hours) }}</small>
          <small v-if="support?.note" class="note-line">{{ formatNote(support.note) }}</small>
          <small v-if="copyNotice" class="copy-tip" role="status">{{ copyNotice }}</small>
        </div>

        <!-- 官方售后与质保块 -->
        <div class="info-box warranty-box">
          <div class="warranty-head">
            <span class="warranty-title">
              <GuideIcon name="shield" :size="14" />
              {{ gText('官方售后与质保', 'Official Warranty') }}
            </span>
            <span v-if="approvedWarranty" class="warranty-badge approved">
              {{ approvedWarranty.validUntil ? gText('有效期至 ' + approvedWarranty.validUntil, 'Valid until ' + approvedWarranty.validUntil) : gText('已核准', 'Approved') }}
            </span>
            <span v-else class="warranty-badge muted">{{ gText('随订单保障', 'Order Coverage') }}</span>
          </div>

          <dl v-if="approvedWarranty" class="warranty-dl">
            <div v-if="approvedWarranty.policySummary" class="warranty-row">
              <dt><span class="dot blue" aria-hidden="true" />{{ gText('质保范围', 'Coverage') }}</dt>
              <dd>{{ approvedWarranty.policySummary }}</dd>
            </div>
            <div v-if="approvedWarranty.claimNotice" class="warranty-row">
              <dt><span class="dot blue" aria-hidden="true" />{{ gText('补件说明', 'Parts') }}</dt>
              <dd>{{ approvedWarranty.claimNotice }}</dd>
            </div>
            <div v-if="approvedWarranty.returnGuide" class="warranty-row">
              <dt><span class="dot blue" aria-hidden="true" />{{ gText('退换渠道', 'Returns') }}</dt>
              <dd>{{ approvedWarranty.returnGuide }}</dd>
            </div>
          </dl>
        </div>
      </div>
    </section>

    <!-- 2. 服务入口分组列表 -->
    <section class="card menu-card" :aria-label="gText('服务功能', 'Service options')">
      <button type="button" class="menu-row" :disabled="locked" @click="emit('open-contact')">
        <span class="row-icon primary"><GuideIcon name="support" :size="19" /></span>
        <span class="row-text">
          <strong>{{ gText('带本机信息联系店铺客服', 'Contact Store with Device Info') }}</strong>
        </span>
        <GuideIcon name="next" :size="15" />
      </button>

      <slot name="progress" />

      <button
        v-if="snapshot.model_code"
        type="button"
        class="menu-row divided"
        :disabled="locked"
        @click="emit('wrong-model')"
      >
        <span class="row-icon"><GuideIcon name="switch" :size="19" /></span>
        <span class="row-text">
          <strong>{{ gText('型号或款式不符', 'Wrong Model or Variant') }}</strong>
        </span>
        <GuideIcon name="next" :size="15" />
      </button>

      <button
        v-if="showScope"
        type="button"
        class="menu-row divided"
        :disabled="locked"
        @click="emit('open-scope')"
      >
        <span class="row-icon"><GuideIcon name="filter" :size="18" /></span>
        <span class="row-text">
          <strong>{{ gText('切换适用款式', 'Switch Variant') }}</strong>
        </span>
        <GuideIcon name="next" :size="15" />
      </button>
    </section>

    <!-- 3. 低调折叠说明 -->
    <div class="alt-wrap">
      <button type="button" class="alt-link" :aria-expanded="expanded" @click="expanded = !expanded">
        {{ expanded ? gText('收起说明', 'Hide info') : gText('找不到订单，或是别人送的？', "Can't find order or received as a gift?") }}
      </button>
      <p v-if="expanded" class="alt-tip">
        {{
          gText(
            `请下单人通过原订单代问。${restricted ? '也可在亚马逊站内联系卖家。' : '也可查看随箱服务卡上的官方联系方式。'}`,
            `Ask the buyer to message via the original order.${restricted ? ' Or contact the seller inside Amazon.' : ' You may also use the contact card inside the box.'}`,
          )
        }}
      </p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import GuideIcon from './GuideIcon.vue'
import { gText, isGuideEn } from './guideI18n'
import type { SharedTaskSnapshot } from './taskRunnerModel'

const props = defineProps<{
  snapshot: SharedTaskSnapshot
  restricted: boolean
  trial: boolean
  showScope: boolean
  hasContext: boolean
  locked: boolean
  brand?: string
  productName?: string
  heroUrl?: string
}>()

const emit = defineEmits<{
  'open-contact': []
  'wrong-model': []
  'open-scope': []
}>()

const expanded = ref(false)
const imgFailed = ref(false)
watch(() => props.heroUrl, () => { imgFailed.value = false })

const support = computed(() => props.snapshot.support_contact || null)
const merchantName = computed(() => {
  if (isGuideEn.value) {
    const en = support.value?.merchant_name_en
    if (typeof en === 'string' && en.trim()) return en.trim()
  }
  const raw = support.value?.merchant_name
  return typeof raw === 'string' ? raw.trim() : ''
})
const cleanBrand = computed(() => {
  const b = (props.brand || '').trim()
  return b && b !== '产品指南' && b !== 'Product Guide' ? b : ''
})
const productHeading = computed(() => {
  const name = (props.productName || '').trim()
  if (name && name !== '产品指南' && name !== 'Product Guide') return name
  return props.snapshot.model_code || merchantName.value || gText('产品服务档案', 'Product Service Record')
})
function formatHours(val: unknown): string {
  const s = String(val || '').trim()
  if (!s || !isGuideEn.value) return s
  return s
    .replace(/每日|每天/g, 'Daily')
    .replace(/工作日/g, 'Weekdays')
    .replace(/周末/g, 'Weekends')
    .replace(/节假日/g, 'Holidays')
    .replace(/全天|24小时/g, '24/7')
    .replace(/周一至周五|星期一至星期五/g, 'Mon–Fri')
    .replace(/周一至周日|星期一至星期日/g, 'Mon–Sun')
    .replace(/周六至周日|星期六至星期日/g, 'Sat–Sun')
    .replace(/\s*至\s*/g, '–')
}
function formatNote(val: unknown): string {
  const s = String(val || '').trim().replace(/。$/, '')
  if (!s || !isGuideEn.value) return s
  const map: Record<string, string> = {
    '官方支持': 'Official support',
    '官方售后支持': 'Official after-sales support',
    '请在原订单内咨询': 'Please contact us via your original order',
    '请提供产品型号，方便客服核对': 'Please provide your product model for faster verification',
    '非服务时段可在原订单留言': 'Leave a message on your original order outside service hours',
  }
  return map[s] || s
}
const showModelTag = computed(() => {
  const code = (props.snapshot.model_code || '').trim()
  return Boolean(code && code !== productHeading.value)
})
const entityLine = computed(() => {
  const b = cleanBrand.value
  const m = merchantName.value
  if (m && m !== b) return m
  return ''
})
const showHero = computed(() => Boolean(props.heroUrl && !imgFailed.value))

const hasDirectFields = computed(() => {
  const s = support.value
  if (!s) return false
  return Boolean(s.phone || s.wechat || s.email)
})
const showTopCard = computed(() =>
  Boolean(merchantName.value || cleanBrand.value || props.restricted || hasDirectFields.value || approvedWarranty.value || showHero.value),
)
const telHref = computed(() => {
  if (props.restricted) return ''
  const digits = String(support.value?.phone || '').replace(/[^\d+]/g, '')
  return digits.length >= 6 ? `tel:${digits}` : ''
})

interface ApprovedWarranty {
  policySummary: string
  claimNotice: string
  returnGuide: string
  validUntil: string
}

const approvedWarranty = computed<ApprovedWarranty | null>(() => {
  const expired = new Set(props.snapshot.expired_policy_ids || [])
  let policySummary = ''
  let claimNotice = ''
  let returnGuide = ''
  let validUntil = ''
  for (const item of Object.values(props.snapshot.items || {})) {
    if (!item || (item.item_kind !== 'service' && item.item_kind !== 'claim_rule')) continue
    if (expired.has(item.item_id)) continue
    const p = item.payload || {}
    const ps = typeof p.policy_summary === 'string' ? p.policy_summary.trim() : ''
    const cn = typeof p.claim_notice === 'string' ? p.claim_notice.trim() : ''
    const rg = typeof p.return_channel_guide === 'string' ? p.return_channel_guide.trim() : ''
    if (!ps && !cn && !rg) continue
    if (!policySummary && ps) policySummary = ps
    if (!claimNotice && cn) claimNotice = cn
    if (!returnGuide && rg) returnGuide = rg
    if (!validUntil && typeof p.valid_until === 'string' && p.valid_until.trim()) {
      validUntil = p.valid_until.trim().slice(0, 10)
    }
  }
  if (!policySummary && !claimNotice && !returnGuide) return null
  return { policySummary, claimNotice, returnGuide, validUntil }
})

const copiedKey = ref('')
const copyNotice = ref('')
async function copyField(value: string, key: string) {
  try {
    await navigator.clipboard.writeText(value)
    copiedKey.value = key
    copyNotice.value = gText('已复制联系方式。', 'Contact copied.')
    setTimeout(() => {
      if (copiedKey.value === key) copiedKey.value = ''
      if (copyNotice.value) copyNotice.value = ''
    }, 1800)
  } catch {
    copyNotice.value = gText('请长按选中上方联系方式进行复制。', 'Long-press the contact above to copy.')
  }
}
</script>

<style scoped>
.service-hub {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 12px;
}
.card {
  background: #fff;
  border: 1px solid #EAECF0;
  border-radius: 12px;
  min-width: 0;
}
.passport-card {
  overflow: hidden;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
}
.passport-head {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px;
  background: linear-gradient(135deg, #F5F8FF 0%, #FFFFFF 68%);
  border-bottom: 1px solid #EEF2F7;
  min-width: 0;
}
.passport-thumb {
  width: 54px;
  height: 54px;
  border-radius: 12px;
  background: #fff;
  border: 1px solid #E5E7EB;
  display: grid;
  place-items: center;
  flex-shrink: 0;
  overflow: hidden;
}
.passport-thumb.fallback {
  background: #EFF6FF;
  border-color: #DBEAFE;
  color: #2563EB;
}
.passport-thumb img {
  width: 100%;
  height: 100%;
  object-fit: contain;
  padding: 3px;
}
.passport-meta {
  flex: 1;
  min-width: 0;
  display: grid;
  gap: 3px;
}
.badge-row {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
}
.auth-badge {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  font-size: 11px;
  font-weight: 600;
  color: #2563EB;
  background: #EFF6FF;
  border: 1px solid #DBEAFE;
  padding: 1.5px 7px;
  border-radius: 999px;
  line-height: 1.4;
}
.auth-badge.restricted {
  color: #374151;
  background: #F3F4F6;
  border-color: #E5E7EB;
}
.ver-tag {
  font-size: 11px;
  color: #64748B;
  font-weight: 500;
}
.passport-title {
  display: flex;
  align-items: baseline;
  gap: 6px;
  flex-wrap: wrap;
  min-width: 0;
}
.title-text {
  font-size: 15.5px;
  font-weight: 650;
  color: #111827;
  line-height: 1.3;
}
.model-tag {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 11.5px;
  color: #64748B;
  font-weight: 500;
}
.passport-entity {
  margin: 0;
  font-size: 12px;
  color: #566070;
  line-height: 1.35;
  overflow-wrap: anywhere;
}
.passport-body {
  padding: 12px 14px 14px;
  display: grid;
  gap: 10px;
}
.info-box {
  background: #F8FAFC;
  border: 1px solid #EEF2F7;
  border-radius: 10px;
  padding: 10px 12px;
  min-width: 0;
}
.amazon-box {
  display: flex;
  align-items: flex-start;
  gap: 9px;
}
.amazon-text {
  font-size: 12.5px;
  color: #374151;
  line-height: 1.5;
}
.contact-box {
  display: grid;
  gap: 8px;
}
.contact-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.contact-item.separated {
  border-top: 1px solid #E9EEF5;
  padding-top: 8px;
}
.contact-lead {
  display: flex;
  align-items: center;
  gap: 9px;
  min-width: 0;
  flex: 1;
}
.box-icon {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  background: #EFF6FF;
  color: #2563EB;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
.contact-val {
  display: grid;
  gap: 1px;
  min-width: 0;
}
.contact-val .k {
  font-size: 11px;
  color: #64748B;
}
.mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-weight: 650;
  font-size: 15px;
  color: #111827;
  letter-spacing: 0.01em;
  overflow-wrap: anywhere;
}
.mono.sub {
  font-size: 13px;
  font-weight: 600;
}
.hours,
.note-line {
  font-size: 11.5px;
  color: #64748B;
  line-height: 1.4;
}
.hours.padded {
  padding-left: 37px;
}
.contact-actions {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-shrink: 0;
}
.pill-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 30px;
  padding: 0 12px;
  border-radius: 999px;
  border: 1px solid #E2E8F0;
  background: #fff;
  color: #111827;
  font-size: 12px;
  font-weight: 550;
  text-decoration: none;
  white-space: nowrap;
}
.pill-btn.primary {
  background: #2563EB;
  border-color: #2563EB;
  color: #fff;
}
.copy-tip {
  font-size: 12px;
  color: #2563EB;
}
.warranty-box {
  display: grid;
  gap: 8px;
}
.warranty-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.warranty-title {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12.5px;
  font-weight: 650;
  color: #111827;
}
.warranty-title > :deep(svg) {
  color: #2563EB;
}
.warranty-badge {
  font-size: 11px;
  font-weight: 600;
  padding: 2px 8px;
  border-radius: 999px;
  line-height: 1.35;
}
.warranty-badge.approved {
  color: #2563EB;
  background: #EFF6FF;
}
.warranty-badge.muted {
  color: #475569;
  background: #E2E8F080;
}
.warranty-dl {
  margin: 0;
  display: grid;
  gap: 6px;
}
.warranty-row {
  display: grid;
  grid-template-columns: 64px minmax(0, 1fr);
  gap: 8px;
  align-items: baseline;
  font-size: 12.5px;
  line-height: 1.48;
}
.warranty-row dt {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  color: #64748B;
  font-weight: 500;
  white-space: nowrap;
}
.dot {
  width: 5px;
  height: 5px;
  border-radius: 999px;
  flex-shrink: 0;
}
.dot.blue {
  background: #2563EB;
}
.warranty-row dd {
  margin: 0;
  color: #1F2937;
  overflow-wrap: anywhere;
}
.menu-card {
  overflow: hidden;
  display: grid;
  grid-template-columns: minmax(0, 1fr);
}
.menu-row {
  width: 100%;
  min-height: 54px;
  padding: 11px 14px;
  display: flex;
  align-items: center;
  gap: 12px;
  text-align: left;
  background: #fff;
  color: #111827;
}
.menu-row.divided {
  border-top: 1px solid #F1F3F5;
}
.menu-row:active:not(:disabled) {
  background: #F8FAFC;
}
.row-icon {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: #F5F6F8;
  color: #374151;
  display: grid;
  place-items: center;
  flex-shrink: 0;
}
.row-icon.primary {
  background: #EFF6FF;
  color: #2563EB;
}
.row-text {
  flex: 1;
  min-width: 0;
  display: grid;
  gap: 2px;
}
.row-text strong {
  font-size: 14px;
  font-weight: 600;
  color: #111827;
  line-height: 1.35;
}
.menu-row > :deep(svg) {
  color: #9CA3AF;
  flex-shrink: 0;
}
.alt-wrap {
  display: grid;
  justify-items: center;
  gap: 4px;
  padding-top: 2px;
}
.alt-link {
  min-height: 34px;
  font-size: 12.5px;
  color: #6B7280;
  background: transparent;
  padding: 0 8px;
}
.alt-tip {
  margin: 0;
  font-size: 12px;
  color: #566070;
  text-align: center;
  line-height: 1.5;
  padding: 0 12px;
}
@container (max-width: 345px) {
  .passport-head {
    padding: 12px;
    gap: 10px;
  }
  .passport-thumb {
    width: 46px;
    height: 46px;
  }
  .passport-body {
    padding: 10px 12px 12px;
  }
  .info-box {
    padding: 9px 10px;
  }
}
</style>
