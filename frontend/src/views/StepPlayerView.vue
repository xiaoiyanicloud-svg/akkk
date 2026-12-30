<template>
  <div v-if="store.product && currentStep" class="px-4 pt-3.5 space-y-3.5 pb-[calc(92px+env(safe-area-inset-bottom))]">
    <!-- 1. Minimalist Progress Text + Directory Button + 3px Bar -->
    <div class="space-y-1.5">
      <div class="flex items-center justify-between gap-2 text-xs font-semibold text-[#6B7280] tabular-nums">
        <span>{{ stepProgressText }}</span>
        <button
          type="button"
          class="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-white border border-black/[0.08] text-[#111827] text-[11px] font-semibold hover:bg-[#F9FAFB] transition cursor-pointer"
          @click="showDirectory = true"
        >
          <ListOrdered class="w-3.5 h-3.5 text-[#2563EB]" />
          <span>{{ store.lang === 'zh' ? '目录' : store.lang === 'de' ? 'Übersicht' : 'Steps' }}</span>
        </button>
      </div>
      <div class="h-[3px] w-full rounded-full bg-black/[0.06] overflow-hidden">
        <div
          class="h-full bg-[#111827] rounded-full transition-all duration-200"
          :style="{ width: `${progressPercent}%` }"
        />
      </div>
    </div>

    <!-- Quiet Spec Switcher (if multiple installation specs) -->
    <div
      v-if="(store.activeBatch?.content.spec_options.length || 0) > 1 && scene === 'unboxing_install'"
      class="grid grid-cols-2 gap-1.5"
    >
      <button
        v-for="sp in store.activeBatch?.content.spec_options || []"
        :key="sp.key"
        type="button"
        class="px-2.5 py-2 rounded-[10px] text-[11px] font-semibold border truncate transition text-center"
        :class="
          store.selectedSpec === sp.key
            ? 'border-[#111827] bg-white text-[#111827]'
            : 'border-black/[0.06] bg-white/70 text-[#6B7280] hover:text-[#111827]'
        "
        @click="store.selectSpec(sp.key)"
      >
        {{ store.tText(sp.label) }}
      </button>
    </div>

    <!-- 2. Single Clean White Step Card -->
    <article class="ak-grouped-list p-4 space-y-4">
      <!-- Top Visual Stage (12px radius, click to fullscreen zoom) -->
      <div v-if="currentStep.video_url || currentStep.poster_url" class="rounded-[12px] overflow-hidden border border-black/[0.06]">
        <InlineMicroVideo :step="currentStep" @zoom="openDiagramZoom" />
      </div>

      <!-- Bold Action Instruction -->
      <h2 class="text-[17px] font-bold text-[#111827] leading-snug tracking-[-0.015em] m-0">
        {{ cleanStepTitle }}
      </h2>

      <!-- Concise 2-3 Key Points -->
      <div v-if="keyPoints.length > 1" class="space-y-2.5">
        <div
          v-for="(clause, cIdx) in keyPoints"
          :key="cIdx"
          class="flex items-start gap-2.5 text-[14px] text-[#374151] leading-relaxed"
        >
          <span class="mt-0.5 w-5 h-5 rounded-full bg-[#F5F6F8] border border-black/[0.06] text-[#111827] font-mono text-[11px] font-bold flex items-center justify-center shrink-0 tabular-nums">
            {{ cIdx + 1 }}
          </span>
          <span>{{ clause }}</span>
        </div>
      </div>
      <p v-else class="text-[14px] text-[#374151] leading-relaxed m-0">
        {{ store.tText(currentStep.instruction) }}
      </p>

      <!-- Lightweight Pitfall Callout -->
      <div
        v-if="currentStep.pitfall_tip"
        class="px-3 py-2.5 rounded-[10px] bg-[#FFFBF5] border border-black/[0.06] border-l-[3px] border-l-[#D97706] flex items-start gap-2 text-xs text-[#374151] leading-relaxed"
      >
        <AlertTriangle class="w-4 h-4 text-[#D97706] shrink-0 mt-0.5" />
        <span>{{ store.tText(currentStep.pitfall_tip).replace(/^[⚠️\s]+/, '') }}</span>
      </div>

      <!-- Integrated Connector Fit Check (Clean Thumbnails + Outline CTA) -->
      <div
        v-if="currentStep.photo_check?.enabled && !inspectResult"
        class="pt-3.5 border-t border-[#F1F3F5] space-y-2.5"
      >
        <div class="text-xs font-semibold text-[#111827]">{{ t('step.photoCardTitle') }}</div>

        <div class="grid grid-cols-2 gap-2.5">
          <button
            type="button"
            class="text-left rounded-[10px] overflow-hidden border border-black/[0.08] bg-[#F5F6F8] hover:border-[#111827] transition"
            @click="openRefZoom(currentStep.photo_check.pass_ref_img_url)"
          >
            <img
              :src="currentStep.photo_check.pass_ref_img_url"
              alt=""
              class="w-full h-22 object-cover bg-slate-900"
            />
            <div class="px-2 py-1.5 text-[11px] font-semibold text-[#111827] flex items-center gap-1 bg-white border-t border-[#F1F3F5]">
              <Check class="w-3 h-3 text-[#2563EB] shrink-0" />
              <span>{{ store.lang === 'zh' ? '正确示例' : store.lang === 'de' ? 'Korrekt' : 'Correct Fit' }}</span>
            </div>
          </button>

          <button
            type="button"
            class="text-left rounded-[10px] overflow-hidden border border-black/[0.08] bg-[#F5F6F8] hover:border-[#111827] transition"
            @click="openRefZoom(currentStep.photo_check.fail_ref_img_url)"
          >
            <img
              :src="currentStep.photo_check.fail_ref_img_url"
              alt=""
              class="w-full h-22 object-cover bg-slate-900"
            />
            <div class="px-2 py-1.5 text-[11px] font-semibold text-[#6B7280] flex items-center gap-1 bg-white border-t border-[#F1F3F5]">
              <span class="text-[#B91C1C] font-bold">×</span>
              <span>{{ store.lang === 'zh' ? '常见错误' : store.lang === 'de' ? 'Fehler' : 'Common Mistake' }}</span>
            </div>
          </button>
        </div>

        <p class="text-[11px] text-[#6B7280] leading-relaxed m-0">
          {{ store.tText(currentStep.photo_check.difference_highlight) }}
        </p>

        <button
          type="button"
          class="w-full h-10 rounded-[10px] bg-[#F5F6F8] hover:bg-black/[0.05] text-[#111827] font-semibold text-xs flex items-center justify-center gap-1.5 transition cursor-pointer"
          @click="showCamera = true"
        >
          <Camera class="w-4 h-4 text-[#2563EB]" />
          <span>{{ store.lang === 'zh' ? '拍照核验接口' : store.lang === 'de' ? 'Anschluss prüfen' : 'Verify Connector Photo' }}</span>
        </button>
      </div>

      <!-- Quiet Auxiliary Help & Consumable Row -->
      <div class="pt-3.5 border-t border-[#F1F3F5] space-y-2.5">
        <QuickFaqChips :step-id="currentStep.step_id" :scene="scene" :faqs="currentStep.quick_faqs" />

        <div class="flex items-center gap-2">
          <button
            type="button"
            class="flex-1 h-10 px-3 rounded-[10px] bg-[#F5F6F8] hover:bg-black/[0.05] text-[#111827] font-semibold text-xs inline-flex items-center justify-center gap-1.5 transition cursor-pointer"
            @click="showAsk = true"
          >
            <MessageSquare class="w-3.5 h-3.5 text-[#2563EB] shrink-0" />
            <span>{{ t('step.askBtn') }}</span>
          </button>

          <button
            v-if="currentStep.linked_fault_id"
            type="button"
            class="flex-1 h-10 px-3 rounded-[10px] bg-[#F5F6F8] hover:bg-black/[0.05] text-[#111827] font-semibold text-xs inline-flex items-center justify-center gap-1.5 transition cursor-pointer"
            @click="jumpFault(currentStep.linked_fault_id)"
          >
            <HelpCircle class="w-3.5 h-3.5 text-[#6B7280] shrink-0" />
            <span>{{ t('step.stuck') }}</span>
          </button>
        </div>

        <!-- Consumable Reorder Row (Physically Hidden under AMAZON_PURE_SUPPORT or hide_external_links) -->
        <div
          v-if="currentStep.consumable_reorder && !store.hideExternalLinks"
          class="px-3 py-2.5 rounded-[10px] bg-[#F9FAFB] border border-black/[0.06] flex items-center justify-between gap-2.5"
        >
          <div class="min-w-0">
            <div class="text-xs font-semibold text-[#111827] truncate">{{ currentStep.consumable_reorder.title }}</div>
            <div class="text-[11px] text-[#6B7280] truncate mt-0.5">{{ currentStep.consumable_reorder.subtitle }}</div>
          </div>
          <a
            :href="currentStep.consumable_reorder.url"
            target="_blank"
            rel="noopener"
            class="shrink-0 text-xs font-semibold text-[#2563EB] inline-flex items-center gap-0.5 hover:text-blue-700"
            @click="onConsumableClick"
          >
            <span>{{ currentStep.consumable_reorder.cta }}</span>
            <ChevronRight class="w-3.5 h-3.5" />
          </a>
        </div>
      </div>
    </article>

    <!-- AI / Manual Inspection Verdict Card -->
    <CompareVerdictCard
      v-if="inspectResult"
      :result="inspectResult"
      :photo-config="currentStep.photo_check"
      @retake="showCamera = true"
      @confirm-pass="onConfirmInspectPass"
      @zoom-image="openRefZoom"
    />

    <!-- Completion Confirmation Card (Minimalist Flat White + Left Accent) -->
    <div
      v-if="completedAll"
      ref="completionBannerEl"
      class="ak-grouped-list p-4 border-l-[3px] border-l-[#2563EB] space-y-2.5"
    >
      <div class="flex items-center gap-2 text-sm font-bold text-[#111827]">
        <Check v-if="completionConfirmed" class="w-4 h-4 stroke-[2.5] text-[#2563EB]" />
        <CheckCircle2 v-else class="w-4 h-4 text-[#2563EB]" />
        <span>
          {{
            completionConfirmed
              ? (store.lang === 'zh'
                  ? '你已确认本次操作完成'
                  : store.lang === 'de'
                    ? 'Abschluss bestätigt!'
                    : 'Completion Confirmed!')
              : (store.lang === 'zh'
                  ? '已看到最后一步，请先确认实际结果'
                  : store.lang === 'de'
                    ? 'Letzter Schritt erreicht — bitte bestätigen'
                    : 'Last step viewed — please confirm result')
          }}
        </span>
      </div>
      <div class="text-xs text-[#6B7280] leading-relaxed">
        {{
          completionConfirmed
            ? (store.lang === 'zh'
                ? '再次扫码即可查看当前指南，遇到问题请先停止操作并联系店铺。'
                : store.lang === 'de'
                  ? 'Bei Problemen bitte stoppen und den Händler kontaktieren.'
                  : 'Scan again for the current guide. If there is a problem, stop and contact your seller.')
            : (store.lang === 'zh'
                ? '仅浏览步骤不会自动计入完成，请在核对无异常后点击确认。'
                : store.lang === 'de'
                  ? 'Lesen allein zählt nicht als abgeschlossen. Bitte bestätigen Sie das Ergebnis.'
                  : 'Viewing the last step does not mark completion automatically. Confirm once verified.')
        }}
      </div>
      <div class="flex flex-wrap gap-2 pt-1">
        <button
          v-if="!completionConfirmed"
          type="button"
          class="px-3.5 min-h-14 rounded-[10px] bg-[#111827] text-white text-xs font-bold cursor-pointer"
          :disabled="savingResult"
          @click="confirmCompletionResult"
        >
          {{ store.lang === 'zh' ? '确认已完成' : store.lang === 'de' ? 'Abschluss bestätigen' : 'Confirm Result' }}
        </button>
        <button
          type="button"
          class="px-3.5 py-2 rounded-[10px] bg-[#111827] text-white text-xs font-bold cursor-pointer"
          :class="!completionConfirmed ? 'bg-white! text-[#111827]! border border-[#EAECF0]' : ''"
          @click="pushSub('')"
        >
          {{ store.lang === 'zh' ? '返回主页' : store.lang === 'de' ? 'Zur Startseite' : 'Back to Home' }}
        </button>
        <button
          type="button"
          class="px-3.5 py-2 rounded-[10px] bg-white border border-[#EAECF0] text-[#111827] text-xs font-semibold cursor-pointer"
          v-if="store.activeBatch?.content.fault_cards.length"
          @click="pushSub('/faults')"
        >
          {{ store.lang === 'zh' ? '遇到异常去排查' : store.lang === 'de' ? 'Fehlerhilfe' : 'Troubleshoot' }}
        </button>
      </div>
    </div>

    <!-- Fixed Bottom Navigation Bar (Wet-Hand >= 56px + Safe-Area) -->
    <div class="fixed bottom-0 inset-x-0 z-20 flex justify-center pointer-events-none">
      <div class="w-full max-w-[430px] bg-white/92 backdrop-blur-md border-t border-black/[0.06] px-4 pt-2.5 pb-[calc(10px+env(safe-area-inset-bottom))] flex gap-2 pointer-events-auto">
        <button
          v-if="stepIdx > 0"
          type="button"
          class="min-h-14 px-4 rounded-[12px] border border-black/[0.08] bg-white hover:bg-[#F5F6F8] text-[#111827] font-semibold text-xs shrink-0 transition cursor-pointer"
          @click="goPrev"
        >
          {{ t('step.prev') }}
        </button>

        <button
          type="button"
          class="min-h-14 flex-1 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white font-bold text-sm active:scale-[0.99] transition flex items-center justify-center cursor-pointer"
          @click="goNext"
        >
          <span>{{ primaryActionLabel }}</span>
        </button>
      </div>
    </div>

    <DiagramHotspotModal
      v-model:show="showZoom"
      :step-id="currentStep.step_id"
      :poster-url="currentStep.poster_url"
      :hotspots="currentStep.hotspots"
      :image-url="zoomImageUrl"
    />
    <StepAskDrawer
      v-model:show="showAsk"
      :step-id="currentStep.step_id"
      :step-title="cleanStepTitle"
      :faqs="currentStep.quick_faqs"
    />
    <GuidedCameraModal
      v-model:show="showCamera"
      :step-id="currentStep.step_id"
      :photo-check="currentStep.photo_check"
      :fault-id="currentStep.linked_fault_id || null"
      @uploaded="onPhotoUploaded"
      @claimed="onStepClaimed"
    />

    <!-- Step Directory Overview Drawer -->
    <van-popup
      v-model:show="showDirectory"
      teleport="body"
      position="bottom"
      round
      class="max-w-[430px] mx-auto rounded-t-2xl!"
      :overlay-style="{ background: 'rgba(17, 24, 39, 0.45)' }"
    >
      <div class="p-4 pb-[calc(18px+env(safe-area-inset-bottom))] bg-white space-y-3 max-h-[75vh] flex flex-col">
        <div class="flex items-center justify-between gap-2 shrink-0">
          <h3 class="text-[15px] font-bold text-[#111827] m-0">
            {{
              store.lang === 'zh'
                ? `步骤目录（共 ${steps.length} 步）`
                : store.lang === 'de'
                  ? `Schritte (${steps.length})`
                  : `All Steps (${steps.length})`
            }}
          </h3>
          <button
            type="button"
            aria-label="Close"
            class="w-8 h-8 rounded-full bg-[#F5F6F8] text-[#6B7280] hover:text-[#111827] flex items-center justify-center cursor-pointer"
            @click="showDirectory = false"
          >
            <X class="w-4 h-4" />
          </button>
        </div>

        <div class="ak-grouped-list divide-y divide-[#F1F3F5] overflow-y-auto">
          <button
            v-for="(st, idx) in steps"
            :key="st.step_id"
            type="button"
            class="w-full px-3.5 py-3 text-left flex items-center justify-between gap-2.5 transition cursor-pointer"
            :class="idx === stepIdx ? 'bg-[#F5F6F8]' : 'bg-white active:bg-[#F9FAFB]'"
            @click="jumpToStep(idx)"
          >
            <div class="flex items-center gap-2.5 min-w-0">
              <span
                class="w-6 h-6 rounded-full text-[11px] font-mono font-bold flex items-center justify-center shrink-0 tabular-nums"
                :class="
                  idx === stepIdx
                    ? 'bg-[#111827] text-white'
                    : isStepDone(st.step_id)
                      ? 'bg-blue-50 text-[#2563EB]'
                      : 'bg-[#F5F6F8] text-[#6B7280]'
                "
              >
                <Check v-if="isStepDone(st.step_id) && idx !== stepIdx" class="w-3.5 h-3.5 stroke-[2.5]" />
                <span v-else>{{ idx + 1 }}</span>
              </span>
              <div class="min-w-0">
                <div class="text-[13px] font-semibold text-[#111827] truncate">
                  {{ formatRawTitle(st.title) }}
                </div>
                <div v-if="Number.isInteger(st.estimated_mins) && Number(st.estimated_mins) > 0" class="text-[11px] text-[#6B7280] tabular-nums">
                  {{
                    store.lang === 'zh'
                      ? `预计 ${st.estimated_mins} 分钟`
                      : `~${st.estimated_mins} min`
                  }}
                </div>
              </div>
            </div>
            <span
              v-if="idx === stepIdx"
              class="shrink-0 text-[11px] font-semibold text-[#2563EB]"
            >
              {{ store.lang === 'zh' ? '当前' : store.lang === 'de' ? 'Aktuell' : 'Current' }}
            </span>
          </button>
        </div>
      </div>
    </van-popup>

    <!-- Minimalist Install Completion Sheet -->
    <van-popup
      v-model:show="showCompletionSheet"
      teleport="body"
      position="bottom"
      round
      class="max-w-[430px] mx-auto rounded-t-2xl!"
      :overlay-style="{ background: 'rgba(17, 24, 39, 0.5)' }"
    >
      <div class="p-5 pb-[calc(20px+env(safe-area-inset-bottom))] bg-white space-y-4">
        <div class="flex items-start justify-between gap-2">
          <div class="flex items-center gap-2.5">
            <div class="w-10 h-10 rounded-full bg-blue-50 text-[#2563EB] flex items-center justify-center shrink-0">
              <CheckCircle2 class="w-5 h-5" />
            </div>
            <div>
              <h3 v-if="completionConfirmed" class="text-[16px] font-bold text-[#111827] m-0">
                {{ store.lang === 'zh' ? '已收到你的确认' : store.lang === 'de' ? 'Bestätigt' : 'Confirmed' }}
              </h3>
              <h3 v-else class="text-[16px] font-bold text-[#111827] m-0">
                {{
                  scene === 'daily_operation'
                    ? (store.lang === 'zh'
                        ? '已看完本轮保养步骤，请核对结果'
                        : store.lang === 'de'
                          ? 'Pflegeschritte gelesen — bitte Ergebnis prüfen'
                          : 'Care steps viewed — please verify result')
                    : (store.lang === 'zh'
                        ? '已看到最后一步，请确认是否完成'
                        : store.lang === 'de'
                          ? 'Letzter Schritt erreicht — bitte bestätigen'
                          : 'Reached last step — please confirm result')
                }}
              </h3>
              <p v-if="!completionConfirmed" class="text-xs text-[#6B7280] mt-0.5 mb-0">
                {{
                  scene === 'daily_operation'
                    ? (store.lang === 'zh'
                        ? '看完步骤不代表机器已恢复正常，请按提示确认实际效果'
                        : store.lang === 'de'
                          ? 'Lesen allein bestätigt keine Wartung. Bitte Ergebnis prüfen.'
                          : 'Viewing steps does not confirm completion. Verify the actual result.')
                    : (store.lang === 'zh'
                        ? '请按步骤核对实际结果。仍有问题时，先停止操作并联系店铺。'
                        : store.lang === 'de'
                          ? 'Bitte bestätigen Sie erst, wenn alles ordnungsgemäß funktioniert.'
                          : 'Confirm below only after verifying normal operation.')
                }}
              </p>
            </div>
          </div>
          <button
            type="button"
            aria-label="Close"
            class="w-7 h-7 rounded-full bg-[#F5F6F8] text-[#6B7280] flex items-center justify-center shrink-0 cursor-pointer"
            @click="showCompletionSheet = false"
          >
            <X class="w-4 h-4" />
          </button>
        </div>

        <button
          v-if="!completionConfirmed"
          type="button"
          class="w-full min-h-14 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white font-bold text-sm flex items-center justify-center gap-1.5 cursor-pointer transition"
          :disabled="savingResult"
          @click="confirmCompletionResult"
        >
          <CheckCircle2 class="w-4 h-4 text-[#38BDF8]" />
          <span>
            {{
              scene === 'unboxing_install'
                ? (store.lang === 'zh' ? '我已确认安装完成并检查无异常' : store.lang === 'de' ? 'Einbau erfolgreich abgeschlossen' : 'Confirm Setup Complete')
                : scene === 'fault_diagnosis'
                  ? (store.lang === 'zh' ? '我已确认问题已恢复' : store.lang === 'de' ? 'Problem ist behoben' : 'Confirm Issue Resolved')
                  : (store.lang === 'zh' ? '我已核对本轮操作结果' : store.lang === 'de' ? 'Ergebnis geprüft' : 'Confirm Care Checked')
            }}
          </span>
        </button>

        <button
          v-else
          type="button"
          class="w-full min-h-14 rounded-[12px] bg-[#111827] hover:bg-slate-800 text-white font-bold text-sm flex items-center justify-center gap-1.5 cursor-pointer transition"
          @click="openCareEntry"
        >
          <BookmarkCheck class="w-4 h-4 text-[#38BDF8]" />
          <span>
            {{
              hasDailyCareSteps && scene !== 'daily_operation'
                ? (store.lang === 'zh' ? '查看日常操作与保养' : store.lang === 'de' ? 'Bedienung und Pflege' : 'View use and care')
                : (store.lang === 'zh' ? '查看服务与联系方式' : store.lang === 'de' ? 'Service und Kontakt' : 'Service and contact')
            }}
          </span>
        </button>

        <div class="grid gap-2" :class="{ 'grid-cols-2': store.activeBatch?.content.fault_cards.length }">
          <button
            v-if="store.activeBatch?.content.fault_cards.length"
            type="button"
            class="min-h-14 rounded-[12px] border border-[#EAECF0] bg-[#F5F6F8] text-[#111827] font-semibold text-xs flex items-center justify-center cursor-pointer"
            @click="goFromCompletion('/faults')"
          >
            {{
              store.lang === 'zh'
                ? '查看故障排查'
                : store.lang === 'de'
                  ? 'Problem? Fehlerhilfe'
                  : 'Issue? Troubleshoot'
            }}
          </button>
          <button
            type="button"
            class="h-11 rounded-[12px] border border-[#EAECF0] bg-white text-[#6B7280] font-semibold text-xs flex items-center justify-center cursor-pointer"
            @click="goFromCompletion('')"
          >
            {{ store.lang === 'zh' ? '返回指南主页' : store.lang === 'de' ? 'Zur Startseite' : 'Back to Home' }}
          </button>
        </div>
      </div>
    </van-popup>
  </div>

  <div v-else-if="store.product" class="px-4 pt-6 pb-10">
    <div class="ak-grouped-list p-5 text-center space-y-3">
      <div class="text-sm font-bold text-[#111827]">
        {{
          store.lang === 'zh'
            ? '当前批次暂无该场景引导步骤'
            : store.lang === 'de'
              ? 'Keine Schritte für diese Ansicht verfügbar'
              : 'No steps available for this view'
        }}
      </div>
      <p class="text-xs text-[#6B7280] m-0">
        {{
          store.lang === 'zh'
            ? '请核对产品和规格，或回到原订单联系购买店铺。'
            : store.lang === 'de'
              ? 'Kehren Sie zur Startseite zurück, um Einrichtung oder Hilfe zu öffnen.'
              : 'Return to Guide Home to browse setup, troubleshooting, or support.'
        }}
      </p>
      <button
        type="button"
        class="px-4 py-2.5 rounded-[12px] bg-[#111827] text-white text-xs font-bold cursor-pointer"
        @click="pushSub('')"
      >
        {{ store.lang === 'zh' ? '返回指南主页' : store.lang === 'de' ? 'Zur Startseite' : 'Back to Guide Home' }}
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { AlertTriangle, BookmarkCheck, Camera, Check, CheckCircle2, ChevronRight, HelpCircle, ListOrdered, MessageSquare, X } from 'lucide-vue-next'
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue'
import { showToast } from 'vant'
import { useLegacyOutcome } from '../utils/useLegacyOutcome'
import { useI18n } from 'vue-i18n'
import { useRoute, useRouter } from 'vue-router'
import CompareVerdictCard from '../components/CompareVerdictCard.vue'
import DiagramHotspotModal from '../components/DiagramHotspotModal.vue'
import GuidedCameraModal from '../components/GuidedCameraModal.vue'
import InlineMicroVideo from '../components/InlineMicroVideo.vue'
import QuickFaqChips from '../components/QuickFaqChips.vue'
import StepAskDrawer from '../components/StepAskDrawer.vue'
import { useGuideStore } from '../stores/useGuideStore'
import type { H5ClaimTicket, SceneMode, StepPhotoCheckResult } from '../types/guide'
import { trackH5Event } from '../utils/telemetryQueue'
import { preloadNextStep } from '../utils/useNextStepPreload'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()
const store = useGuideStore()

