<template>
  <div class="ledger">
    <header class="topline">
      <h1>{{ loc.bi('省钱看板', 'Savings Ledger') }}</h1>
      <button class="toggle" :aria-expanded="reportOpen" @click="reportOpen = !reportOpen">
        {{ reportOpen ? loc.bi('返回经营记录', 'Back to Ledger') : loc.bi('筛选与报表', 'Filters & Reports') }} · {{ rangeOptions.find(r => r.value === selectedRange)?.label }}
      </button>
    </header>
    <template v-if="!reportOpen">
      <div v-if="loading" class="summary-card"><h2>{{ loc.bi('正在读取经营记录…', 'Loading ledger…') }}</h2></div>
      <div v-else-if="!dashboard" class="summary-card"><h2>{{ loc.bi('暂时无法读取经营记录', 'Unable to load ledger') }}　<button @click="fetchDashboard">{{ loc.bi('重试', 'Retry') }}</button></h2></div>
      <template v-else>
        <section class="summary-card">
          <h2>{{ loc.bi('按实际处理结果入账', 'Accounted by Actual Outcomes') }} <small v-if="selectedModelId"> · {{ selectedModelLabel }}</small></h2>
          <div class="ledger-row">
            <div><b>{{ loc.bi('补件处理', 'Parts Claims') }}</b><small>{{ loc.bi(`待核销 ${dashboard.pending_claims_count} 单。仅核销不会登记发货或拦退。`, `${dashboard.pending_claims_count} pending. Verification alone does not record shipment or interception.`) }}</small></div>
            <span class="state">{{ loc.bi(`已核销 ${dashboard.verified_claims_count} 单`, `${dashboard.verified_claims_count} verified`) }}</span>
          </div>
          <div class="ledger-row">
            <div><b>{{ loc.bi('退货结果', 'Return Outcomes') }}</b><small>{{ loc.bi(`确认拦截 ${dashboard.intercepted_return_count} 单，仍退货 ${stillReturnedCount} 单，自行解决未补件 ${dashboard.self_fixed_count} 单。`, `${dashboard.intercepted_return_count} intercepted, ${stillReturnedCount} returned, ${dashboard.self_fixed_count} self-fixed.`) }}<span v-if="dashboard.legacy_review_count">{{ loc.bi(`历史待复核 ${dashboard.legacy_review_count} 单。`, ` ${dashboard.legacy_review_count} legacy pending review.`) }}</span></small></div>
            <span class="state">{{ loc.bi(`待核 ${dashboard.unconfirmed_count} 单`, `${dashboard.unconfirmed_count} unconfirmed`) }}</span>
          </div>
          <div class="ledger-row">
            <div><b>{{ loc.bi('可确认的拦退收益', 'Verified Return Savings') }}</b><small>{{ loc.bi('不把核销、自报、浏览或失联折算为拦退。', 'Does not count views, self-reports, or verification alone as savings.') }}</small></div>
            <span>{{ money(dashboard.verified_claims_saved) }}</span>
          </div>
          <div class="ledger-row">
            <div><b>{{ loc.bi('实际成本与净额', 'Actual Cost & Net') }}</b><small>{{ hardNetSaved == null ? loc.bi('费用或结果尚未核实，暂不报净额。', 'Costs or outcomes unverified — net hidden.') : loc.bi('已扣除实际配件成本 ' + money(totalSpareCost) + '。', 'After deducting part cost ' + money(totalSpareCost) + '.') }}</small></div>
            <span>{{ money(hardNetSaved) }}</span>
          </div>
        </section>
        <ClaimLedger v-if="auth.isOwner" :key="JSON.stringify([selectedModelId,selectedRange])"
          :range="selectedRange" :model="selectedModelId" :currency="auth.merchant?.currency || ''" />
        <section class="summary-card">
          <h2>{{ loc.bi('试点记录', 'Pilot Record') }}</h2>
          <div class="pilot">
            <p>{{ loc.bi(`客服发出、买家打开、得到答案和实际接手分开观察。${milestoneSummaryText}。`, `Sent, opened, answered, and escalated tracked separately. ${milestoneSummaryText}`) }}</p>
            <div>
              <button @click="router.push({path:'/',query:{status:'ALL', model_id:selectedModelId || undefined}})">{{ loc.bi('看工单队列', 'View Claims') }}</button>
              <button @click="router.push({path:'/guides',query:{product:selectedModelId || undefined}})">{{ loc.bi('查看产品', 'View Product') }}</button>
            </div>
          </div>
        </section>
      </template>
    </template>
    <div v-else class="space-y-2.5 min-[600px]:space-y-4">
    <!-- Mobile Top Context Bar Actions (< 600px only: Refresh + Export CSV icons) -->
    <Teleport v-if="contextTargetReady" to="#ak-context-actions">
      <div class="flex min-[600px]:hidden items-center gap-1.5 min-w-0">
        <button
          type="button"
          :disabled="loading"
          :aria-label="loc.bi('刷新看板', 'Refresh')"
          :title="loc.bi('刷新看板', 'Refresh')"
          class="w-8 h-8 rounded-[8px] border border-[#ECEEF2] bg-white active:bg-[#F4F5F7] disabled:opacity-50 text-[#1D2129] inline-flex items-center justify-center transition cursor-pointer shrink-0"
          @click="fetchDashboard"
        >
          <RefreshCw class="w-4 h-4" :class="{ 'animate-spin': loading }" />
        </button>
        <button
          type="button"
          :disabled="exportLoading"
          :aria-label="loc.bi('导出对账 CSV', 'Export CSV')"
          :title="loc.bi('导出对账 CSV', 'Export CSV')"
          class="w-8 h-8 rounded-[8px] border border-[#ECEEF2] bg-white active:bg-[#F4F5F7] disabled:opacity-50 text-[#1D2129] inline-flex items-center justify-center transition cursor-pointer shrink-0"
          @click="handleExportCsv"
        >
          <Download class="w-4 h-4" />
        </button>
      </div>
    </Teleport>

    <!-- Mobile Minimalist 36px Filter Strip (< 600px, no white card wrapper, single-arrow .ak-select) -->
    <div class="flex min-[600px]:hidden items-center justify-between gap-2 h-9">
      <div
        class="inline-flex items-center bg-[#EAECEF] p-0.5 rounded-[8px] text-[12px] shrink-0"
        role="group"
        :aria-label="loc.bi('统计时间范围', 'Time range')"
      >
        <button
          v-for="opt in rangeOptions"
          :key="opt.value"
          type="button"
          class="h-7 px-2.5 rounded-[6px] text-[12px] transition cursor-pointer whitespace-nowrap"
          :class="selectedRange === opt.value
            ? 'bg-white text-[#1D2129] font-semibold'
            : 'text-[#4E5969] font-medium'"
          @click="changeRange(opt.value)"
        >
          {{ opt.shortLabel }}
        </button>
      </div>

      <div class="relative flex items-center flex-1 min-w-0 max-w-[144px] h-8 rounded-[8px] bg-white border border-[#E5E6EB] focus-within:border-[#2563EB] transition">
        <span class="flex-1 min-w-0 truncate whitespace-nowrap pl-2.5 pr-6 text-[12px] font-medium text-[#1D2129] pointer-events-none select-none">
          {{ selectedModelLabel }}
        </span>
        <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2 top-1/2 -translate-y-1/2" />
        <select
          v-model="selectedModelId"
          :aria-label="loc.bi('按机型筛选看板', 'Filter by model')"
          class="ak-select opacity-0 absolute inset-0 w-full h-full cursor-pointer"
          @change="fetchDashboard"
        >
          <option value="">{{ loc.bi('全部机型', 'All Models') }}</option>
          <option v-for="m in modelOptions" :key="m.id" :value="m.id">
            {{ m.code }} · {{ m.name }}
          </option>
        </select>
      </div>
    </div>

    <!-- Desktop & Half-Screen Top Filter & Action Bar (>= 600px) -->
    <section class="hidden min-[600px]:flex ak-panel px-4 sm:px-5 py-3 flex-row flex-wrap items-center justify-between gap-2.5">
      <!-- Left: Time Range Pills + Single-Arrow Model Filter -->
      <div class="flex flex-wrap items-center gap-2 min-w-0">
        <div
          class="inline-flex items-center bg-[#F4F5F7] p-0.5 rounded-[8px] border border-[#ECEEF2] shrink-0"
          role="group"
          :aria-label="loc.bi('统计时间范围', 'Time range')"
        >
          <button
            v-for="opt in rangeOptions"
            :key="opt.value"
            type="button"
            class="h-7 px-2.5 rounded-[6px] text-xs font-medium transition cursor-pointer whitespace-nowrap"
            :class="selectedRange === opt.value
              ? 'bg-white text-[#1D2129]'
              : 'text-[#86909C] hover:text-[#1D2129]'"
            @click="changeRange(opt.value)"
          >
            {{ opt.label }}
          </button>
        </div>

        <div class="relative flex items-center max-w-[210px] min-w-[130px] h-8.5 rounded-[8px] border border-[#ECEEF2] bg-white focus-within:border-[#2563EB] transition">
          <span class="flex-1 min-w-0 truncate whitespace-nowrap pl-2.5 pr-7 text-xs font-medium text-[#1D2129] pointer-events-none select-none">
            {{ selectedModelLabel }}
          </span>
          <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2 top-1/2 -translate-y-1/2" />
          <select
            v-model="selectedModelId"
            aria-label="按机型筛选看板"
            class="ak-select opacity-0 absolute inset-0 w-full h-full cursor-pointer"
            @change="fetchDashboard"
          >
            <option value="">全部机型</option>
            <option v-for="m in modelOptions" :key="m.id" :value="m.id">
              {{ m.code }} · {{ m.name }}
            </option>
          </select>
        </div>
      </div>

      <!-- Right: Refresh + Copy Boss Report + Push Weekly + Export CSV -->
      <div class="flex flex-wrap items-center gap-2 shrink-0">
        <button
          type="button"
          :disabled="loading"
          class="h-8.5 px-2.5 rounded-[8px] border border-[#ECEEF2] bg-white hover:bg-[#F9FAFB] disabled:opacity-50 text-xs font-medium text-[#374151] inline-flex items-center gap-1.5 transition cursor-pointer whitespace-nowrap"
          @click="fetchDashboard"
        >
          <RefreshCw class="w-3.5 h-3.5" :class="{ 'animate-spin': loading }" />
          <span>{{ loc.bi('刷新', 'Refresh') }}</span>
        </button>

        <button
          type="button"
          :disabled="!dashboard"
          class="h-8.5 px-3 rounded-[8px] border border-[#ECEEF2] bg-white hover:bg-[#F9FAFB] disabled:opacity-50 text-xs font-medium text-[#1D2129] inline-flex items-center gap-1.5 transition cursor-pointer whitespace-nowrap"
          @click="copyBossReport"
        >
          <Check v-if="copiedReport" class="w-3.5 h-3.5 text-[#059669]" />
          <Copy v-else class="w-3.5 h-3.5 text-[#86909C]" />
          <span>{{ copiedReport ? loc.bi('已复制战报', 'Copied') : loc.bi('复制老板战报', 'Copy Report') }}</span>
        </button>

        <button
          type="button"
          :disabled="!dashboard || pushingWeekly"
          :title="loc.bi('立即推送固定近 7 天全厂战报与续费里程碑提示到企微/飞书群（不受当前页面时间/机型筛选影响）', 'Send fixed 7-day summary to webhook group')"
          class="h-8.5 px-3 rounded-[8px] border border-[#BFDBFE] bg-[#EFF6FF] hover:bg-[#DBEAFE] disabled:opacity-50 text-xs font-semibold text-[#2563EB] inline-flex items-center gap-1.5 transition cursor-pointer whitespace-nowrap"
          @click="handlePushWeekly"
        >
          <Send class="w-3.5 h-3.5" />
          <span>{{ pushingWeekly ? loc.bi('推送中...', 'Sending...') : loc.bi('推送周报到群', 'Push Weekly') }}</span>
        </button>

        <button
          type="button"
          :disabled="exportLoading"
          :title="loc.bi('按当前时间与机型导出对账 CSV（UTF-8 BOM 格式）', 'Export filtered CSV ledger')"
          class="h-8.5 px-3.5 rounded-[8px] bg-[#14171F] hover:bg-[#1F2937] disabled:opacity-50 text-white text-xs font-medium inline-flex items-center gap-1.5 transition cursor-pointer whitespace-nowrap"
          @click="handleExportCsv"
        >
          <Download class="w-3.5 h-3.5" />
          <span>{{ exportLoading ? loc.bi('导出中...', 'Exporting...') : loc.bi('导出对账 CSV', 'Export CSV') }}</span>
        </button>
      </div>
    </section>

    <div v-if="loading && !dashboard" class="ak-panel p-10 text-center text-xs text-[#86909C]">
      {{ loc.bi('正在加载省钱账本数据...', 'Loading savings ledger...') }}
    </div>

    <template v-else-if="dashboard">
      <!-- ==================== MOBILE (< 600px) DOUYIN COMPASS / QIANNIU LAYOUT ==================== -->
      <!-- Module 1: Dark Authoritative Primary Hero Card (Single Dark Visual Anchor) -->
      <section class="min-[600px]:hidden bg-[#14171F] text-white rounded-[14px] p-4">
        <!-- Row 1: Title + Financial Badge + Inline Cost Ruler -->
        <div class="flex items-center justify-between gap-2">
          <div class="flex items-center gap-1.5 min-w-0">
            <span class="text-[12px] text-white/70 font-medium truncate">{{ loc.bi('可核实退货净额', 'Verified Net Savings') }}</span>
            <span class="text-[10px] text-emerald-300 bg-emerald-400/15 px-1.5 py-0.5 rounded font-medium shrink-0">
              {{ hardNetSaved == null ? loc.bi('待复核', 'Pending') : loc.bi('已核实', 'Verified') }}
            </span>
          </div>

          <div v-if="auth.isOwner" class="shrink-0">
            <button
              v-if="!selectedModelId && !editingCost"
              type="button"
              class="h-6 px-2 rounded-full bg-white/10 active:bg-white/15 text-[11px] text-white/90 inline-flex items-center gap-1 cursor-pointer whitespace-nowrap"
              @click="startEditCost"
            >
              <span>{{ loc.bi('退损', 'Loss') }}</span>
              <span class="ak-num font-semibold">{{ currencySymbol }}{{ formatNumber(dashboard.unit_save_cost) }}</span>
              <Pencil class="w-2.5 h-2.5 text-white/70" />
            </button>

            <form
              v-else-if="!selectedModelId && editingCost"
              class="flex items-center gap-1 bg-white/10 rounded-full px-2 py-0.5"
              @submit.prevent="saveCost"
            >
              <span class="text-[11px] text-white/75">{{ currencySymbol }}</span>
              <input
                v-model.number="costInput"
                type="number"
                min="1"
                step="1"
                class="ak-num w-14 h-5 px-1 rounded bg-white/15 text-[12px] font-semibold text-white focus:outline-none"
              />
              <button
                type="submit"
                :disabled="savingCost"
                class="px-1.5 h-5 rounded-full bg-white text-[#14171F] text-[10px] font-semibold cursor-pointer"
              >
                {{ savingCost ? '..' : '存' }}
              </button>
              <button
                type="button"
                class="px-1 h-5 text-[10px] text-white/60 cursor-pointer"
                @click="editingCost = false"
              >
                ×
              </button>
            </form>

            <button
              v-else
              type="button"
              class="h-6 px-2 rounded-full bg-white/10 active:bg-white/15 text-[11px] text-white/90 inline-flex items-center gap-1 cursor-pointer whitespace-nowrap"
              @click="goToProductSettings(selectedModelId)"
            >
              <span>{{ loc.bi('退损', 'Loss') }}</span>
              <span class="ak-num font-semibold">{{ currencySymbol }}{{ formatNumber(dashboard.unit_save_cost) }}</span>
              <span class="text-white/60">· 改</span>
            </button>
          </div>
        </div>

        <!-- Row 2: Oversized Net Saved Number + Collapsible Accounting Detail Toggle -->
        <div class="mt-2 flex items-baseline justify-between gap-2">
          <div class="ak-num text-[34px] font-bold leading-none text-white whitespace-nowrap">
            {{ money(hardNetSaved) }}
          </div>

          <button
            type="button"
            class="text-[11px] text-white/60 active:text-white inline-flex items-center gap-0.5 cursor-pointer shrink-0"
            @click="showFormulaDetail = !showFormulaDetail"
          >
            <span>{{ loc.bi('核算明细', 'Formula') }}</span>
            <ChevronDown
              class="w-3 h-3 transition-transform duration-150"
              :class="showFormulaDetail ? 'rotate-180 text-white' : ''"
            />
          </button>
        </div>

        <!-- Progressive Disclosure Formula Drawer (Default Collapsed) -->
        <div
          v-if="showFormulaDetail"
          class="mt-2.5 px-2.5 py-2 rounded-[8px] bg-white/[0.08] text-[11px] text-white/80 ak-num leading-relaxed space-y-1"
        >
          <div>
            公式：有效拦截 {{ dashboard.intercepted_return_count }} 单（退损 {{ money(dashboard.verified_claims_saved) }}）
            − 配件成本 {{ money(totalSpareCost) }}
            = {{ money(hardNetSaved) }}
          </div>
          <div v-if="stillReturnedCount > 0" class="text-white/60">
            最终仍退货 {{ stillReturnedCount }} 单，保留已发生的费用
          </div>
        </div>

        <p class="mt-2 mb-0 text-xs text-white/80">{{ reviewNote }}</p>
        <!-- Row 3: 3-Column Sub-Metrics (Absorbs Self-Solved Count cleanly) -->
        <div class="mt-3.5 pt-3 border-t border-white/10 grid grid-cols-3 divide-x divide-white/10">
          <div class="pr-2 min-w-0">
            <div class="text-[11px] text-white/55 truncate">{{ loc.bi('有效拦截', 'Saved Returns') }}</div>
            <div class="mt-0.5 ak-num text-[14px] font-semibold text-white whitespace-nowrap">
              {{ dashboard.intercepted_return_count }} {{ loc.bi('单', '') }}
            </div>
          </div>
          <div class="px-2.5 min-w-0">
            <div class="text-[11px] text-white/55 truncate">{{ loc.bi('配件成本', 'Part Cost') }}</div>
            <div class="mt-0.5 ak-num text-[14px] font-semibold text-white whitespace-nowrap">
              {{ money(totalSpareCost) }}
            </div>
          </div>
          <div class="pl-2.5 min-w-0">
            <div class="flex items-center gap-1 text-[11px] text-white/55 min-w-0">
              <span class="truncate">{{ loc.bi('自报解决', 'Self-Solved') }}</span>
              <span class="text-[9px] text-white/40 shrink-0">{{ loc.bi('独立', 'Sep.') }}</span>
            </div>
            <div class="mt-0.5 ak-num text-[14px] font-semibold text-white whitespace-nowrap">
              {{ formatNumber(dashboard.fault_solved_count) }}{{ loc.bi(' 次', '') }}
            </div>
          </div>
        </div>

        <!-- Row 4: Action Strip -->
        <div class="mt-3 pt-2.5 border-t border-white/10 flex items-center gap-2">
          <button
            type="button"
            :disabled="!dashboard"
            class="flex-1 h-8.5 rounded-[8px] bg-white/10 active:bg-white/15 disabled:opacity-50 text-white text-[12px] font-medium inline-flex items-center justify-center gap-1.5 transition cursor-pointer whitespace-nowrap"
            @click="copyBossReport"
          >
            <Check v-if="copiedReport" class="w-3.5 h-3.5 text-emerald-300" />
            <Copy v-else class="w-3.5 h-3.5 text-white/80" />
            <span>{{ copiedReport ? loc.bi('已复制战报', 'Copied') : loc.bi('复制战报', 'Copy Report') }}</span>
          </button>

          <button
            type="button"
            :disabled="!dashboard || pushingWeekly"
            class="flex-1 h-8.5 rounded-[8px] bg-white active:bg-white/90 disabled:opacity-50 text-[#14171F] text-[12px] font-semibold inline-flex items-center justify-center gap-1.5 transition cursor-pointer whitespace-nowrap"
            @click="handlePushWeekly"
          >
            <Send class="w-3.5 h-3.5" />
            <span>{{ pushingWeekly ? loc.bi('推送中...', 'Sending...') : loc.bi('推周报到群', 'Push Weekly') }}</span>
          </button>
        </div>
      </section>

      <!-- Module 2: Mobile Pilot Milestone Thin Strip -->
      <section class="min-[600px]:hidden bg-white rounded-[12px] border border-[#ECEEF2] px-3.5 py-2.5">
        <div class="flex items-center justify-between gap-2">
          <span class="text-[12px] font-semibold text-[#1D2129]">{{ loc.bi('全店累计拦截', 'Pilot Saved Returns') }}</span>
          <span class="ak-num text-[12px] font-semibold text-[#1D2129] whitespace-nowrap">
            {{ milestoneEffective }} / {{ milestoneMax }}{{ loc.bi(' 单', '') }}
          </span>
        </div>
        <div class="mt-1.5 relative h-[4px] w-full rounded-full bg-[#ECEEF2] overflow-hidden">
          <div
            class="h-full rounded-full transition-all duration-300"
            :class="milestoneBarClass"
            :style="{ width: `${milestoneProgressPct}%` }"
          />
          <span
            title="5 单人工复核门槛"
            class="absolute top-0 bottom-0 left-1/2 w-[1.5px] bg-white/90"
          />
        </div>
        <div class="mt-1.5 text-[11px] text-[#86909C] truncate">
          {{ milestoneCompactCaption }}
        </div>
      </section>

      <!-- Module 3: Mobile Business Conversion Overview (Unified 2x2 Hairline Matrix, Zero Floating Shadow Tiles) -->
      <section class="min-[600px]:hidden pt-0.5">
        <h2 class="text-[12px] font-semibold text-[#86909C] px-0.5 mb-1.5 m-0">{{ loc.bi('经营转化概览', 'Conversion Overview') }}</h2>
        <div class="bg-white rounded-[12px] border border-[#ECEEF2] grid grid-cols-2 overflow-hidden">
          <!-- Cell 1: UV -->
          <div class="px-3.5 py-3 border-b border-r border-[#F2F3F5] min-w-0">
            <div class="text-[11px] text-[#86909C] truncate">{{ loc.bi('扫码独立设备', 'Unique Devices') }}</div>
            <div class="mt-1 ak-num text-[22px] font-bold text-[#1D2129] leading-tight whitespace-nowrap">
              {{ formatNumber(uvScanCount) }}
            </div>
            <div class="mt-0.5 ak-num text-[11px] text-[#86909C] truncate">
              {{ loc.bi(`累计 ${formatNumber(dashboard.scan_count)} 次`, `${formatNumber(dashboard.scan_count)} scans`) }}
            </div>
          </div>

          <!-- Cell 2: Install Rate -->
          <div class="px-3.5 py-3 border-b border-[#F2F3F5] min-w-0">
            <div class="text-[11px] text-[#86909C] truncate">{{ loc.bi('装机完工率', 'Setup Completion') }}</div>
            <div class="mt-1 ak-num text-[22px] font-bold text-[#1D2129] leading-tight whitespace-nowrap">
              {{ formatPct(funnelData.scan_to_install_rate) }}
            </div>
            <div class="mt-0.5 ak-num text-[11px] text-[#86909C] truncate">
              {{ loc.bi(`完工 ${formatNumber(dashboard.install_done_count)} 次`, `${formatNumber(dashboard.install_done_count)} done`) }}
            </div>
          </div>

          <!-- Cell 3: Verified Claims + Pending Drill-Down -->
          <div class="px-3.5 py-3 border-r border-[#F2F3F5] min-w-0">
            <div class="text-[11px] text-[#86909C] truncate">{{ loc.bi('已核销补件', 'Verified Claims') }}</div>
            <div class="mt-1 ak-num text-[22px] font-bold text-[#1D2129] leading-tight whitespace-nowrap">
              {{ formatNumber(dashboard.verified_claims_count) }}
            </div>
            <div class="mt-0.5 text-[11px] truncate">
              <button
                v-if="dashboard.pending_claims_count > 0"
                type="button"
                class="ak-num font-medium text-[#2563EB] active:opacity-75 inline-flex items-center gap-0.5 cursor-pointer"
                @click="goToPendingClaims"
              >
                <span>{{ loc.bi(`待核销 ${dashboard.pending_claims_count} 单`, `${dashboard.pending_claims_count} pending`) }}</span>
                <ChevronRight class="w-3 h-3" />
              </button>
              <span v-else class="ak-num text-[#86909C]">{{ loc.bi('待核销 0 单', '0 pending') }}</span>
            </div>
          </div>

          <!-- Cell 4: Consumable Reorder -->
          <div class="px-3.5 py-3 min-w-0">
            <div class="text-[11px] text-[#86909C] truncate">{{ loc.bi('耗材复购点击', 'Reorder Clicks') }}</div>
            <div class="mt-1 ak-num text-[22px] font-bold text-[#1D2129] leading-tight whitespace-nowrap">
              {{ formatNumber(dashboard.reorder_click_count) }}
            </div>
            <div class="mt-0.5 text-[11px] text-[#86909C] truncate">
              {{ dashboard.merchant.cross_border_mode ? loc.bi('跨境已隐藏', 'Hidden (Cross-border)') : loc.bi('原厂引流', 'Direct store') }}
            </div>
          </div>
        </div>
      </section>

      <!-- ==================== DESKTOP & HALF-SCREEN (>= 600px) PRESERVED HORIZONTAL GRID ==================== -->
      <!-- 1. Tier 1: Core Financial Net Savings Hero Card (>= 600px) -->
      <section class="hidden min-[600px]:block ak-panel overflow-hidden">
        <div class="px-6 py-5 space-y-3.5">
          <div class="flex flex-wrap items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              <span class="text-xs font-semibold text-[#1D2129]">{{ loc.bi('可核实退货净额', 'Verified Net Savings') }}</span>
              <span class="px-1.5 py-0.5 rounded-full bg-[#ECFDF5] text-[#059669] text-[10px] font-semibold whitespace-nowrap">
                {{ hardNetSaved == null ? loc.bi('待复核', 'Pending') : loc.bi('已核实', 'Verified') }}
              </span>
            </div>

            <!-- Model-aware unit return loss control -->
            <div v-if="auth.isOwner" class="shrink-0">
              <button
                v-if="!selectedModelId && !editingCost"
                type="button"
                class="h-7 px-2.5 rounded-[8px] border border-[#ECEEF2] bg-[#F9FAFB] hover:bg-[#F4F5F7] text-[11px] text-[#374151] inline-flex items-center gap-1 transition cursor-pointer whitespace-nowrap"
                @click="startEditCost"
              >
                <span class="text-[#86909C]">{{ loc.bi('单台退损', 'Unit Return Loss') }}</span>
                <span class="ak-num font-semibold text-[#1D2129]">
                  {{ currencySymbol }}{{ formatNumber(dashboard.unit_save_cost) }}
                </span>
                <Pencil class="w-3 h-3 text-[#86909C] ml-0.5" />
              </button>

              <form
                v-else-if="!selectedModelId && editingCost"
                class="flex items-center gap-1.5 bg-[#F9FAFB] px-2 py-0.5 rounded-[8px] border border-[#ECEEF2]"
                @submit.prevent="saveCost"
              >
                <span class="text-[11px] text-[#86909C]">{{ currencySymbol }}</span>
                <input
                  v-model.number="costInput"
                  type="number"
                  min="1"
                  step="1"
                  class="ak-num w-18 h-6 px-1.5 rounded border border-[#ECEEF2] bg-white text-xs font-semibold text-[#1D2129] focus:outline-none focus:border-[#2563EB]"
                />
                <button
                  type="submit"
                  :disabled="savingCost"
                  class="h-6 px-2 rounded bg-[#14171F] text-white text-[11px] font-medium cursor-pointer"
                >
                  {{ savingCost ? '...' : '保存' }}
                </button>
                <button
                  type="button"
                  class="h-6 px-1.5 text-[11px] text-[#86909C] hover:text-[#1D2129] cursor-pointer"
                  @click="editingCost = false"
                >
                  取消
                </button>
              </form>

              <button
                v-else
                type="button"
                class="h-7 px-2.5 rounded-[8px] border border-[#ECEEF2] bg-[#F9FAFB] hover:bg-[#F4F5F7] text-[11px] text-[#374151] inline-flex items-center gap-1 transition cursor-pointer whitespace-nowrap"
                @click="goToProductSettings(selectedModelId)"
              >
                <span class="text-[#86909C]">{{ loc.bi('当前机型单台退损', 'Model Return Loss') }}</span>
                <span class="ak-num font-semibold text-[#1D2129]">
                  {{ currencySymbol }}{{ formatNumber(dashboard.unit_save_cost) }}
                </span>
                <span class="text-[#2563EB] font-medium">{{ loc.bi('· 修改', '· Edit') }}</span>
              </button>
            </div>
          </div>

          <div class="ak-num text-[40px] font-bold tracking-tight text-[#1D2129] leading-none whitespace-nowrap">
            {{ money(hardNetSaved) }}
          </div>

          <p class="m-0 text-xs leading-5 text-[#4E5969]">{{ reviewNote }}</p>
          <div class="flex flex-wrap items-center justify-between gap-2 pt-0.5">
            <div class="flex flex-wrap items-center gap-1.5 text-[11px] text-[#4E5969] ak-num">
              <span class="px-2 py-0.5 rounded-md bg-[#F4F5F7] font-medium text-[#1D2129]">
                {{ loc.bi(`有效拦截 ${dashboard.intercepted_return_count} 单`, `${dashboard.intercepted_return_count} saved`) }}
              </span>
              <span class="px-2 py-0.5 rounded-md bg-[#F4F5F7] font-medium">
                {{ loc.bi(`配件成本 ${money(totalSpareCost)}`, `Part cost ${money(totalSpareCost)}`) }}
              </span>
            </div>

            <button
              type="button"
              class="inline-flex items-center gap-1 text-[11px] font-medium text-[#86909C] hover:text-[#1D2129] cursor-pointer whitespace-nowrap py-0.5"
              @click="showFormulaDetail = !showFormulaDetail"
            >
              <span>{{ loc.bi('核算明细', 'Formula') }}</span>
              <ChevronDown
                class="w-3.5 h-3.5 transition-transform duration-150"
                :class="showFormulaDetail ? 'rotate-180 text-[#1D2129]' : ''"
              />
            </button>
          </div>

          <div
            v-if="showFormulaDetail"
            class="ak-inset border border-[#ECEEF2] px-3 py-2.5 text-xs text-[#86909C] ak-num leading-relaxed space-y-1.5"
          >
            <div>
              公式：有效拦截
              <strong class="font-semibold text-[#1D2129]">{{ dashboard.intercepted_return_count }}</strong> 单（退损
              <strong class="font-semibold text-[#1D2129]">{{ money(dashboard.verified_claims_saved) }}</strong>）
              − 补发配件总成本
              <strong class="font-semibold text-[#1D2129]">{{ money(totalSpareCost) }}</strong>
              = <strong class="font-semibold text-[#059669]">{{ money(hardNetSaved) }}</strong>
            </div>
            <div v-if="stillReturnedCount > 0" class="text-[11px] text-[#4E5969]">
              最终仍退货 {{ stillReturnedCount }} 单，保留已发生的费用。
            </div>
          </div>
        </div>
      </section>

      <!-- 2. Tier 2: Horizontal 5-Card KPI Grid (>= 600px) -->
      <section class="hidden min-[600px]:grid grid-cols-2 lg:grid-cols-5 gap-3">
        <!-- Card 1: Self-Solved -->
        <div class="col-span-2 lg:col-span-1 ak-kpi-tile p-4 flex flex-col justify-between min-w-0">
          <div class="flex items-center justify-between gap-2">
            <span class="text-xs font-medium text-[#86909C] truncate">{{ loc.bi('自报解决', 'Self-Solved') }}</span>
            <button
              type="button"
              :aria-label="loc.bi('查看自报解决口径说明', 'View self-solved definition')"
              class="inline-flex items-center gap-0.5 text-[11px] text-[#86909C] hover:text-[#1D2129] cursor-pointer shrink-0"
              @click="showSelfSolveNote = !showSelfSolveNote"
            >
              <HelpCircle class="w-3.5 h-3.5" />
            </button>
          </div>

          <div class="mt-2 flex items-baseline gap-1.5">
            <span class="ak-num text-2xl font-bold text-[#1D2129] whitespace-nowrap">
              {{ formatNumber(dashboard.fault_solved_count) }}
            </span>
            <span class="text-xs font-medium text-[#86909C]">{{ loc.bi('人次', 'times') }}</span>
          </div>

          <div class="mt-1.5 ak-num text-[11px] text-[#86909C]">
            {{ loc.bi(`自报占比 ${formatPct(funnelData.fault_self_solve_rate)}`, `Share ${formatPct(funnelData.fault_self_solve_rate)}`) }}
          </div>

          <div
            v-if="showSelfSolveNote"
            class="mt-2.5 pt-2 border-t border-[#F2F3F5] text-[11px] text-[#86909C] leading-4 space-y-1"
          >
            <div>{{ loc.bi('买家主动确认解决后计一次。占比按自报人次除以自报人次与工单数之和计算。估算不进入退货净额。', 'Counted when buyer confirms resolved. Excluded from verified net savings.') }}</div>
            <div class="ak-num">
              {{ loc.bi('折算参考值：', 'Reference: ') }}{{ currencySymbol }}{{ formatNumber(dashboard.fault_solved_saved) }}
            </div>
          </div>
        </div>

        <!-- Card 2: UV -->
        <div class="ak-kpi-tile p-4 flex flex-col justify-between min-w-0">
          <div class="text-xs font-medium text-[#86909C] truncate">{{ loc.bi('扫码独立设备', 'Unique Devices') }}</div>
          <div class="mt-2 ak-num text-2xl font-bold text-[#1D2129] whitespace-nowrap">
            {{ formatNumber(uvScanCount) }}
          </div>
          <div class="mt-1.5 ak-num text-[11px] text-[#86909C] truncate">
            {{ loc.bi(`累计 ${formatNumber(dashboard.scan_count)} 次`, `${formatNumber(dashboard.scan_count)} scans`) }}
          </div>
        </div>

        <!-- Card 3: Install Completion Rate -->
        <div class="ak-kpi-tile p-4 flex flex-col justify-between min-w-0">
          <div class="text-xs font-medium text-[#86909C] truncate">{{ loc.bi('装机完工率', 'Setup Completion') }}</div>
          <div class="mt-2 ak-num text-2xl font-bold text-[#1D2129] whitespace-nowrap">
            {{ formatPct(funnelData.scan_to_install_rate) }}
          </div>
          <div class="mt-1.5 ak-num text-[11px] text-[#86909C] truncate">
            {{ loc.bi(`完工 ${formatNumber(dashboard.install_done_count)} 次`, `${formatNumber(dashboard.install_done_count)} done`) }}
          </div>
        </div>

        <!-- Card 4: Verified Claims -->
        <div class="ak-kpi-tile p-4 flex flex-col justify-between min-w-0">
          <div class="text-xs font-medium text-[#86909C] truncate">{{ loc.bi('已核销补件', 'Verified Claims') }}</div>
          <div class="mt-2 ak-num text-2xl font-bold text-[#1D2129] whitespace-nowrap">
            {{ formatNumber(dashboard.verified_claims_count) }}
          </div>
          <div class="mt-1.5 flex flex-wrap items-center gap-x-2 gap-y-0.5 text-[11px] ak-num">
            <span class="text-[#86909C]">
              {{ loc.bi(`已确认拦截 ${dashboard.intercepted_return_count} 单`, `${dashboard.intercepted_return_count} saved`) }}
            </span>
            <button
              v-if="dashboard.pending_claims_count > 0"
              type="button"
              class="font-medium text-[#2563EB] hover:underline cursor-pointer inline-flex items-center gap-0.5"
              @click="goToPendingClaims"
            >
              <span>{{ loc.bi(`${dashboard.pending_claims_count} 待核`, `${dashboard.pending_claims_count} pending`) }}</span>
              <ChevronRight class="w-3 h-3" />
            </button>
          </div>
        </div>

        <!-- Card 5: Reorder Clicks -->
        <div class="ak-kpi-tile p-4 flex flex-col justify-between min-w-0">
          <div class="text-xs font-medium text-[#86909C] truncate">{{ loc.bi('耗材复购点击', 'Reorder Clicks') }}</div>
          <div class="mt-2 ak-num text-2xl font-bold text-[#1D2129] whitespace-nowrap">
            {{ formatNumber(dashboard.reorder_click_count) }}
          </div>
          <div class="mt-1.5 text-[11px] text-[#86909C] truncate">
            {{ loc.bi('点击次数，不代表成交', 'Clicks only, not orders') }}
          </div>
        </div>
      </section>

      <!-- 3. Tier 3: Desktop Pilot Milestone Strip (>= 600px) -->
      <section class="hidden min-[600px]:block ak-panel overflow-hidden">
        <button
          type="button"
          class="w-full px-5 py-3 flex items-center justify-between gap-3 text-left hover:bg-[#F9FAFB]/80 transition cursor-pointer"
          @click="showMilestoneDetail = !showMilestoneDetail"
        >
          <div class="flex items-center gap-2 shrink-0">
            <span class="w-2 h-2 rounded-full shrink-0" :class="milestoneDotClass" />
            <span class="text-xs font-semibold text-[#1D2129]">{{ loc.bi('全店累计拦截', 'Pilot Saved Returns') }}</span>
          </div>

          <div class="flex-1 min-w-0 flex items-center gap-2.5">
            <div class="relative flex-1 h-1.5 rounded-full bg-[#ECEEF2] overflow-hidden">
              <div
                class="h-full rounded-full transition-all duration-300"
                :class="milestoneBarClass"
                :style="{ width: `${milestoneProgressPct}%` }"
              />
              <span
                :title="loc.bi('5 单人工复核门槛', '5-case review threshold')"
                class="absolute top-0 bottom-0 left-1/2 w-[1.5px] bg-white/90"
              />
            </div>
            <span class="ak-num text-xs font-semibold text-[#1D2129] whitespace-nowrap shrink-0">
              {{ milestoneEffective }} / {{ milestoneMax }}{{ loc.bi(' 单', '') }}
            </span>
          </div>

          <ChevronDown
            class="w-4 h-4 text-[#86909C] shrink-0 transition-transform duration-150"
            :class="showMilestoneDetail ? 'rotate-180 text-[#1D2129]' : ''"
          />
        </button>

        <div
          v-if="showMilestoneDetail"
          class="px-5 pb-3 pt-1 border-t border-[#F2F3F5] bg-[#F9FAFB] text-[11px] text-[#86909C] leading-5"
        >
          {{ milestoneSummaryText }}
        </div>
      </section>

      <!-- Module 4: Top 5 Faults & CS Leaderboard / Reorder -->
      <section class="grid grid-cols-1 lg:grid-cols-5 gap-2.5 min-[600px]:gap-4 items-stretch">
        <!-- Left (60%): Top 5 Faults with Direct Guide Drill-Down -->
        <div class="lg:col-span-3 ak-panel h-full overflow-hidden flex flex-col">
          <div class="px-3.5 min-[600px]:px-5 py-3 border-b border-[#F2F3F5] flex flex-wrap items-center justify-between gap-2">
            <h2 class="text-[13px] font-semibold text-[#1D2129] m-0">{{ loc.bi('高频报错 Top 5', 'Top 5 Issues') }}</h2>
            <span class="hidden min-[600px]:inline text-[11px] text-[#86909C]">{{ loc.bi('点击报错行直达说明书卡片', 'Click to jump to guide card') }}</span>
          </div>

          <div
            v-if="dashboard.top_faults.length === 0"
            class="flex-1 flex items-center justify-center py-10 px-5 text-xs text-[#86909C]"
          >
            {{ loc.bi('当前筛选下暂无故障触发记录', 'No issue records for this filter') }}
          </div>

          <div v-else class="divide-y divide-[#F2F3F5]">
            <template v-for="(fault, idx) in dashboard.top_faults" :key="`${fault.model_id || 'm'}_${fault.fault_id}_${idx}`">
              <button
                v-if="!isUnboxingFault(fault)"
                type="button"
                class="group w-full min-h-[44px] text-left px-3.5 min-[600px]:px-5 py-2.5 flex items-center gap-2.5 min-[600px]:gap-3 hover:bg-[#F9FAFB] active:bg-[#F4F5F7] transition cursor-pointer"
                @click="goToFaultEditor(fault)"
              >
                <span
                  class="w-12 min-[600px]:w-16 shrink-0 px-1.5 py-0.5 rounded-[4px] bg-[#F4F5F7] ak-num text-[11px] font-semibold text-[#374151] text-center truncate"
                >
                  {{ formatFaultBadge(fault) }}
                </span>

                <div class="flex-1 min-w-0 space-y-1.5">
                  <div class="flex items-center gap-1.5 min-w-0">
                    <span
                      v-if="!selectedModelId && fault.model_code"
                      class="px-1.5 py-0.2 rounded border border-[#ECEEF2] bg-white ak-num text-[10px] text-[#86909C] shrink-0"
                    >
                      {{ fault.model_code }}
                    </span>
                    <span class="text-xs font-medium text-[#1D2129] truncate">
                      {{ formatFaultLabel(fault) }}
                    </span>
                  </div>
                  <div class="h-1 w-full rounded-full bg-[#F2F3F5] overflow-hidden">
                    <div
                      class="h-full rounded-full bg-[#2563EB] transition-all duration-300"
                      :style="{ width: `${Math.max(6, Math.round((fault.count / maxFaultCount) * 100))}%` }"
                    />
                  </div>
                </div>

                <div class="flex items-center gap-1.5 min-[600px]:gap-2.5 shrink-0">
                  <span class="text-[11px] font-medium text-[#2563EB] opacity-85 group-hover:opacity-100 whitespace-nowrap inline-flex items-center gap-0.5">
                    <span class="hidden min-[600px]:inline">去优化说明书</span>
                    <ChevronRight class="w-3.5 h-3.5 min-[600px]:w-3 min-[600px]:h-3" />
                  </span>
                  <span class="ak-num text-xs font-semibold text-[#1D2129] w-11 min-[600px]:w-12 text-right whitespace-nowrap">
                    {{ fault.count }} 次
                  </span>
                </div>
              </button>

              <div
                v-else
                class="min-h-[44px] px-3.5 min-[600px]:px-5 py-2.5 flex items-center gap-2.5 min-[600px]:gap-3 bg-white"
              >
                <span
                  class="w-12 min-[600px]:w-16 shrink-0 px-1.5 py-0.5 rounded-[4px] bg-[#F4F5F7] ak-num text-[11px] font-semibold text-[#86909C] text-center truncate"
                >
                  {{ formatFaultBadge(fault) }}
                </span>

                <div class="flex-1 min-w-0 space-y-1.5">
                  <div class="flex items-center gap-1.5 min-w-0">
                    <span
                      v-if="!selectedModelId && fault.model_code"
                      class="px-1.5 py-0.2 rounded border border-[#ECEEF2] bg-white ak-num text-[10px] text-[#86909C] shrink-0"
                    >
                      {{ fault.model_code }}
                    </span>
                    <span class="text-xs font-medium text-[#1D2129] truncate">
                      {{ formatFaultLabel(fault) }}
                    </span>
                  </div>
                  <div class="h-1 w-full rounded-full bg-[#F2F3F5] overflow-hidden">
                    <div
                      class="h-full rounded-full bg-[#9CA3AF] transition-all duration-300"
                      :style="{ width: `${Math.max(6, Math.round((fault.count / maxFaultCount) * 100))}%` }"
                    />
                  </div>
                </div>

                <div class="flex items-center gap-1.5 min-[600px]:gap-2.5 shrink-0">
                  <span class="hidden min-[600px]:inline text-[11px] text-[#86909C] whitespace-nowrap">
                    开箱点检项
                  </span>
                  <span class="ak-num text-xs font-semibold text-[#1D2129] w-11 min-[600px]:w-12 text-right whitespace-nowrap">
                    {{ fault.count }} 次
                  </span>
                </div>
              </div>
            </template>
          </div>
        </div>

        <!-- Right (40%): Tabbed CS Leaderboard & Consumable Reorder -->
        <div class="lg:col-span-2 ak-panel h-full overflow-hidden flex flex-col">
          <div class="px-3.5 min-[600px]:px-5 border-b border-[#F2F3F5] flex items-center gap-5">
            <button
              type="button"
              class="min-h-[44px] py-2.5 border-b-2 text-[13px] transition cursor-pointer -mb-px whitespace-nowrap"
              :class="
                rightTab === 'leaderboard'
                  ? 'border-[#14171F] text-[#1D2129] font-semibold'
                  : 'border-transparent text-[#86909C] font-medium hover:text-[#1D2129]'
              "
              @click="rightTab = 'leaderboard'"
            >
              {{ loc.bi('客服拦退货功臣榜', 'Agent Leaderboard') }}
            </button>
            <button
              type="button"
              class="min-h-[44px] py-2.5 border-b-2 text-[13px] transition cursor-pointer -mb-px whitespace-nowrap"
              :class="
                rightTab === 'reorder'
                  ? 'border-[#14171F] text-[#1D2129] font-semibold'
                  : 'border-transparent text-[#86909C] font-medium hover:text-[#1D2129]'
              "
              @click="rightTab = 'reorder'"
            >
              {{ loc.bi('原厂耗材复购', 'Parts Reorder') }}
            </button>
          </div>

          <!-- Tab A: CS Leaderboard (Sorted by Net Saved) -->
          <div v-if="rightTab === 'leaderboard'" class="flex-1 flex flex-col">
            <div
              v-if="sortedLeaderboard.length === 0"
              class="flex-1 flex items-center justify-center py-10 px-5 text-xs text-[#86909C]"
            >
              {{ loc.bi('当前范围暂无核销记功记录', 'No verified claims in this period') }}
            </div>

            <div v-else class="divide-y divide-[#F2F3F5]">
              <div
                v-for="(row, idx) in sortedLeaderboard"
                :key="row.username"
                class="min-h-[44px] px-3.5 min-[600px]:px-5 py-2.5 flex items-center justify-between gap-3 text-xs"
              >
                <div class="flex items-center gap-2.5 min-w-0">
                  <span
                    class="w-5 text-center ak-num text-[11px] font-semibold shrink-0"
                    :class="idx === 0 ? 'text-[#1D2129]' : 'text-[#86909C]'"
                  >
                    {{ String(idx + 1).padStart(2, '0') }}
                  </span>
                  <span class="font-medium text-[#1D2129] truncate">{{ row.username }}</span>
                </div>
                <span class="ak-num text-xs text-[#4E5969] shrink-0 whitespace-nowrap">
                  <strong class="font-semibold text-[#1D2129]">{{ row.verified_count }}</strong> 单 ·
                  净省 <strong class="font-semibold text-[#059669]">{{ money(row.net_saved_amount) }}</strong>
                </span>
              </div>
            </div>
          </div>

          <!-- Tab B: Consumable Reorder Stats & Quick Config -->
          <div v-else class="flex-1 flex flex-col justify-between">
            <div class="px-3.5 min-[600px]:px-5 py-4 min-[600px]:py-5">
              <div class="text-xs text-[#86909C]">{{ loc.bi('原厂耗材复购点击', 'Parts Reorder Clicks') }}</div>
              <div class="mt-1.5 ak-num text-3xl font-bold text-[#1D2129]">
                {{ formatNumber(dashboard.reorder_click_count) }}
                <span class="text-sm font-sans font-medium text-[#86909C]">{{ loc.bi('次', '') }}</span>
              </div>
            </div>

            <dl class="divide-y divide-[#F2F3F5] border-t border-[#F2F3F5] m-0">
              <div class="px-3.5 min-[600px]:px-5 py-3 flex items-center justify-between gap-3 text-xs">
                <dt class="text-[#86909C]">{{ loc.bi('统计口径', 'Metric') }}</dt>
                <dd class="m-0 text-[#1D2129] font-medium text-right">{{ loc.bi('H5 保养与服务页复购点击', 'H5 Parts & Service clicks') }}</dd>
              </div>
              <div class="px-3.5 min-[600px]:px-5 py-3 flex items-center justify-between gap-3 text-xs">
                <dt class="text-[#86909C]">{{ loc.bi('渠道外链状态', 'External Link Policy') }}</dt>
                <dd class="m-0 text-[#4E5969] font-medium text-right">
                  {{ dashboard.merchant.cross_border_mode ? loc.bi('跨境合规模式（已隐藏外链）', 'Cross-border (links hidden)') : loc.bi('国内直连模式（已开启引导）', 'Direct store (links enabled)') }}
                </dd>
              </div>
            </dl>

            <div class="px-3.5 min-[600px]:px-5 py-3 border-t border-[#ECEEF2] bg-[#F9FAFB] flex flex-wrap items-center gap-2">
              <button
                type="button"
                class="flex-1 min-[600px]:flex-none h-9 min-[600px]:h-8 px-3 rounded-[8px] border border-[#ECEEF2] bg-white hover:bg-[#F4F5F7] text-xs font-medium text-[#1D2129] inline-flex items-center justify-center gap-1 transition cursor-pointer whitespace-nowrap"
                @click="goToSparesConfig"
              >
                <span>{{ loc.bi('配置耗材复购链接', 'Configure Reorder Links') }}</span>
                <ChevronRight class="w-3.5 h-3.5 text-[#86909C]" />
              </button>
              <button
                type="button"
                class="flex-1 min-[600px]:flex-none h-9 min-[600px]:h-8 px-3 rounded-[8px] border border-[#ECEEF2] bg-white hover:bg-[#F4F5F7] text-xs font-medium text-[#2563EB] inline-flex items-center justify-center gap-1 transition cursor-pointer whitespace-nowrap"
                @click="goToComplianceSettings"
              >
                <span>{{ loc.bi('切换渠道合规模式', 'Compliance Settings') }}</span>
                <ChevronRight class="w-3.5 h-3.5" />
              </button>
            </div>
          </div>
        </div>
      </section>
    </template>
    <p v-else>{{ loc.bi('经营记录暂不可用，请重新刷新。', 'Ledger unavailable. Please refresh.') }}</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Check, ChevronDown, ChevronRight, Copy, Download, HelpCircle, Pencil, RefreshCw, Send } from 'lucide-vue-next'
