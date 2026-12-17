<template>
  <footer class="pt-5 pb-7 px-3 text-center text-[11px] text-slate-400 leading-relaxed space-y-2">
    <div class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-slate-200/60 text-slate-500 text-[10px] font-medium">
      <ShieldCheck class="w-3 h-3 text-emerald-600 shrink-0" />
      <span>
        {{
          store.lang === 'zh'
            ? '官方认证自助安装与配件直补通道'
            : store.lang === 'de'
              ? 'Autorisierter Hersteller-Service & Ersatzteilhilfe'
              : 'Authorized Brand Setup & Direct Parts Support'
        }}
      </span>
    </div>
    <p class="max-w-[360px] mx-auto">{{ legalLine }}</p>
    <!-- Strictly hidden for retail buyers; shown only in explicit ?demo=1 or ?preview=1 mode -->
    <div v-if="store.demoFixturesEnabled && !store.isAmazonPure" class="pt-0.5">
      <router-link to="/demo" class="text-[10px] font-mono text-slate-400 hover:text-slate-600 underline underline-offset-2">
        Demo &amp; Merchant Hub
      </router-link>
    </div>
  </footer>
</template>

<script setup lang="ts">
import { ShieldCheck } from 'lucide-vue-next'
import { computed } from 'vue'
import { useGuideStore } from '../stores/useGuideStore'

const store = useGuideStore()

const effectivePreset = computed<'water' | 'mech' | 'general' | 'custom'>(() => {
  const preset = store.product?.safety_notice_preset
  const custom = store.tText(store.product?.safety_notice_custom)
  if (preset === 'custom' && custom) return 'custom'
  if (preset === 'water' || preset === 'mech' || preset === 'general') return preset

  const tpl = (store.product?.template_type || '').toLowerCase()
  if (tpl.startsWith('water')) return 'water'
  if (tpl.startsWith('mech')) return 'mech'

  const hint = [
    store.product?.short_code || '',
    store.product?.model_code || '',
    store.tText(store.product?.product_name),
  ].join(' ')
  if (/(净水|净饮|滤芯|厨下|ro[-_\s]?\d|water|purifier|filter|咖啡|coffee|饮水)/i.test(hint)) {
    return 'water'
  }
  if (/(柴暖|驻车加热|柴油|油泵|heater|diesel|mech|mower|锂电|割草)/i.test(hint)) {
    return 'mech'
  }
  return 'general'
})

const legalLine = computed(() => {
  const brand = store.tText(store.product?.brand_name) || (store.lang === 'zh' ? '品牌官方' : 'Official Brand')
  const preset = effectivePreset.value
  const custom = store.tText(store.product?.safety_notice_custom)

  if (store.lang === 'zh') {
    let body = '拆装设备接口或日常保养前请务必先断开电源与相关阀门，遇强电异常请立即停机。'
    if (preset === 'custom' && custom) {
      body = custom
    } else if (preset === 'water') {
      body = '拆装水路接口与更换滤芯前请务必先断电、关紧进水角阀，防止带压喷水或漏电风险。'
    } else if (preset === 'mech') {
      body = '拆装油路/管线前请务必先断电停机待机身冷却，严禁私自拆解锂电池或改装强电电路。'
    }
    return `本指南技术规范由【${brand}】官方核准提供 · ${body}`
  }
  if (store.lang === 'de') {
    return `Offizielle technische Anleitung von ${brand}. Vor Arbeiten an Anschlüssen Strom und Ventile trennen.`
  }
  if (preset === 'mech') {
    return `Official technical guide authorized by ${brand}. Disconnect power and allow unit to cool before servicing lines; never open battery packs.`
  }
  return `Official technical guide authorized by ${brand}. Always disconnect power and shut valves before servicing joints.`
})
</script>