const stepIdx = ref(0)
const showZoom = ref(false)
const zoomImageUrl = ref('')
const showAsk = ref(false)
const showCamera = ref(false)
const showDirectory = ref(false)
const showCompletionSheet = ref(false)
const completedAll = ref(false)
const completionConfirmed = ref(false)
const completedStepIds = ref<string[]>([])
const inspectResult = ref<StepPhotoCheckResult | null>(null)
const completionBannerEl = ref<HTMLElement | null>(null)

const scene = computed<SceneMode>(() => (route.params.scene as SceneMode) || 'unboxing_install')
const { saving: savingResult, record } = useLegacyOutcome(() => scene.value)
const steps = computed(() => store.stepsForScene(scene.value))
const currentStep = computed(() => {
  if (!steps.value.length) return undefined
  const idx = Math.max(0, Math.min(steps.value.length - 1, stepIdx.value))
  return steps.value[idx]
})
const hasDailyCareSteps = computed(() => store.stepsForScene('daily_operation').length > 0)

const progressPercent = computed(() => {
  const total = Math.max(1, steps.value.length)
  return Math.round(((stepIdx.value + 1) / total) * 100)
})

const stepProgressText = computed(() => {
  const cur = stepIdx.value + 1
  const total = Math.max(1, steps.value.length)
  if (store.lang === 'zh') return `第 ${cur} 步 / 共 ${total} 步`
  if (store.lang === 'de') return `Schritt ${cur} / ${total}`
  return `Step ${cur} / ${total}`
})

