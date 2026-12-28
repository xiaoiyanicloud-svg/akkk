<template>
  <div class="space-y-2.5 min-[600px]:space-y-4">
    <!-- Mobile Top 3-Equal Underline Tabs (< 600px, zero scrollbar) -->
    <nav
      class="min-[600px]:hidden -mx-3 -mt-3 mb-2.5 h-10 bg-white border-b border-[#ECEEF2] grid grid-cols-3 px-2 select-none"
      aria-label="部署子菜单"
    >
      <button
        type="button"
        class="relative h-full text-[13px] transition cursor-pointer whitespace-nowrap inline-flex items-center justify-center"
        :class="activeTab === 'sticker' ? 'text-[#1D2129] font-semibold' : 'text-[#86909C] font-medium'"
        @click="activeTab = 'sticker'"
      >
        <span>热敏贴纸</span>
        <span
          v-if="activeTab === 'sticker'"
          class="absolute bottom-0 left-1/2 -translate-x-1/2 w-8 h-[2px] bg-[#111827]"
        />
      </button>
      <button
        type="button"
        class="relative h-full text-[13px] transition cursor-pointer whitespace-nowrap inline-flex items-center justify-center gap-1"
        :class="activeTab === 'alert_compliance' ? 'text-[#1D2129] font-semibold' : 'text-[#86909C] font-medium'"
        @click="activeTab = 'alert_compliance'"
      >
        <span>告警合规</span>
        <span
          v-if="complianceMode === 'AMAZON_PURE_SUPPORT' && amazonWarnCount > 0"
          class="ak-num inline-flex items-center justify-center min-w-[15px] h-[15px] px-1 rounded-full bg-[#D97706] text-white text-[10px] font-bold leading-none"
        >
          {{ amazonWarnCount }}
        </span>
        <span
          v-if="activeTab === 'alert_compliance'"
          class="absolute bottom-0 left-1/2 -translate-x-1/2 w-8 h-[2px] bg-[#111827]"
        />
      </button>
      <button
        type="button"
        class="relative h-full text-[13px] transition cursor-pointer whitespace-nowrap inline-flex items-center justify-center"
        :class="activeTab === 'backup' ? 'text-[#1D2129] font-semibold' : 'text-[#86909C] font-medium'"
        @click="activeTab = 'backup'"
      >
        <span>离线包</span>
        <span
          v-if="activeTab === 'backup'"
          class="absolute bottom-0 left-1/2 -translate-x-1/2 w-8 h-[2px] bg-[#111827]"
        />
      </button>
    </nav>

    <!-- Desktop & Half-Screen Segmented Pill Navigation (>= 600px) -->
    <nav class="hidden min-[600px]:inline-flex items-center bg-[#EAECEF]/85 p-1 rounded-[12px] gap-1 max-w-full overflow-x-auto ak-no-scrollbar" aria-label="部署子菜单">
      <button
        type="button"
        class="px-3.5 py-1.5 rounded-[9px] text-xs transition cursor-pointer whitespace-nowrap"
        :class="
          activeTab === 'sticker'
            ? 'bg-white text-[#111827] font-semibold'
            : 'text-[#6B7280] font-medium hover:text-[#111827]'
        "
        @click="activeTab = 'sticker'"
      >
        热敏贴纸打印
      </button>
      <button
        type="button"
        class="px-3.5 py-1.5 rounded-[9px] text-xs transition cursor-pointer whitespace-nowrap inline-flex items-center gap-1.5"
        :class="
          activeTab === 'alert_compliance'
            ? 'bg-white text-[#111827] font-semibold'
            : 'text-[#6B7280] font-medium hover:text-[#111827]'
        "
        @click="activeTab = 'alert_compliance'"
      >
        <span>群告警与合规</span>
        <span
          v-if="complianceMode === 'AMAZON_PURE_SUPPORT' && amazonWarnCount > 0"
          class="ak-num inline-flex items-center justify-center min-w-[16px] h-[16px] px-1 rounded-full bg-[#D97706] text-white text-[10px] font-semibold"
        >
          {{ amazonWarnCount }}
        </span>
      </button>
      <button
        type="button"
        class="px-3.5 py-1.5 rounded-[9px] text-xs transition cursor-pointer whitespace-nowrap"
        :class="
          activeTab === 'backup'
            ? 'bg-white text-[#111827] font-semibold'
            : 'text-[#6B7280] font-medium hover:text-[#111827]'
        "
        @click="activeTab = 'backup'"
      >
        离线逃生包
      </button>
    </nav>

    <div v-if="loading && !workspace" class="ak-panel p-10 text-center text-xs text-[#6B7280]">
      正在加载数据...
    </div>

    <!-- TAB 1: Thermal Sticker Print (Preview Pinned First on Mobile, Flat Parameter Card Below) -->
    <section v-else-if="workspace && activeTab === 'sticker'">
      <div v-if="!selectedProduct || !selectedChannel" class="ak-panel py-12 px-5 text-center text-xs text-[#6B7280]">
        当前商户暂无机型，请先在「产品指南」创建产品
      </div>

      <div v-else class="grid grid-cols-1 lg:grid-cols-12 gap-2.5 min-[600px]:gap-4 items-start">
        <!-- Parameter Card (order-2 on <1024px so preview appears first on mobile) -->
        <div class="order-2 lg:order-1 lg:col-span-5 ak-panel divide-y divide-[#F2F3F5] overflow-hidden min-w-0">
          <!-- Group 1: Model & Batch (Single-Line .ak-select + Single ChevronDown) -->
          <div class="p-3.5 min-[600px]:p-5 space-y-3">
            <div class="text-[11px] font-semibold text-[#86909C] tracking-wide">产品与批次</div>

            <div>
              <label class="block text-xs font-medium text-[#4E5969] mb-1.5">选择机型</label>
              <div class="relative flex items-center w-full h-10 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus-within:bg-white focus-within:border-[#111827] transition">
                <span class="flex-1 min-w-0 truncate whitespace-nowrap pl-3 pr-8 text-[13.5px] font-medium text-[#1D2129] pointer-events-none select-none">
                  {{ selectedProductDisplayLabel }}
                </span>
                <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
                <select
                  v-model="selectedProductId"
                  aria-label="选择机型"
                  class="ak-select appearance-none absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                  @change="onSelectProduct"
                >
                  <option v-for="p in workspace.products" :key="p.id" :value="p.id">
                    {{ formatProductOption(p) }}
                  </option>
                </select>
              </div>
            </div>

            <div>
              <label class="block text-xs font-medium text-[#4E5969] mb-1.5">硬件批次</label>
              <div class="relative flex items-center w-full h-10 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus-within:bg-white focus-within:border-[#111827] transition">
                <span class="flex-1 min-w-0 truncate whitespace-nowrap pl-3 pr-8 text-[13.5px] font-medium text-[#1D2129] pointer-events-none select-none">
                  {{ selectedBatchDisplayLabel }}
                </span>
                <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
                <select
                  v-model="selectedBatchCode"
                  aria-label="硬件批次"
                  class="ak-select appearance-none absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                >
                  <option v-for="g in selectedProduct.guides" :key="g.id" :value="g.batch_code">
                    {{ g.batch_code }} · {{ g.batch_label_i18n.zh || g.batch_label_i18n.en }}
                  </option>
                </select>
              </div>
            </div>
          </div>

          <!-- Group 2: Sticker Dimensions (Compact 2-Column Side-by-Side Capsules) -->
          <div class="p-3.5 min-[600px]:p-5 space-y-2.5">
            <div class="text-[11px] font-semibold text-[#86909C] tracking-wide">贴纸规格</div>
            <div class="grid grid-cols-2 gap-2">
              <button
                type="button"
                class="h-9 px-2.5 rounded-[8px] border text-[12.5px] ak-num flex items-center justify-center transition cursor-pointer whitespace-nowrap"
                :class="
                  stickerSize === '50x30'
                    ? 'border-[#111827] bg-[#111827] text-white font-semibold'
                    : 'border-[#E5E6EB] bg-[#F7F8FA] text-[#4E5969] font-medium hover:text-[#1D2129]'
                "
                @click="stickerSize = '50x30'"
              >
                50×30mm 机身
              </button>
              <button
                type="button"
                class="h-9 px-2.5 rounded-[8px] border text-[12.5px] ak-num flex items-center justify-center transition cursor-pointer whitespace-nowrap"
                :class="
                  stickerSize === '60x40'
                    ? 'border-[#111827] bg-[#111827] text-white font-semibold'
                    : 'border-[#E5E6EB] bg-[#F7F8FA] text-[#4E5969] font-medium hover:text-[#1D2129]'
                "
                @click="stickerSize = '60x40'"
              >
                60×40mm 外箱
              </button>
            </div>
          </div>

          <!-- Group 3: Tagline & Batch Option (Qianniu iOS Capsule Switches) -->
          <div class="p-3.5 min-[600px]:p-5 space-y-3">
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-1.5 min-w-0">
                <label for="ak-sticker-tagline-input" class="text-[12.5px] font-semibold text-[#1D2129]">
                  引导短句
                </label>
                <span
                  v-if="enableTagline && isTaglineDirty"
                  class="inline-flex items-center px-1.5 py-0.5 rounded bg-[#FFF7E8] text-[10px] font-semibold text-[#D46B08]"
                >
                  未保存
                </span>
              </div>

              <div class="flex items-center gap-2.5 shrink-0">
                <button
                  v-if="enableTagline"
                  type="button"
                  :disabled="savingTagline"
                  class="text-xs font-medium transition cursor-pointer disabled:opacity-50"
                  :class="
                    isTaglineDirty
                      ? 'px-2.5 py-1 rounded-[6px] bg-[#2563EB] hover:bg-[#1D4ED8] text-white font-semibold'
                      : 'text-[#2563EB] hover:underline'
                  "
                  @click="saveDefaultTagline"
                >
                  {{ savingTagline ? '保存中...' : '设为默认' }}
                </button>
                <button
                  type="button"
                  role="switch"
                  aria-label="自定义引导短句"
                  :aria-checked="enableTagline"
                  class="relative inline-flex items-center w-10 h-[22px] rounded-full transition-colors cursor-pointer shrink-0 p-0.5"
                  :class="enableTagline ? 'bg-[#111827]' : 'bg-[#D1D5DB]'"
                  @click="enableTagline = !enableTagline"
                >
                  <span
                    class="w-[18px] h-[18px] bg-white rounded-full shadow-xs transition-transform"
                    :class="enableTagline ? 'translate-x-[18px]' : 'translate-x-0'"
                  />
                </button>
              </div>
            </div>

            <input
              v-if="enableTagline"
              id="ak-sticker-tagline-input"
              ref="taglineInputRef"
              v-model="taglineInput"
              type="text"
              maxlength="42"
              placeholder="如：扫码看3步安装 · 少件免费直补"
              class="w-full h-10 min-[600px]:h-9.5 px-3 rounded-[8px] border bg-[#F7F8FA] focus:bg-white text-[14px] min-[600px]:text-[13px] text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
              :class="isTaglineDirty ? 'border-[#F59E0B]' : 'border-[#E5E6EB]'"
            />

            <div class="flex items-center justify-between gap-3 pt-1 border-t border-[#F2F3F5]">
              <div class="min-w-0">
                <span class="text-[12.5px] font-medium text-[#1D2129]">附带批次号</span>
                <span class="ml-1.5 ak-num text-[11px] text-[#86909C]">
                  {{ selectedBatchCode || '无' }}
                </span>
              </div>
              <button
                type="button"
                role="switch"
                aria-label="贴纸附带批次号"
                :aria-checked="showBatchOnSticker"
                class="relative inline-flex items-center w-10 h-[22px] rounded-full transition-colors cursor-pointer shrink-0 p-0.5"
                :class="showBatchOnSticker ? 'bg-[#111827]' : 'bg-[#D1D5DB]'"
                @click="showBatchOnSticker = !showBatchOnSticker"
              >
                <span
                  class="w-[18px] h-[18px] bg-white rounded-full shadow-xs transition-transform"
                  :class="showBatchOnSticker ? 'translate-x-[18px]' : 'translate-x-0'"
                />
              </button>
            </div>
          </div>

          <!-- Group 4: Collapsible Production Spec Guide -->
          <div class="bg-[#F7F8FA]/70">
            <button
              type="button"
              class="w-full px-3.5 min-[600px]:px-5 py-3 flex items-center justify-between gap-2 text-left cursor-pointer hover:bg-[#F2F3F5]/60 transition"
              @click="showSpecGuide = !showSpecGuide"
            >
              <span class="inline-flex items-center gap-1.5 text-xs font-semibold text-[#1D2129]">
                <ShieldCheck class="w-4 h-4 text-[#2563EB]" />
                <span>产线贴标规格参考</span>
              </span>
              <ChevronUp v-if="showSpecGuide" class="w-4 h-4 text-[#86909C] shrink-0" />
              <ChevronDown v-else class="w-4 h-4 text-[#86909C] shrink-0" />
            </button>

            <div v-if="showSpecGuide" class="px-3.5 min-[600px]:px-5 pb-4 pt-0.5 text-[11px] text-[#4E5969] space-y-2 leading-5">
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-2.5 py-1.5">
                  <span class="text-[#86909C]">标准规格：</span>
                  <span class="font-medium text-[#1D2129] ak-num">50×30mm</span>（机身主贴）
                </div>
                <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-2.5 py-1.5">
                  <span class="text-[#86909C]">工业材质：</span>
                  <span class="font-medium text-[#1D2129]">耐 -30℃~120℃ 哑银 PET</span>
                </div>
                <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-2.5 py-1.5">
                  <span class="text-[#86909C]">卷筒芯径：</span>
                  <span class="font-medium text-[#1D2129] ak-num">40mm / 76mm 卷芯</span>
                </div>
                <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-2.5 py-1.5">
                  <span class="text-[#86909C]">碳带要求：</span>
                  <span class="font-medium text-[#1D2129]">全树脂耐油抗刮碳带</span>
                </div>
              </div>
              <div class="rounded-[8px] border border-[#FDE68A] bg-[#FFFBEB] px-2.5 py-1.5 text-[#92400E]">
                <strong>产线铁律：</strong>1 台机器只贴 1 张，<strong>仅贴永久刚性平面</strong>（主机正面/侧板/电气门内侧），严禁贴在出厂保护撕膜或定期更换滤芯上。
              </div>
            </div>
          </div>
        </div>

        <!-- Preview & Export Card (order-1 on <1024px so finished sticker appears FIRST on mobile) -->
        <div class="order-1 lg:order-2 lg:col-span-7 ak-panel overflow-hidden flex flex-col justify-between min-w-0">
          <!-- Desktop Preview Header (>= 600px) -->
          <div class="hidden min-[600px]:flex px-5 py-3 border-b border-[#ECEEF2] items-center justify-between gap-2">
            <div class="flex items-center gap-2 min-w-0">
              <span class="text-xs font-semibold text-[#1D2129] truncate ak-num">
                1:1 打样预览 · {{ stickerSize === '60x40' ? '60×40mm' : '50×30mm' }}
              </span>
              <span class="text-[11px] text-[#86909C]">
                302 短链换域不报废
              </span>
            </div>

            <div class="flex items-center gap-1.5 shrink-0">
              <button
                type="button"
                :title="`复制 302 短链：${entryShortUrl}`"
                class="h-7.5 px-2.5 rounded-[8px] border border-[#E5E6EB] bg-white hover:bg-[#F7F8FA] text-[11px] font-medium text-[#4E5969] inline-flex items-center gap-1 transition cursor-pointer whitespace-nowrap"
                :disabled="!entryShortUrl"
                @click="copyEntryUrl"
              >
                <Check v-if="copiedShortUrl" class="w-3 h-3 text-[#059669]" />
                <Copy v-else class="w-3 h-3 text-[#86909C]" />
                <span>{{ copiedShortUrl ? '已复制' : '复制短链' }}</span>
              </button>
              <a
                :href="entryShortUrl || undefined"
                target="_blank"
                rel="noopener noreferrer"
                class="h-7.5 px-2.5 rounded-[8px] border border-[#E5E6EB] bg-white hover:bg-[#F7F8FA] text-[11px] font-medium text-[#2563EB] inline-flex items-center gap-1 no-underline transition whitespace-nowrap"
              >
                <ExternalLink class="w-3 h-3" />
                <span>扫码预览</span>
              </a>
            </div>
          </div>

          <!-- Light Dot-Matrix Proof Canvas -->
          <div class="ak-blueprint-mat px-3.5 py-3 min-[600px]:p-6 flex flex-col items-center justify-center gap-2 min-h-[180px] min-[600px]:min-h-[280px]">
            <!-- Strict millimeter aspect ratio container -->
            <div
              class="relative w-full max-w-[290px] min-[600px]:max-w-[390px] bg-white rounded-[8px] border border-[#D1D5DB] p-2 min-[600px]:p-3 flex items-center justify-center"
              :class="stickerSize === '60x40' ? 'aspect-[3/2]' : 'aspect-[5/3]'"
            >
              <img
                :src="liveStickerPreviewUrl"
                :alt="`${stickerSize} 实时热敏贴纸`"
                class="w-full h-full object-contain transition-opacity duration-150"
                :class="previewLoading ? 'opacity-65' : 'opacity-100'"
                @load="previewLoading = false"
                @error="previewLoading = false"
              />
              <span
                v-if="previewLoading"
                class="absolute bottom-2 right-2 px-2 py-0.5 rounded bg-black/70 text-white text-[10px]"
              >
                渲染中...
              </span>
            </div>
          </div>

          <!-- Mobile Single-Row 302 Short Link + Copy Strip (< 600px) -->
          <div class="min-[600px]:hidden px-3 py-2 bg-[#F7F8FA] border-t border-[#ECEEF2] flex items-center justify-between gap-2 min-w-0">
            <span class="ak-num text-[10px] font-semibold text-[#86909C] bg-white border border-[#ECEEF2] px-1.5 py-0.5 rounded shrink-0">
              302 短链
            </span>
            <span class="ak-num text-[11.5px] text-[#1D2129] truncate min-w-0 flex-1">
              {{ entryShortUrl || '入口缺失，请重新加载产品' }}
            </span>
            <button
              type="button"
              class="h-7 px-2.5 rounded-[6px] border border-[#E5E6EB] bg-white active:bg-[#F4F5F7] text-[11px] font-semibold text-[#2563EB] inline-flex items-center gap-1 cursor-pointer shrink-0 whitespace-nowrap"
              :disabled="!entryShortUrl"
                @click="copyEntryUrl"
            >
              <Check v-if="copiedShortUrl" class="w-3 h-3 text-[#059669]" />
              <Copy v-else class="w-3 h-3" />
              <span>{{ copiedShortUrl ? '已复制' : '一键复制' }}</span>
            </button>
            <a
              :href="entryShortUrl || undefined"
              target="_blank"
              rel="noopener noreferrer"
              aria-label="扫码预览"
              class="w-7 h-7 rounded-[6px] border border-[#E5E6EB] bg-white text-[#4E5969] inline-flex items-center justify-center shrink-0"
            >
              <ExternalLink class="w-3.5 h-3.5" />
            </a>
          </div>

          <div class="border-t border-[#ECEEF2] px-3 min-[600px]:px-5 py-3 space-y-2">
            <h3 class="text-xs font-semibold m-0">实扫样贴 · {{ sampleLabels[sampleState] }}</h3>
            <div v-if="sampleReview?.review" class="rounded-lg bg-[#F5F6F8] p-3 text-xs leading-5 break-words" role="status">
              <strong v-if="sampleReview.review === 'flagged'">平台退回核对 · {{ sampleReview.reason }}</strong>
              <strong v-else-if="sampleReview.review === 'ready'">商家已登记重验，等平台复核</strong>
              <strong v-else>平台已复核本次样贴</strong>
              <div>{{ selectedChannel.short_code }} · {{ selectedBatchCode }} · 当前发布 {{ selectedProduct.state_event_id }}</div>
              <div v-if="sampleReview.size && !sampleReview.same_design">
                上次登记为 {{ sampleReview.size }} mm {{ sampleReview.lang }}，与当前版式不同。请先核对后再操作。
              </div>
              <div v-if="sampleReview.review === 'flagged'">请核对机身码、批次和版式，重新验样。若已投放的入口会误导买家，请先暂停分发。</div>
              <div v-if="sampleLocked">本批次完成平台复核前，禁止批量下载。</div>
            </div>
            <div class="flex flex-wrap gap-2 items-center text-xs">
              <button type="button" class="rounded-md px-3 py-2 bg-[#111827] text-white disabled:opacity-50"
                :disabled="!sampleCanCheck || sampleSaving" @click="saveSample('start')">{{ sampleState === 'missing' ? '开始验样' : '重新验样' }}</button>
              <button type="button" :disabled="!sampleCanCheck || sampleSaving" @click="refreshSample">刷新记录</button>
            </div>
            <p v-if="!sampleCanCheck" class="text-xs text-[#667085]">
              {{ selectedProduct.official_status !== 'v1_published' || !selectedProduct.state_event_id
                ? '本款还没有可验样的正式版本。请先完成签发，或选择已有正式版本的机型。'
                : '请选定硬件批次，并打开贴纸上的批次号显示。' }}
            </p>
            <p v-if="sampleState === 'fail'" class="text-xs text-amber-800">已退回，批量下载已锁定。请核对入口和版式，重印单张样贴并重新验样。</p>
            <label v-if="sampleState === 'waiting'" class="block text-xs">10 分钟内扫本批样贴，填入手机顶部复核码
              <input v-model.trim="sampleReceipt" maxlength="10" autocomplete="off" class="w-full border rounded-md p-2 mt-1 uppercase"/>
            </label>
            <p class="text-xs text-[#667085] m-0">打开批次号显示，打印本批次样贴。用手机扫码核对机型、批次和正式版。每个批次通过后开放批量下载。</p>
            <label class="flex items-center gap-2 text-xs">
              <input type="checkbox" v-model="sampleConfirmed" :disabled="!sampleCanCheck || sampleSaving || !validReceipt" />
              已用手机实扫，入口与当前产品核对一致
            </label>
            <div class="flex flex-wrap gap-2 text-xs">
              <button type="button" class="border rounded-md px-3 py-2 disabled:opacity-50" :disabled="!sampleCanCheck || !sampleConfirmed || !validReceipt || sampleSaving" @click="saveSample('pass')">记录通过</button>
              <button type="button" class="border rounded-md px-3 py-2 disabled:opacity-50" :disabled="!sampleCanCheck || sampleSaving" @click="saveSample('fail')">记录失败，退回复核</button>
            </div>
          </div>
          <!-- Docked Export Action Bar (Tight 3 Actions Below) -->
          <div class="border-t border-[#ECEEF2] bg-white px-3 min-[600px]:px-5 py-2.5 min-[600px]:py-3.5 grid grid-cols-3 min-[600px]:flex min-[600px]:flex-wrap items-center gap-2">
              <button
                type="button"
                class="h-9 px-2 min-[600px]:px-3.5 rounded-[8px] bg-[#111827] hover:bg-[#1F2937] text-white text-[11.5px] min-[600px]:text-xs font-semibold inline-flex items-center justify-center gap-1 min-[600px]:gap-1.5 transition cursor-pointer whitespace-nowrap"
                @click="downloadStickerSvg"
              >
                <Download class="w-3.5 h-3.5 shrink-0" />
                <span class="hidden min-[600px]:inline">下载 SVG 样贴</span>
                <span class="min-[600px]:hidden">下载 SVG</span>
              </button>

              <button
                type="button"
                :disabled="exportingPng"
                class="h-9 px-2 min-[600px]:px-3.5 rounded-[8px] bg-white hover:bg-[#F7F8FA] border border-[#E5E6EB] disabled:opacity-50 text-[#1D2129] text-[11.5px] min-[600px]:text-xs font-medium ak-num inline-flex items-center justify-center gap-1 min-[600px]:gap-1.5 transition cursor-pointer whitespace-nowrap"
                @click="downloadStickerPng300Dpi"
              >
                <ImageDown class="w-3.5 h-3.5 text-[#86909C] shrink-0" />
                <span class="hidden min-[600px]:inline">{{ exportingPng ? '生成中...' : '下载高清 PNG (300DPI)' }}</span>
                <span class="min-[600px]:hidden">{{ exportingPng ? '生成中' : 'PNG 300DPI' }}</span>
              </button>

              <button
                type="button"
                class="h-9 px-2 min-[600px]:px-3 rounded-[8px] bg-white hover:bg-[#F7F8FA] border border-[#E5E6EB] text-[#1D2129] text-[11.5px] min-[600px]:text-xs font-medium inline-flex items-center justify-center gap-1 min-[600px]:gap-1.5 transition cursor-pointer whitespace-nowrap"
                @click="printThermalSticker"
              >
                <Printer class="w-3.5 h-3.5 text-[#86909C] shrink-0" />
                <span class="hidden min-[600px]:inline">直接打印（热敏机）</span>
                <span class="min-[600px]:hidden">打印</span>
              </button>

              <button
                v-if="selectedProduct.guides.length"
                type="button"
                :disabled="batchDownloading || sampleSaving || !sampleCanCheck || sampleLocked"
                class="col-span-3 h-8.5 min-[600px]:h-9 px-3 rounded-[8px] bg-[#F7F8FA] hover:bg-[#F2F3F5] border border-[#ECEEF2] disabled:opacity-50 text-[#2563EB] text-[11.5px] min-[600px]:text-xs font-medium ak-num inline-flex items-center justify-center gap-1.5 transition cursor-pointer whitespace-nowrap"
                @click="downloadAllBatchesSvg"
              >
                <FolderDown class="w-3.5 h-3.5" />
                <span>
                  {{
                    batchDownloading
                      ? batchProgressText
                      : `下载批量印刷包 (${selectedProduct.guides.length})`
                  }}
                </span>
              </button>
          </div>
        </div>
      </div>
    </section>

    <!-- TAB 2: Group Alerts & Channel Compliance -->
    <section v-else-if="workspace && activeTab === 'alert_compliance'" class="space-y-2.5 min-[600px]:space-y-4">
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-2.5 min-[600px]:gap-4">
        <!-- Panel A: WeCom / Feishu Webhook -->
        <div class="ak-panel overflow-hidden flex flex-col justify-between">
          <div>
            <div class="px-3.5 min-[600px]:px-5 py-3 border-b border-[#ECEEF2]">
              <h2 class="text-[13px] font-semibold text-[#1D2129] m-0">企微 / 飞书群机器人告警</h2>
            </div>

            <div class="p-3.5 min-[600px]:p-5 space-y-3.5">
              <div>
                <label class="block text-xs font-medium text-[#4E5969] mb-1.5">机器人平台</label>
                <div class="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    class="h-9 px-3 rounded-[8px] border text-xs flex items-center justify-center transition cursor-pointer"
                    :class="
                      webhookPlatform === 'wecom'
                        ? 'border-[#111827] bg-[#111827] text-white font-semibold'
                        : 'border-[#E5E6EB] bg-[#F7F8FA] text-[#4E5969] font-medium'
                    "
                    @click="webhookPlatform = 'wecom'"
                  >
                    企业微信
                  </button>
                  <button
                    type="button"
                    class="h-9 px-3 rounded-[8px] border text-xs flex items-center justify-center transition cursor-pointer"
                    :class="
                      webhookPlatform === 'feishu'
                        ? 'border-[#111827] bg-[#111827] text-white font-semibold'
                        : 'border-[#E5E6EB] bg-[#F7F8FA] text-[#4E5969] font-medium'
                    "
                    @click="webhookPlatform = 'feishu'"
                  >
                    飞书
                  </button>
                </div>
              </div>

              <div class="space-y-2">
                <div class="flex items-center justify-between gap-2">
                  <label class="text-xs font-medium text-[#4E5969]">Webhook 地址</label>
                  <button
                    type="button"
                    class="text-[11px] font-medium text-[#2563EB] hover:underline inline-flex items-center gap-0.5 cursor-pointer"
                    @click="showWebhookGuide = !showWebhookGuide"
                  >
                    <span>3 步获取{{ webhookPlatform === 'feishu' ? '飞书' : '企微' }}群机器人地址</span>
                    <ChevronUp v-if="showWebhookGuide" class="w-3 h-3" />
                    <ChevronDown v-else class="w-3 h-3" />
                  </button>
                </div>

                <input
                  v-model="webhookUrl"
                  type="url"
                  :placeholder="webhookPlatform === 'feishu'
                    ? 'https://open.feishu.cn/open-apis/bot/v2/hook/...'
                    : 'https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=...'"
                  class="w-full h-10 min-[600px]:h-9.5 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white text-xs text-[#1D2129] placeholder-[#86909C] focus:outline-none focus:border-[#111827] transition"
                />

                <!-- Collapsible 3-step Webhook Guide -->
                <div
                  v-if="showWebhookGuide"
                  class="rounded-[8px] border border-[#ECEEF2] bg-[#F7F8FA] px-3.5 py-2.5 text-[11px] text-[#4E5969] leading-5 space-y-1"
                >
                  <template v-if="webhookPlatform === 'wecom'">
                    <div class="font-semibold text-[#1D2129]">企业微信群机器人配置 3 步：</div>
                    <div>1. 打开售后/仓库群聊右上角「…」→ 点击「添加群机器人」；</div>
                    <div>2. 新建机器人并命名为「AKKK 补件核销告警」；</div>
                    <div>3. 复制生成的 <code class="ak-num text-[#1D2129]">qyapi.weixin.qq.com/...key=xxx</code> 粘贴至上方输入框，点击「保存并发送测试消息」。</div>
                  </template>
                  <template v-else>
                    <div class="font-semibold text-[#1D2129]">飞书群机器人配置 3 步：</div>
                    <div>1. 打开飞书群右上角「设置」→「群机器人」→「添加机器人」；</div>
                    <div>2. 选择「自定义机器人」，命名为「AKKK 售后告警」；</div>
                    <div>3. 复制 Webhook 地址 <code class="ak-num text-[#1D2129]">open.feishu.cn/open-apis/bot/v2/hook/...</code> 粘贴至上方并测试发送（若启用签名校验请保持关键词白名单包含「AKKK」）。</div>
                  </template>
                </div>
              </div>

              <div>
                <div class="text-xs font-medium text-[#4E5969] mb-1">触发时机</div>
                <div class="divide-y divide-[#F2F3F5] border-t border-b border-[#F2F3F5]">
                  <div class="flex items-center justify-between gap-3 py-2.5">
                    <span class="text-xs text-[#1D2129]">买家提交免费补件核销单时推送</span>
                    <button
                      type="button"
                      role="switch"
                      aria-label="买家提交免费补件核销单时推送"
                      :aria-checked="triggerClaimCreated"
                      class="relative inline-flex items-center w-10 h-[22px] rounded-full transition-colors cursor-pointer shrink-0 p-0.5"
                      :class="triggerClaimCreated ? 'bg-[#111827]' : 'bg-[#D1D5DB]'"
                      @click="triggerClaimCreated = !triggerClaimCreated"
                    >
                      <span
                        class="w-[18px] h-[18px] bg-white rounded-full shadow-xs transition-transform"
                        :class="triggerClaimCreated ? 'translate-x-[18px]' : 'translate-x-0'"
                      />
                    </button>
                  </div>
                  <div class="flex items-center justify-between gap-3 py-2.5">
                    <span class="text-xs text-[#1D2129]">出现高频高危操作报错熔断时推送</span>
                    <button
                      type="button"
                      role="switch"
                      aria-label="出现高频高危操作报错熔断时推送"
                      :aria-checked="triggerHighRiskFault"
                      class="relative inline-flex items-center w-10 h-[22px] rounded-full transition-colors cursor-pointer shrink-0 p-0.5"
                      :class="triggerHighRiskFault ? 'bg-[#111827]' : 'bg-[#D1D5DB]'"
                      @click="triggerHighRiskFault = !triggerHighRiskFault"
                    >
                      <span
                        class="w-[18px] h-[18px] bg-white rounded-full shadow-xs transition-transform"
                        :class="triggerHighRiskFault ? 'translate-x-[18px]' : 'translate-x-0'"
                      />
                    </button>
                  </div>
                </div>
              </div>

              <div>
                <label class="block text-xs font-medium text-[#4E5969] mb-1.5">值班主管微信号（选填）</label>
                <input
                  v-model="contactWechat"
                  type="text"
                  placeholder="留档备用"
                  class="w-full h-10 min-[600px]:h-9.5 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white text-xs text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
                />
              </div>

              <!-- Real Provider Response Panel + Copy Receipt -->
              <div
                v-if="webhookFeedback"
                class="p-3 rounded-[8px] border text-xs space-y-1.5"
                :class="
                  webhookFeedback.ok
                    ? 'bg-[#ECFDF5] border-[#A7F3D0] text-[#065F46]'
                    : 'bg-[#FEF2F2] border-[#FECACA] text-[#991B1B]'
                "
              >
                <div class="font-semibold flex flex-wrap items-center justify-between gap-2">
                  <span>{{ webhookFeedback.ok ? '推送成功' : '推送失败（真实回执）' }}</span>
                  <div class="flex items-center gap-2">
                    <span class="ak-num text-[11px]">
                      HTTP {{ webhookFeedback.http_status ?? 'ERR' }} · code={{ webhookFeedback.provider_code }}
                    </span>
                    <button
                      type="button"
                      class="h-6 px-2 rounded border border-current/25 bg-white/80 hover:bg-white text-[10px] font-medium inline-flex items-center gap-1 cursor-pointer"
                      @click="copyWebhookReceipt"
                    >
                      <Check v-if="copiedReceipt" class="w-3 h-3" />
                      <Copy v-else class="w-3 h-3" />
                      <span>{{ copiedReceipt ? '已复制' : '复制回执详情' }}</span>
                    </button>
                  </div>
                </div>
                <div class="break-all">{{ webhookFeedback.provider_message }}</div>
                <pre
                  v-if="webhookFeedback.raw_response"
                  class="mt-1 p-2 rounded-[6px] bg-white/70 border border-black/10 text-[11px] ak-num whitespace-pre-wrap break-all m-0"
                >{{ webhookFeedback.raw_response }}</pre>
              </div>
            </div>
          </div>

          <div class="px-3.5 min-[600px]:px-5 py-3 border-t border-[#ECEEF2] bg-[#F7F8FA] flex flex-wrap items-center gap-2">
            <button
              type="button"
              :disabled="testingHook"
              class="h-9 px-3.5 rounded-[8px] bg-[#111827] hover:bg-[#1F2937] disabled:opacity-50 text-white text-xs font-semibold inline-flex items-center gap-1.5 transition cursor-pointer"
              @click="saveAndTestWebhook"
            >
              <Send class="w-3.5 h-3.5" />
              <span>{{ testingHook ? '发送中...' : '保存并发送测试消息' }}</span>
            </button>
            <button
              type="button"
              :disabled="savingWebhook"
              class="h-9 px-3.5 rounded-[8px] bg-white hover:bg-[#F2F3F5] border border-[#E5E6EB] disabled:opacity-50 text-[#1D2129] text-xs font-medium transition cursor-pointer"
              @click="saveWebhookOnly"
            >
              {{ savingWebhook ? '保存中...' : '仅保存配置' }}
            </button>
          </div>
        </div>

        <!-- Panel B: Channel Compliance Policy -->
        <div class="ak-panel overflow-hidden flex flex-col justify-between">
          <div>
            <div class="px-3.5 min-[600px]:px-5 py-3 border-b border-[#ECEEF2]">
              <h2 class="text-[13px] font-semibold text-[#1D2129] m-0">渠道合规策略（实时联动手机 H5）</h2>
            </div>

            <div class="p-3.5 min-[600px]:p-5 space-y-3.5">
              <div class="space-y-2">
                <button
                  type="button"
                  class="w-full text-left flex items-start justify-between gap-3 p-3 rounded-[10px] border cursor-pointer transition"
                  :class="
                    complianceMode === 'STANDARD_DIRECT'
                      ? 'border-[#111827] bg-[#F7F8FA]'
                      : 'border-[#ECEEF2] bg-white hover:bg-[#F7F8FA]'
                  "
                  @click="selectComplianceMode('STANDARD_DIRECT')"
                >
                  <div class="min-w-0">
                    <div class="text-xs font-semibold text-[#1D2129]">国内电商模式</div>
                    <div class="text-[11px] text-[#86909C] mt-0.5">保留原厂耗材复购链接与国内下单引导，默认中文优先</div>
                  </div>
                  <span
                    class="mt-0.5 w-4 h-4 rounded-full border flex items-center justify-center shrink-0"
                    :class="complianceMode === 'STANDARD_DIRECT' ? 'border-[#111827] bg-[#111827] text-white' : 'border-[#D1D5DB] bg-white text-transparent'"
                  >
                    <Check class="w-2.5 h-2.5" :stroke-width="3" />
                  </span>
                </button>

                <button
                  type="button"
                  class="w-full text-left flex items-start justify-between gap-3 p-3 rounded-[10px] border cursor-pointer transition"
                  :class="
                    complianceMode === 'AMAZON_PURE_SUPPORT'
                      ? 'border-[#111827] bg-[#F7F8FA]'
                      : 'border-[#ECEEF2] bg-white hover:bg-[#F7F8FA]'
                  "
                  @click="selectComplianceMode('AMAZON_PURE_SUPPORT')"
                >
                  <div class="min-w-0">
                    <div class="text-xs font-semibold text-[#1D2129]">跨境平台模式（亚马逊纯净支持）</div>
                    <div class="text-[11px] text-[#86909C] mt-0.5">剥离外链与引流入口，贴纸禁用好评/返现词，强制英文兜底</div>
                  </div>
                  <span
                    class="mt-0.5 w-4 h-4 rounded-full border flex items-center justify-center shrink-0"
                    :class="complianceMode === 'AMAZON_PURE_SUPPORT' ? 'border-[#111827] bg-[#111827] text-white' : 'border-[#D1D5DB] bg-white text-transparent'"
                  >
                    <Check class="w-2.5 h-2.5" :stroke-width="3" />
                  </span>
                </button>
              </div>

              <div>
                <div class="text-xs font-medium text-[#4E5969] mb-1">细项联动开关</div>
                <div class="divide-y divide-[#F2F3F5] border-t border-b border-[#F2F3F5]">
                  <div class="flex items-center justify-between gap-3 py-2.5">
                    <span class="text-xs text-[#1D2129]">隐藏私人微信与商城外链引导</span>
                    <button
                      type="button"
                      role="switch"
                      aria-label="隐藏私人微信与商城外链引导"
                      :aria-checked="hideExternalLinks"
                      class="relative inline-flex items-center w-10 h-[22px] rounded-full transition-colors cursor-pointer shrink-0 p-0.5"
                      :class="hideExternalLinks ? 'bg-[#111827]' : 'bg-[#D1D5DB]'"
                      @click="hideExternalLinks = !hideExternalLinks"
                    >
                      <span
                        class="w-[18px] h-[18px] bg-white rounded-full shadow-xs transition-transform"
                        :class="hideExternalLinks ? 'translate-x-[18px]' : 'translate-x-0'"
                      />
                    </button>
                  </div>
                  <div class="flex items-center justify-between gap-3 py-2.5">
                    <span class="text-xs text-[#1D2129]">强制开启多语言切换（中 / 英 / 德）</span>
                    <button
                      type="button"
                      role="switch"
                      aria-label="强制开启多语言切换"
                      :aria-checked="forceMultilang"
                      class="relative inline-flex items-center w-10 h-[22px] rounded-full transition-colors cursor-pointer shrink-0 p-0.5"
                      :class="forceMultilang ? 'bg-[#111827]' : 'bg-[#D1D5DB]'"
                      @click="forceMultilang = !forceMultilang"
                    >
                      <span
                        class="w-[18px] h-[18px] bg-white rounded-full shadow-xs transition-transform"
                        :class="forceMultilang ? 'translate-x-[18px]' : 'translate-x-0'"
                      />
                    </button>
                  </div>
                  <div class="flex items-center justify-between gap-3 py-2.5">
                    <span class="text-xs text-[#1D2129]">展示「凭核销码免费直补、免退整机」声明</span>
                    <button
                      type="button"
                      role="switch"
                      aria-label="展示凭核销码免费直补声明"
                      :aria-checked="showNoReturnNotice"
                      class="relative inline-flex items-center w-10 h-[22px] rounded-full transition-colors cursor-pointer shrink-0 p-0.5"
                      :class="showNoReturnNotice ? 'bg-[#111827]' : 'bg-[#D1D5DB]'"
                      @click="showNoReturnNotice = !showNoReturnNotice"
                    >
                      <span
                        class="w-[18px] h-[18px] bg-white rounded-full shadow-xs transition-transform"
                        :class="showNoReturnNotice ? 'translate-x-[18px]' : 'translate-x-0'"
                      />
                    </button>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div class="px-3.5 min-[600px]:px-5 py-3 border-t border-[#ECEEF2] bg-[#F7F8FA] flex flex-wrap items-center justify-between gap-2">
            <button
              type="button"
              :disabled="savingCompliance"
              class="h-9 px-4 rounded-[8px] bg-[#2563EB] hover:bg-[#1D4ED8] disabled:opacity-50 text-white text-xs font-semibold transition cursor-pointer"
              @click="saveCompliancePolicy"
            >
              {{ savingCompliance ? '保存中...' : '保存合规策略并即时生效' }}
            </button>

            <span v-if="complianceMode !== 'AMAZON_PURE_SUPPORT'" class="text-[11px] text-[#86909C]">
              切至「跨境平台模式」将自动开启亚马逊合规全量体检
            </span>
          </div>
        </div>
      </div>

      <!-- Amazon Pure Support Full Pre-Flight Compliance Audit Panel (Compact Single-Row Layout) -->
      <div
        v-if="complianceMode === 'AMAZON_PURE_SUPPORT'"
        class="ak-panel overflow-hidden"
      >
        <div class="px-3.5 min-[600px]:px-5 py-3 border-b border-[#ECEEF2] flex flex-wrap items-center justify-between gap-2 bg-[#F7F8FA]">
          <div class="flex items-center gap-2 min-w-0">
            <ShieldCheck class="w-4 h-4 shrink-0" :class="amazonWarnCount === 0 ? 'text-[#059669]' : 'text-[#D97706]'" />
            <h3 class="text-[13px] font-semibold text-[#1D2129] m-0 ak-num">
              亚马逊纯净模式预检（{{ workspace.products.length }} 款机型）
            </h3>
          </div>
          <div class="flex items-center gap-2 shrink-0">
            <span
              class="px-2 py-0.5 rounded-full text-[11px] font-semibold whitespace-nowrap ak-num"
              :class="amazonWarnCount === 0 ? 'bg-[#ECFDF5] text-[#059669]' : 'bg-[#FFF7E8] text-[#D46B08]'"
            >
              {{ amazonWarnCount === 0 ? '4 项全部通过' : `${amazonWarnCount} 项待优化` }}
            </span>
            <button
              type="button"
              class="text-[11px] font-medium text-[#4E5969] hover:text-[#1D2129] cursor-pointer"
              @click="showComplianceDetails = !showComplianceDetails"
            >
              {{ showComplianceDetails ? '收起说明' : '展开说明' }}
            </button>
          </div>
        </div>

        <div class="divide-y divide-[#F2F3F5] bg-white">
          <div
            v-for="check in amazonPreflightChecks"
            :key="check.key"
            class="px-3.5 min-[600px]:px-5 py-2.5 space-y-1"
          >
            <div class="flex items-center justify-between gap-2 min-w-0">
              <div class="flex items-center gap-2 min-w-0 flex-1">
                <CheckCircle2
                  v-if="check.passed"
                  class="w-4 h-4 text-[#059669] shrink-0"
                />
                <AlertTriangle
                  v-else
                  class="w-4 h-4 text-[#D97706] shrink-0"
                />
                <span class="text-xs font-semibold text-[#1D2129] truncate">{{ check.title }}</span>
              </div>

              <div class="flex items-center gap-1.5 shrink-0">
                <span
                  class="px-1.5 py-0.5 rounded text-[10px] font-semibold whitespace-nowrap"
                  :class="check.passed ? 'bg-[#ECFDF5] text-[#059669]' : 'bg-[#FFF7E8] text-[#D46B08]'"
                >
                  {{ check.passed ? '通过' : '待处理' }}
                </span>
                <button
                  v-if="!check.passed && check.actionLabel"
                  type="button"
                  class="h-7 px-2 rounded-[6px] border border-[#E5E6EB] bg-[#F7F8FA] hover:bg-[#F2F3F5] text-[11px] font-medium text-[#2563EB] inline-flex items-center gap-0.5 transition cursor-pointer whitespace-nowrap"
                  @click="check.onFix()"
                >
                  <span>{{ check.actionLabel }}</span>
                  <ChevronRight class="w-3 h-3" />
                </button>
              </div>
            </div>

            <p
              v-if="showComplianceDetails"
              class="text-[11px] text-[#86909C] pl-6 m-0 leading-4 break-words"
            >
              {{ check.detail }}
            </p>
          </div>
        </div>
      </div>
    </section>

    <!-- TAB 3: Offline Escape Backup (Flat Hairline Grouped Cards on Mobile) -->
    <section v-else-if="workspace && activeTab === 'backup'" class="ak-panel overflow-hidden">
      <!-- Integrated 3-Column Hairline Metric Strip -->
      <div class="grid grid-cols-3 divide-x divide-[#ECEEF2] border-b border-[#ECEEF2]">
        <div class="px-3 sm:px-5 py-3 sm:py-4">
          <div class="text-[11px] min-[600px]:text-xs text-[#86909C] truncate">包含机型</div>
          <div class="mt-1 ak-num text-[15px] sm:text-xl font-bold text-[#1D2129]">
            {{ backupModelsCount }} 款
          </div>
        </div>
        <div class="px-3 sm:px-5 py-3 sm:py-4">
          <div class="text-[11px] min-[600px]:text-xs text-[#86909C] truncate">上次打包</div>
          <div class="mt-1 ak-num text-[12px] sm:text-sm font-semibold text-[#1D2129] truncate">
            {{ lastBackup ? formatDateTime(lastBackup.generated_at) : '尚未打包' }}
          </div>
        </div>
        <div class="px-3 sm:px-5 py-3 sm:py-4">
          <div class="text-[11px] min-[600px]:text-xs text-[#86909C] truncate">文件大小</div>
          <div class="mt-1 ak-num text-[12px] sm:text-sm font-semibold text-[#1D2129] truncate">
            {{ lastBackup ? formatBytes(lastBackup.size_bytes) : '—' }}
          </div>
        </div>
      </div>

      <!-- Mobile Flat Hairline Grouped Card List (< 600px) -->
      <div class="min-[600px]:hidden divide-y divide-[#F2F3F5] bg-white">
        <div v-for="p in workspace.products" :key="p.id">
          <button
            type="button"
            class="w-full text-left px-3.5 py-3 flex items-center justify-between gap-3 active:bg-[#F7F8FA] cursor-pointer"
            @click="toggleExpandProduct(p.id)"
          >
            <div class="min-w-0 flex-1 space-y-1">
              <div class="flex items-center gap-2 min-w-0">
                <span class="ak-num text-[13px] font-bold text-[#1D2129] shrink-0">{{ p.model_code }}</span>
                <span class="text-xs font-medium text-[#4E5969] truncate">{{ p.name_i18n.zh || p.name_i18n.en }}</span>
              </div>
              <div class="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-[11px] text-[#86909C] ak-num">
                <span>{{ p.guides.length }} 批次</span>
                <span>{{ countSteps(p) }} 步骤</span>
                <span>{{ countFaults(p) }} 故障</span>
                <span>{{ p.spares.length }} 配件</span>
              </div>
            </div>
            <ChevronDown v-if="isProductExpanded(p.id)" class="w-4 h-4 text-[#86909C] shrink-0" />
            <ChevronRight v-else class="w-4 h-4 text-[#C9CDD4] shrink-0" />
          </button>

          <div
            v-if="isProductExpanded(p.id)"
            class="px-3.5 pb-3 pt-2 bg-[#F7F8FA] border-t border-[#ECEEF2] space-y-2"
          >
            <div
              v-for="g in p.guides"
              :key="g.id"
              class="rounded-[8px] border border-[#ECEEF2] bg-white p-2.5 space-y-1"
            >
              <div class="flex items-center justify-between gap-2">
                <div class="flex items-center gap-1.5 min-w-0">
                  <span class="ak-num text-xs font-semibold text-[#1D2129] truncate">{{ g.batch_code }}</span>
                  <span class="ak-num text-[11px] text-[#86909C]">v{{ g.version_no }}</span>
                </div>
                <span
                  class="inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-medium shrink-0"
                  :class="guideAuthBadgeClass(g)"
                >
                  {{ guideAuthStatusLabel(g) }}
                </span>
              </div>
              <div v-if="g.batch_label_i18n?.zh || g.batch_label_i18n?.en" class="text-[11px] text-[#86909C] truncate">
                {{ g.batch_label_i18n?.zh || g.batch_label_i18n?.en }}
              </div>
              <div class="flex items-center justify-between gap-2 text-[11px] text-[#86909C] ak-num">
                <span>步骤 {{ g.content?.steps?.length || 0 }} · 故障 {{ g.content?.fault_cards?.length || 0 }}</span>
                <span class="font-medium text-[#1D2129]">素材 {{ countGuideImages(g) }} 张</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- Inventory Table with Click-to-Expand Batches & Diagram Assets (>= 600px, unchanged) -->
      <div class="hidden min-[600px]:block overflow-x-auto ak-scroll">
        <table class="w-full text-left border-collapse text-xs">
          <thead class="bg-[#F9FAFB] text-[#6B7280] border-b border-[#E5E7EB]">
            <tr>
              <th class="py-2.5 px-4 font-medium whitespace-nowrap w-8" />
              <th class="py-2.5 px-4 font-medium whitespace-nowrap">机型编号</th>
              <th class="py-2.5 px-4 font-medium whitespace-nowrap">产品名称</th>
              <th class="py-2.5 px-4 font-medium whitespace-nowrap">批次数</th>
              <th class="py-2.5 px-4 font-medium whitespace-nowrap">步骤总数</th>
              <th class="py-2.5 px-4 font-medium whitespace-nowrap">故障树</th>
              <th class="py-2.5 px-4 font-medium whitespace-nowrap">配件清单</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-[#F3F4F6] bg-white">
            <template v-for="p in workspace.products" :key="p.id">
              <tr
                class="hover:bg-[#F9FAFB] cursor-pointer transition"
                @click="toggleExpandProduct(p.id)"
              >
                <td class="py-2.5 px-4 text-[#6B7280]">
                  <ChevronDown v-if="isProductExpanded(p.id)" class="w-3.5 h-3.5" />
                  <ChevronRight v-else class="w-3.5 h-3.5" />
                </td>
                <td class="py-2.5 px-4 ak-num font-semibold text-[#111827] whitespace-nowrap">
                  {{ p.model_code }}
                </td>
                <td class="py-2.5 px-4 text-[#111827]">
                  {{ p.name_i18n.zh || p.name_i18n.en }}
                </td>
                <td class="py-2.5 px-4 ak-num">{{ p.guides.length }}</td>
                <td class="py-2.5 px-4 ak-num">{{ countSteps(p) }}</td>
                <td class="py-2.5 px-4 ak-num">{{ countFaults(p) }}</td>
                <td class="py-2.5 px-4 ak-num">{{ p.spares.length }}</td>
              </tr>

              <!-- Expanded Batch Details Row -->
              <tr v-if="isProductExpanded(p.id)" class="bg-[#F9FAFB]/80">
                <td colspan="7" class="px-5 py-3 border-t border-[#E5E7EB]">
                  <div class="text-[11px] font-semibold text-[#6B7280] mb-2">
                    {{ p.model_code }} 下属批次与授权资产明细
                  </div>
                  <div class="rounded-[8px] border border-[#E5E7EB] bg-white overflow-x-auto">
                    <table class="w-full text-left border-collapse text-[11px]">
                      <thead class="bg-[#F9FAFB] text-[#6B7280] border-b border-[#E5E7EB]">
                        <tr>
                          <th class="py-2 px-3 font-medium whitespace-nowrap">批次代码 & 说明</th>
                          <th class="py-2 px-3 font-medium whitespace-nowrap">版本</th>
                          <th class="py-2 px-3 font-medium whitespace-nowrap">授权发布状态</th>
                          <th class="py-2 px-3 font-medium whitespace-nowrap">步骤</th>
                          <th class="py-2 px-3 font-medium whitespace-nowrap">故障卡</th>
                          <th class="py-2 px-3 font-medium whitespace-nowrap">图纸/实拍素材</th>
                        </tr>
                      </thead>
                      <tbody class="divide-y divide-[#F3F4F6]">
                        <tr v-for="g in p.guides" :key="g.id">
                          <td class="py-2 px-3 text-[#111827] font-medium">
                            <span class="ak-num font-semibold">{{ g.batch_code }}</span>
                            <span class="text-[#6B7280] ml-1.5">{{ g.batch_label_i18n?.zh || g.batch_label_i18n?.en || '' }}</span>
                          </td>
                          <td class="py-2 px-3 ak-num text-[#6B7280]">v{{ g.version_no }}</td>
                          <td class="py-2 px-3 whitespace-nowrap">
                            <span
                              class="inline-flex items-center gap-1 px-1.5 py-0.5 rounded font-medium"
                              :class="guideAuthBadgeClass(g)"
                            >
                              {{ guideAuthStatusLabel(g) }}
                            </span>
                            <span v-if="g.content_confirmed_by" class="ml-1.5 text-[#6B7280]">
                              ({{ g.content_confirmed_by }} · {{ formatDateTime(g.content_confirmed_at || '') }})
                            </span>
                          </td>
                          <td class="py-2 px-3 ak-num">{{ g.content?.steps?.length || 0 }}</td>
                          <td class="py-2 px-3 ak-num">{{ g.content?.fault_cards?.length || 0 }}</td>
                          <td class="py-2 px-3 ak-num font-medium text-[#111827]">{{ countGuideImages(g) }} 张</td>
                        </tr>
                      </tbody>
                    </table>
                  </div>
                </td>
              </tr>
            </template>
          </tbody>
        </table>
      </div>

      <!-- 3-Step Offline Usage Instructions Strip -->
      <div class="border-t border-[#ECEEF2] bg-[#F7F8FA]/60 px-3.5 min-[600px]:px-5 py-3.5">
        <div class="text-[11px] font-semibold text-[#86909C] mb-2">断网应急使用 3 步指引</div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs">
          <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-3 py-2">
            <span class="ak-num font-bold text-[#1D2129]">01.</span>
            <span class="font-medium text-[#1D2129] ml-1">下载并解压离线包</span>
            <p class="text-[11px] text-[#86909C] mt-0.5 m-0">
              含全量 <code class="ak-num">data.json</code> 与图纸压缩存档，建议每月留档一次。
            </p>
          </div>
          <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-3 py-2">
            <span class="ak-num font-bold text-[#1D2129]">02.</span>
            <span class="font-medium text-[#1D2129] ml-1">双击 <code class="ak-num">index.html</code></span>
            <p class="text-[11px] text-[#86909C] mt-0.5 m-0">
              无公网环境下用浏览器本地直接打开，即可按机型/批次翻阅安装与排障图解。
            </p>
          </div>
          <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-3 py-2">
            <span class="ak-num font-bold text-[#1D2129]">03.</span>
            <span class="font-medium text-[#1D2129] ml-1">取用 <code class="ak-num">stickers/</code> 矢量贴纸</span>
            <p class="text-[11px] text-[#86909C] mt-0.5 m-0">
              内含全机型印刷级 SVG 源文件，可直接交付印厂或产线热敏机补打。
            </p>
          </div>
        </div>
      </div>

      <div class="px-3.5 min-[600px]:px-5 py-3.5 border-t border-[#ECEEF2] bg-[#F7F8FA] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div class="space-y-1 min-w-0">
          <p class="text-xs text-[#86909C] m-0">
            {{ backupStatusHint }}
          </p>
          <p class="text-[11px] text-[#86909C] m-0">
            注：离线包仅含公开指南图文与售后核销数据，不含「产品指南」私有原件资料库中的原始文档。
          </p>
        </div>

        <button
          type="button"
          :disabled="downloadingZip"
          class="h-9 px-4 rounded-[8px] bg-[#111827] hover:bg-[#1F2937] disabled:opacity-50 text-white text-xs font-semibold inline-flex items-center justify-center gap-2 transition cursor-pointer shrink-0 whitespace-nowrap"
          @click="handleDownloadBackup"
        >
          <Loader2 v-if="downloadingZip" class="w-3.5 h-3.5 animate-spin" />
          <Download v-else class="w-3.5 h-3.5" />
          <span>{{ downloadingZip ? backupProgressText : '生成并下载最新离线逃生包 (.zip)' }}</span>
        </button>
      </div>
    </section>
  </div>
</template>

<script setup lang="ts">
import {
  AlertTriangle,
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronRight,
  ChevronUp,
  Copy,
  Download,
  ExternalLink,
  FolderDown,
  ImageDown,
  Loader2,
  Printer,
  Send,
  ShieldCheck,
} from 'lucide-vue-next'
import { useMessage } from 'naive-ui'
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useAuthStore } from '../stores/useAuthStore'
import type {
  BackupMetadata,
  ChannelComplianceProfile,
  WebhookTestResult,
  WorkspaceGuide,
  WorkspaceProduct,
  WorkspaceResponse,
} from '../types'
import {
  apiDownloadOfflineBackup,
  apiDownloadStickerBatch,
  apiRecordStickerSample, apiSampleStatus,
  apiGetBackupStatus,
  apiGetWorkspace,
  apiTestMerchantWebhook,
  apiUpdateChannelConfig,
  apiUpdateMerchantCompliance,
  apiUpdateMerchantSettings,
} from '../utils/api'

