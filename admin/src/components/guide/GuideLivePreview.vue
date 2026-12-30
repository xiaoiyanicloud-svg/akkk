<template>
  <div class="flex flex-col items-center justify-center w-full h-full min-h-0">
    <!-- Subtle Caption Above Lightweight Card -->
    <div class="text-[11px] font-medium text-[#9CA3AF] mb-1.5 select-none shrink-0">
      手机端实时效果（同步新版 H5）
    </div>

    <!-- Lightweight Minimalist Mobile Canvas -->
    <div
      class="w-[288px] flex-1 min-h-0 max-h-[630px] rounded-[24px] bg-white border border-[#E5E7EB] shadow-[0_8px_24px_rgba(17,24,39,0.06)] flex flex-col overflow-hidden"
    >
      <!-- Simulator H5 Top Bar -->
      <header class="h-10 shrink-0 bg-white border-b border-black/[0.06] px-3 flex items-center justify-between gap-2">
        <div class="flex items-center gap-1.5 min-w-0">
          <div class="w-5 h-5 rounded-md bg-[#111827] text-white font-mono text-[9px] font-bold flex items-center justify-center shrink-0">
            {{ brandInitial }}
          </div>
          <span class="text-[11px] font-bold text-[#111827] truncate">
            {{ shortBrand }} · {{ product?.model_code }}
          </span>
        </div>

        <button
          type="button"
          class="h-6 px-2 rounded-md border border-[#EAECF0] bg-[#F5F6F8] hover:bg-white text-[10px] font-mono font-bold text-[#111827] flex items-center gap-1 cursor-pointer shrink-0"
          title="切换预览语言"
          @click="$emit('update:editLang', editLang === 'zh' ? 'en' : 'zh')"
        >
          <Globe class="w-2.5 h-2.5 text-[#6B7280]" />
          <span>{{ editLang === 'zh' ? '中' : 'EN' }}</span>
        </button>
      </header>

      <!-- Quick Sub-View Switcher inside Guide Tab -->
      <div
        v-if="activeTab === 'guide'"
        class="shrink-0 bg-white border-b border-black/[0.05] px-2 py-1.5 flex items-center justify-between gap-1 overflow-x-auto ak-scroll"
      >
        <button
          v-for="pill in guideSubViewPills"
          :key="pill.value"
          type="button"
          class="px-2 py-0.5 rounded-full text-[10px] font-medium whitespace-nowrap transition cursor-pointer"
          :class="
            guideSubView === pill.value
              ? 'bg-[#111827] text-white font-semibold'
              : 'bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827]'
          "
          @click="guideSubView = pill.value"
        >
          {{ pill.label }}
        </button>
      </div>

      <!-- Scrollable H5 Screen Content -->
      <div class="flex-1 min-h-0 overflow-y-auto ak-scroll bg-[#F5F6F8]">
        <!-- TAB 1: GUIDE -->
        <template v-if="activeTab === 'guide'">
          <!-- 1A. Landing Home View (Synced with LandingView.vue) -->
          <div v-if="guideSubView === 'home'" class="space-y-3 pb-3">
            <!-- Edge-to-Edge Device Identity Hero -->
            <section class="bg-white px-3.5 py-3 border-b border-black/[0.06] flex items-center gap-2.5">
              <div class="w-10 h-10 rounded-[10px] bg-[#F8F9FA] border border-black/[0.06] overflow-hidden shrink-0 flex items-center justify-center">
                <img
                  v-if="activeGuide?.batch_thumb_url"
                  v-owner-media="activeGuide.batch_thumb_url"
                  alt=""
                  class="w-full h-full object-cover"
                />
                <Wrench v-else class="w-4 h-4 text-[#6B7280]" />
              </div>
              <div class="min-w-0 flex-1">
                <div class="text-[12px] font-bold text-[#111827] truncate">
                  {{ displayI18n(product?.name_i18n, editLang, product?.model_code || '') }}
                </div>
                <div class="text-[10px] text-[#6B7280] truncate">
                  {{ displayI18n(activeGuide?.batch_label_i18n, editLang, activeGuide?.batch_code || '') }}
                </div>
              </div>
            </section>

            <div v-if="unboxingItems.length || installSteps.length || content.spec_options?.length" class="px-3">
              <button
                type="button"
                class="w-full text-left rounded-[12px] bg-[#111827] text-white px-3.5 py-3 flex items-center justify-between gap-2 cursor-pointer"
                @click="showInstallPreview"
              >
                <div class="min-w-0 flex-1">
                  <div v-if="installSteps.length" class="text-[10px] text-white/65 font-mono">
                    {{ stepSummary(installSteps, editLang) }}
                  </div>
                  <div class="mt-0.5 text-[12.5px] font-bold text-white leading-snug">
                    {{ unboxingItems.length || content.spec_options?.length
                      ? (editLang === 'zh' ? '核对开箱与款式' : 'Check contents and variant')
                      : (editLang === 'zh' ? '查看安装步骤' : 'View installation steps') }}
                  </div>
                </div>
                <span class="w-6 h-6 rounded-full bg-white/15 flex items-center justify-center shrink-0">
                  <ArrowRight class="w-3.5 h-3.5 text-white" />
                </span>
              </button>
            </div>

            <div v-if="careSteps.length" class="px-3">
              <button type="button" class="w-full rounded-xl bg-white p-3 text-left text-[11px]" @click="openScene('daily_operation')">
                {{ editLang === 'zh' ? '日常操作与保养' : 'Operation and care' }} · {{ stepSummary(careSteps, editLang) }}
              </button>
            </div>
            <div v-if="content.fault_cards?.length" class="px-3 space-y-1.5">
              <div class="px-1 text-[10px] font-semibold text-[#6B7280]">
                {{ editLang === 'zh' ? '故障排查' : 'Quick Error Lookup' }}
              </div>
              <div class="h-8 px-3 rounded-full bg-white border border-black/[0.07] flex items-center gap-1.5 text-[10px] text-[#9CA3AF]">
                <Search class="w-3 h-3" />
                <span>{{ editLang === 'zh' ? '搜索现象或错误码' : 'Search symptoms or codes' }}</span>
              </div>
              <div class="rounded-[12px] bg-white border border-black/[0.06] overflow-hidden divide-y divide-[#F1F3F5]">
                <button
                  v-for="(fc, fIdx) in (content.fault_cards || []).slice(0, 4)"
                  :key="fc.fault_id"
                  type="button"
                  class="w-full px-3 py-2 flex items-center gap-2 text-left cursor-pointer hover:bg-[#F8F9FA]"
                  @click="openFaultPreview(Number(fIdx))"
                >
                  <div class="w-[46px] shrink-0 flex items-center gap-1">
                    <span class="w-1.5 h-1.5 rounded-full shrink-0" :class="ledDotClass(fc.led_anim_type)" />
                    <span class="text-[10px] font-mono font-semibold text-[#374151] truncate">
                      {{ fc.error_code }}
                    </span>
                  </div>
                  <div class="min-w-0 flex-1">
                    <div class="text-[11px] font-semibold text-[#111827] truncate">
                      {{ displayI18n(fc.symptom_title, editLang) }}
                    </div>
                  </div>
                  <ChevronRight class="w-3 h-3 text-[#C4C9D2] shrink-0" />
                </button>
              </div>
            </div>
          </div>

          <!-- 1B. Unboxing Checklist View -->
          <div v-else-if="guideSubView === 'unboxing'" class="p-3 space-y-2.5">
            <div v-if="content.spec_options?.length" class="flex flex-wrap gap-1.5">
              <span v-for="spec in content.spec_options" :key="spec.key" class="p-2 bg-white rounded-lg text-[11px]">{{ displayI18n(spec.label, editLang, spec.key) }}</span>
            </div>
            <div v-if="unboxingItems.length" class="rounded-[12px] bg-white border border-black/[0.06] p-3 space-y-2">
              <div class="flex items-center justify-between">
                <span class="text-[11.5px] font-bold text-[#111827]">
                  {{ editLang === 'zh' ? '开箱配件点检' : 'Unboxing Checklist' }}
                </span>
                <span class="text-[10px] font-mono text-[#2563EB] font-semibold">
                  {{ unboxingItems.length }} {{ editLang === 'zh' ? '项' : 'items' }}
                </span>
              </div>
            </div>

            <div class="rounded-[12px] bg-white border border-black/[0.06] overflow-hidden divide-y divide-[#F1F3F5]">
              <div
                v-for="item in unboxingItems"
                :key="item.id"
                class="px-3 py-2 flex items-center gap-2.5"
              >
                <div class="w-8 h-8 rounded-lg bg-[#F8F9FA] border border-black/[0.05] overflow-hidden shrink-0 flex items-center justify-center">
                  <img v-if="item.thumb_url" v-owner-media="item.thumb_url" alt="" class="w-full h-full object-cover" />
                  <PackageCheck v-else class="w-3.5 h-3.5 text-[#9CA3AF]" />
                </div>
                <div class="min-w-0 flex-1">
                  <div class="text-[11px] font-semibold text-[#111827] truncate">
                    {{ displayI18n(item.name, editLang, '配件') }}
                  </div>
                  <div v-if="item.spare_sku" class="text-[9.5px] text-[#2563EB] font-mono truncate">
                    编号 · {{ item.spare_sku }}
                  </div>
                </div>
                <span class="w-4 h-4 rounded-full border border-[#D1D5DB] shrink-0" />
              </div>
              <div v-if="!unboxingItems.length" class="p-4 text-center text-[11px] text-[#9CA3AF]">
                暂无开箱点检条目
              </div>
            </div>

            <button
              type="button"
              class="w-full h-9 rounded-[10px] bg-[#111827] text-white text-[11px] font-semibold cursor-pointer"
              v-if="installSteps.length"
              @click="openScene('unboxing_install')"
            >
              查看安装步骤（{{ installSteps.length }} 步）
            </button>
          </div>

          <!-- 1C. Step Detail View (Diagram/Video + Numbered Hotspots + Deduped Pitfall) -->
          <div v-else-if="guideSubView === 'step'" class="p-2.5 space-y-2">
            <div v-if="previewStep" class="space-y-2">
              <div class="flex items-center justify-between text-[10px] font-semibold text-[#6B7280] tabular-nums">
                <span>
                  {{ previewStep.scene === 'daily_operation' ? (editLang === 'zh' ? '日常操作与保养' : 'Operation and care')
                    : previewStep.scene === 'fault_diagnosis' ? (editLang === 'zh' ? '故障排查' : 'Troubleshoot')
                    : (editLang === 'zh' ? '新机安装' : 'Setup') }} · {{ scenePosition }}/{{ sceneSteps.length }}
                </span>
                <span v-if="previewStep.estimated_mins">≈ {{ previewStep.estimated_mins }} min</span>
              </div>
              <div class="h-[2px] w-full rounded-full bg-[#EAECF0] overflow-hidden">
                <div
                  class="h-full bg-[#111827]"
                  :style="{ width: `${Math.round((scenePosition / Math.max(1, sceneSteps.length)) * 100)}%` }"
                />
              </div>

              <div class="bg-white border border-black/[0.06] rounded-[12px] p-2.5 space-y-2.5">
                <div v-if="previewStep.video_url || previewStep.poster_url" class="relative w-full h-30 rounded-lg overflow-hidden border border-[#EAECF0] bg-[#111827]">
                  <video
                    v-if="previewStep.video_url"
                    v-owner-media="previewStep.video_url"
                    autoplay
                    muted
                    loop
                    playsinline
                    class="w-full h-full object-contain"
                  />
                  <img
                    v-else-if="previewStep.poster_url"
                    v-owner-media="previewStep.poster_url"
                    alt=""
                    class="w-full h-full object-contain"
                  />

                  <!-- Numbered Hotspots (No Dark Box Blocking) -->
                  <div
                    v-for="(hs, idx) in previewStep.hotspots || []"
                    :key="idx"
                    class="absolute -translate-x-1/2 -translate-y-1/2 w-4 h-4 rounded-full border border-white bg-[#2563EB] text-white text-[9px] font-mono font-bold flex items-center justify-center shadow"
                    :style="{ left: `${hs.x_pct}%`, top: `${hs.y_pct}%` }"
                  >
                    {{ Number(idx) + 1 }}
                  </div>
                </div>

                <div class="text-[13px] font-bold text-[#111827] leading-snug">
                  {{ displayI18n(previewStep.title, editLang, '未命名步骤') }}
                </div>

                <p class="text-[11px] text-[#374151] leading-relaxed m-0 whitespace-pre-line">
                  {{ displayI18n(previewStep.instruction, editLang, '请填写操作说明') }}
                </p>

                <div
                  v-if="cleanedPitfall"
                  class="px-2 py-1.5 rounded-lg bg-[#FFFBF5] border border-[#EAECF0] border-l-[3px] border-l-[#D97706] flex items-start gap-1.5 text-[10px] text-[#374151]"
                >
                  <AlertTriangle class="w-3 h-3 text-[#D97706] shrink-0 mt-0.5" />
                  <span>{{ cleanedPitfall }}</span>
                </div>

                <div v-if="(previewStep.quick_faqs || []).length" class="pt-1.5 border-t border-[#EAECF0] flex flex-wrap gap-1">
                  <span
                    v-for="(fq, idx) in previewStep.quick_faqs"
                    :key="idx"
                    class="px-2 py-0.5 rounded-md bg-[#F5F6F8] border border-[#EAECF0] text-[9px] font-medium text-[#111827]"
                  >
                    {{ displayI18n(fq.q, editLang) }}
                  </span>
                </div>
              </div>

              <div v-if="previewStep.photo_check?.enabled" class="grid grid-cols-2 gap-1.5">
                <button
                  type="button"
                  class="h-8 rounded-lg border border-[#EAECF0] bg-white text-[10px] font-semibold text-[#111827] cursor-pointer"
                  @click="guideSubView = 'photo_check'"
                >
                  {{ editLang === 'zh' ? '拍照核验正误' : 'Photo Check' }}
                </button>
                <div class="h-8 rounded-lg bg-[#111827] text-white text-[10px] font-semibold flex items-center justify-center">
                  {{ editLang === 'zh' ? '下一步' : 'Next Step' }}
                </div>
              </div>
            </div>
            <div v-else class="bg-white border border-black/[0.06] rounded-xl p-6 text-center text-[11px] text-[#6B7280]">
              暂无步骤内容
            </div>
          </div>

          <!-- 1D. Photo Check & 10s Verification View -->
          <div v-else-if="guideSubView === 'photo_check'" class="p-2.5 space-y-2.5">
            <div v-if="previewStep?.photo_check?.enabled" class="bg-white border border-black/[0.06] rounded-[12px] p-3 space-y-2.5">
              <div class="flex items-center justify-between">
                <span class="text-[11.5px] font-bold text-[#111827]">
                  {{ editLang === 'zh' ? '接口安装正误核对' : 'Fitment Photo Check' }}
                </span>
                <span class="px-1.5 py-0.5 rounded bg-[#ECFDF5] text-[#059669] text-[9px] font-semibold">
                  AI 视觉质检
                </span>
              </div>

              <div class="grid grid-cols-2 gap-2">
                <div class="rounded-lg overflow-hidden border border-[#A7F3D0] bg-[#ECFDF5]/40">
                  <img
                    v-if="previewStep.photo_check.pass_ref_img_url"
                    v-owner-media="previewStep.photo_check.pass_ref_img_url"
                    alt=""
                    class="w-full h-16 object-cover bg-[#111827]"
                  />
                  <div class="px-2 py-1 text-[9.5px] font-semibold text-[#065F46]">✓ 正确示例</div>
                </div>
                <div class="rounded-lg overflow-hidden border border-[#FECACA] bg-[#FEF2F2]/40">
                  <img
                    v-if="previewStep.photo_check.fail_ref_img_url"
                    v-owner-media="previewStep.photo_check.fail_ref_img_url"
                    alt=""
                    class="w-full h-16 object-cover bg-[#111827]"
                  />
                  <div class="px-2 py-1 text-[9.5px] font-semibold text-[#991B1B]">× 常见错误</div>
                </div>
              </div>

              <div class="rounded-lg bg-[#F5F6F8] px-2.5 py-1.5 text-[10px] text-[#374151] leading-snug">
                {{ displayI18n(previewStep.photo_check.difference_highlight, editLang) }}
              </div>

              <!-- 10s Physical Verification Bar -->
              <div
                v-if="displayI18n(previewStep.photo_check.physical_verify_tip, editLang)"
                class="rounded-lg border border-[#BFDBFE] bg-[#EFF6FF]/60 px-2.5 py-2 flex items-center justify-between gap-2"
              >
                <span class="text-[9.5px] text-[#1E40AF] leading-snug">
                  {{ displayI18n(previewStep.photo_check.physical_verify_tip, editLang) }}
                </span>
                <span class="px-2 py-0.5 rounded bg-[#2563EB] text-white text-[9px] font-mono font-bold shrink-0">
                  10s
                </span>
              </div>

              <div class="space-y-1.5 pt-1">
                <div class="h-8 rounded-lg bg-[#111827] text-white text-[10.5px] font-semibold flex items-center justify-center">
                  确认已装到位，继续下一步
                </div>
                <div class="h-7 rounded-lg border border-[#EAECF0] text-[10px] text-[#2563EB] font-medium flex items-center justify-center">
                  {{ freeClaimSpares.length ? '零件破损 · 核实补件条件' : '联系购买店铺' }}
                </div>
              </div>
            </div>
            <div v-else class="bg-white border border-black/[0.06] rounded-[12px] p-5 text-center space-y-2">
              <div class="text-[11px] font-semibold text-[#111827]">本步骤暂未开启「拍照核验接口」</div>
              <div class="text-[10px] text-[#6B7280]">
                可在「进阶设置」中配置正误示例和核对说明。
              </div>
            </div>
          </div>

          <!-- 1E. Fault Detail View (Supports ALL Linked Fix Steps) -->
          <div v-else class="p-2.5 space-y-2">
            <div v-if="previewFault" class="space-y-2">
              <div class="bg-white border border-black/[0.06] rounded-[12px] p-2.5 flex items-start gap-2">
                <div class="px-2 py-1 rounded-md bg-[#F5F6F8] border border-[#EAECF0] flex items-center gap-1.5 shrink-0">
                  <span class="w-1.5 h-1.5 rounded-full" :class="ledDotClass(previewFault.led_anim_type)" />
                  <span class="text-[10px] font-mono font-bold text-[#111827]">
                    {{ previewFault.error_code }}
                  </span>
                </div>
                <div class="min-w-0 flex-1">
                  <div class="text-[12px] font-bold text-[#111827] leading-snug">
                    {{ displayI18n(previewFault.symptom_title, editLang, '未命名故障') }}
                  </div>
                  <div class="text-[10px] text-[#6B7280] mt-0.5 leading-snug">
                    {{ displayI18n(previewFault.symptom_desc, editLang) }}
                  </div>
                </div>
              </div>

              <div class="bg-white border border-black/[0.06] rounded-[12px] p-2.5 space-y-2">
                <div class="text-[10px] font-bold text-[#6B7280]">
                  {{ editLang === 'zh' ? '前置自检与关联修复步骤' : 'Prechecks & Linked Steps' }}
                </div>
                <ol class="space-y-1.5 m-0 p-0 list-none">
                  <li
                    v-for="(pq, idx) in previewFault.prechecks || []"
                    :key="idx"
                    class="flex items-start gap-2 text-[11px] text-[#111827]"
                  >
                    <span class="w-4 h-4 rounded-full bg-[#F5F6F8] border border-[#EAECF0] font-mono text-[9px] font-bold flex items-center justify-center shrink-0 mt-0.5">
                      {{ Number(idx) + 1 }}
                    </span>
                    <span class="leading-snug">{{ displayI18n(pq.q, editLang) }}</span>
                  </li>
                </ol>
                <div
                  v-if="linkedFixSteps.length"
                  class="pt-2 border-t border-[#EAECF0] space-y-1"
                >
                  <div
                    v-for="lstep in linkedFixSteps"
                    :key="lstep.step_id"
                    class="flex items-center justify-between gap-2 text-[10px]"
                  >
                    <span class="text-[#111827] font-semibold truncate">
                      {{ displayI18n(lstep.title, editLang) }}
                    </span>
                    <span class="text-[#2563EB] font-semibold shrink-0">查看图解 &gt;</span>
                  </div>
                </div>
              </div>
            </div>
            <div v-else class="bg-white border border-black/[0.06] rounded-xl p-6 text-center text-[11px] text-[#6B7280]">
              暂无故障排查卡
            </div>
          </div>
        </template>

        <!-- TAB 2: AI ASSISTANT -->
        <div v-else-if="activeTab === 'ai'" class="p-2.5 space-y-2.5">
          <div class="bg-white border border-black/[0.06] rounded-[12px] p-3 space-y-2">
            <div class="flex items-center gap-1.5">
              <div class="w-6 h-6 rounded-md bg-[#EFF6FF] border border-[#BFDBFE] flex items-center justify-center shrink-0">
                <Sparkles class="w-3 h-3 text-[#2563EB]" />
              </div>
              <span class="text-[11px] font-bold text-[#111827]">
                {{ editLang === 'zh' ? '官方智能分诊' : 'Official Smart Triage' }}
              </span>
            </div>
            <p class="text-[10px] text-[#6B7280] leading-relaxed m-0">
              {{
                editLang === 'zh'
                  ? '可以输入问题，也可以从本批次已有的标题开始。'
                  : 'Ask a question or select a title in this guide.'
              }}
            </p>
            <div class="flex flex-wrap gap-1.5">
              <span
                v-for="chip in aiQuickChips"
                :key="chip"
                class="px-2 py-1 rounded-lg bg-[#F5F6F8] border border-[#EAECF0] text-[10px] font-medium text-[#111827]"
              >
                {{ chip }}
              </span>
            </div>
          </div>

          <div class="bg-white border border-black/[0.06] rounded-[12px] p-2.5 space-y-1">
            <div class="text-[10px] font-semibold text-[#6B7280]">当前知识底座</div>
            <div class="text-[11px] text-[#111827]">
              {{ steps.length }} 个步骤 · {{ (content.fault_cards || []).length }} 张故障卡 · {{ commercialForm.spares.length }} 件配件
            </div>
          </div>
        </div>

        <!-- 只有明确开通且有编号的配件才预览申请入口。 -->
        <div v-else-if="activeTab === 'parts'" class="p-2.5 space-y-2.5 text-[11px]">
          <section v-if="freeClaimSpares.length" class="rounded-xl border border-[#EAECF0] bg-white p-3 space-y-2">
            <strong>{{ editLang === 'zh' ? '以下配件可提交店铺核实，费用以核实结果为准。' : 'Ask the seller to check availability and costs.' }}</strong>
            <p v-for="sp in freeClaimSpares" :key="sp.sku">
              {{ displayI18n(sp.name_i18n, editLang, sp.sku) }} · {{ sp.sku }}
            </p>
          </section>
          <p class="rounded-xl bg-white p-3">{{ contactSeller(editLang) }}</p>
        </div>

        <!-- TAB 4: SERVICE (Edge-to-Edge Header + Apple Support Inset Groups) -->
        <div v-else class="space-y-3 pb-3">
          <section class="bg-white px-3.5 py-3 border-b border-black/[0.06] flex items-start gap-2.5">
            <div class="w-8 h-8 rounded-[9px] bg-[#111827] text-white flex items-center justify-center font-mono text-[10px] font-bold shrink-0">
              {{ brandInitial }}
            </div>
            <div class="min-w-0 flex-1">
              <div class="flex items-center gap-1.5">
                <span class="text-[12px] font-bold text-[#111827] truncate">{{ brandName }}</span>
                <span class="text-[9.5px] font-medium text-[#2563EB] shrink-0">服务</span>
              </div>
              <div class="text-[10px] text-[#6B7280] truncate">{{ serviceModelLine }}</div>
            </div>
          </section>

          <div class="px-3 space-y-2.5">
            <div v-if="careSteps.length" class="bg-white border border-black/[0.06] rounded-[12px] p-2.5 flex items-center justify-between">
              <div>
                <div class="text-[11px] font-bold text-[#111827]">
                  {{ editLang === 'zh' ? '日常操作与保养' : 'Operation and care' }}
                </div>
                <div class="text-[9.5px] text-[#6B7280] font-mono">
                  {{ stepSummary(careSteps, editLang) }}
                </div>
              </div>
              <ChevronRight class="w-3.5 h-3.5 text-[#9CA3AF]" />
            </div>

            <div v-if="commercialForm.spares.length" class="bg-white border border-black/[0.06] rounded-[12px] divide-y divide-[#F1F3F5] px-2.5">
              <div
                v-for="sp in commercialForm.spares"
                :key="sp.sku"
                class="py-2 flex items-center justify-between gap-2"
              >
                <div class="flex items-center gap-2 min-w-0">
                  <img
                    v-if="sp.image_url"
                    v-owner-media="sp.image_url"
                    alt=""
                    class="w-7 h-7 rounded-md object-cover border border-[#EAECF0] shrink-0"
                  />
                  <div class="min-w-0">
                    <div class="text-[11px] font-semibold text-[#111827] truncate">
                      {{ displayI18n(sp.name_i18n, editLang, sp.sku) }}
                    </div>
                    <div class="text-[9px] font-mono text-[#9CA3AF]">SKU · {{ sp.sku }}</div>
                  </div>
                </div>
                <span class="text-[10px] font-semibold text-[#2563EB] shrink-0">
                  {{ editLang === 'zh' ? '查看 >' : 'View >' }}
                </span>
              </div>
            </div>

            <div v-if="commercialForm.service_commitments.length" class="bg-white border border-black/[0.06] rounded-[12px] p-2.5 space-y-2">
              <div class="text-[11px] font-bold text-[#111827]">
                {{ editLang === 'zh' ? '服务保障' : 'Service Commitments' }}
              </div>
              <div
                v-for="(item, idx) in commercialForm.service_commitments"
                :key="idx"
                class="flex items-start gap-2"
              >
                <ShieldCheck class="w-3.5 h-3.5 text-[#2563EB] shrink-0 mt-0.5" />
                <div class="min-w-0">
                  <div class="text-[10.5px] font-bold text-[#111827]">
                    {{ displayI18n(item.title, editLang) }}
                  </div>
                  <div class="text-[9px] text-[#6B7280] leading-snug">
                    {{ displayI18n(item.desc, editLang) }}
                  </div>
                </div>
              </div>
            </div>

            <div
              v-if="!crossBorderMode && (commercialForm.emergency_contact.phone || commercialForm.emergency_contact.email)"
              class="bg-white border border-black/[0.06] rounded-[12px] p-2.5 flex items-center justify-between gap-2"
            >
              <div class="min-w-0">
                <div class="text-[11px] font-bold text-[#111827] truncate">
                  {{
                    commercialForm.emergency_contact.label ||
                    (editLang === 'zh' ? '官方售后技术专线' : 'Official Support')
                  }}
                </div>
                <div class="text-[10px] font-mono text-[#6B7280] truncate">
                  {{
                    crossBorderMode
                      ? commercialForm.emergency_contact.email || commercialForm.emergency_contact.phone
                      : commercialForm.emergency_contact.phone || commercialForm.emergency_contact.email
                  }}
                </div>
              </div>
              <span class="px-2 py-1 rounded-md bg-[#111827] text-white text-[9.5px] font-semibold shrink-0">
                {{ editLang === 'zh' ? '复制' : 'Copy' }}
              </span>
            </div>

            <p class="text-[11px]">{{ contactSeller(editLang) }}</p>
            <div class="px-1 text-[10px] text-[#6B7280] leading-relaxed text-center">{{ previewNoticeText }}</div>
          </div>
        </div>
      </div>

      <!-- Simulator H5 Bottom 4-Tab Bar -->
      <nav class="h-12 shrink-0 bg-white border-t border-black/[0.06] grid grid-cols-4">
        <button
          type="button"
          class="flex flex-col items-center justify-center gap-0.5 cursor-pointer transition"
          :class="activeTab === 'guide' ? 'text-[#2563EB]' : 'text-[#6B7280] hover:text-[#111827]'"
          @click="onClickGuideTab"
        >
          <Wrench class="w-3.5 h-3.5" />
          <span class="text-[10px] font-semibold leading-none">{{ editLang === 'zh' ? '指南' : 'Guide' }}</span>
        </button>
        <button
          type="button"
          class="flex flex-col items-center justify-center gap-0.5 cursor-pointer transition"
          :class="activeTab === 'ai' ? 'text-[#2563EB]' : 'text-[#6B7280] hover:text-[#111827]'"
          @click="activeTab = 'ai'"
        >
          <Sparkles class="w-3.5 h-3.5" />
          <span class="text-[10px] font-semibold leading-none">{{ editLang === 'zh' ? 'AI助手' : 'AI Help' }}</span>
        </button>
        <button
          type="button"
          class="flex flex-col items-center justify-center gap-0.5 cursor-pointer transition"
          :class="activeTab === 'parts' ? 'text-[#2563EB]' : 'text-[#6B7280] hover:text-[#111827]'"
          @click="activeTab = 'parts'"
        >
          <PackageCheck class="w-3.5 h-3.5" />
          <span class="text-[10px] font-semibold leading-none">{{ editLang === 'zh' ? '补件' : 'Spares' }}</span>
        </button>
        <button
          type="button"
          class="flex flex-col items-center justify-center gap-0.5 cursor-pointer transition"
          :class="activeTab === 'service' ? 'text-[#2563EB]' : 'text-[#6B7280] hover:text-[#111827]'"
          @click="activeTab = 'service'"
        >
          <ShieldCheck class="w-3.5 h-3.5" />
          <span class="text-[10px] font-semibold leading-none">{{ editLang === 'zh' ? '服务' : 'Service' }}</span>
        </button>
      </nav>
    </div>
  </div>
