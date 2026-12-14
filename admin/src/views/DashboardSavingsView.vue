<template>
  <div class="space-y-6 max-w-6xl">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <div>
        <h1 class="text-xl font-bold text-zinc-900 tracking-tight">老板省钱三本账 & 自助拦截漏斗</h1>
        <p class="text-xs text-zinc-500 mt-0.5">
          所有净止损仅按客服确认或手机一键核销后的实绩入账 · 基准：单台退货损失 {{ dash?.currency }}
          {{ dash?.unit_return_loss_benchmark }}
          <span v-if="dash?.loss_confirmed_by">（{{ dash.loss_confirmed_by }}）</span>
        </p>
      </div>
      <div class="flex items-center gap-2">
        <n-button secondary size="small" @click="load">刷新账本</n-button>
        <n-button type="primary" size="small" @click="router.push('/vouchers')">
          去核销待审口令 ({{ dash?.pending_orders || 0 }})
        </n-button>
      </div>
    </div>

    <!-- Renewal Milestone Banner -->
    <div
      v-if="dash"
      class="rounded-2xl border p-4 flex items-center justify-between gap-3"
      :class="
        dash.milestone_ready_for_renewal
          ? 'bg-emerald-50 border-emerald-200 text-emerald-950'
          : 'bg-white border-stone-200 text-zinc-800'
      "
    >
      <div class="space-y-0.5">
        <div class="text-xs font-bold">
          {{
            dash.milestone_ready_for_renewal
              ? '试跑里程碑已达标（累计核实拦截 ≥ 5 单）：已赚回 ¥2,980 试跑费，可随时向老板汇报转正式年费！'
              : `距离“5单实证回本触发点”还差 ${Math.max(0, 5 - (dash.confirmed_intercept_orders + dash.confirmed_taught_orders))} 单已核实拦截订单`
          }}
        </div>
        <div class="text-[11px] opacity-75">
          AI 月度额度消耗：{{ dash.used_ai_count }} / {{ dash.monthly_ai_quota }} 次 · 累计大模型 API 成本：¥{{ (dash.ai_cost_fen_total / 100).toFixed(2) }}
        </div>
      </div>
      <div class="flex items-center gap-2">
        <n-tag :type="dash?.live_ai_configured ? 'success' : 'default'" size="small">
          {{ dash?.live_ai_configured ? '多模态 AI 已连接' : '离线规则兜底中 (.env 未配 Key)' }}
        </n-tag>
        <n-tag :type="dash.milestone_ready_for_renewal ? 'success' : 'warning'" size="small">
          {{ dash.plan_tier }}
        </n-tag>
      </div>
    </div>

    <!-- Top 4 KPI Cards -->
    <div v-if="dash" class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-white rounded-2xl border border-stone-200 p-5">
        <div class="text-xs font-medium text-zinc-500">已核实净止损金额</div>
        <div class="text-3xl font-black text-emerald-700 mt-2 font-mono tabular-nums">
          {{ dash.currency === 'USD' ? '$' : '¥' }}{{ dash.confirmed_net_saved.toLocaleString() }}
        </div>
        <div class="text-[11px] text-zinc-400 mt-1">扣除补发小件成本后净利</div>
      </div>

      <div class="bg-white rounded-2xl border border-stone-200 p-5">
        <div class="text-xs font-medium text-zinc-500">发小件拦下整机退货</div>
        <div class="text-3xl font-black text-zinc-900 mt-2 font-mono tabular-nums">
          {{ dash.confirmed_intercept_orders }} <span class="text-sm font-medium text-zinc-500">单</span>
        </div>
        <div class="text-[11px] text-zinc-400 mt-1">顾客未退货，换寄小件结案</div>
      </div>

      <div class="bg-white rounded-2xl border border-stone-200 p-5">
        <div class="text-xs font-medium text-zinc-500">零配件纯教学自修好</div>
        <div class="text-3xl font-black text-blue-700 mt-2 font-mono tabular-nums">
          {{ dash.confirmed_taught_orders }} <span class="text-sm font-medium text-zinc-500">单</span>
        </div>
        <div class="text-[11px] text-zinc-400 mt-1">零邮费+零配件纯省退货损失</div>
      </div>

      <div class="bg-white rounded-2xl border border-stone-200 p-5">
        <div class="text-xs font-medium text-zinc-500">待客服核销口令</div>
        <div class="text-3xl font-black text-amber-600 mt-2 font-mono tabular-nums">
          {{ dash.pending_orders }} <span class="text-sm font-medium text-zinc-500">单</span>
        </div>
        <div class="text-[11px] text-zinc-400 mt-1">7 天内可审定或修改结论</div>
      </div>
    </div>

    <!-- Self-Serve Funnel & Leaderboard Grid -->
    <div v-if="dash" class="grid grid-cols-1 lg:grid-cols-2 gap-5">
      <!-- Funnel Card -->
      <div class="bg-white rounded-2xl border border-stone-200 p-5 space-y-4">
        <div class="flex items-center justify-between">
          <h2 class="text-sm font-bold text-zinc-900">终端扫码分流与 0-Token FAQ 拦截</h2>
          <span class="text-[11px] font-mono text-zinc-400">REAL TELEMETRY</span>
        </div>

        <div class="space-y-3 text-xs">
          <div class="flex items-center justify-between py-2 border-b border-stone-100">
            <span class="text-zinc-600">机身二维码扫码 UV</span>
            <span class="font-mono font-bold text-zinc-900 tabular-nums">{{ dash.uv_scanned }}</span>
          </div>
          <div class="flex items-center justify-between py-2 border-b border-stone-100">
            <span class="text-zinc-600">进入分步指引 / 故障排查会话</span>
            <span class="font-mono font-bold text-zinc-900 tabular-nums">{{ dash.uv_entered_guide }}</span>
          </div>
          <div class="flex items-center justify-between py-2 border-b border-stone-100">
            <span class="text-zinc-600">完成整套安装/自查（Self-Resolved）</span>
            <span class="font-mono font-bold text-emerald-700 tabular-nums">{{ dash.uv_self_taught_done }}</span>
          </div>
          <div class="flex items-center justify-between py-2 border-b border-stone-100">
            <span class="text-zinc-600">步内预设胶囊点击（0 大模型成本解答）</span>
            <span class="font-mono font-bold text-blue-700 tabular-nums">{{ dash.zero_token_chip_hits }} 次</span>
          </div>
          <div class="flex items-center justify-between py-2">
            <span class="text-zinc-600">原厂耗材 / 滤芯直购跳转点击</span>
            <span class="font-mono font-bold text-zinc-900 tabular-nums">{{ dash.consumable_reorder_clicks }} 次</span>
          </div>
        </div>
      </div>

      <!-- CS Staff Leaderboard -->
      <div class="bg-white rounded-2xl border border-stone-200 p-5 space-y-4">
        <div class="flex items-center justify-between">
          <h2 class="text-sm font-bold text-zinc-900">客服团队防退挽损龙虎榜</h2>
          <span class="text-[11px] font-mono text-zinc-400">CS ROI</span>
        </div>

        <div v-if="!dash.cs_leaderboard.length" class="py-8 text-center text-xs text-zinc-400">
          暂无已核销记录，前往「PC 客服核销台」确认第一笔口令即可生成排行榜。
        </div>
        <div v-else class="space-y-2.5">
          <div
            v-for="(row, idx) in dash.cs_leaderboard"
            :key="row.staff"
            class="flex items-center justify-between p-3 rounded-xl bg-stone-50 border border-stone-200/80 text-xs"
          >
            <div class="flex items-center gap-2.5">
              <span class="w-6 h-6 rounded-full bg-zinc-900 text-white font-mono text-[11px] font-bold flex items-center justify-center">
                {{ idx + 1 }}
              </span>
              <span class="font-semibold text-zinc-900">{{ row.staff }}</span>
            </div>
            <div class="flex items-center gap-4 font-mono tabular-nums">
              <span class="text-zinc-500">{{ row.confirmed_count }} 单</span>
              <span class="font-bold text-emerald-700">
                +{{ dash.currency === 'USD' ? '$' : '¥' }}{{ row.net_saved }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- R&D Quality Bottleneck Report -->
    <div v-if="dash" class="bg-white rounded-2xl border border-stone-200 p-5 space-y-3">
      <div class="flex items-center justify-between">
        <div>
          <h2 class="text-sm font-bold text-zinc-900">产线/研发缺陷反哺看板（卡点步骤 TOP 5）</h2>
          <p class="text-[11px] text-zinc-500">自动聚合买家拍照未通过与求助卡点，辅助优化下一批次结构防呆</p>
        </div>
      </div>

      <div v-if="!dash.top_bottlenecks.length" class="py-6 text-center text-xs text-zinc-400">
        暂未检测到高频卡点步骤
      </div>
      <div v-else class="divide-y divide-stone-100">
        <div
          v-for="b in dash.top_bottlenecks"
          :key="b.guide_id + b.step_id"
          class="py-3 flex items-center justify-between gap-4 text-xs"
        >
          <span class="font-medium text-zinc-800">{{ b.step_label }}</span>
          <div class="flex items-center gap-4 font-mono text-zinc-500 tabular-nums shrink-0">
            <span>浏览 {{ b.views }}</span>
            <span class="text-amber-700 font-semibold">卡点求助 {{ b.friction_hits }}</span>
            <span class="text-red-700 font-semibold">拍照驳回 {{ b.inspect_fails }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { NButton, NTag, useMessage } from 'naive-ui'
import { onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import type { DashboardResponse } from '../types'
import { apiGetDashboard } from '../utils/api'

const router = useRouter()
const message = useMessage()
const dash = ref<DashboardResponse | null>(null)

async function load() {
  try {
    dash.value = await apiGetDashboard()
  } catch (e: unknown) {
    message.error(e instanceof Error ? e.message : '加载账本失败')
  }
}

onMounted(load)
</script>
