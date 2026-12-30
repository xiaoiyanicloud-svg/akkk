<template>
  <section v-if="!category" class="ling-flow home-menu">
    <div v-if="chapters.length" class="chapters">
      <button v-for="entry in chapters" :key="entry" class="chapter" :disabled="busy" @click="emit('open-category',entry)">
        <span><b>{{ categoryNames[entry] }}</b><small>{{ description(entry) }}</small></span><GuideMark :category="entry"/>
      </button>
    </div>
    <GuideInput v-if="chapters.length || lookup" :model="snapshot.model_code" :busy="busy" :photo="!!lookup"
      :placeholder="examples[0] || '说说你遇到的情况'" @ask="emit('ask',$event)" @photo="emit('photo')">
      <div v-if="lookup" class="quick">
        <button @click="emit('shortcut','lookup')"><GuideIcon name="filter" :size="15"/>{{ lookup.title }}</button>
        <button @click="emit('shortcut','box')">核对外盒</button>
        <button @click="emit('shortcut','light')">换后仍亮</button>
      </div>
      <div v-else class="ling-buttons">
        <button v-for="text in examples.slice(0,3)" :key="text" class="ling-chip" @click="emit('ask',text)">{{ text }}</button>
      </div>
    </GuideInput>
    <p v-else class="ling-tip">当前入口暂无可用的指南，请向购买店铺核实。</p>
    <button v-if="!lookup" class="ling-link" @click="emit('contact')">遇到异常，联系店铺</button>
  </section>
  <section v-else-if="showCare && category==='use'" class="ling-flow care">
    <h1>保养前先分清位置</h1>
    <article v-for="entry in [...care,...services]" :key="entry.item_id" class="ling-box">
      <div class="ling-flex"><h2>{{ entry.title }}</h2>
        <small class="ling-end">● {{ entry.kind==='professional'?'专业人员处理':'可自行查看' }}</small>
      </div>
      <p class="ling-quote">{{ entry.prerequisite || entry.summary }}</p>
      <button class="ling-link" :disabled="busy" @click="emit('open-target',entry.item_id,0)">
        {{ entry.kind==='professional'?'核对服务要求':viewTitle(entry.title) }} <GuideIcon name="next" :size="16"/>
      </button>
    </article>
    <button class="ling-link" :disabled="busy" @click="emit('contact')">未列出的维护事项，请向店铺核实</button>
  </section>
  <section v-else class="ling-flow">
    <div class="ling-heading">
      <h1>{{ headings[category] }}</h1>
      <p>{{ subtitle }}</p>
    </div>
    <button v-if="diagram && image(art)" class="ling-box" :disabled="busy" @click="emit('open-target',diagram.item_id,0)">
      <span class="ling-flex"><b>{{ diagram.title }}</b><span class="ling-end">查看图解 ›</span></span>
      <span class="ling-figure"><img :src="image(art)" :alt="diagram.title"/></span>
    </button>
    <h2 v-if="category === 'use' && rows.length">日常使用</h2>
    <div v-if="rows.length || category === 'fault'" class="ling-list">
      <button v-for="(entry,index) in rows" :key="entry.target.item_id+':'+entry.index" class="ling-row" :disabled="busy"
        :class="{ featured:index === 0 && (category === 'install' || category === 'use') }"
        @click="emit('open-target',entry.target.item_id,entry.index)">
        <i><GuideIcon :name="icons[entry.target.kind]" :size="19"/></i>
        <span><b>{{ entry.title }}</b><small v-if="entry.sub && entry.sub!==entry.title">{{ entry.sub }}</small></span><GuideIcon :name="index===0 && category!=='manual' && category!=='fault' ? 'arrow':'next'"/>
      </button>
      <template v-if="category === 'fault'">
        <button class="ling-row" @click="emit('danger')"><i><GuideIcon name="help"/></i><span>发生异常或危险<small>停止操作，联系人工</small></span><GuideIcon name="next"/></button>
        <button class="ling-row" @click="emit('ask','')"><i><GuideIcon name="chat"/></i><span>说不清楚，问小灵</span><GuideIcon name="next"/></button>
      </template>
    </div>
    <div v-if="category==='use' && (care.length || services.length)" class="ling-list">
      <button class="ling-row" :disabled="busy" @click="emit('open-care')">
        <i><GuideIcon name="tool"/></i><span><b>日常保养</b><small>{{ [...care,...services].slice(0,3).map(t=>t.title).join('、') }}</small></span><GuideIcon name="next"/>
      </button>
    </div>
    <template v-if="category === 'install' && professional">
      <p class="ling-tip">{{ professional.prerequisite || professional.summary }}</p>
      <button v-if="delivered" class="ling-link" @click="emit('open-target',professional.item_id,0)">已安装，去核对交付</button>
    </template>
    <template v-if="category === 'use' && lookup">
      <h2>耗材与提示</h2>
      <div class="ling-list">
        <button class="ling-row" @click="emit('shortcut','lookup')"><GuideIcon name="filter"/><span>{{ lookup.title }}</span><GuideIcon name="next"/></button>
        <button class="ling-row" @click="emit('shortcut','box')"><GuideIcon name="box"/><span>核对手里的包装</span><GuideIcon name="next"/></button>
        <button class="ling-row" @click="emit('shortcut','light')"><GuideIcon name="bulb"/><span>换过了，提示还亮</span><GuideIcon name="next"/></button>
      </div>
    </template>
    <button v-if="category === 'fault'" class="ling-link" @click="emit('contact')">直接找店铺</button>
  </section>
</template>
<script setup lang="ts">
import { computed } from 'vue'
import GuideInput from './GuideInput.vue'
import GuideIcon from './GuideIcon.vue'
import GuideMark from './GuideMark.vue'
import { viewTitle, categoryNames, type GuideCategory, type SharedTaskSnapshot } from './taskRunnerModel'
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
const headings = { install: '安装教程', use: '你想做什么？', manual: '产品说明书', fault: '现在看到什么现象？' }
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
  install: professional.value ? '请按实际收到的物品，选择对应的安装方式。' : '先核对安装对象和适用条件。',
  use: props.snapshot.model_code + ' · 使用与保养',
  manual: [props.snapshot.directory?.brand, props.snapshot.model_code, '第 ' + props.snapshot.release_no + ' 版'].filter(Boolean).join(' · '),
  fault: '先看实际情况，不确定也可以继续。',
}[props.category || 'manual']))
function description(category: GuideCategory) {
  if (category === 'fault') return '按现象找原因'
  const group = targets.value.filter(t => t.category === category)
  if (category === 'manual') return group.some(t => t.kind === 'diagram') ? '查部件与图解' : '查看产品说明'
  if (category === 'install') return group.some(t => t.kind === 'checklist') ? '开箱与安装准备' : '查看安装方法'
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
.chapter span { display:flex; flex-direction:column; gap:6px; }
.chapter b { font-size:16px; letter-spacing:.2px; font-weight:650; }
.chapter small { line-height:1.4; font-size:12px; }
.chapter:hover,.ling-chip:hover { border-color:var(--blue); }
.quick { display:flex; align-items:center; gap:4px 13px; flex-wrap:wrap; }
.quick button { display:flex; gap:5px; align-items:center; color:var(--sub); font-size:12px; min-height:29px; }
.quick button:hover,.ling-end { color:var(--blue); }
@container (max-width:355px) { .chapter { padding:11px 9px; gap:3px; min-height:81px; } .chapter b { font-size:15px; } .chapter svg { width:32px; } .chapter small {font-size:11px;} .chapters {gap:8px;} .quick {gap:4px 10px;} }
</style>