import { useMessage } from 'naive-ui'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import ClaimLedger from '../components/ClaimLedger.vue'
import { useAuthStore } from '../stores/useAuthStore'
import { useLocaleStore } from '../stores/useLocaleStore'
import type {
  DashboardFunnelDTO,
  DashboardRange,
  MerchantDashboardResponse,
  MerchantModelOption,
  TopFaultItem,
} from '../types'
import {
  apiExportClaimsCsv,
  apiGetDashboard,
  apiListMerchantModels,
  apiPushWeeklyReport,
  apiUpdateSettings,
} from '../utils/api'

const message = useMessage()
const auth = useAuthStore()
const loc = useLocaleStore()
const router = useRouter()

const contextTargetReady = ref(false)
const mobileQuery = window.matchMedia('(max-width:599px)')
function syncContextActions() {
  contextTargetReady.value = mobileQuery.matches
}
const reportOpen = ref(false)
const loading = ref(false)
const dashboard = ref<MerchantDashboardResponse | null>(null)
const selectedRange = ref<DashboardRange>('all')
const selectedModelId = ref('')
const modelOptions = ref<MerchantModelOption[]>([])

const selectedModelLabel = computed(() => {
  if (!selectedModelId.value) return loc.bi('全部机型', 'All Models')
  const found = modelOptions.value.find((m) => m.id === selectedModelId.value)
  return found ? `${found.code} · ${found.name}` : loc.bi('全部机型', 'All Models')
})