</template>

<script setup lang="ts">
import { vOwnerMedia } from './ownerMedia'
import {
  AlertTriangle,
  ArrowRight,
  ChevronRight,
  Globe,
  PackageCheck,
  Search,
  ShieldCheck,
  Sparkles,
  Wrench,
} from 'lucide-vue-next'
import { computed, ref, watch } from 'vue'
import { guidePrompts, stepSummary, contactSeller, safetyNotice } from '@shared/task-runner/legacyPresentation'
import type { WorkspaceGuide, WorkspaceProduct } from '../../types'
import {
  displayI18n,
  type CommercialFormState,
  type GuideEditLang,
  type GuidePreviewSubView,
  type OutlineSelection,
  type PreviewTab,
} from './types'

const props = defineProps<{
  product: WorkspaceProduct | null
  activeGuide: WorkspaceGuide | null
  content: Record<string, any>
  commercialForm: CommercialFormState
  selection: OutlineSelection
  editLang: GuideEditLang
  brandName: string
  crossBorderMode?: boolean
}>()

defineEmits<{
  (e: 'update:editLang', lang: GuideEditLang): void
}>()

const activeTab = ref<PreviewTab>('guide')
const guideSubView = ref<GuidePreviewSubView>('step')
const clickedFaultIdx = ref<number | null>(null)
const clickedStep = ref<string | null>(null)

