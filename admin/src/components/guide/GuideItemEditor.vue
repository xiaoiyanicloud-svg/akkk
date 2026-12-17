<template>
  <section class="flex-1 min-w-0 h-full min-h-0 flex flex-col bg-[var(--ak-surface-canvas)]">
    <!-- Minimal Desktop Sub-Header (Hidden on < 768px because Toolbar Row 2 already handles lang/item/delete cleanly) -->
    <div class="hidden md:flex h-11 shrink-0 bg-white border-b border-[#EAECF0] px-4 sm:px-5 items-center justify-between gap-2">
      <span class="text-xs font-semibold text-[#6B7280] font-mono">
        {{ minimalHeaderCode }}
      </span>

      <div class="flex items-center gap-2 shrink-0">
        <div class="inline-flex items-center bg-[#F5F6F8] p-0.5 rounded-lg border border-[#EAECF0]">
          <button
            type="button"
            @click="$emit('update:editLang', 'zh')"
            class="h-6.5 px-2.5 rounded-md text-xs font-medium transition cursor-pointer"
            :class="editLang === 'zh' ? 'bg-white text-[#111827] border border-[#EAECF0]' : 'text-[#6B7280] hover:text-[#111827]'"
          >
            中文
          </button>
          <button
            type="button"
            @click="$emit('update:editLang', 'en')"
            class="h-6.5 px-2.5 rounded-md text-xs font-medium transition cursor-pointer"
            :class="editLang === 'en' ? 'bg-white text-[#111827] border border-[#EAECF0]' : 'text-[#6B7280] hover:text-[#111827]'"
          >
            EN
          </button>
        </div>

        <button
          v-if="selection.kind === 'step' && currentStep"
          type="button"
          :disabled="(content.steps?.length || 0) <= 1"
          @click="$emit('delete-step', selection.index)"
          class="w-8 h-8 rounded-lg text-[#9CA3AF] hover:text-[#B91C1C] hover:bg-[#FEF2F2] disabled:opacity-30 flex items-center justify-center transition cursor-pointer"
          title="删除此步骤"
        >
          <Trash2 class="w-4 h-4" />
        </button>

        <button
          v-else-if="selection.kind === 'fault' && currentFault"
          type="button"
          @click="$emit('delete-fault', selection.index)"
          class="w-8 h-8 rounded-lg text-[#9CA3AF] hover:text-[#B91C1C] hover:bg-[#FEF2F2] flex items-center justify-center transition cursor-pointer"
          title="删除此故障卡"
        >
          <Trash2 class="w-4 h-4" />
        </button>

        <button
          v-else-if="selection.kind === 'spare' && currentSpare"
          type="button"
          @click="$emit('delete-spare', selection.index)"
          class="w-8 h-8 rounded-lg text-[#9CA3AF] hover:text-[#B91C1C] hover:bg-[#FEF2F2] flex items-center justify-center transition cursor-pointer"
          title="删除此配件"
        >
          <Trash2 class="w-4 h-4" />
        </button>
      </div>
    </div>

    <!-- Independent Scrollable Editor Body (Spacious Multi-Card Layering) -->
    <div class="flex-1 min-h-0 overflow-y-auto ak-scroll p-3.5 min-[600px]:p-5">
      <div class="w-full space-y-3.5">
        <!-- ==================== 1. STEP EDITOR (LAYERED CARDS + PROGRESSIVE DISCLOSURE) ==================== -->
        <template v-if="selection.kind === 'step'">
          <div v-if="!currentStep" class="ak-card rounded-xl p-6 min-[600px]:p-8 text-center space-y-3">
            <p class="text-[13px] text-[#6B7280] m-0">当前尚未选中任何安装或保养步骤</p>
            <button
              type="button"
              @click="$emit('add-step')"
              class="h-9 px-3.5 rounded-lg bg-[#111827] text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
            >
              <Plus class="w-3.5 h-3.5" />
              <span>新增步骤</span>
            </button>
          </div>

          <template v-else>
            <!-- Card 1: Core Step Copy (Clean Title + Instruction + Progressive Pitfall Pill) -->
            <div class="ak-card p-4 min-[600px]:p-5 space-y-4">
              <!-- 1. Step Title (15px bold) -->
              <div>
                <div class="flex items-center justify-between gap-2 mb-1.5">
                  <label class="block text-xs font-medium text-[#6B7280]">
                    步骤标题
                  </label>

                  <div class="flex items-center gap-1.5">
                    <button
                      v-if="editLang === 'en'"
                      type="button"
                      :disabled="aiBusy === 'step_translate'"
                      @click="translateCurrentStepEn"
                      class="h-7 px-2 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
                    >
                      <Loader2 v-if="aiBusy === 'step_translate'" class="w-3 h-3 animate-spin" />
                      <Sparkles v-else class="w-3 h-3" />
                      <span>AI 译为英文</span>
                    </button>
                  </div>
                </div>
                <input
                  :value="readI18n(currentStep.title, editLang)"
                  @input="writeI18n(currentStep, 'title', editLang, ($event.target as HTMLInputElement).value)"
                  type="text"
                  :placeholder="editLang === 'zh' ? '输入这一步要做的核心动作' : 'Step title'"
                  class="w-full h-10 px-3 rounded-[10px] border border-[#E5E7EB] bg-white text-[14px] min-[600px]:text-[15px] font-semibold text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:border-[#2563EB]"
                />
                <p
                  v-if="editLang === 'en' && currentStep.title?.zh"
                  class="text-[11px] text-[#9CA3AF] mt-1 mb-0 truncate"
                >
                  中文参考：{{ currentStep.title.zh }}
                </p>
              </div>

              <!-- 2. Instruction (Clean multi-line textarea + Compact AI Polish + Undo) -->
              <div>
                <div class="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                  <label class="block text-xs font-medium text-[#6B7280]">
                    操作说明
                  </label>

                  <div v-if="editLang === 'zh'" class="flex items-center gap-1.5">
                    <button
                      type="button"
                      :disabled="aiBusy === 'step_simplify'"
                      @click="simplifyCurrentStep"
                      class="h-7 px-2.5 rounded-lg border border-[#BFDBFE] bg-[#EFF6FF]/70 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-semibold inline-flex items-center gap-1 transition cursor-pointer"
                    >
                      <Loader2 v-if="aiBusy === 'step_simplify'" class="w-3 h-3 animate-spin" />
                      <Sparkles v-else class="w-3 h-3" />
                      <span>{{ aiBusy === 'step_simplify' ? '润色中...' : 'AI 润色' }}</span>
                    </button>

                    <button
                      v-if="stepUndoSnapshot"
                      type="button"
                      @click="undoStepSimplify"
                      class="h-7 px-2 rounded-lg border border-[#E5E7EB] bg-white hover:bg-[#F9FAFB] text-[#6B7280] hover:text-[#111827] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
                    >
                      <RotateCcw class="w-3 h-3" />
                      <span>撤销</span>
                    </button>
                  </div>
                </div>
                <textarea
                  :value="readI18n(currentStep.instruction, editLang)"
                  @input="writeI18n(currentStep, 'instruction', editLang, ($event.target as HTMLTextAreaElement).value)"
                  rows="3"
                  :placeholder="editLang === 'zh' ? '用简短分句写清楚操作步骤与检查标准' : 'Enter concise step instructions'"
                  class="w-full px-3 py-2.5 rounded-[10px] border border-[#E5E7EB] bg-white text-[13.5px] leading-relaxed text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:border-[#2563EB] resize-none"
                />
                <p
                  v-if="editLang === 'en' && currentStep.instruction?.zh"
                  class="text-[11px] text-[#9CA3AF] mt-1 mb-0 line-clamp-1"
                >
                  中文参考：{{ currentStep.instruction.zh }}
                </p>
              </div>

              <!-- 3. Optional Pitfall Tip (Progressive Disclosure: Collapsed 1-Line Pill by Default) -->
              <div v-if="!pitfallExpanded">
                <button
                  v-if="stripLeadingWarning(readI18n(currentStep.pitfall_tip, editLang))"
                  type="button"
                  class="w-full px-3 py-2 rounded-[10px] bg-[#FFFBEB]/85 border border-[#FDE68A]/90 hover:border-[#F59E0B] flex items-center justify-between gap-2 text-left transition cursor-pointer"
                  @click="pitfallExpanded = true"
                >
                  <div class="flex items-center gap-1.5 min-w-0">
                    <AlertTriangle class="w-3.5 h-3.5 text-[#D97706] shrink-0" />
                    <span class="text-xs font-medium text-[#92400E] truncate">
                      {{ stripLeadingWarning(readI18n(currentStep.pitfall_tip, editLang)) }}
                    </span>
                  </div>
                  <span class="text-[11px] font-semibold text-[#B45309] shrink-0">编辑</span>
                </button>

                <button
                  v-else
                  type="button"
                  class="w-full px-3 py-2 rounded-[10px] border border-dashed border-[#D1D5DB] hover:border-[#9CA3AF] text-xs font-medium text-[#6B7280] hover:text-[#111827] flex items-center justify-center gap-1.5 transition cursor-pointer"
                  @click="pitfallExpanded = true"
                >
                  <Plus class="w-3.5 h-3.5" />
                  <span>添加避坑提醒（选填）</span>
                </button>
              </div>

              <div v-else class="rounded-[10px] bg-[#FFFDF7] border border-[#F3E8D2] px-3 py-2.5 space-y-1.5">
                <div class="flex items-center justify-between gap-2">
                  <label class="flex items-center gap-1.5 text-xs font-medium text-[#92400E]">
                    <AlertTriangle class="w-3.5 h-3.5 text-[#D97706] shrink-0" />
                    <span>避坑提醒（{{ langLabel }} · 选填）</span>
                  </label>
                  <button
                    type="button"
                    class="text-[11px] font-medium text-[#B45309] hover:underline cursor-pointer"
                    @click="pitfallExpanded = false"
                  >
                    收起
                  </button>
                </div>
                <textarea
                  :value="stripLeadingWarning(readI18n(currentStep.pitfall_tip, editLang))"
                  @input="onInputPitfall(($event.target as HTMLTextAreaElement).value)"
                  rows="2"
                  :placeholder="editLang === 'zh' ? '买家最容易漏看的关键动作或安全警示' : 'Key safety or fitment pitfall note'"
                  class="w-full bg-transparent border-0 p-0 text-[13px] leading-snug text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none resize-none"
                />
                <p
                  v-if="editLang === 'en' && currentStep.pitfall_tip?.zh"
                  class="text-[11px] text-[#B45309]/70 m-0 truncate"
                >
                  中文参考：{{ stripLeadingWarning(currentStep.pitfall_tip.zh) }}
                </p>
              </div>
            </div>

            <!-- Card 2: Standalone Visual Diagram & Hotspot Annotation Card -->
            <div class="ak-card p-4 min-[600px]:p-5">
              <StepHotspotEditor
                :poster-url="currentStep.poster_url || ''"
                :hotspots="currentStep.hotspots || []"
                :edit-lang="editLang"
                :uploading="uploadingSlot === 'poster'"
                @upload-poster="onUploadStepPoster"
                @clear-poster="currentStep.poster_url = ''"
                @update:hotspots="currentStep.hotspots = $event"
              />
            </div>

            <!-- Card 3: Collapsible Advanced Settings (Default Collapsed) -->
            <div class="ak-card overflow-hidden">
              <button
                type="button"
                @click="advancedOpen = !advancedOpen"
                class="w-full px-4 py-3 flex items-center justify-between gap-3 text-left hover:bg-[#FAFBFD] transition cursor-pointer"
              >
                <div class="flex items-center gap-2 min-w-0">
                  <ChevronRight
                    class="w-4 h-4 text-[#6B7280] shrink-0 transition-transform duration-150"
                    :class="advancedOpen ? 'rotate-90 text-[#111827]' : ''"
                  />
                  <span class="text-xs font-semibold text-[#111827] shrink-0">进阶设置</span>
                  <span class="text-[11px] text-[#9CA3AF] truncate">
                    {{ stepAdvancedSummary }}
                  </span>
                </div>
                <span class="text-[11px] font-medium text-[#2563EB] shrink-0">
                  {{ advancedOpen ? '收起' : '展开' }}
                </span>
              </button>

              <div v-if="advancedOpen" class="px-5 pb-5 pt-3 border-t border-[#EAECF0] space-y-4 bg-[#FAFBFD]">
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label class="block text-xs font-medium text-[#374151] mb-1">归属场景</label>
                    <div class="inline-flex w-full h-9 bg-[#F5F6F8] p-0.5 rounded-lg border border-[#EAECF0]">
                      <button
                        type="button"
                        @click="currentStep.scene = 'unboxing_install'"
                        class="flex-1 h-full rounded-md text-xs font-medium transition cursor-pointer"
                        :class="
                          currentStep.scene === 'unboxing_install'
                            ? 'bg-white text-[#111827] border border-[#EAECF0]'
                            : 'text-[#6B7280]'
                        "
                      >
                        开箱安装
                      </button>
                      <button
                        type="button"
                        @click="currentStep.scene = 'daily_operation'"
                        class="flex-1 h-full rounded-md text-xs font-medium transition cursor-pointer"
                        :class="
                          currentStep.scene === 'daily_operation'
                            ? 'bg-white text-[#111827] border border-[#EAECF0]'
                            : 'text-[#6B7280]'
                        "
                      >
                        日常保养
                      </button>
                    </div>
                  </div>

                  <div>
                    <label class="block text-xs font-medium text-[#374151] mb-1">预计耗时（分钟）</label>
                    <input
                      v-model.number="currentStep.estimated_mins"
                      type="number"
                      min="1"
                      max="120"
                      placeholder="2"
                      class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] tabular-nums focus:outline-none focus:border-[#2563EB]"
                    />
                  </div>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label class="block text-xs font-medium text-[#374151] mb-1">关联报错卡（点异常直达）</label>
                    <div class="relative">
                      <select
                        v-model="linkedFaultId"
                        class="appearance-none w-full h-9 pl-3 pr-8 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] truncate focus:outline-none focus:border-[#2563EB] cursor-pointer"
                      >
                        <option value="">不关联</option>
                        <option v-for="fc in content.fault_cards || []" :key="fc.fault_id" :value="fc.fault_id">
                          {{ fc.error_code }} · {{ fc.symptom_title?.zh || fc.symptom_title?.en || fc.fault_id }}
                        </option>
                      </select>
                      <ChevronDown class="w-3.5 h-3.5 text-[#6B7280] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
                    </div>
                  </div>
                </div>

                <!-- Micro-Video Direct Upload (MP4/MOV/WebM <=15MB) + External URL + Inline Video Preview -->
                <div class="p-3.5 rounded-lg bg-white border border-[#EAECF0] space-y-2.5">
                  <div class="flex flex-wrap items-center justify-between gap-2">
                    <span class="text-xs font-semibold text-[#111827]">10 秒实拍微视频（选填，留空显示图纸）</span>
                    <div class="flex items-center gap-1.5">
                      <label
                        class="h-7.5 px-2.5 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/70 hover:bg-[#EFF6FF] text-[#2563EB] text-[11px] font-semibold inline-flex items-center gap-1 cursor-pointer transition"
                        :class="{ 'opacity-60 pointer-events-none': uploadingVideo }"
                      >
                        <Loader2 v-if="uploadingVideo" class="w-3 h-3 animate-spin" />
                        <Upload v-else class="w-3 h-3" />
                        <span>{{ uploadingVideo ? '上传转码中...' : '上传短片 (≤15MB)' }}</span>
                        <input
                          type="file"
                          accept="video/mp4,video/quicktime,video/webm,.mp4,.mov,.webm"
                          class="hidden"
                          :disabled="uploadingVideo"
                          @change="onUploadStepVideo"
                        />
                      </label>
                      <button
                        v-if="currentStep.video_url"
                        type="button"
                        class="h-7.5 px-2 rounded-md border border-[#EAECF0] bg-white hover:bg-[#FEF2F2] text-[11px] text-[#B91C1C] cursor-pointer"
                        @click="currentStep.video_url = null"
                      >
                        清除视频
                      </button>
                    </div>
                  </div>

                  <input
                    v-model="currentStep.video_url"
                    type="text"
                    placeholder="可直接粘贴 MP4 视频直链，或点击右上角直接上传 MP4 / MOV / WebM（自动适配安卓与 iOS）"
                    class="w-full h-8.5 px-3 rounded-lg border border-[#EAECF0] bg-white text-xs text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:border-[#2563EB]"
                  />

                  <video
                    v-if="currentStep.video_url"
                    :src="currentStep.video_url"
                    controls
                    muted
                    loop
                    playsinline
                    class="w-full h-36 rounded-lg bg-black object-contain border border-[#EAECF0]"
                  />
                </div>

                <!-- Photo Check Config -->
                <div
                  ref="photoCheckCardRef"
                  class="p-3.5 rounded-lg bg-white border space-y-3 transition-all"
                  :class="pulsingSection === 'photo_check' ? 'border-[#2563EB] ring-2 ring-[#2563EB]/25 bg-[#EFF6FF]/20' : 'border-[#EAECF0]'"
                >
                  <div class="flex items-center justify-between gap-2">
                    <label class="inline-flex items-center gap-2 text-xs font-semibold text-[#111827] cursor-pointer select-none">
                      <input
                        type="checkbox"
                        :checked="Boolean(currentStep.photo_check?.enabled)"
                        @change="togglePhotoCheck(($event.target as HTMLInputElement).checked)"
                        class="w-4 h-4 accent-[#111827] rounded"
                      />
                      <span>开启「拍照核验接口」对比卡片</span>
                    </label>
                    <span class="text-[11px] text-[#6B7280]">
                      {{ currentStep.photo_check?.enabled ? '已启用' : '未启用' }}
                    </span>
                  </div>

                  <template v-if="currentStep.photo_check?.enabled">
                    <div class="space-y-2.5 pt-1">
                      <div>
                        <label class="block text-xs font-medium text-[#374151] mb-1">
                          正误核心差异观察锚点（{{ langLabel }}）
                        </label>
                        <input
                          :value="readI18n(currentStep.photo_check.difference_highlight, editLang)"
                          @input="writeI18n(currentStep.photo_check, 'difference_highlight', editLang, ($event.target as HTMLInputElement).value)"
                          type="text"
                          :placeholder="editLang === 'zh' ? '如：正确=白管完全盖住卡环；错误=露出缝隙' : 'PASS = fully seated; FAIL = gap visible'"
                          class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                        />
                      </div>
                      <div>
                        <label class="block text-xs font-medium text-[#374151] mb-1">
                          物理通水/通电复核提醒（{{ langLabel }} · 选填）
                        </label>
                        <input
                          :value="readI18n(currentStep.photo_check.physical_verify_tip, editLang)"
                          @input="writeI18n(currentStep.photo_check, 'physical_verify_tip', editLang, ($event.target as HTMLInputElement).value)"
                          type="text"
                          :placeholder="editLang === 'zh' ? '如：请通水观察接口 10 秒确认无渗滴' : 'Test run 10s to verify zero leaks'"
                          class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                        />
                      </div>
                    </div>

                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div class="p-2.5 rounded-lg bg-[#F5F6F8] border border-[#EAECF0] flex items-center gap-3">
                        <div class="w-14 h-11 rounded-md overflow-hidden bg-[#111827] shrink-0 flex items-center justify-center">
                          <img
                            v-if="currentStep.photo_check.pass_ref_img_url"
                            :src="currentStep.photo_check.pass_ref_img_url"
                            alt="正确标样"
                            class="w-full h-full object-cover"
                          />
                          <span v-else class="text-[10px] text-slate-400">无图</span>
                        </div>
                        <div class="text-xs space-y-1 min-w-0 flex-1">
                          <div class="font-semibold text-[#047857]">正确安装示例图</div>
                          <div class="flex items-center gap-2">
                            <label
                              class="text-[#2563EB] cursor-pointer hover:underline inline-flex items-center gap-1 font-medium"
                              :class="{ 'opacity-60 pointer-events-none': uploadingSlot === 'pass' }"
                            >
                              <Loader2 v-if="uploadingSlot === 'pass'" class="w-3 h-3 animate-spin" />
                              <span>{{ uploadingSlot === 'pass' ? '上传中...' : '替换正确图' }}</span>
                              <input type="file" accept="image/*" class="hidden" :disabled="uploadingSlot === 'pass'" @change="onUploadRefPhoto($event, 'pass')" />
                            </label>
                            <button
                              v-if="currentStep.photo_check.pass_ref_img_url"
                              type="button"
                              class="text-[11px] text-[#6B7280] hover:text-[#B91C1C] cursor-pointer"
                              @click="currentStep.photo_check.pass_ref_img_url = ''"
                            >
                              清除
                            </button>
                          </div>
                        </div>
                      </div>
                      <div class="p-2.5 rounded-lg bg-[#F5F6F8] border border-[#EAECF0] flex items-center gap-3">
                        <div class="w-14 h-11 rounded-md overflow-hidden bg-[#111827] shrink-0 flex items-center justify-center">
                          <img
                            v-if="currentStep.photo_check.fail_ref_img_url"
                            :src="currentStep.photo_check.fail_ref_img_url"
                            alt="错误标样"
                            class="w-full h-full object-cover"
                          />
                          <span v-else class="text-[10px] text-slate-400">无图</span>
                        </div>
                        <div class="text-xs space-y-1 min-w-0 flex-1">
                          <div class="font-semibold text-[#B91C1C]">常见错误示例图</div>
                          <div class="flex items-center gap-2">
                            <label
                              class="text-[#2563EB] cursor-pointer hover:underline inline-flex items-center gap-1 font-medium"
                              :class="{ 'opacity-60 pointer-events-none': uploadingSlot === 'fail' }"
                            >
                              <Loader2 v-if="uploadingSlot === 'fail'" class="w-3 h-3 animate-spin" />
                              <span>{{ uploadingSlot === 'fail' ? '上传中...' : '替换错误图' }}</span>
                              <input type="file" accept="image/*" class="hidden" :disabled="uploadingSlot === 'fail'" @change="onUploadRefPhoto($event, 'fail')" />
                            </label>
                            <button
                              v-if="currentStep.photo_check.fail_ref_img_url"
                              type="button"
                              class="text-[11px] text-[#6B7280] hover:text-[#B91C1C] cursor-pointer"
                              @click="currentStep.photo_check.fail_ref_img_url = ''"
                            >
                              清除
                            </button>
                          </div>
                        </div>
                      </div>
                    </div>
                  </template>
                </div>

                <!-- Quick FAQ Chips -->
                <div class="p-3.5 rounded-lg bg-white border border-[#EAECF0] space-y-2.5">
                  <div class="flex items-center justify-between">
                    <span class="text-xs font-semibold text-[#111827]">
                      步内常见问答胶囊（{{ currentStep.quick_faqs?.length || 0 }}）
                    </span>
                    <button
                      type="button"
                      @click="addQuickFaq"
                      class="h-7 px-2.5 rounded-lg border border-[#EAECF0] bg-[#F5F6F8] hover:bg-white text-xs font-medium text-[#111827] inline-flex items-center gap-1 cursor-pointer"
                    >
                      <Plus class="w-3.5 h-3.5" />
                      <span>添加问答</span>
                    </button>
                  </div>

                  <div v-if="!(currentStep.quick_faqs || []).length" class="text-xs text-[#9CA3AF]">
                    暂无步内问答胶囊
                  </div>

                  <div
                    v-for="(fq, fIdx) in currentStep.quick_faqs || []"
                    :key="fIdx"
                    class="p-2.5 rounded-lg bg-[#F5F6F8] border border-[#EAECF0] space-y-2"
                  >
                    <div class="flex items-center gap-2">
                      <input
                        :value="readI18n(fq.q, editLang)"
                        @input="writeI18n(fq, 'q', editLang, ($event.target as HTMLInputElement).value)"
                        type="text"
                        :placeholder="editLang === 'zh' ? '买家常见问题' : 'Buyer question'"
                        class="flex-1 h-8 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                      />
                      <button
                        type="button"
                        @click="currentStep.quick_faqs.splice(fIdx, 1)"
                        class="h-8 px-2 text-xs text-[#B91C1C] hover:bg-[#FEF2F2] rounded-lg cursor-pointer shrink-0"
                      >
                        移除
                      </button>
                    </div>
                    <input
                      :value="readI18n(fq.a, editLang)"
                      @input="writeI18n(fq, 'a', editLang, ($event.target as HTMLInputElement).value)"
                      type="text"
                      :placeholder="editLang === 'zh' ? '秒回精准解答' : 'Direct answer'"
                      class="w-full h-8 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                    />
                  </div>
                </div>
              </div>
            </div>
          </template>
        </template>

        <!-- ==================== 2. FAULT CARD EDITOR (CONTENT-FIRST) ==================== -->
        <template v-else-if="selection.kind === 'fault'">
          <div v-if="!currentFault" class="ak-card rounded-xl p-8 text-center space-y-3">
            <p class="text-[13px] text-[#6B7280] m-0">当前未选中故障排查卡，可新增一条高频假故障排查卡</p>
            <button
              type="button"
              @click="$emit('add-fault')"
              class="h-9 px-3.5 rounded-lg bg-[#111827] text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
            >
              <Plus class="w-3.5 h-3.5" />
              <span>新增排查卡</span>
            </button>
          </div>

          <template v-else>
            <!-- Primary Content Card -->
            <div class="ak-card rounded-xl p-5 space-y-4">
              <div>
                <div class="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                  <label class="block text-xs font-medium text-[#6B7280]">
                    故障现象标题（{{ langLabel }}）
                  </label>

                  <div class="flex items-center gap-1.5">
                    <button
                      type="button"
                      :disabled="aiBusy === 'fault_generate'"
                      @click="autoCompleteCurrentFault"
                      class="h-7 px-2 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
                    >
                      <Loader2 v-if="aiBusy === 'fault_generate'" class="w-3 h-3 animate-spin" />
                      <Sparkles v-else class="w-3 h-3" />
                      <span>{{ aiBusy === 'fault_generate' ? '生成中...' : 'AI 自动补全排查树' }}</span>
                    </button>

                    <button
                      v-if="editLang === 'en'"
                      type="button"
                      :disabled="aiBusy === 'fault_translate'"
                      @click="translateCurrentFaultEn"
                      class="h-7 px-2 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
                    >
                      <Loader2 v-if="aiBusy === 'fault_translate'" class="w-3 h-3 animate-spin" />
                      <Sparkles v-else class="w-3 h-3" />
                      <span>AI 一键译为英文</span>
                    </button>
                  </div>
                </div>
                <input
                  :value="readI18n(currentFault.symptom_title, editLang)"
                  @input="writeI18n(currentFault, 'symptom_title', editLang, ($event.target as HTMLInputElement).value)"
                  type="text"
                  :placeholder="editLang === 'zh' ? '输入买家口语现象，如：通水后红灯常亮不出水' : 'e.g. Pump buzzing with no water flow'"
                  class="w-full h-10 px-3 rounded-lg border border-[#EAECF0] bg-white text-[15px] font-semibold text-[#111827] focus:outline-none focus:border-[#2563EB]"
                />
                <p
                  v-if="editLang === 'en' && currentFault.symptom_title?.zh"
                  class="text-[11px] text-[#9CA3AF] mt-1 mb-0 truncate"
                >
                  中文参考：{{ currentFault.symptom_title.zh }}
                </p>
              </div>

              <div>
                <label class="block text-xs font-medium text-[#6B7280] mb-1.5">
                  自排原因说明（{{ langLabel }}）
                </label>
                <textarea
                  :value="readI18n(currentFault.symptom_desc, editLang)"
                  @input="writeI18n(currentFault, 'symptom_desc', editLang, ($event.target as HTMLTextAreaElement).value)"
                  rows="2"
                  :placeholder="editLang === 'zh' ? '说明买家最常误判为坏机的原因与自排方向' : 'Explain common non-defect cause and self-check'"
                  class="w-full px-3 py-2 rounded-lg border border-[#EAECF0] bg-white text-[13.5px] leading-relaxed text-[#111827] focus:outline-none focus:border-[#2563EB] resize-none"
                />
                <p
                  v-if="editLang === 'en' && currentFault.symptom_desc?.zh"
                  class="text-[11px] text-[#9CA3AF] mt-1 mb-0 truncate"
                >
                  中文参考：{{ currentFault.symptom_desc.zh }}
                </p>
              </div>

              <!-- Prechecks Checklist -->
              <div class="pt-1 space-y-2.5">
                <div class="flex items-center justify-between">
                  <span class="text-xs font-medium text-[#6B7280]">
                    前置自检勾选（{{ currentFault.prechecks?.length || 0 }}）
                  </span>
                  <button
                    type="button"
                    @click="addPrecheck(currentFault)"
                    class="h-7 px-2.5 rounded-lg border border-[#EAECF0] bg-[#F5F6F8] hover:bg-white text-xs font-medium text-[#111827] inline-flex items-center gap-1 cursor-pointer"
                  >
                    <Plus class="w-3.5 h-3.5" />
                    <span>添加自检项</span>
                  </button>
                </div>

                <div v-if="!(currentFault.prechecks || []).length" class="text-xs text-[#9CA3AF] py-1">
                  暂无前置自检项
                </div>

                <div
                  v-for="(pq, pqIdx) in currentFault.prechecks || []"
                  :key="pqIdx"
                  class="flex items-center gap-1.5"
                >
                  <span class="w-5 h-5 rounded-full bg-[#F5F6F8] border border-[#EAECF0] font-mono text-[11px] font-bold text-[#6B7280] flex items-center justify-center shrink-0">
                    {{ Number(pqIdx) + 1 }}
                  </span>
                  <input
                    :value="readI18n(pq.q, editLang)"
                    @input="writeI18n(pq, 'q', editLang, ($event.target as HTMLInputElement).value)"
                    type="text"
                    :placeholder="editLang === 'zh' ? '输入让买家勾选确认的排查动作' : 'Check item text'"
                    class="flex-1 h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                  />
                  <button
                    type="button"
                    :disabled="Number(pqIdx) === 0"
                    title="上移"
                    class="w-7 h-8 text-[#6B7280] hover:text-[#111827] disabled:opacity-25 rounded-lg flex items-center justify-center cursor-pointer shrink-0"
                    @click="swapPrecheck(currentFault, Number(pqIdx), -1)"
                  >
                    <ArrowUp class="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    :disabled="Number(pqIdx) >= (currentFault.prechecks?.length || 1) - 1"
                    title="下移"
                    class="w-7 h-8 text-[#6B7280] hover:text-[#111827] disabled:opacity-25 rounded-lg flex items-center justify-center cursor-pointer shrink-0"
                    @click="swapPrecheck(currentFault, Number(pqIdx), 1)"
                  >
                    <ArrowDown class="w-3.5 h-3.5" />
                  </button>
                  <button
                    type="button"
                    @click="currentFault.prechecks.splice(pqIdx, 1)"
                    class="w-8 h-8 text-[#9CA3AF] hover:text-[#B91C1C] hover:bg-[#FEF2F2] rounded-lg flex items-center justify-center cursor-pointer shrink-0"
                    title="移除"
                  >
                    <Trash2 class="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </div>

            <!-- Collapsible Advanced Settings (Default Collapsed) -->
            <div class="ak-card rounded-xl overflow-hidden">
              <button
                type="button"
                @click="advancedOpen = !advancedOpen"
                class="w-full px-4 py-3 flex items-center justify-between gap-3 text-left hover:bg-[#FAFBFD] transition cursor-pointer"
              >
                <div class="flex items-center gap-2 min-w-0">
                  <ChevronRight
                    class="w-4 h-4 text-[#6B7280] shrink-0 transition-transform duration-150"
                    :class="advancedOpen ? 'rotate-90 text-[#111827]' : ''"
                  />
                  <span class="text-xs font-semibold text-[#111827] shrink-0">进阶设置</span>
                  <span class="text-[11px] text-[#9CA3AF] truncate">{{ faultAdvancedSummary }}</span>
                </div>
                <span class="text-[11px] font-medium text-[#2563EB] shrink-0">
                  {{ advancedOpen ? '收起' : '展开' }}
                </span>
              </button>

              <div v-if="advancedOpen" class="px-5 pb-5 pt-3 border-t border-[#EAECF0] space-y-3 bg-[#FAFBFD]">
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label class="block text-xs font-medium text-[#374151] mb-1">报错码</label>
                    <input
                      v-model="currentFault.error_code"
                      type="text"
                      placeholder="如：AIR-01 / E08"
                      class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white font-mono text-[13px] font-bold text-[#111827] focus:outline-none focus:border-[#2563EB]"
                    />
                  </div>
                  <div>
                    <label class="block text-xs font-medium text-[#374151] mb-1">指示灯闪灯状态</label>
                    <div class="flex items-center gap-2">
                      <span
                        class="w-3 h-3 rounded-full shrink-0 border border-black/10"
                        :class="ledDotClass(currentFault.led_anim_type)"
                      />
                      <div class="relative flex-1">
                        <select
                          v-model="currentFault.led_anim_type"
                          class="appearance-none w-full h-9 pl-3 pr-8 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB] cursor-pointer"
                        >
                          <option v-for="opt in ledOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
                        </select>
                        <ChevronDown class="w-3.5 h-3.5 text-[#6B7280] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
                      </div>
                    </div>
                  </div>
                </div>

                <div
                  ref="faultLinksBoxRef"
                  class="space-y-3 p-2.5 rounded-lg border transition-all"
                  :class="pulsingSection === 'fault_links' ? 'border-[#2563EB] ring-2 ring-[#2563EB]/25 bg-[#EFF6FF]/20' : 'border-transparent'"
                >
                  <div>
                    <label class="block text-xs font-medium text-[#374151] mb-1.5">
                      关联修复图解步骤（可多选 · {{ currentFault.fix_steps_ref?.length || 0 }} 个）
                    </label>
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5 max-h-36 overflow-y-auto ak-scroll p-2 rounded-lg border border-[#EAECF0] bg-white">
                      <label
                        v-for="(st, sIdx) in content.steps || []"
                        :key="st.step_id"
                        class="flex items-center gap-2 px-2 py-1.5 rounded-md hover:bg-[#F5F6F8] text-xs text-[#111827] cursor-pointer"
                      >
                        <input
                          type="checkbox"
                          :checked="(currentFault.fix_steps_ref || []).includes(st.step_id)"
                          class="w-3.5 h-3.5 accent-[#111827] shrink-0"
                          @change="toggleFixStepRef(currentFault, st.step_id)"
                        />
                        <span class="truncate">
                          步骤 {{ String(Number(sIdx) + 1).padStart(2, '0') }} · {{ st.title?.zh || st.title?.en || st.step_id }}
                        </span>
                      </label>
                    </div>
                  </div>
                  <div>
                    <label class="block text-xs font-medium text-[#374151] mb-1">关联补发配件 SKU</label>
                    <input
                      v-model="currentFault.fallback_spare_sku"
                      list="ak-spare-sku-list"
                      type="text"
                      placeholder="如：SP-CLIP-06"
                      class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white font-mono text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                    />
                  </div>
                </div>
              </div>
            </div>
          </template>
        </template>

        <!-- ==================== 3. SPARE PART EDITOR (CONTENT-FIRST) ==================== -->
        <template v-else-if="selection.kind === 'spare'">
          <div v-if="!currentSpare" class="ak-card rounded-xl p-8 text-center space-y-3">
            <p class="text-[13px] text-[#6B7280] m-0">当前未选中原厂配件或耗材</p>
            <div class="flex flex-wrap items-center justify-center gap-2">
              <button
                type="button"
                @click="$emit('add-spare')"
                class="h-9 px-3.5 rounded-lg bg-[#111827] text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
              >
                <Plus class="w-3.5 h-3.5" />
                <span>新增配件 / 耗材</span>
              </button>
              <button
                type="button"
                :disabled="aiBusy === 'parts_recommend'"
                @click="openRecommendPartsModal"
                class="h-9 px-3.5 rounded-lg border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] text-[#2563EB] text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
              >
                <Loader2 v-if="aiBusy === 'parts_recommend'" class="w-3.5 h-3.5 animate-spin" />
                <Sparkles v-else class="w-3.5 h-3.5" />
                <span>AI 推荐行业易损件</span>
              </button>
            </div>
          </div>

          <template v-else>
            <!-- Top Spare Bar with AI Recommend Trigger -->
            <div class="flex items-center justify-between gap-2 px-0.5">
              <span class="text-xs font-medium text-[#6B7280]">
                共 {{ commercialForm.spares.length }} 件原厂配件 / 耗材
              </span>
              <button
                type="button"
                :disabled="aiBusy === 'parts_recommend'"
                @click="openRecommendPartsModal"
                class="h-7 px-2.5 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
              >
                <Loader2 v-if="aiBusy === 'parts_recommend'" class="w-3 h-3 animate-spin" />
                <Sparkles v-else class="w-3 h-3" />
                <span>{{ aiBusy === 'parts_recommend' ? '检索推荐中...' : 'AI 推荐行业易损件' }}</span>
              </button>
            </div>

            <!-- Primary Card -->
            <div class="ak-card rounded-xl p-5 space-y-4">
              <div class="flex flex-wrap sm:flex-nowrap items-start gap-4">
                <div class="flex flex-col items-center gap-1 shrink-0">
                  <label
                    class="w-[76px] h-[76px] rounded-lg border border-[#EAECF0] bg-[#F5F6F8] overflow-hidden flex flex-col items-center justify-center cursor-pointer hover:border-[#2563EB] transition group relative"
                    :class="{ 'opacity-60 pointer-events-none': uploadingSlot === 'spare' }"
                    title="点击上传配件实拍图（≤2MB）"
                  >
                    <img
                      v-if="currentSpare.image_url"
                      :src="currentSpare.image_url"
                      alt=""
                      class="w-full h-full object-cover"
                    />
                    <div v-else class="flex flex-col items-center text-[#9CA3AF] group-hover:text-[#2563EB]">
                      <Loader2 v-if="uploadingSlot === 'spare'" class="w-4 h-4 animate-spin text-[#2563EB]" />
                      <Upload v-else class="w-4 h-4" />
                      <span class="text-[10px] mt-1">{{ uploadingSlot === 'spare' ? '上传中' : '上传图片' }}</span>
                    </div>
                    <input type="file" accept="image/*" class="hidden" :disabled="uploadingSlot === 'spare'" @change="onUploadSpareImage(currentSpare, $event)" />
                  </label>
                  <button
                    v-if="currentSpare.image_url"
                    type="button"
                    class="text-[10.5px] text-[#6B7280] hover:text-[#B91C1C] cursor-pointer"
                    @click="currentSpare.image_url = ''"
                  >
                    清除图片
                  </button>
                </div>

                <div class="flex-1 min-w-[200px] space-y-2.5">
                  <div>
                    <label class="block text-xs font-medium text-[#6B7280] mb-1">
                      配件名称（{{ langLabel }}）
                    </label>
                    <input
                      :value="readI18n(currentSpare.name_i18n, editLang)"
                      @input="writeI18n(currentSpare, 'name_i18n', editLang, ($event.target as HTMLInputElement).value)"
                      type="text"
                      :placeholder="editLang === 'zh' ? '如：3分蓝色C型防漏卡扣' : 'e.g. 3/8 Blue C-Clip Lock'"
                      class="w-full h-10 px-3 rounded-lg border border-[#EAECF0] bg-white text-[15px] font-semibold text-[#111827] focus:outline-none focus:border-[#2563EB]"
                    />
                    <p
                      v-if="editLang === 'en' && currentSpare.name_i18n?.zh"
                      class="text-[11px] text-[#9CA3AF] mt-1 mb-0 truncate"
                    >
                      中文参考：{{ currentSpare.name_i18n.zh }}
                    </p>
                  </div>

                  <label class="inline-flex items-center gap-2 text-xs font-medium text-[#111827] cursor-pointer select-none">
                    <input
                      type="checkbox"
                      :checked="currentSpare.allow_free_claim !== false"
                      @change="currentSpare.allow_free_claim = ($event.target as HTMLInputElement).checked"
                      class="w-4 h-4 accent-[#111827] rounded"
                    />
                    <span>允许买家申请免费补件</span>
                  </label>
                </div>
              </div>

              <div>
                <label class="block text-xs font-medium text-[#6B7280] mb-1.5">
                  规格 / 更换周期说明（{{ langLabel }}）
                </label>
                <textarea
                  :value="readSpareSpec(currentSpare, editLang)"
                  @input="writeSpareSpec(currentSpare, editLang, ($event.target as HTMLTextAreaElement).value)"
                  rows="2"
                  :placeholder="editLang === 'zh' ? '如：建议每 6 个月更换一次 · 换完长按复位 3 秒' : 'e.g. Replace every 6 months and hold Reset 3s'"
                  class="w-full px-3 py-2 rounded-lg border border-[#EAECF0] bg-white text-[13px] leading-relaxed text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:border-[#2563EB] resize-none"
                />
              </div>
            </div>

            <!-- Collapsible Advanced Settings (Default Collapsed) -->
            <div class="ak-card rounded-xl overflow-hidden">
              <button
                type="button"
                @click="advancedOpen = !advancedOpen"
                class="w-full px-4 py-3 flex items-center justify-between gap-3 text-left hover:bg-[#FAFBFD] transition cursor-pointer"
              >
                <div class="flex items-center gap-2 min-w-0">
                  <ChevronRight
                    class="w-4 h-4 text-[#6B7280] shrink-0 transition-transform duration-150"
                    :class="advancedOpen ? 'rotate-90 text-[#111827]' : ''"
                  />
                  <span class="text-xs font-semibold text-[#111827] shrink-0">进阶设置</span>
                  <span class="text-[11px] text-[#9CA3AF] truncate">{{ spareAdvancedSummary }}</span>
                </div>
                <span class="text-[11px] font-medium text-[#2563EB] shrink-0">
                  {{ advancedOpen ? '收起' : '展开' }}
                </span>
              </button>

              <div v-if="advancedOpen" class="px-5 pb-5 pt-3 border-t border-[#EAECF0] space-y-3 bg-[#FAFBFD]">
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label class="block text-xs font-medium text-[#374151] mb-1">SKU 编码</label>
                    <input
                      v-model="currentSpare.sku"
                      type="text"
                      placeholder="SP-CLIP-06"
                      class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white font-mono text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                    />
                  </div>
                  <div>
                    <label class="block text-xs font-medium text-[#374151] mb-1">单件成本价（{{ currency }}）</label>
                    <input
                      v-model.number="currentSpare.part_cost"
                      type="number"
                      min="0"
                      step="0.5"
                      class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] tabular-nums focus:outline-none focus:border-[#2563EB]"
                    />
                  </div>
                </div>

                <div>
                  <label class="block text-xs font-medium text-[#374151] mb-1">直购/复购链接（选填，亚马逊模式自动隐藏）</label>
                  <input
                    v-model="currentSpare.reorder_url"
                    type="text"
                    placeholder="填写商品直购链接，留空则不显示购买按钮"
                    class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] placeholder:text-[#9CA3AF] focus:outline-none focus:border-[#2563EB]"
                  />
                </div>
              </div>
            </div>
          </template>
        </template>

        <!-- ==================== 4. AFTER-SALES & STOP-LOSS SETTINGS ==================== -->
        <template v-else>
          <!-- 4.1 Official Emergency Contact -->
          <div
            ref="contactCardRef"
            class="ak-card rounded-xl p-5 space-y-3 transition-all"
            :class="pulsingSection === 'contact' ? 'ring-2 ring-[#2563EB]/30 bg-[#EFF6FF]/20' : ''"
          >
            <div class="text-xs font-semibold text-[#111827]">官方售后专线（同步 H5 服务页与高危熔断弹窗）</div>
            <div class="grid grid-cols-1 xl:grid-cols-3 gap-3">
              <div>
                <label class="block text-xs font-medium text-[#6B7280] mb-1">国内紧急售后电话</label>
                <input
                  v-model="commercialForm.emergency_contact.phone"
                  type="text"
                  placeholder="400-800-6001"
                  class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white font-mono text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                />
              </div>
              <div>
                <label class="block text-xs font-medium text-[#6B7280] mb-1">跨境官方售后邮箱</label>
                <input
                  v-model="commercialForm.emergency_contact.email"
                  type="email"
                  placeholder="support@brand.com"
                  class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white font-mono text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                />
              </div>
              <div>
                <label class="block text-xs font-medium text-[#6B7280] mb-1">专线展示标题</label>
                <input
                  v-model="commercialForm.emergency_contact.label"
                  type="text"
                  placeholder="官方售后技术专线"
                  class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                />
              </div>
            </div>
            <div>
              <label class="block text-xs font-medium text-[#6B7280] mb-1">高危停机安全提示语（选填）</label>
              <input
                v-model="commercialForm.emergency_contact.note"
                type="text"
                placeholder="检测到强电/主阀安全风险，请立即停止动手操作并拨打厂家技术专线。"
                class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
              />
            </div>
          </div>

          <!-- 4.2 Return Loss Benchmark -->
          <div class="ak-card rounded-xl p-5 space-y-3">
            <div class="text-xs font-semibold text-[#111827]">退货止损口径（同步省钱看板）</div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label class="block text-xs font-medium text-[#6B7280] mb-1">
                  单台退货 / 上门平均损失（{{ currency }}）
                </label>
                <input
                  v-model.number="commercialForm.unit_return_loss"
                  type="number"
                  min="1"
                  step="1"
                  class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] font-semibold text-[#111827] tabular-nums focus:outline-none focus:border-[#2563EB]"
                />
              </div>
              <div>
                <label class="block text-xs font-medium text-[#6B7280] mb-1">口径确认人（写入老板对账单）</label>
                <input
                  v-model="commercialForm.loss_confirmed_by"
                  type="text"
                  placeholder="如：张总（开户确认）"
                  class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
                />
              </div>
            </div>
          </div>

          <!-- 4.3 Service Commitments (Micro-Fix #1: 2-row resize-none textarea for description + EN translate AI) -->
          <div class="ak-card rounded-xl p-5 space-y-3">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="text-xs font-semibold text-[#111827]">
                服务保障（3 条核心承诺 · {{ langLabel }}）
              </span>
              <div class="flex items-center gap-2">
                <button
                  v-if="editLang === 'en'"
                  type="button"
                  :disabled="aiBusy === 'service_translate'"
                  @click="translateServiceGuaranteesEn"
                  class="h-7 px-2 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
                >
                  <Loader2 v-if="aiBusy === 'service_translate'" class="w-3 h-3 animate-spin" />
                  <Sparkles v-else class="w-3 h-3" />
                  <span>AI 一键译为英文</span>
                </button>
                <button
                  type="button"
                  @click="resetDefaultCommitments"
                  class="text-xs font-medium text-[#2563EB] hover:underline cursor-pointer"
                >
                  恢复品类默认模板
                </button>
              </div>
            </div>

            <div class="space-y-2">
              <div
                v-for="(item, idx) in commercialForm.service_commitments"
                :key="idx"
                class="p-2.5 rounded-lg bg-[#F5F6F8] border border-[#EAECF0] grid grid-cols-1 sm:grid-cols-12 gap-2 items-start"
              >
                <div class="sm:col-span-4">
                  <input
                    :value="readI18n(item.title, editLang)"
                    @input="writeI18n(item, 'title', editLang, ($event.target as HTMLInputElement).value)"
                    type="text"
                    :placeholder="`承诺 ${idx + 1} 标题`"
                    class="w-full h-9 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-xs font-semibold text-[#111827] focus:outline-none focus:border-[#2563EB]"
                  />
                </div>
                <div class="sm:col-span-8">
                  <textarea
                    :value="readI18n(item.desc, editLang)"
                    @input="writeI18n(item, 'desc', editLang, ($event.target as HTMLTextAreaElement).value)"
                    rows="2"
                    :placeholder="`承诺 ${idx + 1} 描述`"
                    class="w-full px-2.5 py-1.5 rounded-lg border border-[#EAECF0] bg-white text-xs text-[#374151] leading-snug focus:outline-none focus:border-[#2563EB] resize-none"
                  />
                </div>
              </div>
            </div>
          </div>

          <!-- 4.4 Collapsible Safety Notice Preset -->
          <div class="ak-card rounded-xl overflow-hidden">
            <button
              type="button"
              @click="safetyOpen = !safetyOpen"
              class="w-full px-4 py-3 flex items-center justify-between gap-3 text-left hover:bg-[#FAFBFD] transition cursor-pointer"
            >
              <div class="flex items-center gap-2 min-w-0">
                <ChevronRight
                  class="w-4 h-4 text-[#6B7280] shrink-0 transition-transform duration-150"
                  :class="safetyOpen ? 'rotate-90 text-[#111827]' : ''"
                />
                <span class="text-xs font-semibold text-[#111827] shrink-0">行业安全警示模板</span>
                <span class="text-[11px] text-[#9CA3AF] truncate">{{ safetyPresetSummary }}</span>
              </div>
              <span class="text-[11px] font-medium text-[#2563EB] shrink-0">
                {{ safetyOpen ? '收起' : '展开' }}
              </span>
            </button>

            <div v-if="safetyOpen" class="px-5 pb-5 pt-3 border-t border-[#EAECF0] space-y-2.5 bg-[#FAFBFD]">
              <div class="relative">
                <select
                  v-model="commercialForm.safety_notice_preset"
                  class="appearance-none w-full h-9 pl-3 pr-8 rounded-lg border border-[#EAECF0] bg-white text-[13px] font-medium text-[#111827] focus:outline-none focus:border-[#2563EB] cursor-pointer"
                >
                  <option value="water">净水 / 涉水断电关阀警示</option>
                  <option value="mech">机电 / 强电安全警示</option>
                  <option value="general">通用设备安全警示</option>
                  <option value="custom">自定义警示文案</option>
                </select>
                <ChevronDown class="w-3.5 h-3.5 text-[#6B7280] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
              </div>

              <input
                v-if="commercialForm.safety_notice_preset === 'custom'"
                :value="readI18n(commercialForm.safety_notice_custom, editLang)"
                @input="writeCustomSafetyNotice(editLang, ($event.target as HTMLInputElement).value)"
                type="text"
                :placeholder="editLang === 'zh' ? '输入自定义底部安全与法务警示文案' : 'Enter custom safety & legal footer notice'"
                class="w-full h-9 px-3 rounded-lg border border-[#EAECF0] bg-white text-[13px] text-[#111827] focus:outline-none focus:border-[#2563EB]"
              />
              <div class="px-3 py-2 rounded-lg bg-white border border-[#EAECF0] text-[11px] text-[#6B7280] leading-relaxed">
                预览效果：本指南技术规范由【{{ brandName }}】官方核准提供 · {{ previewNoticeText }}
              </div>
            </div>
          </div>

          <!-- 4.5 Collapsible Unboxing Checklist -->
          <div class="ak-card rounded-xl overflow-hidden">
            <button
              type="button"
              @click="unboxingOpen = !unboxingOpen"
              class="w-full px-4 py-3 flex items-center justify-between gap-3 text-left hover:bg-[#FAFBFD] transition cursor-pointer"
            >
              <div class="flex items-center gap-2 min-w-0">
                <ChevronRight
                  class="w-4 h-4 text-[#6B7280] shrink-0 transition-transform duration-150"
                  :class="unboxingOpen ? 'rotate-90 text-[#111827]' : ''"
                />
                <span class="text-xs font-semibold text-[#111827] shrink-0">开箱配件点检清单</span>
                <span class="text-[11px] text-[#9CA3AF] truncate">
                  {{ content.unboxing_items?.length || 0 }} 项 · 同步 H5 开箱点检页
                </span>
              </div>
              <span class="text-[11px] font-medium text-[#2563EB] shrink-0">
                {{ unboxingOpen ? '收起' : '展开' }}
              </span>
            </button>

            <div v-if="unboxingOpen" class="px-5 pb-5 pt-3 border-t border-[#EAECF0] space-y-2.5 bg-[#FAFBFD]">
              <div class="flex justify-end">
                <button
                  type="button"
                  @click="addUnboxingItem"
                  class="h-7 px-2.5 rounded-lg border border-[#EAECF0] bg-white hover:bg-[#F5F6F8] text-xs font-medium text-[#111827] inline-flex items-center gap-1 cursor-pointer"
                >
                  <Plus class="w-3.5 h-3.5" />
                  <span>添加开箱件</span>
                </button>
              </div>

              <div v-if="!(content.unboxing_items || []).length" class="text-xs text-[#9CA3AF] py-1">
                暂无开箱配件条目
              </div>

              <div
                v-for="(item, uIdx) in content.unboxing_items || []"
                :key="item.id || uIdx"
                class="p-2 rounded-lg bg-white border border-[#EAECF0] flex flex-wrap items-center gap-2"
              >
                <div class="flex items-center gap-1 shrink-0">
                  <label
                    class="w-9 h-9 rounded-md overflow-hidden border border-[#EAECF0] bg-[#F5F6F8] shrink-0 cursor-pointer flex items-center justify-center"
                    :class="{ 'opacity-60 pointer-events-none': uploadingSlot === `unboxing_${uIdx}` }"
                    title="点击替换图片（≤2MB）"
                  >
                    <Loader2 v-if="uploadingSlot === `unboxing_${uIdx}`" class="w-3.5 h-3.5 animate-spin text-[#2563EB]" />
                    <img v-else-if="item.thumb_url" :src="item.thumb_url" alt="" class="w-full h-full object-cover" />
                    <Upload v-else class="w-3.5 h-3.5 text-[#9CA3AF]" />
                    <input type="file" accept="image/*" class="hidden" :disabled="uploadingSlot === `unboxing_${uIdx}`" @change="onUploadUnboxingThumb($event, Number(uIdx))" />
                  </label>
                  <button
                    v-if="item.thumb_url"
                    type="button"
                    title="清除开箱缩略图"
                    class="text-[10px] text-[#6B7280] hover:text-[#B91C1C] px-1 cursor-pointer"
                    @click="item.thumb_url = ''"
                  >
                    清
                  </button>
                </div>

                <input
                  :value="readI18n(item.name, editLang)"
                  @input="writeI18n(item, 'name', editLang, ($event.target as HTMLInputElement).value)"
                  type="text"
                  :placeholder="editLang === 'zh' ? '配件名称（如：油管卡箍 ×2）' : 'Unboxing item name'"
                  class="flex-1 min-w-[140px] h-8 px-2.5 rounded-lg border border-[#EAECF0] bg-white text-xs text-[#111827] focus:outline-none focus:border-[#2563EB]"
                />

                <select
                  v-model="item.spare_sku"
                  class="h-8 px-2 rounded-lg border border-[#EAECF0] bg-white text-xs text-[#111827] focus:outline-none focus:border-[#2563EB]"
                >
                  <option :value="null">无补发关联（主机）</option>
                  <option v-for="sp in commercialForm.spares" :key="sp.sku" :value="sp.sku">
                    关联 {{ sp.sku }}
                  </option>
                </select>

                <button
                  type="button"
                  @click="content.unboxing_items.splice(uIdx, 1)"
                  class="h-8 px-2 text-xs text-[#B91C1C] hover:bg-[#FEF2F2] rounded-lg cursor-pointer shrink-0"
                >
                  删
                </button>
              </div>
            </div>
          </div>
        </template>
      </div>
    </div>

    <!-- Shared SKU Datalist for Fault Card Fallback Spare -->
    <datalist id="ak-spare-sku-list">
      <option v-for="sp in commercialForm.spares" :key="sp.sku" :value="sp.sku">
        {{ sp.name_i18n?.zh || sp.sku }}
      </option>
    </datalist>

    <!-- Recommended Wearable Parts Modal -->
    <div
      v-if="showRecommendModal"
      class="fixed inset-0 z-50 bg-black/50 flex items-center justify-center p-4"
      @click.self="showRecommendModal = false"
    >
      <div class="w-full max-w-lg max-h-[85vh] bg-white rounded-xl border border-[#EAECF0] flex flex-col overflow-hidden">
        <div class="px-4 py-3 border-b border-[#EAECF0] flex items-center justify-between gap-2 shrink-0">
          <div class="flex items-center gap-2 min-w-0">
            <Sparkles class="w-4 h-4 text-[#2563EB] shrink-0" />
            <div class="min-w-0">
              <h3 class="text-sm font-bold text-[#111827] m-0 truncate">AI 行业易损件与防退货备件推荐</h3>
              <p class="text-[11px] text-[#6B7280] m-0 truncate">
                已自动排除当前已录入配件 · 来源：{{ recommendSource === 'live_llm' ? '大模型' : '本地行业规则引擎' }}
              </p>
            </div>
          </div>
          <button
            type="button"
            @click="showRecommendModal = false"
            class="w-7 h-7 rounded-lg text-[#6B7280] hover:text-[#111827] hover:bg-[#F5F6F8] flex items-center justify-center cursor-pointer"
          >
            <X class="w-4 h-4" />
          </button>
        </div>

        <div class="p-4 overflow-y-auto ak-scroll space-y-2.5 flex-1">
          <div v-if="!recommendedItems.length" class="py-8 text-center text-xs text-[#6B7280]">
            当前行业高频易损件已基本配置齐全，无新增建议项。
          </div>

          <label
            v-for="item in recommendedItems"
            :key="item.suggested_sku"
            class="p-3 rounded-lg border transition flex items-start gap-2.5 cursor-pointer"
            :class="
              selectedRecommendSkus.includes(item.suggested_sku)
                ? 'border-[#2563EB] bg-[#EFF6FF]/40'
                : 'border-[#EAECF0] bg-white hover:bg-[#FAFBFD]'
            "
          >
            <input
              v-model="selectedRecommendSkus"
              type="checkbox"
              :value="item.suggested_sku"
              class="mt-0.5 w-4 h-4 accent-[#111827] shrink-0"
            />
            <div class="min-w-0 flex-1 space-y-1">
              <div class="flex flex-wrap items-center justify-between gap-1.5">
                <span class="text-xs font-bold text-[#111827]">{{ item.name }}</span>
                <div class="flex items-center gap-1.5">
                  <span class="font-mono text-[10px] text-[#6B7280] bg-[#F5F6F8] px-1.5 py-0.5 rounded border border-[#EAECF0]">
                    {{ item.suggested_sku }}
                  </span>
                  <span class="font-mono text-[10px] text-[#6B7280] tabular-nums">
                    {{ currencySymbol }}{{ item.estimated_cost }}
                  </span>
                  <span
                    class="px-1.5 py-0.5 rounded text-[10px] font-medium"
                    :class="item.allow_free_claim ? 'bg-[#EFF6FF] text-[#2563EB]' : 'bg-[#F3F4F6] text-[#6B7280]'"
                  >
                    {{ item.allow_free_claim ? '建议免费补件' : '周期耗材' }}
                  </span>
                </div>
              </div>
              <div class="text-[11px] text-[#374151]">{{ item.cycle_note }}</div>
              <div class="text-[11px] text-[#6B7280]">推荐理由：{{ item.reason }}</div>
            </div>
          </label>
        </div>

        <div class="px-4 py-3 border-t border-[#EAECF0] bg-[#FAFBFD] flex items-center justify-between gap-2 shrink-0">
          <span class="text-[11px] text-[#6B7280]">
            已选 {{ selectedRecommendSkus.length }} 项
          </span>
          <div class="flex items-center gap-2">
            <button
              type="button"
              @click="showRecommendModal = false"
              class="h-8 px-3 rounded-lg border border-[#EAECF0] bg-white text-xs font-medium text-[#6B7280] hover:text-[#111827] cursor-pointer"
            >
              取消
            </button>
            <button
              type="button"
              :disabled="!selectedRecommendSkus.length"
              @click="confirmAddRecommendedParts"
              class="h-8 px-3.5 rounded-lg bg-[#111827] hover:bg-[#1F2937] disabled:opacity-40 text-white text-xs font-semibold cursor-pointer"
            >
              批量加入配件库
            </button>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>

<script setup lang="ts">
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  ChevronDown,
  ChevronRight,
  Loader2,
  Plus,
  RotateCcw,
  Sparkles,
  Trash2,
  Upload,
  X,
} from 'lucide-vue-next'
import { useMessage } from 'naive-ui'
import { computed, nextTick, onMounted, onUnmounted, ref, watch } from 'vue'
import type { RecommendedSparePart } from '../../types'
import {
  apiAiGenerateFault,
  apiAiPolishContent,
  apiAiRecommendParts,
  apiUploadMedia,
  apiUploadVideo,
} from '../../utils/api'
import StepHotspotEditor from './StepHotspotEditor.vue'
import {
  readI18n,
  writeI18n,
  type AuditPulseEvent,
  type CommercialFormState,
  type GuideEditLang,
  type OutlineSelection,
} from './types'

const MAX_IMAGE_BYTES = 2 * 1024 * 1024
const MAX_VIDEO_BYTES = 15 * 1024 * 1024

const props = defineProps<{
  productId?: string
  modelName?: string
  content: Record<string, any>
  commercialForm: CommercialFormState
  selection: OutlineSelection
  editLang: GuideEditLang
  currency: string
  templateType: string
  brandName: string
  openAdvancedTick?: number
  openRecommendPartsTick?: number
  auditPulse?: AuditPulseEvent
}>()

const emit = defineEmits<{
  (e: 'update:editLang', lang: GuideEditLang): void
  (e: 'delete-step', index: number): void
  (e: 'delete-fault', index: number): void
  (e: 'delete-spare', index: number): void
  (e: 'add-step'): void
  (e: 'add-fault'): void
  (e: 'add-spare'): void
  (e: 'select-spare', index: number): void
}>()

const message = useMessage()
const advancedOpen = ref(false)
const pitfallExpanded = ref(false)
const safetyOpen = ref(false)
const unboxingOpen = ref(false)

const uploadingSlot = ref('')
const uploadingVideo = ref(false)
const pulsingSection = ref<'' | AuditPulseEvent['target']>('')
const photoCheckCardRef = ref<HTMLElement | null>(null)
const faultLinksBoxRef = ref<HTMLElement | null>(null)
const contactCardRef = ref<HTMLElement | null>(null)
let pulseTimer: ReturnType<typeof setTimeout> | null = null

const aiBusy = ref<
  '' | 'step_simplify' | 'step_translate' | 'fault_generate' | 'fault_translate' | 'parts_recommend' | 'service_translate'
>('')
const stepUndoSnapshot = ref<{ titleZh: string; instructionZh: string; pitfallZh: string } | null>(null)

const showRecommendModal = ref(false)
const recommendedItems = ref<RecommendedSparePart[]>([])
const selectedRecommendSkus = ref<string[]>([])
const recommendSource = ref<'live_llm' | 'rule_fallback'>('rule_fallback')

watch(
  () => [props.selection.kind, props.selection.kind !== 'settings' ? props.selection.index : -1],
  () => {
    advancedOpen.value = false
    pitfallExpanded.value = false
    stepUndoSnapshot.value = null
  },
)

watch(
  () => props.openAdvancedTick,
  (val) => {
    if (val) advancedOpen.value = true
  },
)

watch(
  () => props.auditPulse?.tick,
  (tick) => {
    if (!tick || !props.auditPulse) return
    const target = props.auditPulse.target
    if (target === 'photo_check' || target === 'fault_links') {
      advancedOpen.value = true
    }
    pulsingSection.value = target
    if (pulseTimer) clearTimeout(pulseTimer)
    pulseTimer = setTimeout(() => {
      pulsingSection.value = ''
    }, 1800)
    void nextTick(() => {
      const el =
        target === 'photo_check'
          ? photoCheckCardRef.value
          : target === 'fault_links'
            ? faultLinksBoxRef.value
            : target === 'contact'
              ? contactCardRef.value
              : null
      el?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    })
  },
)

const currencySymbol = computed(() => (props.currency === 'USD' ? '$' : '¥'))

function onGlobalModalKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && showRecommendModal.value) {
    showRecommendModal.value = false
  }
}

onMounted(() => window.addEventListener('keydown', onGlobalModalKeydown))

onUnmounted(() => {
  window.removeEventListener('keydown', onGlobalModalKeydown)
  if (pulseTimer) clearTimeout(pulseTimer)
})

watch(
  () => props.openRecommendPartsTick,
  (val) => {
    if (val) openRecommendPartsModal()
  },
)

const langLabel = computed(() => (props.editLang === 'zh' ? '中文' : 'EN'))
const normalizedTemplate = computed<'water_v1' | 'mech_v1'>(() =>
  props.templateType === 'mech_v1' ? 'mech_v1' : 'water_v1',
)

const currentStep = computed(() =>
  props.selection.kind === 'step' ? props.content?.steps?.[props.selection.index] || null : null,
)
const currentFault = computed(() =>
  props.selection.kind === 'fault' ? props.content?.fault_cards?.[props.selection.index] || null : null,
)
const currentSpare = computed(() =>
  props.selection.kind === 'spare' ? props.commercialForm.spares?.[props.selection.index] || null : null,
)

const minimalHeaderCode = computed(() => {
  if (props.selection.kind === 'step') {
    return `步骤 ${String(props.selection.index + 1).padStart(2, '0')}`
  }
  if (props.selection.kind === 'fault') {
    return `故障卡 · ${currentFault.value?.error_code || 'NEW'}`
  }
  if (props.selection.kind === 'spare') {
    return `配件 · ${currentSpare.value?.sku || 'NEW'}`
  }
  return '售后专线与止损设置'
})

const linkedFaultId = computed({
  get: () => currentStep.value?.linked_fault_id || '',
  set: (v: string) => {
    if (!currentStep.value) return
    currentStep.value.linked_fault_id = v || null
  },
})

const stepAdvancedSummary = computed(() => {
  const st = currentStep.value
  if (!st) return ''
  const parts: string[] = [st.scene === 'daily_operation' ? '日常保养' : '开箱安装']
  if (st.estimated_mins) parts.push(`${st.estimated_mins}分钟`)
  if (st.linked_fault_id) {
    const fc = (props.content?.fault_cards || []).find((f: any) => f.fault_id === st.linked_fault_id)
    parts.push(`关联 ${fc?.error_code || st.linked_fault_id}`)
  }
  if (st.video_url) parts.push('含微视频')
  if (st.photo_check?.enabled) parts.push('拍照核验')
  const faqCount = st.quick_faqs?.length || 0
  if (faqCount) parts.push(`${faqCount}条问答`)
  return parts.join(' · ')
})

const faultAdvancedSummary = computed(() => {
  const fc = currentFault.value
  if (!fc) return ''
  const led = ledOptions.find((o) => o.value === fc.led_anim_type)?.label || '红灯常亮'
  const parts: string[] = [fc.error_code || 'ERR', led]
  const stepRefs: string[] = fc.fix_steps_ref || []
  if (stepRefs.length === 1) {
    const idx = (props.content?.steps || []).findIndex((s: any) => s.step_id === stepRefs[0])
    if (idx >= 0) parts.push(`关联步骤 ${String(idx + 1).padStart(2, '0')}`)
  } else if (stepRefs.length > 1) {
    parts.push(`关联 ${stepRefs.length} 个步骤`)
  }
  if (fc.fallback_spare_sku) parts.push(fc.fallback_spare_sku)
  return parts.join(' · ')
})

const spareAdvancedSummary = computed(() => {
  const sp = currentSpare.value
  if (!sp) return ''
  const parts = [sp.sku || '未设SKU', `成本 ${props.currency} ${sp.part_cost ?? 0}`]
  if (sp.reorder_url) parts.push('已配直购链接')
  return parts.join(' · ')
})

const safetyPresetSummary = computed(() => {
  const map: Record<string, string> = {
    water: '净水 / 涉水断电关阀警示',
    mech: '机电 / 强电安全警示',
    general: '通用设备安全警示',
    custom: '自定义警示文案',
  }
  return map[props.commercialForm.safety_notice_preset] || '通用设备安全警示'
})

const ledOptions = [
  { label: '红灯常亮', value: 'red_solid' },
  { label: '红灯快闪 3 下', value: 'red_fast_blink_3' },
  { label: '红绿交替闪烁', value: 'red_green_alt' },
]

function ledDotClass(animType: string): string {
  if (animType === 'red_fast_blink_3') return 'ak-led-fast-3'
  if (animType === 'red_green_alt') return 'ak-led-alt'
  return 'ak-led-solid'
}

function sourceHint(src: 'live_llm' | 'rule_fallback'): string {
  return src === 'live_llm' ? '大模型' : '本地规则引擎'
}

// ---- Inline AI Actions ----

async function simplifyCurrentStep() {
  const targetStep = currentStep.value
  if (!targetStep || aiBusy.value) return
  const titleZh = readI18n(targetStep.title, 'zh')
  const instructionZh = readI18n(targetStep.instruction, 'zh')
  const pitfallZh = readI18n(targetStep.pitfall_tip, 'zh')
  if (!titleZh && !instructionZh) {
    message.warning('请先填写步骤标题或操作说明')
    return
  }

  aiBusy.value = 'step_simplify'
  try {
    const res = await apiAiPolishContent({
      product_id: props.productId || undefined,
      mode: 'simplify',
      target_type: 'step',
      template_type: normalizedTemplate.value,
      payload: {
        title: titleZh,
        instruction: instructionZh,
        pitfall_tip: pitfallZh,
      },
    })
    stepUndoSnapshot.value = { titleZh, instructionZh, pitfallZh }
    if (res.result.title) writeI18n(targetStep, 'title', 'zh', String(res.result.title))
    if (res.result.instruction) writeI18n(targetStep, 'instruction', 'zh', String(res.result.instruction))
    if (typeof res.result.pitfall_tip === 'string') {
      writeI18n(targetStep, 'pitfall_tip', 'zh', res.result.pitfall_tip)
    }
    message.success(`已改写为小白大白话（${sourceHint(res.source)}），可点击「撤销」恢复`)
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : 'AI 改写失败')
  } finally {
    aiBusy.value = ''
  }
}

function undoStepSimplify() {
  if (!currentStep.value || !stepUndoSnapshot.value) return
  writeI18n(currentStep.value, 'title', 'zh', stepUndoSnapshot.value.titleZh)
  writeI18n(currentStep.value, 'instruction', 'zh', stepUndoSnapshot.value.instructionZh)
  writeI18n(currentStep.value, 'pitfall_tip', 'zh', stepUndoSnapshot.value.pitfallZh)
  stepUndoSnapshot.value = null
  message.info('已恢复改写前原稿')
}

async function translateCurrentStepEn() {
  const targetStep = currentStep.value
  if (!targetStep || aiBusy.value) return
  aiBusy.value = 'step_translate'
  try {
    const payload: Record<string, any> = {
      title: targetStep.title || { zh: '', en: '' },
      instruction: targetStep.instruction || { zh: '', en: '' },
      pitfall_tip: targetStep.pitfall_tip || { zh: '', en: '' },
      quick_faqs: targetStep.quick_faqs || [],
    }
    const res = await apiAiPolishContent({
      product_id: props.productId || undefined,
      mode: 'translate_en',
      target_type: 'step',
      template_type: normalizedTemplate.value,
      payload,
    })
    if (res.result.title?.en) writeI18n(targetStep, 'title', 'en', String(res.result.title.en))
    if (res.result.instruction?.en) writeI18n(targetStep, 'instruction', 'en', String(res.result.instruction.en))
    if (res.result.pitfall_tip?.en) writeI18n(targetStep, 'pitfall_tip', 'en', String(res.result.pitfall_tip.en))
    if (Array.isArray(res.result.quick_faqs) && Array.isArray(targetStep.quick_faqs)) {
      res.result.quick_faqs.forEach((fq: any, idx: number) => {
        const target = targetStep.quick_faqs[idx]
        if (target && fq) {
          if (fq.q?.en) writeI18n(target, 'q', 'en', String(fq.q.en))
          if (fq.a?.en) writeI18n(target, 'a', 'en', String(fq.a.en))
        }
      })
    }
    message.success(`已完成本步海外英文翻译（${sourceHint(res.source)}）`)
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : 'AI 翻译失败')
  } finally {
    aiBusy.value = ''
  }
}

