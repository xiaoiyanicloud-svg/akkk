<template>
  <div class="shrink-0 bg-white border-b border-[#E5E7EB] w-full">
    <!-- Desktop & Tablet Single-Row 52px Toolbar (>= 768px, unchanged) -->
    <header
      class="hidden md:flex h-[52px] px-3 flex-nowrap items-center justify-between gap-2"
    >
    <!-- Left: SKU Select + New SKU + Batch Manager Capsule + AI Import -->
    <div class="flex flex-nowrap items-center gap-1.5 min-w-0">
      <button type="button" aria-label="返回资料" title="返回资料" :disabled="saving"
        class="flex h-9 w-8 items-center justify-center rounded-lg hover:bg-[#F5F6F8] shrink-0 cursor-pointer"
        @click="$emit('materials')">
        <ArrowLeft class="w-4 h-4" />
      </button>
      <div
        class="relative inline-flex items-center h-8.5 rounded-lg border border-[#E5E7EB] bg-[#F5F6F8] hover:bg-white focus-within:border-[#2563EB] transition w-[130px] min-[860px]:w-[160px] xl:w-[235px] shrink-0"
      >
        <span class="flex-1 min-w-0 truncate pl-2.5 pr-7 text-[13px] font-semibold text-[#111827] pointer-events-none select-none">
          {{ activeProductLabel }}
        </span>
        <ChevronDown class="w-3.5 h-3.5 text-[#6B7280] pointer-events-none absolute right-2 top-1/2 -translate-y-1/2" />
        <select
          :value="selectedProductId"
          aria-label="选择机型"
          class="ak-select appearance-none absolute inset-0 w-full h-full opacity-0 cursor-pointer"
          @change="onSelectProduct($event)"
        >
          <option v-for="p in products" :key="p.id" :value="p.id">
            {{ formatProductOption(p) }}
          </option>
        </select>
      </div>

      <button
        type="button"
        title="新建机型"
        @click="$emit('open-new-sku')"
        class="h-8.5 px-2.5 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F5F6F8] text-xs font-medium text-[#111827] inline-flex items-center gap-1 transition cursor-pointer whitespace-nowrap shrink-0"
      >
        <Plus class="w-3.5 h-3.5 text-[#6B7280]" />
        <span class="hidden min-[860px]:inline">新建机型</span>
      </button>

      <!-- Compact Hardware Batch / Variant Capsule -->
      <button
        v-if="activeProduct"
        type="button"
        @click="showBatchManager = true"
        class="h-8.5 px-2.5 rounded-lg border border-[#E5E7EB] bg-[#F5F6F8] hover:bg-white text-xs font-medium text-[#111827] inline-flex items-center gap-1.5 transition cursor-pointer whitespace-nowrap shrink-0"
        :title="activeGuide ? `管理硬件批次与款式 · 当前：${activeGuide.batch_code}` : '管理硬件批次与款式'"
      >
        <Layers class="w-3.5 h-3.5 text-[#6B7280] shrink-0" />
        <span class="inline ak-num font-semibold max-w-[96px] truncate">{{ activeGuide?.batch_code || '默认批次' }}</span>
        <span class="hidden min-[860px]:inline text-[#6B7280] tabular-nums">({{ activeProduct.guides.length }})</span>
      </button>

      <div v-if="activeProduct && hasEditableContent" ref="desktopMoreMenuRef" class="relative shrink-0">
        <button
          type="button"
          aria-label="机型工具"
          :aria-expanded="showMoreMenu"
          @click="showMoreMenu = !showMoreMenu"
          class="h-8.5 w-8.5 rounded-lg border border-[#EAECF0] text-[#4E5969] hover:bg-[#F5F6F8] inline-flex items-center justify-center cursor-pointer"
        >
          <MoreHorizontal class="w-4 h-4" />
        </button>
        <div v-if="showMoreMenu" class="absolute left-0 top-full mt-1.5 w-44 rounded-lg bg-white border border-[#EAECF0] shadow-sm py-1 z-40">
          <button
            type="button"
            class="w-full px-3 py-2 text-left text-xs font-medium text-[#111827] hover:bg-[#F5F6F8] flex items-center gap-2 cursor-pointer"
            @click="openAiImportFromMore"
          >
            <Sparkles class="w-3.5 h-3.5 text-[#2563EB]" />
            <span>AI 智能导入说明书</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Right: Auth Status Badge + Mobile Preview Drawer + Save Draft + Publish -->
    <div v-if="activeGuide" class="flex flex-nowrap items-center gap-1.5 shrink-0">
      <span
        class="hidden xl:inline-flex items-center gap-1.5 px-2 py-1 rounded-md text-[11px] font-semibold border whitespace-nowrap"
        :class="
          activeGuide.content_confirmed_at && !activeGuide.has_unpublished_draft
            ? 'bg-[#ECFDF5] text-[#047857] border-[#A7F3D0]'
            : 'bg-[#EFF6FF] text-[#2563EB] border-[#BFDBFE]'
        "
        :title="
          activeGuide.content_confirmed_at
            ? `签发：${activeGuide.content_confirmed_by || '官方'} · ${formatFullTime(activeGuide.content_confirmed_at)}`
            : '尚未授权签发，公开扫码不可见'
        "
      >
        <span
          class="w-1.5 h-1.5 rounded-full shrink-0"
          :class="
            activeGuide.content_confirmed_at && !activeGuide.has_unpublished_draft
              ? 'bg-[#10B981]'
              : 'bg-[#2563EB]'
          "
        />
        <span>{{ statusText }} · v{{ activeGuide.version_no }}</span>
      </span>

      <!-- Drawer trigger on viewports < 1200px -->
      <button
        type="button"
        title="手机预览"
        @click="$emit('open-preview-drawer')"
        class="min-[1200px]:hidden h-8.5 px-2.5 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F5F6F8] text-xs font-medium text-[#111827] inline-flex items-center gap-1.5 transition cursor-pointer whitespace-nowrap"
      >
        <Smartphone class="w-3.5 h-3.5 text-[#2563EB]" />
        <span class="hidden min-[860px]:inline">手机预览</span>
      </button>

      <button
        type="button"
        title="保存草稿 (Ctrl+S)"
        :disabled="saving"
        @click="$emit('save-draft')"
        class="relative h-8.5 px-2.5 min-[720px]:px-3 rounded-lg border bg-white hover:bg-[#F5F6F8] disabled:opacity-50 text-xs font-semibold text-[#111827] inline-flex items-center gap-1.5 transition cursor-pointer whitespace-nowrap"
        :class="isDirty ? 'border-[#2563EB]/60' : 'border-[#E5E7EB]'"
      >
        <span
          v-if="isDirty && !saving"
          class="w-2 h-2 rounded-full bg-[#2563EB] shrink-0"
          title="有未保存更改"
        />
        <Save v-else class="w-3.5 h-3.5 text-[#6B7280]" />
        <span class="hidden min-[720px]:inline">{{ saving ? '保存中…' : isDirty ? '保存草稿' : '已保存' }}</span>
        <span class="min-[720px]:hidden">{{ saving ? '保存中' : isDirty ? '保存' : '已保存' }}</span>
      </button>

      <button
        type="button"
        title="发布上线"
        @click="$emit('open-authorize')"
        class="h-8.5 px-3 min-[720px]:px-3.5 rounded-lg bg-[#111827] hover:bg-[#1F2937] text-white text-xs font-semibold inline-flex items-center gap-1.5 transition cursor-pointer whitespace-nowrap"
      >
        <Rocket class="w-3.5 h-3.5" />
        <span class="hidden min-[720px]:inline">发布上线</span>
        <span class="min-[720px]:hidden">发布</span>
      </button>
    </div>
    </header>

    <!-- Mobile & Narrow Viewport Compact 2-Row Toolbar (< 768px, zero scroll / zero clipping) -->
    <div class="md:hidden w-full max-w-full min-w-0">
      <!-- Row 1 (52px): Product Capsule + Save + Publish -->
      <div class="h-[52px] px-3 flex items-center justify-between gap-2 w-full max-w-full min-w-0">
        <button type="button" aria-label="返回资料" :disabled="saving" @click="$emit('materials')"
          class="flex h-10 w-7 items-center justify-center shrink-0 cursor-pointer">
          <ArrowLeft class="w-4 h-4" />
        </button>
        <div class="relative flex-1 min-w-0 flex items-center h-10 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus-within:bg-white focus-within:border-[#111827] transition">
          <div class="flex-1 min-w-0 pl-3 pr-8 pointer-events-none select-none">
            <div class="truncate text-[13px] leading-tight font-medium text-[#111827]">{{ activeProductLabel }}</div>
            <div v-if="activeGuide" class="truncate text-[10px] leading-tight text-[#6B7280]">批次 {{ activeGuide.batch_code }}</div>
          </div>
          <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
          <select
            :value="selectedProductId"
            aria-label="选择机型"
            class="ak-select appearance-none absolute inset-0 w-full h-full opacity-0 cursor-pointer"
            @change="onSelectProduct($event)"
          >
            <option v-for="p in products" :key="p.id" :value="p.id">
              {{ formatProductOption(p) }}
            </option>
          </select>
        </div>

        <div v-if="activeGuide" class="flex items-center gap-1.5 shrink-0">
          <button
            type="button"
            title="保存草稿"
            :disabled="saving"
            @click="$emit('save-draft')"
            class="h-9 px-2.5 rounded-[8px] border bg-white active:bg-[#F7F8FA] disabled:opacity-50 text-xs font-semibold text-[#1D2129] inline-flex items-center gap-1.5 transition cursor-pointer whitespace-nowrap"
            :class="isDirty ? 'border-[#2563EB]/60' : 'border-[#E5E6EB]'"
          >
            <span
              v-if="isDirty && !saving"
              class="w-2 h-2 rounded-full bg-[#2563EB] shrink-0"
            />
            <Save v-else class="w-3.5 h-3.5 text-[#86909C]" />
            <span>{{ saving ? '保存中' : isDirty ? '保存' : '已保存' }}</span>
          </button>

          <button
            type="button"
            title="发布上线"
            @click="$emit('open-authorize')"
            class="h-9 px-3 rounded-[8px] bg-[#111827] active:bg-[#1F2937] text-white text-xs font-semibold inline-flex items-center gap-1 transition cursor-pointer whitespace-nowrap"
          >
            <Rocket class="w-3.5 h-3.5" />
            <span>发布</span>
          </button>
        </div>

        <button
          v-else
          type="button"
          @click="$emit('open-new-sku')"
          class="h-9 px-3 rounded-[8px] bg-[#111827] text-white text-xs font-semibold inline-flex items-center gap-1 cursor-pointer shrink-0"
        >
          <Plus class="w-3.5 h-3.5" />
          <span>新建机型</span>
        </button>
      </div>

      <!-- Row 2 (40px): Unified 2-Layer Mobile Bar -> Outline + Lang Toggle + Preview + More Menu (···) -->
      <div
        v-if="activeProduct"
        class="h-[40px] px-3 bg-[#F7F8FA] border-t border-[#ECEEF2] flex items-center justify-between gap-2 w-full max-w-full min-w-0 relative"
      >
        <button
          type="button"
          aria-label="打开编排目录"
          @click="$emit('open-outline-drawer')"
          class="min-w-0 h-8 px-2 -ml-1 rounded-[8px] hover:bg-white active:bg-[#F4F5F7] inline-flex items-center gap-1.5 text-[12px] font-medium text-[#1D2129] cursor-pointer"
        >
          <Menu class="w-3.5 h-3.5 text-[#4E5969] shrink-0" />
          <span class="truncate">{{ outlineSummaryLabel || '目录 · 步骤' }}</span>
        </button>

        <div class="flex items-center gap-1.5 shrink-0">
          <!-- Compact Language Toggle -->
          <div class="inline-flex items-center bg-white p-0.5 rounded-[8px] border border-[#E5E6EB]">
            <button
              type="button"
              @click="$emit('update:editLang', 'zh')"
              class="h-6 px-2 rounded-[6px] text-[11px] font-semibold transition cursor-pointer"
              :class="editLang === 'zh' ? 'bg-[#111827] text-white' : 'text-[#86909C]'"
            >
              中
            </button>
            <button
              type="button"
              @click="$emit('update:editLang', 'en')"
              class="h-6 px-2 rounded-[6px] text-[11px] font-semibold transition cursor-pointer"
              :class="editLang === 'en' ? 'bg-[#111827] text-white' : 'text-[#86909C]'"
            >
              EN
            </button>
          </div>

          <button
            v-if="activeGuide"
            type="button"
            @click="$emit('open-preview-drawer')"
            class="h-7.5 px-2.5 rounded-[8px] border border-[#E5E6EB] bg-white text-[11px] font-medium text-[#1D2129] inline-flex items-center gap-1 cursor-pointer whitespace-nowrap"
          >
            <Smartphone class="w-3 h-3 text-[#2563EB]" />
            <span>预览</span>
          </button>

          <!-- Mobile Overflow Menu (···): Batch Manager, AI Import, Delete -->
          <div ref="moreMenuRef" class="relative">
            <button
              type="button"
              aria-label="更多操作"
              :aria-expanded="showMoreMenu"
              @click="showMoreMenu = !showMoreMenu"
              class="w-8 h-7.5 rounded-[8px] border border-[#E5E6EB] bg-white text-[#4E5969] inline-flex items-center justify-center cursor-pointer"
            >
              <MoreHorizontal class="w-4 h-4" />
            </button>

            <div
              v-if="showMoreMenu"
              class="absolute right-0 mt-1.5 w-44 rounded-[10px] bg-white border border-[#ECEEF2] shadow-sm py-1 z-40"
            >
              <button
                type="button"
                class="w-full px-3 py-2 text-left text-xs font-medium text-[#111827] hover:bg-[#F9FAFB] flex items-center gap-2 cursor-pointer"
                @click="openBatchFromMore"
              >
                <Layers class="w-3.5 h-3.5 text-[#6B7280]" />
                <span>硬件批次与款式 ({{ activeProduct.guides.length }})</span>
              </button>

              <button
                v-if="hasEditableContent"
                type="button"
                class="w-full px-3 py-2 text-left text-xs font-medium text-[#2563EB] hover:bg-[#EFF6FF]/60 flex items-center gap-2 cursor-pointer"
                @click="openAiImportFromMore"
              >
                <Sparkles class="w-3.5 h-3.5" />
                <span>AI 智能导入说明书</span>
              </button>

              <div v-if="canDeleteCurrent" class="my-1 border-t border-[#F3F4F6]" />
              <button
                v-if="canDeleteCurrent"
                type="button"
                class="w-full px-3 py-2 text-left text-xs font-medium text-[#B91C1C] hover:bg-[#FEF2F2] flex items-center gap-2 cursor-pointer"
                @click="deleteCurrentFromMore"
              >
                <Trash2 class="w-3.5 h-3.5" />
                <span>删除当前选中项</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Hardware Batch & Variant Manager Modal -->
    <div
      v-if="showBatchManager && activeProduct"
      class="fixed inset-0 z-50 bg-black/50 flex items-end justify-center p-0 min-[600px]:items-center min-[600px]:p-4"
      @click.self="showBatchManager = false"
    >
      <div class="w-full max-w-none min-[600px]:max-w-lg bg-white rounded-t-[16px] min-[600px]:rounded-xl border-t min-[600px]:border border-[#EAECF0] overflow-hidden flex flex-col max-h-[90dvh] min-[600px]:max-h-[85vh] pb-[env(safe-area-inset-bottom)] min-[600px]:pb-0">
        <div class="px-4 py-3 border-b border-[#EAECF0] flex items-center justify-between gap-2">
          <div>
            <h3 class="text-sm font-bold text-[#111827] m-0">
              硬件批次与款式管理（{{ activeProduct.model_code }}）
            </h3>
            <p class="text-[11px] text-[#6B7280] m-0 mt-0.5">
              切换不同硬件改款批次，或编辑当前批次的副标题与识别缩略图
            </p>
          </div>
          <button
            type="button"
            @click="showBatchManager = false"
            class="w-7 h-7 rounded-lg text-[#6B7280] hover:text-[#111827] hover:bg-[#F5F6F8] flex items-center justify-center cursor-pointer"
          >
            <X class="w-4 h-4" />
          </button>
        </div>

        <div class="p-4 overflow-y-auto ak-scroll space-y-4">
          <!-- Batch List -->
          <div class="space-y-1.5">
            <div class="flex items-center justify-between">
              <span class="text-xs font-semibold text-[#374151]">全部批次（{{ activeProduct.guides.length }}）</span>
              <button
                type="button"
                @click="onCreateBatchFromModal"
                class="text-xs font-semibold text-[#2563EB] hover:underline inline-flex items-center gap-1 cursor-pointer"
              >
                <Plus class="w-3.5 h-3.5" />
                <span>新增硬件批次</span>
              </button>
            </div>

            <div class="space-y-1.5">
              <div
                v-for="g in activeProduct.guides"
                :key="g.id"
                class="w-full px-3 py-2 rounded-lg border flex items-center justify-between gap-2 transition"
                :class="
                  activeGuide?.id === g.id
                    ? 'border-[#111827] bg-[#F5F6F8]'
                    : 'border-[#EAECF0] bg-white hover:bg-[#F5F6F8]/60'
                "
              >
                <button
                  type="button"
                  class="flex items-center gap-2 min-w-0 flex-1 text-left cursor-pointer"
                  @click="$emit('request-select-guide', g)"
                >
                  <span
                    class="w-2 h-2 rounded-full shrink-0"
                    :class="g.content_confirmed_at ? 'bg-[#10B981]' : 'bg-[#F59E0B]'"
                  />
                  <span class="ak-num text-xs font-bold text-[#111827] shrink-0">{{ g.batch_code }}</span>
                  <span class="text-xs text-[#6B7280] truncate">
                    {{ g.batch_label_i18n?.zh || g.batch_label_i18n?.en || '未填写副标题' }}
                  </span>
                </button>

                <div class="flex items-center gap-1.5 shrink-0">
                  <button
                    type="button"
                    class="px-2 py-0.5 rounded text-[10px] font-medium border transition cursor-pointer"
                    :class="
                      g.is_active !== false
                        ? 'bg-[#ECFDF5] border-[#A7F3D0] text-[#059669]'
                        : 'bg-[#F3F4F6] border-[#D1D5DB] text-[#6B7280]'
                    "
                    @click.stop="$emit('toggle-batch-status', { guide: g, isActive: g.is_active === false })"
                  >
                    {{ g.is_active !== false ? '启用中' : '已停用' }}
                  </button>
                  <span
                    v-if="activeGuide?.id === g.id"
                    class="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-[#111827] text-white"
                  >
                    当前
                  </span>
                  <button
                    type="button"
                    :disabled="activeProduct.guides.length <= 1"
                    title="删除此批次（至少保留 1 个）"
                    class="w-6 h-6 rounded text-[#9CA3AF] hover:text-[#B91C1C] hover:bg-[#FEF2F2] disabled:opacity-30 flex items-center justify-center cursor-pointer"
                    @click.stop="$emit('request-delete-batch', g)"
                  >
                    <Trash2 class="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>
          </div>

          <!-- Active Batch Detail Editor -->
          <div v-if="activeGuide && batchMeta" class="p-3.5 rounded-lg bg-[#F5F6F8] border border-[#EAECF0] space-y-3">
            <div class="text-xs font-semibold text-[#111827]">
              当前选中款式设置（{{ batchMeta.batch_code || activeGuide.batch_code }}）
            </div>

            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <div>
                <label class="block text-[11px] font-medium text-[#6B7280] mb-1">批次 / 款式编码</label>
                <input
                  v-model="batchMeta.batch_code"
                  type="text"
                  class="w-full h-9 px-2.5 rounded-lg border border-[#EAECF0] bg-white ak-num text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                />
              </div>
              <div>
                <label class="block text-[11px] font-medium text-[#6B7280] mb-1">款式缩略图</label>
                <EditorUploadStatus v-if="media.slot === 'batch'" :media="media" />
                <div class="flex items-center gap-2">
                  <div class="w-9 h-9 rounded-lg border border-[#EAECF0] bg-white overflow-hidden shrink-0 flex items-center justify-center">
                    <img
                      v-if="batchMeta.batch_thumb_url"
                      v-owner-media="batchMeta.batch_thumb_url"
                      alt=""
                      class="w-full h-full object-cover"
                    />
                    <span v-else class="text-[10px] text-[#9CA3AF]">无图</span>
                  </div>
                  <label
                    class="h-9 px-2.5 rounded-lg border border-[#EAECF0] bg-white hover:border-[#2563EB] text-xs font-medium text-[#111827] inline-flex items-center gap-1 cursor-pointer transition"
                  >
                    <Upload class="w-3.5 h-3.5 text-[#6B7280]" />
                    <span>上传款式图</span>
                    <input type="file" accept="image/*" class="hidden" @change="$emit('upload-batch-thumb', $event)" />
                  </label>
                </div>
              </div>
            </div>

            <div>
              <label class="block text-[11px] font-medium text-[#6B7280] mb-1">
                款式副标题（中文 · 同步 H5 服务页与「切换款式」）
              </label>
              <input
                v-model="batchMeta.batch_label_i18n.zh"
                type="text"
                placeholder="如：2026新款 · 白色快接配蓝色C型卡扣"
                class="w-full h-9 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
              />
            </div>

            <div>
              <label class="block text-[11px] font-medium text-[#6B7280] mb-1">款式副标题（English）</label>
              <input
                v-model="batchMeta.batch_label_i18n.en"
                type="text"
                placeholder="e.g. 2026 Rev · White Quick-Fit with Blue Clip"
                class="w-full h-9 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
              />
            </div>
          </div>
        </div>

        <div class="px-4 py-3 border-t border-[#EAECF0] bg-[#FAFBFD] flex flex-wrap items-center justify-between gap-2">
          <button
            type="button"
            :disabled="deletingProduct"
            class="h-8 px-2.5 rounded-lg border border-[#EAECF0] bg-white hover:border-[#FECACA] hover:bg-[#FEF2F2] text-[11px] font-medium text-[#B91C1C] inline-flex items-center gap-1 transition cursor-pointer"
            @click="onRequestDeleteProduct"
          >
            <Trash2 class="w-3.5 h-3.5" />
            <span>{{ deletingProduct ? '删除中...' : '删除此测试机型' }}</span>
          </button>
          <button
            type="button"
            @click="showBatchManager = false"
            class="h-8 px-3.5 rounded-lg bg-[#111827] hover:bg-[#1F2937] text-white text-xs font-semibold cursor-pointer"
          >
            完成
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { vOwnerMedia } from './ownerMedia'
import EditorUploadStatus from './EditorUploadStatus.vue'
import type { EditorUpload } from './useEditorUpload'
import { ArrowLeft, ChevronDown, Layers, Menu, MoreHorizontal, Plus, Rocket, Save, Smartphone, Sparkles, Trash2, Upload, X } from 'lucide-vue-next'
import { computed, onMounted, onUnmounted, ref } from 'vue'
import type { WorkspaceGuide, WorkspaceProduct } from '../../types'
import type { GuideEditLang } from './types'