const editingCost = ref(false)
const costInput = ref(200)
const savingCost = ref(false)
const exportLoading = ref(false)
const pushingWeekly = ref(false)
const copiedReport = ref(false)
const showFormulaDetail = ref(false)
const showSelfSolveNote = ref(false)
const showMilestoneDetail = ref(false)
const rightTab = ref<'leaderboard' | 'reorder'>('leaderboard')
let copyTimer: ReturnType<typeof setTimeout> | null = null

const rangeOptions = computed<Array<{ value: DashboardRange; label: string; shortLabel: string }>>(() => [
  { value: '7d', label: loc.bi('近 7 天', 'Last 7 Days'), shortLabel: loc.bi('7天', '7D') },
  { value: '30d', label: loc.bi('近 30 天', 'Last 30 Days'), shortLabel: loc.bi('30天', '30D') },
  { value: 'month', label: loc.bi('本月', 'This Month'), shortLabel: loc.bi('本月', 'MTD') },
  { value: 'all', label: loc.bi('全部', 'All Time'), shortLabel: loc.bi('全部', 'All') },
])

const currencySymbol = computed(() => {
  const cur = dashboard.value?.merchant.currency || auth.merchant?.currency || 'CNY'
  return cur.toUpperCase() === 'USD' ? '$' : '¥'
})

