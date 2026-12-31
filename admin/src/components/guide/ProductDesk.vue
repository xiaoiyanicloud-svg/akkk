<template>
  <div ref="frame" class="product-frame ak-scroll">
    <div class="studio">
      <aside class="rail" :aria-label="loc.bi('产品指南导航', 'Product guide navigation')">
        <button :aria-pressed="section === 'home'" @click="go('home')"><House />{{ loc.bi('产品总览', 'Overview') }}</button>
        <button :aria-pressed="section==='coach'" @click="coach"><LingMark/>{{ loc.bi('小灵建档', 'Ling Studio') }}</button>
        <button @click="emit('wizard','probe')"><CircleHelp/>{{ loc.bi('模拟买家提问', 'Simulate Buyer') }}</button>
        <div>{{ loc.bi('指南内容', 'Guide Content') }}</div>
        <button v-for="c in channels" :key="c.key" :aria-pressed="activeCategory === c.key" @click="go(c.key)">
          <component :is="c.icon" />{{ c.title }}
        </button>
        <div>{{ loc.bi('版本管理', 'Versions') }}</div>
        <button :aria-pressed="section === 'source' || section === 'receipt'" @click="go('source')"><FileText />{{ loc.bi('资料与核准', 'Sources & Approval') }}</button>
        <button :aria-pressed="section === 'release' && !finished" @click="go('release')"><Layers />{{ loc.bi('试走与发布', 'Trial & Publish') }}</button>
        <button :aria-pressed="section === 'history' || finished" @click="go('history')"><History />{{ loc.bi('版本记录', 'History') }}</button>
      </aside>
      <nav class="compact">
        <label><BookOpen :size="16" /><select :aria-label="loc.bi('指南目录', 'Guide menu')" :value="activeCategory" @change="jump">
          <option value="home">{{ loc.bi('指南目录', 'Guide Menu') }}</option><option value="overview">{{ loc.bi('产品总览', 'Overview') }}</option>
          <option v-for="c in channels" :key="c.key" :value="c.key">{{ c.title }}</option>
        </select></label>
        <button @click="go('source')">{{ loc.bi('资料', 'Sources') }}</button><button @click="go('release')">{{ loc.bi('发布', 'Publish') }}</button><button @click="go('history')">{{ loc.bi('版本', 'History') }}</button>
      </nav>
      <main class="studio-page">
        <div v-if="error" role="alert" class="warn row between">{{ error }}<button class="plain" @click="load">{{ loc.bi('重新读取', 'Reload') }}</button></div>
        <template v-if="studio">
          <div v-if="finished || !['home', 'release'].includes(section)" class="crumb row">
            <button class="plain" @click="go('home')">
              <ChevronLeft v-if="section !== 'operation'" :size="14" />{{ section === 'operation' ? fullTitle : product.model_code + loc.bi(' 产品总览', ' Overview') }}
            </button><ChevronRight :size="13" />{{ section === 'operation' ? loc.bi('日常操作与保养', 'Daily Use & Care') : channelName + loc.bi(' · 中文', ' · EN') }}
          </div>
          <template v-if="section === 'home'">
            <div class="row between">
              <h2>{{ loc.bi('产品工作台', 'Product Workbench') }}</h2>
              <button class="cmd main" @click="emit('wizard',primary.mode)"><LingMark :size="17" style="color:white"/>{{ primary.label }}</button>
            </div>
            <p v-if="guide&&!guide.can_trial" class="ldetail">{{ loc.bi('可以保存和核准。当前环境暂未开放新版指南试用与签发。', 'Saving & approvals enabled. Trial/publishing is disabled in this environment.') }}</p>
            <article class="sheet hero">
              <div class="device"><img v-if="deviceUrl" :src="deviceUrl" :alt="loc.bi('整机图', 'Device photo')" /><Box v-else :size="40" color="#98a2b3" /></div>
              <div class="welcome">
                <div class="row between"><span class="label">{{ brand || loc.bi('产品机型', 'Model') }}</span><span class="status" :class="{live: published}">{{ edition }}</span></div>
                <label class="model-picker row"><h1>{{ fullTitle }}</h1><ChevronDown :size="16" />
                  <select :aria-label="loc.bi('选择机型', 'Select model')" :value="product.id" @change="changeProduct">
                    <option v-for="p in products" :key="p.id" :value="p.id">{{ p.model_code }} · {{ p.name_i18n.zh || p.name_i18n.en }}</option>
                    <option value="">{{ loc.bi('＋ 新建机型', '+ New Model') }}</option>
                  </select>
                </label>
                <small>{{ channelName }}　·　{{ loc.bi('简体中文', 'English UI') }}　·　{{ loc.bi('机身码与客服入口', 'QR & Support Entry') }}</small>
                <div class="row">
                  <a v-if="previewUrl && published" class="cmd" :href="previewUrl" target="_blank" rel="noopener">{{ loc.bi('查看买家指南', 'Open Buyer Guide') }} <ArrowRight :size="15" /></a>
                  <button v-else class="cmd" @click="emit('wizard','current')">{{ loc.bi('上传资料', 'Upload Sources') }}</button>
                  <button class="plain" @click="go('history')">{{ loc.bi('版本记录', 'Version History') }}</button>
                </div>
              </div>
            </article>
            <div class="lband">
              <LingMark :size="31"/><div class="fill"><b>{{ loc.bi('小灵 · 指南工作台', 'Ling · Guide Studio') }}</b><small>{{ loc.bi('选取资料，核对后生成可编辑的指南草稿。', 'Select sources to organize into editable guide drafts.') }}</small></div>
              <button class="cmd" style="background:var(--soft);color:var(--blue);border-color:transparent" @click="coach">{{ loc.bi('用小灵整理资料', 'Organize with Ling') }}</button>
              <button class="plain" @click="emit('wizard','probe')">{{ loc.bi('模拟买家提问', 'Simulate Buyer') }}</button>
            </div>
            <article class="sheet">
              <div class="band row between"><b>{{ loc.bi('产品指南', 'Product Guides') }}</b><button class="plain" @click="go('source')"><FileText :size="15" />{{ loc.bi('原始资料', 'Raw Sources') }}</button></div>
              <button v-for="c in channels" :key="c.key" class="listrow" @click="go(c.key)">
                <component :is="c.icon" :size="18" />
                <span class="fill"><b>{{ c.title }}</b><small>{{ c.text }}</small></span>
                <span class="status" :class="{live: c.active}">{{ c.status }}</span><ChevronRight :size="16" />
              </button>
            </article>
            <article class="sheet">
              <div class="band row between">
                <b>{{ loc.bi('官方服务联系（买家“服务”页）', 'Official Support Contact (Buyer Service Tab)') }}</b>
                <button v-if="studio?.channel !== 'AMAZON_PURE_SUPPORT'" class="plain" @click="toggleContactEdit">{{ editingContact ? loc.bi('收起', 'Close') : loc.bi('编辑', 'Edit') }}</button>
              </div>
              <div class="pad col">
                <small v-if="studio?.channel === 'AMAZON_PURE_SUPPORT'">{{ loc.bi('亚马逊站内支持模式仅展示站内订单消息入口，严禁填写站外电话或邮箱。', 'Amazon Support mode only shows order messages. Off-platform contacts are forbidden.') }}</small>
                <template v-else-if="!editingContact">
                  <small v-if="contactSummary">{{ contactSummary }}</small>
                  <small v-else>{{ loc.bi('暂未设置官方服务电话、邮箱或服务时间。', 'No support phone, email, or hours configured yet.') }}</small>
                </template>
                <SupportContactForm v-else :key="product.id" :product-id="product.id" :contact="product.live_contact"
                  :version="product.contact_version" @saved="contactSaved" />
                <small v-if="contactNotice" role="status">{{ contactNotice }}</small>
              </div>
            </article>
            <WarrantyPolicyCard :key="'wp-' + product.id" :product-id="product.id" :channel="studio?.channel" @changed="emit('refresh')" />
            <div class="row tools">
              <button v-if="variants.length" class="plain" @click="proceed">{{ call }}</button>
              <button v-if="guide?.targets.length" class="plain" @click="emit('wizard','edit')">{{ loc.bi('维护本款指南', 'Edit Guide') }}</button>
              <button v-if="primary.mode!=='new'" @click="emit('wizard','new')">{{ readPending() ? loc.bi('继续新产品建档', 'Resume New Product') : loc.bi('发布新产品', 'Publish New Product') }}</button>
              <button @click="emit('create')">{{ loc.bi('手动建档', 'Manual Create') }}</button><button @click="emit('coach')">{{ loc.bi('辅导整理', 'AI Coach') }}</button>
              <button @click="emit('archive')">{{ loc.bi('编辑买家任务', 'Edit Tasks') }}</button><button @click="emit('legacyRelease')">{{ loc.bi('其他任务发布', 'Other Releases') }}</button>
              <button v-if="legacy" @click="emit('legacy')">{{ editorDirty ? loc.bi('继续未保存的修改', 'Resume Unsaved Edits') : loc.bi('旧版编辑器', 'Legacy Editor') }}</button>
            </div>
          </template>
          <template v-else-if="section === 'coach'">
            <div class="row between"><h1>{{ variants.length ? loc.bi('小灵 · 本款建档', 'Ling · Setup') : fullTitle }}</h1><button class="plain" @click="go('home')">{{ loc.bi('产品总览', 'Overview') }}</button></div>
            <small>{{ brand }} {{ product.model_code }} / {{ loc.bi('中文', 'ZH') }} · {{ channelName }} / {{ loc.bi('仅当前机型', 'This model only') }}</small>
            <div v-if="variants.length" class="lband"><LingMark :size="31"/><div class="fill">
              <b>{{ loc.bi(`本款可核对 ${uniqueSources.length} 份资料`, `${uniqueSources.length} source(s) available`) }}</b>
              <small>{{ loc.bi('只显示本款有权读取的对照行。草稿不会自动公开。', 'Showing authorized rows only. Drafts stay private.') }}</small></div>
              <button class="plain" @click="emit('wizard','current')">{{ loc.bi('重选资料', 'Reselect') }}</button></div>
            <div class="lpanel">
              <article class="lbox">
                <div class="row between"><h2>{{ loc.bi('四栏草稿', 'Draft Sections') }}</h2><small>{{ loc.bi('选择一项核对', 'Pick one to review') }}</small></div>
                <button v-for="c in channels" :key="c.key" class="lcell" @click="go(c.key)">
                  <span class="fill"><b>{{ c.title }}</b><small>{{ c.text }}</small></span>
                  <span class="status">{{ c.status }}</span><ChevronRight :size="16"/>
                </button>
              </article>
              <article v-if="!variants.length&&guide" class="lbox">
                <h2 class="row"><LingMark/>{{ loc.bi('本款资料与许可', 'Sources & Permits') }}</h2>
                <p class="ldetail">{{ loc.bi(`本款已整理 ${guide.targets.filter(t=>t.valid).length} 项。未提供的内容不会自动生成。`, `${guide.targets.filter(t=>t.valid).length} item(s) structured. Missing info is never invented.`) }}</p>
                <p v-if="guide.applicability?.length">{{ loc.bi('适用性来自本款原件，仅供核对。需要改动时请补交厂家资料。', 'Scope comes from official docs. Upload updates to change.') }}</p>
                <button class="cmd main" @click="emit('wizard','edit')">{{ loc.bi('核对初稿与逐项许可', 'Review Draft & Permits') }}</button>
                <button class="plain" @click="emit('wizard','current')">{{ loc.bi('补充本款资料', 'Add Sources') }}</button>
                <button v-if="published" class="plain" @click="emit('wizard','probe')">{{ loc.bi(`试问公开的 ${product.model_code} 指南`, `Test Live ${product.model_code} Guide`) }}</button>
              </article>
              <article v-else class="lbox">
                <h2 class="row"><LingMark/>{{ loc.bi('优先核实', 'Priority Review') }}</h2>
                <h2>{{ variants.length>1 ? loc.bi('同一机身码有 '+variants.length+' 种面板', `${variants.length} panel variants found`) : loc.bi('核对适用面板', 'Verify Compatible Panel') }}</h2>
                <p class="ldetail">{{ sourceRows }}{{ variants.length>1 ? loc.bi('按面板分别保留，避免覆盖原款。', 'Kept separate per panel.') : loc.bi('请核对实拍和原表。', 'Verify against photo and sheet.') }}</p>
                <div class="row"><span class="status">{{ loc.bi('影响适配查询', 'Affects Fit Lookup') }}</span><span class="status">{{ loc.bi('影响换后排障', 'Affects Troubleshooting') }}</span></div>
                <button class="cmd main" @click="go('operation')">{{ loc.bi('对照原表与旧版', 'Compare Sheet & Live') }}</button>
                <button class="plain" @click="emit('wizard','probe')">{{ loc.bi(`试问公开的 ${product.model_code} 指南`, `Test Live ${product.model_code} Guide`) }}</button>
              </article>
            </div>
          </template>
          <template v-else-if="section === 'source'">
            <div v-if="guide?.pending_codes?.length" class="lbox">
              <h2>原件中的待核代号</h2>
              <p v-for="p in guide.pending_codes" :key="p.binding_id+p.line" class="ldetail">{{ p.source }} · 第 {{ p.line }} 行 · {{ p.codes.join('、') }}</p>
              <p v-if="(guide.pending_codes_total||0)>guide.pending_codes.length" class="warn">共发现 {{ guide.pending_codes_total }} 行。本页每份原件显示前 40 行，请回原件核对全部。</p>
              <small>这里记录随指南暂缓的原文。适配结论以本款对应面板、盒标和技术回执为准。</small>
              <button v-if="variants.length" class="plain" @click="go('operation')">打开适配核实</button>
              <button v-else class="cmd" @click="emit('inbox')">补交本款适配对照表</button>
            </div>
            <div class="row between"><h1>本款资料与核准</h1><small>{{ fullTitle }} · 仅本店</small></div>
            <article class="sheet">
              <div class="band row between"><b>资料原件</b><button class="plain" @click="emit('inbox')">上传与授权</button></div>
              <button v-for="s in uniqueSources" :key="s.binding_id" class="listrow" @click="inspect(s)">
                <FileText :size="18" /><span class="fill"><b>{{ s.name }}</b>
                  <small>{{ s.kind === 'image' ? (s.display_allowed ? '可用展示副本' : '缺少对客展示许可') : Object.keys(s.lines).length + ' 行适用资料 · 内部核对' }}</small>
                </span><ChevronRight :size="16" />
              </button>
              <p v-if="!uniqueSources.length" class="pad">可在收件箱查看本店资料和读取许可。</p>
            </article>
            <button v-if="guide?.targets.length" class="cmd" @click="emit('wizard','edit')">核对本款指南与资料依据</button>
            <details :open="!!guide?.pending_codes?.length" class="sheet pad"><summary>如何准备适配资料</summary>
              <div class="stack formatting"><p>上传 UTF-8 文本，或直接粘贴。每条占一行，用竖线或制表符分隔。</p>
                <p>对照表<br />机型|面板名|完整盒标</p>
                <p>技术回执<br />机型|面板名|完整盒标|技术|答复人|确认适配</p>
                <p>售后回执<br />机型|面板名|完整盒标|售后|答复人|专业人员更换</p>
                <p>面板和整机图片需同时授权生成展示副本与对客展示。切勿把内部资料当作图片授权。</p>
              </div>
            </details>
            <article v-if="variants.length" class="sheet">
              <div class="band row between"><b>本次回执</b><button class="plain" @click="go('operation')">查看适配差异</button></div>
              <button v-for="v in variants" :key="v" class="listrow" @click="choose(v); go(draft ? 'receipt' : 'edit')">
                  <span class="fill"><b>{{ v }}款</b><small>{{ draftBy(v)?.tech ? '技术已登记' : '技术待确认' }} · {{ draftBy(v)?.service || draftBy(v)?.deferred_service ? '售后已登记' : '售后待确认' }}</small></span>
                <ChevronRight :size="16" />
              </button>
            </article>
            <div class="row"><button class="cmd" @click="emit('archive')">编辑买家任务</button><button class="plain" @click="emit('coach')">辅导整理</button></div>
          </template>
          <template v-else-if="section === 'operation'&&variants.length">
            <OfficialSection v-if="guide?.targets.some(t=>t.category==='use')" :product="product" category="use"
              :preview-url="previewUrl" @refresh="emit('refresh')" />
            <div class="row between"><h1>查滤芯型号</h1>
              <div class="seg"><button :aria-pressed="live" @click="live = true">{{ edition }}</button><button :aria-pressed="!live" @click="live = false">本次改款</button></div>
            </div>
            <div class="cols2">
              <article class="work">
                <div class="band row between"><b>面板与买家答案</b><button class="plain" @click="go('manual')">看图解</button></div>
                <div class="pad col">
                  <div class="device"><img v-if="deviceUrl" :src="deviceUrl" alt="整机图" /><small v-else>尚未指定整机图</small></div>
                  <div class="stack">
                    <button v-for="v in variants" :key="v" class="variant" :aria-pressed="v === variant" @click="choose(v)">
                      <div class="drawing"><img v-if="imageOf(v)" :src="imageOf(v)" :alt="v + '面板'" /><ImageIcon v-else :size="24" /></div>
                      <span class="fill"><b>{{ v }}面板{{ !displayBy(v) ? live ? ' · 暂未收录' : ' · 待确认' : '' }}</b>
                        <small>{{ onlineBy(v) ? live ? '已公开' : '已发布款式' : live ? '当前只给人工核实' : '新增款式 · 同一机身码' }}</small>
                      </span>
                      <Check v-if="v === variant" :size="16" /><ChevronRight v-else :size="16" />
                    </button>
                  </div>
                  <div v-if="shown" class="quiet"><b>{{ variant }}款对应 {{ shown.marking }}</b>
                    <small>{{ shown.service ? '更换需要专业人员。' : '关于更换，请向店铺进一步核实。' }}</small>
                  </div>
                  <div v-else class="quiet"><b>{{ paused ? '当前指导已暂停' : live ? '这款还没出现在指南里' : variant ? variant+'款还缺一条依据' : '还没有适配对照表' }}</b>
                    <small>{{ live ? '看到其他图案的用户只能找店铺确认。' : '保存前不生成滤芯标记。' }}</small>
                  </div>
                </div>
              </article>
              <article class="work">
                <div class="band row between"><b>{{ variant ? variant+'款改动' : '添加适配查询' }}</b></div>
                <div class="pad col">
                  <small>原件核对　·　{{ product.model_code }}　/　{{ channelName }}</small>
                  <div class="copy">{{ variant ? '对照机身上的'+variant+'面板，确认对应的完整包装标记。' : '先准备本机型的耗材对照表与面板实拍图。' }}</div>
                  <div class="stack">
                    <div class="listrow"><div class="fill"><b>适配标记</b><small>{{ draft?.tech ? '技术依据已登记' : draft ? draft.marking+' 已存私稿' : tableName }}</small></div>
                      <button class="plain" @click="go(variant ? 'edit' : 'source')">查看原表</button>
                    </div>
                    <div class="listrow"><div class="fill"><b>服务方式</b><small>{{ draft?.service || draft?.deferred_service ? '售后已确认' : '不影响单独查询' }}</small></div>
                      <button class="plain" @click="go(draft ? 'receipt' : 'source')">{{ draft?.service || draft?.deferred_service ? '查看回执' : '待核实' }}</button>
                    </div>
                  </div>
                  <small>影响 2 处　·　查滤芯型号、换后提示仍亮</small>
                  <div class="ov"><b>{{ workMessage }}</b><button class="cmd main" @click="proceed">{{ call }}　<ArrowRight :size="16" /></button></div>
                  <div class="row"><button class="plain" @click="go('source')">资料与回执</button><button class="plain" @click="go('history')">版本记录</button></div>
                </div>
              </article>
            </div>
            <div class="lband"><LingMark :size="31"/><div class="fill"><b>{{ product.model_code }} · 核对适配</b>
              <small>{{ workMessage }}</small></div>
              <button class="plain" @click="coach">用小灵核对原文</button></div>
            <div v-if="guide?.targets.some(t=>t.category==='use')" class="lbox">
              <h2>本栏私稿</h2>
              <button v-for="t in guide.targets.filter(t=>t.category==='use')" :key="t.key" class="lcell" @click="emit('wizard',t.valid?'edit':'current',t.item_id)">
                <span class="fill"><b>{{ t.title }}</b><small>{{ t.summary }}</small></span>
                <small>{{ !t.valid?'补交依据':t.online?'在用':t.approved?'已核准':'待核准' }}</small>
              </button>
            </div>
            <div class="row tools"><button @click="emit('files','operation')">本栏资料</button><button @click="emit('archive')">编辑买家任务</button></div>
          </template>
          <LookupEditor v-else-if="section === 'edit' || section === 'receipt'" :key="section + variant" :product="product" :studio="studio" :draft="draft" :online="online"
            :mode="section" :variant="variant" :urls="urls" :lines="lines" :images="images" :channel-name="channelName" :saved="parked[variant]"
            @navigate="go" @inspect="inspect" @inbox="emit('inbox')" @reload="load" @saved="saved"
            @park="data => { parked[variant] = data; go('operation') }" />
          <LookupRelease v-else-if="section === 'release' || section === 'history'" :key="section" :history="section === 'history'"
            :studio="studio" :product="product" :draft="draft" :edition="edition" :channel-name="channelName" :preview-url="previewUrl"
            :retain-locked="!!guide?.has_published_guide && !guide.can_trial"
            @navigate="go" @changed="changed" @scoped="replaceDraft" @finished="finished=true" @legacy="emit('legacyRelease')" @top="top" />
          <template v-else>
            <div class="row between"><h1>{{ channels.find(c => c.key === section)?.title }}</h1>
              <button class="cmd" @click="emit('files',section)">本栏资料</button>
            </div>
            <article v-if="section === 'manual' && deviceUrl && variants.length" class="sheet hero">
              <div class="device"><img :src="deviceUrl" alt="整机图" /></div>
              <div class="welcome"><h2>面板图解</h2><p>核对面板图案，再查看对应耗材。仅凭机型不能确定适用款式。</p><small>买家端只展示当前有权使用的图片。</small></div>
            </article>
            <div v-if="section === 'manual' && studio.online.length" class="cols2">
              <article v-for="r in studio.online" :key="r.variant" class="sheet"><div class="band row between"><b>{{ r.variant }}款</b><span class="status live">已发布</span></div>
                <div class="pad drawing"><img v-if="urls[r.photo_id]" :src="urls[r.photo_id]" :alt="r.variant+'面板'" /></div>
              </article>
            </div>
            <article v-if="section === 'troubleshooting' && studio.online.length" class="sheet">
              <div class="band row between"><b>换后提示仍亮</b><small>正式买家路径</small></div>
              <div v-for="r in studio.online" :key="r.variant" class="listrow"><div class="fill"><b>{{ r.variant }}款</b>
                <small>{{ r.service ? '由专业人员处理，请向店铺核实。' : '请向店铺核实处理方式。' }}</small></div></div>
            </article>
            <OfficialSection :product="product" :category="materialSections[section as MaterialCategory]"
              :preview-url="previewUrl" @refresh="emit('refresh')" />
            <div v-if="guide?.targets.length" class="lbox">
              <h2>本栏私稿</h2>
              <button v-for="t in guide.targets.filter(t=>t.category===materialSections[section as MaterialCategory])" :key="t.key" class="lcell" @click="emit('wizard',t.valid?'edit':'current',t.item_id)">
                <span class="fill"><b>{{ t.title }}</b><small>{{ t.summary }}</small></span>
                <small>{{ !t.valid?'补交依据':t.online?'在用':!t.approved?'待核准':!t.visibility.length?'内部核对':guide.can_trial?'可试用':'已核准' }}</small>
              </button>
              <button class="plain" @click="emit('wizard','edit')">维护本款指南</button>
            </div>
            <div class="row"><button class="cmd" @click="emit('wizard','current')">整理新增资料</button>
              <button class="plain" @click="emit('archive',section)">编辑买家任务</button>
              <button class="plain" @click="go(variants.length ? 'operation' : 'home')">{{ variants.length ? '查看共同引用的指南' : '返回产品总览' }}</button>
            </div>
          </template>
        </template>
        <p v-else-if="busy" role="status">正在核对线上版本…</p>
      </main>
      <dialog ref="viewer" @close="viewing = undefined">
        <template v-if="viewing">
          <div class="row between"><b>{{ viewing.name }}</b><button class="cmd" @click="viewer?.close()">返回原位置</button></div>
          <img v-if="viewing.kind === 'image'" :src="urls[viewing.binding_id]" :alt="viewing.name" />
          <div v-else class="stack"><small>仅显示本机型可核对的原文行</small>
            <p v-for="(value,line) in viewing.lines" :key="line" class="copy">第 {{ line }} 行　{{ value }}</p>
          </div>
        </template>
      </dialog>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onBeforeUnmount, ref } from 'vue'