async function autoCompleteCurrentFault() {
  const targetFault = currentFault.value
  if (!targetFault || aiBusy.value) return
  const symptom = readI18n(targetFault.symptom_title, 'zh') || readI18n(targetFault.symptom_title, 'en')
  if (!symptom.trim()) {
    message.warning('请先输入一句故障现象描述')
    return
  }

  aiBusy.value = 'fault_generate'
  try {
    const res = await apiAiGenerateFault({
      product_id: props.productId || undefined,
      symptom,
      template_type: normalizedTemplate.value,
      existing_steps: props.content?.steps || [],
      existing_parts: props.commercialForm.spares || [],
    })
    targetFault.error_code = res.error_code
    targetFault.led_anim_type = res.led_anim_type
    targetFault.symptom_desc = {
      zh: res.symptom_desc.zh || '',
      en: res.symptom_desc.en || '',
    }
    if (!readI18n(targetFault.symptom_title, 'en') && res.symptom_title?.en) {
      writeI18n(targetFault, 'symptom_title', 'en', res.symptom_title.en)
    }
    targetFault.prechecks = res.prechecks
    if (res.matched_step_id) {
      targetFault.fix_steps_ref = [res.matched_step_id]
    }
    if (res.matched_part_sku) {
      targetFault.fallback_spare_sku = res.matched_part_sku
    }
    message.success(`已补全排查树与关联项（${sourceHint(res.source)}）`)
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : 'AI 补全失败')
  } finally {
    aiBusy.value = ''
  }
}