const totalSpareCost = computed(() => dashboard.value?.total_spare_cost)
const hardNetSaved = computed(() => dashboard.value?.hard_net_saved)
const stillReturnedCount = computed(() => dashboard.value?.still_returned_count ?? 0)
const reviewNote = computed(() => {
  const d = dashboard.value
  if (!d) return ''
  if (loc.isEn) {
    const legacy = d.legacy_review_count ? ` (${d.legacy_review_count} legacy pending)` : ''
    const reason = d.hard_net_saved == null ? '. Insufficient verified evidence to calculate net savings.' : ''
    return `${d.verified_claims_count} verified · ${d.unconfirmed_count} pending verification${legacy}${reason}`
  }
  const legacy = d.legacy_review_count ? '（含历史待复核 ' + d.legacy_review_count + ' 单）' : ''
  const reason = d.hard_net_saved == null ? '。结果或金额依据不足，暂不计算净额。' : ''
  return '已核销 ' + d.verified_claims_count + ' 单 · 结果待核 ' + d.unconfirmed_count + ' 单' + legacy + reason
})

function money(amount: number | null | undefined): string {
  return amount == null ? loc.bi('待核', 'TBD') : currencySymbol.value + ' ' + formatNumber(amount)
}

const uvScanCount = computed(() => {
  if (!dashboard.value) return 0
  return dashboard.value.uv_scan_count ?? dashboard.value.scan_count
})