const primaryActionLabel = computed(() => {
  const isLast = stepIdx.value >= steps.value.length - 1
  if (scene.value === 'daily_operation') {
    if (store.lang === 'zh') return isLast ? '完成保养' : '已完成，下一步'
    if (store.lang === 'de') return isLast ? 'Pflege abschließen' : 'Weiter'
    return isLast ? 'Finish Care' : 'Next Step'
  }
  if (scene.value === 'fault_diagnosis') {
    if (store.lang === 'zh') return isLast ? '核对排查结果' : '已核对，下一步'
    if (store.lang === 'de') return isLast ? 'Ergebnis prüfen' : 'Weiter'
    return isLast ? 'Check outcome' : 'Next step'
  }
  return isLast ? t('step.finish') : t('step.next')
})

function cleanTitle(raw: string): string {
  return raw.replace(/^(第\s*\d+\s*步[：:\s]*|Step\s*\d+[：:\s]*|Schritt\s*\d+[：:\s]*)/i, '')
}

function formatRawTitle(titleMap?: Record<string, string> | null): string {
  return cleanTitle(store.tText(titleMap))
}

const cleanStepTitle = computed(() => {
  if (!currentStep.value) return ''
  return cleanTitle(store.tText(currentStep.value.title))
})

const instructionClauses = computed(() => {
  if (!currentStep.value) return []
  const raw = store.tText(currentStep.value.instruction).trim()
  const parts = raw
    .split(/(?:；|。|\.\s+)/)
    .map((s) => s.trim())
    .filter((s) => s.length > 2)
  return parts.length > 1 ? parts : [raw]
})