const AMAZON_FORBIDDEN_REGEX =
  /(好评|五星|返现|红包|礼品卡|微信|加微|公众号|淘宝|天猫|京东|拼多多|coupon|cashback|gift\s*card|5[\s-]*star|review|free\s*gift|wechat)/i
const DOMESTIC_CONTACT_REGEX =
  /(?:(?:\+?86[-\s]?)?1[3-9]\d[-\s]?\d{4}[-\s]?\d{4}|400[-\s]?\d{3}[-\s]?\d{4}|0\d{2,3}-\d{7,8}|微信|加微|wechat)/i

const message = useMessage()
const auth = useAuthStore()
const route = useRoute()
const router = useRouter()

const activeTab = ref<'sticker' | 'alert_compliance' | 'backup'>('sticker')
const loading = ref(false)
const workspace = ref<WorkspaceResponse | null>(null)

// Tab 1: Sticker state
const selectedProductId = ref('')
const selectedBatchCode = ref('')
const stickerSize = ref<'50x30' | '60x40'>('50x30')
const taglineInput = ref('')
const debouncedTagline = ref('')
const savedTagline = ref('')
const taglineInputRef = ref<HTMLInputElement | null>(null)
const enableTagline = ref(true)
const showBatchOnSticker = ref(true)
const showSpecGuide = ref(false)
const savingTagline = ref(false)
const exportingPng = ref(false)
const batchDownloading = ref(false)
const batchProgressText = ref('')
const sampleSaving = ref(false)
const sampleConfirmed = ref(false)
const sampleLabels = { missing: '尚未验样', waiting: '等待实扫', fail: '退回待重验', pass: '本版已确认', expired: '已超时，请重验', unavailable: '待核实', loading: '读取中' }
const sampleState = ref<keyof typeof sampleLabels>('unavailable')
const sampleReview = ref<Awaited<ReturnType<typeof apiSampleStatus>>>()
const sampleLocked = computed(() => ['flagged', 'ready'].includes(sampleReview.value?.review || ''))
const sampleReceipt = ref('')
const validReceipt = computed(() => sampleState.value === 'waiting' && /^[a-f0-9]{10}$/i.test(sampleReceipt.value))
let sampleRevision = 0
async function refreshSample() {
  const rev = ++sampleRevision
  sampleConfirmed.value = false
  sampleReceipt.value = ''
  const design = currentStickerDesign()
  const product = selectedProduct.value
  sampleState.value = 'unavailable'
  sampleReview.value = undefined
  if (!sampleCanCheck.value || !design || !product) return
  sampleState.value = 'loading'
  try {
    const info = await apiSampleStatus(product.id, { ...design, batch_code: selectedBatchCode.value })
    if (rev === sampleRevision) {
      sampleReview.value = info
      sampleState.value = info.status
    }
  } catch {
    if (rev === sampleRevision) sampleState.value = 'unavailable'
  }
}
const previewLoading = ref(false)
const copiedShortUrl = ref(false)
const cacheBust = ref(Date.now())
let taglineDebounceTimer: ReturnType<typeof setTimeout> | null = null
let shortUrlCopyTimer: ReturnType<typeof setTimeout> | null = null

