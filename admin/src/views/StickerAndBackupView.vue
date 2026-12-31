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
        <span>{{ loc.bi('热敏贴纸', 'Stickers') }}</span>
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
        <span>{{ loc.bi('告警合规', 'Compliance') }}</span>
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
        <span>{{ loc.bi('离线包', 'Offline') }}</span>
        <span
          v-if="activeTab === 'backup'"
          class="absolute bottom-0 left-1/2 -translate-x-1/2 w-8 h-[2px] bg-[#111827]"
        />
      </button>
    </nav>

    <!-- Desktop & Half-Screen Segmented Pill Navigation (>= 600px) -->
    <nav class="hidden min-[600px]:inline-flex items-center bg-[#EAECEF]/85 p-1 rounded-[12px] gap-1 max-w-full overflow-x-auto ak-no-scrollbar" :aria-label="loc.bi('部署子菜单', 'Deploy menu')">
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
        {{ loc.bi('热敏贴纸打印', 'Thermal Stickers') }}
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
        <span>{{ loc.bi('群告警与合规', 'Alerts & Compliance') }}</span>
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
        {{ loc.bi('离线手册', 'Offline Manual') }}
      </button>
    </nav>

    <div v-if="loading && !workspace" class="ak-panel p-10 text-center text-xs text-[#6B7280]">
      {{ loc.bi('正在加载数据...', 'Loading data...') }}
    </div>

    <!-- TAB 1: Thermal Sticker Print (Preview Pinned First on Mobile, Flat Parameter Card Below) -->
    <section v-else-if="workspace && activeTab === 'sticker'">
      <div v-if="!selectedProduct || !selectedChannel" class="ak-panel py-12 px-5 text-center text-xs text-[#6B7280]">
        {{ loc.bi('当前商户暂无机型，请先在「产品指南」创建产品', 'No products yet. Create one in Product Guides first.') }}
      </div>

      <div v-else class="grid grid-cols-1 lg:grid-cols-12 gap-2.5 min-[600px]:gap-4 items-start">
        <!-- Parameter Card (order-2 on <1024px so preview appears first on mobile) -->
        <div class="order-2 lg:order-1 lg:col-span-5 ak-panel divide-y divide-[#F2F3F5] overflow-hidden min-w-0">
          <!-- Group 1: Model & Batch (Single-Line .ak-select + Single ChevronDown) -->
          <div class="p-3.5 min-[600px]:p-5 space-y-3">
            <div class="text-[11px] font-semibold text-[#86909C] tracking-wide">{{ loc.bi('产品与批次', 'Model & Batch') }}</div>

            <div>
              <label class="block text-xs font-medium text-[#4E5969] mb-1.5">{{ loc.bi('选择机型', 'Select Model') }}</label>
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
              <label class="block text-xs font-medium text-[#4E5969] mb-1.5">{{ loc.bi('硬件批次', 'Hardware Batch') }}</label>
              <div class="relative flex items-center w-full h-10 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus-within:bg-white focus-within:border-[#111827] transition">
                <span class="flex-1 min-w-0 truncate whitespace-nowrap pl-3 pr-8 text-[13.5px] font-medium text-[#1D2129] pointer-events-none select-none">
                  {{ selectedBatchDisplayLabel }}
                </span>
                <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
                <select
                  v-model="selectedBatchCode"
                  :aria-label="loc.bi('硬件批次', 'Hardware Batch')"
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
            <div class="text-[11px] font-semibold text-[#86909C] tracking-wide">{{ loc.bi('贴纸规格', 'Sticker Size') }}</div>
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
                {{ loc.bi('50×30mm 机身', '50×30mm Device') }}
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
                {{ loc.bi('60×40mm 外箱', '60×40mm Box') }}
              </button>
            </div>
          </div>

          <!-- Group 3: Tagline & Batch Option (Qianniu iOS Capsule Switches) -->
          <div class="p-3.5 min-[600px]:p-5 space-y-3">
            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-1.5 min-w-0">
                <label for="ak-sticker-tagline-input" class="text-[12.5px] font-semibold text-[#1D2129]">
                  {{ loc.bi('引导短句', 'Tagline') }}
                </label>
                <span
                  v-if="enableTagline && isTaglineDirty"
                  class="inline-flex items-center px-1.5 py-0.5 rounded bg-[#FFF7E8] text-[10px] font-semibold text-[#D46B08]"
                >
                  {{ loc.bi('未保存', 'Unsaved') }}
                </span>
              </div>

              <div class="flex items-center gap-2.5 shrink-0">
                <button
                  v-if="enableTagline"
                  type="button"
                  :disabled="savingTagline || !!labelIssue"
                  class="text-xs font-medium transition cursor-pointer disabled:opacity-50"
                  :class="
                    isTaglineDirty
                      ? 'px-2.5 py-1 rounded-[6px] bg-[#2563EB] hover:bg-[#1D4ED8] text-white font-semibold'
                      : 'text-[#2563EB] hover:underline'
                  "
                  @click="saveDefaultTagline"
                >
                  {{ savingTagline ? loc.bi('保存中...', 'Saving...') : loc.bi('设为默认', 'Set Default') }}
                </button>
                <button
                  type="button"
                  role="switch"
                  :aria-label="loc.bi('自定义引导短句', 'Custom tagline')"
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
              :aria-invalid="!!labelIssue"
              :placeholder="loc.bi('如：扫码查看官方产品使用指南', 'e.g. Scan for official product guide')"
              class="w-full h-10 min-[600px]:h-9.5 px-3 rounded-[8px] border bg-[#F7F8FA] focus:bg-white text-[14px] min-[600px]:text-[13px] text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
              :class="isTaglineDirty ? 'border-[#F59E0B]' : 'border-[#E5E6EB]'"
            />

            <p v-if="labelIssue" role="alert" class="text-xs leading-5 text-[#9A3412]">{{ labelIssue }}</p>
            <p v-else-if="!enableTagline" class="text-xs text-[#4B5563]">{{ loc.bi('使用本机型已保存的默认短句。', 'Using saved default tagline for this model.') }}</p>
            <div class="flex items-center justify-between gap-3 pt-1 border-t border-[#F2F3F5]">
              <div class="min-w-0">
                <span class="text-[12.5px] font-medium text-[#1D2129]">{{ loc.bi('附带批次号', 'Show Batch Code') }}</span>
                <span class="ml-1.5 ak-num text-[11px] text-[#86909C]">
                  {{ selectedBatchCode || loc.bi('无', 'None') }}
                </span>
              </div>
              <button
                type="button"
                role="switch"
                :aria-label="loc.bi('贴纸附带批次号', 'Show batch code on sticker')"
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
                <span>{{ loc.bi('产线贴标规格参考', 'Production Label Specs') }}</span>
              </span>
              <ChevronUp v-if="showSpecGuide" class="w-4 h-4 text-[#86909C] shrink-0" />
              <ChevronDown v-else class="w-4 h-4 text-[#86909C] shrink-0" />
            </button>

            <div v-if="showSpecGuide" class="px-3.5 min-[600px]:px-5 pb-4 pt-0.5 text-[11px] text-[#4E5969] space-y-2 leading-5">
              <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-2.5 py-1.5">
                  <span class="text-[#86909C]">{{ loc.bi('标准规格：', 'Standard size: ') }}</span>
                  <span class="font-medium text-[#1D2129] ak-num">50×30mm</span>{{ loc.bi('（机身主贴）', ' (body label)') }}
                </div>
                <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-2.5 py-1.5">
                  <span class="text-[#86909C]">{{ loc.bi('工业材质：', 'Material: ') }}</span>
                  <span class="font-medium text-[#1D2129]">{{ loc.bi('耐 -30℃~120℃ 哑银 PET', 'Matte silver PET (-30°C to 120°C)') }}</span>
                </div>
                <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-2.5 py-1.5">
                  <span class="text-[#86909C]">{{ loc.bi('卷筒芯径：', 'Core size: ') }}</span>
                  <span class="font-medium text-[#1D2129] ak-num">{{ loc.bi('40mm / 76mm 卷芯', '40mm / 76mm core') }}</span>
                </div>
                <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-2.5 py-1.5">
                  <span class="text-[#86909C]">{{ loc.bi('碳带要求：', 'Ribbon: ') }}</span>
                  <span class="font-medium text-[#1D2129]">{{ loc.bi('全树脂耐油抗刮碳带', 'Full resin, oil & scratch resistant') }}</span>
                </div>
              </div>
              <div class="rounded-[8px] border border-[#FDE68A] bg-[#FFFBEB] px-2.5 py-1.5 text-[#92400E]">
                <strong>{{ loc.bi('产线铁律：', 'Placement rule: ') }}</strong>{{ loc.bi('1 台机器只贴 1 张，仅贴永久刚性平面（主机正面/侧板/电气门内侧），严禁贴在出厂保护撕膜或定期更换滤芯上。', '1 sticker per unit on a permanent flat surface only. Never place on protective film or replaceable parts.') }}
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
                {{ loc.bi('1:1 打样预览', '1:1 Proof Preview') }} · {{ stickerSize === '60x40' ? '60×40mm' : '50×30mm' }}
              </span>
              <span class="text-[11px] text-[#86909C]">
                {{ loc.bi('302 短链换域不报废', 'Permanent 302 short link') }}
              </span>
            </div>

            <div class="flex items-center gap-1.5 shrink-0">
              <button
                type="button"
                :title="loc.bi(`复制 302 短链：${entryShortUrl}`, `Copy 302 link: ${entryShortUrl}`)"
                class="h-7.5 px-2.5 rounded-[8px] border border-[#E5E6EB] bg-white hover:bg-[#F7F8FA] text-[11px] font-medium text-[#4E5969] inline-flex items-center gap-1 transition cursor-pointer whitespace-nowrap"
                :disabled="!entryShortUrl"
                @click="copyEntryUrl"
              >
                <Check v-if="copiedShortUrl" class="w-3 h-3 text-[#059669]" />
                <Copy v-else class="w-3 h-3 text-[#86909C]" />
                <span>{{ copiedShortUrl ? loc.bi('已复制', 'Copied') : loc.bi('复制短链', 'Copy Link') }}</span>
              </button>
              <a
                :href="entryShortUrl || undefined"
                target="_blank"
                rel="noopener noreferrer"
                class="h-7.5 px-2.5 rounded-[8px] border border-[#E5E6EB] bg-white hover:bg-[#F7F8FA] text-[11px] font-medium text-[#2563EB] inline-flex items-center gap-1 no-underline transition whitespace-nowrap"
              >
                <ExternalLink class="w-3 h-3" />
                <span>{{ loc.bi('扫码预览', 'Preview') }}</span>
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
              <div v-if="labelIssue" class="p-3 text-xs text-[#4B5563]">{{ loc.bi('请先修改引导短句后再预览和印刷。', 'Fix the tagline before previewing or printing.') }}</div>
              <img v-else
                :src="liveStickerPreviewUrl"
                :alt="`${stickerSize} ${loc.bi('实时热敏贴纸', 'live thermal sticker')}`"
                class="w-full h-full object-contain transition-opacity duration-150"
                :class="previewLoading ? 'opacity-65' : 'opacity-100'"
                @load="previewLoading = false"
                @error="previewLoading = false"
              />
              <span
                v-if="previewLoading"
                class="absolute bottom-2 right-2 px-2 py-0.5 rounded bg-black/70 text-white text-[10px]"
              >
                {{ loc.bi('渲染中...', 'Rendering...') }}
              </span>
            </div>
          </div>

          <!-- Mobile Single-Row 302 Short Link + Copy Strip (< 600px) -->
          <div class="min-[600px]:hidden px-3 py-2 bg-[#F7F8FA] border-t border-[#ECEEF2] flex items-center justify-between gap-2 min-w-0">
            <span class="ak-num text-[10px] font-semibold text-[#86909C] bg-white border border-[#ECEEF2] px-1.5 py-0.5 rounded shrink-0">
              {{ loc.bi('302 短链', '302 Link') }}
            </span>
            <span class="ak-num text-[11.5px] text-[#1D2129] truncate min-w-0 flex-1">
              {{ entryShortUrl || loc.bi('入口缺失，请重新加载产品', 'Missing entry — reload product') }}
            </span>
            <button
              type="button"
              class="h-7 px-2.5 rounded-[6px] border border-[#E5E6EB] bg-white active:bg-[#F4F5F7] text-[11px] font-semibold text-[#2563EB] inline-flex items-center gap-1 cursor-pointer shrink-0 whitespace-nowrap"
              :disabled="!entryShortUrl"
                @click="copyEntryUrl"
            >
              <Check v-if="copiedShortUrl" class="w-3 h-3 text-[#059669]" />
              <Copy v-else class="w-3 h-3" />
              <span>{{ copiedShortUrl ? loc.bi('已复制', 'Copied') : loc.bi('一键复制', 'Copy') }}</span>
            </button>
            <a
              :href="entryShortUrl || undefined"
              target="_blank"
              rel="noopener noreferrer"
              :aria-label="loc.bi('扫码预览', 'Preview')"
              class="w-7 h-7 rounded-[6px] border border-[#E5E6EB] bg-white text-[#4E5969] inline-flex items-center justify-center shrink-0"
            >
              <ExternalLink class="w-3.5 h-3.5" />
            </a>
          </div>

          <div class="border-t border-[#ECEEF2] px-3 min-[600px]:px-5 py-3 space-y-2">
            <h3 class="text-xs font-semibold m-0">{{ loc.bi('实扫样贴', 'Sample Sticker Check') }} · {{ sampleLabels[sampleState] }}</h3>
            <div v-if="sampleReview?.review" class="rounded-lg bg-[#F5F6F8] p-3 text-xs leading-5 break-words" role="status">
              <strong v-if="sampleReview.review === 'flagged'">{{ loc.bi('平台退回核对 · ', 'Returned for review · ') }}{{ sampleReview.reason }}</strong>
              <strong v-else-if="sampleReview.review === 'ready'">{{ loc.bi('商家已登记重验，等平台复核', 'Re-check logged, awaiting platform review') }}</strong>
              <strong v-else>{{ loc.bi('平台已复核本次样贴', 'Platform verified this sample sticker') }}</strong>
              <div>{{ selectedChannel.short_code }} · {{ selectedBatchCode }} · {{ loc.bi('当前发布 ', 'Edition ') }}{{ selectedProduct.state_event_id }}</div>
              <div v-if="sampleReview.size && !sampleReview.same_design">
                {{ loc.bi(`上次登记为 ${sampleReview.size} mm ${sampleReview.lang}，与当前版式不同。请先核对后再操作。`, `Last check used ${sampleReview.size} mm (${sampleReview.lang}). Re-verify current layout.`) }}
              </div>
              <div v-if="sampleReview.review === 'flagged'">{{ loc.bi('请核对机身码、批次和版式，重新验样。若已投放的入口会误导买家，请先暂停分发。', 'Check model code, batch, and layout and re-test. Pause distribution if needed.') }}</div>
              <div v-if="sampleLocked">{{ loc.bi('本批次完成平台复核前，禁止批量下载。', 'Batch download locked until platform review completes.') }}</div>
            </div>
            <div class="flex flex-wrap gap-2 items-center text-xs">
              <button type="button" class="rounded-md px-3 py-2 bg-[#111827] text-white disabled:opacity-50"
                :disabled="!sampleCanCheck || sampleSaving" @click="saveSample('start')">{{ sampleState === 'missing' ? loc.bi('开始验样', 'Start Check') : loc.bi('重新验样', 'Re-check') }}</button>
              <button type="button" :disabled="!sampleCanCheck || sampleSaving" @click="refreshSample">{{ loc.bi('刷新记录', 'Refresh') }}</button>
            </div>
            <p v-if="!sampleCanCheck" class="text-xs text-[#667085]">
              {{ selectedProduct.official_status !== 'v1_published' || !selectedProduct.state_event_id
                ? loc.bi('本款还没有可验样的正式版本。请先完成签发，或选择已有正式版本的机型。', 'No published edition yet. Publish first or pick a live model.')
                : loc.bi('请选定硬件批次，并打开贴纸上的批次号显示。', 'Select a hardware batch and enable batch code on sticker.') }}
            </p>
            <p v-if="sampleState === 'fail'" class="text-xs text-amber-800">{{ loc.bi('已退回，批量下载已锁定。请核对入口和版式，重印单张样贴并重新验样。', 'Failed — batch download locked. Reprint one sample and re-check.') }}</p>
            <label v-if="sampleState === 'waiting'" class="block text-xs">{{ loc.bi('10 分钟内扫本批样贴，填入手机顶部复核码', 'Scan sample within 10 min and enter verification code') }}
              <input v-model.trim="sampleReceipt" maxlength="10" autocomplete="off" class="w-full border rounded-md p-2 mt-1 uppercase"/>
            </label>
            <p class="text-xs text-[#667085] m-0">{{ loc.bi('打开批次号显示，打印本批次样贴。用手机扫码核对机型、批次和正式版。每个批次通过后开放批量下载。', 'Enable batch code, print a sample, and scan on phone to unlock batch download.') }}</p>
            <label class="flex items-center gap-2 text-xs">
              <input type="checkbox" v-model="sampleConfirmed" :disabled="!sampleCanCheck || sampleSaving || !validReceipt" />
              {{ loc.bi('已用手机实扫，入口与当前产品核对一致', 'Scanned on phone; entry matches this product') }}
            </label>
            <div class="flex flex-wrap gap-2 text-xs">
              <button type="button" class="border rounded-md px-3 py-2 disabled:opacity-50" :disabled="!sampleCanCheck || !sampleConfirmed || !validReceipt || sampleSaving" @click="saveSample('pass')">{{ loc.bi('记录通过', 'Pass Check') }}</button>
              <button type="button" class="border rounded-md px-3 py-2 disabled:opacity-50" :disabled="!sampleCanCheck || sampleSaving" @click="saveSample('fail')">{{ loc.bi('记录失败，退回复核', 'Fail & Return') }}</button>
            </div>
          </div>
          <!-- Docked Export Action Bar (Tight 3 Actions Below) -->
          <div class="border-t border-[#ECEEF2] bg-white px-3 min-[600px]:px-5 py-2.5 min-[600px]:py-3.5 grid grid-cols-3 min-[600px]:flex min-[600px]:flex-wrap items-center gap-2">
              <button
                type="button"
                class="h-9 px-2 min-[600px]:px-3.5 rounded-[8px] bg-[#111827] hover:bg-[#1F2937] text-white text-[11.5px] min-[600px]:text-xs font-semibold inline-flex items-center justify-center gap-1 min-[600px]:gap-1.5 transition cursor-pointer whitespace-nowrap"
                :disabled="!!labelIssue" @click="downloadStickerSvg"
              >
                <Download class="w-3.5 h-3.5 shrink-0" />
                <span class="hidden min-[600px]:inline">{{ loc.bi('下载 SVG 样贴', 'Download SVG') }}</span>
                <span class="min-[600px]:hidden">SVG</span>
              </button>

              <button
                type="button"
                :disabled="exportingPng || !!labelIssue"
                class="h-9 px-2 min-[600px]:px-3.5 rounded-[8px] bg-white hover:bg-[#F7F8FA] border border-[#E5E6EB] disabled:opacity-50 text-[#1D2129] text-[11.5px] min-[600px]:text-xs font-medium ak-num inline-flex items-center justify-center gap-1 min-[600px]:gap-1.5 transition cursor-pointer whitespace-nowrap"
                @click="downloadStickerPng300Dpi"
              >
                <ImageDown class="w-3.5 h-3.5 text-[#86909C] shrink-0" />
                <span class="hidden min-[600px]:inline">{{ exportingPng ? loc.bi('生成中...', 'Exporting...') : loc.bi('下载高清 PNG (300DPI)', 'PNG 300DPI') }}</span>
                <span class="min-[600px]:hidden">{{ exportingPng ? '...' : 'PNG' }}</span>
              </button>

              <button
                type="button"
                class="h-9 px-2 min-[600px]:px-3 rounded-[8px] bg-white hover:bg-[#F7F8FA] border border-[#E5E6EB] text-[#1D2129] text-[11.5px] min-[600px]:text-xs font-medium inline-flex items-center justify-center gap-1 min-[600px]:gap-1.5 transition cursor-pointer whitespace-nowrap"
                :disabled="!!labelIssue" @click="printThermalSticker"
              >
                <Printer class="w-3.5 h-3.5 text-[#86909C] shrink-0" />
                <span class="hidden min-[600px]:inline">{{ loc.bi('直接打印（热敏机）', 'Print Label') }}</span>
                <span class="min-[600px]:hidden">{{ loc.bi('打印', 'Print') }}</span>
              </button>

              <button
                v-if="selectedProduct.guides.length"
                type="button"
                :disabled="!!batchBlock"
                aria-describedby="batch-status"
                class="col-span-3 h-8.5 min-[600px]:h-9 px-3 rounded-[8px] bg-[#F7F8FA] hover:bg-[#F2F3F5] border border-[#ECEEF2] disabled:opacity-50 text-[#2563EB] text-[11.5px] min-[600px]:text-xs font-medium ak-num inline-flex items-center justify-center gap-1.5 transition cursor-pointer whitespace-nowrap"
                @click="downloadAllBatchesSvg"
              >
                <FolderDown class="w-3.5 h-3.5" />
                <span>
                  {{
                    batchDownloading
                      ? batchProgressText
                      : loc.bi(`下载批量印刷包 (${selectedProduct.guides.length})`, `Download Print Pack (${selectedProduct.guides.length})`)
                  }}
                </span>
              </button>
              <p v-if="selectedProduct.guides.length" id="batch-status" role="status" class="col-span-3 text-xs leading-5 text-[#667085] m-0 break-words">
                {{ batchBlock || loc.bi('本版所有批次已核对，下载前将再次确认。', 'All batches verified; re-checked before download.') }}
              </p>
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
              <h2 class="text-[13px] font-semibold text-[#1D2129] m-0">{{ loc.bi('企微 / 飞书群机器人告警', 'WeCom / Feishu Webhook Alerts') }}</h2>
            </div>

            <div class="p-3.5 min-[600px]:p-5 space-y-3.5">
              <div>
                <label class="block text-xs font-medium text-[#4E5969] mb-1.5">{{ loc.bi('机器人平台', 'Platform') }}</label>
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
                    {{ loc.bi('企业微信', 'WeCom') }}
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
                    {{ loc.bi('飞书', 'Feishu') }}
                  </button>
                </div>
              </div>

              <div class="space-y-2">
                <div class="flex items-center justify-between gap-2">
                  <label class="text-xs font-medium text-[#4E5969]">{{ loc.bi('Webhook 地址', 'Webhook URL') }}</label>
                  <button
                    type="button"
                    class="text-[11px] font-medium text-[#2563EB] hover:underline inline-flex items-center gap-0.5 cursor-pointer"
                    @click="showWebhookGuide = !showWebhookGuide"
                  >
                    <span>{{ loc.bi(`3 步获取${webhookPlatform === 'feishu' ? '飞书' : '企微'}群机器人地址`, `3-step ${webhookPlatform === 'feishu' ? 'Feishu' : 'WeCom'} setup`) }}</span>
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
                    <div class="font-semibold text-[#1D2129]">{{ loc.bi('企业微信群机器人配置 3 步：', 'WeCom Bot Setup (3 steps):') }}</div>
                    <div>{{ loc.bi('1. 打开售后/仓库群聊右上角「…」→ 点击「添加群机器人」；', '1. Open group menu (…) → Add Group Bot;') }}</div>
                    <div>{{ loc.bi('2. 新建机器人并命名为「AKKK 补件核销告警」；', '2. Create a bot named "AKKK Support Alerts";') }}</div>
                    <div>{{ loc.bi('3. 复制生成的 qyapi.weixin.qq.com/...key=xxx 粘贴至上方输入框，点击「保存并发送测试消息」。', '3. Copy the webhook URL above and click Save & Test.') }}</div>
                  </template>
                  <template v-else>
                    <div class="font-semibold text-[#1D2129]">{{ loc.bi('飞书群机器人配置 3 步：', 'Feishu Bot Setup (3 steps):') }}</div>
                    <div>{{ loc.bi('1. 打开飞书群右上角「设置」→「群机器人」→「添加机器人」；', '1. Open group Settings → Bots → Add Bot;') }}</div>
                    <div>{{ loc.bi('2. 选择「自定义机器人」，命名为「AKKK 售后告警」；', '2. Pick Custom Bot and name it "AKKK Support Alerts";') }}</div>
                    <div>{{ loc.bi('3. 复制 Webhook 地址 open.feishu.cn/open-apis/bot/v2/hook/... 粘贴至上方并测试发送（若启用签名校验请保持关键词白名单包含「AKKK」）。', '3. Paste the webhook URL above and send a test (include keyword "AKKK" if enabled).') }}</div>
                  </template>
                </div>
              </div>

              <div>
                <div class="text-xs font-medium text-[#4E5969] mb-1">{{ loc.bi('触发时机', 'Triggers') }}</div>
                <div class="divide-y divide-[#F2F3F5] border-t border-b border-[#F2F3F5]">
                  <div class="flex items-center justify-between gap-3 py-2.5">
                    <span class="text-xs text-[#1D2129]">{{ loc.bi('买家提交补件申请时推送', 'Notify when a claim is submitted') }}</span>
                    <button
                      type="button"
                      role="switch"
                      :aria-label="loc.bi('买家提交补件申请时推送', 'Notify on claim submitted')"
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
                    <span class="text-xs text-[#1D2129]">{{ loc.bi('出现高频高危操作报错熔断时推送', 'Notify on high-risk hazard alerts') }}</span>
                    <button
                      type="button"
                      role="switch"
                      :aria-label="loc.bi('出现高频高危操作报错熔断时推送', 'Notify on hazard alerts')"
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
                <label class="block text-xs font-medium text-[#4E5969] mb-1.5">{{ loc.bi('值班主管微信号（选填）', 'On-call WeChat ID (optional)') }}</label>
                <input
                  v-model="contactWechat"
                  type="text"
                  :placeholder="loc.bi('留档备用', 'For reference')"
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
                  <span>{{ webhookFeedback.ok ? loc.bi('推送成功', 'Sent') : loc.bi('推送失败（真实回执）', 'Send Failed (Receipt)') }}</span>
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
                      <span>{{ copiedReceipt ? loc.bi('已复制', 'Copied') : loc.bi('复制回执详情', 'Copy Receipt') }}</span>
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
              <span>{{ testingHook ? loc.bi('发送中...', 'Sending...') : loc.bi('保存并发送测试消息', 'Save & Send Test') }}</span>
            </button>
            <button
              type="button"
              :disabled="savingWebhook"
              class="h-9 px-3.5 rounded-[8px] bg-white hover:bg-[#F2F3F5] border border-[#E5E6EB] disabled:opacity-50 text-[#1D2129] text-xs font-medium transition cursor-pointer"
              @click="saveWebhookOnly"
            >
              {{ savingWebhook ? loc.bi('保存中...', 'Saving...') : loc.bi('仅保存配置', 'Save Only') }}
            </button>
          </div>
        </div>

        <!-- Panel B: Channel Compliance Policy -->
        <div class="ak-panel overflow-hidden flex flex-col justify-between">
          <div>
            <div class="px-3.5 min-[600px]:px-5 py-3 border-b border-[#ECEEF2]">
              <h2 class="text-[13px] font-semibold text-[#1D2129] m-0">{{ loc.bi('渠道合规策略（实时联动手机 H5）', 'Channel Compliance Policy') }}</h2>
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
                    <div class="text-xs font-semibold text-[#1D2129]">{{ loc.bi('国内电商模式', 'Direct Store Mode') }}</div>
                    <div class="text-[11px] text-[#86909C] mt-0.5">{{ loc.bi('保留原厂耗材复购链接与国内下单引导，默认中文优先', 'Keep official reorder links and direct store support') }}</div>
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
                    <div class="text-xs font-semibold text-[#1D2129]">{{ loc.bi('跨境平台模式（亚马逊纯净支持）', 'Amazon Pure Support Mode') }}</div>
                    <div class="text-[11px] text-[#86909C] mt-0.5">{{ loc.bi('剥离外链与引流入口，贴纸禁用好评/返现词，强制英文兜底', 'Zero external links, forbidden-word scan, English fallback') }}</div>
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
                <div class="text-xs font-medium text-[#4E5969] mb-1">{{ loc.bi('细项联动开关', 'Policy Options') }}</div>
                <div class="divide-y divide-[#F2F3F5] border-t border-b border-[#F2F3F5]">
                  <div class="flex items-center justify-between gap-3 py-2.5">
                    <span class="text-xs text-[#1D2129]">{{ loc.bi('隐藏私人微信与商城外链引导', 'Hide external links & private contacts') }}</span>
                    <button
                      type="button"
                      role="switch"
                      :aria-label="loc.bi('隐藏私人微信与商城外链引导', 'Hide external links')"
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
                    <span class="text-xs text-[#1D2129]">{{ loc.bi('强制开启多语言切换（中 / 英 / 德）', 'Force multi-language toggle (ZH / EN / DE)') }}</span>
                    <button
                      type="button"
                      role="switch"
                      :aria-label="loc.bi('强制开启多语言切换', 'Force multi-language')"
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
                    <span class="text-xs text-[#1D2129]">{{ loc.bi('提示买家由店铺核实补发及费用', 'Note store verifies replacement terms') }}</span>
                    <button
                      type="button"
                      role="switch"
                      :aria-label="loc.bi('提示买家由店铺核实补发及费用', 'Note store verifies terms')"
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
              {{ savingCompliance ? loc.bi('保存中...', 'Saving...') : loc.bi('保存合规策略并即时生效', 'Save Compliance Policy') }}
            </button>

            <span v-if="complianceMode !== 'AMAZON_PURE_SUPPORT'" class="text-[11px] text-[#86909C]">
              {{ loc.bi('切至「跨境平台模式」将自动开启亚马逊合规全量体检', 'Switching to Amazon mode runs full compliance checks') }}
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
          <div class="text-[11px] min-[600px]:text-xs text-[#86909C] truncate">{{ loc.bi('登记机型', 'Models') }}</div>
          <div class="mt-1 ak-num text-[15px] sm:text-xl font-bold text-[#1D2129]">
            {{ backupModelsCount }}{{ loc.bi(' 款', '') }}
          </div>
        </div>
        <div class="px-3 sm:px-5 py-3 sm:py-4">
          <div class="text-[11px] min-[600px]:text-xs text-[#86909C] truncate">{{ loc.bi('上次打包', 'Last Export') }}</div>
          <div class="mt-1 ak-num text-[12px] sm:text-sm font-semibold text-[#1D2129] truncate">
            {{ lastBackup ? formatDateTime(lastBackup.generated_at) : loc.bi('尚未打包', 'Never') }}
          </div>
        </div>
        <div class="px-3 sm:px-5 py-3 sm:py-4">
          <div class="text-[11px] min-[600px]:text-xs text-[#86909C] truncate">{{ loc.bi('文件大小', 'Size') }}</div>
          <div class="mt-1 ak-num text-[12px] sm:text-sm font-semibold text-[#1D2129] truncate">
            {{ lastBackup ? formatBytes(lastBackup.size_bytes) : '—' }}
          </div>
        </div>
      </div>

      <div class="divide-y divide-[#EAECF0] text-xs">
        <p class="px-4 pt-3 pb-3 m-0 text-[#475467]">{{ loc.bi('当前显示打开页面时的状态。每次导出都会重新核实入口、发布版本和授权。', 'Snapshot as of page load. Every export re-verifies entries, editions, and permissions.') }}</p>
        <article v-for="{ product, entry } in backupRows" :key="product.id" class="px-4 py-3 break-words [overflow-wrap:anywhere]">
          <div class="flex items-center justify-between flex-wrap gap-2">
            <strong>{{ product.model_code }} · {{ (loc.isEn ? product.name_i18n.en : product.name_i18n.zh) || product.name_i18n.zh || product.name_i18n.en }}</strong>
            <span>{{ currentEdition(product) }}</span>
          </div>
          <div class="mt-2 leading-relaxed text-[#475467]">
            <span v-if="!entry">{{ lastBackup ? loc.bi('上次没有本款打包明细，请重新导出。', 'Missing from last export — re-export.') : loc.bi('尚未导出。', 'Not exported yet.') }}</span>
            <span v-else-if="entry.availability === 'unavailable'">{{ loc.bi('上次导出时没有可读的正式内容，仅保留机型编号。', 'No published content in last export.') }}</span>
            <template v-else-if="entry.availability === 'published'">
              {{ loc.bi(`上次导出 · 第 ${entry.release_no} 版 · ${entry.slices.length} 个范围`, `Last export · v${entry.release_no} · ${entry.slices.length} scope(s)`) }}
              <span v-if="entry.event_id !== product.state_event_id" class="text-[#B45309]">{{ loc.bi(' · 当前发布记录已变，请停用旧文件。', ' · Edition changed — retire old file.') }}</span>
              <div v-for="(s, i) in entry.slices" :key="i">
                {{ s.channel === 'AMAZON_PURE_SUPPORT' ? loc.bi('亚马逊站内', 'Amazon') : loc.bi('直销', 'Direct') }} · {{ s.lang }}
                · {{ [s.variant,s.pack,s.spec].filter(v => v && v !== 'default').join(' / ') || loc.bi('整机通用', 'All units') }}
                · {{ s.count }} {{ loc.bi('项', 'item(s)') }}{{ s.requires_online_media ? loc.bi(' · 图片须联网', ' · Media online') : '' }}{{ s.requires_online_lookup ? loc.bi(' · 适配须联网', ' · Lookup online') : '' }}
              </div>
            </template>
            <template v-else>
              {{ loc.bi('上次导出 · 已授权旧版', 'Last export · Legacy edition') }}
              <span v-if="product.official_status !== 'legacy_published'" class="text-[#B45309]">{{ loc.bi(' · 当前发布状态已变，请停用旧文件。', ' · Status changed — retire old file.') }}</span>
              <div v-for="b in entry.batches" :key="b.code">{{ b.code }} · v{{ b.version }} · {{ b.steps }} {{ loc.bi('个步骤', 'steps') }} · {{ b.faults }} {{ loc.bi('个故障', 'faults') }}</div>
            </template>
          </div>
        </article>
      </div>

      <!-- 3-Step Offline Usage Instructions Strip -->
      <div class="border-t border-[#ECEEF2] bg-[#F7F8FA]/60 px-3.5 min-[600px]:px-5 py-3.5">
        <div class="text-[11px] font-semibold text-[#86909C] mb-2">{{ loc.bi('断网应急使用 3 步指引', '3-Step Offline Guide') }}</div>
        <div class="grid grid-cols-1 md:grid-cols-3 gap-2 text-xs">
          <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-3 py-2">
            <span class="ak-num font-bold text-[#1D2129]">01.</span>
            <span class="font-medium text-[#1D2129] ml-1">{{ loc.bi('下载并解压离线包', 'Download & extract ZIP') }}</span>
            <p class="text-[11px] text-[#86909C] mt-0.5 m-0">
              {{ loc.bi('先核对导出时间。停发、换版或撤权后请立即停用旧副本。', 'Check export date. Retire old copies after updates or pauses.') }}
            </p>
          </div>
          <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-3 py-2">
            <span class="ak-num font-bold text-[#1D2129]">02.</span>
            <span class="font-medium text-[#1D2129] ml-1">{{ loc.bi('双击 ', 'Open ') }}<code class="ak-num">index.html</code></span>
            <p class="text-[11px] text-[#86909C] mt-0.5 m-0">
              {{ loc.bi('按机型和适用范围查阅。实际操作前仍要扫码核对版本与安全要求。', 'Browse by model and scope. Scan QR before acting.') }}
            </p>
          </div>
          <div class="rounded-[8px] border border-[#ECEEF2] bg-white px-3 py-2">
            <span class="ak-num font-bold text-[#1D2129]">03.</span>
            <span class="font-medium text-[#1D2129] ml-1">{{ loc.bi('核对样贴版式', 'Verify sticker proof') }}</span>
            <p class="text-[11px] text-[#86909C] mt-0.5 m-0">
              {{ loc.bi('样贴仅供核对，批量印刷请回贴纸页逐批实扫并完成复核。', 'Complete live scan checks on the Stickers tab before bulk print.') }}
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
            {{ loc.bi('不含私有原件、工作稿、买家举证或核销数据。已下载的文件无法远程收回。', 'Excludes private sources, drafts, buyer photos, and claims.') }}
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
          <span>{{ downloadingZip ? backupProgressText : loc.bi('生成并下载最新离线手册 (.zip)', 'Generate Offline Manual (.zip)') }}</span>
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
import { useLocaleStore } from '../stores/useLocaleStore'
import type {
  BackupMetadata,
  ChannelComplianceProfile,
  WebhookTestResult,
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
const loc = useLocaleStore()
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
type SampleState = 'missing' | 'waiting' | 'fail' | 'pass' | 'expired' | 'unavailable' | 'loading'
const sampleLabels = computed<Record<SampleState, string>>(() => ({
  missing: loc.bi('尚未验样', 'Not Checked'),
  waiting: loc.bi('等待实扫', 'Awaiting Scan'),
  fail: loc.bi('退回待重验', 'Needs Re-check'),
  pass: loc.bi('本版已确认', 'Verified'),
  expired: loc.bi('已超时，请重验', 'Expired'),
  unavailable: loc.bi('待核实', 'Pending'),
  loading: loc.bi('读取中', 'Loading'),
}))
const sampleState = ref<SampleState>('unavailable')
const sampleReview = ref<Awaited<ReturnType<typeof apiSampleStatus>>>()
const sampleLocked = computed(() => ['flagged', 'ready'].includes(sampleReview.value?.review || ''))
const sampleReceipt = ref('')
const validReceipt = computed(() => sampleState.value === 'waiting' && /^[a-f0-9]{10}$/i.test(sampleReceipt.value))
let sampleRevision = 0
let sampleTimer: ReturnType<typeof setTimeout> | undefined
function resetSample() {
  clearTimeout(sampleTimer)
  ++sampleRevision
  sampleConfirmed.value = false
  sampleReceipt.value = ''
  sampleState.value = 'unavailable'
  sampleReview.value = undefined
}
async function refreshSample() {
  resetSample()
  const rev = sampleRevision
  const design = currentStickerDesign()
  const product = selectedProduct.value
  if (!sampleCanCheck.value || !design || !product) return
  sampleState.value = 'loading'
  try {
    const batches=product.guides.map(guide=>guide.batch_code)
    const info = await apiSampleStatus(product.id, {
      ...design, batch_code: selectedBatchCode.value,
      batch_codes: batches.length&&batches.length<=100?batches:undefined,
    })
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
const backupProgressText = ref('正在打包离线手册...')
const lastBackup = ref<BackupMetadata | null>(null)
const backupModelsCount = ref(0)
const backupRows = computed(() => {
  const history = new Map(lastBackup.value?.inventory?.map(entry => [entry.product_id, entry]))
  return (workspace.value?.products || []).map(product => ({ product, entry: history.get(product.id) }))
})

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

const labelIssue = computed(() => {
  const text = (enableTagline.value && taglineInput.value.trim() || savedTagline.value || '').normalize('NFKC')
  const compact = text.replace(/[^\p{L}\p{N}]/gu, '')
  if (/免费|免邮|免付|免运费|免退|无需退|零(?:元|费用)|无需付费|不收费|无偿|包邮|free(?:small|spare|part|replacement|shipping|dispatch|ofcharge|delivery|support|repair|$)|(?:replacement|dispatch|item|part)s?free|atnocost|kostenlos|gratis|kostenfrei|noreturn|ohnerück/i.test(compact))
    return '贴纸不能承诺免费、包邮或免退，请改为引导买家查看指南或联系店铺核实。'
  if (activeTaglineLang.value === 'en' && (AMAZON_FORBIDDEN_REGEX.test(text) || DOMESTIC_CONTACT_REGEX.test(text)
    || /https?:|www\.|@|[\w-]+\.(?:com|net|org|de|io|cn|shop|site|me|app)\b|whatsapp|二维码|私信|加群|(?:\d[- ]*){7,}/i.test(text)))
    return '此渠道只提供站内支持，请移除贴纸中的诱导词、站外链接和联系方式。'
  return ''
})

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
    return loc.bi(`${backupProgressText.value} 请勿关闭当前页面。`, `${backupProgressText.value} Keep this page open.`)
  }
  return loc.bi('新版手册保留正式文字。受控图片、适配、补件和费用请联网核实。', 'Offline manual keeps approved text. Verify media, fit, claims, and terms online.')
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
      : (titleMap.zh || titleMap.en || '扫码查看官方产品使用指南')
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
  if (!selectedChannel.value || !selectedProduct.value || labelIssue.value) return
  const channel = selectedChannel.value
  const text = taglineInput.value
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
    if (channel !== selectedChannel.value || text !== taglineInput.value) {
      message.info('已保存提交时的短句，当前选择或输入已变化，请刷新后核实。')
      return
    }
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
  !labelIssue.value && selectedProduct.value?.official_status === 'v1_published' && selectedProduct.value.state_event_id
  && selectedChannel.value && selectedBatchCode.value && showBatchOnSticker.value,
))