async function translateCurrentFaultEn() {
  const targetFault = currentFault.value
  if (!targetFault || aiBusy.value) return
  aiBusy.value = 'fault_translate'
  try {
    const res = await apiAiPolishContent({
      product_id: props.productId || undefined,
      mode: 'translate_en',
      target_type: 'fault',
      template_type: normalizedTemplate.value,
      payload: {
        symptom_title: targetFault.symptom_title || { zh: '', en: '' },
        symptom_desc: targetFault.symptom_desc || { zh: '', en: '' },
        prechecks: targetFault.prechecks || [],
      },
    })
    if (res.result.symptom_title?.en) {
      writeI18n(targetFault, 'symptom_title', 'en', String(res.result.symptom_title.en))
    }
    if (res.result.symptom_desc?.en) {
      writeI18n(targetFault, 'symptom_desc', 'en', String(res.result.symptom_desc.en))
    }
    if (Array.isArray(res.result.prechecks) && Array.isArray(targetFault.prechecks)) {
      res.result.prechecks.forEach((pq: any, idx: number) => {
        const target = targetFault.prechecks[idx]
        if (target && pq?.q?.en) {
          writeI18n(target, 'q', 'en', String(pq.q.en))
        }
      })
    }
    message.success(`已完成故障卡英文翻译（${sourceHint(res.source)}）`)
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : 'AI 翻译失败')
  } finally {
    aiBusy.value = ''
  }
}

