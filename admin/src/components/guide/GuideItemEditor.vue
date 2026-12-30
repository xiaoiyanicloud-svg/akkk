<template>
  <section class="flex-1 min-w-0 max-w-full h-full min-h-0 flex flex-col bg-[var(--ak-surface-canvas)] overflow-x-hidden">
    <!-- Minimal Desktop Sub-Header (Hidden on < 768px because Toolbar Row 2 already handles lang/item/delete cleanly) -->
    <div class="hidden md:flex h-11 shrink-0 bg-white border-b border-[#ECEEF2] px-4 sm:px-5 items-center justify-between gap-2">
      <span class="text-xs font-semibold text-[#86909C] ak-num">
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

    <!-- Independent Scrollable Editor Body (Flat Card Layering) -->
    <div ref="editorScrollRef" class="flex-1 min-h-0 w-full overflow-y-auto overflow-x-hidden ak-scroll p-3 min-[600px]:p-5">
      <div class="mx-auto w-full max-w-[760px] min-w-0 space-y-2.5 min-[600px]:space-y-3.5">
        <!-- ==================== 1. STEP EDITOR (FLAT CARDS + PROGRESSIVE DISCLOSURE) ==================== -->
        <template v-if="selection.kind === 'step'">
          <div v-if="!currentStep" class="bg-white rounded-[12px] border border-[#ECEEF2] p-6 min-[600px]:p-8 text-center space-y-3">
            <p class="text-[13px] text-[#86909C] m-0">此批次还没有{{ selection.emptyScene === 'daily_operation' ? '保养' : '安装' }}步骤</p>
            <button
              type="button"
              @click="$emit('add-step', selection.emptyScene || 'unboxing_install')"
              class="h-9 px-3.5 rounded-[8px] bg-[#111827] text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
            >
              <Plus class="w-3.5 h-3.5" />
              <span>新增步骤</span>
            </button>
          </div>

          <template v-else>
            <!-- Card 1: Core Step Copy (2-Row Wrapping Textareas + Clean Pitfall Note) -->
            <div class="bg-white rounded-[12px] border border-[#ECEEF2] p-3.5 min-[600px]:p-5 space-y-3.5">
              <!-- 1. Step Title (2-row wrapping textarea) -->
              <div>
                <div class="flex items-center justify-between gap-2 mb-1.5">
                  <label class="block text-xs font-medium text-[#4E5969]">
                    步骤标题
                  </label>

                  <div class="flex items-center gap-1.5">
                    <button
                      v-if="editLang === 'en'"
                      type="button"
                      :disabled="aiBusy === 'step_translate'"
                      @click="translateFields('step')"
                      class="h-7 px-2 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
                    >
                      <Loader2 v-if="aiBusy === 'step_translate'" class="w-3 h-3 animate-spin" />
                      <Sparkles v-else class="w-3 h-3" />
                      <span>AI 译为英文</span>
                    </button>
                  </div>
                </div>
                <textarea
                  :value="readI18n(currentStep.title, editLang)"
                  @input="writeI18n(currentStep, 'title', editLang, ($event.target as HTMLTextAreaElement).value)"
                  rows="2"
                  :placeholder="editLang === 'zh' ? '输入这一步要做的核心动作' : 'Step title'"
                  class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] font-semibold text-[#1D2129] placeholder:font-normal placeholder:text-[#86909C] focus:outline-none resize-none transition"
                />
                <p
                  v-if="editLang === 'en' && currentStep.title?.zh"
                  class="text-[11px] text-[#86909C] mt-1 mb-0 truncate"
                >
                  中文参考：{{ currentStep.title.zh }}
                </p>
              </div>

              <!-- 2. Instruction (Clean multi-line textarea + Compact AI Polish + Undo) -->
              <div>
                <div class="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                  <label class="block text-xs font-medium text-[#4E5969]">
                    操作说明
                  </label>

                  <div v-if="editLang === 'zh'" class="flex items-center gap-1.5">
                    <button
                      type="button"
                      :disabled="aiBusy === 'step_simplify'"
                      @click="simplifyCurrentStep"
                      class="h-7 px-2.5 rounded-[8px] border border-[#BFDBFE] bg-[#EFF6FF]/70 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-semibold inline-flex items-center gap-1 transition cursor-pointer"
                    >
                      <Loader2 v-if="aiBusy === 'step_simplify'" class="w-3 h-3 animate-spin" />
                      <Sparkles v-else class="w-3 h-3" />
                      <span>{{ aiBusy === 'step_simplify' ? '润色中...' : 'AI 润色' }}</span>
                    </button>

                    <button
                      v-if="stepUndoSnapshot"
                      type="button"
                      @click="undoStepSimplify"
                      class="h-7 px-2 rounded-[8px] border border-[#E5E6EB] bg-white hover:bg-[#F7F8FA] text-[#4E5969] hover:text-[#1D2129] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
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
                  class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
                />
                <p
                  v-if="editLang === 'en' && currentStep.instruction?.zh"
                  class="text-[11px] text-[#86909C] mt-1 mb-0 line-clamp-1"
                >
                  中文参考：{{ currentStep.instruction.zh }}
                </p>
              </div>

              <!-- 3. Pitfall Tip (Always readable 2-row wrapping textarea, emoji stripped cleanly) -->
              <div>
                <div class="flex items-center justify-between gap-2 mb-1.5">
                  <label class="flex items-center gap-1.5 text-xs font-medium text-[#4E5969]">
                    <AlertTriangle class="w-3.5 h-3.5 text-[#D97706] shrink-0" />
                    <span>避坑提醒（{{ langLabel }} · 选填）</span>
                  </label>
                </div>
                <textarea
                  :value="cleanDecorativeEmoji(readI18n(currentStep.pitfall_tip, editLang))"
                  @input="onInputPitfall(($event.target as HTMLTextAreaElement).value)"
                  rows="2"
                  :placeholder="editLang === 'zh' ? '买家最容易漏看的关键动作或安全警示' : 'Key safety or fitment pitfall note'"
                  class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
                />
                <p
                  v-if="editLang === 'en' && currentStep.pitfall_tip?.zh"
                  class="text-[11px] text-[#86909C] mt-1 mb-0 truncate"
                >
                  中文参考：{{ cleanDecorativeEmoji(currentStep.pitfall_tip.zh) }}
                </p>
              </div>
            </div>

            <div v-if="polishPreview" class="bg-white rounded-xl border border-[#EAECF0] p-3.5 min-[600px]:p-5 space-y-3">
              <h2 class="text-sm font-semibold text-[#111827] m-0">AI 润色预览</h2>
              <div v-for="field in polishFields" :key="field.key">
                <template v-if="polishPreview.before[field.key] !== polishPreview.after[field.key]">
                  <h3 class="text-xs font-semibold text-[#111827] m-0 mb-1.5">{{ field.label }}</h3>
                  <div class="grid grid-cols-1 min-[900px]:grid-cols-2 gap-2 text-xs">
                    <div class="min-w-0 rounded-md bg-[#F5F6F8] p-2">
                      <span class="font-medium text-[#6B7280]">原文</span>
                      <p class="whitespace-pre-wrap break-words mt-1 mb-0">{{ polishPreview.before[field.key] || '空' }}</p>
                    </div>
                    <div class="min-w-0 rounded-md bg-[#EFF6FF] p-2">
                      <span class="font-medium text-[#2563EB]">建议</span>
                      <p class="whitespace-pre-wrap break-words mt-1 mb-0">{{ polishPreview.after[field.key] || '清空' }}</p>
                    </div>
                  </div>
                </template>
              </div>
              <div class="flex justify-end gap-2">
                <button type="button" class="h-8 px-3 rounded-lg border border-[#EAECF0] text-xs cursor-pointer" @click="polishPreview = null">取消</button>
                <button type="button" class="h-8 px-3 rounded-lg bg-[#111827] text-white text-xs cursor-pointer" @click="applyStepPolish">应用到草稿</button>
              </div>
            </div>

            <details class="group bg-white rounded-xl border border-[#EAECF0]">
              <summary class="flex items-center gap-2 px-3.5 py-3 min-[600px]:px-5 cursor-pointer list-none [&::-webkit-details-marker]:hidden">
                <ChevronRight class="w-4 h-4 shrink-0 text-[#6B7280] group-open:rotate-90" />
                <span class="text-xs font-semibold text-[#111827] shrink-0">图文与视频</span>
                <span class="ml-auto min-w-0 truncate text-right text-[11px] text-[#6B7280]">{{ [currentStep.poster_url && '图解', currentStep.video_url && '视频'].filter(Boolean).join(' · ') || '未添加' }}</span>
              </summary>
              <div class="border-t border-[#EAECF0] px-3.5 py-3 min-[600px]:p-5 space-y-3.5">
                <StepHotspotEditor
                  :poster-url="currentStep.poster_url || ''"
                  :hotspots="currentStep.hotspots || []"
                  :edit-lang="editLang"
                  :uploading="uploadingSlot === 'poster'"
                  @upload-poster="onUploadStepPoster"
                  @clear-poster="replacePoster(currentStep, '')"
                  @update:hotspots="currentStep.hotspots = $event"
                />
                <!-- Micro-Video Compact Section -->
                <div class="pt-3 border-t border-[#F2F3F5] space-y-2">
                  <div class="flex items-center justify-between gap-2">
                    <span class="text-[12.5px] font-semibold text-[#1D2129]">微视频 · 最大 15 MiB</span>
                    <label
                      class="h-7 px-2.5 rounded-[6px] bg-[#111827] hover:bg-[#1F2937] text-white text-[11px] font-medium inline-flex items-center gap-1 cursor-pointer transition shrink-0"
                      :class="{ 'opacity-60 pointer-events-none': uploadingVideo }"
                    >
                      <Loader2 v-if="uploadingVideo" class="w-3 h-3 animate-spin" />
                      <Upload v-else class="w-3 h-3" />
                      <span>{{ uploadingVideo ? '上传中...' : '上传短片' }}</span>
                      <input
                        type="file"
                        accept="video/mp4,video/quicktime,video/webm,.mp4,.mov,.webm"
                        class="hidden"
                        :disabled="uploadingVideo"
                        @change="onUploadStepVideo"
                      />
                    </label>
                  </div>

                  <input
                    v-model="currentStep.video_url"
                    type="text"
                    placeholder="或粘贴 MP4 直链"
                    class="w-full h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[13px] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none transition"
                  />

                  <div
                    v-if="currentStep.video_url"
                    class="relative aspect-video w-full rounded-[8px] overflow-hidden border border-[#E5E6EB] bg-black"
                  >
                    <video
                      v-owner-media="currentStep.video_url"
                      controls
                      muted
                      loop
                      playsinline
                      class="w-full h-full object-contain"
                    />
                    <button
                      type="button"
                      aria-label="清除视频"
                      class="absolute top-1.5 right-1.5 z-10 w-6 h-6 rounded-full bg-black/60 hover:bg-black/80 text-white flex items-center justify-center cursor-pointer"
                      @click="currentStep.video_url = null"
                    >
                      <X class="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            </details>

            <details ref="photoCheckDetailsRef" class="group bg-white rounded-xl border border-[#EAECF0]">
              <summary class="flex items-center gap-2 px-3.5 py-3 min-[600px]:px-5 cursor-pointer list-none [&::-webkit-details-marker]:hidden">
                <ChevronRight class="w-4 h-4 shrink-0 text-[#6B7280] group-open:rotate-90" />
                <span class="text-xs font-semibold text-[#111827] shrink-0">拍照核验</span>
                <span class="ml-auto min-w-0 truncate text-right text-[11px] text-[#6B7280]">{{ currentStep.photo_check?.enabled ? (currentStep.photo_check.pass_ref_img_url && currentStep.photo_check.fail_ref_img_url ? '已添加正误对照图' : '已开启 · 待补对照图') : '未开启' }}</span>
              </summary>
              <div class="border-t border-[#EAECF0] px-3.5 py-3 min-[600px]:p-5 space-y-3.5">
                <!-- Photo Check Config (iOS Switch + 2-Row Textareas + 2-Col Visual Grid) -->
                <div
                  ref="photoCheckCardRef"
                  class="pt-3 border-t border-[#F2F3F5] space-y-3 rounded-[8px] transition-all"
                  :class="pulsingSection === 'photo_check' ? 'ring-2 ring-[#2563EB]/25 bg-[#EFF6FF]/20 p-2 -mx-2' : ''"
                >
                  <div class="flex items-center justify-between gap-3">
                    <div class="min-w-0">
                      <div class="text-[13px] font-semibold text-[#1D2129]">开启「拍照核验接口」对比卡片</div>
                      <div class="text-[11px] text-[#86909C] mt-0.5">
                        {{ currentStep.photo_check?.enabled ? '已启用 · 引导买家拍照比对接口' : '未启用 · 开启正误实拍核验' }}
                      </div>
                    </div>
                    <button
                      type="button"
                      role="switch"
                      aria-label="开启拍照核验接口对比卡片"
                      :aria-checked="Boolean(currentStep.photo_check?.enabled)"
                      class="relative inline-flex items-center w-10 h-[22px] rounded-full transition-colors cursor-pointer shrink-0 p-0.5"
                      :class="currentStep.photo_check?.enabled ? 'bg-[#111827]' : 'bg-[#D1D5DB]'"
                      @click="togglePhotoCheck(!currentStep.photo_check?.enabled)"
                    >
                      <span
                        class="w-[18px] h-[18px] bg-white rounded-full shadow-xs transition-transform"
                        :class="currentStep.photo_check?.enabled ? 'translate-x-[18px]' : 'translate-x-0'"
                      />
                    </button>
                  </div>

                  <template v-if="currentStep.photo_check?.enabled">
                    <div class="space-y-2.5">
                      <div>
                        <label class="block text-xs font-medium text-[#4E5969] mb-1">
                          正误核心差异观察锚点（{{ langLabel }}）
                        </label>
                        <textarea
                          :value="readI18n(currentStep.photo_check.difference_highlight, editLang)"
                          @input="writeI18n(currentStep.photo_check, 'difference_highlight', editLang, ($event.target as HTMLTextAreaElement).value)"
                          rows="2"
                          :placeholder="editLang === 'zh' ? '如：正确=白管完全盖住卡环；错误=露出缝隙' : 'PASS = fully seated; FAIL = gap visible'"
                          class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
                        />
                      </div>
                      <div>
                        <label class="block text-xs font-medium text-[#4E5969] mb-1">
                          物理通水/通电复核提醒（{{ langLabel }} · 选填）
                        </label>
                        <textarea
                          :value="cleanDecorativeEmoji(readI18n(currentStep.photo_check.physical_verify_tip, editLang))"
                          @input="onInputPhysicalTip(($event.target as HTMLTextAreaElement).value)"
                          rows="2"
                          :placeholder="editLang === 'zh' ? '如：请通水观察接口 10 秒确认无渗滴' : 'Test run 10s to verify zero leaks'"
                          class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
                        />
                      </div>
                    </div>

                    <!-- Side-by-Side 2-Col Visual Upload Grid -->
                    <div class="grid grid-cols-2 gap-2.5">
                      <!-- Pass Example Cell -->
                      <div class="relative aspect-[16/10] rounded-[10px] overflow-hidden border border-[#E5E6EB] bg-[#14171F]">
                        <label
                          class="block w-full h-full cursor-pointer"
                          :class="{ 'opacity-60 pointer-events-none': uploadingSlot === 'pass' }"
                        >
                          <img
                            v-if="currentStep.photo_check.pass_ref_img_url"
                            v-owner-media="currentStep.photo_check.pass_ref_img_url"
                            alt="正确标样"
                            class="w-full h-full object-cover"
                          />
                          <div v-else class="w-full h-full flex flex-col items-center justify-center text-white/50 gap-1 pb-4">
                            <Upload class="w-4 h-4" />
                            <span class="text-[11px]">暂无图</span>
                          </div>
                          <input type="file" accept="image/*" class="hidden" :disabled="uploadingSlot === 'pass'" @change="onUploadRefPhoto($event, 'pass')" />
                        </label>

                        <span class="pointer-events-none absolute top-1.5 left-1.5 z-10 px-1.5 py-0.5 rounded-[5px] bg-[#059669]/85 backdrop-blur-xs text-white text-[10px] font-semibold leading-none">
                          ✓ 正确示例
                        </span>

                        <button
                          v-if="currentStep.photo_check.pass_ref_img_url"
                          type="button"
                          aria-label="清除正确示例图"
                          class="absolute top-1.5 right-1.5 z-20 w-6 h-6 rounded-full bg-black/60 hover:bg-black/80 text-white flex items-center justify-center cursor-pointer"
                          @click.stop.prevent="currentStep.photo_check.pass_ref_img_url = ''"
                        >
                          <X class="w-3.5 h-3.5" />
                        </button>

                        <span class="pointer-events-none absolute inset-x-0 bottom-0 z-10 h-6 bg-black/55 backdrop-blur-xs text-white/95 text-[11px] font-medium flex items-center justify-center">
                          {{ uploadingSlot === 'pass' ? '上传中...' : (currentStep.photo_check.pass_ref_img_url ? '点击替换' : '点击上传') }}
                        </span>
                      </div>

                      <!-- Fail Example Cell -->
                      <div class="relative aspect-[16/10] rounded-[10px] overflow-hidden border border-[#E5E6EB] bg-[#14171F]">
                        <label
                          class="block w-full h-full cursor-pointer"
                          :class="{ 'opacity-60 pointer-events-none': uploadingSlot === 'fail' }"
                        >
                          <img
                            v-if="currentStep.photo_check.fail_ref_img_url"
                            v-owner-media="currentStep.photo_check.fail_ref_img_url"
                            alt="错误标样"
                            class="w-full h-full object-cover"
                          />
                          <div v-else class="w-full h-full flex flex-col items-center justify-center text-white/50 gap-1 pb-4">
                            <Upload class="w-4 h-4" />
                            <span class="text-[11px]">暂无图</span>
                          </div>
                          <input type="file" accept="image/*" class="hidden" :disabled="uploadingSlot === 'fail'" @change="onUploadRefPhoto($event, 'fail')" />
                        </label>

                        <span class="pointer-events-none absolute top-1.5 left-1.5 z-10 px-1.5 py-0.5 rounded-[5px] bg-[#DC2626]/85 backdrop-blur-xs text-white text-[10px] font-semibold leading-none">
                          × 常见错误
                        </span>

                        <button
                          v-if="currentStep.photo_check.fail_ref_img_url"
                          type="button"
                          aria-label="清除常见错误图"
                          class="absolute top-1.5 right-1.5 z-20 w-6 h-6 rounded-full bg-black/60 hover:bg-black/80 text-white flex items-center justify-center cursor-pointer"
                          @click.stop.prevent="currentStep.photo_check.fail_ref_img_url = ''"
                        >
                          <X class="w-3.5 h-3.5" />
                        </button>

                        <span class="pointer-events-none absolute inset-x-0 bottom-0 z-10 h-6 bg-black/55 backdrop-blur-xs text-white/95 text-[11px] font-medium flex items-center justify-center">
                          {{ uploadingSlot === 'fail' ? '上传中...' : (currentStep.photo_check.fail_ref_img_url ? '点击替换' : '点击上传') }}
                        </span>
                      </div>
                    </div>
                  </template>
                </div>
              </div>
            </details>

            <details class="group bg-white rounded-xl border border-[#EAECF0]">
              <summary class="flex items-center gap-2 px-3.5 py-3 min-[600px]:px-5 cursor-pointer list-none [&::-webkit-details-marker]:hidden">
                <ChevronRight class="w-4 h-4 shrink-0 text-[#6B7280] group-open:rotate-90" />
                <span class="text-xs font-semibold text-[#111827] shrink-0">常见问题</span>
                <span class="ml-auto min-w-0 truncate text-right text-[11px] text-[#6B7280]">{{ (currentStep.quick_faqs?.length || 0) + ' 条' }}</span>
              </summary>
              <div class="border-t border-[#EAECF0] px-3.5 py-3 min-[600px]:p-5 space-y-3.5">
                <!-- Quick FAQ Chips -->
                <div class="pt-3 border-t border-[#F2F3F5] space-y-2.5">
                  <div class="flex items-center justify-between">
                    <span class="text-[12.5px] font-semibold text-[#1D2129]">
                      步内常见问答胶囊（{{ currentStep.quick_faqs?.length || 0 }}）
                    </span>
                    <button
                      type="button"
                      @click="addQuickFaq"
                      class="h-7 px-2.5 rounded-[6px] border border-[#E5E6EB] bg-[#F7F8FA] hover:bg-white text-xs font-medium text-[#1D2129] inline-flex items-center gap-1 cursor-pointer"
                    >
                      <Plus class="w-3.5 h-3.5" />
                      <span>添加问答</span>
                    </button>
                  </div>

                  <div v-if="!(currentStep.quick_faqs || []).length" class="text-xs text-[#86909C]">
                    暂无步内问答胶囊
                  </div>

                  <div
                    v-for="(fq, fIdx) in currentStep.quick_faqs || []"
                    :key="fIdx"
                    class="pt-2.5 border-t border-[#F2F3F5] space-y-2"
                  >
                    <div class="flex items-start gap-2">
                      <textarea
                        :value="readI18n(fq.q, editLang)"
                        @input="writeI18n(fq, 'q', editLang, ($event.target as HTMLTextAreaElement).value)"
                        rows="2"
                        :placeholder="editLang === 'zh' ? '买家常见问题' : 'Buyer question'"
                        class="flex-1 text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
                      />
                      <button
                        type="button"
                        @click="currentStep.quick_faqs.splice(fIdx, 1)"
                        class="h-8 px-2 text-xs text-[#B91C1C] hover:bg-[#FEF2F2] rounded-[6px] cursor-pointer shrink-0 mt-1"
                      >
                        移除
                      </button>
                    </div>
                    <textarea
                      :value="readI18n(fq.a, editLang)"
                      @input="writeI18n(fq, 'a', editLang, ($event.target as HTMLTextAreaElement).value)"
                      rows="2"
                      :placeholder="editLang === 'zh' ? '秒回精准解答' : 'Direct answer'"
                      class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
                    />
                  </div>
                </div>
              </div>
            </details>

            <details class="group bg-white rounded-xl border border-[#EAECF0]">
              <summary class="flex items-center gap-2 px-3.5 py-3 min-[600px]:px-5 cursor-pointer list-none [&::-webkit-details-marker]:hidden">
                <ChevronRight class="w-4 h-4 shrink-0 text-[#6B7280] group-open:rotate-90" />
                <span class="text-xs font-semibold text-[#111827] shrink-0">适用规格与排障关联</span>
                <span class="ml-auto min-w-0 truncate text-right text-[11px] text-[#6B7280]">{{ stepAdvancedSummary }}</span>
              </summary>
              <div class="border-t border-[#EAECF0] px-3.5 py-3 min-[600px]:p-5 space-y-3.5">
                <fieldset v-if="content.spec_options?.length > 1" class="min-w-0 border-0 p-0 m-0">
                  <legend class="text-xs font-medium text-[#4E5969] mb-1.5">适用规格</legend>
                  <div class="flex flex-wrap gap-x-4 gap-y-2">
                    <label v-for="spec in content.spec_options" :key="spec.key" class="inline-flex items-center gap-2 text-xs">
                      <input
                        type="checkbox"
                        class="accent-[#111827]"
                        :checked="selectedSpecKeys.includes(spec.key)"
                        :disabled="selectedSpecKeys.length === 1 && selectedSpecKeys.includes(spec.key)"
                        @change="toggleStepSpec(spec.key)"
                      />
                      {{ readI18n(spec.label, editLang) || readI18n(spec.label, 'zh') || spec.key }}
                    </label>
                  </div>
                </fieldset>
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <div>
                    <label class="block text-xs font-medium text-[#4E5969] mb-1">归属场景</label>
                    <div class="inline-flex w-full h-10 min-[600px]:h-9 bg-[#F4F5F7] p-0.5 rounded-[8px] border border-[#E5E6EB]">
                      <button
                        type="button"
                        @click="currentStep.scene = 'unboxing_install'"
                        class="flex-1 h-full rounded-[6px] text-xs font-medium transition cursor-pointer"
                        :class="
                          currentStep.scene === 'unboxing_install'
                            ? 'bg-white text-[#1D2129] font-semibold border border-[#ECEEF2]'
                            : 'text-[#86909C]'
                        "
                      >
                        开箱安装
                      </button>
                      <button
                        type="button"
                        @click="currentStep.scene = 'daily_operation'"
                        class="flex-1 h-full rounded-[6px] text-xs font-medium transition cursor-pointer"
                        :class="
                          currentStep.scene === 'daily_operation'
                            ? 'bg-white text-[#1D2129] font-semibold border border-[#ECEEF2]'
                            : 'text-[#86909C]'
                        "
                      >
                        日常保养
                      </button>
                    </div>
                  </div>

                  <div>
                    <label class="block text-xs font-medium text-[#4E5969] mb-1">预计耗时（分钟）</label>
                    <input
                      v-model.number="currentStep.estimated_mins"
                      type="number"
                      min="1"
                      max="120"
                      placeholder="2"
                      class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white text-[13.5px] min-[600px]:text-[13px] text-[#1D2129] ak-num focus:outline-none focus:border-[#111827] transition"
                    />
                  </div>
                </div>

                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <div>
                    <label class="block text-xs font-medium text-[#4E5969] mb-1">关联报错卡（点异常直达）</label>
                    <div class="relative flex items-center w-full h-10 min-[600px]:h-9 rounded-[8px] border border-[#E5E6EB] bg-white focus-within:border-[#111827] transition">
                      <span class="flex-1 min-w-0 truncate whitespace-nowrap pl-3 pr-8 text-[13.5px] min-[600px]:text-[13px] font-medium text-[#1D2129] pointer-events-none select-none">
                        {{ linkedFaultLabel }}
                      </span>
                      <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
                      <select
                        v-model="linkedFaultId"
                        aria-label="关联报错卡"
                        class="ak-select appearance-none absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                      >
                        <option value="">不关联</option>
                        <option v-for="fc in content.fault_cards || []" :key="fc.fault_id" :value="fc.fault_id">
                          {{ fc.error_code }} · {{ fc.symptom_title?.zh || fc.symptom_title?.en || fc.fault_id }}
                        </option>
                      </select>
                    </div>
                  </div>
                </div>
              </div>
            </details>
          </template>
        </template>

        <!-- ==================== 2. FAULT CARD EDITOR (CONTENT-FIRST) ==================== -->
        <template v-else-if="selection.kind === 'fault'">
          <div v-if="!currentFault" class="bg-white rounded-[12px] border border-[#ECEEF2] p-6 min-[600px]:p-8 text-center space-y-3">
            <p class="text-[13px] text-[#86909C] m-0">当前未选中故障排查卡，可新增一条高频假故障排查卡</p>
            <button
              type="button"
              @click="$emit('add-fault')"
              class="h-9 px-3.5 rounded-[8px] bg-[#111827] text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
            >
              <Plus class="w-3.5 h-3.5" />
              <span>新增排查卡</span>
            </button>
          </div>

          <template v-else>
            <!-- Primary Content Card -->
            <div class="bg-white rounded-[12px] border border-[#ECEEF2] p-3.5 min-[600px]:p-5 space-y-3.5">
              <div>
                <div class="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                  <label class="block text-xs font-medium text-[#4E5969]">
                    故障现象标题（{{ langLabel }}）
                  </label>

                  <div class="flex items-center gap-1.5">
                    <button
                      type="button"
                      :disabled="aiBusy === 'fault_generate'"
                      @click="reviewFaultSuggestions"
                      class="h-7 px-2 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
                    >
                      <Loader2 v-if="aiBusy === 'fault_generate'" class="w-3 h-3 animate-spin" />
                      <Sparkles v-else class="w-3 h-3" />
                      <span>{{ aiBusy === 'fault_generate' ? '生成中...' : '核对排查建议' }}</span>
                    </button>

                    <button
                      v-if="editLang === 'en'"
                      type="button"
                      :disabled="aiBusy === 'fault_translate'"
                      @click="translateFields('fault')"
                      class="h-7 px-2 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
                    >
                      <Loader2 v-if="aiBusy === 'fault_translate'" class="w-3 h-3 animate-spin" />
                      <Sparkles v-else class="w-3 h-3" />
                      <span>预览英文翻译</span>
                    </button>
                  </div>
                </div>
                <textarea
                  :value="readI18n(currentFault.symptom_title, editLang)"
                  @input="writeI18n(currentFault, 'symptom_title', editLang, ($event.target as HTMLTextAreaElement).value)"
                  rows="2"
                  :placeholder="editLang === 'zh' ? '输入买家口语现象，如：通水后红灯常亮不出水' : 'e.g. Pump buzzing with no water flow'"
                  class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] font-semibold text-[#1D2129] placeholder:font-normal placeholder:text-[#86909C] focus:outline-none resize-none transition"
                />
                <p
                  v-if="editLang === 'en' && currentFault.symptom_title?.zh"
                  class="text-[11px] text-[#86909C] mt-1 mb-0 truncate"
                >
                  中文参考：{{ currentFault.symptom_title.zh }}
                </p>
              </div>

              <div>
                <label class="block text-xs font-medium text-[#4E5969] mb-1.5">
                  自排原因说明（{{ langLabel }}）
                </label>
                <textarea
                  :value="readI18n(currentFault.symptom_desc, editLang)"
                  @input="writeI18n(currentFault, 'symptom_desc', editLang, ($event.target as HTMLTextAreaElement).value)"
                  rows="2"
                  :placeholder="editLang === 'zh' ? '说明买家最常误判为坏机的原因与自排方向' : 'Explain common non-defect cause and self-check'"
                  class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
                />
                <p
                  v-if="editLang === 'en' && currentFault.symptom_desc?.zh"
                  class="text-[11px] text-[#86909C] mt-1 mb-0 truncate"
                >
                  中文参考：{{ currentFault.symptom_desc.zh }}
                </p>
              </div>

              <!-- Prechecks Checklist -->
              <div class="pt-1 space-y-2.5">
                <div class="flex items-center justify-between">
                  <span class="text-xs font-medium text-[#4E5969]">
                    前置自检勾选（{{ currentFault.prechecks?.length || 0 }}）
                  </span>
                  <button
                    type="button"
                    @click="addPrecheck(currentFault)"
                    class="h-7 px-2.5 rounded-[6px] border border-[#E5E6EB] bg-[#F7F8FA] hover:bg-white text-xs font-medium text-[#1D2129] inline-flex items-center gap-1 cursor-pointer"
                  >
                    <Plus class="w-3.5 h-3.5" />
                    <span>添加自检项</span>
                  </button>
                </div>

                <div v-if="!(currentFault.prechecks || []).length" class="text-xs text-[#86909C] py-1">
                  暂无前置自检项
                </div>

                <div
                  v-for="(pq, pqIdx) in currentFault.prechecks || []"
                  :key="pqIdx"
                  class="flex items-start gap-1.5"
                >
                  <span class="w-5 h-5 mt-2 rounded-full bg-[#F4F5F7] border border-[#E5E6EB] ak-num text-[11px] font-bold text-[#4E5969] flex items-center justify-center shrink-0">
                    {{ Number(pqIdx) + 1 }}
                  </span>
                  <textarea
                    :value="readI18n(pq.q, editLang)"
                    @input="writeI18n(pq, 'q', editLang, ($event.target as HTMLTextAreaElement).value)"
                    rows="2"
                    :placeholder="editLang === 'zh' ? '输入让买家勾选确认的排查动作' : 'Check item text'"
                    class="flex-1 text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
                  />
                  <div class="flex items-center gap-0.5 pt-1 shrink-0">
                    <button
                      type="button"
                      :disabled="Number(pqIdx) === 0"
                      title="上移"
                      class="w-7 h-8 text-[#86909C] hover:text-[#1D2129] disabled:opacity-25 rounded-[6px] flex items-center justify-center cursor-pointer shrink-0"
                      @click="swapPrecheck(currentFault, Number(pqIdx), -1)"
                    >
                      <ArrowUp class="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      :disabled="Number(pqIdx) >= (currentFault.prechecks?.length || 1) - 1"
                      title="下移"
                      class="w-7 h-8 text-[#86909C] hover:text-[#1D2129] disabled:opacity-25 rounded-[6px] flex items-center justify-center cursor-pointer shrink-0"
                      @click="swapPrecheck(currentFault, Number(pqIdx), 1)"
                    >
                      <ArrowDown class="w-3.5 h-3.5" />
                    </button>
                    <button
                      type="button"
                      @click="currentFault.prechecks.splice(pqIdx, 1)"
                      class="w-8 h-8 text-[#86909C] hover:text-[#B91C1C] hover:bg-[#FEF2F2] rounded-[6px] flex items-center justify-center cursor-pointer shrink-0"
                      title="移除"
                    >
                      <Trash2 class="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            </div>

            <!-- Collapsible Advanced Settings (Flat Container) -->
            <div class="bg-white rounded-[12px] border border-[#ECEEF2] overflow-hidden">
              <button
                type="button"
                @click="advancedOpen = !advancedOpen"
                class="w-full px-3.5 min-[600px]:px-5 py-3 flex items-center justify-between gap-3 text-left hover:bg-[#F7F8FA] transition cursor-pointer"
              >
                <div class="flex items-center gap-2 min-w-0">
                  <ChevronRight
                    class="w-4 h-4 text-[#86909C] shrink-0 transition-transform duration-150"
                    :class="advancedOpen ? 'rotate-90 text-[#1D2129]' : ''"
                  />
                  <span class="text-xs font-semibold text-[#1D2129] shrink-0">报错码与处理关联</span>
                  <span class="text-[11px] text-[#86909C] truncate">{{ faultAdvancedSummary }}</span>
                </div>
                <span class="text-[11px] font-medium text-[#2563EB] shrink-0">
                  {{ advancedOpen ? '收起' : '展开' }}
                </span>
              </button>

              <div v-if="advancedOpen" class="px-3.5 pb-3.5 pt-3 min-[600px]:px-5 min-[600px]:pb-5 border-t border-[#ECEEF2] space-y-3 bg-white">
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <div>
                    <label class="block text-xs font-medium text-[#4E5969] mb-1">报错码</label>
                    <input
                      v-model="currentFault.error_code"
                      type="text"
                      placeholder="如：AIR-01 / E08"
                      class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white ak-num text-[13.5px] min-[600px]:text-[13px] font-bold text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
                    />
                  </div>
                  <div>
                    <label class="block text-xs font-medium text-[#4E5969] mb-1">指示灯闪灯状态</label>
                    <div class="flex items-center gap-2">
                      <span
                        class="w-3 h-3 rounded-full shrink-0 border border-black/10"
                        :class="ledDotClass(currentFault.led_anim_type)"
                      />
                      <div class="relative flex-1 min-w-0 flex items-center h-10 min-[600px]:h-9 rounded-[8px] border border-[#E5E6EB] bg-white focus-within:border-[#111827] transition">
                        <span class="flex-1 min-w-0 truncate whitespace-nowrap pl-3 pr-8 text-[13.5px] min-[600px]:text-[13px] font-medium text-[#1D2129] pointer-events-none select-none">
                          {{ ledAnimLabel }}
                        </span>
                        <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
                        <select
                          v-model="currentFault.led_anim_type"
                          aria-label="指示灯闪灯状态"
                          class="ak-select appearance-none absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                        >
                          <option v-for="opt in ledOptions" :key="opt.value" :value="opt.value">{{ opt.label }}</option>
                        </select>
                      </div>
                    </div>
                  </div>
                </div>

                <div
                  ref="faultLinksBoxRef"
                  class="space-y-3 pt-3 border-t border-[#F2F3F5] rounded-[8px] transition-all"
                  :class="pulsingSection === 'fault_links' ? 'ring-2 ring-[#2563EB]/25 bg-[#EFF6FF]/20 p-2 -mx-2' : ''"
                >
                  <div>
                    <label class="block text-xs font-medium text-[#4E5969] mb-1.5">
                      关联修复图解步骤（可多选 · {{ currentFault.fix_steps_ref?.length || 0 }} 个）
                    </label>
                    <div class="grid grid-cols-1 sm:grid-cols-2 gap-1.5 max-h-40 overflow-y-auto ak-scroll p-2 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA]">
                      <label
                        v-for="(st, sIdx) in content.steps || []"
                        :key="st.step_id"
                        class="flex items-center gap-2 px-2 py-1.5 rounded-[6px] hover:bg-white text-xs text-[#1D2129] cursor-pointer select-none"
                      >
                        <input
                          type="checkbox"
                          :checked="(currentFault.fix_steps_ref || []).includes(st.step_id)"
                          class="sr-only"
                          @change="toggleFixStepRef(currentFault, st.step_id)"
                        />
                        <span
                          class="w-4 h-4 rounded-[5px] border flex items-center justify-center shrink-0 transition-colors"
                          :class="(currentFault.fix_steps_ref || []).includes(st.step_id) ? 'bg-[#111827] border-[#111827] text-white' : 'bg-white border-[#D1D5DB] text-transparent'"
                        >
                          <Check class="w-3 h-3" :stroke-width="2.5" />
                        </span>
                        <span class="truncate">
                          步骤 {{ String(Number(sIdx) + 1).padStart(2, '0') }} · {{ st.title?.zh || st.title?.en || st.step_id }}
                        </span>
                      </label>
                    </div>
                  </div>
                  <div>
                    <label class="block text-xs font-medium text-[#4E5969] mb-1">关联补发配件 SKU</label>
                    <input
                      v-model="currentFault.fallback_spare_sku"
                      list="ak-spare-sku-list"
                      type="text"
                      placeholder="如：SP-CLIP-06"
                      class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white ak-num text-[13.5px] min-[600px]:text-[13px] text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
                    />
                  </div>
                </div>
              </div>
            </div>
          </template>
        </template>

        <!-- ==================== 3. SPARE PART EDITOR (CONTENT-FIRST) ==================== -->
        <template v-else-if="selection.kind === 'spare'">
          <div v-if="!currentSpare" class="bg-white rounded-[12px] border border-[#ECEEF2] p-6 min-[600px]:p-8 text-center space-y-3">
            <p class="text-[13px] text-[#86909C] m-0">当前未选中原厂配件或耗材</p>
            <div class="flex flex-wrap items-center justify-center gap-2">
              <button
                type="button"
                @click="$emit('add-spare')"
                class="h-9 px-3.5 rounded-[8px] bg-[#111827] text-white text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
              >
                <Plus class="w-3.5 h-3.5" />
                <span>新增配件 / 耗材</span>
              </button>
              <button
                type="button"
                :disabled="aiBusy === 'parts_recommend'"
                @click="openRecommendPartsModal"
                class="h-9 px-3.5 rounded-[8px] border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] text-[#2563EB] text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer"
              >
                <Loader2 v-if="aiBusy === 'parts_recommend'" class="w-3.5 h-3.5 animate-spin" />
                <Sparkles v-else class="w-3.5 h-3.5" />
                <span>行业配件参考</span>
              </button>
            </div>
          </div>

          <template v-else>
            <!-- Top Spare Bar with AI Recommend Trigger -->
            <div class="flex items-center justify-between gap-2 px-0.5">
              <span class="text-xs font-medium text-[#86909C] ak-num">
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
                <span>{{ aiBusy === 'parts_recommend' ? '检索推荐中...' : '行业配件参考' }}</span>
              </button>
            </div>

            <!-- Primary Card -->
            <div class="bg-white rounded-[12px] border border-[#ECEEF2] p-3.5 min-[600px]:p-5 space-y-3.5">
              <div class="flex flex-wrap sm:flex-nowrap items-start gap-3.5">
                <div class="flex flex-col items-center gap-1 shrink-0">
                  <label
                    class="w-[76px] h-[76px] rounded-[10px] border border-[#E5E6EB] bg-[#F7F8FA] overflow-hidden flex flex-col items-center justify-center cursor-pointer hover:border-[#2563EB] transition group relative"
                    :class="{ 'opacity-60 pointer-events-none': uploadingSlot === 'spare' }"
                    title="点击上传配件实拍图（≤10 MiB）"
                  >
                    <img
                      v-if="currentSpare.image_url"
                      v-owner-media="currentSpare.image_url"
                      alt=""
                      class="w-full h-full object-cover"
                    />
                    <div v-else class="flex flex-col items-center text-[#86909C] group-hover:text-[#2563EB]">
                      <Loader2 v-if="uploadingSlot === 'spare'" class="w-4 h-4 animate-spin text-[#2563EB]" />
                      <Upload v-else class="w-4 h-4" />
                      <span class="text-[10px] mt-1">{{ uploadingSlot === 'spare' ? '上传中' : '上传图片' }}</span>
                    </div>
                    <input type="file" accept="image/*" class="hidden" :disabled="uploadingSlot === 'spare'" @change="onUploadSpareImage(currentSpare, $event)" />
                  </label>
                  <button
                    v-if="currentSpare.image_url"
                    type="button"
                    class="text-[10.5px] text-[#86909C] hover:text-[#B91C1C] cursor-pointer"
                    @click="currentSpare.image_url = ''"
                  >
                    清除图片
                  </button>
                </div>

                <div class="flex-1 min-w-[200px] space-y-3">
                  <div>
                    <label class="block text-xs font-medium text-[#4E5969] mb-1">
                      配件名称（{{ langLabel }}）
                    </label>
                    <textarea
                      :value="readI18n(currentSpare.name_i18n, editLang)"
                      @input="writeI18n(currentSpare, 'name_i18n', editLang, ($event.target as HTMLTextAreaElement).value)"
                      rows="2"
                      :placeholder="editLang === 'zh' ? '如：3分蓝色C型防漏卡扣' : 'e.g. 3/8 Blue C-Clip Lock'"
                      class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] font-semibold text-[#1D2129] placeholder:font-normal placeholder:text-[#86909C] focus:outline-none resize-none transition"
                    />
                    <p
                      v-if="editLang === 'en' && currentSpare.name_i18n?.zh"
                      class="text-[11px] text-[#86909C] mt-1 mb-0 truncate"
                    >
                      中文参考：{{ currentSpare.name_i18n.zh }}
                    </p>
                  </div>

                  <div class="flex items-center justify-between gap-3">
                    <div class="min-w-0">
                      <div class="text-[13px] font-medium text-[#1D2129]">允许申请免费补件</div>
                      <div class="text-[11px] text-[#86909C] mt-0.5">
                        {{ currentSpare.allow_free_claim === true ? '已开启 · 仅在有明确售后政策时允许申请' : '已关闭 · 核对本款政策后才可开启' }}
                      </div>
                    </div>
                    <button
                      type="button"
                      role="switch"
                      aria-label="允许申请免费补件"
                      :aria-checked="currentSpare.allow_free_claim === true"
                      class="relative inline-flex items-center w-10 h-[22px] rounded-full transition-colors cursor-pointer shrink-0 p-0.5"
                      :class="currentSpare.allow_free_claim === true ? 'bg-[#111827]' : 'bg-[#D1D5DB]'"
                      @click="currentSpare.allow_free_claim = currentSpare.allow_free_claim !== true"
                    >
                      <span
                        class="w-[18px] h-[18px] bg-white rounded-full shadow-xs transition-transform"
                        :class="currentSpare.allow_free_claim === true ? 'translate-x-[18px]' : 'translate-x-0'"
                      />
                    </button>
                  </div>
                </div>
              </div>

              <div>
                <label class="block text-xs font-medium text-[#4E5969] mb-1.5">
                  规格 / 更换周期说明（{{ langLabel }}）
                </label>
                <textarea
                  :value="readSpareSpec(currentSpare, editLang)"
                  @input="writeSpareSpec(currentSpare, editLang, ($event.target as HTMLTextAreaElement).value)"
                  rows="2"
                  :placeholder="editLang === 'zh' ? '如：建议每 6 个月更换一次 · 换完长按复位 3 秒' : 'e.g. Replace every 6 months and hold Reset 3s'"
                  class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
                />
              </div>
            </div>

            <!-- Collapsible Advanced Settings (Flat Container) -->
            <div class="bg-white rounded-[12px] border border-[#ECEEF2] overflow-hidden">
              <button
                type="button"
                @click="advancedOpen = !advancedOpen"
                class="w-full px-3.5 min-[600px]:px-5 py-3 flex items-center justify-between gap-3 text-left hover:bg-[#F7F8FA] transition cursor-pointer"
              >
                <div class="flex items-center gap-2 min-w-0">
                  <ChevronRight
                    class="w-4 h-4 text-[#86909C] shrink-0 transition-transform duration-150"
                    :class="advancedOpen ? 'rotate-90 text-[#1D2129]' : ''"
                  />
                  <span class="text-xs font-semibold text-[#1D2129] shrink-0">SKU、成本与购买链接</span>
                  <span class="text-[11px] text-[#86909C] truncate ak-num">{{ spareAdvancedSummary }}</span>
                </div>
                <span class="text-[11px] font-medium text-[#2563EB] shrink-0">
                  {{ advancedOpen ? '收起' : '展开' }}
                </span>
              </button>

              <div v-if="advancedOpen" class="px-3.5 pb-3.5 pt-3 min-[600px]:px-5 min-[600px]:pb-5 border-t border-[#ECEEF2] space-y-3 bg-white">
                <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                  <div>
                    <label class="block text-xs font-medium text-[#4E5969] mb-1">SKU 编码</label>
                    <input
                      v-model="currentSpare.sku"
                      type="text"
                      placeholder="SP-CLIP-06"
                      class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white ak-num text-[13.5px] min-[600px]:text-[13px] text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
                    />
                  </div>
                  <div>
                    <label class="block text-xs font-medium text-[#4E5969] mb-1">单件成本价（{{ currency }}）</label>
                    <input
                      v-model.number="currentSpare.part_cost"
                      type="number"
                      min="0"
                      step="0.5"
                      class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white text-[13.5px] min-[600px]:text-[13px] text-[#1D2129] ak-num focus:outline-none focus:border-[#111827] transition"
                    />
                  </div>
                </div>

                <div>
                  <label class="block text-xs font-medium text-[#4E5969] mb-1">直购/复购链接（选填，亚马逊模式自动隐藏）</label>
                  <input
                    v-model="currentSpare.reorder_url"
                    type="text"
                    placeholder="填写商品直购链接，留空则不显示购买按钮"
                    class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white text-[13px] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none focus:border-[#111827] transition"
                  />
                </div>
              </div>
            </div>
          </template>
        </template>

        <!-- ==================== 4. AFTER-SALES & STOP-LOSS SETTINGS ==================== -->
        <template v-else-if="selection.kind === 'settings'">
          <!-- Official emergency contact -->
          <div
            ref="contactCardRef"
            class="bg-white rounded-[12px] border border-[#ECEEF2] p-3.5 min-[600px]:p-5 space-y-3 transition-all"
            :class="pulsingSection === 'contact' ? 'ring-2 ring-[#2563EB]/30 bg-[#EFF6FF]/20' : ''"
          >
            <div class="text-xs font-semibold text-[#1D2129]">官方售后专线（同步 H5 服务页与高危熔断弹窗）</div>
            <div class="grid grid-cols-1 xl:grid-cols-3 gap-2.5">
              <div>
                <label class="block text-xs font-medium text-[#4E5969] mb-1">国内紧急售后电话</label>
                <input
                  v-model="commercialForm.emergency_contact.phone"
                  type="text"
                  placeholder="400-800-6001"
                  class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white ak-num text-[13.5px] min-[600px]:text-[13px] text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
                />
              </div>
              <div>
                <label class="block text-xs font-medium text-[#4E5969] mb-1">跨境官方售后邮箱</label>
                <input
                  v-model="commercialForm.emergency_contact.email"
                  type="email"
                  placeholder="support@brand.com"
                  class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white ak-num text-[13.5px] min-[600px]:text-[13px] text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
                />
              </div>
              <div>
                <label class="block text-xs font-medium text-[#4E5969] mb-1">专线展示标题</label>
                <input
                  v-model="commercialForm.emergency_contact.label"
                  type="text"
                  placeholder="官方售后技术专线"
                  class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white text-[13.5px] min-[600px]:text-[13px] text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
                />
              </div>
            </div>
            <div>
              <label class="block text-xs font-medium text-[#4E5969] mb-1">高危停机安全提示语（选填）</label>
              <textarea
                v-model="commercialForm.emergency_contact.note"
                rows="2"
                placeholder="检测到强电/主阀安全风险，请立即停止动手操作并拨打厂家技术专线。"
                class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
              />
            </div>
          </div>

          <!-- 4.2 Return Loss Benchmark -->
          <div class="bg-white rounded-[12px] border border-[#ECEEF2] p-3.5 min-[600px]:p-5 space-y-3">
            <div class="text-xs font-semibold text-[#1D2129]">退货止损口径（同步省钱看板）</div>
            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <div>
                <label class="block text-xs font-medium text-[#4E5969] mb-1">
                  单台退货 / 上门平均损失（{{ currency }}）
                </label>
                <input
                  v-model.number="commercialForm.unit_return_loss"
                  type="number"
                  min="1"
                  step="1"
                  class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white text-[13.5px] min-[600px]:text-[13px] font-semibold text-[#1D2129] ak-num focus:outline-none focus:border-[#111827] transition"
                />
              </div>
              <div>
                <label class="block text-xs font-medium text-[#4E5969] mb-1">口径确认人（写入老板对账单）</label>
                <input
                  v-model="commercialForm.loss_confirmed_by"
                  type="text"
                  placeholder="如：张总（开户确认）"
                  class="w-full h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white text-[13.5px] min-[600px]:text-[13px] text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
                />
              </div>
            </div>
          </div>

          <!-- 4.3 Service Commitments (2-row resize-none textarea + flat hairline separators) -->
          <div class="bg-white rounded-[12px] border border-[#ECEEF2] p-3.5 min-[600px]:p-5 space-y-3">
            <div class="flex flex-wrap items-center justify-between gap-2">
              <span class="text-xs font-semibold text-[#1D2129]">
                服务保障（选填 · {{ langLabel }}）
              </span>
              <div class="flex items-center gap-2">
                <button
                  v-if="editLang === 'en'"
                  type="button"
                  :disabled="aiBusy === 'service_translate'"
                  @click="translateFields('service_guarantees')"
                  class="h-7 px-2 rounded-md border border-[#BFDBFE] bg-[#EFF6FF]/60 hover:bg-[#EFF6FF] disabled:opacity-50 text-[#2563EB] text-[11px] font-medium inline-flex items-center gap-1 transition cursor-pointer"
                >
                  <Loader2 v-if="aiBusy === 'service_translate'" class="w-3 h-3 animate-spin" />
                  <Sparkles v-else class="w-3 h-3" />
                  <span>预览英文翻译</span>
                </button>
                <button
                  type="button"
                  v-if="commercialForm.service_commitments.length<3"
                  @click="commercialForm.service_commitments.push({ title:{zh:'',en:''}, desc:{zh:'',en:''} })"
                  class="text-xs font-medium text-[#2563EB] hover:underline cursor-pointer"
                >
                  添加服务说明
                </button>
              </div>
            </div>

            <p class="text-xs text-[#6B7280]">只填写本款已有依据的政策。留空时买家端不显示服务承诺。</p>
            <div class="divide-y divide-[#F2F3F5]">
              <div
                v-for="(item, idx) in commercialForm.service_commitments"
                :key="idx"
                class="py-2.5 first:pt-0 last:pb-0 grid grid-cols-1 sm:grid-cols-12 gap-2 items-start"
              >
                <div class="sm:col-span-4">
                  <input
                    :value="readI18n(item.title, editLang)"
                    @input="writeI18n(item, 'title', editLang, ($event.target as HTMLInputElement).value)"
                    type="text"
                    :placeholder="`服务说明 ${idx + 1} 标题`"
                    class="w-full h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white text-[13px] font-semibold text-[#1D2129] focus:outline-none focus:border-[#111827] transition"
                  />
                </div>
                <div class="sm:col-span-8">
                  <textarea
                    :value="readI18n(item.desc, editLang)"
                    @input="writeI18n(item, 'desc', editLang, ($event.target as HTMLTextAreaElement).value)"
                    rows="2"
                    :placeholder="`服务说明 ${idx + 1} 描述`"
                    class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
                  />
                  <button type="button" class="text-xs text-[#6B7280]" @click="commercialForm.service_commitments.splice(idx,1)">移除此条</button>
                </div>
              </div>
            </div>
          </div>

          <!-- 4.4 Collapsible Safety Notice Preset -->
          <div class="bg-white rounded-[12px] border border-[#ECEEF2] overflow-hidden">
            <button
              type="button"
              @click="safetyOpen = !safetyOpen"
              class="w-full px-3.5 min-[600px]:px-5 py-3 flex items-center justify-between gap-3 text-left hover:bg-[#F7F8FA] transition cursor-pointer"
            >
              <div class="flex items-center gap-2 min-w-0">
                <ChevronRight
                  class="w-4 h-4 text-[#86909C] shrink-0 transition-transform duration-150"
                  :class="safetyOpen ? 'rotate-90 text-[#1D2129]' : ''"
                />
                <span class="text-xs font-semibold text-[#1D2129] shrink-0">行业安全警示模板</span>
                <span class="text-[11px] text-[#86909C] truncate">{{ safetyPresetSummary }}</span>
              </div>
              <span class="text-[11px] font-medium text-[#2563EB] shrink-0">
                {{ safetyOpen ? '收起' : '展开' }}
              </span>
            </button>

            <div v-if="safetyOpen" class="px-3.5 pb-3.5 pt-3 min-[600px]:px-5 min-[600px]:pb-5 border-t border-[#ECEEF2] space-y-2.5 bg-white">
              <div class="relative flex items-center w-full h-10 min-[600px]:h-9 rounded-[8px] border border-[#E5E6EB] bg-white focus-within:border-[#111827] transition">
                <span class="flex-1 min-w-0 truncate whitespace-nowrap pl-3 pr-8 text-[13.5px] min-[600px]:text-[13px] font-medium text-[#1D2129] pointer-events-none select-none">
                  {{ safetyPresetSummary }}
                </span>
                <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
                <select
                  v-model="commercialForm.safety_notice_preset"
                  aria-label="行业安全警示模板"
                  class="ak-select appearance-none absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                >
                  <option value="water">净水 / 涉水断电关阀警示</option>
                  <option value="mech">机电 / 强电安全警示</option>
                  <option value="general">通用设备安全警示</option>
                  <option value="custom">自定义警示文案</option>
                </select>
              </div>

              <textarea
                v-if="commercialForm.safety_notice_preset === 'custom'"
                :value="readI18n(commercialForm.safety_notice_custom, editLang)"
                @input="writeCustomSafetyNotice(editLang, ($event.target as HTMLTextAreaElement).value)"
                rows="2"
                :placeholder="editLang === 'zh' ? '输入自定义底部安全与法务警示文案' : 'Enter custom safety & legal footer notice'"
                class="w-full text-[14px] leading-[1.5] py-2 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white focus:border-[#111827] text-[#1D2129] placeholder:text-[#86909C] focus:outline-none resize-none transition"
              />
              <div class="px-3 py-2 rounded-[8px] bg-[#F7F8FA] border border-[#ECEEF2] text-[11px] text-[#4E5969] leading-relaxed">
                草稿预览 · {{ previewNoticeText }}
              </div>
            </div>
          </div>

        </template>

        <template v-else-if="selection.kind === 'unboxing'">
          <div class="bg-white rounded-xl border border-[#EAECF0] p-3.5 min-[600px]:p-5 space-y-3">
            <div class="flex items-center justify-between gap-2">
              <h2 class="text-sm font-semibold text-[#111827] m-0">开箱清单</h2>
              <button
                type="button"
                @click="addUnboxingItem"
                class="h-7 px-2.5 rounded-[6px] border border-[#E5E6EB] bg-[#F7F8FA] hover:bg-white text-xs font-medium text-[#1D2129] inline-flex items-center gap-1 cursor-pointer"
              >
                <Plus class="w-3.5 h-3.5" />
                <span>添加开箱件</span>
              </button>
            </div>

            <div v-if="!(content.unboxing_items || []).length" class="text-xs text-[#86909C] py-1">
              暂无开箱配件条目
            </div>

            <div class="divide-y divide-[#F2F3F5]">
              <div
                v-for="(item, uIdx) in content.unboxing_items || []"
                :key="item.id || uIdx"
                class="py-2.5 first:pt-0 last:pb-0 flex flex-wrap items-center gap-2"
              >
                <div class="flex items-center gap-1 shrink-0">
                  <label
                    class="w-9 h-9 rounded-[8px] overflow-hidden border border-[#E5E6EB] bg-[#F7F8FA] shrink-0 cursor-pointer flex items-center justify-center"
                    :class="{ 'opacity-60 pointer-events-none': uploadingSlot === `unboxing_${uIdx}` }"
                    title="点击替换图片（≤10 MiB）"
                  >
                    <Loader2 v-if="uploadingSlot === `unboxing_${uIdx}`" class="w-3.5 h-3.5 animate-spin text-[#2563EB]" />
                    <img v-else-if="item.thumb_url" v-owner-media="item.thumb_url" alt="" class="w-full h-full object-cover" />
                    <Upload v-else class="w-3.5 h-3.5 text-[#86909C]" />
                    <input type="file" accept="image/*" class="hidden" :disabled="uploadingSlot === `unboxing_${uIdx}`" @change="onUploadUnboxingThumb($event, Number(uIdx))" />
                  </label>
                  <button
                    v-if="item.thumb_url"
                    type="button"
                    title="清除开箱缩略图"
                    class="text-[10px] text-[#86909C] hover:text-[#B91C1C] px-1 cursor-pointer"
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
                  class="flex-1 min-w-[140px] h-10 min-[600px]:h-9 px-3 rounded-[8px] border border-[#E5E6EB] bg-[#F7F8FA] focus:bg-white text-[13px] text-[#1D2129] focus:outline-none focus:border-[#111827]"
                />

                <div class="relative min-w-[130px] flex-1 sm:flex-none flex items-center h-10 min-[600px]:h-9 rounded-[8px] border border-[#E5E6EB] bg-white focus-within:border-[#111827] transition">
                  <span class="flex-1 min-w-0 truncate whitespace-nowrap pl-3 pr-8 text-[13.5px] min-[600px]:text-xs font-medium text-[#1D2129] pointer-events-none select-none">
                    {{ item.spare_sku ? `关联 ${item.spare_sku}` : '无补发关联（主机）' }}
                  </span>
                  <ChevronDown class="w-3.5 h-3.5 text-[#86909C] pointer-events-none absolute right-2.5 top-1/2 -translate-y-1/2" />
                  <select
                    v-model="item.spare_sku"
                    aria-label="关联补发配件"
                    class="ak-select appearance-none absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                  >
                    <option :value="null">无补发关联（主机）</option>
                    <option v-for="sp in commercialForm.spares" :key="sp.sku" :value="sp.sku">
                      关联 {{ sp.sku }}
                    </option>
                  </select>
                </div>

                <button
                  type="button"
                  @click="content.unboxing_items.splice(uIdx, 1)"
                  class="h-8 px-2 text-xs text-[#B91C1C] hover:bg-[#FEF2F2] rounded-[6px] cursor-pointer shrink-0"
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

    <SuggestionReview
      v-if="proposal"
      :title="proposal.title" :origin="proposal.origin" :notice="proposal.notice"
      :rows="proposal.rows" :parts="proposal.parts" :currency="currency"
      :existing-skus="commercialForm.spares.map(s => s.sku || '')"
      @dismiss="proposal = null"
      @accept="acceptProposal"
    />
  </section>
</template>

<script setup lang="ts">
import { vOwnerMedia } from './ownerMedia'
import type { EditorUpload } from './useEditorUpload'
import {
  AlertTriangle,
  ArrowDown,
  ArrowUp,
  Check,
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
import { computed, nextTick, onUnmounted, ref, shallowRef, watch } from 'vue'
import SuggestionReview from './SuggestionReview.vue'
import {
  apiAiGenerateFault,
  apiAiPolishContent,
  apiAiRecommendParts,
} from '../../utils/api'
import { safetyNotice } from '@shared/task-runner/legacyPresentation'
import StepHotspotEditor from './StepHotspotEditor.vue'
import {
  readI18n,
  stepScene,
  writeI18n,
  type AuditPulseEvent,
  type CommercialFormState,
  type GuideEditLang,
  type OutlineSelection,
} from './types'


const props = defineProps<{
  media: EditorUpload
  productId?: string
  modelName?: string
  content: Record<string, any>
  commercialForm: CommercialFormState
  selection: OutlineSelection
  editLang: GuideEditLang
  currency: string
  templateType: string
  brandName: string
  openRecommendPartsTick?: number
  auditPulse?: AuditPulseEvent
}>()

const emit = defineEmits<{
  (e: 'update:editLang', lang: GuideEditLang): void
  (e: 'delete-step', index: number): void
  (e: 'delete-fault', index: number): void
  (e: 'delete-spare', index: number): void
  (e: 'add-step', scene: 'unboxing_install' | 'daily_operation'): void
  (e: 'add-fault'): void
  (e: 'add-spare'): void
  (e: 'select-spare', index: number): void
}>()

const message = useMessage()
const advancedOpen = ref(false)
const safetyOpen = ref(false)
const photoCheckDetailsRef = ref<HTMLDetailsElement | null>(null)
const editorScrollRef = ref<HTMLElement | null>(null)

const uploadingSlot = computed(() => props.media.slot)
const uploadingVideo = computed(() => uploadingSlot.value === 'video')
const pulsingSection = ref<'' | AuditPulseEvent['target']>('')
const photoCheckCardRef = ref<HTMLElement | null>(null)
const faultLinksBoxRef = ref<HTMLElement | null>(null)
const contactCardRef = ref<HTMLElement | null>(null)
let pulseTimer: ReturnType<typeof setTimeout> | null = null

const aiBusy = ref<
  '' | 'step_simplify' | 'step_translate' | 'fault_generate' | 'fault_translate' | 'parts_recommend' | 'service_translate'
>('')
const polishFields = [
  { key: 'title', label: '步骤标题' },
  { key: 'instruction', label: '操作说明' },
  { key: 'pitfall_tip', label: '安全与避坑提醒' },
] as const
type PolishCopy = Record<typeof polishFields[number]['key'], string>
const polishPreview = ref<{ before: PolishCopy; after: PolishCopy } | null>(null)
const stepUndoSnapshot = ref<PolishCopy | null>(null)

type EditRow = { label: string; before?: string; after?: string; context?: string; apply?: () => void }
type Proposal = { title: string; origin: string; notice?: string; rows: EditRow[]; parts?: boolean; current: () => boolean }
const proposal = shallowRef<Proposal | null>(null)

// 异步响应在原对象被改写、切换机型或批次之后不得被采用。
function captureEditor() {
  const content = props.content
  const snapshot = () => JSON.stringify([props.productId, props.selection, props.editLang, props.content, props.commercialForm])
  const before = snapshot()
  return () => props.content === content && before === snapshot()
}

function present(value: Proposal) {
  if (!value.current()) {
    message.warning('内容已更改，未写入建议。请按当前稿重新获取。')
    return
  }
  proposal.value = value
}

function acceptProposal(items: Array<{ index: number; name: string; sku: string; cost: number }>) {
  const pending = proposal.value
  proposal.value = null
  if (!pending?.current()) {
    message.warning('内容已更改，未写入建议。请按当前稿重新获取。')
    return
  }
  if (pending.parts) {
    for (const part of items) {
      props.commercialForm.spares.push({
        sku: part.sku, name_i18n: { zh: part.name, en: '' }, part_cost: part.cost,
        reorder_url: null, image_url: '', spec_desc: { zh: '', en: '' }, allow_free_claim: false,
      })
    }
    emit('select-spare', props.commercialForm.spares.length - 1)
  } else {
    items.forEach(({ index }) => pending.rows[index].apply?.())
  }
  message.success(`已更新 ${items.length} 项，请核对后保存草稿`)
}

watch(
  () => [props.selection.kind, 'index' in props.selection ? props.selection.index : -1],
  () => {
    advancedOpen.value = false
    proposal.value = null
    stepUndoSnapshot.value = null
    polishPreview.value = null
    editorScrollRef.value?.scrollTo({ top: 0 })
    editorScrollRef.value?.querySelectorAll<HTMLDetailsElement>('details[open]').forEach((section) => {
      section.open = false
    })
  },
)

watch(
  () => props.auditPulse?.tick,
  (tick) => {
    if (!tick || !props.auditPulse) return
    const target = props.auditPulse.target
    if (target === 'fault_links') {
      advancedOpen.value = true
    }
    pulsingSection.value = target
    if (pulseTimer) clearTimeout(pulseTimer)
    pulseTimer = setTimeout(() => {
      pulsingSection.value = ''
    }, 1800)
    void nextTick(() => {
      if (target === 'photo_check' && photoCheckDetailsRef.value) {
        photoCheckDetailsRef.value.open = true
      }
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

onUnmounted(() => {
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
    const scene = currentStep.value ? stepScene(currentStep.value) : props.selection.emptyScene
    const position = (props.content.steps || []).slice(0, props.selection.index + 1)
      .filter((step: any) => stepScene(step) === scene).length
    const label = scene === 'daily_operation' ? '保养步骤' : '安装步骤'
    return position ? `${label} ${position}` : label
  }
  if (props.selection.kind === 'fault') {
    return `故障卡 · ${currentFault.value?.error_code || 'NEW'}`
  }
  if (props.selection.kind === 'spare') {
    return `配件 · ${currentSpare.value?.sku || 'NEW'}`
  }
  return props.selection.kind === 'unboxing' ? '开箱点检' : '服务信息'
})

const linkedFaultId = computed({
  get: () => currentStep.value?.linked_fault_id || '',
  set: (v: string) => {
    if (!currentStep.value) return
    currentStep.value.linked_fault_id = v || null
  },
})

const linkedFaultLabel = computed(() => {
  const id = linkedFaultId.value
  if (!id) return '不关联'
  const fc = (props.content?.fault_cards || []).find((f: any) => f.fault_id === id)
  if (!fc) return id
  return `${fc.error_code} · ${fc.symptom_title?.zh || fc.symptom_title?.en || fc.fault_id}`
})

const ledAnimLabel = computed(() => {
  const val = currentFault.value?.led_anim_type
  return ledOptions.find((o) => o.value === val)?.label || '未指定灯态'
})

const specKeys = computed<string[]>(() => (props.content.spec_options || []).map((spec: { key: string }) => spec.key))
const selectedSpecKeys = computed(() => {
  const assigned = currentStep.value?.apply_specs
  return assigned?.length ? specKeys.value.filter((key) => assigned.includes(key)) : specKeys.value
})

function toggleStepSpec(key: string) {
  if (!currentStep.value) return
  const selected = selectedSpecKeys.value
  const next = selected.includes(key) ? selected.filter((value) => value !== key) : [...selected, key]
  if (next.length) currentStep.value.apply_specs = next.length === specKeys.value.length ? [] : next
}

const stepAdvancedSummary = computed(() => {
  const st = currentStep.value
  if (!st) return ''
  const parts: string[] = [st.scene === 'daily_operation' ? '日常保养' : '开箱安装']
  if (st.estimated_mins) parts.push(`${st.estimated_mins}分钟`)
  if (st.linked_fault_id) {
    const fc = (props.content?.fault_cards || []).find((f: any) => f.fault_id === st.linked_fault_id)
    parts.push(`关联 ${fc?.error_code || st.linked_fault_id}`)
  }
  if (specKeys.value.length > 1) parts.push(selectedSpecKeys.value.length === specKeys.value.length ? '全部规格' : `${selectedSpecKeys.value.length} 个规格`)
  return parts.join(' · ')
})

const faultAdvancedSummary = computed(() => {
  const fc = currentFault.value
  if (!fc) return ''
  const led = ledOptions.find((o) => o.value === fc.led_anim_type)?.label || '未指定灯态'
  const parts: string[] = [fc.error_code, led].filter(Boolean)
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
  { label: '未指定灯态', value: '' },
  { label: '红灯常亮', value: 'red_solid' },
  { label: '红灯快闪 3 下', value: 'red_fast_blink_3' },
  { label: '红绿交替闪烁', value: 'red_green_alt' },
]

function ledDotClass(animType: string): string {
  if (animType === 'red_fast_blink_3') return 'ak-led-fast-3'
  if (animType === 'red_green_alt') return 'ak-led-alt'
  return animType === 'red_solid' ? 'ak-led-solid' : 'hidden'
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
    if (currentStep.value !== targetStep) return
    const before = { title: titleZh, instruction: instructionZh, pitfall_tip: pitfallZh }
    const after = {
      title: res.result.title ? String(res.result.title) : titleZh,
      instruction: res.result.instruction ? String(res.result.instruction) : instructionZh,
      pitfall_tip: typeof res.result.pitfall_tip === 'string' ? res.result.pitfall_tip : pitfallZh,
    }
    if (polishFields.some(({ key }) => before[key] !== after[key])) {
      polishPreview.value = { before, after }
    } else {
      message.info('AI 未建议修改当前文案')
    }
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : 'AI 改写失败')
  } finally {
    aiBusy.value = ''
  }
}

function applyStepPolish() {
  const step = currentStep.value
  const preview = polishPreview.value
  if (!step || !preview) return
  if (polishFields.some(({ key }) => readI18n(step[key], 'zh') !== preview.before[key])) {
    message.warning('原文已修改，请重新生成润色建议')
    polishPreview.value = null
    return
  }
  stepUndoSnapshot.value = preview.before
  polishFields.forEach(({ key }) => writeI18n(step, key, 'zh', preview.after[key]))
  polishPreview.value = null
}

function undoStepSimplify() {
  const step = currentStep.value
  const snapshot = stepUndoSnapshot.value
  if (!step || !snapshot) return
  polishFields.forEach(({ key }) => writeI18n(step, key, 'zh', snapshot[key]))
  stepUndoSnapshot.value = null
}

async function translateFields(kind: 'step' | 'fault' | 'service_guarantees') {
  if (aiBusy.value) return
  const target = kind === 'step' ? currentStep.value : kind === 'fault' ? currentFault.value : props.commercialForm
  if (!target) return
  const current = captureEditor()
  const fields = kind === 'step' ? ['title', 'instruction', 'pitfall_tip', 'quick_faqs']
    : kind === 'fault' ? ['symptom_title', 'symptom_desc', 'prechecks'] : ['service_commitments']
  const payload = Object.fromEntries(fields.map(key => [key, target[key]]))
  aiBusy.value = kind === 'step' ? 'step_translate' : kind === 'fault' ? 'fault_translate' : 'service_translate'
  try {
    const res = await apiAiPolishContent({
      product_id: props.productId || undefined,
      mode: 'translate_en', target_type: kind, template_type: normalizedTemplate.value, payload,
    })
    const rows: EditRow[] = []
    function offer(item: Record<string, any>, suggestion: any, key: string, label: string) {
      const after = readI18n(suggestion?.[key], 'en').trim()
      const context = readI18n(item[key], 'zh').trim()
      const before = readI18n(item[key], 'en')
      if (!context || !after || before === after || context === after) return
      rows.push({ label, context, before, after, apply: () => writeI18n(item, key, 'en', after) })
    }
    if (kind === 'step') {
      polishFields.forEach(({ key, label }) => offer(target, res.result, key, label))
      target.quick_faqs?.forEach((item: any, i: number) => {
        offer(item, res.result.quick_faqs?.[i], 'q', `提问 ${i+1}`)
        offer(item, res.result.quick_faqs?.[i], 'a', `答复 ${i+1}`)
      })
    } else if (kind === 'fault') {
      offer(target, res.result, 'symptom_title', '故障现象')
      offer(target, res.result, 'symptom_desc', '原因说明')
      target.prechecks?.forEach((item: any, i: number) => offer(item, res.result.prechecks?.[i], 'q', `自检 ${i+1}`))
    } else {
      target.service_commitments.forEach((item: any, i: number) => {
        offer(item, res.result.service_commitments?.[i], 'title', `服务标题 ${i+1}`)
        offer(item, res.result.service_commitments?.[i], 'desc', `服务说明 ${i+1}`)
      })
    }
    present({ title: '核对英文译文', origin: sourceHint(res.source), current, rows,
      notice: rows.length ? '请逐项核对数字、单位、风险与服务范围。已有译文会显示在建议上方。' : '没有可采用的新译文，请补充原文或自行填写。' })
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : 'AI 翻译失败')
  } finally {
    aiBusy.value = ''
  }
}

async function reviewFaultSuggestions() {
  const fault = currentFault.value
  if (!fault || aiBusy.value) return
  const symptom = readI18n(fault.symptom_title, 'zh') || readI18n(fault.symptom_title, 'en')
  if (!symptom.trim()) {
    message.warning('请先输入一句故障现象描述')
    return
  }
  const current = captureEditor()
  aiBusy.value = 'fault_generate'
  try {
    const res = await apiAiGenerateFault({
      product_id: props.productId || undefined, symptom, template_type: normalizedTemplate.value,
      existing_steps: props.content?.steps || [], existing_parts: props.commercialForm.spares || [],
    })
    const rows: EditRow[] = []
    if (res.error_code && fault.error_code !== res.error_code) {
      rows.push({ label: '故障码', before: fault.error_code, after: res.error_code, apply: () => { fault.error_code = res.error_code } })
    }
    if (res.led_anim_type && res.led_anim_type !== fault.led_anim_type) {
      rows.push({ label: '指示灯', before: ledOptions.find(x => x.value === fault.led_anim_type)?.label,
        after: res.led_status_desc, apply: () => { fault.led_anim_type = res.led_anim_type } })
    }
    for (const item of res.prechecks) {
      const after = item.q.zh
      if (!after || fault.prechecks?.some((x: any) => x.q?.zh === after)) continue
      rows.push({ label: '追加自检项', after, apply: () => { (fault.prechecks ??= []).push(item) } })
    }
    const step = props.content?.steps?.find((s: any) => s.step_id === res.matched_step_id)
    if (step && !fault.fix_steps_ref?.includes(step.step_id)) {
      rows.push({ label: '追加关联步骤', after: step.title.zh || step.title.en || step.step_id,
        apply: () => { (fault.fix_steps_ref ??= []).push(step.step_id) } })
    }
    const part = props.commercialForm.spares.find(s => s.sku === res.matched_part_sku)
    if (part && part.sku !== fault.fallback_spare_sku) {
      rows.push({ label: '关联配件', before: fault.fallback_spare_sku, after: [part.sku, part.name_i18n?.zh].filter(Boolean).join(' · '),
        apply: () => { fault.fallback_spare_sku = part.sku } })
    }
    present({ title: '核对排查建议', origin: sourceHint(res.source), current, rows,
      notice: res.notice || (rows.length ? '仅参考当前现象与本款已录入内容。不会改写原因说明。' : '没有可追加的建议。请核对原件后手动补充。') })
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '获取排查建议失败')
  } finally {
    aiBusy.value = ''
  }
}

async function openRecommendPartsModal() {
  if (aiBusy.value) return
  const current = captureEditor()
  aiBusy.value = 'parts_recommend'
  try {
    const res = await apiAiRecommendParts({
      product_id: props.productId || undefined,
      model_name: props.modelName || '标准硬件设备',
      template_type: normalizedTemplate.value,
      existing_part_names: props.commercialForm.spares.map(s => s.name_i18n?.zh || s.name_i18n?.en || s.sku).filter(Boolean),
    })
    const rows = res.items.map(item => ({ label: item.name }))
    present({ title: '核对行业配件参考', origin: sourceHint(res.source), current, rows, parts: true,
      notice: rows.length ? '以下为行业示例，适用性与规格尚未确认。仅加入自行填写的内容，免费补件默认关闭。' : '暂无匹配建议，请按本款清单手工添加。' })
  } catch (err: unknown) {
    message.error(err instanceof Error ? err.message : '获取易损件建议失败')
  } finally {
    aiBusy.value = ''
  }
}

// ---- Standard Field Handlers ----

function cleanDecorativeEmoji(raw: string): string {
  return raw
    .replace(/\uFE0F/g, '')
    .replace(/\s*[✅☑️✔]\s*/gu, '，')
    .replace(/[⚠️⚠❗❕]/gu, '')
    .replace(/^[，,、\s]+/gu, '')
    .trimStart()
}

function onInputPitfall(raw: string) {
  if (!currentStep.value) return
  writeI18n(currentStep.value, 'pitfall_tip', props.editLang, cleanDecorativeEmoji(raw))
}

function onInputPhysicalTip(raw: string) {
  if (!currentStep.value?.photo_check) return
  writeI18n(currentStep.value.photo_check, 'physical_verify_tip', props.editLang, cleanDecorativeEmoji(raw))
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

const previewNoticeText = computed(() => safetyNotice(props.commercialForm, props.editLang))

function addUnboxingItem() {
  if (!props.content.unboxing_items) props.content.unboxing_items = []
  props.content.unboxing_items.push({
    id: `ub_${Date.now()}`,
    name: { zh: '', en: '' },
    thumb_url: '',
    spare_sku: null,
  })
}

function replacePoster(step: any, url: string) {
  if (step.poster_url === url) return
  if (step.hotspots?.length) message.info('图纸已变更，请在新图上重新标点')
  step.hotspots = []
  step.poster_url = url
}

function onUploadStepPoster(e: Event) {
  const step = currentStep.value
  const before = step?.poster_url
  if (step) return props.media.send(e, 'poster', () => currentStep.value === step && step.poster_url === before,
    url => replacePoster(step, url))
}

function onUploadStepVideo(e: Event) {
  const step = currentStep.value
  const before = step?.video_url
  if (step) return props.media.send(e, 'video', () => currentStep.value === step && step.video_url === before,
    url => { step.video_url = url })
}

function onUploadRefPhoto(e: Event, kind: 'pass' | 'fail') {
  const check = currentStep.value?.photo_check
  const key = kind === 'pass' ? 'pass_ref_img_url' : 'fail_ref_img_url'
  if (check) return props.media.send(e, kind, () => currentStep.value?.photo_check === check && check.enabled,
    url => { check[key] = url })
}

function onUploadSpareImage(sp: any, e: Event) {
  return props.media.send(e, 'spare', () => currentSpare.value === sp, url => { sp.image_url = url })
}

function onUploadUnboxingThumb(e: Event, idx: number) {
  const item = props.content.unboxing_items?.[idx]
  if (item) return props.media.send(e, `unboxing_${idx}`, () => props.content.unboxing_items?.[idx] === item,
    url => { item.thumb_url = url })
}
</script>