const keyPoints = computed(() => instructionClauses.value)

function openDiagramZoom() {
  zoomImageUrl.value = ''
  showZoom.value = true
}

function openRefZoom(url: string) {
  zoomImageUrl.value = url
  showZoom.value = true
}

function contextQuery(extra?: Record<string, string>) {
  return store.guideQuery(route.query, extra)
}

function pushSub(subPath: string, extra?: Record<string, string>) {
  if (!store.product) return
  router.push({
    path: `/s/${store.product.short_code}${subPath}`,
    query: contextQuery(extra),
  })
}

function syncQueryStep() {
  const targetId = route.query.step as string | undefined
  if (targetId && store.activeBatch) {
    // 链接只能定位当前已选规格，不能替买家更换规格。
    const found = steps.value.findIndex((s) => s.step_id === targetId)
    stepIdx.value = found >= 0 ? found : 0
    if (found < 0) {
      showToast(store.lang === 'zh' ? '当前规格找不到该步，请先核对款式。' : store.lang === 'de'
        ? 'Schritt nicht verfügbar. Bitte die Variante prüfen.' : 'Step unavailable. Please check the variant.')
      pushSub('')
    }
  } else {
    stepIdx.value = 0
  }
  completedStepIds.value = []
  inspectResult.value = null
  completedAll.value = false
  completionConfirmed.value = false
  showDirectory.value = false
  showCompletionSheet.value = false
  showZoom.value = false
  showAsk.value = false
  showCamera.value = false
}