async function openRecommendPartsModal() {
  if (aiBusy.value) return
  aiBusy.value = 'parts_recommend'
  try {
    const existingNames = (props.commercialForm.spares || [])
      .map((s) => s.name_i18n?.zh || s.name_i18n?.en || s.sku)
      .filter(Boolean)
    const res = await apiAiRecommendParts({
      product_id: props.productId || undefined,
      model_name: props.modelName || '标准硬件设备',
      template_type: normalizedTemplate.value,
      existing_part_names: existingNames,
    })
    recommendedItems.value = res.items
    recommendSource.value = res.source
    selectedRecommendSkus.value = res.items.map((it) => it.suggested_sku)
    showRecommendModal.value = true
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '获取易损件推荐失败')
  } finally {
    aiBusy.value = ''
  }
}

function confirmAddRecommendedParts() {
  const existingSkus = new Set((props.commercialForm.spares || []).map((s) => s.sku))
  let added = 0
  for (const item of recommendedItems.value) {
    if (!selectedRecommendSkus.value.includes(item.suggested_sku)) continue
    let sku = item.suggested_sku
    if (existingSkus.has(sku)) {
      sku = `${sku}-${props.commercialForm.spares.length + 1}`
    }
    existingSkus.add(sku)
    props.commercialForm.spares.push({
      sku,
      name_i18n: {
        zh: item.name_i18n?.zh || item.name,
        en: item.name_i18n?.en || item.name,
      },
      part_cost: Number(item.estimated_cost) || 5.0,
      reorder_url: null,
      image_url: item.image_url || '/cdn/part_clip.webp',
      spec_desc: {
        zh: item.spec_desc?.zh || item.cycle_note,
        en: item.spec_desc?.en || item.cycle_note,
      },
      allow_free_claim: Boolean(item.allow_free_claim),
    })
    added += 1
  }
  showRecommendModal.value = false
  if (added > 0) {
    emit('select-spare', props.commercialForm.spares.length - 1)
    message.success(`已批量加入 ${added} 件推荐配件，请点击顶部「保存草稿」生效`)
  }
}