function openScene(scene: string) {
  clickedStep.value = steps.value.find(step => step.scene === scene)?.step_id || null
  guideSubView.value = 'step'
}

function showInstallPreview() {
  if (unboxingItems.value.length || props.content?.spec_options?.length) guideSubView.value = 'unboxing'
  else openScene('unboxing_install')
}

const guideSubViewPills = computed<Array<{ value: GuidePreviewSubView; label: string }>>(() =>
  props.editLang === 'en'
    ? [
        { value: 'home', label: 'Home' },
        { value: 'unboxing', label: 'Check' },
        { value: 'step', label: 'Step' },
        { value: 'photo_check', label: 'Photo' },
        { value: 'fault', label: 'Fault' },
      ]
    : [
        { value: 'home', label: '首页' },
        { value: 'unboxing', label: '开箱' },
        { value: 'step', label: '当前步' },
        { value: 'photo_check', label: '拍照比对' },
        { value: 'fault', label: '当前故障' },
      ],
)

watch(
  () => [props.selection.kind, 'index' in props.selection ? props.selection.index : -1],
  ([kind]) => {
    clickedFaultIdx.value = null
    clickedStep.value = null
    if (kind === 'step') {
      activeTab.value = 'guide'
      guideSubView.value = 'step'
    } else if (kind === 'unboxing') {
      activeTab.value = 'guide'
      guideSubView.value = 'unboxing'
    } else if (kind === 'fault') {
      activeTab.value = 'guide'
      guideSubView.value = 'fault'
    } else if (kind === 'spare') {
      activeTab.value = 'parts'
    } else if (kind === 'settings') {
      activeTab.value = 'service'
    }
  },
  { immediate: true },
)