const props = defineProps<{
  media: EditorUpload
  products: WorkspaceProduct[]
  selectedProductId: string
  activeProduct: WorkspaceProduct | null
  activeGuide: WorkspaceGuide | null
  batchMeta?: {
    batch_code: string
    batch_thumb_url: string
    batch_label_i18n: { zh: string; en: string }
  }
  saving: boolean
  isDirty: boolean
  deletingProduct?: boolean
  hasEditableContent: boolean
  outlineSummaryLabel?: string
  editLang?: GuideEditLang
  canDeleteCurrent?: boolean
}>()

const emit = defineEmits<{
  (e: 'materials'): void
  (e: 'request-product-change', nextId: string): void
  (e: 'open-new-sku'): void
  (e: 'open-ai-import'): void
  (e: 'request-select-guide', guide: WorkspaceGuide): void
  (e: 'open-new-batch'): void
  (e: 'upload-batch-thumb', event: Event): void
  (e: 'toggle-batch-status', payload: { guide: WorkspaceGuide; isActive: boolean }): void
  (e: 'request-delete-batch', guide: WorkspaceGuide): void
  (e: 'request-delete-product'): void
  (e: 'open-preview-drawer'): void
  (e: 'open-outline-drawer'): void
  (e: 'save-draft'): void
  (e: 'open-authorize'): void
  (e: 'update:editLang', lang: GuideEditLang): void
  (e: 'delete-current'): void
}>()

