<template>
  <section v-if="!category" class="ling-flow home-menu">
    <div v-if="chapters.length" class="chapters">
      <button v-for="entry in chapters" :key="entry" class="chapter" :disabled="busy" @click="emit('open-category',entry)">
        <span><b>{{ getCategoryName(entry) }}</b><small>{{ description(entry) }}</small></span><GuideMark :category="entry"/>
      </button>
    </div>
    <GuideInput v-if="chapters.length || lookup" :model="snapshot.model_code" :busy="busy" :photo="!!lookup"
      :placeholder="examples[0] || gText('说说你遇到的情况', 'Describe your issue')" @ask="emit('ask',$event)" @photo="emit('photo')">
      <div v-if="lookup" class="quick">
        <button @click="emit('shortcut','lookup')"><GuideIcon name="filter" :size="15"/>{{ lookup.title }}</button>
        <button @click="emit('shortcut','box')">{{ gText('核对外盒', 'Check Box') }}</button>
        <button @click="emit('shortcut','light')">{{ gText('换后仍亮', 'Light Still On') }}</button>
      </div>
      <div v-else class="ling-buttons">
        <button v-for="text in examples.slice(0,3)" :key="text" class="ling-chip" @click="emit('ask',text)">{{ text }}</button>
      </div>
    </GuideInput>
    <p v-else class="ling-tip">{{ gText('当前入口暂无可用的指南，请向购买店铺核实。', 'No guide is available for this entry yet. Please contact the store.') }}</p>
    <button v-if="!lookup" class="ling-link" @click="emit('contact')">{{ gText('遇到异常，联系店铺', 'Issue? Contact Store') }}</button>
  </section>
  <section v-else-if="showCare && category==='use'" class="ling-flow care">
    <h1>{{ gText('保养前先分清位置', 'Check Maintenance Scope') }}</h1>
    <article v-for="entry in [...care,...services]" :key="entry.item_id" class="ling-box">
      <div class="ling-flex"><h2>{{ entry.title }}</h2>
        <small class="ling-end">● {{ entry.kind==='professional' ? gText('专业人员处理', 'Professional only') : gText('可自行查看', 'Self-service') }}</small>
      </div>
      <p class="ling-quote">{{ entry.prerequisite || entry.summary }}</p>
      <button class="ling-link" :disabled="busy" @click="emit('open-target',entry.item_id,0)">
        {{ entry.kind==='professional' ? gText('核对服务要求', 'Check requirements') : viewTitle(entry.title) }} <GuideIcon name="next" :size="16"/>
      </button>
    </article>
    <button class="ling-link" :disabled="busy" @click="emit('contact')">{{ gText('未列出的维护事项，请向店铺核实', 'For unlisted maintenance, contact the store') }}</button>
  </section>
  <section v-else class="ling-flow">
    <div class="ling-heading">
      <h1>{{ headings[category] }}</h1>
      <p>{{ subtitle }}</p>
    </div>
    <button v-if="diagram && image(art)" class="ling-box" :disabled="busy" @click="emit('open-target',diagram.item_id,0)">
      <span class="ling-flex"><b>{{ diagram.title }}</b><span class="ling-end">{{ gText('查看图解 ›', 'Diagram ›') }}</span></span>
      <span class="ling-figure"><img :src="image(art)" :alt="diagram.title"/></span>
    </button>
    <h2 v-if="category === 'use' && rows.length">{{ gText('日常使用', 'Daily Use') }}</h2>
    <div v-if="rows.length || category === 'fault'" class="ling-list">
      <button v-for="(entry,index) in rows" :key="entry.target.item_id+':'+entry.index" class="ling-row" :disabled="busy"
        :class="{ featured:index === 0 && (category === 'install' || category === 'use') }"
        @click="emit('open-target',entry.target.item_id,entry.index)">
        <i><GuideIcon :name="icons[entry.target.kind]" :size="19"/></i>
        <span><b>{{ entry.title }}</b><small v-if="entry.sub && entry.sub!==entry.title">{{ entry.sub }}</small></span><GuideIcon :name="index===0 && category!=='manual' && category!=='fault' ? 'arrow':'next'"/>
      </button>
      <template v-if="category === 'fault'">
        <button class="ling-row" @click="emit('danger')"><i><GuideIcon name="help"/></i><span>{{ gText('发生异常或危险', 'Safety / Hazard Alert') }}<small>{{ gText('停止操作，联系人工', 'Stop immediately & contact support') }}</small></span><GuideIcon name="next"/></button>
        <button class="ling-row" @click="emit('ask','')"><i><GuideIcon name="chat"/></i><span>{{ gText('说不清楚，问小灵', 'Unsure? Ask Ling') }}</span><GuideIcon name="next"/></button>
      </template>
    </div>
    <div v-if="category==='use' && (care.length || services.length)" class="ling-list">
      <button class="ling-row" :disabled="busy" @click="emit('open-care')">
        <i><GuideIcon name="tool"/></i><span><b>{{ gText('日常保养', 'Daily Care') }}</b><small>{{ [...care,...services].slice(0,3).map(t=>t.title).join(gText('、', ', ')) }}</small></span><GuideIcon name="next"/>
      </button>
    </div>
    <template v-if="category === 'install' && professional">
      <p class="ling-tip">{{ professional.prerequisite || professional.summary }}</p>
      <button v-if="delivered" class="ling-link" @click="emit('open-target',professional.item_id,0)">{{ gText('已安装，去核对交付', 'Installed — verify handover') }}</button>
    </template>
    <template v-if="category === 'use' && lookup">
      <h2>{{ gText('耗材与提示', 'Parts & Indicators') }}</h2>
      <div class="ling-list">
        <button class="ling-row" @click="emit('shortcut','lookup')"><GuideIcon name="filter"/><span>{{ lookup.title }}</span><GuideIcon name="next"/></button>
        <button class="ling-row" @click="emit('shortcut','box')"><GuideIcon name="box"/><span>{{ gText('核对手里的包装', 'Check Box Marking') }}</span><GuideIcon name="next"/></button>
        <button class="ling-row" @click="emit('shortcut','light')"><GuideIcon name="bulb"/><span>{{ gText('换过了，提示还亮', 'Replaced, Light Still On') }}</span><GuideIcon name="next"/></button>
      </div>
    </template>
    <button v-if="category === 'fault'" class="ling-link" @click="emit('contact')">{{ gText('直接找店铺', 'Contact Store') }}</button>
  </section>