// Tab 2A: Webhook state
const webhookPlatform = ref<'wecom' | 'feishu'>('wecom')
const webhookUrl = ref('')
const contactWechat = ref('')
const triggerClaimCreated = ref(true)
const triggerHighRiskFault = ref(true)
const showWebhookGuide = ref(false)
const savingWebhook = ref(false)
const testingHook = ref(false)
const webhookFeedback = ref<WebhookTestResult | null>(null)
const copiedReceipt = ref(false)
let receiptCopyTimer: ReturnType<typeof setTimeout> | null = null

// Tab 2B: Compliance state
const complianceMode = ref<ChannelComplianceProfile>('STANDARD_DIRECT')
const hideExternalLinks = ref(false)
const forceMultilang = ref(false)
const showNoReturnNotice = ref(true)
const showComplianceDetails = ref(false)
const savingCompliance = ref(false)

// Tab 3: Backup state
const downloadingZip = ref(false)
const backupProgressText = ref('正在打包离线逃生包...')
const lastBackup = ref<BackupMetadata | null>(null)
const backupModelsCount = ref(0)
const expandedProductIds = ref<string[]>([])

const selectedProduct = computed(
  () => workspace.value?.products.find((p) => p.id === selectedProductId.value) || null,
)
const selectedProductDisplayLabel = computed(() =>
  selectedProduct.value ? formatProductOption(selectedProduct.value) : '选择机型',
)
const selectedBatchDisplayLabel = computed(() => {
  const g = selectedProduct.value?.guides?.find((item) => item.batch_code === selectedBatchCode.value)
  if (!g) return selectedBatchCode.value || '默认批次'
  const label = g.batch_label_i18n?.zh || g.batch_label_i18n?.en || ''
  return label ? `${g.batch_code} · ${label}` : g.batch_code
})
const selectedChannel = computed(() => selectedProduct.value?.channels?.[0] || null)
const activeTaglineLang = computed<'zh' | 'en'>(() =>
  complianceMode.value === 'AMAZON_PURE_SUPPORT' ||
  selectedChannel.value?.channel_compliance_profile === 'AMAZON_PURE_SUPPORT'
    ? 'en'
    : 'zh',
)