const showBatchManager = ref(false)
const showMoreMenu = ref(false)
const desktopMoreMenuRef = ref<HTMLElement | null>(null)
const moreMenuRef = ref<HTMLElement | null>(null)

const activeProductLabel = computed(() => {
  if (props.activeProduct) return formatProductOption(props.activeProduct)
  if (props.products.length) return formatProductOption(props.products[0])
  return '选择机型'
})

const statusText = computed(() => {
  const g = props.activeGuide
  if (!g) return ''
  if (!g.content_confirmed_at) return '未授权'
  return g.has_unpublished_draft ? '有待审草稿' : '已发布'
})

function onSelectProduct(e: Event) {
  const selectEl = e.target as HTMLSelectElement
  const nextId = selectEl.value
  selectEl.value = props.selectedProductId
  if (nextId && nextId !== props.selectedProductId) {
    emit('request-product-change', nextId)
  }
}

function onCreateBatchFromModal() {
  showBatchManager.value = false
  emit('open-new-batch')
}

function onRequestDeleteProduct() {
  showBatchManager.value = false
  emit('request-delete-product')
}

function openBatchFromMore() {
  showMoreMenu.value = false
  showBatchManager.value = true
}

function openAiImportFromMore() {
  showMoreMenu.value = false
  emit('open-ai-import')
}