const funnelData = computed<DashboardFunnelDTO>(() => {
  if (dashboard.value?.funnel) {
    return dashboard.value.funnel
  }
  const d = dashboard.value
  if (!d) {
    return {
      scan_to_install_rate: 0,
      fault_self_solve_rate: 0,
      claim_intercept_rate: 0,
      install_done_count: 0,
      fault_solved_count: 0,
      total_claims_count: 0,
      effective_verified_count: 0,
    }
  }
  const totalClaims = d.pending_claims_count + d.verified_claims_count
  const scanDenom = d.uv_scan_count ?? d.scan_count
  return {
    scan_to_install_rate: scanDenom > 0 ? Math.min(d.install_done_count / scanDenom, 1) : 0,
    fault_self_solve_rate: d.fault_solved_count + totalClaims > 0 ? d.fault_solved_count / (d.fault_solved_count + totalClaims) : 0,
    claim_intercept_rate: totalClaims > 0 ? d.intercepted_return_count / totalClaims : 0,
    install_done_count: d.install_done_count,
    fault_solved_count: d.fault_solved_count,
    total_claims_count: totalClaims,
    effective_verified_count: d.intercepted_return_count,
  }
})

const milestoneEffective = computed(
  () => dashboard.value?.pilot_milestone?.effective_interceptions ?? 0,
)
const milestoneMax = computed(() => dashboard.value?.pilot_milestone?.target_max ?? 10)
const milestoneProgressPct = computed(() => {
  if (typeof dashboard.value?.pilot_milestone?.progress_pct === 'number') {
    return Math.min(100, Math.max(0, dashboard.value.pilot_milestone.progress_pct))
  }
  return Math.min(100, Math.round((milestoneEffective.value / Math.max(1, milestoneMax.value)) * 100))
})
const milestoneSummaryText = computed(() =>
  loc.bi(
    dashboard.value?.pilot_milestone?.label || '试跑结果待核',
    `Storewide verified saved returns: ${milestoneEffective.value} / ${milestoneMax.value} (only evidence-backed cases counted).`,
  ),
)
const milestoneCompactCaption = milestoneSummaryText
const milestoneDotClass = computed(() => {
  const st = dashboard.value?.pilot_milestone?.status
  if (st === 'GOAL_REACHED' || st === 'READY_FOR_RENEWAL') return 'bg-[#059669]'
  return 'bg-[#2563EB]'
})
const milestoneBarClass = computed(() => {
  const st = dashboard.value?.pilot_milestone?.status
  if (st === 'GOAL_REACHED' || st === 'READY_FOR_RENEWAL') return 'bg-[#059669]'
  return 'bg-[#111827]'
})

