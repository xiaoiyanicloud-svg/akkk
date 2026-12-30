<template>
  <form class="col" @submit.prevent="save">
    <small>联系信息保存后立即更新。操作说明、保修和补件条件需要另外核准，不能在这里填写。</small>
    <div class="row" style="flex-wrap:wrap">
      <label class="field" style="flex:1;min-width:150px">服务电话<input v-model.trim="form.phone" type="tel" maxlength="40" placeholder="400-800-2026" /></label>
      <label class="field" style="flex:1;min-width:170px">服务邮箱<input v-model.trim="form.email" type="email" maxlength="120" placeholder="support@brand.com" /></label>
    </div>
    <label class="field">服务时间<input v-model.trim="form.service_hours" maxlength="80" placeholder="工作日 9:00-18:00" /></label>
    <label class="field">联络提示
      <select v-model="form.note">
        <option value="">不添加提示</option>
        <option v-for="text in notes" :key="text">{{ text }}</option>
      </select>
    </label>
    <div class="row">
      <button class="cmd main" :disabled="saving || disabled || conflict">{{ saving ? '保存中…' : '保存服务联系' }}</button>
      <button v-if="conflict" type="button" class="plain" :disabled="saving" @click="reset">重新读取最新联系方式</button>
    </div>
    <small v-if="error" role="alert" class="warn">{{ error }}</small>
    <small v-else-if="notice" role="status">{{ notice }}</small>
  </form>
</template>

<script setup lang="ts">
import { ref } from 'vue'
import { apiGetWorkspace, apiUpdateProductSupportContact, ApiError } from '../../utils/api'

const props = defineProps<{productId:string; contact?:Record<string,string>; version?:string; disabled?:boolean}>()
const emit = defineEmits<{saved:[contact:Record<string,string>, version:string]}>()
const notes = ['请在原订单内咨询','请提供产品型号，方便客服核对','非服务时段可在原订单留言','官方支持','官方售后支持']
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
    if (!product?.contact_version) throw new Error('无法找到当前产品')
    form.value = fields(product.live_contact)
    version.value = product.contact_version
    conflict.value = false
    error.value = ''
    notice.value = '已载入最新内容，请核对后再保存。'
  } catch { error.value = '无法刷新，请联网后重试。' }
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
    notice.value = '已保存，买家服务页将按最新信息展示。'
    emit('saved',reply.live_contact,reply.contact_version)
  } catch (e) {
    conflict.value = e instanceof ApiError && e.status === 409
    error.value = e instanceof ApiError ? e.message : '保存结果待确认，请重新读取后核对。'
    if (!(e instanceof ApiError)) conflict.value = true
  } finally { saving.value = false }
}
</script>