const isTaglineDirty = computed(
  () => taglineInput.value.trim() !== savedTagline.value.trim(),
)

const entryShortUrl = computed(() => {
  if (!selectedChannel.value) return ''
  const rawEntry = (selectedChannel.value.entry_url || '').trim()
  if (!rawEntry) return ''
  const base = rawEntry.replace(/\/+$/, '')
  if (showBatchOnSticker.value && selectedBatchCode.value) {
    const sep = base.includes('?') ? '&' : '?'
    return `${base}${sep}batch=${encodeURIComponent(selectedBatchCode.value)}`
  }
  return base
})

function buildStickerSvgUrl(taglineText: string, extra?: Record<string, string>): string {
  if (!selectedChannel.value) return ''
  const params = new URLSearchParams({
    size: stickerSize.value,
    lang: activeTaglineLang.value,
    show_batch: showBatchOnSticker.value ? '1' : '0',
    t: String(cacheBust.value),
    ...(extra || {}),
  })
  if (selectedBatchCode.value) params.set('batch', selectedBatchCode.value)
  const trimmedTagline = enableTagline.value ? taglineText.trim() : ''
  if (trimmedTagline) params.set('tagline', trimmedTagline)
  return `/api/v1/sticker/${encodeURIComponent(selectedChannel.value.short_code)}.svg?${params.toString()}`
}