async function translateServiceGuaranteesEn() {
  if (aiBusy.value) return
  aiBusy.value = 'service_translate'
  try {
    const res = await apiAiPolishContent({
      product_id: props.productId || undefined,
      mode: 'translate_en',
      target_type: 'service_guarantees',
      template_type: normalizedTemplate.value,
      payload: {
        service_commitments: props.commercialForm.service_commitments,
      },
    })
    const list = res.result?.service_commitments
    if (Array.isArray(list)) {
      list.forEach((item: any, idx: number) => {
        const target = props.commercialForm.service_commitments[idx]
        if (!target || !item) return
        if (item.title?.en) writeI18n(target, 'title', 'en', String(item.title.en))
        if (item.desc?.en) writeI18n(target, 'desc', 'en', String(item.desc.en))
      })
    }
    message.success(`已完成 3 条服务保障英译（${sourceHint(res.source)}）`)
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : 'AI 翻译失败')
  } finally {
    aiBusy.value = ''
  }
}

// ---- Standard Field Handlers ----

function stripLeadingWarning(raw: string): string {
  return raw.replace(/^[⚠️⚠❗\s]+/u, '')
}

function onInputPitfall(raw: string) {
  if (!currentStep.value) return
  writeI18n(currentStep.value, 'pitfall_tip', props.editLang, stripLeadingWarning(raw))
}