function onClickGuideTab() {
  if (activeTab.value === 'guide') {
    guideSubView.value = guideSubView.value === 'home' ? 'step' : 'home'
  } else {
    activeTab.value = 'guide'
    guideSubView.value = 'home'
  }
}

function openFaultPreview(idx: number) {
  clickedFaultIdx.value = idx
  guideSubView.value = 'fault'
}

const brandInitial = computed(() => (props.brandName || 'AK').slice(0, 2).toUpperCase())
const shortBrand = computed(() => {
  const raw = (props.brandName || '').trim()
  return raw.length > 6 ? raw.slice(0, 6) : raw || '官方'
})

const serviceModelLine = computed(() => {
  if (!props.product) return ''
  const name = displayI18n(props.product.name_i18n, props.editLang).trim()
  const model = (props.product.model_code || '').trim()
  if (!model) return name
  if (name.toLowerCase().includes(model.toLowerCase())) return name
  return name ? `${name} · ${model}` : model
})

const unboxingItems = computed<any[]>(() => props.content?.unboxing_items || [])
const steps = computed<any[]>(() => props.content?.steps || [])
const installSteps = computed(() => steps.value.filter((s) => s.scene === 'unboxing_install'))
const careSteps = computed(() => steps.value.filter((s) => s.scene === 'daily_operation'))