</template>
<script setup lang="ts">
import { computed } from 'vue'
import GuideInput from './GuideInput.vue'
import GuideIcon from './GuideIcon.vue'
import GuideMark from './GuideMark.vue'
import { viewTitle, categoryNames, getCategoryName, type GuideCategory, type SharedTaskSnapshot } from './taskRunnerModel'
import { gText, isGuideEn } from './guideI18n'
import { usePanelPictures } from './usePanelPictures'
const props = defineProps<{ snapshot: SharedTaskSnapshot; category?: GuideCategory; showCare?: boolean; busy?: boolean; examples: string[] }>()
const emit = defineEmits<{
  'open-care': []
  'open-category': [category: GuideCategory]
  'open-target': [id: string, index: number]
  'shortcut': [type: 'lookup' | 'box' | 'light']
  'contact': []
  'ask': [text: string]
  'photo': []
  'danger': []
}>()
const icons = { action: 'task', diagram: 'zoom', reference: 'guide', professional: 'tool', checklist: 'box', diagnose: 'signal' } as const
const headings = computed(() => ({
  install: gText('安装教程', 'Installation'),
  use: gText('你想做什么？', 'What do you need?'),
  manual: gText('产品说明书', 'Product Manual'),
  fault: gText('现在看到什么现象？', 'What issue do you see?'),
}))
const targets = computed(() => props.snapshot.directory?.targets || [])
const lookup = computed(() => props.snapshot.lookup?.panels?.length && props.snapshot.lookup.state !== 'unavailable' ? props.snapshot.lookup : null)
const chapters = computed(() => (Object.keys(categoryNames) as GuideCategory[]).filter(key => targets.value.some(t => t.category === key)))
const names = computed(() => targets.value.filter(t => t.category === props.category))
const professional = computed(() => {
  const options = names.value.filter(t => t.kind === 'professional')
  // 多个交付对象需要买家自己选择，不能用第一项的条件和后续教程代表整款。
  return options.length === 1 ? options[0] : undefined
})
const delivered = computed(() => targets.value.find(t => t.item_id === professional.value?.related_id && t.category === 'use'))
const diagram = computed(() => names.value.find(t => t.kind === 'diagram'))
const art = computed(() => diagram.value?.photo_url || diagram.value?.steps[0]?.photo_url)
const { image } = usePanelPictures(() => art.value ? [{ photo_url: art.value }] : [], false)
const services = computed(() => names.value.filter(t => props.category === 'use' && t.kind === 'professional'))
const care = computed(() => names.value.filter(t => props.category==='use' && t.kind==='action' && t.guidance?.care==='personal'))
const rows = computed(() => names.value.filter(t => !care.value.includes(t) && !services.value.includes(t) && !(props.category === 'install' && t === professional.value && names.value.some(other => other.related_id === t.item_id)))
  .flatMap(t => t.kind === 'diagram' ? t.steps.map((part, index) => ({ target: t, index, title: part.title, sub: part.location || '' }))
    : [{ target: t, index: 0, title: t.title, sub: t.summary }]))