const maxFaultCount = computed(() => {
  const list = dashboard.value?.top_faults || []
  return Math.max(1, ...list.map((f) => f.count))
})

const sortedLeaderboard = computed(() => {
  const list = [...(dashboard.value?.cs_leaderboard || [])]
  return list.sort((a, b) => {
    const aNet = a.net_saved_amount ?? -Infinity
    const bNet = b.net_saved_amount ?? -Infinity
    if (bNet !== aNet) return bNet - aNet
    return b.verified_count - a.verified_count
  })
})

function formatNumber(val: number | undefined): string {
  return Number(val || 0).toLocaleString('zh-CN', { maximumFractionDigits: 2 })
}

function formatPct(rate: number | undefined): string {
  const val = Number(rate || 0) * 100
  return `${val.toFixed(1)}%`
}

function isUnboxingFault(fault: TopFaultItem): boolean {
  const fid = (fault.fault_id || '').trim().toLowerCase()
  const lbl = (fault.label || '').trim().toLowerCase()
  const err = (fault.error_code || '').trim().toLowerCase()
  const baseId = fid.split('|')[0].trim()
  const builtinTraces = new Set([
    '__unboxing__',
    '__service_spare__',
    '__direct_claim__',
    '__install__',
    '__daily_ops__',
  ])
  return builtinTraces.has(baseId) || lbl === '__unboxing__' || err === '__unboxing__'
}

