<template>
  <div class="flex-1 min-h-0 flex flex-col bg-white overflow-hidden">
    <!-- Teleport right-side actions into App Context Bar -->
    <Teleport v-if="contextTargetReady" to="#ak-context-actions">
      <div class="flex items-center gap-2 min-w-0">
        <span
          v-if="lastSyncedText"
          class="hidden sm:inline text-[11px] text-[#6B7280] tabular-nums whitespace-nowrap"
        >
          同步于 {{ lastSyncedText }}
        </span>
        <button
          type="button"
          :disabled="listLoading"
          title="手动刷新队列"
          aria-label="手动刷新队列"
          class="w-9 h-9 min-[600px]:w-auto min-[600px]:h-8 min-[600px]:px-2.5 rounded-[8px] border border-[#E5E7EB] bg-white hover:bg-[#F9FAFB] disabled:opacity-50 text-xs font-medium text-[#374151] inline-flex items-center justify-center gap-1.5 transition cursor-pointer shrink-0"
          @click="handleManualRefresh"
        >
          <RefreshCw class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5" :class="{ 'animate-spin': listLoading }" />
          <span class="hidden sm:inline">刷新</span>
        </button>
        <button
          type="button"
          :disabled="exportLoading"
          title="按当前筛选条件导出 CSV 对账单"
          aria-label="导出 CSV 对账单"
          class="w-9 h-9 min-[600px]:w-auto min-[600px]:h-8 min-[600px]:px-2.5 sm:px-3 rounded-[8px] border border-[#E5E7EB] bg-white hover:bg-[#F9FAFB] disabled:opacity-50 text-xs font-medium text-[#374151] inline-flex items-center justify-center gap-1.5 transition cursor-pointer shrink-0 whitespace-nowrap"
          @click="handleExportCsv"
        >
          <Download class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5" />
          <span class="hidden min-[600px]:inline">{{ exportLoading ? '导出中...' : '导出 CSV' }}</span>
        </button>
      </div>
    </Teleport>

    <!-- 1A. Mobile Ultra-Clean 2-Layer List Header (< 600px & list mode only) -->
    <div
      v-if="mobileView === 'list'"
      class="min-[600px]:hidden shrink-0 bg-white"
    >
      <!-- Layer 1: Single-Row Capsule Search Bar + Compact Model Filter Icon -->
      <div class="px-3.5 py-2 bg-white">
        <form class="flex items-center gap-2" @submit.prevent="handleMobileSearchSubmit">
          <div class="relative flex-1 min-w-0 h-9 bg-[#F4F5F7] rounded-[8px] flex items-center focus-within:bg-white focus-within:ring-1 focus-within:ring-[#111827] transition">
            <Search class="w-4 h-4 text-[#86909C] ml-3 shrink-0 pointer-events-none" />
            <input
              v-model="mobileSearchInput"
              type="text"
              maxlength="32"
              placeholder="输 4 位口令直查，或搜配件/单号"
              class="w-full h-full pl-2 pr-8 bg-transparent border-0 text-[16px] font-normal text-[#1D2129] placeholder:text-[13px] placeholder-[#86909C] focus:outline-none"
              @input="onMobileSearchInput"
              @paste="onMobileSearchPaste"
            />
            <button
              v-if="mobileSearchInput"
              type="button"
              aria-label="清空搜索"
              class="w-7 h-7 rounded-full text-[#86909C] hover:text-[#1D2129] flex items-center justify-center absolute right-1 top-1/2 -translate-y-1/2 cursor-pointer"
              @click="clearMobileSearch"
            >
              <X class="w-3.5 h-3.5" />
            </button>
          </div>

          <div
            class="relative w-9 h-9 rounded-[8px] inline-flex items-center justify-center shrink-0 transition"
            :class="modelFilter ? 'bg-[#EFF6FF] text-[#2563EB]' : 'bg-[#F4F5F7] text-[#4E5969]'"
          >
            <SlidersHorizontal class="w-4 h-4 pointer-events-none" />
            <span
              v-if="modelFilter"
              class="absolute top-1.5 right-1.5 w-1.5 h-1.5 rounded-full bg-[#2563EB] pointer-events-none"
            />
            <select
              v-model="modelFilter"
              aria-label="按机型筛选"
              class="ak-select appearance-none absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              @change="onModelFilterChange"
            >
              <option value="">全部机型</option>
              <option v-for="m in modelOptions" :key="m.id" :value="m.id">
                {{ m.code }} · {{ m.name }}
              </option>
            </select>
          </div>
        </form>
      </div>

      <!-- Layer 2: Full-Width 4-Equal Underline Status Tabs -->
      <div class="px-3.5 bg-white border-b border-[#ECEEF2]">
        <div class="grid grid-cols-4 w-full">
          <button
            v-for="opt in statusFilters"
            :key="opt.value"
            type="button"
            class="relative pt-1 pb-2 text-[13px] transition cursor-pointer whitespace-nowrap inline-flex items-center justify-center gap-1"
            :class="statusFilter === opt.value
              ? 'text-[#1D2129] font-semibold'
              : 'text-[#86909C] font-medium'"
            @click="changeStatusFilter(opt.value)"
          >
            <span>{{ opt.label }}</span>
            <span
              v-if="opt.value === 'PENDING'"
              class="ak-num inline-flex items-center justify-center min-w-[16px] h-[15px] px-1 rounded-full text-[10px] font-bold leading-none"
              :class="displaySummary.pending > 0
                ? 'bg-[#D97706] text-white'
                : 'bg-[#F2F3F5] text-[#86909C]'"
            >
              {{ displaySummary.pending }}
            </span>
            <span
              v-else-if="opt.value === 'ALL' && displaySummary.total > 0"
              class="ak-num text-[11px] text-[#86909C]"
            >
              {{ displaySummary.total }}
            </span>
            <span
              v-else-if="opt.value === 'STILL_RETURNED' && displaySummary.still_returned > 0"
              class="ak-num text-[11px] text-[#86909C]"
            >
              {{ displaySummary.still_returned }}
            </span>
            <span
              v-if="statusFilter === opt.value"
              class="absolute bottom-0 left-1/2 -translate-x-1/2 w-7 h-[2px] bg-[#111827]"
            />
          </button>
        </div>
      </div>
    </div>

    <!-- 1B. Desktop & Half-Screen Compact Top Toolbar (>= 600px, unchanged) -->
    <div
      class="hidden min-[600px]:flex shrink-0 bg-white border-b border-[#E5E7EB] px-3 sm:px-5 py-2 flex-row flex-wrap items-center justify-between gap-2"
    >
      <!-- Left: Quick 4-char Code Lookup -->
      <form
        class="flex items-center gap-2 min-[600px]:gap-1.5 w-full min-[600px]:flex-1 min-[600px]:min-w-[200px] min-[600px]:max-w-[390px]"
        @submit.prevent="handleLookup"
      >
        <div class="relative flex-1 min-w-0">
          <Search class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5 text-[#9CA3AF] absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
          <input
            ref="searchInputRef"
            v-model="codeInput"
            type="text"
            maxlength="16"
            placeholder="输入或粘贴 4 位口令（如 A309）回车即查"
            class="w-full h-11 min-[600px]:h-8.5 pl-9 min-[600px]:pl-8.5 pr-3 min-[600px]:pr-9 rounded-[8px] border border-[#E5E7EB] bg-[#F9FAFB] focus:bg-white text-[16px] min-[600px]:text-[13px] ak-num font-bold tracking-wider uppercase text-[#111827] placeholder:font-sans placeholder:font-normal placeholder:tracking-normal placeholder:text-sm min-[600px]:placeholder:text-xs placeholder-[#9CA3AF] focus:outline-none focus:border-[#2563EB] transition"
            @paste="onPasteCode"
          />
          <kbd
            v-if="!codeInput"
            class="hidden sm:inline-flex items-center justify-center h-5 px-1.5 rounded border border-[#E5E7EB] bg-white text-[10px] ak-num text-[#9CA3AF] absolute right-2 top-1/2 -translate-y-1/2 pointer-events-none"
          >
            /
          </kbd>
        </div>
        <button
          type="submit"
          :disabled="lookupLoading"
          class="h-11 min-[600px]:h-8.5 px-4 min-[600px]:px-3.5 rounded-[8px] bg-[#111827] hover:bg-[#1F2937] disabled:opacity-50 text-white text-sm min-[600px]:text-xs font-medium transition cursor-pointer shrink-0 whitespace-nowrap"
        >
          {{ lookupLoading ? '查询中...' : '查询' }}
        </button>
      </form>

      <!-- Right: Segmented Status Filter with real-time counts -->
      <div class="flex items-center gap-2 shrink-0 w-full min-[600px]:w-auto max-w-full overflow-x-auto ak-no-scrollbar">
        <div class="inline-flex items-center bg-[#F3F4F6] p-0.5 rounded-[8px] border border-[#E5E7EB] shrink-0">
          <button
            v-for="opt in statusFilters"
            :key="opt.value"
            type="button"
            class="h-9 min-[600px]:h-7 px-3 min-[600px]:px-2.5 rounded-[6px] text-xs font-medium transition cursor-pointer whitespace-nowrap inline-flex items-center gap-1.5"
            :class="statusFilter === opt.value
              ? 'bg-white text-[#111827] shadow-xs'
              : 'text-[#6B7280] hover:text-[#111827]'"
            @click="changeStatusFilter(opt.value)"
          >
            <span>{{ opt.label }}</span>
            <span
              v-if="opt.value === 'PENDING'"
              class="ak-num inline-flex items-center justify-center min-w-[18px] h-[16px] px-1 rounded-full text-[10px] font-semibold"
              :class="displaySummary.pending > 0
                ? 'bg-[#D97706] text-white'
                : 'bg-[#E5E7EB] text-[#6B7280]'"
            >
              {{ displaySummary.pending }}
            </span>
            <span
              v-else-if="opt.value === 'ALL' && displaySummary.total > 0"
              class="ak-num text-[10px] text-[#9CA3AF]"
            >
              {{ displaySummary.total }}
            </span>
            <span
              v-else-if="opt.value === 'STILL_RETURNED' && displaySummary.still_returned > 0"
              class="ak-num text-[10px] text-[#6B7280]"
            >
              {{ displaySummary.still_returned }}
            </span>
          </button>
        </div>
      </div>
    </div>

    <!-- Lookup Error Strip -->
    <div
      v-if="lookupError"
      class="shrink-0 bg-[#FEF2F2] border-b border-[#FECACA] px-4 sm:px-5 py-2 flex items-center justify-between gap-2 text-xs text-[#991B1B]"
    >
      <div class="flex items-center gap-2 min-w-0">
        <AlertCircle class="w-4 h-4 text-[#DC2626] shrink-0" />
        <span class="truncate">{{ lookupError }}</span>
      </div>
      <button
        type="button"
        class="text-[#991B1B] hover:text-[#7F1D1D] text-xs font-medium cursor-pointer shrink-0"
        @click="lookupError = ''"
      >
        关闭
      </button>
    </div>

    <!-- 2. Master-Detail Split: Left Queue (320px) + Right Detail Inspector (<600px switches full-screen layers) -->
    <div class="flex-1 min-h-0 flex flex-col min-[820px]:flex-row overflow-hidden">
      <!-- Left Queue Aside -->
      <aside
        class="w-full min-[820px]:w-[320px] min-[600px]:shrink-0 bg-[#F9FAFB] min-[600px]:border-b min-[820px]:border-b-0 min-[820px]:border-r border-[#E5E7EB] flex-col min-h-0"
        :class="mobileView === 'detail' ? 'hidden min-[600px]:flex' : 'flex flex-1 min-[600px]:flex-none'"
      >
        <!-- Half-screen Collapse Toggle Bar (600-819px) + Queue Header (Hidden on < 600px) -->
        <div class="hidden min-[600px]:flex px-3.5 py-2 border-b border-[#E5E7EB] items-center justify-between gap-2 shrink-0 bg-[#F9FAFB]">
          <div class="flex items-center gap-2 min-w-0">
            <span class="text-[11px] font-semibold uppercase tracking-[0.06em] text-[#6B7280] whitespace-nowrap">
              工单队列
            </span>
            <span class="text-[11px] text-[#9CA3AF] tabular-nums whitespace-nowrap">
              {{ claimsList.length }}{{ hasMore ? '+' : '' }} / {{ filteredTotal }}
            </span>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            <span class="hidden min-[820px]:inline text-[11px] text-[#9CA3AF]">↑↓ 切单</span>
            <button
              type="button"
              class="hidden min-[600px]:inline-flex min-[820px]:hidden h-6 px-2 rounded border border-[#E5E7EB] bg-white text-[11px] font-medium text-[#374151] items-center gap-1 cursor-pointer"
              @click="queueCollapsed = !queueCollapsed"
            >
              <span>{{ queueCollapsed ? '展开队列' : '收起队列' }}</span>
              <ChevronDown v-if="queueCollapsed" class="w-3 h-3" />
              <ChevronUp v-else class="w-3 h-3" />
            </button>
          </div>
        </div>

        <!-- Queue Filters + List Container (collapsible 600-819px, full-height on <600px) -->
        <div
          class="flex-col min-h-0 overflow-hidden"
          :class="queueCollapsed
            ? 'flex flex-1 min-[600px]:hidden min-[820px]:flex min-[820px]:flex-1'
            : 'flex flex-1 min-[600px]:flex-none min-[600px]:max-h-[192px] min-[820px]:max-h-none min-[820px]:flex-1'"
        >
          <!-- Filter Bar: Model Select + Keyword Search (>= 600px only, < 600px uses unified top search) -->
          <div class="hidden min-[600px]:grid px-3 py-2 border-b border-[#E5E7EB] bg-white/80 grid-cols-2 gap-1.5 shrink-0">
            <div class="relative min-w-0 flex items-center h-10 min-[600px]:h-7.5 rounded-[8px] min-[600px]:rounded-[6px] border border-[#E5E7EB] bg-white focus-within:border-[#2563EB] transition">
              <span class="flex-1 min-w-0 truncate whitespace-nowrap pl-2.5 min-[600px]:pl-2 pr-6 text-[16px] min-[600px]:text-[12px] text-[#374151] pointer-events-none select-none">
                {{ selectedModelFilterLabel }}
              </span>
              <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2 top-1/2 -translate-y-1/2" />
              <select
                v-model="modelFilter"
                aria-label="按机型筛选"
                class="ak-select appearance-none absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                @change="onModelFilterChange"
              >
                <option value="">全部机型</option>
                <option v-for="m in modelOptions" :key="m.id" :value="m.id">
                  {{ m.code }} · {{ m.name }}
                </option>
              </select>
            </div>
            <div class="relative min-w-0">
              <input
                v-model="keywordInput"
                type="text"
                placeholder="搜配件/单号/备注"
                class="w-full h-10 min-[600px]:h-7.5 px-2.5 pr-7 min-[600px]:pr-6 rounded-[8px] min-[600px]:rounded-[6px] border border-[#E5E7EB] bg-white text-[16px] min-[600px]:text-[12px] text-[#111827] placeholder:text-xs placeholder-[#9CA3AF] focus:outline-none focus:border-[#2563EB]"
              />
              <button
                v-if="keywordInput"
                type="button"
                aria-label="清空关键词"
                class="absolute right-2 min-[600px]:right-1.5 top-1/2 -translate-y-1/2 text-[#9CA3AF] hover:text-[#374151] cursor-pointer"
                @click="keywordInput = ''"
              >
                <X class="w-3.5 h-3.5 min-[600px]:w-3 min-[600px]:h-3" />
              </button>
            </div>
          </div>

          <!-- Scrollable Queue Items -->
          <div ref="queueListRef" class="flex-1 min-h-0 overflow-y-auto ak-scroll divide-y divide-[#F2F3F5] min-[600px]:divide-[#ECEEF2] bg-white min-[600px]:bg-transparent">
            <button
              v-for="item in claimsList"
              :key="item.id"
              :data-claim-code="item.code"
              type="button"
              class="w-full text-left px-4 py-3 min-[600px]:px-3.5 min-[600px]:py-2.5 transition cursor-pointer active:bg-[#F7F8FA]"
              :class="activeClaim?.code === item.code
                ? 'bg-white min-[600px]:bg-[#EFF6FF] min-[600px]:border-l-2 min-[600px]:border-l-[#2563EB]'
                : 'hover:bg-[#F3F4F6]/80 min-[600px]:border-l-2 min-[600px]:border-l-transparent'"
              @click="selectClaim(item, { openMobileDetail: true })"
            >
              <!-- Mobile Native Qianniu Ticket Row Layout (< 600px) -->
              <div class="block min-[600px]:hidden w-full">
                <!-- Row 1: Code + Model Tag (Left) | Light Status Text + Arrow (Right) -->
                <div class="flex items-center justify-between gap-2 min-w-0">
                  <div class="flex items-center gap-1.5 min-w-0">
                    <span class="ak-num text-[15px] font-bold text-[#1D2129] shrink-0">
                      {{ item.code }}
                    </span>
                    <span class="ak-num text-[11px] text-[#86909C] bg-[#F4F5F7] px-1.5 py-0.5 rounded truncate">
                      {{ item.model_code }}
                    </span>
                  </div>
                  <div class="flex items-center gap-1 shrink-0">
                    <span
                      class="text-[12px] whitespace-nowrap"
                      :class="mobileStatusTextClass(item)"
                    >
                      {{ queueStatusLabel(item) }}
                    </span>
                    <ChevronRight class="w-3.5 h-3.5 text-[#C9CDD4] shrink-0" />
                  </div>
                </div>

                <!-- Row 2: Part Name (Left) | Short Timestamp (Right) -->
                <div class="mt-1 flex items-center justify-between gap-3 min-w-0">
                  <span class="text-[13px] text-[#4E5969] truncate min-w-0 flex-1">
                    {{ item.part_name }}
                  </span>
                  <span class="ak-num text-[11px] text-[#86909C] shrink-0">
                    {{ formatShortTime(item.created_at) }}
                  </span>
                </div>

                <!-- Row 3 (Optional): Left-Aligned Tracking Badge & Duplicate Warning -->
                <div
                  v-if="item.remark?.trim() || (item.dup_claim_count ?? 0) > 0"
                  class="mt-1.5 flex flex-wrap items-center gap-1.5 min-w-0"
                >
                  <span
                    v-if="item.remark?.trim()"
                    class="ak-num inline-flex items-center px-1.5 py-0.5 rounded-[4px] bg-[#EFF6FF] text-[#2563EB] text-[11px] font-medium max-w-full truncate"
                  >
                    单号 {{ item.remark.trim() }}
                  </span>
                  <span
                    v-if="(item.dup_claim_count ?? 0) > 0"
                    class="ak-num inline-flex items-center gap-0.5 px-1.5 py-0.5 rounded-[4px] bg-[#FFF7E8] text-[#D46B08] text-[11px] font-medium shrink-0"
                  >
                    <ShieldAlert class="w-3 h-3 shrink-0" />
                    <span>30天重复申领 ×{{ (item.dup_claim_count || 0) + 1 }}</span>
                  </span>
                </div>
              </div>

              <!-- Desktop & Half-screen Queue Item Layout (>= 600px) -->
              <div class="hidden min-[600px]:flex flex-col gap-1 w-full">
                <div class="flex items-center justify-between gap-2">
                  <div class="flex items-center gap-1.5 min-w-0">
                    <span class="ak-num text-[13px] font-bold text-[#111827] tracking-wider shrink-0">
                      {{ item.code }}
                    </span>
                    <span class="text-[11px] ak-num text-[#6B7280] bg-white border border-[#E5E7EB] px-1.5 py-0.5 rounded truncate">
                      {{ item.model_code }}
                    </span>
                  </div>
                  <span
                    class="shrink-0 inline-flex items-center px-1.5 py-0.5 rounded text-[11px] font-medium whitespace-nowrap"
                    :class="queueStatusBadgeClass(item)"
                  >
                    {{ queueStatusLabel(item) }}
                  </span>
                </div>

                <div class="flex items-center justify-between gap-2 text-xs">
                  <span class="text-[#374151] font-medium truncate">{{ item.part_name }}</span>
                  <span class="text-[11px] text-[#9CA3AF] ak-num shrink-0">
                    {{ formatShortTime(item.created_at) }}
                  </span>
                </div>

                <div
                  v-if="(item.dup_claim_count ?? 0) > 0 || item.remark"
                  class="flex items-center justify-between gap-1.5 pt-0.5 min-w-0"
                >
                  <span
                    v-if="(item.dup_claim_count ?? 0) > 0"
                    class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded bg-[#FEF3C7] text-[#92400E] text-[10px] font-medium shrink-0"
                  >
                    <ShieldAlert class="w-3 h-3" />
                    同设备 ×{{ (item.dup_claim_count || 0) + 1 }}
                  </span>
                  <span
                    v-if="item.remark"
                    class="text-[11px] text-[#6B7280] truncate ak-num ml-auto"
                  >
                    {{ item.remark }}
                  </span>
                </div>
              </div>
            </button>

            <div
              v-if="claimsList.length === 0 && !listLoading"
              class="px-4 py-10 text-center text-xs text-[#9CA3AF]"
            >
              当前筛选下暂无工单记录
            </div>

            <!-- Pagination Load More -->
            <div
              v-if="hasMore || (claimsList.length > 0 && !listLoading)"
              class="px-3.5 pt-2.5 text-center bg-[#F9FAFB]"
              :class="!auth.isOwner ? 'pb-[max(0.75rem,env(safe-area-inset-bottom))] min-[600px]:pb-2.5' : 'pb-2.5'"
            >
              <button
                v-if="hasMore"
                type="button"
                :disabled="loadingMore"
                class="w-full h-11 min-[600px]:h-7.5 rounded-[8px] min-[600px]:rounded-[6px] border border-[#E5E7EB] bg-white hover:bg-[#F3F4F6] disabled:opacity-50 text-sm min-[600px]:text-xs font-medium text-[#374151] transition cursor-pointer"
                @click="loadMoreClaims"
              >
                {{ loadingMore ? '加载中...' : `加载更多（已显示 ${claimsList.length} 条）` }}
              </button>
              <span v-else class="text-[11px] text-[#9CA3AF]">
                已加载全部 {{ claimsList.length }} 条
              </span>
            </div>
          </div>
        </div>
      </aside>

      <!-- Right Detail Inspector -->
      <section
        class="flex-1 min-w-0 min-h-0 flex-col bg-white overflow-hidden"
        :class="mobileView === 'detail' ? 'flex' : 'hidden min-[600px]:flex'"
      >
        <!-- Mobile Detail Top Back Bar (< 600px only) -->
        <div class="min-[600px]:hidden shrink-0 h-11 px-3 border-b border-[#E5E7EB] bg-white flex items-center justify-between gap-2">
          <button
            type="button"
            class="h-11 -ml-2 px-2 inline-flex items-center gap-1.5 text-sm font-medium text-[#111827] active:bg-[#F3F4F6] rounded-[8px] cursor-pointer"
            @click="backToMobileList"
          >
            <ArrowLeft class="w-4 h-4 shrink-0" />
            <span>返回工单队列</span>
          </button>
          <div v-if="activeClaim" class="flex items-center gap-1.5 shrink-0">
            <span class="ak-num text-xs font-bold tracking-wider text-[#111827]">{{ activeClaim.code }}</span>
            <span
              class="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium"
              :class="queueStatusBadgeClass(activeClaim)"
            >
              {{ queueStatusLabel(activeClaim) }}
            </span>
          </div>
        </div>

        <template v-if="activeClaim">
          <!-- Scrollable Inspector Body -->
          <div class="flex-1 min-h-0 overflow-y-auto ak-scroll p-3.5 min-[600px]:p-4 sm:p-5 space-y-4">
            <!-- Anti-Abuse Duplicate Device Warning -->
            <div
              v-if="(activeClaim.dup_claim_count ?? 0) > 0"
              class="rounded-[10px] border border-[#FDE68A] bg-[#FFFBEB] px-3.5 py-2.5 flex items-start gap-2.5"
            >
              <ShieldAlert class="w-4 h-4 text-[#D97706] shrink-0 mt-0.5" />
              <div class="text-xs text-[#92400E] leading-5 min-w-0">
                <span class="font-semibold">防刷提示：</span>
                该设备近 30 天已累计申领
                <span class="font-bold tabular-nums">{{ (activeClaim.dup_claim_count || 0) + 1 }}</span>
                次，建议核对订单号后再确认补发。
              </div>
            </div>

            <!-- Verified / Returned Status Banner + 7-Day Correction Dropdown -->
            <div
              v-if="activeClaim.status === 'VERIFIED'"
              class="rounded-[10px] border px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-2"
              :class="activeClaim.outcome === 'STILL_RETURNED'
                ? 'border-[#D1D5DB] bg-[#F3F4F6]'
                : 'border-[#A7F3D0] bg-[#ECFDF5]'"
            >
              <div class="flex items-start gap-2.5 min-w-0 flex-1">
                <AlertTriangle
                  v-if="activeClaim.outcome === 'STILL_RETURNED'"
                  class="w-4 h-4 text-[#6B7280] shrink-0 mt-0.5"
                />
                <CheckCircle2
                  v-else
                  class="w-4 h-4 text-[#059669] shrink-0 mt-0.5"
                />
                <div class="min-w-0">
                  <p
                    class="text-xs font-semibold m-0"
                    :class="activeClaim.outcome === 'STILL_RETURNED' ? 'text-[#374151]' : 'text-[#065F46]'"
                  >
                    {{
                      activeClaim.outcome === 'STILL_RETURNED'
                        ? `已标为「客户最终仍退货」· 该单止损净额已从账本扣回（计为 ${currencySymbol}0.00）`
                        : '该口令已完成核销，请勿重复补发'
                    }}
                  </p>
                  <p
                    class="text-[11px] m-0 mt-0.5"
                    :class="activeClaim.outcome === 'STILL_RETURNED' ? 'text-[#6B7280]' : 'text-[#047857]'"
                  >
                    核销时间：{{ formatDateTime(activeClaim.verified_at) }}
                    <span v-if="activeClaim.verified_by"> · 操作员：{{ activeClaim.verified_by }}</span>
                  </p>
                </div>
              </div>

              <!-- Secondary Correction Dropdown -->
              <div ref="outcomeDropdownRef" class="relative shrink-0">
                <button
                  type="button"
                  :disabled="outcomeLoading"
                  class="h-9 min-[600px]:h-7 px-3 min-[600px]:px-2.5 rounded-[6px] border border-[#D1D5DB] bg-white hover:bg-[#F9FAFB] text-xs min-[600px]:text-[11px] font-medium text-[#374151] inline-flex items-center gap-1 transition cursor-pointer"
                  @click.stop="outcomeMenuOpen = !outcomeMenuOpen"
                >
                  <span>{{ outcomeLoading ? '更新中...' : '核销纠错' }}</span>
                  <ChevronDown class="w-3 h-3" />
                </button>

                <div
                  v-if="outcomeMenuOpen"
                  class="absolute right-0 top-10 min-[600px]:top-8 z-30 w-60 max-w-[calc(100vw-2rem)] rounded-[10px] border border-[#E5E7EB] bg-white shadow-lg p-1.5 space-y-1"
                >
                  <div v-if="!within7Days" class="px-2.5 py-2 text-[11px] text-[#9CA3AF]">
                    该工单已超过 7 天纠错窗口，不可修改结果。
                  </div>
                  <template v-else>
                    <button
                      v-if="activeClaim.outcome !== 'STILL_RETURNED'"
                      type="button"
                      class="w-full text-left px-2.5 py-2 rounded-[6px] hover:bg-[#F9FAFB] text-xs text-[#111827] transition cursor-pointer"
                      @click="handleChangeOutcome('STILL_RETURNED')"
                    >
                      <div class="font-medium">标记“客户最终仍退货”</div>
                      <div class="text-[11px] text-[#6B7280] mt-0.5">不计入省钱净额，账本实时扣回</div>
                    </button>
                    <button
                      v-else
                      type="button"
                      class="w-full text-left px-2.5 py-2 rounded-[6px] hover:bg-[#ECFDF5] text-xs text-[#065F46] transition cursor-pointer"
                      @click="handleChangeOutcome('INTERCEPTED_RETURN')"
                    >
                      <div class="font-medium">恢复为“有效拦截退货”</div>
                      <div class="text-[11px] text-[#047857] mt-0.5">重新计入省钱账本净额</div>
                    </button>

                    <div class="h-px bg-[#E5E7EB] my-1" />

                    <button
                      type="button"
                      class="w-full text-left px-2.5 py-2 rounded-[6px] hover:bg-[#FEF2F2] text-xs text-[#B91C1C] transition cursor-pointer inline-flex items-center gap-1.5"
                      @click="openUnverifyConfirm"
                    >
                      <Undo2 class="w-3.5 h-3.5 shrink-0" />
                      <span>误点核销，撤回为待核销</span>
                    </button>
                  </template>
                </div>
              </div>
            </div>

            <!-- Header Strip: Code + Copy Code + Status + Courier Remark Copy -->
            <div class="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-[#E5E7EB]">
              <div class="flex items-center gap-2 min-w-0 flex-wrap">
                <span class="ak-num text-2xl font-bold tracking-widest text-[#111827]">
                  {{ activeClaim.code }}
                </span>
                <button
                  type="button"
                  title="复制 4 位口令"
                  class="h-8 min-[600px]:h-6.5 px-2.5 min-[600px]:px-2 rounded-[6px] border border-[#E5E7EB] bg-[#F9FAFB] hover:bg-[#F3F4F6] text-[11px] font-medium text-[#374151] inline-flex items-center gap-1 transition cursor-pointer"
                  @click="copyText(activeClaim.code, 'code')"
                >
                  <Check v-if="copiedTarget === 'code'" class="w-3 h-3 text-[#059669]" />
                  <Copy v-else class="w-3 h-3 text-[#6B7280]" />
                  <span>{{ copiedTarget === 'code' ? '已复制' : '复制口令' }}</span>
                </button>
                <span
                  class="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-medium whitespace-nowrap"
                  :class="detailStatusPillClass(activeClaim)"
                >
                  <span
                    class="w-1.5 h-1.5 rounded-full"
                    :class="detailStatusDotClass(activeClaim)"
                  />
                  {{ detailStatusText(activeClaim) }}
                </span>
              </div>

              <div class="flex items-center gap-2 shrink-0 flex-wrap">
                <div
                  v-if="activeClaim.remark"
                  class="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[6px] border border-[#E5E7EB] bg-[#F9FAFB] text-xs text-[#374151]"
                >
                  <span class="text-[#6B7280]">单号/备注:</span>
                  <span class="ak-num font-semibold text-[#111827] max-w-[150px] truncate">
                    {{ activeClaim.remark }}
                  </span>
                  <button
                    type="button"
                    class="text-[#2563EB] hover:text-[#1D4ED8] text-[11px] font-medium cursor-pointer ml-1"
                    @click="copyText(activeClaim.remark || '', 'remark')"
                  >
                    {{ copiedTarget === 'remark' ? '已复制' : '复制单号' }}
                  </button>
                </div>
                <span class="text-xs text-[#6B7280] tabular-nums">
                  提交于 {{ formatDateTime(activeClaim.created_at) }}
                </span>
              </div>
            </div>

            <!-- Key-Value Metadata + Honest Accounting Strip -->
            <dl class="grid grid-cols-1 sm:grid-cols-2 gap-x-6 gap-y-2.5 text-sm">
              <div class="min-w-0">
                <dt class="text-[11px] font-medium text-[#6B7280]">对应机型</dt>
                <dd class="mt-0.5 font-medium text-[#111827] m-0 flex items-center gap-1.5 flex-wrap">
                  <span>{{ activeClaim.product_name }}</span>
                  <span
                    v-if="showSeparateModelCode(activeClaim.product_name, activeClaim.model_code)"
                    class="text-xs ak-num text-[#6B7280]"
                  >
                    ({{ activeClaim.model_code }})
                  </span>
                </dd>
              </div>
              <div class="min-w-0">
                <dt class="text-[11px] font-medium text-[#6B7280]">申请补发配件</dt>
                <dd class="mt-0.5 font-semibold text-[#2563EB] m-0">
                  {{ activeClaim.part_name }}
                </dd>
              </div>
              <div class="min-w-0">
                <dt class="text-[11px] font-medium text-[#6B7280]">故障来源链路</dt>
                <dd class="mt-0.5 text-xs text-[#374151] m-0">
                  <span class="font-medium text-[#111827]">{{ formatFaultTrace(activeClaim.fault_trace).label }}</span>
                  <span
                    v-if="formatFaultTrace(activeClaim.fault_trace).rawCode"
                    class="ml-1.5 ak-num text-[11px] text-[#9CA3AF]"
                  >
                    ({{ formatFaultTrace(activeClaim.fault_trace).rawCode }})
                  </span>
                </dd>
              </div>
              <div class="min-w-0">
                <dt class="text-[11px] font-medium text-[#6B7280]">工单编号</dt>
                <dd class="mt-0.5 ak-num text-xs text-[#6B7280] truncate m-0">
                  {{ activeClaim.id }}
                </dd>
              </div>
            </dl>

            <!-- Honest 3-Column Accounting Summary for This Ticket -->
            <div class="grid grid-cols-3 gap-2 rounded-[10px] border border-[#E5E7EB] bg-[#F9FAFB] px-3 py-2">
              <div class="min-w-0">
                <div class="text-[10px] text-[#6B7280] truncate">预估整机止损</div>
                <div class="text-[11px] min-[600px]:text-xs font-semibold text-[#111827] tabular-nums mt-0.5">
                  {{ currencySymbol }}{{ formatMoney(activeClaim.return_loss_avoided) }}
                </div>
              </div>
              <div class="min-w-0 border-l border-[#E5E7EB] pl-2 min-[600px]:pl-2.5">
                <div class="text-[10px] text-[#6B7280] truncate">补件成本扣除</div>
                <div class="text-[11px] min-[600px]:text-xs font-semibold text-[#374151] tabular-nums mt-0.5">
                  -{{ currencySymbol }}{{ formatMoney(activeClaim.spare_part_cost) }}
                </div>
              </div>
              <div class="min-w-0 border-l border-[#E5E7EB] pl-2 min-[600px]:pl-2.5">
                <div class="text-[10px] text-[#6B7280] truncate">本单净省金额</div>
                <div
                  class="text-[11px] min-[600px]:text-xs font-bold tabular-nums mt-0.5"
                  :class="activeClaim.outcome === 'STILL_RETURNED'
                    ? 'text-[#9CA3AF] line-through'
                    : activeClaim.status === 'VERIFIED'
                      ? 'text-[#059669]'
                      : 'text-[#111827]'"
                >
                  {{
                    activeClaim.outcome === 'STILL_RETURNED'
                      ? `${currencySymbol}0.00 (已扣回)`
                      : `${currencySymbol}${formatMoney(computedNetSaved(activeClaim))}`
                  }}
                </div>
              </div>
            </div>

            <!-- Buyer Photo Evidence + AI Visual Audit Note -->
            <div class="grid grid-cols-1 lg:grid-cols-[minmax(0,260px)_1fr] gap-3 items-start">
              <div class="min-w-0">
                <div class="text-[11px] font-medium text-[#6B7280] mb-1.5">
                  买家实拍照片（点击进入旋转/缩放核验台）
                </div>
                <button
                  type="button"
                  class="group relative w-full h-56 min-[600px]:h-44 rounded-[10px] overflow-hidden border border-[#E5E7EB] bg-[#F9FAFB] block cursor-pointer"
                  @click="openLightbox"
                >
                  <img
                    :src="activeClaim.photo_url"
                    alt="买家实拍凭证"
                    class="w-full h-full object-contain group-hover:scale-[1.02] transition duration-200"
                  />
                  <span class="absolute bottom-2 right-2 px-2 py-1 rounded-[6px] bg-black/70 text-white text-[11px] inline-flex items-center gap-1 opacity-90 group-hover:opacity-100">
                    <ZoomIn class="w-3 h-3" />
                    旋转/放大核验
                  </span>
                </button>
              </div>

              <div class="min-w-0 space-y-2.5">
                <div
                  v-if="activeClaim.ai_audit_note"
                  class="rounded-[10px] border border-[#E5E7EB] bg-[#F9FAFB] p-3"
                >
                  <div class="flex items-center gap-1.5 text-[11px] font-semibold text-[#374151] mb-1">
                    <Sparkles class="w-3.5 h-3.5 text-[#2563EB]" />
                    <span>AI 视觉初审（仅供参考）</span>
                  </div>
                  <p class="text-xs text-[#374151] leading-5 m-0">
                    {{ cleanAiAuditNote(activeClaim.ai_audit_note) }}
                  </p>
                </div>

                <div
                  v-else
                  class="rounded-[10px] border border-dashed border-[#E5E7EB] bg-[#F9FAFB]/60 p-3 text-xs text-[#9CA3AF]"
                >
                  该工单暂未附带 AI 视觉初审摘要，请结合左侧实拍大图核验配件缺损。
                </div>
              </div>
            </div>
          </div>

          <!-- 3. Bottom Docked Action Footer + Reply Script -->
          <div
            class="shrink-0 border-t border-[#E5E7EB] bg-[#F9FAFB] px-3 min-[600px]:px-4 sm:px-5 py-2.5 min-[600px]:py-3 space-y-2.5"
            :class="!auth.isOwner ? 'pb-[max(0.75rem,env(safe-area-inset-bottom))] min-[600px]:pb-3' : ''"
          >
            <!-- Courier / Remark Input + Verify Action -->
            <div class="flex flex-col min-[600px]:flex-row min-[600px]:flex-wrap min-[600px]:items-center gap-2">
              <div class="w-full min-[600px]:flex-1 min-[600px]:min-w-[200px] flex items-center gap-1.5">
                <input
                  v-model="remarkInput"
                  type="text"
                  maxlength="200"
                  placeholder="输入快递单号或客服备注（回车直存）"
                  class="flex-1 min-w-0 h-11 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E7EB] bg-white text-[16px] min-[600px]:text-xs text-[#111827] placeholder:text-xs placeholder-[#9CA3AF] focus:outline-none focus:border-[#2563EB]"
                  @keyup.enter="handleSaveRemark"
                />
                <button
                  type="button"
                  :disabled="savingRemark"
                  class="h-11 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E7EB] bg-white hover:bg-[#F3F4F6] disabled:opacity-50 text-xs font-medium text-[#374151] transition cursor-pointer shrink-0 whitespace-nowrap"
                  @click="handleSaveRemark"
                >
                  {{ savingRemark ? '保存中' : '保存备注' }}
                </button>
                <button
                  v-if="activeClaim.remark?.trim()"
                  type="button"
                  class="h-11 min-[600px]:h-9 px-2.5 rounded-[8px] border border-[#E5E7EB] bg-white hover:bg-[#F3F4F6] text-xs font-medium text-[#2563EB] transition cursor-pointer shrink-0 whitespace-nowrap inline-flex items-center gap-1"
                  @click="copyText(activeClaim.remark || '', 'remark')"
                >
                  <Check v-if="copiedTarget === 'remark'" class="w-3.5 h-3.5 text-[#059669]" />
                  <Copy v-else class="w-3.5 h-3.5" />
                  <span>{{ copiedTarget === 'remark' ? '已复制' : '复制单号' }}</span>
                </button>
              </div>

              <button
                v-if="activeClaim.status === 'PENDING'"
                type="button"
                :disabled="verifyLoading"
                class="w-full min-[600px]:w-auto h-11 min-[600px]:h-9 px-4 rounded-[8px] bg-[#111827] hover:bg-[#1F2937] disabled:opacity-50 text-white text-sm min-[600px]:text-xs font-semibold inline-flex items-center justify-center gap-1.5 transition cursor-pointer shrink-0 whitespace-nowrap"
                @click="handleVerifyAndCopy"
              >
                <CheckCircle2 class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5" />
                <span>{{ verifyLoading ? '核销处理中...' : '确认核销并复制话术' }}</span>
              </button>
              <button
                v-else-if="activeClaim.outcome !== 'STILL_RETURNED'"
                type="button"
                class="w-full min-[600px]:w-auto h-11 min-[600px]:h-9 px-3.5 rounded-[8px] bg-[#111827] hover:bg-[#1F2937] text-white text-sm min-[600px]:text-xs font-medium inline-flex items-center justify-center gap-1.5 transition cursor-pointer shrink-0 whitespace-nowrap"
                @click="copyText(currentReplyScript, 'script')"
              >
                <Check v-if="copiedTarget === 'script'" class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5 text-[#34D399]" />
                <Copy v-else class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5" />
                <span>{{ copiedTarget === 'script' ? '已复制话术' : '复制安抚话术' }}</span>
              </button>
              <span
                v-else
                class="w-full min-[600px]:w-auto h-11 min-[600px]:h-9 px-3 rounded-[8px] border border-[#D1D5DB] bg-[#E5E7EB]/60 text-xs font-medium text-[#6B7280] inline-flex items-center justify-center shrink-0 whitespace-nowrap"
              >
                已标记仍退货（账本已扣回）
              </span>
            </div>

            <!-- Bilingual Script Strip (Visible for VERIFIED & Previewable) -->
            <div
              v-if="activeClaim.status === 'VERIFIED'"
              class="rounded-[8px] border border-[#E5E7EB] bg-white px-3 py-2 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
            >
              <div class="min-w-0 flex-1">
                <div class="flex items-center gap-2 mb-1">
                  <span class="text-[11px] font-semibold text-[#6B7280]">安抚回复话术（Ctrl+V 发给买家）</span>
                  <div class="inline-flex items-center rounded border border-[#E5E7EB] bg-[#F3F4F6] p-0.5">
                    <button
                      type="button"
                      class="px-2 py-0.5 rounded text-[10px] font-medium transition cursor-pointer"
                      :class="scriptLang === 'zh' ? 'bg-white text-[#111827] shadow-2xs' : 'text-[#6B7280] hover:text-[#111827]'"
                      @click="scriptLang = 'zh'"
                    >
                      中文
                    </button>
                    <button
                      type="button"
                      class="px-2 py-0.5 rounded text-[10px] font-medium transition cursor-pointer"
                      :class="scriptLang === 'en' ? 'bg-white text-[#111827] shadow-2xs' : 'text-[#6B7280] hover:text-[#111827]'"
                      @click="scriptLang = 'en'"
                    >
                      EN
                    </button>
                  </div>
                </div>
                <p class="text-xs text-[#111827] leading-5 m-0 break-words">
                  {{ currentReplyScript }}
                </p>
              </div>
              <button
                type="button"
                class="w-full min-[600px]:w-auto h-9 min-[600px]:h-7 px-2.5 rounded-[6px] border border-[#E5E7EB] bg-[#F9FAFB] hover:bg-[#F3F4F6] text-xs min-[600px]:text-[11px] font-medium text-[#374151] inline-flex items-center justify-center gap-1 transition cursor-pointer shrink-0 self-start sm:self-center"
                @click="copyText(currentReplyScript, 'script')"
              >
                <Check v-if="copiedTarget === 'script'" class="w-3 h-3 text-[#059669]" />
                <Copy v-else class="w-3 h-3" />
                <span>{{ copiedTarget === 'script' ? '已复制' : '复制话术' }}</span>
              </button>
            </div>
          </div>
        </template>

        <!-- Empty Inspector State -->
        <div
          v-else
          class="flex-1 flex flex-col items-center justify-center p-8 text-center text-[#9CA3AF]"
        >
          <Search class="w-8 h-8 mb-2 opacity-40" />
          <p class="text-sm font-medium text-[#6B7280] m-0">输入 4 位口令或从左侧队列选择工单</p>
          <p class="text-xs text-[#9CA3AF] mt-1 m-0">
            快捷键：<kbd class="px-1.5 py-0.5 rounded border border-[#E5E7EB] bg-[#F9FAFB] ak-num">/</kbd> 或
            <kbd class="px-1.5 py-0.5 rounded border border-[#E5E7EB] bg-[#F9FAFB] ak-num">Ctrl+K</kbd> 快速聚焦查询，
            <kbd class="px-1.5 py-0.5 rounded border border-[#E5E7EB] bg-[#F9FAFB] ak-num">↑ ↓</kbd> 切换工单
          </p>
        </div>
      </section>
    </div>

    <!-- 4. Professional Photo Inspection Lightbox -->
    <div
      v-if="previewPhotoUrl"
      class="fixed inset-0 z-50 bg-black/88 backdrop-blur-xs flex flex-col select-none"
      @click.self="closeLightbox"
    >
      <!-- Lightbox Top Control Bar -->
      <div class="shrink-0 min-h-13 pt-[max(0.5rem,env(safe-area-inset-top))] pb-2 min-[600px]:py-2 px-3 min-[600px]:px-4 border-b border-white/10 bg-black/50 flex flex-wrap items-center justify-between gap-2 text-white">
        <div class="flex items-center gap-2 min-w-0">
          <span class="text-xs font-semibold truncate">
            核验实拍图{{ activeClaim ? ` · ${activeClaim.code}` : '' }}
          </span>
          <span class="text-[11px] ak-num text-white/60 hidden sm:inline">
            {{ Math.round(lightboxZoom * 100) }}% · {{ ((lightboxRotation % 360) + 360) % 360 }}°
          </span>
        </div>

        <div class="flex items-center gap-1.5 flex-wrap">
          <button
            type="button"
            title="逆时针旋转 90°"
            aria-label="逆时针旋转 90°"
            class="h-11 min-w-[44px] min-[600px]:h-8 min-[600px]:min-w-0 px-2.5 rounded-[6px] bg-white/10 hover:bg-white/20 text-xs text-white inline-flex items-center justify-center gap-1 cursor-pointer"
            @click="rotateLightbox(-90)"
          >
            <RotateCcw class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5" />
            <span class="hidden sm:inline">左转90°</span>
          </button>
          <button
            type="button"
            title="顺时针旋转 90°"
            aria-label="顺时针旋转 90°"
            class="h-11 min-w-[44px] min-[600px]:h-8 min-[600px]:min-w-0 px-2.5 rounded-[6px] bg-white/10 hover:bg-white/20 text-xs text-white inline-flex items-center justify-center gap-1 cursor-pointer"
            @click="rotateLightbox(90)"
          >
            <RotateCw class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5" />
            <span class="hidden sm:inline">右转90°</span>
          </button>

          <div class="inline-flex items-center bg-white/10 rounded-[6px] p-0.5 h-11 min-[600px]:h-8">
            <button
              v-for="scale in [1, 1.5, 2]"
              :key="scale"
              type="button"
              class="h-10 min-w-[42px] min-[600px]:h-7 min-[600px]:min-w-0 px-2 rounded text-[11px] ak-num transition cursor-pointer inline-flex items-center justify-center"
              :class="Math.abs(lightboxZoom - scale) < 0.05 ? 'bg-white text-[#111827] font-semibold' : 'text-white/80 hover:text-white'"
              @click="setLightboxZoom(scale)"
            >
              {{ scale * 100 }}%
            </button>
          </div>

          <button
            type="button"
            class="h-11 min-w-[44px] min-[600px]:h-8 min-[600px]:min-w-0 px-2.5 rounded-[6px] bg-white/10 hover:bg-white/20 text-xs text-white inline-flex items-center justify-center cursor-pointer"
            @click="resetLightboxView"
          >
            复位
          </button>

          <a
            :href="previewPhotoUrl"
            target="_blank"
            rel="noopener noreferrer"
            aria-label="查看原图"
            class="h-11 min-w-[44px] min-[600px]:h-8 min-[600px]:min-w-0 px-2.5 rounded-[6px] bg-white/10 hover:bg-white/20 text-xs text-white inline-flex items-center justify-center gap-1 no-underline"
          >
            <ExternalLink class="w-4 h-4 min-[600px]:w-3.5 min-[600px]:h-3.5" />
            <span class="hidden sm:inline">原图</span>
          </a>

          <button
            type="button"
            aria-label="关闭大图"
            class="h-11 w-11 min-[600px]:h-8 min-[600px]:w-8 rounded-[6px] bg-white/15 hover:bg-white/25 text-white inline-flex items-center justify-center cursor-pointer ml-0.5 min-[600px]:ml-1"
            @click="closeLightbox"
          >
            <X class="w-4 h-4" />
          </button>
        </div>
      </div>

      <!-- Lightbox Center Stage (Wheel Zoom + Drag Pan) -->
      <div
        class="flex-1 min-h-0 flex items-center justify-center overflow-hidden p-4 relative"
        @wheel.prevent="onLightboxWheel"
        @click.self="closeLightbox"
      >
        <img
          :src="previewPhotoUrl"
          alt="买家实拍凭证大图"
          draggable="false"
          class="max-w-full max-h-full object-contain rounded shadow-2xl transition-transform duration-150 touch-none"
          :class="lightboxZoom > 1 ? 'cursor-grab active:cursor-grabbing' : 'cursor-default'"
          :style="{
            transform: `translate(${lightboxPan.x}px, ${lightboxPan.y}px) scale(${lightboxZoom}) rotate(${lightboxRotation}deg)`,
          }"
          @pointerdown="startLightboxPan"
          @pointermove="moveLightboxPan"
          @pointerup="endLightboxPan"
          @pointercancel="endLightboxPan"
        />
      </div>

      <!-- Lightbox Bottom Verification Context Bar -->
      <div
        v-if="activeClaim"
        class="shrink-0 border-t border-white/10 bg-black/70 px-4 pt-3 pb-[max(0.75rem,env(safe-area-inset-bottom))] min-[600px]:py-3 flex flex-col min-[600px]:flex-row min-[600px]:flex-wrap items-stretch min-[600px]:items-center justify-between gap-2.5 min-[600px]:gap-3 text-white"
      >
        <div class="min-w-0 flex-1 space-y-0.5">
          <div class="flex items-center gap-2 flex-wrap text-xs">
            <span class="ak-num font-bold text-sm tracking-wider text-white">{{ activeClaim.code }}</span>
            <span class="px-1.5 py-0.5 rounded bg-white/15 text-white/90 text-[11px]">
              {{ activeClaim.part_name }}
            </span>
            <span
              v-if="(activeClaim.dup_claim_count ?? 0) > 0"
              class="px-1.5 py-0.5 rounded bg-[#D97706]/90 text-white text-[11px] font-medium"
            >
              同设备近 30 天第 {{ (activeClaim.dup_claim_count || 0) + 1 }} 次申领
            </span>
          </div>
          <p v-if="activeClaim.ai_audit_note" class="text-[11px] text-white/75 m-0 truncate">
            AI 初审：{{ cleanAiAuditNote(activeClaim.ai_audit_note) }}
          </p>
        </div>

        <div class="flex items-center gap-2 shrink-0 w-full min-[600px]:w-auto">
          <button
            v-if="activeClaim.status === 'PENDING'"
            type="button"
            :disabled="verifyLoading"
            class="w-full min-[600px]:w-auto h-11 min-[600px]:h-9 px-4 rounded-[8px] bg-[#2563EB] hover:bg-[#1D4ED8] disabled:opacity-50 text-white text-sm min-[600px]:text-xs font-semibold inline-flex items-center justify-center gap-1.5 transition cursor-pointer whitespace-nowrap"
            @click="handleVerifyAndCopy"
          >
            <CheckCircle2 class="w-4 h-4" />
            <span>{{ verifyLoading ? '核销中...' : '确认核销并复制话术' }}</span>
          </button>
          <span
            v-else
            class="w-full min-[600px]:w-auto h-10 min-[600px]:h-8 px-3 rounded-[8px] bg-white/10 text-xs font-medium text-white/90 inline-flex items-center justify-center gap-1.5"
          >
            <CheckCircle2 class="w-3.5 h-3.5 text-[#34D399]" />
            {{ activeClaim.outcome === 'STILL_RETURNED' ? '已标记仍退货' : '已核销' }}
          </span>
        </div>
      </div>
    </div>

    <!-- 5. Unverify Secondary Confirmation Modal -->
    <div
      v-if="unverifyConfirmVisible"
      class="fixed inset-0 z-50 bg-black/45 flex items-center justify-center p-4"
      @click.self="unverifyConfirmVisible = false"
    >
      <div class="w-full max-w-sm rounded-[12px] border border-[#E5E7EB] bg-white shadow-xl p-5 space-y-4">
        <div class="flex items-start gap-3">
          <div class="w-9 h-9 rounded-full bg-[#FEF2F2] text-[#DC2626] flex items-center justify-center shrink-0">
            <AlertTriangle class="w-5 h-5" />
          </div>
          <div class="min-w-0">
            <h3 class="text-sm font-semibold text-[#111827] m-0">确认撤回为「待核销」？</h3>
            <p class="text-xs text-[#6B7280] leading-5 mt-1 m-0">
              撤回后口令 <span class="ak-num font-bold text-[#111827]">{{ activeClaim?.code }}</span> 将恢复为待核销状态，其已计入的止损金额将从省钱看板同步移除。
            </p>
          </div>
        </div>
        <div class="flex items-center justify-end gap-2 pt-1">
          <button
            type="button"
            :disabled="outcomeLoading"
            class="h-8.5 px-3.5 rounded-[8px] border border-[#E5E7EB] bg-white hover:bg-[#F9FAFB] text-xs font-medium text-[#374151] cursor-pointer"
            @click="unverifyConfirmVisible = false"
          >
            取消
          </button>
          <button
            type="button"
            :disabled="outcomeLoading"
            class="h-8.5 px-3.5 rounded-[8px] bg-[#DC2626] hover:bg-[#B91C1C] disabled:opacity-50 text-xs font-semibold text-white cursor-pointer"
            @click="confirmUnverify"
          >
            {{ outcomeLoading ? '撤回中...' : '确认撤回' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  AlertCircle,
  AlertTriangle,
  ArrowLeft,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  ChevronUp,
  Copy,
  Download,
  ExternalLink,
  RefreshCw,
  RotateCcw,
  RotateCw,
  Search,
  ShieldAlert,
  SlidersHorizontal,
  Sparkles,
  Undo2,
  X,
  ZoomIn,
} from 'lucide-vue-next'
import { useMessage } from 'naive-ui'
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useAuthStore } from '../stores/useAuthStore'
import type {
  ClaimOutcome,
  ClaimsFilterStatus,
  MerchantClaimDTO,
  MerchantClaimsSummaryResponse,
  MerchantModelOption,
} from '../types'
import {
  ApiError,
  apiExportClaimsCsv,
  apiGetClaimsSummary,
  apiListClaims,
  apiListMerchantModels,
  apiLookupClaim,
  apiPatchClaimOutcome,
  apiUpdateClaimRemark,
  apiVerifyClaim,
} from '../utils/api'

const PAGE_SIZE = 20

const message = useMessage()
const auth = useAuthStore()
const route = useRoute()

const contextTargetReady = ref(false)
const searchInputRef = ref<HTMLInputElement | null>(null)
const queueListRef = ref<HTMLElement | null>(null)
const outcomeDropdownRef = ref<HTMLElement | null>(null)

const codeInput = ref('')
const lookupLoading = ref(false)
const lookupError = ref('')
const activeClaim = ref<MerchantClaimDTO | null>(null)
const remarkInput = ref('')
const verifyLoading = ref(false)
const savingRemark = ref(false)
const outcomeLoading = ref(false)
const listLoading = ref(false)
const loadingMore = ref(false)
const exportLoading = ref(false)

const claimsList = ref<MerchantClaimDTO[]>([])
const lastPageFull = ref(false)
const summaryLoaded = ref(false)
const summary = ref<MerchantClaimsSummaryResponse>({
  total: 0,
  pending: 0,
  verified: 0,
  still_returned: 0,
  effective_verified: 0,
})
let queueSeq = 0
let summarySeq = 0

const currencySymbol = computed(() => (auth.merchant?.currency === 'USD' ? '$' : '¥'))

const displaySummary = computed<MerchantClaimsSummaryResponse>(() => {
  const local = computeSummaryFromList(claimsList.value)
  if (
    statusFilter.value === 'ALL' &&
    !lastPageFull.value &&
    !listLoading.value &&
    (claimsList.value.length > 0 || summaryLoaded.value)
  ) {
    return local
  }
  const pending =
    statusFilter.value === 'PENDING' && !lastPageFull.value && !listLoading.value
      ? local.pending
      : Math.max(summary.value.pending, local.pending)
  const verified =
    statusFilter.value === 'VERIFIED' && !lastPageFull.value && !listLoading.value
      ? local.verified
      : Math.max(summary.value.verified, local.verified)
  const still_returned =
    statusFilter.value === 'STILL_RETURNED' && !lastPageFull.value && !listLoading.value
      ? local.still_returned
      : Math.max(summary.value.still_returned, local.still_returned)
  const effective_verified = Math.max(summary.value.effective_verified, local.effective_verified)
  const total = Math.max(summary.value.total, local.total, pending + verified)
  return {
    total,
    pending,
    verified,
    still_returned,
    effective_verified,
  }
})

const filteredTotal = computed(() => {
  const raw =
    statusFilter.value === 'PENDING'
      ? displaySummary.value.pending
      : statusFilter.value === 'VERIFIED'
        ? displaySummary.value.verified
        : statusFilter.value === 'STILL_RETURNED'
          ? displaySummary.value.still_returned
          : displaySummary.value.total
  return Math.max(raw, claimsList.value.length)
})

const hasMore = computed(() => lastPageFull.value && claimsList.value.length < filteredTotal.value)
const lastSyncedText = ref('')
let lastSyncAt = 0

const statusFilter = ref<ClaimsFilterStatus>('ALL')
const modelFilter = ref('')
const keywordInput = ref('')
const mobileSearchInput = ref('')
const modelOptions = ref<MerchantModelOption[]>([])
const queueCollapsed = ref(false)
const mobileView = ref<'list' | 'detail'>('list')
const selectedModelFilterLabel = computed(() => {
  if (!modelFilter.value) return '全部机型'
  const found = modelOptions.value.find((m) => m.id === modelFilter.value)
  return found ? `${found.code} · ${found.name}` : '全部机型'
})
const scriptLang = ref<'zh' | 'en'>('zh')
const copiedTarget = ref<'' | 'code' | 'remark' | 'script'>('')
let copyResetTimer: ReturnType<typeof setTimeout> | null = null
let keywordDebounceTimer: ReturnType<typeof setTimeout> | null = null

const outcomeMenuOpen = ref(false)
const unverifyConfirmVisible = ref(false)

// Lightbox states
const previewPhotoUrl = ref('')
const lightboxRotation = ref(0)
const lightboxZoom = ref(1)
const lightboxPan = ref({ x: 0, y: 0 })
let panDragging = false
let panStart = { x: 0, y: 0 }
let panOrigin = { x: 0, y: 0 }

const statusFilters: Array<{ value: ClaimsFilterStatus; label: string }> = [
  { value: 'ALL', label: '全部' },
  { value: 'PENDING', label: '待核销' },
  { value: 'VERIFIED', label: '已核销' },
  { value: 'STILL_RETURNED', label: '仍退货' },
]

const currentReplyScript = computed(() => {
  if (!activeClaim.value) return ''
  return scriptLang.value === 'en'
    ? activeClaim.value.reply_script_en
    : activeClaim.value.reply_script_zh
})

const within7Days = computed(() => {
  if (!activeClaim.value) return false
  const anchorIso = activeClaim.value.verified_at || activeClaim.value.created_at
  const ts = Date.parse(anchorIso)
  if (Number.isNaN(ts)) return true
  return Date.now() - ts <= 7 * 24 * 60 * 60 * 1000
})

function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function formatShortTime(iso: string | null | undefined): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function formatClock(date: Date): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}`
}

function formatMoney(val: number | undefined): string {
  const num = Number(val ?? 0)
  return Number.isFinite(num) ? num.toFixed(2) : '0.00'
}

function computedNetSaved(claim: MerchantClaimDTO): number {
  if (claim.outcome === 'STILL_RETURNED') return 0
  if (typeof claim.net_saved_amount === 'number') {
    return Math.max(claim.net_saved_amount, 0)
  }
  const loss = Number(claim.return_loss_avoided ?? 0)
  const cost = Number(claim.spare_part_cost ?? 0)
  return Math.max(loss - cost, 0)
}

function queueStatusLabel(item: MerchantClaimDTO): string {
  if (item.outcome === 'STILL_RETURNED') return '仍退货'
  return item.status === 'VERIFIED' ? '已核销' : '待核销'
}

function queueStatusBadgeClass(item: MerchantClaimDTO): string {
  if (item.outcome === 'STILL_RETURNED') return 'bg-[#E5E7EB] text-[#4B5563]'
  return item.status === 'VERIFIED'
    ? 'bg-[#ECFDF5] text-[#059669]'
    : 'bg-[#FFFBEB] text-[#D97706]'
}

function mobileStatusTextClass(item: MerchantClaimDTO): string {
  if (item.outcome === 'STILL_RETURNED') return 'text-[#86909C] font-medium'
  return item.status === 'VERIFIED'
    ? 'text-[#059669] font-medium'
    : 'text-[#D97706] font-semibold'
}

function detailStatusText(item: MerchantClaimDTO): string {
  if (item.outcome === 'STILL_RETURNED') return '已核销 · 客户仍退货'
  return item.status === 'VERIFIED' ? '已核销' : '待核销'
}

function detailStatusPillClass(item: MerchantClaimDTO): string {
  if (item.outcome === 'STILL_RETURNED') return 'bg-[#F3F4F6] text-[#4B5563]'
  return item.status === 'VERIFIED'
    ? 'bg-[#ECFDF5] text-[#059669]'
    : 'bg-[#FFFBEB] text-[#D97706]'
}

function detailStatusDotClass(item: MerchantClaimDTO): string {
  if (item.outcome === 'STILL_RETURNED') return 'bg-[#6B7280]'
  return item.status === 'VERIFIED' ? 'bg-[#059669]' : 'bg-[#D97706]'
}

const FAULT_TRACE_MAP: Record<string, string> = {
  __unboxing__: '开箱点检缺件',
  __service_spare__: '服务页配件申领',
  ro_fault_leak: '接头渗水 / 漏水排查',
  ro_fault_air_lock: '开机气堵 / 嗡嗡响不出水排查',
  ro_fault_filter: '滤芯红灯 / 换芯复位排查',
  h1_e08: '油路断油 / E08 报错排查',
  h1_fault_e08: '油路断油 / E08 报错排查',
  h1_e10: '点火失败 / E10 报错排查',
  h1_fault_e10: '点火失败 / E10 报错排查',
}

function formatFaultTrace(raw: string | null | undefined): { label: string; rawCode?: string } {
  const cleaned = (raw || '').trim()
  if (!cleaned) {
    return { label: '开箱点检 / 直接申领补件' }
  }
  const mapped = FAULT_TRACE_MAP[cleaned.toLowerCase()]
  if (mapped) {
    return { label: mapped }
  }
  if (/^[a-z0-9_:-]+$/i.test(cleaned)) {
    return { label: '故障排查转补件', rawCode: cleaned }
  }
  return { label: cleaned }
}

function showSeparateModelCode(productName: string | null | undefined, modelCode: string | null | undefined): boolean {
  const code = (modelCode || '').trim()
  if (!code) return false
  const name = (productName || '').trim()
  return !name.toLowerCase().includes(code.toLowerCase())
}

function cleanAiAuditNote(note: string | null | undefined): string {
  return (note || '')
    .trim()
    .replace(/^(AI\s*(?:视觉)?初审(?:（仅供参考）|\(仅供参考\))?\s*[:：]\s*)+/i, '')
    .trim()
}

function setCopiedFeedback(target: 'code' | 'remark' | 'script') {
  copiedTarget.value = target
  if (copyResetTimer) clearTimeout(copyResetTimer)
  copyResetTimer = setTimeout(() => {
    copiedTarget.value = ''
  }, 1800)
}

async function copyText(text: string, target: 'code' | 'remark' | 'script', silentToast = false): Promise<boolean> {
  if (!text) return false
  try {
    await navigator.clipboard.writeText(text)
    setCopiedFeedback(target)
    if (!silentToast) {
      const label = target === 'code' ? '口令' : target === 'remark' ? '单号/备注' : '安抚话术'
      message.success(`已复制${label}`)
    }
    return true
  } catch {
    if (!silentToast) {
      message.warning('自动复制受限，请手动选中复制')
    }
    return false
  }
}

function onPasteCode(e: ClipboardEvent) {
  const text = e.clipboardData?.getData('text') || ''
  const cleaned = text.replace(/\s+/g, '').toUpperCase()
  if (cleaned) {
    e.preventDefault()
    codeInput.value = cleaned
    handleLookup()
  }
}

function onMobileSearchInput() {
  keywordInput.value = mobileSearchInput.value
}

function onMobileSearchPaste(e: ClipboardEvent) {
  const text = (e.clipboardData?.getData('text') || '').trim()
  const compact = text.replace(/\s+/g, '').toUpperCase()
  if (/^[A-Z0-9]{4}$/.test(compact)) {
    e.preventDefault()
    mobileSearchInput.value = ''
    codeInput.value = compact
    const hadKeyword = Boolean(keywordInput.value.trim())
    if (hadKeyword) {
      keywordInput.value = ''
      void nextTick(() => {
        if (keywordDebounceTimer) {
          clearTimeout(keywordDebounceTimer)
          keywordDebounceTimer = null
        }
      })
      void Promise.all([
        handleLookup(),
        loadQueue({ reset: true, keepSelection: true, silent: true }),
        loadSummary(),
      ])
    } else {
      void handleLookup()
    }
  }
}

function clearMobileSearch() {
  mobileSearchInput.value = ''
  keywordInput.value = ''
}

function handleMobileSearchSubmit() {
  const compact = mobileSearchInput.value.replace(/\s+/g, '').toUpperCase()
  if (/^[A-Z0-9]{4}$/.test(compact)) {
    mobileSearchInput.value = ''
    codeInput.value = compact
    const hadKeyword = Boolean(keywordInput.value.trim())
    if (hadKeyword) {
      keywordInput.value = ''
      void nextTick(() => {
        if (keywordDebounceTimer) {
          clearTimeout(keywordDebounceTimer)
          keywordDebounceTimer = null
        }
      })
      void Promise.all([
        handleLookup(),
        loadQueue({ reset: true, keepSelection: true, silent: true }),
        loadSummary(),
      ])
    } else {
      void handleLookup()
    }
    return
  }
  keywordInput.value = mobileSearchInput.value.trim()
  if (keywordDebounceTimer) {
    clearTimeout(keywordDebounceTimer)
    keywordDebounceTimer = null
  }
  void Promise.all([
    loadQueue({ reset: true, keepSelection: false }),
    loadSummary(),
  ])
}

function computeSummaryFromList(rows: MerchantClaimDTO[]): MerchantClaimsSummaryResponse {
  let pending = 0
  let verified = 0
  let stillReturned = 0
  let effectiveVerified = 0
  for (const row of rows) {
    if (row.status === 'PENDING') pending += 1
    if (row.status === 'VERIFIED') {
      verified += 1
      if (row.outcome !== 'STILL_RETURNED') {
        effectiveVerified += 1
      }
    }
    if (row.outcome === 'STILL_RETURNED') stillReturned += 1
  }
  return {
    total: rows.length,
    pending,
    verified,
    still_returned: stillReturned,
    effective_verified: effectiveVerified,
  }
}

function selectClaim(claim: MerchantClaimDTO, options: { openMobileDetail?: boolean } = {}) {
  activeClaim.value = claim
  codeInput.value = claim.code
  remarkInput.value = claim.remark || ''
  lookupError.value = ''
  outcomeMenuOpen.value = false
  if (options.openMobileDetail) {
    mobileView.value = 'detail'
  }
}

function backToMobileList() {
  mobileView.value = 'list'
  outcomeMenuOpen.value = false
  lookupError.value = ''
}

function syncClaimIntoQueue(updated: MerchantClaimDTO) {
  const idx = claimsList.value.findIndex((c) => c.code === updated.code || c.id === updated.id)
  if (idx >= 0) {
    claimsList.value[idx] = updated
  }
  if (activeClaim.value && activeClaim.value.code === updated.code) {
    activeClaim.value = updated
    remarkInput.value = updated.remark || ''
  }
}

async function loadSummary() {
  const mySeq = ++summarySeq
  try {
    const data = await apiGetClaimsSummary({
      model_id: modelFilter.value || undefined,
      q: keywordInput.value.trim() || undefined,
    })
    if (mySeq === summarySeq) {
      summary.value = data
      summaryLoaded.value = true
    }
  } catch {
    try {
      const allRows = await apiListClaims({
        limit: 100,
        status: 'ALL',
        model_id: modelFilter.value || undefined,
        q: keywordInput.value.trim() || undefined,
      })
      if (mySeq === summarySeq) {
        summary.value = computeSummaryFromList(allRows)
        summaryLoaded.value = true
      }
    } catch {
      // Keep last summary if both summary and fallback fail
    }
  }
}

async function loadQueue(options: { reset?: boolean; keepSelection?: boolean; silent?: boolean } = {}) {
  const { reset = true, keepSelection = true, silent = false } = options
  const mySeq = ++queueSeq
  if (reset) {
    listLoading.value = true
  } else {
    loadingMore.value = true
  }

  try {
    const offset = reset ? 0 : claimsList.value.length
    const list = await apiListClaims({
      limit: PAGE_SIZE,
      offset,
      status: statusFilter.value,
      model_id: modelFilter.value || undefined,
      q: keywordInput.value.trim() || undefined,
    })
    if (mySeq !== queueSeq) return

    if (reset) {
      claimsList.value = list
    } else {
      const seen = new Set(claimsList.value.map((i) => i.id))
      for (const item of list) {
        if (!seen.has(item.id)) {
          claimsList.value.push(item)
        }
      }
    }

    lastPageFull.value = list.length >= PAGE_SIZE
    if (!summaryLoaded.value && statusFilter.value === 'ALL') {
      summary.value = computeSummaryFromList(claimsList.value)
    }
    const now = new Date()
    lastSyncAt = now.getTime()
    lastSyncedText.value = formatClock(now)

    if (keepSelection && activeClaim.value) {
      const matched = claimsList.value.find((i) => i.code === activeClaim.value?.code)
      if (matched) {
        activeClaim.value = matched
        if (!remarkInput.value) {
          remarkInput.value = matched.remark || ''
        }
      }
    } else if (claimsList.value.length > 0) {
      selectClaim(claimsList.value[0])
    } else if (!keepSelection) {
      activeClaim.value = null
      remarkInput.value = ''
    }
  } catch (err: any) {
    if (mySeq === queueSeq && !silent) {
      message.error(err?.message || '加载核销队列失败')
    }
  } finally {
    if (mySeq === queueSeq) {
      listLoading.value = false
      loadingMore.value = false
    }
  }
}

async function loadMoreClaims() {
  if (loadingMore.value || !hasMore.value) return
  await loadQueue({ reset: false, keepSelection: true })
}

async function handleManualRefresh() {
  await Promise.all([
    loadQueue({ reset: true, keepSelection: true }),
    loadSummary(),
  ])
  message.success('队列已同步')
}

async function changeStatusFilter(next: ClaimsFilterStatus) {
  if (statusFilter.value === next) return
  statusFilter.value = next
  await Promise.all([
    loadQueue({ reset: true, keepSelection: false }),
    loadSummary(),
  ])
}

async function onModelFilterChange() {
  await Promise.all([
    loadQueue({ reset: true, keepSelection: false }),
    loadSummary(),
  ])
}

async function handleLookup() {
  lookupError.value = ''
  const cleaned = codeInput.value.replace(/\s+/g, '').toUpperCase()
  codeInput.value = cleaned
  if (!cleaned) {
    lookupError.value = '请输入 4 位核销口令'
    return
  }

  lookupLoading.value = true
  try {
    const claim = await apiLookupClaim(cleaned)
    selectClaim(claim, { openMobileDetail: true })
    syncClaimIntoQueue(claim)
  } catch (err: any) {
    lookupError.value = err?.message || '未找到该口令对应的补件申请'
  } finally {
    lookupLoading.value = false
  }
}

async function handleVerifyAndCopy() {
  if (!activeClaim.value || activeClaim.value.status !== 'PENDING') return
  const targetCode = activeClaim.value.code
  verifyLoading.value = true
  try {
    const updated = await apiVerifyClaim(targetCode, remarkInput.value)
    syncClaimIntoQueue(updated)
    await Promise.all([
      loadQueue({ reset: true, keepSelection: true, silent: true }),
      loadSummary(),
    ])

    const script = scriptLang.value === 'en' ? updated.reply_script_en : updated.reply_script_zh
    const copiedOk = await copyText(script, 'script', true)
    if (copiedOk) {
      message.success('核销成功！安抚话术已复制，切回千牛/亚马逊 Ctrl+V 即可发送')
    } else {
      message.success('核销成功！请手动复制下方安抚话术回复买家')
    }
  } catch (err: any) {
    if (err instanceof ApiError && err.status === 409) {
      message.warning('该口令此前已核销，已刷新为最新状态')
      codeInput.value = targetCode
      await Promise.all([handleLookup(), loadSummary()])
    } else {
      message.error(err?.message || '核销失败，请稍后重试')
    }
  } finally {
    verifyLoading.value = false
  }
}

async function handleSaveRemark() {
  if (!activeClaim.value) return
  savingRemark.value = true
  try {
    const updated = await apiUpdateClaimRemark(activeClaim.value.code, remarkInput.value)
    syncClaimIntoQueue(updated)
    message.success('备注/快递单号已保存')
  } catch (err: any) {
    message.error(err?.message || '保存备注失败')
  } finally {
    savingRemark.value = false
  }
}

async function handleChangeOutcome(nextOutcome: ClaimOutcome) {
  if (!activeClaim.value) return
  outcomeLoading.value = true
  try {
    const updated = await apiPatchClaimOutcome(activeClaim.value.code, {
      outcome: nextOutcome,
      remark: remarkInput.value,
    })
    outcomeMenuOpen.value = false
    syncClaimIntoQueue(updated)
    await Promise.all([
      loadQueue({ reset: true, keepSelection: true, silent: true }),
      loadSummary(),
    ])
    if (nextOutcome === 'STILL_RETURNED') {
      message.success('已标为「客户最终仍退货」，止损净额已实时扣回')
    } else if (nextOutcome === 'INTERCEPTED_RETURN') {
      message.success('已恢复为「有效拦截退货」')
    } else {
      message.success('已撤回为「待核销」状态')
    }
  } catch (err: any) {
    message.error(err?.message || '纠错操作失败')
  } finally {
    outcomeLoading.value = false
  }
}

function openUnverifyConfirm() {
  outcomeMenuOpen.value = false
  unverifyConfirmVisible.value = true
}

async function confirmUnverify() {
  await handleChangeOutcome('UNVERIFIED')
  unverifyConfirmVisible.value = false
}

async function handleExportCsv() {
  exportLoading.value = true
  try {
    const exportStatus = statusFilter.value === 'ALL' ? undefined : statusFilter.value
    await apiExportClaimsCsv({
      status: exportStatus,
      model_id: modelFilter.value || undefined,
    })
    message.success('对账单 CSV 已开始下载')
  } catch (err: any) {
    message.error(err?.message || '导出失败')
  } finally {
    exportLoading.value = false
  }
}

// Lightbox helpers
function openLightbox() {
  if (!activeClaim.value?.photo_url) return
  previewPhotoUrl.value = activeClaim.value.photo_url
  resetLightboxView()
}

function closeLightbox() {
  previewPhotoUrl.value = ''
  resetLightboxView()
}

function resetLightboxView() {
  lightboxRotation.value = 0
  lightboxZoom.value = 1
  lightboxPan.value = { x: 0, y: 0 }
}

function rotateLightbox(delta: number) {
  lightboxRotation.value += delta
}

function setLightboxZoom(scale: number) {
  lightboxZoom.value = scale
  if (scale <= 1) {
    lightboxPan.value = { x: 0, y: 0 }
  }
}

function onLightboxWheel(e: WheelEvent) {
  const delta = e.deltaY < 0 ? 0.25 : -0.25
  const next = Math.min(3, Math.max(0.5, Number((lightboxZoom.value + delta).toFixed(2))))
  setLightboxZoom(next)
}

function startLightboxPan(e: PointerEvent) {
  if (lightboxZoom.value <= 1) return
  panDragging = true
  panStart = { x: e.clientX, y: e.clientY }
  panOrigin = { ...lightboxPan.value }
  ;(e.currentTarget as HTMLElement | null)?.setPointerCapture?.(e.pointerId)
}

function moveLightboxPan(e: PointerEvent) {
  if (!panDragging) return
  lightboxPan.value = {
    x: panOrigin.x + (e.clientX - panStart.x),
    y: panOrigin.y + (e.clientY - panStart.y),
  }
}

function endLightboxPan() {
  panDragging = false
}

function isEditableElement(target: EventTarget | null): boolean {
  const el = target as HTMLElement | null
  if (!el) return false
  const tag = el.tagName
  return tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT' || el.isContentEditable
}

function stepQueueSelection(direction: 1 | -1) {
  if (claimsList.value.length === 0) return
  const currentIdx = activeClaim.value
    ? claimsList.value.findIndex((c) => c.code === activeClaim.value?.code)
    : -1
  let nextIdx = currentIdx + direction
  if (currentIdx === -1) {
    nextIdx = direction > 0 ? 0 : claimsList.value.length - 1
  } else {
    nextIdx = Math.max(0, Math.min(claimsList.value.length - 1, nextIdx))
  }
  const target = claimsList.value[nextIdx]
  if (!target) return
  selectClaim(target)
  nextTick(() => {
    const row = queueListRef.value?.querySelector(`[data-claim-code="${target.code}"]`) as HTMLElement | null
    row?.scrollIntoView({ block: 'nearest' })
  })
}

function onGlobalKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    if (unverifyConfirmVisible.value) {
      unverifyConfirmVisible.value = false
      return
    }
    if (outcomeMenuOpen.value) {
      outcomeMenuOpen.value = false
      return
    }
    if (previewPhotoUrl.value) {
      closeLightbox()
      return
    }
    if (document.activeElement === searchInputRef.value) {
      searchInputRef.value?.blur()
    }
    return
  }

  const modalOpen = Boolean(
    previewPhotoUrl.value ||
      unverifyConfirmVisible.value ||
      document.querySelector('[aria-modal="true"]'),
  )
  if (modalOpen) return

  if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault()
    searchInputRef.value?.focus()
    searchInputRef.value?.select()
    return
  }

  if (isEditableElement(e.target)) return

  if (!e.metaKey && !e.ctrlKey && !e.altKey && e.key === '/') {
    e.preventDefault()
    searchInputRef.value?.focus()
    searchInputRef.value?.select()
    return
  }

  if (e.key === 'ArrowDown') {
    e.preventDefault()
    stepQueueSelection(1)
  } else if (e.key === 'ArrowUp') {
    e.preventDefault()
    stepQueueSelection(-1)
  }
}

function onDocumentClick(e: MouseEvent) {
  if (!outcomeMenuOpen.value) return
  if (outcomeDropdownRef.value && !outcomeDropdownRef.value.contains(e.target as Node)) {
    outcomeMenuOpen.value = false
  }
}

function onVisibilityChange() {
  if (document.visibilityState !== 'visible') return
  if (Date.now() - lastSyncAt < 2000) return
  void Promise.all([
    loadQueue({ reset: true, keepSelection: true, silent: true }),
    loadSummary(),
  ])
}

async function applyRouteQueryFromUrl() {
  const qStatus = typeof route.query.status === 'string' ? route.query.status.toUpperCase() : ''
  if (qStatus === 'ALL' || qStatus === 'PENDING' || qStatus === 'VERIFIED' || qStatus === 'STILL_RETURNED') {
    statusFilter.value = qStatus as ClaimsFilterStatus
  }
  const qModel = typeof route.query.model_id === 'string' ? route.query.model_id.trim() : ''
  if (qModel) {
    modelFilter.value = qModel
  }

  const qCode = typeof route.query.code === 'string' ? route.query.code.trim() : ''
  if (qCode) {
    codeInput.value = qCode.toUpperCase()
    await handleLookup()
  }
}

watch(keywordInput, () => {
  if (keywordDebounceTimer) clearTimeout(keywordDebounceTimer)
  keywordDebounceTimer = setTimeout(() => {
    void Promise.all([
      loadQueue({ reset: true, keepSelection: mobileView.value === 'detail' }),
      loadSummary(),
    ])
  }, 280)
})

watch(
  () => [route.query.code, route.query.status, route.query.model_id],
  async ([nextCode, nextStatus, nextModel]) => {
    let filterChanged = false
    if (typeof nextStatus === 'string') {
      const normalized = nextStatus.toUpperCase()
      if (
        (normalized === 'ALL' || normalized === 'PENDING' || normalized === 'VERIFIED' || normalized === 'STILL_RETURNED') &&
        normalized !== statusFilter.value
      ) {
        statusFilter.value = normalized as ClaimsFilterStatus
        filterChanged = true
      }
    }
    if (typeof nextModel === 'string' && nextModel.trim() !== modelFilter.value) {
      modelFilter.value = nextModel.trim()
      filterChanged = true
    }
    if (filterChanged) {
      await Promise.all([loadQueue({ reset: true, keepSelection: false }), loadSummary()])
    }
    if (typeof nextCode === 'string' && nextCode.trim()) {
      codeInput.value = nextCode.trim().toUpperCase()
      await handleLookup()
    }
  },
)

onMounted(async () => {
  contextTargetReady.value = true
  window.addEventListener('keydown', onGlobalKeydown)
  document.addEventListener('click', onDocumentClick)
  document.addEventListener('visibilitychange', onVisibilityChange)

  await applyRouteQueryFromUrl()

  const [, , models] = await Promise.all([
    loadQueue({ reset: true, keepSelection: Boolean(activeClaim.value) }),
    loadSummary(),
    apiListMerchantModels(auth.merchant?.id),
  ])
  modelOptions.value = models
})

onUnmounted(() => {
  window.removeEventListener('keydown', onGlobalKeydown)
  document.removeEventListener('click', onDocumentClick)
  document.removeEventListener('visibilitychange', onVisibilityChange)
  if (copyResetTimer) clearTimeout(copyResetTimer)
  if (keywordDebounceTimer) clearTimeout(keywordDebounceTimer)
})
</script>