function toggleFixStepRef(fc: any, stepId: string) {
  if (!Array.isArray(fc.fix_steps_ref)) {
    fc.fix_steps_ref = []
  }
  const idx = fc.fix_steps_ref.indexOf(stepId)
  if (idx >= 0) {
    fc.fix_steps_ref.splice(idx, 1)
  } else {
    fc.fix_steps_ref.push(stepId)
  }
}

function swapPrecheck(fc: any, index: number, delta: -1 | 1) {
  const list = fc?.prechecks
  if (!Array.isArray(list)) return
  const target = index + delta
  if (target < 0 || target >= list.length) return
  const [moved] = list.splice(index, 1)
  list.splice(target, 0, moved)
}

function addQuickFaq() {
  if (!currentStep.value) return
  if (!currentStep.value.quick_faqs) currentStep.value.quick_faqs = []
  currentStep.value.quick_faqs.push({
    q: { zh: '常见操作卡点？', en: 'Common setup question?' },
    a: { zh: '请按图纸检查是否完全到位。', en: 'Verify connector is fully seated.' },
  })
}

function addPrecheck(fc: any) {
  if (!fc.prechecks) fc.prechecks = []
  fc.prechecks.push({
    q: { zh: '是否已确认电源/水阀开关打开？', en: 'Power/valve switch ON?' },
    expected_answer: 'yes',
  })
}