const liveStickerPreviewUrl = computed(() => buildStickerSvgUrl(debouncedTagline.value))

const backupStatusHint = computed(() => {
  if (downloadingZip.value) {
    return `${backupProgressText.value} 请勿关闭当前页面。`
  }
  return '压缩包内含独立 index.html、data.json、assets/ 图纸与 stickers/ 源文件，解压后断网双击即可翻看。'
})

// Amazon Pre-Flight Checks across all workspace.products
interface AmazonCheckItem {
  key: string
  title: string
  passed: boolean
  detail: string
  actionLabel?: string
  onFix: () => void
}

const amazonPreflightChecks = computed<AmazonCheckItem[]>(() => {
  const products = workspace.value?.products || []

  // 1. Spares external reorder_url
  const productsWithLinks: Array<{ product: WorkspaceProduct; skus: string[] }> = []
  for (const p of products) {
    const skus = (p.spares || [])
      .filter((sp: any) => typeof sp?.reorder_url === 'string' && sp.reorder_url.trim().length > 0)
      .map((sp: any) => sp.sku || sp.name_i18n?.zh || '未命名配件')
    if (skus.length > 0) {
      productsWithLinks.push({ product: p, skus })
    }
  }
  const checkLinks: AmazonCheckItem = productsWithLinks.length === 0
    ? {
        key: 'spares_links',
        title: '耗材/配件外部复购链接剥离检查',
        passed: true,
        detail: '全部机型的配件与耗材均未包含外部购买链接，符合亚马逊无外链要求。',
        onFix: () => {},
      }
    : {
        key: 'spares_links',
        title: '耗材/配件外部复购链接剥离检查',
        passed: false,
        detail: `发现 ${productsWithLinks.length} 款机型仍配置有耗材外链（${productsWithLinks.map((x) => `${x.product.model_code}: ${x.skus.join(', ')}`).join('；')}），建议清理避免误展示。`,
        actionLabel: '去清理外链',
        onFix: () => {
          void router.push({
            path: '/guides',
            query: { product: productsWithLinks[0].product.id, section: 'spares' },
          })
        },
      }

  // 2. Sticker tagline forbidden words (persisted zh/en/de + anti_mix_tag + active draft)
  const forbiddenHits: Array<{ product: WorkspaceProduct; hit: string }> = []
  for (const p of products) {
    for (const ch of p.channels || []) {
      const titleVals = Object.values(ch.sticker_config_json?.title || {}).map((v) => String(v || ''))
      const candidates = [
        ...titleVals,
        String(ch.sticker_config_json?.anti_mix_tag || ''),
        p.id === selectedProductId.value ? taglineInput.value : '',
      ]
      const matchedText = candidates.find((txt) => txt && AMAZON_FORBIDDEN_REGEX.test(txt))
      if (matchedText) {
        const m = matchedText.match(AMAZON_FORBIDDEN_REGEX)
        forbiddenHits.push({ product: p, hit: m?.[0] || matchedText })
        break
      }
    }
  }
  const checkTagline: AmazonCheckItem = forbiddenHits.length === 0
    ? {
        key: 'sticker_forbidden',
        title: '贴纸引导短句与营销敏感词扫描',
        passed: true,
        detail: '已扫描所有机型贴纸文案，未检测到好评、返现、微信、淘宝等高风险引导词。',
        onFix: () => {},
      }
    : {
        key: 'sticker_forbidden',
        title: '贴纸引导短句与营销敏感词扫描',
        passed: false,
        detail: `检测到潜在违规词（${forbiddenHits.map((x) => `${x.product.model_code}:「${x.hit}」`).join('；')}），请修改为纯安装与支持说明。`,
        actionLabel: '去修改短句',
        onFix: () => {
          selectedProductId.value = forbiddenHits[0].product.id
          syncProductFields()
          activeTab.value = 'sticker'
          void nextTick(() => taglineInputRef.value?.focus())
        },
      }

  // 3. Domestic phone / private WeChat in emergency_contact
  const contactHits: Array<{ product: WorkspaceProduct; matched: string }> = []
  for (const p of products) {
    const ec = p.emergency_contact || {}
    const phone = String(ec.phone || '').trim()
    const email = String(ec.email || '').trim()
    const note = String(ec.note || '').trim()
    const label = String(ec.label || '').trim()
    const wechat = String((ec as Record<string, unknown>).wechat || '').trim()
    const combined = `${phone} ${note} ${label} ${wechat}`.trim()
    if (combined && DOMESTIC_CONTACT_REGEX.test(combined)) {
      const m = combined.match(DOMESTIC_CONTACT_REGEX)
      contactHits.push({ product: p, matched: m?.[0] || combined })
    } else if (phone && !email) {
      contactHits.push({ product: p, matched: '仅配电话未配跨境邮箱' })
    }
  }
  const checkContact: AmazonCheckItem = contactHits.length === 0
    ? {
        key: 'domestic_contact',
        title: '紧急联络方式与国内私域隔离检查',
        passed: true,
        detail: '全部机型紧急技术联络信息均无国内手机、400 电话或微信引流字样，且均配置了官方支持邮箱。',
        onFix: () => {},
      }
    : {
        key: 'domestic_contact',
        title: '紧急联络方式与国内私域隔离检查',
        passed: false,
        detail: `发现 ${contactHits.map((x) => `${x.product.model_code}(含「${x.matched}」)`).join('、')}，建议改为跨境官方支持邮箱。`,
        actionLabel: '去修改联系方式',
        onFix: () => {
          void router.push({
            path: '/guides',
            query: { product: contactHits[0].product.id, section: 'settings' },
          })
        },
      }

  // 4. English completeness scan across all active batches
  const missingEnList: Array<{ product: WorkspaceProduct; missingCount: number }> = []
  for (const p of products) {
    let missing = 0
    if (!String(p.name_i18n?.en || '').trim()) missing += 1
    const activeGuides = p.guides.filter((g) => g.is_active)
    const scanGuides = activeGuides.length ? activeGuides : p.guides.slice(0, 1)
    for (const g of scanGuides) {
      for (const st of g.content?.steps || []) {
        if (!String(st?.title?.en || '').trim() || !String(st?.instruction?.en || '').trim()) {
          missing += 1
        }
      }
      for (const fc of g.content?.fault_cards || []) {
        if (!String(fc?.symptom_title?.en || '').trim()) {
          missing += 1
        }
      }
    }
    if (missing > 0) {
      missingEnList.push({ product: p, missingCount: missing })
    }
  }
  const checkEnglish: AmazonCheckItem = missingEnList.length === 0
    ? {
        key: 'english_completeness',
        title: '英文主文案完整性检查（Global 强制回退兜底）',
        passed: true,
        detail: '全部机型的产品名、安装步骤与故障卡均已补齐英文版本。',
        onFix: () => {},
      }
    : {
        key: 'english_completeness',
        title: '英文主文案完整性检查（Global 强制回退兜底）',
        passed: false,
        detail: `${missingEnList.map((x) => `${x.product.model_code} 缺 ${x.missingCount} 处英文`).join('；')}，建议在「产品指南」一键 AI 翻译补齐。`,
        actionLabel: '去补齐英文',
        onFix: () => {
          void router.push({
            path: '/guides',
            query: { product: missingEnList[0].product.id, lang: 'en' },
          })
        },
      }

  return [checkLinks, checkTagline, checkContact, checkEnglish]
})