import { House, Layers, ChevronLeft, ChevronRight, ChevronDown, FileText, BookOpen, Wrench, Droplet, CircleHelp, Box, ArrowRight, History, Check, Image as ImageIcon } from 'lucide-vue-next'
import type { MaterialCategory, WorkspaceProduct } from '../../types'
import { useLocaleStore } from '../../stores/useLocaleStore'
import { apiDownloadSource } from '../../utils/api'
import SupportContactForm from './SupportContactForm.vue'
import WarrantyPolicyCard from './WarrantyPolicyCard.vue'
import OfficialSection from './OfficialSection.vue'
import { getStudio, type Studio, type LookupSource, type EvidenceSelection, type DeskSection, type LookupRow } from './lookupStudio'
import LookupEditor from './LookupEditor.vue'
import LookupRelease from './LookupRelease.vue'
import LingMark from './LingMark.vue'
import { getDraft, materialSections, readPending, sectionStatus, takeLookup, type Draft, type WizardMode } from './guideIntake'
import './ling.css'
import './productDesk.css'

const props = defineProps<{product: WorkspaceProduct, products: WorkspaceProduct[], previewUrl?: string, counts: Record<string,number>, legacy: boolean, editorDirty:boolean}>()
const emit = defineEmits<{
  create: [], product: [id: string], files: [category: MaterialCategory], archive: [category?: MaterialCategory], inbox: [],
  coach: [], legacy: [], legacyRelease: [], refresh: []
  wizard:[mode:WizardMode,id?:string]
}>()
const loc = useLocaleStore()
const editingContact = ref(false)
const contactNotice = ref('')
const contactSummary = computed(() => {
  const ec = props.product.live_contact || {}
  return [
    ec.phone ? loc.bi('电话：', 'Phone: ') + ec.phone : '',
    ec.email ? loc.bi('邮箱：', 'Email: ') + ec.email : '',
    ec.service_hours ? loc.bi('时间：', 'Hours: ') + ec.service_hours : '',
    ec.note || '',
  ].filter(Boolean).join(' · ')
})
function toggleContactEdit() {
  editingContact.value = !editingContact.value
  contactNotice.value = ''
}
function contactSaved() {
  editingContact.value = false
  contactNotice.value = loc.bi('已保存，买家服务页将按最新信息展示。', 'Saved. The buyer Service tab will reflect these changes.')
  emit('refresh')
}
const guide=ref<Draft>()
const primary=computed<{mode:WizardMode,label:string}>(()=>{
  const work=readPending(props.product.id)
  if(work?.receipt_key)return {mode:'edit',label:loc.bi('核对发布回执', 'Check Receipt')}
  if(work?.stage==='files')return {mode:'edit',label:loc.bi('继续建档', 'Resume Setup')}
  if(guide.value?.pending_trial)return {mode:'trial',label:loc.bi('继续试用', 'Resume Trial')}
  if(work)return {mode:'edit',label:loc.bi('核对差异', 'Review Diff')}
  if(guide.value?.targets.some(t=>!t.online))return {mode:'edit',label:loc.bi('核对差异', 'Review Diff')}
  return {mode:'new',label:readPending()?loc.bi('继续新产品建档', 'Resume New Product'):loc.bi('发布新产品', 'Publish New Product')}
})
const section = ref<DeskSection>('home')
const finished = ref(false)
const studio = ref<Studio>()
const variant = ref('')
const live = ref(false)
const parked = ref<Record<string,EvidenceSelection>>({})
const busy = ref(false)
const error = ref('')
const urls = ref<Record<string,string>>({})
const frame = ref<HTMLElement>()
const viewer = ref<HTMLDialogElement>()
const viewing = ref<LookupSource>()
const brand = computed(() => props.product.brand_name_i18n.zh || props.product.brand_name_i18n.en)
const fullTitle = computed(() => [props.product.model_code, props.product.name_i18n.zh || props.product.name_i18n.en].join(' '))
const published = computed(() => ['legacy_published','v1_published'].includes(props.product.official_status || ''))
const paused = computed(() => ['v1_suspended','v1_corrupted'].includes(props.product.official_status || ''))
const edition = computed(() => paused.value ? loc.bi('已停发', 'Suspended') : published.value ? props.product.release_no ? loc.bi('线上第 '+props.product.release_no+' 版', 'Live v'+props.product.release_no) : loc.bi('旧版已发布', 'Legacy Live') : loc.bi('未发布', 'Draft'))
const channelName = computed(() => studio.value?.channel === 'AMAZON_PURE_SUPPORT' ? loc.bi('亚马逊站内', 'Amazon Support') : loc.bi('国内直销', 'Direct'))
const activeCategory = computed(() => section.value === 'edit' ? 'operation' : channels.value.some(c => c.key === section.value) ? section.value : 'home')
const channels = computed(() => [
  {key:'manual',title:loc.bi('产品说明书', 'Product Manual'),icon:BookOpen,text: variants.value.length ? loc.bi('面板图解与耗材标记', 'Diagrams & markings') : loc.bi('产品参数、装箱清单', 'Specs & box contents')},
  {key:'installation',title:loc.bi('安装指南', 'Installation Guide'),icon:Wrench,text:loc.bi('安装步骤、接口与注意事项', 'Steps, ports & notes')},
  {key:'operation',title:loc.bi('日常操作与保养', 'Daily Use & Care'),icon:Droplet,text:variants.value.length ? loc.bi('查滤芯型号、核对外包装', 'Check compatibility & box') : loc.bi('按键操作、耗材与保养', 'Controls, parts & care')},
  {key:'troubleshooting',title:loc.bi('故障排查', 'Troubleshooting'),icon:CircleHelp,text:variants.value.length ? loc.bi('换过滤芯，提示仍亮', 'Light still on after swap') : loc.bi('异常现象与处理方法', 'Symptoms & fixes')},
].map(c => {
  const category=materialSections[c.key as MaterialCategory]
  const targets=guide.value?.targets.filter(t=>t.category===category)||[]
  const hint=sectionStatus(category,guide.value?.applicability,!!targets.length)
  if(hint&&guide.value?.targets.length&&!variants.value.length&&!studio.value?.online.length
    &&!paused.value&&!targets.some(t=>!t.valid)&&(!props.counts[c.key]||hint.status!=='未提供'))
    return {...c,key:c.key as MaterialCategory,...hint,status:loc.isEn?translateStatus(hint.status):hint.status,active:targets.some(t=>t.online)}
  if(targets.length)return {...c,key:c.key as MaterialCategory,text:targets.map(t=>t.title).join(loc.bi('、', ', ')),active:targets.some(t=>t.online),
    status:paused.value?loc.bi('已暂停', 'Paused'):targets.some(t=>!t.valid)?loc.bi('受限', 'Blocked'):targets.some(t=>!t.approved)?loc.bi('待核准', 'Pending'):targets.some(t=>!t.online)?targets.every(t=>!t.visibility.length)?loc.bi('内部核对', 'Internal'):guide.value?.can_trial?loc.bi('可试用', 'Ready to Trial'):loc.bi('已核准', 'Approved'):loc.bi('在用', 'Live')}
  const active = c.key !== 'installation' && Boolean(studio.value?.online.length)
  const status = paused.value ? loc.bi('已暂停', 'Paused') : c.key === 'operation' && variants.value.some(v => !onlineBy(v)) ? loc.bi('新款待发布', 'Pending')
    : c.key === 'troubleshooting' && active && !online.value?.service ? loc.bi('服务待补充', 'Needs Service') : active ? c.key === 'manual' ? loc.bi('可查阅', 'View') : loc.bi('已更新', 'Updated')
    : props.counts[c.key] ? loc.bi(props.counts[c.key] + ' 份资料', props.counts[c.key] + ' files') : loc.bi('管理资料', 'Manage')
  return {...c, key: c.key as MaterialCategory, active, status}
}))
function translateStatus(s: string) {
  const m: Record<string, string> = { '在用': 'Live', '未提供': 'Not Set', '待核准': 'Pending', '可试用': 'Trial', '已核准': 'Approved', '已暂停': 'Paused', '不适用': 'N/A' }
  return m[s] || s
}
const uniqueSources = computed(() => Array.from(new Map([...(studio.value?.sources || [])].sort((a,b)=>Number(a.display_allowed)-Number(b.display_allowed)).map(s => [s.source_version_id,s])).values()))
const images = computed(() => uniqueSources.value.filter(s => s.kind === 'image'))
const lines = computed(() => uniqueSources.value.flatMap(source => Object.entries(source.lines).map(([n, raw]) => ({
  source, raw, line: Number(n), cells:raw.split(/[|\t]/).map(x => x.trim()), key: source.binding_id + ':' + n,
}))))
const tableName = computed(() => lines.value.find(l => l.cells[1] === variant.value && l.cells.length === 3)?.source.name || '缺少原表')
const sourceRows=computed(()=>lines.value.filter(l=>l.cells.length===3).map(l=>l.source.name+' 第 '+l.line+' 行 · '+l.cells[1]+'款').join('；')+'。')
function coach(){
  if(variants.value.length||guide.value?.targets.length)go('coach')
  else emit('wizard','current')
}
const variants = computed(() => [...new Set([...(studio.value?.online || []).map(r => r.variant),...lines.value.filter(l=>l.cells.length===3).map(l=>l.cells[1]),...(studio.value?.drafts || []).map(r=>r.variant)])])
const onlineBy = (v:string) => studio.value?.online.find(r=>r.variant === v)
const draftBy = (v:string) => studio.value?.drafts.find(r=>r.variant === v)
const displayBy = (v:string) => live.value ? onlineBy(v) : draftBy(v)
const draft = computed(() => draftBy(variant.value))
const online = computed(() => onlineBy(variant.value))
const shown = computed(() => displayBy(variant.value))
const deviceUrl = computed(() => {
  const publishedImage = studio.value?.online.find(r=>r.device_id)
  const row = section.value === 'home' ? publishedImage || shown.value : shown.value || publishedImage
  const id=row?.device_id||guide.value?.device_id
  return id?urls.value[id]:''
})
function imageOf(v:string) {
  const photo = displayBy(v)?.photo_id || (!live.value && images.value.find(i => i.display_allowed && i.name.includes(v))?.binding_id)
  return photo ? urls.value[photo] : ''
}
const status = computed(() => {
  if (paused.value) return ['当前指导已暂停。','检查停发原因','history']
  if (!variant.value) return ['上传现有资料，整理买家使用指南。','准备资料','source']
  if (parked.value[variant.value]) return ['选择仅在本次编辑期间保留','继续核对','edit']
  if (!draft.value) return ['新增'+variant.value+'款，先确定对应耗材。','核对原表','edit']
  if (!draft.value.tech) return ['私稿已保存 · 登记两项独立依据','登记厂家答复','receipt']
  if (draft.value.rev !== online.value?.rev) return ['核对清单，试走买家会用到的路径。','确认范围','release']
  if (draft.value.deferred_service) return ['已发布适配查询，售后已确认待补发。','补发专业服务','release']
  if (!online.value?.service) return ['已发布适配查询，专业服务尚未发布。','补齐售后依据','receipt']
  return [variant.value+'款适配与专业服务已发布。','看发布回执','history']
})
const workMessage = computed(() => status.value[0])
const call = computed(() => status.value[1])
const proceed = () => go(status.value[2] as DeskSection)
function choose(value:string){ variant.value = value }
function top(){ frame.value?.scrollTo(0,0) }
function go(target: DeskSection) {
  if (finished.value && target === 'release') target = 'history'
  finished.value = false
  if(target==='release'&&!variants.value.length){
    if(guide.value?.targets.length)emit('wizard','edit')
    else emit('legacyRelease')
    return
  }
  section.value = target
  top()
}
function jump(e:Event){
  const next = (e.target as HTMLSelectElement).value
  go(next === 'overview' ? 'home' : next as DeskSection)
}
function changeProduct(e:Event){
  const select = e.target as HTMLSelectElement
  const value = select.value
  select.value = props.product.id
  if (value) emit('product',value)
  else emit('wizard','new')
}
function inspect(s:LookupSource) {
  viewing.value = s
  viewer.value?.showModal()
}
function replaceDraft(row:LookupRow) {
  delete parked.value[row.variant]
  if (studio.value) studio.value.drafts = [...studio.value.drafts.filter(x=>x.item_id!==row.item_id),row]
}
async function saved(row:LookupRow) {
  replaceDraft(row)
  go('receipt')
  await load()
}
async function changed() {
  await load()
  emit('refresh')
}
let sequence = 0
function clearUrls(){
  Object.values(urls.value).forEach(u=>URL.revokeObjectURL(u))
  urls.value = {}
}
async function load(){
  const ticket = ++sequence
  busy.value = true
  error.value = ''
  try {
    const [data,d]=await Promise.all([getStudio(props.product.id),getDraft(props.product.id)])
    if (ticket !== sequence) return
    studio.value = data
    guide.value=d
    if (!variants.value.includes(variant.value)) {
      choose(variants.value.find(v=>!onlineBy(v) || draftBy(v)?.rev !== onlineBy(v)?.rev) || variants.value[variants.value.length-1] || '')
    }
    clearUrls()
    const sources=images.value.map(({binding_id,source_version_id})=>({binding_id,source_version_id}))
    if(d.device_id&&d.device_source_id&&!sources.some(s=>s.binding_id===d.device_id)){
      sources.unshift({binding_id:d.device_id,source_version_id:d.device_source_id})
    }
    for (const source of sources) {
      if (ticket !== sequence) break
      try {
        const blob = await apiDownloadSource(source.source_version_id)
        if (ticket === sequence) urls.value[source.binding_id] = URL.createObjectURL(blob)
      } catch {
        if (ticket === sequence) error.value = '部分实拍图无法读取，请在资料与核准中检查权限。'
      }
    }
  } catch (e) {
    if (ticket === sequence) {
      guide.value=undefined
      studio.value=undefined
      clearUrls()
      error.value = e instanceof Error ? e.message : '读取资料失败'
    }
  } finally {
    if (ticket === sequence) busy.value = false
  }
}
onMounted(()=>{if(takeLookup(props.product.id))section.value='source';void load()})
onBeforeUnmount(()=>{ sequence++; clearUrls() })
defineExpose({load})
</script>