function togglePhotoCheck(enabled: boolean) {
  if (!currentStep.value) return
  if (!enabled) {
    if (currentStep.value.photo_check) {
      currentStep.value.photo_check.enabled = false
    }
    return
  }
  const isMech = props.templateType === 'mech_v1'
  if (!currentStep.value.photo_check) {
    currentStep.value.photo_check = {
      enabled: true,
      svg_mask_type: 'tube_connector_horizontal',
      pass_ref_img_url: isMech ? '/cdn/h1_s1_pass.webp' : '/cdn/ro_s2_pass.webp',
      fail_ref_img_url: isMech ? '/cdn/h1_s1_fail.webp' : '/cdn/ro_s2_fail.webp',
      difference_highlight: {
        zh: '唯一观察点：正确=接口完全插到底锁紧；错误=留出缝隙未到位。',
        en: 'Key Check: PASS = fully seated & locked; FAIL = gap visible.',
      },
      min_confidence: 0.8,
      physical_verify_tip: {
        zh: '外观核验通过后，请通水/通电试机 10 秒确认无渗漏或松脱。',
        en: 'Test run 10s after checking alignment to confirm zero leaks.',
      },
      check_prompt: 'Verify connector alignment against PASS reference.',
    }
  } else {
    currentStep.value.photo_check.enabled = true
  }
}

