# 一物一灵 0.9 · 现有项目复用、重构与工程任务清单

[范围与两人排期](mvp-plan-v09.md) · [数据结构](product-data-architecture-v04.md) · [生命周期与 A01–A22](product-lifecycle-v04.md) · [任务契约](task-orchestration-v08.md)

**静态走查，未开发、未运行测试。** 文件以本机当前工作区为准，包含尚未提交的修改。复用表示保留现有职责和实现起点，仍须通过验收。重构表示保留入口或组件能力，替换其读写或判断逻辑。拟新增名称只用于拆工。以下 E0–E7 为本轮开发包编号，取代 0.8 第 7 节的排期编号，C、D、F、T 的含义不变。

**选题依据**　以下工程包按依赖拆分，首批范围及顺序见[业务与项目框架 1.0](product-blueprint-v1.md)，[两人排期](mvp-plan-v09.md)供估算。E4 必要控件随所选任务前移。装箱、面板、复位是参考用例，不能代替首家真实客服记录和买家操作观察。试点若另选需求，沿用同一套范围、证据和发布约束，只更换第一条路径的内容与适用控件。

## 1　可直接交给开发的改动地图

### 消费者 H5

| 现有位置 | 判断 | 开发时的最小改动与回归 |
| --- | --- | --- |
| [router.ts](../frontend/src/router.ts) 和 [App.vue](../frontend/src/App.vue) | 保留应用、短码和四 Tab，改任务定位 | 旧 /s/:shortCode 和场景路径继续可达。加稳定目标与原现象定位。旧场景多任务先选目标，失效深链不得默认首项 |
| [LandingView](../frontend/src/views/LandingView.vue) | 重构首页主体 | 复用身份条、多语和基础布局。改成按已发内容生成 0、1、2、3–4 个入口。续看为小入口，取消全员优先安装 |
| [useGuideStore](../frontend/src/stores/useGuideStore.ts#L179) | 拆开数据和本次使用状态 | 复用语言偏好和凭证查询。删除首批次、首规格兜底和恢复书签即确认实物的假设。正式范围、当前目标、本次动作与本机阅读位置分开 |
| [UnboxingView](../frontend/src/views/UnboxingView.vue) | 复用清点交互，换数据来源 | 按包装范围列已装、另放和位置。找不到先看位置，是否申请由后端有效决策返回，不能靠有料号显示 |
| [StepPlayerView](../frontend/src/views/StepPlayerView.vue#L734) | 复用播放器，重构进入与完成 | 安装、使用和保养共用一个顺序播放器。用稳定步骤键。末页不直接上报，先核必要结果，排查返回原问题。可见条件不足时不继续 |
| [FaultPickerView](../frontend/src/views/FaultPickerView.vue)、[AiView](../frontend/src/views/AiView.vue) | 复用现象入口和卡片展示 | 排查限制一层追问与未知出口。AI 仅定位可访问对象，失效时走手动目录。已经尝试过且失败不再推荐同一动作 |
| [HardwareDiagramCanvas](../frontend/src/components/HardwareDiagramCanvas.vue)、[DiagramHotspotModal](../frontend/src/components/DiagramHotspotModal.vue)、[InlineMicroVideo](../frontend/src/components/InlineMicroVideo.vue) | 优先复用 | 已授权副本、稳定部件键与同一面板绑定。窄屏、静音、图片失败、无视频、关闭大图回到原位置都要验 |
| [GuidedCameraModal](../frontend/src/components/GuidedCameraModal.vue)、[CompareVerdictCard](../frontend/src/components/CompareVerdictCard.vue) | 可选复用 | 首发不依赖视觉判断。若开启，仅可核准对象拍照，无法判断有人工出口，拒绝授权不循环弹窗 |
| [ServiceView](../frontend/src/views/ServiceView.vue)、[PartsView](../frontend/src/views/PartsView.vue)、[VoucherView](../frontend/src/views/VoucherView.vue) | 保留渠道、凭证与查询界面，重做资格 | 普通求助不建单。申请端与展示端同一决策。既有工单保留当时状态和范围，不能按新包装重新解释 |

最少新增两个可见页面能力，即独立的一屏说明和原现象结果核对。其余尽量改现有视图。首版不用再做一套专用保养播放器。现有地区和语言能力保留，但新增机型只开放已核准版本。

### 商家后台

| 现有位置 | 判断 | 开发时的最小改动与回归 |
| --- | --- | --- |
| [App.vue](../admin/src/App.vue)、[LoginView](../admin/src/views/LoginView.vue)、[API 客户端](../admin/src/utils/api.ts) | 保留导航、登录、角色、请求封装 | 新增业务方法和过期冲突提示。owner 维护指南，cs 继续核销。无产品首登进入收件，工作区错误不能显示为空机型 |
| [GuideMaterials](../admin/src/components/guide/GuideMaterials.vue#L371)、[GuideMaterialPreview](../admin/src/components/guide/GuideMaterialPreview.vue) | 复用拖放、队列、取消、重试、预览 | 从必须先选 category 和 guide 改为先收件。增加回执查询、版本、授权和覆盖范围。列表、上传、下载失败独立显示 |
| [GuideBuilderForm](../admin/src/views/GuideBuilderForm.vue#L1527) | 优先拆保存逻辑 | 留下工作区、范围切换与未保存保护。替换 saveAllDraft、authorizeCurrentGuide 和默认承诺。每个业务动作一次提交私稿，不再先更新产品再另存指南 |
| [GuideItemEditor](../admin/src/components/guide/GuideItemEditor.vue)、[GuideOutlineSidebar](../admin/src/components/guide/GuideOutlineSidebar.vue) | 抽取输入控件和排序，拆职责 | 二级目录只管找、排、增、隐藏。三级只编辑部件、任务、步骤或现象。用稳定对象键替代数组位置关联。保留同一套表单壳 |
| [GuideTopToolbar](../admin/src/components/guide/GuideTopToolbar.vue)、[GuideModals](../admin/src/components/guide/GuideModals.vue)、[StepHotspotEditor](../admin/src/components/guide/StepHotspotEditor.vue) | 复用工具 | 顶部只露范围、保存态和试用。保留图片标点和局部工具。按所选目标才展开高级选项，换图重核热点 |
| [GuideAiImportModal](../admin/src/components/guide/GuideAiImportModal.vue) | 复用输入与差异选择，换产物 | 现有导入入口过渡到任务建议。禁止整包覆盖当前线上。未读、无证据、等待回复、被拒绝分别有去向 |
| [GuideLivePreview](../admin/src/components/guide/GuideLivePreview.vue) | 只保留编辑预览 | 正式试用必须运行真实 H5 视图与同版候选。编辑器内渲染或看过弹窗不算 T17 通过 |
| [StickerAndBackupView](../admin/src/views/StickerAndBackupView.vue)、[VoucherVerifyView](../admin/src/views/VoucherVerifyView.vue)、[DashboardSavingsView](../admin/src/views/DashboardSavingsView.vue) | 复用工作台，不重做视觉 | 贴纸关联当前正式入口，导出与回读按许可。凭证展示使用受理时数据，周报与看板共用结果口径，试用不入账 |

**低成本试用方案**　管理端通过已认证的 owner 会话发起私有试用。建议复用 H5 同一份前端构建，使用同源受保护的试用入口和独立取数适配器。开发环境需验证两个端口通过代理进入同源路径。禁止在地址栏传登录凭证、依赖公共 preview 参数或把商家令牌交给普通买家页面。服务端每次核对操作者、企业、候选与有效权限，限时、禁公共缓存，身份过期返回登录。试用适配器封住事件、真实申请、消息和印刷命令，服务端也拒绝相关写入。若同源接入评审不通过，先抽取同一 H5 任务视图和路由决策供私有壳调用，不能以仿真图替代正式验收。

### 后端与部署

| 当前落点 | 可用部分 | 须替换或补齐 |
| --- | --- | --- |
| [商家账号与工单](../backend/app/api/merchant_routes.py)、[工作台路由](../backend/app/api/v1/merchant_routes.py) | 登录、账号状态、负责人校验、核销及纠错入口 | 统一新命令的企业与产品校验。新模式机型拒绝旧写入旁路。不要复制两套鉴权 |
| [原件服务](../backend/app/services/guide_materials.py#L43)、[收件路由](../backend/app/api/v1/merchant_routes.py#L259) | 文件类型与像素校验、摘要、暂存后落盘、分项重试 | 当前目录由商家、产品、批次决定，按类别和摘要落盘。改为企业内不可变版本与独立许可绑定。删除前查引用。文件和事务不一致要能修复 |
| [merchant_svc](../backend/app/services/merchant_svc.py#L385) | 保留经营参数、消息、媒体转码、账号等既有能力 | create_product_and_channel 改真空机型。update_product_commercials 只写经营参数。save_or_update_guide、authorize_guide、状态、删除分流。周报 [1257 行起](../backend/app/services/merchant_svc.py#L1257) 与核销结果统一 |
| [h5_routes](../backend/app/api/h5_routes.py#L74) | 沿用 H5 路由、语言与渠道限制的入口 | 当前查全表再找 ID、型号、短码。改唯一入口解析。模型详情、列表、问答、拍照、凭证、事件都按一份正式范围判断。公开端不接收草稿 |
| [ai_assist_svc](../backend/app/services/ai_assist_svc.py#L128)、[guide.py](../backend/app/schemas/guide.py) | 模型通信、结构化解析基础、图片质量检查、局部润色 | 禁止给新路径调用跨批次聚合、默认造步骤与承诺的回退。整稿生成仅供隔离研究。增加按证据候选、局部拒收、有效范围与用量检查 |
| [backup_svc](../backend/app/services/backup_svc.py#L217)、[maintenance_svc](../backend/app/services/maintenance_svc.py#L98)、[sticker_svc](../backend/app/services/sticker_svc.py) | 保留打包、清理、制码工具 | 现有备份和清理依赖 config_json。新路径同时识别草稿、候选、正式与历史引用。公开导出排除原件。新数据不得由旧清理任务误删 |
| [DB 模型](../backend/app/models/db_models.py)、[数据库初始化](../backend/app/core/database.py)、[PG 脚本](../deploy/postgres_schema.sql)、[迁移目录](../backend/alembic) | 复用 SQLAlchemy、SQLite、PostgreSQL、既有迁移基础 | 明确每批结构的迁移顺序，核对旧库初始版本。生产变更使用可审计迁移，避免 create_all、补列和手工 SQL 三方互相漂移 |
| [Nginx](../deploy/nginx.conf)、[Compose](../deploy/docker-compose.yml)、[Dockerfile](../backend/Dockerfile)、[前端代理](../admin/vite.config.ts) | 复用部署形态与数据持久卷 | 当前代理上限 20M，路由非图片 15 MiB。只对新原件入口放宽至能容纳 30 MiB 文件加封装，不能只改按钮。买家上传和视频限制保持独立。验证多 worker 共享调用上限 |

**先确认这四处容易遗漏的依赖**

1. 浏览器可选 PDF/DOCX 和后端可验格式不能证明能定位页段。[依赖文件](../backend/requirements.txt) 未显式列出 PDF 解析、页面渲染或 OCR 专用依赖。W1 用真实样本验证授权、许可、内存与页定位，选择一条可用的原生文字路径和一条局部图片路径，保留人工选页。不能以网页提取替代服务端实测。
2. 现有 [静态挂载](../backend/app/main.py) 有 /cdn 和 /uploads。新原件与未公开副本必须置于私有路径。需要撤权的展示副本通过受控读取，不能给一个长期公开的直链后声称可撤销。
3. 容器启动两个应用 worker。[现有限流器](../backend/app/core/soft_limiter.py) 需实测共享行为。试点优先采用可验证的单一预算入口，没验证跨进程前将付费建档调用限定在一个受控执行入口，并验证全站共用上限，不能简单每进程放行 20 次。若做不到先关闭付费路径。
4. [现有测试](../backend/tests/test_v1_closed_loop.py#L82) 明确断言五张表。另有两处同名 test_merchant_video_upload_and_safe_delete_protection，应在 W1 比较两段、核对实际收集，必要时分别命名。不能沿用历史通过数量直接判断本轮基线。

## 2　五个模块的最小接口

继续在既有服务内完成，以下为拟议职责和相对路径。商家路径以 /api/v1/merchant 为前缀。命令采用既有 0.4 的请求键与版本约定，商家操作名称及输入以[生命周期](product-lifecycle-v04.md)为准。对同一业务只保留一份领域实现。商家后端维护一份固定类型列表和动作检查表，前端只展示后端返回的允许动作，不建立独立可编程规则平台。

| 模块 | 拟议操作 | 输入、输出和必须拒绝的情况 |
| --- | --- | --- |
| ① 收件 | POST /sources，GET /sources/receipts/{key}，POST /sources/{source}/bindings | 一文件一收据，企业、原件版本、用途与页段，P 可空。回就绪、重复候选、待核或实际失败。不能猜其他企业是否存在同文件。撤权追加决定 |
| ② 私有工作稿 | POST /products，GET /products/{P}/work，GET /products/{P}/impact，POST /products/{P}/changes，POST /products/{P}/decisions | 建空稿。提交预期对象头、选中变化、关系和证据，回受影响目标与新修订。核准另验具体成员、职责、轮次和责任依据。拒绝旧头、错款引用和无依据签认 |
| ③ 发布与试用 | POST /products/{P}/candidates，GET /products/{P}/candidates/{C}/preview，POST /products/{P}/candidates/{C}/checks，POST /products/{P}/publications，GET /products/{P}/publications/receipts/{key}，POST /products/{P}/suspensions，POST /products/{P}/restorations | 明确纳入、保留和撤下，返回冻结摘要、阻断和定位。发布验操作者、声明、试走、基线和许可。重试取原回执。停止分发立即生效 |
| ④ 买家读取和动作 | 兼容 /api/h5/models/{id}，为新模式增加目标读取与选择处理，沿用 /api/h5/events、/claims、/ai-assist | 解析永久入口、正式版本、范围与稳定目标，回当前屏和允许动作。只有服务端核实的结果可写对应事件。所有入口统一拦截无授权、过期、危险或错款动作 |
| ⑤ 建档辅导 | POST /extractions，GET /extractions/{run}，POST /extractions/{run}/continue，读取当前任务待核项 | 一轮选择已许可的来源、范围、目标和预计用量。回已读区间、证据候选、原因和下一问。采用仍走模块②。模型不直接保存事实、批准或调用发布 |

**保存的可验证合同**　提交商家身份由当前会话提供。一次操作带唯一请求键、目标产品、基线对象头集合、稳定成员键、所选差异与依据。只有成功时才更新相关修订，其他对象不动。409 展示基线值、当前值、我的值，重新选择后新请求。403 说明无权，404 区分对象不存在与版本接口不可用，413 说明本文件上限，422 显示具体可修正项。网络中断先查原回执。超时不推断失败或再次计费。

### 首轮 AI 最小闭环

1. 选择适用目标。可读 PDF 和文本取原文与位置，局部页面缺符号时只在授权范围内补读图片。T09 每次领取小段，处理在事务外，写回校验用途、轮次、attempt、对象头与费用。前台离开后能恢复剩余段，不声称已后台完成。
2. 每类任务只收固定候选。装箱候选含包装、实物、随附形态、每台数量、单位、位置与证据。换芯目标含适配依据、允许执行人、已做状态分支、面板、动作、反馈、必要后续、未恢复出口与证据。来源存在矛盾时保留双方。丢单位、否定、限定、图标或引用越界则拒绝对应部分。
3. 程序比较当前范围、结果和出口。先查已有依据，按错款或危险、当前强依赖、结果、求助排序。不为未开放的申请收 SKU。选项和允许后果由程序产生，中文问题可直接使用模板。商家改写需求只产生可选差异。
4. 示例原话「一般两只」保留但不写确定数量。一次追问仍模糊，创建对应待核，移到下一个可推进问题。商家确认时给原话与作用范围。新版本不继承不相容的决定。
5. 关闭 AI 后同一工作稿能手填、看出处、核准、试用和发布。未匹配的买家问答回手动目录。纸面资料样本见 [0.6 真实推演](product-ai-real-material-walkthrough-v06.md)，能力结论见 [0.5 评估](product-ai-evaluation-v05.md)。

## 3　每批数据变更和切换策略

| 批次 | 涉及的表和实际工程量 | 这一批不做 |
| --- | --- | --- |
| E0 保留现有 5 表 | 公开读白名单、旧写冻结或隔离、核销和兼容回归。T03 旧 config_json 只作未迁机型受保护来源 | 不依赖新表才能封闭公开草稿 |
| E1 到 8 表 | T06 入口、T07 原件版本、T08 许可。先保留旧码和历史 ID 对应关系，再让公开型号退出全局标识角色。T03 增加并区分读取模式 | 不强迫先建产品，不用原件地址作公开图 |
| E2 到 13 表 | T10 对象头、T11 固定类型修订、T12 引用、T13 证据、T14 业务决定。T03 草稿序号与对象头分开。T13 可先不依赖 T09 | 不做字段编辑平台、审批流设计器、自动冲突合并 |
| E3 到 17 表 | T15 整款候选、T16 版本成员、T17 试走、T18 正式发布或暂停。T03 当前指向、T04 事件依据、T05 工单发布范围按依赖补齐 | 不生成所有潜在组合、不做多活版本和增量缓存 |
| E4 保持 17 表 | 用固定对象类型追加顺序步骤、独立说明、现象和返回结果。原现象与本次已试动作放运行上下文 | 不增加买家会话表、通用节点表或新场景 |
| E5 到 18 表 | T09 整理区间、尝试、预算记录和定位，补齐可空外键。剩余任务由短调用续接 | 不新增持久聊天、全局派工、模型集群或计费平台 |
| E6–E7 不再新增业务表 | 服务资格、工单固化、事件与财务核对、样贴、上线与恢复 | 不引入 ERP、买家账户和第二品类定制 |

**为什么保留这些关系**　如果省掉 T12，改面板或撤回图片时就需解析每份正文判断影响。省掉 T16，就难以回答这张旧贴纸正在使用哪次决定。省掉 T17，就不能证明本次授权试走的是同一份内容。保留关系并收窄类型和操作，让首款按固定查询完成反查。表名、外键与索引沿用 0.4，后续落地时只维护一套正式结构。

**切换顺序**

1. 冻结旧入口映射，盘点短码、旧型号、历史 ID、批次、渠道和冲突。旧型号跨商家不能直接作为新入口。SQLite 唯一约束变更先用副本演练表重建，PG 验迁移与恢复。映射冲突逐项确认，不重新分配旧码。
2. 仅在试点机型写新模式，禁止两套编辑同时写。旧数据分正式、私稿、无法确认三类，无法核实授权、样例媒体、同码多件、默认承诺隔离。保留旧工单、客户凭证、经营参数、原短码及当时依据。
3. 对比旧入口与新候选的已知、未知、失效、无 AI 路径。背靠真实 H5 试用，业务复核并授权。发布事务固定当前正式事件与选中对象版本，发布后从实际短码回读和实扫。未选私稿不能随重建混入。
4. 错误即停止相应目标，无法隔离则停整款。保留已受理工单。只允许回到仍合法且验证过的已知版本或安全只读出口，不能重开公开预览或已撤销的旧内容。数据库回滚单独在演练副本验证，不用覆盖生产数据处理内容错误。

## 4　交付包、测试与退出条件

| 包 | 工程交付 | 必测回归与对应验收 |
| --- | --- | --- |
| E0 | 公共投影、认证、空机型、旧写限制、统计纠偏 | 匿名、客服、其他企业均不能读私稿，授权不跨批次，未确认不开放。输入为空无虚构数据。A01–03、A07、A09–10、A13–14 |
| E1 | 入口迁移、收据、许可、原页定位 | 大文件过代理，超限如实提示，重复只存同企业授权版本，失败重传，撤权和文件缺失可处理。A11–12、A18 |
| E2 | 一次草稿保存和单事实核准 | 变包装不改老版，改数量不改补发包，技术与仓储决定不互相覆盖。并发同项报冲突，不同项保留。A03–04、A08 |
| E3 | 固定候选、私有试用、授权与暂停 | 未勾选、试用缺失、过期、旧基线不发。并发与超时只切一次。旧码、撤回、读权限和恢复。A05–06、A16–17、A19–21 |
| E4 | 已选任务必要模板与单层分流 | 两次点选看懂按键，试过仍亮不再复位，危险停止，未知面板不跨款，返回不丢原问题，日常不计排障。换图、改变动作顺序和改关键数字分别重核。A09、A14、A22 |
| E5 | 两类有依据的候选与辅导 | 真实 W、B/C、P 样本覆盖不同语义、扫描和图标。20,000 字不静默截断。超限、撤权、模型失败、旧尝试晚回、重复语言与禁用模型。核对 [M01–M12](merchant-agent-v07.md) |
| E6 | 人工、受理、客服、结果、账单 | 同码多件拒绝，政策未知不免费。已核销与拦截分开，已自助解决不计硬省。申请资格需要的多方核准与撤回。A08、A10、A13、A15 |
| E7 | 新库、老库、入口、备份和样贴 | 新建及升级两条路径，真实媒体存在性核查，快照恢复、渠道回归、两端试用及失败处置。最终执行 A01–A22 全集 |

**开发时的验证计划，当前未执行**

- 后端从 [现有闭环测试](../backend/tests/test_v1_closed_loop.py) 和 [AI 测试](../backend/tests/test_merchant_ai_studio.py) 起步。先在隔离环境做 pytest --collect-only 和基线，再加 E0–E7 用例。旧断言里依赖假数据、无条件免费、公开草稿或库表精确数量的部分逐一替换为正反例，保留原有权限、核销和部署回归。
- 两端各在应用目录执行 npm run build。管理端 build 包含类型检查，H5 的 build 仅为 Vite 构建，需另行核对类型检查环境。另测 320、390、430 移动宽度与 600、900、1440 后台宽度。真实手机验证弱网、锁屏、浏览器返回、拒绝拍照和相机扫码。
- 新库、带旧产品的 SQLite 副本、PG 部署副本各验建库、迁移、重复启动与恢复。文件先存后入库失败、数据库有记录但字节缺失、媒体清理遇到历史引用分别演练。代理前后上传同一批资料对照回执。两 worker 同时请求时验证预算总上限。
- 验收证据按日期、版本、操作者、用例、实际结果与缺陷留档。未执行、手工静态走查、自动测试和真实商家试用分别记录。实施并实测后再按仓库要求更新开发进度和现状。