const amazonWarnCount = computed(
  () => amazonPreflightChecks.value.filter((item) => !item.passed).length,
)

function syncProductFields() {
  if (!selectedProduct.value) return
  selectedBatchCode.value = selectedProduct.value.guides?.[0]?.batch_code || ''
  const ch = selectedProduct.value.channels?.[0]
  const titleMap = ch?.sticker_config_json?.title || {}
  const initialTagline =
    activeTaglineLang.value === 'en'
      ? (titleMap.en || titleMap.zh || 'Setup Help / Error Fix / Replacement Parts')
      : (titleMap.zh || titleMap.en || '扫码看3步安装 · 少件免费直补')
  taglineInput.value = initialTagline
  debouncedTagline.value = initialTagline
  savedTagline.value = initialTagline
}

function onSelectProduct() {
  syncProductFields()
}

function applyRouteQuery() {
  const qTab = typeof route.query.tab === 'string' ? route.query.tab.trim() : ''
  if (qTab === 'sticker' || qTab === 'alert_compliance' || qTab === 'backup') {
    activeTab.value = qTab
  }
  const qProd = typeof route.query.product === 'string' ? route.query.product.trim() : ''
  if (qProd && workspace.value?.products?.length) {
    const matched = workspace.value.products.find(
      (p) => p.id === qProd || p.model_code.toLowerCase() === qProd.toLowerCase(),
    )
    if (matched && selectedProductId.value !== matched.id) {
      selectedProductId.value = matched.id
      syncProductFields()
    }
  }
}