watch(
  [scene, () => store.selectedSpec, () => store.activeGuideId, () => store.product?.product_id, () => route.query.step],
  () => syncQueryStep(),
  { immediate: true },
)

watch(
  steps,
  (list) => {
    if (list.length > 0 && stepIdx.value >= list.length) {
      stepIdx.value = list.length - 1
    } else if (list.length === 0) {
      stepIdx.value = 0
    }
  },
)

watch(
  [currentStep, stepIdx, () => store.lang],
  () => {
    if (!currentStep.value) return
    if (scene.value === 'unboxing_install' && route.query.preview !== '1' && route.query.demo !== '1') {
      store.saveStepProgress(currentStep.value.step_id, stepIdx.value + 1)
    }
    preloadNextStep(steps.value, stepIdx.value, store.lang)
  },
  { immediate: true },
)

watch(
  [stepIdx, steps],
  ([idx, list]) => {
    if (!list.length) {
      store.subpageRightText = ''
      return
    }
    const clampedIdx = Math.max(0, Math.min(list.length - 1, idx))
    store.subpageRightText = `${clampedIdx + 1} / ${list.length}`
  },
  { immediate: true },
)

onBeforeUnmount(() => {
  store.subpageRightText = ''
})

function isStepDone(sid: string): boolean {
  return completedStepIds.value.includes(sid)
}

