<template>
  <div class="shared-task-shell" :class="{ 'is-trial': mode === 'trial' }">
    <!-- Top bar -->
    <header class="st-top">
      <button
        v-if="phase !== 'home' && (phase !== 'scope' || mode === 'consumer') && !blockedStatus"
        type="button"
        class="st-back"
        :disabled="busy"
        @click="emit('back')"
      >
        <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M15 18l-6-6 6-6" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
        <span>{{ gText('返回', 'Back') }}</span>
      </button>
      <span v-else class="st-spacer" />

      <div class="st-title">
        <strong>{{ snapshot?.model_code || modelCodeFallback }}</strong>
        <span v-if="mode === 'trial'" class="st-badge trial">{{ gText('私有试走', 'Trial') }}</span>
      </div>

      <div style="display:flex;align-items:center;gap:6px;justify-self:end">
        <button
          v-if="mode === 'consumer'"
          type="button"
          class="st-switch-btn"
          style="min-width:32px;padding:0 8px;border:1px solid #EAECF0;border-radius:999px;background:#F8FAFC"
          @click="emit('switch-lang', toggleGuideUiLang())"
        >
          {{ isGuideEn ? '中' : 'EN' }}
        </button>
        <button
          v-if="canSwitchScope && phase === 'scope' && !blockedStatus && mode === 'consumer'"
          type="button"
          class="st-switch-btn"
          :disabled="busy"
          @click="emit('switch-scope')"
        >
          {{ gText('重选', 'Reset') }}
        </button>
        <button v-else-if="currentTask && mode === 'consumer' && phase !== 'handoff' && phase !== 'done'"
          class="st-switch-btn" :disabled="busy" type="button" @click="emit('open-handoff', 'uncertain')">{{ gText('找客服', 'Support') }}</button>
      </div>
    </header>

    <main class="st-body">
      <!-- Loading -->
      <div v-if="loading" class="st-card center">
        <p class="st-muted">{{ gText('正在核验当前正式版本…', 'Verifying official version…') }}</p>
      </div>

      <!-- Blocked / Suspended / Offline / Revoked -->
      <div v-else-if="blockedStatus" class="st-card center warn-border" role="alert">
        <svg viewBox="0 0 24 24" width="28" height="28" fill="none" stroke="#B42318" stroke-width="2">
          <path d="M12 9v4m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
        <h2>{{ blockedTitle }}</h2>
        <p>{{ blockedMessage }}</p>
        <div v-if="blockedSupportText" class="st-support-box">
          {{ blockedSupportText }}
        </div>
        <div class="st-btn-row">
          <button type="button" class="st-sec-btn" :disabled="busy" @click="emit('reload')">{{ gText('重新核验', 'Re-verify') }}</button>
        </div>
      </div>

      <!-- Empty / Error -->
      <div v-else-if="errorMessage && !snapshot" class="st-card center">
        <h2>{{ errorStatus === 404 ? gText('当前使用标准版指南', 'Standard Guide Mode') : gText('加载失败', 'Load Failed') }}</h2>
        <p>{{ errorStatus === 404 ? gText('该产品尚未切换至新任务版，请返回标准指南首页查看。', 'This product uses the standard guide. Return to the main guide page.') : errorMessage }}</p>
        <div class="st-btn-row">
          <button v-if="errorStatus !== 404" type="button" class="st-sec-btn" @click="emit('reload')">{{ gText('重试', 'Retry') }}</button>
          <button v-else type="button" class="st-pri-sm" @click="emit('go-legacy')">{{ gText('返回指南首页', 'Back to Guide') }}</button>
        </div>
      </div>

      <template v-else-if="snapshot">
        <!-- Inline action verification error (e.g. offline when pressing Next) -->
        <div v-if="actionError && phase !== 'done'" class="st-inline-err" role="alert">
          <span>{{ actionError }}</span>
          <button type="button" class="st-link-inline" @click="emit('clear-error')">{{ gText('知道了', 'Got it') }}</button>
        </div>

        <!-- Bookmark banner (consumer only) -->
        <div v-if="mode === 'consumer' && phase === 'home' && bookmarkNotice" class="st-resume" :class="{ stale: bookmarkNotice.stale }">
          <template v-if="bookmarkNotice.stale">
            <strong>{{ gText(`指导已更新至第 ${snapshot.release_no} 版`, `Guide updated to v${snapshot.release_no}`) }}</strong>
            <p>{{ gText('你上次打开的内容基于旧版，为避免步骤不一致，请重新核对当前范围后开始。', 'Your last session used an older edition. Please re-check your variant before continuing.') }}</p>
            <div class="st-btn-row">
              <button type="button" class="st-sec-btn" @click="emit('dismiss-bookmark')">{{ gText('知道了', 'Got it') }}</button>
            </div>
          </template>
          <template v-else>
            <strong>{{ gText(`本机上次看到：${bookmarkNotice.title}（第 ${bookmarkNotice.stepIdx + 1} 步）`, `Last viewed: ${bookmarkNotice.title} (Step ${bookmarkNotice.stepIdx + 1})`) }}</strong>
            <div class="st-btn-row">
              <button type="button" class="st-pri-sm" :disabled="busy" @click="emit('resume-bookmark')">{{ gText('继续', 'Resume') }}</button>
              <button type="button" class="st-sec-btn" @click="emit('dismiss-bookmark')">{{ gText('从头选择', 'Start over') }}</button>
            </div>
          </template>
        </div>

        <!-- Phase: Multi-dimensional Scope Picker (REAL options from backend, NEVER hardcoded placeholders!) -->
        <section v-if="phase === 'scope'" class="st-stack">
          <div class="st-hero">
            <h1>{{ scopePrompt }}</h1>
            <p>
              {{
                (snapshot.scope_matched ?? snapshot.variant_matched) === false
                  ? gText(`未识别到该${scopeDimLabel}，请重新核对以下已核准选项，或直接联系人工。`, `Unrecognized ${scopeDimLabel}. Select an approved option below or contact support.`)
                  : gText(`同一产品存在不同${scopeDimLabel}，确认前不会展示差异性操作步骤。不确定时请选择「都不像 / 不确定」。`, `Multiple ${scopeDimLabel}s exist. Specific steps stay hidden until you confirm.`)
              }}
            </p>
          </div>

          <div class="st-list">
            <button
              v-for="opt in scopeOptions"
              :key="`${opt.dimension || 'variant'}:${opt.value || opt.variant_key}`"
              type="button"
              class="st-row"
              :disabled="busy"
              @click="emit('pick-scope', String(opt.dimension || snapshot.scope_dimension || 'variant'), String(opt.value || opt.variant_key))"
            >
              <img v-if="imageUrl(opt.photo_url)" :src="imageUrl(opt.photo_url)" :alt="opt.label" class="st-opt-thumb" />
              <div class="st-row-main">
                <strong>{{ opt.label }}</strong>
                <small v-if="opt.visual_cue">{{ opt.visual_cue }}</small>
              </div>
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#9CA3AF" stroke-width="2">
                <path d="M9 18l6-6-6-6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </button>

            <button
              type="button"
              class="st-row"
              :disabled="busy"
              @click="emit('open-handoff', 'unknown')"
            >
              <div class="st-row-main">
                <span class="st-muted-label">{{ gText('都不像 / 已丢失 / 不确定（直接联系人工）', 'None match / Lost / Unsure (Contact Support)') }}</span>
              </div>
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#9CA3AF" stroke-width="2">
                <path d="M9 18l6-6-6-6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </button>
          </div>

          <!-- Show truly common tasks if backend confirmed they are identical across ALL remaining scopes -->
          <div v-if="snapshot.tasks.length" class="st-card">
            <strong class="st-sec-label">{{ gText(`各${scopeDimLabel}共同适用的指导`, `Shared across all ${scopeDimLabel}s`) }}</strong>
            <div class="st-list inner">
              <button
                v-for="task in snapshot.tasks"
                :key="task.item_id"
                type="button"
                class="st-row"
                :disabled="busy"
                @click="emit('start-task', task)"
              >
                <div class="st-row-main">
                  <strong>{{ task.payload?.title || task.item_id }}</strong>
                  <small v-if="task.payload?.goal">{{ task.payload.goal }}</small>
                </div>
                <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#9CA3AF" stroke-width="2">
                  <path d="M9 18l6-6-6-6" stroke-linecap="round" stroke-linejoin="round" />
                </svg>
              </button>
            </div>
          </div>

          <label v-if="mode === 'trial' && requireScopeAck" class="st-ack-row">
            <input type="checkbox" :checked="scopeAckChecked" @change="emit('toggle-scope-ack', ($event.target as HTMLInputElement).checked)" />
            <span>{{ gText('我已核对：以上为真实辨识选项，确认前未展示任何差异性任务步骤', 'Verified: real selection options shown; no variant-specific steps shown before selection') }}</span>
          </label>
        </section>

        <!-- Phase: Task Home -->
        <section v-else-if="phase === 'home'" class="st-stack">
          <div class="st-hero">
            <h1>{{ gText('你想做什么？', 'What do you need?') }}</h1>
            <p>{{ channelLabel }} · {{ gText('无需登录或输入问题', 'No login required') }}</p>
          </div>

          <div v-if="!snapshot.tasks.length" class="st-card center">
            <p>{{ gText('当前范围暂无有效已核准任务，可直接联系人工客服。', 'No approved tasks for this selection. Contact support directly.') }}</p>
            <button type="button" class="st-sec-btn" @click="emit('open-handoff', 'unknown')">{{ gText('查看人工交接', 'Contact Support') }}</button>
          </div>

          <div v-else class="st-list">
            <button
              v-for="task in snapshot.tasks"
              :key="task.item_id"
              type="button"
              class="st-row"
              :disabled="busy"
              @click="emit('start-task', task)"
            >
              <div class="st-row-main">
                <strong>{{ task.payload?.title || task.item_id }}</strong>
                <small v-if="task.payload?.goal">{{ task.payload.goal }}</small>
              </div>
              <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#9CA3AF" stroke-width="2">
                <path d="M9 18l6-6-6-6" stroke-linecap="round" stroke-linejoin="round" />
              </svg>
            </button>
          </div>

          <div class="st-center-link">
            <button type="button" class="st-link" @click="emit('open-handoff', 'unknown')">
              {{ gText('遇到问题或不确定？查看人工交接', 'Need help? Contact Support') }}
            </button>
          </div>
        </section>

        <section v-else-if="phase === 'precheck' && currentTask" class="st-stack">
          <div class="st-hero">
            <h1>{{ gText('先核对手里的耗材', 'Check Your Part First') }}</h1>
            <p>{{ gText('请先看包装、标签或外观。确认前保持原状。', 'Check the box or label before unsealing.') }}</p>
          </div>
          <article class="st-card">
            <h2>{{ currentTask.payload.compatible_part }}</h2>
            <p>{{ currentTask.payload.compatibility_cue }}</p>
            <img v-for="md in taskFitPhotos" :key="md.item_id" :src="imageUrl(md.payload.public_url) || undefined"
              :alt="md.payload.title || gText('耗材核对图', 'Part photo')" class="st-step-img" />
            <p v-if="currentTask.payload.maintenance_mode === 'professional'">{{ gText('该操作由专业人员处理。', 'Professional replacement required.') }}</p>
          </article>
          <div class="st-list">
            <button v-if="currentTask.payload.maintenance_mode === 'professional'" type="button" class="st-row" :disabled="busy" @click="emit('fit-choice', 'professional')">
              {{ gText('联系专业服务', 'Contact Professional Service') }}
            </button>
            <button v-else type="button" class="st-row" :disabled="busy" @click="emit('fit-choice', 'match')">
              {{ gText('一致，查看更换步骤', 'Matches — View Steps') }}
            </button>
            <button type="button" class="st-row" :disabled="busy" @click="emit('fit-choice', 'mismatch')">
              {{ gText('对不上，核对适配', 'Does Not Match') }}
            </button>
            <button type="button" class="st-row" :disabled="busy" @click="emit('fit-choice', 'unclear')">
              {{ gText('看不清，找人工核对', 'Unclear — Contact Support') }}
            </button>
            <button type="button" class="st-row" :disabled="busy" @click="emit('fit-choice', 'already_tried')">
              {{ gText('已经换过，灯还亮', 'Already Replaced — Light Still On') }}
            </button>
          </div>
        </section>

        <!-- Phase: Single-Step Walkthrough -->
        <section v-else-if="phase === 'step' && currentTask" class="st-stack">
          <div class="st-prog-meta">
            <span class="st-truncate">{{ currentTask.payload?.title || currentTask.item_id }}</span>
            <span class="st-num">{{ stepIdx + 1 }} / {{ Math.max(taskSteps.length, 1) }}</span>
          </div>
          <div class="st-track">
            <div class="st-fill" :style="{ width: `${stepProgressPct}%` }" />
          </div>

          <!-- Safety Warnings Upfront -->
          <div v-for="sf in taskSafety" :key="sf.item_id" class="st-warn-box">
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="#D97706" stroke-width="2" class="st-icon-top">
              <path d="M12 9v4m0 4h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z" stroke-linecap="round" stroke-linejoin="round" />
            </svg>
            <div class="st-row-main">
              <strong>{{ sf.payload?.title || gText('安全提示', 'Safety Notice') }}</strong>
              <p v-if="sf.payload?.warning_text || sf.payload?.summary">{{ sf.payload.warning_text || sf.payload.summary }}</p>
            </div>
          </div>

          <label v-if="mode === 'trial' && requireSafetyAck && stepIdx === 0" class="st-ack-row">
            <input type="checkbox" :checked="safetyAckChecked" @change="emit('ack-safety', ($event.target as HTMLInputElement).checked)" />
            <span>{{ gText('我已阅读并确认以上安全提示', 'I have read and confirmed the safety notice above') }}</span>
          </label>

          <!-- Packing list on step 1 -->
          <div v-if="stepIdx === 0 && taskPackItems.length" class="st-card">
            <strong class="st-sec-label">{{ gText('请先核对相关物品', 'Check Box Contents First') }}</strong>
            <div v-for="pk in taskPackItems" :key="pk.item_id" class="st-pack-row">
              <span>{{ pk.payload?.name || pk.payload?.title || pk.item_id }}</span>
              <span class="st-pack-qty">
                <template v-if="pk.payload?.qty !== null && pk.payload?.qty !== undefined && pk.payload?.qty !== ''">
                  {{ pk.payload.qty }} {{ pk.payload?.unit || '' }}
                </template>
                <template v-else>{{ gText('数量待核', 'Qty TBD') }}</template>
              </span>
            </div>
          </div>

          <!-- Active Step Card -->
          <article class="st-card step-card">
            <h2>{{ activeStep?.payload?.title || gText('请按说明操作', 'Follow instructions') }}</h2>
            <p class="st-instruction">{{ activeStep?.payload?.instruction || gText('暂无补充说明', 'No additional details') }}</p>
            <div v-if="activeStepMedia.length" class="st-media-grid">
              <img
                v-for="md in activeStepMedia"
                :key="md.item_id"
                :src="imageUrl(md.payload.public_url) || undefined"
                :alt="md.payload.alt || md.payload.title || ''"
                class="st-step-img"
              />
            </div>
            <div v-if="activeStep?.payload?.expected_result" class="st-check-cue">
              <span>{{ gText('核对标志：', 'Check: ') }}{{ activeStep.payload.expected_result }}</span>
            </div>
          </article>

          <div class="st-center-link">
            <button type="button" class="st-link" :disabled="busy" @click="emit('open-handoff', 'uncertain')">
              {{ gText('看不清 / 做不到？直接联系人工', 'Stuck or unclear? Contact support') }}
            </button>
          </div>
        </section>

        <!-- Phase: Explicit Result Confirmation -->
        <section v-else-if="phase === 'result' && currentTask" class="st-stack">
          <div class="st-hero">
            <h1>{{ gText('请确认刚才的实际结果', 'Confirm the Result') }}</h1>
            <p>{{ gText('仅浏览步骤不会计为完成。如仍异常，将直接带你交接客服，不会让你重复刚失败的步骤。', 'Viewing steps is not counted as completion. If still failing, we will hand off to support.') }}</p>
          </div>

          <div class="st-result-list">
            <button
              type="button"
              class="st-result-btn ok"
              :disabled="busy || (mode === 'trial' && requireSafetyAck && !safetyAckChecked)"
              @click="emit('choose-outcome', 'resolved')"
            >
              <div>
                <strong>{{ gText('已恢复 / 已确认完成', 'Resolved / Completed') }}</strong>
                <small>{{ gText('仅代表你本次自报结果，不代表设备长期状态', 'Self-reported for this session only') }}</small>
              </div>
            </button>

            <button type="button" class="st-result-btn warn" :disabled="busy" @click="emit('open-handoff', 'still_failing')">
              <div>
                <strong>{{ gText('仍异常 / 未解决', 'Still Failing / Unresolved') }}</strong>
                <small>{{ gText('联系原渠道客服，说明实际情况', 'Contact support via original order') }}</small>
              </div>
            </button>

            <button type="button" class="st-result-btn" :disabled="busy" @click="emit('open-handoff', 'uncertain')">
              <div>
                <strong>{{ gText('看不清 / 不确定', 'Unclear / Unsure') }}</strong>
                <small>{{ gText('保留未知状态，绝不虚构已完成动作', 'Keep status unconfirmed') }}</small>
              </div>
            </button>

            <button v-if="mode === 'consumer'" type="button" class="st-result-btn" :disabled="busy" @click="emit('leave-bookmark')">
              <div>
                <strong>{{ gText('还没做，先离开', 'Save & Leave') }}</strong>
                <small>{{ gText('仅在本机保存续看书签，7 天内可继续', 'Local bookmark saved for 7 days') }}</small>
              </div>
            </button>
          </div>
        </section>

        <!-- Phase: Done (HONEST server reporting state!) -->
        <section v-else-if="phase === 'done' && currentTask" class="st-card center" :class="{ 'warn-border': submitState === 'submit_failed' || submitState === 'blocked' }">
          <template v-if="submitState === 'submitting'">
            <h2>{{ gText('正在提交你的确认结果…', 'Submitting result…') }}</h2>
            <p>{{ gText('请稍候，正在向服务器核验并记录。', 'Verifying and recording with the server.') }}</p>
          </template>
          <template v-else-if="submitState === 'recorded'">
            <h2>{{ gText('已确认本次结果', 'Result Recorded') }}</h2>
            <p>{{ gText(`任务「${currentTask.payload?.title || currentTask.item_id}」已结束并成功登记。`, `“${currentTask.payload?.title || currentTask.item_id}” has been recorded.`) }}</p>
          </template>
          <template v-else-if="submitState === 'ended_local'">
            <h2>{{ gText('本次操作已结束', 'Session Complete') }}</h2>
            <p>{{ gText(`「${currentTask.payload?.title}」已完成自查。`, `Finished “${currentTask.payload?.title}”.`) }}</p>
          </template>
          <template v-else-if="submitState === 'submit_failed'">
            <h2>{{ gText('尚未收到服务器确认', 'Not Confirmed Yet') }}</h2>
            <p>{{ submitError || gText('网络波动或服务暂不可用，你可以重试提交，不会重复计数。', 'Network error — retry safely without duplicate counting.') }}</p>
            <div class="st-btn-row">
              <button type="button" class="st-pri-sm" :disabled="busy" @click="emit('retry-submit')">{{ gText('重试提交', 'Retry') }}</button>
            </div>
          </template>
          <template v-else-if="submitState === 'blocked'">
            <h2>{{ gText('提交未生效：当前版本已暂停或变化', 'Not Recorded: Guide Changed') }}</h2>
            <p>{{ submitError || gText('服务器拒绝记录本次结果，请重新核验当前版本或联系人工客服。', 'The server rejected this result. Re-verify or contact support.') }}</p>
            <div class="st-btn-row">
              <button type="button" class="st-sec-btn" @click="emit('reload')">{{ gText('重新核验', 'Re-verify') }}</button>
            </div>
          </template>
          <template v-else>
            <h2>{{ gText('本次试走已到达完成终点', 'Trial Completed') }}</h2>
            <p>{{ gText(`任务「${currentTask.payload?.title || currentTask.item_id}」完成路径已就绪（私有试走不产生统计数据）。`, `Trial path for “${currentTask.payload?.title || currentTask.item_id}” verified (no metrics recorded).`) }}</p>
          </template>
          <button v-if="mode === 'consumer' && submitState !== 'submitting'" type="button" class="st-sec-btn" @click="emit('return-home')">
            {{ gText('返回任务列表', 'Back to Tasks') }}
          </button>
        </section>

        <!-- Phase: Handoff -->
        <section v-else-if="phase === 'handoff'" class="st-stack">
          <div class="st-hero">
            <h1>{{ gText('人工支持交接', 'Support Handoff') }}</h1>
            <p>{{ gText('普通求助不会自动创建补件单，也无需先拍照或填写订单号。你可以查看、编辑并自行决定是否复制以下摘要发送给客服。', 'Review or edit the summary below and copy it to your original order chat. Photos or order IDs are not required.') }}</p>
          </div>

          <div v-if="handoffExits.length" class="st-card">
            <strong class="st-sec-label">{{ gText('已核实的支持方式', 'Verified Support Options') }}</strong>
            <div v-for="ex in handoffExits" :key="ex.item_id" class="st-exit-item">
              <strong>{{ ex.payload?.title || gText('联系原渠道客服', 'Contact Original Seller') }}</strong>
              <p v-if="ex.payload?.message">{{ ex.payload.message }}</p>
            </div>
          </div>
          <div v-else class="st-card">
            <strong class="st-sec-label">{{ snapshot.support_contact?.support_channel || gText('联系原下单渠道客服', 'Contact Original Seller') }}</strong>
            <p class="st-muted">{{ gText('请在原购买平台的订单会话联系卖家。没有订单时，可请下单人代问。', 'Message the seller via your original order. Ask the buyer if it was a gift.') }}</p>
          </div>

          <div class="st-card">
            <div class="st-summary-head">
              <strong class="st-sec-label">{{ gText('可编辑交接摘要', 'Editable Summary') }}</strong>
              <span v-if="isAmazonPure" class="st-amz-tag">{{ gText('纯支持 · 零外链', 'Pure Support · No Links') }}</span>
            </div>
            <textarea
              :value="handoffSummary"
              rows="6"
              class="st-summary-input"
              :aria-label="gText('人工支持交接摘要', 'Support handoff summary')"
              @input="emit('update-summary', ($event.target as HTMLTextAreaElement).value)"
            />
            <div class="st-btn-row">
              <button v-if="mode === 'consumer'" type="button" class="st-pri-sm grow" @click="emit('copy-summary')">
                {{ copied ? gText('已复制摘要', 'Copied') : gText('复制摘要', 'Copy Summary') }}
              </button>
              <button v-if="mode === 'consumer'" type="button" class="st-sec-btn" @click="emit('return-home')">{{ gText('返回', 'Back') }}</button>
            </div>
            <p v-if="copyFallback" class="st-copy-hint">{{ gText('当前环境不支持自动复制，请长按上方文本框手动全选复制。', 'Auto-copy unavailable — long-press the text above to copy.') }}</p>
          </div>

          <label v-if="mode === 'trial' && requireHandoffAck" class="st-ack-row">
            <input type="checkbox" :checked="handoffAckChecked" @change="emit('toggle-handoff-ack', ($event.target as HTMLInputElement).checked)" />
            <span>{{ gText('我已核验交接说明准确且' + (isAmazonPure ? '不含任何外部链接' : '路径畅通'), isAmazonPure ? 'Verified: handoff summary is accurate with zero external links' : 'Verified: handoff summary is accurate and clear') }}</span>
          </label>
        </section>
      </template>
    </main>

    <!-- Wet-hand >= 56px bottom bar during step phase -->
    <footer v-if="!loading && !blockedStatus && snapshot && phase === 'step' && currentTask" class="st-footer">
      <div class="st-footer-inner">
        <button v-if="stepIdx > 0" type="button" class="st-sec-lg" :disabled="busy" @click="emit('prev-step')">
          {{ gText('上一步', 'Previous') }}
        </button>
        <button type="button" class="st-pri-lg" :disabled="busy" @click="emit('next-step')">
          {{ busy ? gText('核验中…', 'Checking…') : stepIdx < taskSteps.length - 1 ? gText('下一步', 'Next') : gText('核对实际结果', 'Check Result') }}
        </button>
      </div>
    </footer>
  </div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { gText, isGuideEn, toggleGuideUiLang } from './guideI18n'