async function loadWorkspace() {
  loading.value = true
  try {
    workspace.value = await apiGetWorkspace()
    const t = workspace.value.tenant
    webhookUrl.value = t.notify_webhook_url || ''
    contactWechat.value = t.contact_wechat || ''
    const dc = t.deploy_config
    if (dc) {
      webhookPlatform.value = dc.webhook_platform
      triggerClaimCreated.value = dc.webhook_triggers.claim_created
      triggerHighRiskFault.value = dc.webhook_triggers.high_risk_fault
      hideExternalLinks.value = dc.compliance_options.hide_external_links
      forceMultilang.value = dc.compliance_options.force_multilang
      showNoReturnNotice.value = dc.compliance_options.show_no_return_notice
      lastBackup.value = dc.last_backup
    }
    complianceMode.value = t.cross_border_mode ? 'AMAZON_PURE_SUPPORT' : 'STANDARD_DIRECT'
    backupModelsCount.value = workspace.value.products.length

    if (!selectedProductId.value && workspace.value.products.length) {
      selectedProductId.value = workspace.value.products[0].id
      syncProductFields()
    }
    applyRouteQuery()
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '加载配置失败')
  } finally {
    loading.value = false
  }
}

async function saveDefaultTagline() {
  if (!selectedChannel.value || !selectedProduct.value) return
  savingTagline.value = true
  try {
    const langKey = activeTaglineLang.value
    const cleaned =
      taglineInput.value.trim() ||
      (langKey === 'en' ? 'Setup Help / Error Fix / Replacement Parts' : '扫码看安装与排障指南')
    const existingTitle = selectedChannel.value.sticker_config_json?.title || {}
    const nextTitle: Record<string, string> = {
      ...existingTitle,
      zh: existingTitle.zh || '扫码看安装与排障指南',
      en: existingTitle.en || 'Setup Help / Error Fix / Replacement Parts',
      [langKey]: cleaned,
    }
    await apiUpdateChannelConfig(selectedChannel.value.id, {
      channel_compliance_profile: selectedChannel.value.channel_compliance_profile,
      sticker_config_json: {
        ...(selectedChannel.value.sticker_config_json || {}),
        anti_mix_tag: selectedChannel.value.sticker_config_json?.anti_mix_tag || selectedProduct.value.model_code,
        title: nextTitle,
      },
    })
    if (!selectedChannel.value.sticker_config_json) {
      selectedChannel.value.sticker_config_json = {}
    }
    selectedChannel.value.sticker_config_json.title = nextTitle
    taglineInput.value = cleaned
    debouncedTagline.value = cleaned
    savedTagline.value = cleaned
    cacheBust.value = Date.now()
    message.success('已设为该机型默认贴纸引导短句')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '保存失败')
  } finally {
    savingTagline.value = false
  }
}

async function copyEntryUrl() {
  if (!entryShortUrl.value) return
  try {
    await navigator.clipboard.writeText(entryShortUrl.value)
    copiedShortUrl.value = true
    if (shortUrlCopyTimer) clearTimeout(shortUrlCopyTimer)
    shortUrlCopyTimer = setTimeout(() => {
      copiedShortUrl.value = false
    }, 1800)
    message.success('已复制 302 印刷入口短链')
  } catch {
    message.warning('复制受限，请手动复制地址')
  }
}

function triggerFileDownload(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}

async function downloadStickerSvg() {
  if (!selectedChannel.value) return
  try {
    const res = await fetch(buildStickerSvgUrl(taglineInput.value, { download: '1' }))
    if (!res.ok) throw new Error('SVG 获取失败')
    const blob = await res.blob()
    const batchSuffix = showBatchOnSticker.value && selectedBatchCode.value ? `-${selectedBatchCode.value}` : ''
    triggerFileDownload(blob, `sticker-${selectedChannel.value.short_code}${batchSuffix}-${stickerSize.value}.svg`)
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '下载失败')
  }
}

const sampleCanCheck = computed(() => Boolean(
  selectedProduct.value?.official_status === 'v1_published' && selectedProduct.value.state_event_id
  && selectedChannel.value && selectedBatchCode.value && showBatchOnSticker.value,
))

watch([selectedProductId, selectedBatchCode, stickerSize, taglineInput, enableTagline, showBatchOnSticker,
  activeTaglineLang, () => selectedChannel.value?.short_code, () => selectedProduct.value?.state_event_id,
  () => selectedProduct.value?.official_status],
  () => { void refreshSample() }, { flush: 'post' },
)

function currentStickerDesign() {
  const product = selectedProduct.value
  const channel = selectedChannel.value
  if (!product?.state_event_id || !channel) return null
  return {
    entry_code: channel.short_code,
    publication_id: product.state_event_id,
    size: stickerSize.value,
    lang: activeTaglineLang.value,
    tagline: enableTagline.value ? taglineInput.value.trim() : '',
  }
}

async function saveSample(result: 'pass' | 'fail' | 'start') {
  const design = currentStickerDesign()
  const product = selectedProduct.value
  if (!sampleCanCheck.value || sampleSaving.value || !design || !product || (result === 'pass' && (!sampleConfirmed.value || !validReceipt.value))) return
  sampleSaving.value = true
  try {
    await apiRecordStickerSample(product.id, {
      ...design, batch_code: selectedBatchCode.value,
      receipt: result === 'pass' ? sampleReceipt.value : undefined,
      request_key: `sample_${Date.now()}_${Math.random().toString(36).slice(2)}`, result,
    })
    sampleConfirmed.value = false
    message.success(result === 'start' ? '请用手机扫刚打印的样贴' : result === 'pass' ? '已登记本次实扫，批印前请核对复核状态' : '已记录失败，重新试扫通过前无法批量下载')
  } catch (err) {
    message.error(err instanceof Error ? err.message : '样贴记录失败')
  } finally {
    sampleSaving.value = false
    await refreshSample()
  }
}