function formatFaultBadge(fault: TopFaultItem): string {
  const fid = (fault.fault_id || '').trim().toLowerCase()
  if (fid === '__service_spare__') return '补件'
  if (isUnboxingFault(fault)) return '开箱'
  return (fault.error_code || '').trim() || '—'
}

function formatFaultLabel(fault: TopFaultItem): string {
  const fid = (fault.fault_id || '').trim().toLowerCase()
  if (fid === '__service_spare__') return '服务页直接申领配件'
  if (isUnboxingFault(fault)) {
    return '开箱点检缺件 / 直接补件'
  }
  const code = (fault.error_code || '').trim()
  const label = (fault.label || '').trim()
  if (code && label.startsWith(`${code} · `)) {
    return label.slice(code.length + 3).trim()
  }
  return label
}

let requestSeq = 0
async function fetchDashboard() {
  const seq = ++requestSeq
  dashboard.value = null
  loading.value = true
  try {
    const data = await apiGetDashboard({
      range: selectedRange.value,
      model_id: selectedModelId.value || undefined,
    })
    if (seq === requestSeq) dashboard.value = data
  } catch (err: any) {
    if (seq === requestSeq) message.error(err?.message || '加载看板失败')
  } finally {
    if (seq === requestSeq) loading.value = false
  }
}