import {
  formatChannelLabel,
  getScopeDimensionLabel,
  getScopeOptions,
  getScopePrompt,
  getStepMedia,
  getTaskExits,
  getTaskPackItems,
  getTaskSafety,
  getTaskSteps,
  type SharedBookmarkNotice,
  type SharedKnowledgeItem,
  type SharedResultSubmitState,
  type SharedTaskPhase,
  type FitChoice,
  type SharedTaskSnapshot,
} from './taskRunnerModel'

const props = withDefaults(defineProps<{
  loadPrivateImage?: (url: string, signal: AbortSignal) => Promise<Blob>
  mode: 'consumer' | 'trial'
  modelCodeFallback: string
  snapshot: SharedTaskSnapshot | null
  phase: SharedTaskPhase
  currentTask: SharedKnowledgeItem | null
  stepIdx: number
  loading?: boolean
  busy?: boolean
  errorStatus?: number | null
  errorMessage?: string
  actionError?: string
  blockedStatus?: number | null
  blockedTitle?: string
  blockedMessage?: string
  blockedSupportText?: string
  submitState?: SharedResultSubmitState
  submitError?: string
  handoffSummary?: string
  copied?: boolean
  copyFallback?: boolean
  bookmarkNotice?: SharedBookmarkNotice | null
  canSwitchScope?: boolean
  requireSafetyAck?: boolean
  safetyAckChecked?: boolean
  requireHandoffAck?: boolean
  handoffAckChecked?: boolean
  requireScopeAck?: boolean
  scopeAckChecked?: boolean
}>(), {
  loading: false,
  busy: false,
  errorStatus: null,
  errorMessage: '',
  actionError: '',
  blockedStatus: null,
  blockedTitle: '该产品指南已暂停分发',
  blockedMessage: '',
  blockedSupportText: '',
  submitState: 'idle',
  submitError: '',
  handoffSummary: '',
  copied: false,
  copyFallback: false,
  bookmarkNotice: null,
  canSwitchScope: false,
  requireSafetyAck: false,
  safetyAckChecked: false,
  requireHandoffAck: false,
  handoffAckChecked: false,
  requireScopeAck: false,
  scopeAckChecked: false,
})

