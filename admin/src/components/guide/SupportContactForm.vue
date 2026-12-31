<template>
  <form class="col" @submit.prevent="save">
    <small>{{ loc.bi('联系信息保存后立即更新。操作说明、保修和补件条件需要另外核准，不能在这里填写。', 'Updates live immediately. Operation steps, warranties, and claim policies require separate approval.') }}</small>
    <div class="row" style="flex-wrap:wrap">
      <label class="field" style="flex:1;min-width:150px">{{ loc.bi('服务电话', 'Phone') }}<input v-model.trim="form.phone" type="tel" maxlength="40" placeholder="400-800-2026" /></label>
      <label class="field" style="flex:1;min-width:170px">{{ loc.bi('服务邮箱', 'Email') }}<input v-model.trim="form.email" type="email" maxlength="120" placeholder="support@brand.com" /></label>
    </div>
    <label class="field">{{ loc.bi('服务时间', 'Service Hours') }}<input v-model.trim="form.service_hours" maxlength="80" :placeholder="loc.bi('工作日 9:00-18:00', 'Weekdays 9:00-18:00')" /></label>
    <label class="field">{{ loc.bi('联络提示', 'Contact Note') }}
      <select v-model="form.note">
        <option value="">{{ loc.bi('不添加提示', 'None') }}</option>
        <option v-for="text in notes" :key="text">{{ text }}</option>
      </select>
    </label>
    <div class="row">
      <button class="cmd main" :disabled="saving || disabled || conflict">{{ saving ? loc.bi('保存中…', 'Saving…') : loc.bi('保存服务联系', 'Save Contact') }}</button>
      <button v-if="conflict" type="button" class="plain" :disabled="saving" @click="reset">{{ loc.bi('重新读取最新联系方式', 'Reload Latest') }}</button>
    </div>
    <small v-if="error" role="alert" class="warn">{{ error }}</small>
    <small v-else-if="notice" role="status">{{ notice }}</small>
  </form>
</template>

<script setup lang="ts">
import { computed, ref } from 'vue'
import { useLocaleStore } from '../../stores/useLocaleStore'
import { apiGetWorkspace, apiUpdateProductSupportContact, ApiError } from '../../utils/api'

const loc = useLocaleStore()
const props = defineProps<{productId:string; contact?:Record<string,string>; version?:string; disabled?:boolean}>()
const emit = defineEmits<{saved:[contact:Record<string,string>, version:string]}>()
const notes = computed(() => loc.isEn
  ? ['Official support', 'Official after-sales support', 'Please contact us via your original order', 'Please provide your product model for faster verification', 'Leave a message on your original order outside service hours']
  : ['请在原订单内咨询', '请提供产品型号，方便客服核对', '非服务时段可在原订单留言', '官方支持', '官方售后支持'])
function fields(v:Record<string,string> = {}) {
  return {phone:v.phone || '', email:v.email || '', service_hours:v.service_hours || '', note:v.note || '', label:v.label || ''}
}
const form = ref(fields(props.contact))
const version = ref(props.version)
const error = ref(''), notice = ref(''), conflict = ref(false), saving = ref(false)
async function reset() {
  if (saving.value) return
  saving.value = true
  try {
    const product = (await apiGetWorkspace()).products.find(v => v.id === props.productId)
    if (!product?.contact_version) throw new Error('Product not found')
    form.value = fields(product.live_contact)
    version.value = product.contact_version
    conflict.value = false
    error.value = ''
    notice.value = loc.bi('已载入最新内容，请核对后再保存。', 'Latest version loaded. Review before saving.')
  } catch { error.value = loc.bi('无法刷新，请联网后重试。', 'Unable to refresh. Check connection and retry.') }
  finally { saving.value = false }
}
async function save() {
  if (saving.value || conflict.value || props.disabled) return
  saving.value = true
  error.value = notice.value = ''
  try {
    const reply = await apiUpdateProductSupportContact(props.productId, {...form.value, expected_contact_version:version.value})
    if (reply.product_id !== props.productId) return
    form.value = fields(reply.live_contact)
    version.value = reply.contact_version
    notice.value = loc.bi('已保存，买家服务页将按最新信息展示。', 'Saved. Buyer Service tab updated.')
    emit('saved',reply.live_contact,reply.contact_version)
  } catch (e) {
    conflict.value = e instanceof ApiError && e.status === 409
    error.value = e instanceof ApiError ? e.message : loc.bi('保存结果待确认，请重新读取后核对。', 'Save unconfirmed — reload to verify.')
    if (!(e instanceof ApiError)) conflict.value = true
  } finally { saving.value = false }
}
</script>