function deleteCurrentFromMore() {
  showMoreMenu.value = false
  emit('delete-current')
}

function onEscClose(e: KeyboardEvent) {
  if (e.key === 'Escape') {
    if (showBatchManager.value) showBatchManager.value = false
    if (showMoreMenu.value) showMoreMenu.value = false
  }
}

function onDocClick(e: MouseEvent) {
  if (!showMoreMenu.value) return
  const target = e.target as Node
  if (!moreMenuRef.value?.contains(target) && !desktopMoreMenuRef.value?.contains(target)) {
    showMoreMenu.value = false
  }
}

onMounted(() => {
  window.addEventListener('keydown', onEscClose)
  document.addEventListener('click', onDocClick)
})
onUnmounted(() => {
  window.removeEventListener('keydown', onEscClose)
  document.removeEventListener('click', onDocClick)
})

function formatProductOption(p: WorkspaceProduct): string {
  const rawName = (p.name_i18n?.zh || p.name_i18n?.en || '').trim()
  const code = (p.model_code || '').trim()
  if (!rawName) return code
  if (!code) return rawName
  const escaped = code.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const cleaned = rawName.replace(new RegExp(`^${escaped}[\\s·•\\-—:：]*`, 'i'), '').trim()
  return cleaned ? `${code} · ${cleaned}` : code
}

function formatFullTime(iso: string | null | undefined): string {
  if (!iso) return ''
  const d = new Date(iso)
  if (Number.isNaN(d.getTime())) return iso
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
</script>