const emit = defineEmits<{
  back: []
  reload: []
  'go-legacy': []
  'clear-error': []
  'pick-scope': [dimension: string, value: string]
  'switch-scope': []
  'start-task': [task: SharedKnowledgeItem]
  'fit-choice': [choice: FitChoice]
  'prev-step': []
  'next-step': []
  'ack-safety': [checked: boolean]
  'toggle-handoff-ack': [checked: boolean]
  'toggle-scope-ack': [checked: boolean]
  'choose-outcome': [outcome: 'resolved']
  'retry-submit': []
  'open-handoff': [reason: 'still_failing' | 'uncertain' | 'unknown']
  'update-summary': [value: string]
  'copy-summary': []
  'leave-bookmark': []
  'dismiss-bookmark': []
  'resume-bookmark': []
  'return-home': []
  'switch-lang': [lang: 'zh' | 'en']
}>()

const isAmazonPure = computed(() => props.snapshot?.locked_channel === 'AMAZON_PURE_SUPPORT')
const channelLabel = computed(() => formatChannelLabel(props.snapshot))
const scopeOptions = computed(() => getScopeOptions(props.snapshot))
const scopeDimLabel = computed(() => getScopeDimensionLabel(props.snapshot?.scope_dimension))
const scopePrompt = computed(() => getScopePrompt(props.snapshot))