const previewStepIndex = computed(() => {
  const clicked = steps.value.findIndex(step => step.step_id === clickedStep.value)
  if (clicked >= 0) return clicked
  if (props.selection.kind === 'step' && steps.value[props.selection.index]) {
    return props.selection.index
  }
  return 0
})
const previewStep = computed(() => steps.value[previewStepIndex.value] || null)

const sceneSteps = computed(() => steps.value.filter(s => s.scene === previewStep.value?.scene))
const scenePosition = computed(() => sceneSteps.value.indexOf(previewStep.value) + 1)
const cleanedPitfall = computed(() => {
  const raw = displayI18n(previewStep.value?.pitfall_tip, props.editLang)
  return raw.replace(/^[⚠️⚠❗!\s]+/u, '').trim()
})

const previewFault = computed(() => {
  const faults = props.content?.fault_cards || []
  if (clickedFaultIdx.value !== null && faults[clickedFaultIdx.value]) {
    return faults[clickedFaultIdx.value]
  }
  if (props.selection.kind === 'fault' && faults[props.selection.index]) {
    return faults[props.selection.index]
  }
  return faults[0] || null
})

const linkedFixSteps = computed(() => {
  const refs: string[] = previewFault.value?.fix_steps_ref || []
  if (!refs.length) return []
  return refs
    .map((id) => steps.value.find((s) => s.step_id === id))
    .filter(Boolean)
})

const freeClaimSpares = computed(() =>
  (props.commercialForm.spares || []).filter((sp) => sp.allow_free_claim === true && sp.sku?.trim()),
)
const aiQuickChips = computed(() => guidePrompts(
  (props.content?.fault_cards || []).map((card: any) => displayI18n(card.symptom_title, props.editLang)),
  [...installSteps.value, ...careSteps.value].map(step => displayI18n(step.title, props.editLang)),
))
const previewNoticeText = computed(() => safetyNotice(props.commercialForm, props.editLang))

function ledDotClass(animType: string): string {
  if (animType === 'red_fast_blink_3') return 'ak-led-fast-3'
  if (animType === 'red_green_alt') return 'ak-led-alt'
  return animType === 'red_solid' ? 'ak-led-solid' : 'hidden'
}
</script>
