<template>
  <dialog ref="dialog" aria-labelledby="review-name" class="proposal" @cancel.prevent="emit('dismiss')" @keydown.stop>
    <form @submit.prevent="submit">
      <header>
        <h3 id="review-name">{{ title }}</h3>
        <p>{{ origin }} · {{ parts ? '仅供核对品类。按本款清单填写，图片、周期和售后政策不带入。' : '只修改勾选的项目。保存和发布前请对照本款原件。' }}</p>
      </header>
      <section>
        <p v-if="notice" role="status">{{ notice }}</p>
        <article v-for="(row, i) in rows" :key="i" :class="{ selected: edits[i].checked }">
          <label class="select">
            <input v-model="edits[i].checked" type="checkbox" :aria-label="row.label" />
            <span>
              <strong>{{ row.label }}</strong>
              <small v-if="row.context">{{ row.context }}</small>
              <small v-if="row.before">当前为「{{ row.before }}」</small>
              <span v-if="row.after" class="value">{{ row.after }}</span>
            </span>
          </label>
          <div v-if="parts && edits[i].checked" class="part">
            <label>本款配件名称<input v-model.trim="edits[i].name" maxlength="120" required /></label>
            <label>仓库 SKU<input v-model.trim="edits[i].sku" maxlength="64" required /></label>
            <label>实际成本（{{ currency }}）<input v-model="edits[i].cost" type="number" step="0.01" min="0" max="99999999" required /></label>
          </div>
        </article>
      </section>
      <footer>
        <span v-if="reason" role="status">{{ reason }}</span>
        <span v-else>已选 {{ chosen.length }} 项</span>
        <button type="button" @click="emit('dismiss')">{{ rows.length ? '取消' : '知道了' }}</button>
        <button v-if="rows.length" type="submit" class="primary" :disabled="!chosen.length || !!reason">
          {{ parts ? '按核实清单添加' : '采用所选建议' }}
        </button>
      </footer>
    </form>
  </dialog>
</template>

<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

const props = defineProps<{
  title: string
  origin: string
  notice?: string
  rows: Array<{ label: string; before?: string; after?: string; context?: string }>
  parts?: boolean
  currency: string
  existingSkus: string[]
}>()
const emit = defineEmits<{
  dismiss: []
  accept: [items: Array<{ index: number; name: string; sku: string; cost: number }>]
}>()
const dialog = ref<HTMLDialogElement>()
onMounted(() => dialog.value?.showModal())
onBeforeUnmount(() => dialog.value?.close())
const edits = ref(props.rows.map((_, index) => ({ index, checked: false, name: '', sku: '', cost: '' as string | number })))
const chosen = computed(() => edits.value.filter(edit => edit.checked))
const reason = computed(() => {
  if (!props.parts) return ''
  const known = new Set(props.existingSkus.map(x => x.trim().toUpperCase()))
  for (const item of chosen.value) {
    const key = item.sku.trim().toUpperCase()
    if (key && known.has(key)) return 'SKU 重复，请核对'
    if (!key || !item.name || item.cost === '') return '请补全名称、SKU 和成本'
    const amount = Number(item.cost)
    if (!Number.isFinite(amount) || amount < 0 || amount > 99999999 || Math.abs(Math.round(amount * 100) / 100 - amount) > 1e-8)
      return '成本须为非负金额，最多两位小数'
    known.add(key)
  }
  return ''
})
function submit() {
  if (reason.value || !chosen.value.length) return
  emit('accept', chosen.value.map(({ index, name, sku, cost }) => ({ index, name, sku, cost: Number(cost) })))
}
</script>

<style scoped>
.proposal { margin: auto; padding: 0; width: min(calc(100% - 32px), 530px); max-height: 88vh; background: #fff; border: 1px solid #eaecf0; border-radius: 12px; color: #111827; font-size: 13px; line-height: 1.55; }
.proposal::backdrop { background: rgb(17 24 39 / 36%); }
form { display: flex; max-height: calc(88vh - 2px); flex-direction: column; }
header, section, footer { padding: 14px 16px; }
h3, p { margin: 0; }
h3 { font-size: 16px; font-weight: 650; }
header p, small, footer span { color: #4b5563; font-size: 12px; }
section { overflow: auto; overscroll-behavior: contain; border-block: 1px solid #eaecf0; overflow-wrap: anywhere; }
article { padding: 10px; border-radius: 8px; border: 1px solid #eaecf0; }
article + article, p + article { margin-top: 8px; }
.selected { border-color: #2563eb; }
.select { display: flex; gap: 8px; align-items: flex-start; cursor: pointer; }
small, .value { display: block; white-space: pre-wrap; }
.select input { margin-top: 3px; accent-color: #111827; flex: none; width: 16px; height: 16px; }
.part { margin-top: 10px; display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.part label { min-width: 0; }
.part label:first-child { grid-column: 1 / -1; }
.part input { width: 100%; padding: 6px 8px; border: 1px solid #d1d5db; border-radius: 6px; }
footer { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
footer span { margin-right: auto; }
button { border: 1px solid #eaecf0; border-radius: 6px; padding: 7px 12px; cursor: pointer; }
.primary { background: #111827; color: white; }
button:disabled { opacity: .45; cursor: default; }
</style>