const taskSteps = computed(() => getTaskSteps(props.snapshot, props.currentTask))
const taskSafety = computed(() => getTaskSafety(props.snapshot, props.currentTask))
const taskPackItems = computed(() => getTaskPackItems(props.snapshot, props.currentTask))
const handoffExits = computed(() => getTaskExits(props.snapshot, props.currentTask))
const activeStep = computed(() => taskSteps.value[props.stepIdx] || null)
const taskFitPhotos = computed(() => getStepMedia(props.snapshot, props.currentTask))
const activeStepMedia = computed(() => getStepMedia(props.snapshot, activeStep.value))
const privateImageUrls = ref<Record<string, string>>({})
const visibleImages = computed<string[]>(() => {
  if (!props.loadPrivateImage) return []
  if (props.phase === 'scope') return scopeOptions.value.map(option => option.photo_url).filter(Boolean)
  if (props.phase === 'precheck') return taskFitPhotos.value.map(media => String(media.payload.public_url || '')).filter(Boolean)
  if (props.phase === 'step') return activeStepMedia.value.map(media => String(media.payload.public_url || '')).filter(Boolean)
  return []
})

function imageUrl(raw: string) {
  return props.loadPrivateImage ? privateImageUrls.value[raw] || '' : raw
}

watch(visibleImages, (urls, _, onCleanup) => {
  const loadImage = props.loadPrivateImage
  if (!loadImage) return
  const controller = new AbortController()
  const localUrls: Record<string, string> = {}
  privateImageUrls.value = {}
  onCleanup(() => {
    controller.abort()
    Object.values(localUrls).forEach(url => URL.revokeObjectURL(url))
  })
  for (const url of new Set(urls)) {
    void loadImage(url, controller.signal).then(blob => {
      if (controller.signal.aborted) return
      localUrls[url] = URL.createObjectURL(blob)
      privateImageUrls.value = { ...localUrls }
    }).catch(() => {
      // The API still checks authorization for each image.
    })
  }
}, { immediate: true })