function markCurrentStepDone() {
  const sid = currentStep.value?.step_id
  if (sid && !completedStepIds.value.includes(sid)) {
    completedStepIds.value = [...completedStepIds.value, sid]
  }
}

function jumpToStep(idx: number) {
  stepIdx.value = Math.max(0, Math.min(steps.value.length - 1, idx))
  inspectResult.value = null
  completedAll.value = false
  completionConfirmed.value = false
  showDirectory.value = false
  window.scrollTo({ top: 0, behavior: 'smooth' })
}

function goPrev() {
  if (stepIdx.value > 0) {
    stepIdx.value--
    inspectResult.value = null
    completedAll.value = false
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }
}

async function goNext() {
  if (!currentStep.value || savingResult.value) return
  markCurrentStepDone()
  if (stepIdx.value < steps.value.length - 1) {
    stepIdx.value++
    inspectResult.value = null
    window.scrollTo({ top: 0, behavior: 'smooth' })
  } else {
    const pending = steps.value.findIndex(step => !isStepDone(step.step_id))
    if (pending >= 0) {
      jumpToStep(pending)
      showToast(store.lang === 'zh' ? '还有步骤未核对，已回到第一项。' : store.lang === 'de'
        ? 'Bitte die offenen Schritte prüfen.' : 'Please check the remaining steps.')
      return
    }
    // 看到末步不等于完成，必须核对后明确确认。
    completedAll.value = true
    showCompletionSheet.value = true
    await nextTick()
    completionBannerEl.value?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }
}