const subtitle = computed(() => ({
  install: professional.value
    ? gText('请按实际收到的物品，选择对应的安装方式。', 'Choose the setup method matching what you received.')
    : gText('先核对安装对象和适用条件。', 'Verify the item and prerequisites first.'),
  use: props.snapshot.model_code + gText(' · 使用与保养', ' · Usage & Care'),
  manual: [
    props.snapshot.directory?.brand,
    props.snapshot.model_code,
    isGuideEn.value ? 'v' + props.snapshot.release_no : '第 ' + props.snapshot.release_no + ' 版',
  ].filter(Boolean).join(' · '),
  fault: gText('先看实际情况，不确定也可以继续。', 'Check the symptom first — unsure is OK.'),
}[props.category || 'manual']))
function description(category: GuideCategory) {
  if (category === 'fault') return gText('按现象找原因', 'By symptom')
  const group = targets.value.filter(t => t.category === category)
  if (category === 'manual') return group.some(t => t.kind === 'diagram') ? gText('查部件与图解', 'Parts & diagram') : gText('查看产品说明', 'Specs & notes')
  if (category === 'install') return group.some(t => t.kind === 'checklist') ? gText('开箱与安装准备', 'Unbox & setup') : gText('查看安装方法', 'Setup steps')
  if (isGuideEn.value) return 'Daily care'
  const titles = group.slice(0, 2).map(t => t.title).join('与')
  return titles.length <= 7 ? titles : '操作与日常使用'
}
</script>
<style scoped src="./ling.css"></style>
<style scoped>
.home-menu { gap:11px; }
.care article .ling-link { justify-self:start; }
.chapters { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:10px; }
.chapter { display:flex; justify-content:space-between; align-items:center; padding:14px 13px; gap:6px; border:1px solid var(--border); background:white; border-radius:12px; text-align:left; min-height:91px; }
.chapter:only-child { grid-column:1 / -1; }
.chapter span { display:flex; flex-direction:column; gap:6px; min-width:0; }
.chapter b { font-size:15px; letter-spacing:0; font-weight:650; overflow-wrap:break-word; word-break:normal; line-height:1.25; }
.chapter small { line-height:1.4; font-size:12px; }
.chapter:hover,.ling-chip:hover { border-color:var(--blue); }
.quick { display:flex; align-items:center; gap:4px 13px; flex-wrap:wrap; }
.quick button { display:flex; gap:5px; align-items:center; color:var(--sub); font-size:12px; min-height:29px; }
.quick button:hover,.ling-end { color:var(--blue); }
@container (max-width:355px) { .chapter { padding:11px 9px; gap:3px; min-height:81px; } .chapter b { font-size:15px; } .chapter svg { width:32px; } .chapter small {font-size:11px;} .chapters {gap:8px;} .quick {gap:4px 10px;} }
</style>