function readSpareSpec(sp: any, lang: GuideEditLang): string {
  if (!sp?.spec_desc) return ''
  if (typeof sp.spec_desc === 'string') return lang === 'zh' ? sp.spec_desc : ''
  return readI18n(sp.spec_desc, lang)
}

function writeSpareSpec(sp: any, lang: GuideEditLang, val: string) {
  if (!sp.spec_desc || typeof sp.spec_desc !== 'object') {
    sp.spec_desc = { zh: typeof sp.spec_desc === 'string' ? sp.spec_desc : '', en: '' }
  }
  sp.spec_desc[lang] = val
}

function writeCustomSafetyNotice(lang: GuideEditLang, val: string) {
  props.commercialForm.safety_notice_custom[lang] = val
}

const PRESET_TEXTS: Record<'water' | 'mech' | 'general', string> = {
  water: '拆装水路接口与更换滤芯前请务必先断电、关紧进水角阀，防止带压喷水或漏电风险。',
  mech: '拆装油路/管线前请务必先断电停机待机身冷却，严禁私自拆解锂电池或改装强电电路。',
  general: '拆装设备接口或日常保养前请务必先断开电源与相关阀门，遇强电异常请立即停机。',
}

const previewNoticeText = computed(() => {
  if (props.commercialForm.safety_notice_preset === 'custom') {
    return (
      readI18n(props.commercialForm.safety_notice_custom, props.editLang) ||
      props.commercialForm.safety_notice_custom.zh ||
      '请按官方规范操作，拆装前务必断电。'
    )
  }
  return PRESET_TEXTS[props.commercialForm.safety_notice_preset] || PRESET_TEXTS.general
})

function resetDefaultCommitments() {
  const isMech = props.templateType === 'mech_v1'
  props.commercialForm.service_commitments = [
    {
      title: { zh: '小件损坏免费直补', en: 'Free Small-Part Replacement' },
      desc: {
        zh: '开箱少件或运输小件破损，拍照生成口令即可免费补寄，免寄整机。',
        en: 'Missing or damaged small parts are dispatched free with a photo code — no full return.',
      },
    },
    {
      title: { zh: '免拆整机退换指导', en: 'No-Return Troubleshooting First' },
      desc: {
        zh: isMech
          ? '优先提供油路/电路自查与图文复位方案，减少不必要拆卸与退换耗时。'
          : '优先提供水路自查与图文复位方案，减少不必要的拆装与退换耗时。',
        en: 'Step-by-step checks and visual resets help resolve issues without repacking the unit.',
      },
    },
    {
      title: { zh: '官方质保支持', en: 'Official Warranty Support' },
      desc: {
        zh: '机身专属二维码通道长期有效，随时查阅安装指南与售后技术支持。',
        en: 'Your unit QR support channel remains accessible for setup, care, and technical help.',
      },
    },
  ]
  message.success('已恢复品类默认服务保障模板，请点击顶部「保存草稿」生效')
}

function addUnboxingItem() {
  if (!props.content.unboxing_items) props.content.unboxing_items = []
  props.content.unboxing_items.push({
    id: `ub_${Date.now()}`,
    name: { zh: '小配件 ×1', en: 'Accessory ×1' },
    thumb_url: props.templateType === 'mech_v1' ? '/cdn/part_clamp.webp' : '/cdn/part_clip.webp',
    spare_sku: props.commercialForm.spares?.[0]?.sku || null,
  })
}

function validateImageFile(file: File): boolean {
  if (!file.type.startsWith('image/')) {
    message.warning('仅支持 JPG / PNG / WebP / HEIC 图片格式')
    return false
  }
  if (file.size > MAX_IMAGE_BYTES) {
    message.warning('图片大小不能超过 2MB，请压缩后重新上传')
    return false
  }
  return true
}

async function onUploadStepPoster(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  const targetStep = currentStep.value
  if (!file || !targetStep) return
  if (!validateImageFile(file)) return
  uploadingSlot.value = 'poster'
  try {
    const res = await apiUploadMedia(file)
    targetStep.poster_url = res.url
    message.success('图纸上传成功')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '上传失败')
  } finally {
    uploadingSlot.value = ''
  }
}

async function onUploadStepVideo(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  const targetStep = currentStep.value
  if (!file || !targetStep) return
  const lower = file.name.toLowerCase()
  const okExt = lower.endsWith('.mp4') || lower.endsWith('.mov') || lower.endsWith('.webm')
  if (!okExt) {
    message.warning('仅支持 .mp4 / .mov / .webm 扩展名短片')
    return
  }
  if (file.size > MAX_VIDEO_BYTES) {
    message.warning('微视频体积不能超过 15MB')
    return
  }
  uploadingVideo.value = true
  try {
    const res = await apiUploadVideo(file)
    targetStep.video_url = res.url
    if (res.transcoded) {
      message.success('短片已转码适配安卓/iOS 并绑定本步')
    } else {
      message.warning(res.note || '当前环境未安装转码器，已直存原 MP4（请确认 H.264 编码）')
    }
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '视频上传失败')
  } finally {
    uploadingVideo.value = false
  }
}

async function onUploadRefPhoto(e: Event, kind: 'pass' | 'fail') {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  const targetPhotoCheck = currentStep.value?.photo_check
  if (!file || !targetPhotoCheck) return
  if (!validateImageFile(file)) return
  uploadingSlot.value = kind
  try {
    const res = await apiUploadMedia(file)
    if (kind === 'pass') targetPhotoCheck.pass_ref_img_url = res.url
    else targetPhotoCheck.fail_ref_img_url = res.url
    message.success(`${kind === 'pass' ? '正确' : '错误'}示例图上传成功`)
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '上传失败')
  } finally {
    uploadingSlot.value = ''
  }
}

async function onUploadSpareImage(sp: any, e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  if (!file || !sp) return
  if (!validateImageFile(file)) return
  uploadingSlot.value = 'spare'
  try {
    const res = await apiUploadMedia(file)
    sp.image_url = res.url
    message.success('配件图片已上传')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '图片上传失败')
  } finally {
    uploadingSlot.value = ''
  }
}

async function onUploadUnboxingThumb(e: Event, idx: number) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = ''
  const item = props.content.unboxing_items?.[idx]
  if (!file || !item) return
  if (!validateImageFile(file)) return
  uploadingSlot.value = `unboxing_${idx}`
  try {
    const res = await apiUploadMedia(file)
    item.thumb_url = res.url
    message.success('配件图上传成功')
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '上传失败')
  } finally {
    uploadingSlot.value = ''
  }
}
</script>
