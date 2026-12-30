<template>
  <div class="col compare-revision">
    <label class="field">本次保存方式
      <select :value="chosen?.item_id||''" @change="choose">
        <option value="">{{ conflict?'同名或同源，先选择原稿':'作为独立新项保存' }}</option>
        <option v-for="r in available" :key="r.item_id" :value="r.item_id">
          {{ r.valid?'替换「'+r.title+'」':'为受限目标补证 · '+r.item_id.slice(-6) }} · 第 {{ r.rev }} 稿
        </option>
      </select>
    </label>
    <p v-if="!chosen&&conflict" class="warn">
      {{ available.some(t=>t.item_id===conflict?.item_id)?'同名内容不会自动覆盖。需要沿用原稿时，请暂缓本项。':'原稿的类型或适用范围不同。请核对栏目与依据，或暂缓本项。' }}
    </p>
    <template v-if="chosen">
      <div v-if="chosen.valid" class="ldetail">
        <b>当前第 {{ chosen.rev }} 稿 · {{ chosen.online?'在线使用':chosen.approved?'已核准':'私稿' }}</b>
        <p>{{ chosen.source }} · 第 {{ chosen.line }} 行</p>
        <p>{{ chosen.excerpt }}</p>
        <small>{{ visibilityLabel(chosen.visibility) }}{{ chosen.photo_id?' · 有配图':'' }}{{ chosen.related?' · 有关联':'' }}</small>
      </div>
      <div v-else class="warn">旧资料受限，无法查看。只能先保存无图、无关联的内部文字稿，核对后再选用途。</div>
      <div class="ldetail active">
        <b>拟存为第 {{ chosen.rev+1 }} 稿</b>
        <p>{{ file?.name }} · 第 {{ target.line }} 行</p>
        <p>{{ file?.lines.find(r=>r.line===target.line)?.text }}</p>
        <small>{{ visibilityLabel(target.visibility) }}{{ target.photo_id?' · 有配图':'' }}{{ target.related?' · 有关联':'' }}</small>
      </div>
      <small>新稿须重核。旧稿图片、关联、确认函和展示许可不自动带入。正式版保持到重新签发。</small>
      <p v-if="incoming.length" class="warn">更换后请重新核对指向本项的指南　{{ incoming.join('、') }}</p>
    </template>
  </div>
</template>
<script setup lang="ts">
import { computed } from 'vue'
import { visibilityLabel, type DraftTarget,type RecordTarget,type SourceFile,type Replacement } from './guideIntake'
const props=defineProps<{target:DraftTarget,previous:RecordTarget[],file?:SourceFile,selection?:Replacement}>()
const emit=defineEmits<{choose:[value?:Replacement]}>()
const chosen=computed(()=>props.previous.find(t=>t.item_id===props.selection?.item_id))
const conflict=computed(()=>props.previous.find(t=>t.valid&&(t.title===props.target.title||
  t.binding_id===props.target.binding_id&&t.line===props.target.line)))
const available=computed(()=>props.previous.filter(t=>t.category===props.target.category&&
  (!t.valid||t.kind===props.target.kind&&t.scope===props.target.scope)&&(!conflict.value||conflict.value.item_id===t.item_id)))
const incoming=computed(()=>props.previous.filter(t=>t.valid&&t.related===chosen.value?.item_id).map(t=>t.title))
function choose(e:Event){
  const id=(e.target as HTMLSelectElement).value
  const origin=available.value.find(t=>t.item_id===id)
  emit('choose',origin?{item_id:id,expected_rev:origin.rev,replace_restricted:origin.valid?undefined:true}:undefined)
}
</script>
<style scoped>
.compare-revision{border-bottom:1px solid #eaecf0;padding-bottom:10px;overflow-wrap:anywhere}
.compare-revision select{width:100%;min-width:0}
</style>