async function downloadAllBatchesSvg() {
  const design = currentStickerDesign()
  const product = selectedProduct.value
  if (!design || !product || !sampleCanCheck.value || sampleSaving.value || batchDownloading.value || sampleLocked.value) {
    message.warning('先正式发布并试扫当前版本的样贴')
    return
  }
  batchDownloading.value = true
  batchProgressText.value = '正在核对样贴…'
  try {
    const blob = await apiDownloadStickerBatch(product.id, { ...design, batch_codes: product.guides.map(guide => guide.batch_code) })
    triggerFileDownload(blob, `stickers-${design.entry_code}-${design.size}.zip`)
    message.success('已下载当前版批量印刷包')
  } catch (err) {
    message.error(err instanceof Error ? err.message : '批量导出失败')
    await refreshSample()
  } finally {
    batchDownloading.value = false
    batchProgressText.value = ''
  }
}

async function downloadStickerPng300Dpi() {
  if (!selectedChannel.value) return
  exportingPng.value = true
  try {
    const res = await fetch(buildStickerSvgUrl(taglineInput.value))
    if (!res.ok) throw new Error('SVG 获取失败')
    const svgText = await res.text()
    const svgBlob = new Blob([svgText], { type: 'image/svg+xml;charset=utf-8' })
    const svgUrl = URL.createObjectURL(svgBlob)

    // Exact 300 DPI pixel dimensions: 50x30mm -> 591x354px; 60x40mm -> 709x472px
    const widthPx = stickerSize.value === '60x40' ? 709 : 591
    const heightPx = stickerSize.value === '60x40' ? 472 : 354

    await new Promise<void>((resolve, reject) => {
      const img = new Image()
      img.onload = () => {
        const canvas = document.createElement('canvas')
        canvas.width = widthPx
        canvas.height = heightPx
        const ctx = canvas.getContext('2d')
        if (!ctx) {
          URL.revokeObjectURL(svgUrl)
          reject(new Error('Canvas 初始化失败'))
          return
        }
        ctx.fillStyle = '#FFFFFF'
        ctx.fillRect(0, 0, widthPx, heightPx)
        ctx.drawImage(img, 0, 0, widthPx, heightPx)
        URL.revokeObjectURL(svgUrl)
        canvas.toBlob((pngBlob) => {
          if (!pngBlob) {
            reject(new Error('PNG 导出失败'))
            return
          }
          triggerFileDownload(pngBlob, `sticker-${selectedChannel.value!.short_code}-${stickerSize.value}-300dpi.png`)
          resolve()
        }, 'image/png')
      }
      img.onerror = () => {
        URL.revokeObjectURL(svgUrl)
        reject(new Error('SVG 渲染失败'))
      }
      img.src = svgUrl
    })
    message.success(`已导出 300DPI 高清 PNG (${widthPx}×${heightPx}px)`)
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : 'PNG 导出失败')
  } finally {
    exportingPng.value = false
  }
}

async function printThermalSticker() {
  if (!selectedChannel.value) return
  try {
    const res = await fetch(buildStickerSvgUrl(taglineInput.value))
    if (!res.ok) throw new Error('读取贴纸失败')
    const svgText = await res.text()
    const [wMm, hMm] = stickerSize.value === '60x40' ? [60, 40] : [50, 30]

    const iframe = document.createElement('iframe')
    iframe.style.position = 'fixed'
    iframe.style.right = '0'
    iframe.style.bottom = '0'
    iframe.style.width = '0'
    iframe.style.height = '0'
    iframe.style.border = '0'
    document.body.appendChild(iframe)

    const doc = iframe.contentWindow?.document
    if (!doc || !iframe.contentWindow) {
      iframe.remove()
      throw new Error('无法创建打印上下文')
    }
    doc.open()
    doc.write(`<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  @page { size: ${wMm}mm ${hMm}mm; margin: 0; }
  html, body { margin: 0; padding: 0; width: ${wMm}mm; height: ${hMm}mm; overflow: hidden; }
  svg { width: ${wMm}mm; height: ${hMm}mm; display: block; }
  @media print {
    html, body { width: ${wMm}mm; height: ${hMm}mm; }
  }
</style>
</head>
<body>${svgText}</body>
</html>`)
    doc.close()
    setTimeout(() => {
      iframe.contentWindow?.focus()
      iframe.contentWindow?.print()
      setTimeout(() => iframe.remove(), 1500)
    }, 150)
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '打印启动失败')
  }
}

async function persistWebhookSettings() {
  await apiUpdateMerchantSettings({
    notify_webhook_url: webhookUrl.value.trim() || null,
    contact_wechat: contactWechat.value.trim() || null,
    webhook_platform: webhookPlatform.value,
    webhook_triggers: {
      claim_created: triggerClaimCreated.value,
      high_risk_fault: triggerHighRiskFault.value,
    },
  })
}

async function saveWebhookOnly() {
  savingWebhook.value = true
  try {
    await persistWebhookSettings()
    message.success('群机器人配置已保存')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '保存失败')
  } finally {
    savingWebhook.value = false
  }
}

async function saveAndTestWebhook() {
  if (!webhookUrl.value.trim()) {
    message.warning('请先填写 Webhook 地址')
    return
  }
  testingHook.value = true
  webhookFeedback.value = null
  try {
    await persistWebhookSettings()
    const res = await apiTestMerchantWebhook()
    webhookFeedback.value = res
    if (res.ok) {
      message.success(res.provider_message || '测试消息已发送')
    } else {
      message.error(res.provider_message || '测试消息推送失败')
    }
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '请求失败')
  } finally {
    testingHook.value = false
  }
}

async function copyWebhookReceipt() {
  if (!webhookFeedback.value) return
  const fb = webhookFeedback.value
  const lines = [
    `平台: ${fb.platform}`,
    `状态: ${fb.ok ? '成功' : '失败'} (HTTP ${fb.http_status ?? 'ERR'}, code=${fb.provider_code})`,
    `详情: ${fb.provider_message}`,
    ...(fb.raw_response ? [`原始返回: ${fb.raw_response}`] : []),
  ]
  try {
    await navigator.clipboard.writeText(lines.join('\n'))
    copiedReceipt.value = true
    if (receiptCopyTimer) clearTimeout(receiptCopyTimer)
    receiptCopyTimer = setTimeout(() => {
      copiedReceipt.value = false
    }, 1800)
    message.success('已复制回执详情')
  } catch {
    message.warning('复制受限，请手动复制')
  }
}

function selectComplianceMode(mode: ChannelComplianceProfile) {
  complianceMode.value = mode
  onComplianceModePreset()
}

function onComplianceModePreset() {
  if (complianceMode.value === 'AMAZON_PURE_SUPPORT') {
    hideExternalLinks.value = true
    forceMultilang.value = true
    showNoReturnNotice.value = true
  } else {
    hideExternalLinks.value = false
    forceMultilang.value = false
  }
}

async function saveCompliancePolicy() {
  savingCompliance.value = true
  try {
    const res = await apiUpdateMerchantCompliance({
      mode: complianceMode.value,
      hide_external_links: hideExternalLinks.value,
      force_multilang: forceMultilang.value,
      show_no_return_notice: showNoReturnNotice.value,
    })
    if (auth.merchant) {
      auth.updateMerchant({ ...auth.merchant, cross_border_mode: Boolean(res.cross_border_mode) })
    }
    cacheBust.value = Date.now()
    message.success('合规策略已入库，刷新手机端 H5 即刻生效')
    await loadWorkspace()
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '保存失败')
  } finally {
    savingCompliance.value = false
  }
}

function toggleExpandProduct(productId: string) {
  if (expandedProductIds.value.includes(productId)) {
    expandedProductIds.value = expandedProductIds.value.filter((id) => id !== productId)
  } else {
    expandedProductIds.value = [...expandedProductIds.value, productId]
  }
}

function isProductExpanded(productId: string): boolean {
  return expandedProductIds.value.includes(productId)
}

function guideAuthStatusLabel(g: WorkspaceGuide): string {
  if (!g.content_confirmed_at) return '待授权发布'
  if (g.has_unpublished_draft) return '已发布（有草稿未推）'
  return '已授权上线'
}

function guideAuthBadgeClass(g: WorkspaceGuide): string {
  if (!g.content_confirmed_at) return 'bg-[#FFFBEB] text-[#B45309]'
  if (g.has_unpublished_draft) return 'bg-[#EFF6FF] text-[#1D4ED8]'
  return 'bg-[#ECFDF5] text-[#059669]'
}

function countGuideImages(g: WorkspaceGuide): number {
  const urls = new Set<string>()
  if (g.batch_thumb_url) urls.add(g.batch_thumb_url)
  for (const ub of g.content?.unboxing_items || []) {
    if (ub?.thumb_url) urls.add(ub.thumb_url)
  }
  for (const st of g.content?.steps || []) {
    if (st?.poster_url) urls.add(st.poster_url)
    if (st?.photo_check?.pass_ref_img_url) urls.add(st.photo_check.pass_ref_img_url)
    if (st?.photo_check?.fail_ref_img_url) urls.add(st.photo_check.fail_ref_img_url)
  }
  return urls.size
}

async function handleDownloadBackup() {
  downloadingZip.value = true
  backupProgressText.value = '正在汇总全机型配置与图纸...'
  const stageTimer = setTimeout(() => {
    if (downloadingZip.value) {
      backupProgressText.value = '正在生成离线逃生包 (.zip)...'
    }
  }, 500)
  try {
    await apiDownloadOfflineBackup()
    const status = await apiGetBackupStatus()
    lastBackup.value = status.last_backup
    backupModelsCount.value = status.models_count
    message.success('离线逃生包已生成并开始下载')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '打包失败')
  } finally {
    clearTimeout(stageTimer)
    downloadingZip.value = false
    backupProgressText.value = '正在打包离线逃生包...'
  }
}

function countSteps(p: WorkspaceProduct): number {
  return p.guides.reduce((sum, g) => sum + (g.content?.steps?.length || 0), 0)
}

function countFaults(p: WorkspaceProduct): number {
  return p.guides.reduce((sum, g) => sum + (g.content?.fault_cards?.length || 0), 0)
}

function formatProductOption(p: WorkspaceProduct): string {
  const rawName = (p.name_i18n?.zh || p.name_i18n?.en || '').trim()
  const code = (p.model_code || '').trim()
  if (!rawName) return code
  if (!code) return rawName
  if (rawName.toLowerCase().includes(code.toLowerCase())) {
    return rawName
  }
  return `${code} · ${rawName}`
}

function formatDateTime(iso: string): string {
  if (!iso) return '—'
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function formatBytes(bytes: number): string {
  if (!bytes) return '0 B'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`
}

// 350ms debounce on taglineInput -> debouncedTagline
watch(taglineInput, (val) => {
  if (taglineDebounceTimer) clearTimeout(taglineDebounceTimer)
  taglineDebounceTimer = setTimeout(() => {
    debouncedTagline.value = val
  }, 350)
})

// Smooth loading indicator without blanking the preview image
watch(liveStickerPreviewUrl, (next, prev) => {
  if (next && next !== prev) {
    previewLoading.value = true
  }
})

watch(
  () => [route.query.tab, route.query.product],
  () => {
    if (workspace.value) {
      applyRouteQuery()
    }
  },
)

onMounted(loadWorkspace)

onUnmounted(() => {
  if (taglineDebounceTimer) clearTimeout(taglineDebounceTimer)
  if (shortUrlCopyTimer) clearTimeout(shortUrlCopyTimer)
  if (receiptCopyTimer) clearTimeout(receiptCopyTimer)
})
</script>

<style scoped>
.ak-blueprint-mat {
  background-color: #f9fafb;
  background-image: radial-gradient(#d1d5db 0.85px, transparent 0.85px);
  background-size: 16px 16px;
}
</style>