const stepProgressPct = computed(() => Math.round(((props.stepIdx + 1) / Math.max(taskSteps.value.length, 1)) * 100))
</script>

<style scoped>
.shared-task-shell { width: 100%; min-height: 100vh; max-width: 430px; margin: 0 auto; background: #F5F6F8; display: flex; flex-direction: column; color: #111827; overflow-wrap: anywhere; }
.shared-task-shell.is-trial { min-height: 0; max-width: 390px; border: 1px solid #D1D5DB; border-radius: 16px; overflow: hidden; background: #F5F6F8; }
.st-top { height: 42px; padding: 0 12px; background: #fff; border-bottom: 1px solid #EAECF0; display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.st-back { display: inline-flex; align-items: center; gap: 4px; font-size: 13px; color: #111827; font-weight: 500; min-height: 34px; padding: 0 4px; background: transparent; border: 0; cursor: pointer; }
.st-switch-btn { font-size: 12px; color: #2563EB; background: transparent; border: 0; padding: 4px 6px; cursor: pointer; font-weight: 500; }
.st-spacer { width: 38px; flex-shrink: 0; }
.st-title { display: flex; align-items: center; gap: 6px; font-size: 13px; min-width: 0; }
.st-title strong { font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.st-badge { font-size: 10.5px; padding: 1px 6px; border-radius: 999px; background: #EFF6FF; color: #1D4ED8; font-weight: 600; white-space: nowrap; }
.st-badge.trial { background: #FFFBEB; color: #B45309; }
.st-body { flex: 1; padding: 14px 14px 20px; display: flex; flex-direction: column; gap: 11px; }
.shared-task-shell:not(.is-trial) .st-body { padding-bottom: 104px; }
.st-stack { display: flex; flex-direction: column; gap: 11px; }
.st-hero h1 { margin: 0; font-size: 19px; font-weight: 700; letter-spacing: -0.02em; color: #111827; }
.st-hero p { margin: 4px 0 0; font-size: 13px; line-height: 1.5; color: #6B7280; }
.st-list { background: #fff; border: 1px solid #EAECF0; border-radius: 14px; overflow: hidden; }
.st-list.inner { border-radius: 10px; }
.st-row { width: 100%; min-height: 56px; padding: 11px 13px; background: #fff; border: 0; border-bottom: 1px solid #F1F3F5; display: flex; align-items: center; justify-content: space-between; gap: 10px; text-align: left; font-size: 14px; color: #111827; cursor: pointer; }
.st-row:last-child { border-bottom: 0; }
.st-row:disabled { opacity: 0.6; cursor: default; }
.st-row-main { min-width: 0; flex: 1; }
.st-row-main strong { display: block; font-size: 14.5px; font-weight: 650; }
.st-row-main small { display: block; font-size: 12px; color: #6B7280; margin-top: 2px; line-height: 1.4; }
.st-row-main p { margin: 2px 0 0; font-size: 12.5px; }
.st-opt-thumb { width: 42px; height: 42px; border-radius: 8px; object-fit: cover; border: 1px solid #EAECF0; flex-shrink: 0; }
.st-muted-label { color: #6B7280; font-size: 13.5px; }
.st-card { background: #fff; border: 1px solid #EAECF0; border-radius: 14px; padding: 14px; display: flex; flex-direction: column; gap: 9px; }
.st-card.center { align-items: center; text-align: center; padding: 22px 16px; }
.st-card.warn-border { border-color: #FECACA; }
.st-card h2 { margin: 0; font-size: 17px; font-weight: 700; line-height: 1.35; }
.st-card p { margin: 0; font-size: 13px; line-height: 1.55; color: #6B7280; }
.st-support-box { width: 100%; padding: 9px 11px; border-radius: 10px; background: #F9FAFB; border: 1px solid #EAECF0; font-size: 12.5px; color: #374151; }
.st-inline-err { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 9px 12px; border-radius: 10px; background: #FEF2F2; border: 1px solid #FECACA; color: #991B1B; font-size: 12.5px; }
.st-link-inline { background: none; border: 0; color: #B42318; font-size: 12px; font-weight: 600; cursor: pointer; white-space: nowrap; }
.st-instruction { margin: 0; font-size: 14.5px; line-height: 1.65; color: #374151 !important; white-space: pre-line; }
.st-media-grid { display: grid; gap: 8px; }
.st-step-img { width: 100%; border-radius: 10px; border: 1px solid #EAECF0; display: block; }
.st-check-cue { padding: 9px 11px; border-radius: 10px; background: #EFF6FF; font-size: 12.5px; color: #1E40AF; line-height: 1.45; }
.st-warn-box { display: flex; align-items: flex-start; gap: 8px; padding: 10px 12px; border-radius: 12px; background: #FFFBEB; border: 1px solid #FDE68A; font-size: 12.5px; color: #92400E; line-height: 1.45; }
.st-icon-top { flex-shrink: 0; margin-top: 2px; }
.st-sec-label { font-size: 12px; font-weight: 650; color: #6B7280; }
.st-pack-row { display: flex; justify-content: space-between; gap: 10px; padding: 5px 0; border-bottom: 1px solid #F1F3F5; font-size: 13px; }
.st-pack-row:last-child { border-bottom: 0; padding-bottom: 0; }
.st-pack-qty { font-weight: 600; color: #111827; white-space: nowrap; }
.st-prog-meta { display: flex; justify-content: space-between; gap: 10px; font-size: 12px; font-weight: 600; color: #6B7280; }
.st-truncate { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.st-num { font-variant-numeric: tabular-nums; flex-shrink: 0; }
.st-track { height: 4px; border-radius: 999px; background: #E5E7EB; overflow: hidden; }
.st-fill { height: 100%; background: #111827; transition: width 0.2s ease; }
.st-center-link { text-align: center; padding-top: 2px; }
.st-link { background: none; border: 0; color: #2563EB; font-size: 13px; font-weight: 500; padding: 6px 8px; cursor: pointer; }
.st-result-list { display: flex; flex-direction: column; gap: 9px; }
.st-result-btn { width: 100%; min-height: 60px; padding: 11px 13px; border-radius: 14px; border: 1px solid #EAECF0; background: #fff; text-align: left; cursor: pointer; }
.st-result-btn strong { display: block; font-size: 14.5px; color: #111827; }
.st-result-btn small { display: block; font-size: 12px; color: #6B7280; margin-top: 2px; }
.st-result-btn.ok { border-color: #A7F3D0; background: #ECFDF5; }
.st-result-btn.warn { border-color: #FECACA; background: #FEF2F2; }
.st-result-btn:disabled { opacity: 0.55; cursor: default; }
.st-exit-item { padding: 7px 0; border-bottom: 1px solid #F1F3F5; font-size: 13px; }
.st-exit-item:last-child { border-bottom: 0; padding-bottom: 0; }
.st-exit-item p { margin: 3px 0 0; color: #4B5563; line-height: 1.45; }
.st-summary-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; }
.st-amz-tag { font-size: 11px; padding: 2px 7px; border-radius: 999px; background: #EFF6FF; color: #1D4ED8; font-weight: 600; }
.st-summary-input { width: 100%; border: 1px solid #D1D5DB; border-radius: 10px; padding: 10px; font-size: 13px; line-height: 1.5; color: #111827; background: #F9FAFB; resize: vertical; box-sizing: border-box; }
.st-copy-hint { margin: 0; font-size: 12px; color: #B45309; }
.st-resume { background: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 14px; padding: 12px 14px; display: flex; flex-direction: column; gap: 8px; font-size: 13px; }
.st-resume.stale { background: #FFFBEB; border-color: #FDE68A; }
.st-resume p { margin: 0; font-size: 12.5px; color: #4B5563; line-height: 1.45; }
.st-btn-row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; width: 100%; justify-content: center; }
.st-pri-sm { display: inline-flex; align-items: center; justify-content: center; min-height: 40px; padding: 0 16px; border-radius: 10px; border: 0; background: #111827; color: #fff; font-size: 13px; font-weight: 600; cursor: pointer; }
.st-pri-sm.grow { flex: 1; }
.st-sec-btn { display: inline-flex; align-items: center; justify-content: center; min-height: 40px; padding: 0 14px; border-radius: 10px; border: 1px solid #D1D5DB; background: #fff; color: #111827; font-size: 13px; font-weight: 500; cursor: pointer; }
.st-muted { color: #6B7280; font-size: 13px; margin: 0; }
.st-ack-row { display: flex; align-items: flex-start; gap: 7px; font-size: 12px; color: #344054; background: #F9FAFB; padding: 9px 10px; border-radius: 8px; border: 1px solid #EAECF0; cursor: pointer; }
.st-ack-row input[type='checkbox'] { width: 15px; height: 15px; margin-top: 1px; accent-color: #111827; flex-shrink: 0; }
.st-footer { position: fixed; bottom: 0; inset-inline: 0; z-index: 30; display: flex; justify-content: center; pointer-events: none; }
.shared-task-shell.is-trial .st-footer { position: static; pointer-events: auto; }
.st-footer-inner { width: 100%; max-width: 430px; background: rgba(255, 255, 255, 0.96); backdrop-filter: blur(8px); border-top: 1px solid #EAECF0; padding: 10px 14px calc(10px + env(safe-area-inset-bottom)); display: flex; gap: 10px; pointer-events: auto; }
.shared-task-shell.is-trial .st-footer-inner { max-width: 100%; padding: 10px 12px; }
.st-pri-lg, .st-sec-lg { min-height: 56px; border-radius: 14px; font-size: 16px; font-weight: 700; cursor: pointer; }
.st-pri-lg { flex: 1; border: 0; background: #111827; color: #fff; }
.st-sec-lg { padding: 0 18px; border: 1px solid #D1D5DB; background: #fff; color: #111827; }
.st-pri-lg:disabled, .st-sec-lg:disabled { opacity: 0.55; cursor: default; }
</style>