async function changeRange(next: DashboardRange) {
  if (selectedRange.value === next) return
  selectedRange.value = next
  await fetchDashboard()
}

function startEditCost() {
  costInput.value = dashboard.value?.unit_save_cost || 200
  editingCost.value = true
}

async function saveCost() {
  if (!costInput.value || costInput.value <= 0) {
    message.warning('默认单台止损成本必须大于 0')
    return
  }
  savingCost.value = true
  try {
    const updated = await apiUpdateSettings({ unit_save_cost: Number(costInput.value) })
    auth.updateMerchant(updated)
    editingCost.value = false
    message.success('默认单台止损成本已更新')
    await fetchDashboard()
  } catch (err: any) {
    message.error(err?.message || '更新失败')
  } finally {
    savingCost.value = false
  }
}

async function copyBossReport() {
  if (!dashboard.value) return
  const d = dashboard.value
  const rangeLabel = rangeOptions.value.find((r) => r.value === selectedRange.value)?.label || '全部'
  const modelLabel = selectedModelId.value
    ? (() => {
        const m = modelOptions.value.find((item) => item.id === selectedModelId.value)
        return m ? `${m.code} · ${m.name}` : selectedModelId.value
      })()
    : '全部机型'

  const top3Lines = (d.top_faults || [])
    .slice(0, 3)
    .map((f, idx) => `  ${idx + 1}. [${formatFaultBadge(f)}] ${formatFaultLabel(f)}（${f.count} 次）`)

  const lines = [
    `【${d.merchant.name} · AKKK 售后止损战报】`,
    `统计口径：${rangeLabel} | 机型范围：${modelLabel}`,
    `────────────────────`,
    '可核实退货净额 ' + money(hardNetSaved.value),
    reviewNote.value,
    '有效拦截 ' + d.intercepted_return_count + ' 单 · 已核实退损 ' + money(d.verified_claims_saved) + ' · 配件成本 ' + money(totalSpareCost.value),
    '仍退货 ' + stillReturnedCount.value + ' 单 · 自行解决未补件 ' + d.self_fixed_count + ' 单',
    `买家自报解决 ${formatNumber(d.fault_solved_count)} 人次，不折算拦退`,
    `漏斗转化：扫码 UV ${formatNumber(uvScanCount.value)} 台 · 装机完工率 ${formatPct(funnelData.value.scan_to_install_rate)} · 待核销 ${d.pending_claims_count} 单`,
    `原厂耗材复购点击：${formatNumber(d.reorder_click_count)} 次`,
    `试跑里程碑：有据拦截 ${milestoneEffective.value}/${milestoneMax.value} 单`,
    ...(top3Lines.length ? ['高频问题 Top 3：', ...top3Lines] : []),
  ]

  try {
    await navigator.clipboard.writeText(lines.join('\n'))
    copiedReport.value = true
    if (copyTimer) clearTimeout(copyTimer)
    copyTimer = setTimeout(() => {
      copiedReport.value = false
    }, 2000)
    message.success('老板战报已复制，可直接在微信群粘贴发送')
  } catch {
    message.warning('复制受限，请检查浏览器剪贴板权限')
  }
}

async function handlePushWeekly() {
  pushingWeekly.value = true
  try {
    const res = await apiPushWeeklyReport()
    if (res.ok) {
      message.success(res.provider_message || `本周战报 (${res.week_key}) 已推送到群`)
    } else {
      message.error(res.provider_message || '周报推送失败，请检查群 Webhook 配置')
    }
  } catch (err: any) {
    message.error(err?.message || '推送周报失败')
  } finally {
    pushingWeekly.value = false
  }
}

async function handleExportCsv() {
  exportLoading.value = true
  try {
    await apiExportClaimsCsv({
      range: selectedRange.value,
      model_id: selectedModelId.value || undefined,
    })
    message.success('核销对账单 CSV 已开始下载')
  } catch (err: any) {
    message.error(err?.message || '导出失败')
  } finally {
    exportLoading.value = false
  }
}

function goToPendingClaims() {
  void router.push({
    path: '/',
    query: {
      status: 'PENDING',
      ...(selectedModelId.value ? { model_id: selectedModelId.value } : {}),
    },
  })
}

function goToFaultEditor(fault: TopFaultItem) {
  const product = fault.model_id || selectedModelId.value
  void router.push({
    path: '/guides',
    query: {
      ...(product ? { product } : {}),
      fault: fault.fault_id,
    },
  })
}

function goToProductSettings(productId: string) {
  void router.push({
    path: '/guides',
    query: {
      product: productId,
      section: 'settings',
    },
  })
}

function goToSparesConfig() {
  void router.push({
    path: '/guides',
    query: {
      ...(selectedModelId.value ? { product: selectedModelId.value } : {}),
      section: 'spares',
    },
  })
}

function goToComplianceSettings() {
  void router.push({
    path: '/stickers',
    query: { tab: 'alert_compliance' },
  })
}

onMounted(async () => {
  syncContextActions()
  mobileQuery.addEventListener('change', syncContextActions)
  const [, models] = await Promise.all([
    fetchDashboard(),
    apiListMerchantModels().catch(() => { message.error('机型列表暂不可用'); return [] }),
  ])
  modelOptions.value = models
})

onUnmounted(() => {
  mobileQuery.removeEventListener('change', syncContextActions)
  if (copyTimer) clearTimeout(copyTimer)
})
</script>

<style scoped>
.ledger { display:flex; flex-direction:column; gap:14px; margin:-1px -2px 0; color:#111827; font:14px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif }
.topline,.ledger-row { display:flex; gap:12px; align-items:center; justify-content:space-between }
.topline h1 { margin:0; font-size:23px; font-weight:650; letter-spacing:-.5px; line-height:1.35 }
.topline .toggle,.ledger-row small,.state { color:#566070; font-size:12px; line-height:1.65 }
.topline .toggle,.summary-card button { cursor:pointer }
.topline .toggle:hover,.summary-card button { color:#2563eb }
.summary-card { border:1px solid #EAECF0; border-radius:8px; background:white; overflow-wrap:anywhere }
.summary-card h2 { padding:12px 18px; margin:0; border-bottom:1px solid #EAECF0; font-size:14px; line-height:1.5; font-weight:600 }
.ledger-row { padding:12px 16px; min-height:68px }
.ledger-row:not(:last-child) { border-bottom:1px solid #EAECF0 }
.ledger-row b { display:block; font-weight:600 }
.ledger-row small { display:block; margin-top:2px }
.ledger-row>span { flex-shrink:0 }
.state { display:inline-flex; align-items:center; gap:6px }
.state::before { content:""; width:6px; height:6px; border-radius:50%; background:currentColor }
.pilot { display:flex; flex-direction:column; gap:14px; padding:16px }
.pilot p { margin:0; background:#f9fafb; line-height:1.8; padding:13px 15px; border-left:2px solid #EAECF0 }
.pilot button { font-size:13px; margin-right:10px }
@media(max-width:720px) {
  .ledger { gap:10px; margin:0 }
  .topline h1 { font-size:20px }
  .summary-card h2 { padding:11px 13px }
}
@media(min-width:600px) and (max-width:720px) {
  .ledger { margin:-6px -7px 0 }
}
@media(min-width:640px) and (max-width:720px) {
  .ledger { margin-inline:-11px }
}
</style>