const batchBlock = computed(()=>{
  if(labelIssue.value)return labelIssue.value
  if(batchDownloading.value)return loc.bi('正在核对本版全部批次。', 'Checking all batches for this edition.')
  if(sampleSaving.value)return loc.bi('正在保存样贴核验记录。', 'Saving sample check.')
  if(!showBatchOnSticker.value)return loc.bi('批量印刷需先显示批次号。', 'Enable batch code to download print pack.')
  if(!sampleCanCheck.value)return loc.bi('请先正式签发本款并选择出厂批次。', 'Publish this model and select a batch first.')
  if((selectedProduct.value?.guides.length||0)>100)return loc.bi('超过单次 100 批的印刷上限，请分批核对。', 'Exceeds 100-batch limit. Verify in groups.')
  if(sampleLocked.value)return sampleReview.value?.review==='ready'
    ? loc.bi('已重验，等待平台复核。', 'Re-checked, awaiting platform review.')
    : loc.bi('样贴已退回，请重新验样并完成平台复核。', 'Sample returned. Re-check and await platform review.')
  switch(sampleState.value){
    case 'loading':return loc.bi('正在读取样贴记录。', 'Loading sample status.')
    case 'unavailable':return loc.bi('无法核实当前版，请刷新记录后重试。', 'Unable to verify edition. Refresh and retry.')
    case 'waiting':return loc.bi('请扫本批样贴并填写手机上显示的复核码。', 'Scan sample and enter the code shown on phone.')
    case 'expired':return loc.bi('本次复核码已超时，请重新验样。', 'Verification code expired. Restart check.')
    case 'fail':return loc.bi('验样未通过，请更正入口或版式后重验。', 'Check failed. Fix layout and re-verify.')
    case 'pass':{
      const state=sampleReview.value
      if(!state?.same_design||!state.printable){
        const missing=state?.pending_batches?.join(loc.isEn ? ', ' : '、')
        return missing
          ? loc.bi('还有批次需要验样或平台复核　'+missing, 'Pending batches: '+missing)
          : loc.bi('请重新核对本版样贴。', 'Please re-verify the sample sticker.')
      }
      return ''
    }
    default:return loc.bi('请先按当前入口、版式及语言试扫单张样贴。', 'Scan one sample sticker for the current layout first.')
  }
})
watch([selectedProductId, selectedBatchCode, stickerSize, taglineInput, enableTagline, showBatchOnSticker,
  activeTaglineLang, () => selectedChannel.value?.short_code, () => selectedProduct.value?.state_event_id,
  () => selectedProduct.value?.official_status, () => selectedProduct.value?.guides.map(g=>g.batch_code).join('|')],
  () => {
    // 输入一变化就使旧版式失效，停止连续编辑后再做整批预检。
    resetSample()
    if (sampleCanCheck.value) {
      sampleState.value = 'loading'
      sampleTimer = setTimeout(refreshSample, 260)
    }
  }, { flush: 'sync' },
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
  if (!design || !product || batchBlock.value) {
    message.warning(batchBlock.value||'先正式发布并试扫当前版本的样贴')
    return
  }
  batchDownloading.value = true
  batchProgressText.value = '正在核对样贴…'
  try {
    const blob = await apiDownloadStickerBatch(product.id, { ...design, batch_codes: product.guides.map(guide => guide.batch_code) })
    if(product.id!==selectedProductId.value||JSON.stringify(design)!==JSON.stringify(currentStickerDesign())||!showBatchOnSticker.value){
      message.warning('当前入口或版式已切换，未保存旧印刷包。请重新验样。')
      return
    }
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

function currentEdition(p: WorkspaceProduct) {
  if (p.official_status === 'v1_published') return loc.bi('当前 · 第 ' + p.release_no + ' 版', 'Live · v' + p.release_no)
  if (p.official_status === 'legacy_published') return loc.bi('当前 · 已授权旧版', 'Live · Legacy')
  if (p.official_status === 'v1_suspended') return loc.bi('当前 · 已停发', 'Paused')
  if (p.official_status === 'v1_corrupted') return loc.bi('当前 · 需核实授权', 'Needs Review')
  return loc.bi('当前 · 未发布', 'Draft')
}

async function handleDownloadBackup() {
  downloadingZip.value = true
  backupProgressText.value = '正在核实正式版本和授权...'
  const stageTimer = setTimeout(() => {
    if (downloadingZip.value) {
      backupProgressText.value = '正在生成离线手册 (.zip)...'
    }
  }, 500)
  try {
    await apiDownloadOfflineBackup()
    const status = await apiGetBackupStatus()
    lastBackup.value = status.last_backup
    backupModelsCount.value = status.models_count
    message.success('离线手册已生成并开始下载')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '打包失败')
  } finally {
    clearTimeout(stageTimer)
    downloadingZip.value = false
    backupProgressText.value = '正在打包离线手册...'
  }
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
  if(labelIssue.value) debouncedTagline.value = ''
  if (taglineDebounceTimer) clearTimeout(taglineDebounceTimer)
  taglineDebounceTimer = setTimeout(() => {
    debouncedTagline.value = labelIssue.value ? '' : val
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
  clearTimeout(sampleTimer)
  ++sampleRevision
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