async function confirmCompletionResult() {
  if (!completedAll.value || completionConfirmed.value || savingResult.value || !currentStep.value) return
  const result = scene.value === 'unboxing_install' ? await record('INSTALL_DONE')
    : scene.value === 'fault_diagnosis' ? await record('FAULT_SOLVED', currentStep.value.linked_fault_id)
      : true
  if (result && completedAll.value) completionConfirmed.value = true
}

async function onConfirmInspectPass() {
  inspectResult.value = null
  await goNext()
}

function openCareEntry() {
  showCompletionSheet.value = false
  if (scene.value === 'daily_operation') {
    pushSub('/service')
  } else if (hasDailyCareSteps.value) {
    pushSub('/steps/daily_operation')
  } else {
    pushSub('/service')
  }
}

function goFromCompletion(subPath: string) {
  showCompletionSheet.value = false
  pushSub(subPath)
}

function jumpFault(faultId: string) {
  if (!store.product || !currentStep.value) return
  pushSub('/faults', { fault: faultId })
}

function onPhotoUploaded(res: StepPhotoCheckResult) {
  inspectResult.value = res
}

function onStepClaimed(claim: H5ClaimTicket) {
  if (!store.product) return
  store.setCurrentClaim(claim)
  pushSub('/voucher', { code: claim.code })
}

function onConsumableClick() {
  trackH5Event(store.product?.product_id, 'REORDER_CLICK')
}
</script>
