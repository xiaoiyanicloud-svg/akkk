# 一物一灵｜平台 MVP 开发任务表

**最新开发入口**　[商家从资料发布新产品](prototypes/ling/index.html#start/900) ·　[四大指南与小灵](prototypes/ling/index.html) · [97 个场景与 168 张界面截图](prototypes/ling/README.md) · [L 批交付单](platform-ling-delivery.md)。首批 MVP 包含已放行的 Q 和已做本地联验的 L。旧版 [Q7 对照稿](prototypes/q7/README.md) 仅用于复核 Q10。

2026-12-28 · 基线 `4d2d79e` · G01–G03 与 Q01–Q10 本地自测及五项复核修正完成，用户已指示复验 L10 五项后接续 V、S。下列 output 下的自测记录与对照页保留在本机。

[首批验收与边界](../output/platform-q-20261228-0149/README.md) · [48 组同宽对照](../output/platform-q-20261228-0149/compare.html) · [92 项完整回归](../output/platform-q-20261228-0149/acceptance-suite.log)

**首批产品目标**　商家交已有资料，由小灵识别产品、整理结构、提出关键差异并生成可预览的整款初稿。商家只确认有影响的事实、试用并签发。买家首页以安装教程、使用教程、产品说明书和故障排查为四类主入口，按已核准和适用内容展示。每一类都可就地问小灵，客服按本次接待引用同一正式依据。Q7、L2、T8 是合成验收样例。

[开工检查、接口约定和验收用例](platform-first-delivery.md) · [交互修订](platform-interaction-revision.md) · [平台设计](platform-mvp-design.md) · [原始执行任务书](development-handoff-v1.md) · [最近工程进度](progress-log.md)

## 商用前工作 · 2026-12-28

**当前状态**　R01–R06 本地范围均已通过，保持 18 表。后端 120 项、双端类型和构建、31 条浏览器场景及四款 43 项抽查通过。新版指南写入采用本地显式配置，默认关闭。原六页及 L/V/S 记录保留历史验收口径。

[本地报告与各项日志](../output/commercial-20261228/README.md) · [最新截图](../output/commercial-20261228/gallery.html) · [启动条件、限制和需负责人配合事项](commercial-readiness.md)

**环境复验**　R03–R04 已通过 [Docker 单机合成联验](../output/environment-20261228/README.md)。真实 PostgreSQL、Nginx、多进程、停写异库恢复及重启回读已覆盖。修复分域预览入口和并发扫码回执。见[复验步骤](../deploy/acceptance/README.md)。

**下一步**　确定实测模型预算及授权样本，再做现场真机、独立盲测和首店对账。生产签发需要另行批准和限定企业范围的写入策略。真实资料、付费调用、外发和生产变更尚未执行。

| 编号 | 优先级与依赖 | 开发交付 | 本地验收 | 外部验证 |
|---|---|---|---|---|
| R01 | P0 · S05 和六页 | 新版指南试走及人工签发，分开控制写入和已签版本读取 | 关闭时拒绝，授权后从原件到回读，缺终点、过期、篡改、撤权、越权拒绝，旧版兼容 | 厂家核准和发布批准 |
| R02 | P0 · R01 | 模型接入、用量成本与失败处理 | 本地替身核对真实调用路径、用量和费用口径、超限和断线降级 | 指定模型、报价和预算，真实质量盲评 |
| R03 | P0 · R02 | 数据库、代理、多进程和恢复 | PostgreSQL 16 双次升级、HTTPS 分域、并发去重、18 表与 72 个私有文件恢复 | 实际部署域名、证书与存储边界 |
| R04 | P0 · R03 | 运营身份、私有记录持久化及恢复 | 账号、运营会话跨进程与重启、恢复后强制重新登录、审计和撤权回读 | 现场凭据和存储环境 |
| R05 | P1 · R04 | 扫码、移动端、弱网与交互验收 | 四款原入口、六种宽度、断网及重试、实扫回执与样贴锁 | 实物真机、照片和独立盲测 |
| R06 | P1 · R05 | 商家试点和价值核验 | 区分演练和实测，核销量、净节省、成本与样本完整性，复核负值 | 首店匿名观察和对账 |

## 开工顺序

**Codex 全权负责本地开发**，由同一个主窗口完成需求核对、环境准备、前后端开发、联调、浏览器走查、修复、回归和交付。用户负责阶段检查和未授权事项的决定。无需用户在两个窗口之间拆任务或自己跑命令。

| 当前项 | 状态 | 接下来要做什么 |
| --- | --- | --- |
| 最新设计与离线原型 | 已整理 | [L 批交付单](platform-ling-delivery.md) 为新版范围，[Q 批交付单](platform-first-delivery.md) 保留原有契约与 C 用例 |
| G01–G03 | 本地复核完成 | [基线](../output/platform-q-20261228-0149/baseline.md)记录历史覆盖和未实测范围 |
| Q01–Q10 | 已放行 | [C01–C12](../output/platform-q-20261228-0149/README.md) 与 [界面对照](../output/platform-q-20261228-0149/compare.html) 可在本机复核 |
| L01–L10 | [5 项本地复验通过](../output/platform-lvs-20261228/L10.md)，实扫等现场项未验 | [本轮 65 项矩阵](../output/platform-l3-20261228/coverage.md) · [前轮 C01–C12 与 D01–D24](../output/platform-l2-20261228/README.md)。候选试走签发仅限合成环境，默认拒绝 |
| V01–V05 | [本地合并复测](../output/platform-lvs-20261228/V.md) | 191 份指纹相符，后端 104 项通过，双端类型、构建和三端操作已复验。现场实扫、厂家签发待验 |
| S01–S05 | [本地交付与边界](../output/platform-lvs-20261228/README.md) · [三端截图](../output/platform-lvs-20261228/gallery.html) | 后端 106 项通过。见 [A01–A22 覆盖与未测项](../output/platform-lvs-20261228/A01-A22.md)。待用户检查与现场验证，默认协议关闭 |
| 59、61–65 独立工作页 | [本地联验与异常复测](../output/platform-six-20261228/README.md) · [原稿与实装图册](../output/platform-six-20261228/gallery.html) | [操作与接口](platform-operations.md)。默认关闭运营入口与新版指南签发。保留原分批证据 |

### 2026-12-28 · 六个独立工作页

原型编号沿用 [L10 的 65 项矩阵](../output/platform-l3-20261228/coverage.md)，其中 60 已有实装。本节更新原来标为后续评审的六项。用真实角色进入各页面，证据取自隔离本地应用。

| 页面 | 实施位置 | 本地验证 |
|---|---|---|
| 59 多会话跟进 | [客服页](../admin/src/components/SupportFollow.vue) · [客服接口](../backend/app/api/support_routes.py) | 两次交接独立编号，切换保留本单，结束前重验，关闭后清理上下文 |
| 61 交付队列 | [内部工作台](../backend/app/ops/app.js) · [交付服务](../backend/app/services/ops_delivery.py) | 空企业、同名店、逐入口渠道、版本和验样状态，按风险筛选并核对责任人 |
| 62 平台抽查答复边界 | [抽查页](../backend/app/ops/quality.js) · [抽查服务](../backend/app/services/ops_quality.py) | Q7、L2、T8、M4 共 43 项通过。只运行服务端合成题，验证正式读取和客服范围 |
| 63 企业开通 | [运营鉴权和接口](../backend/app/api/ops_routes.py) · [开通测试](../backend/tests/test_ops_delivery.py) | 负责人登录空工作区。重复请求、换渠道、同一编号绑定另一家、仅站内企业增加直销入口等受控 |
| 64 样贴退回复核 | [巡检页](../backend/app/ops/inspection.js) · [巡检服务](../backend/app/services/ops_inspection.py) | 退回锁定批印，厂家重验后由平台复核，发布事件不变。实体样贴和真机实扫待验 |
| 65 试点复核 | [运营工作台](../backend/app/ops/app.js) · [试点服务](../backend/app/services/ops_delivery.py) | 换版本阻止填写、换问题清空旧数，演练及未接通不计算净节省。真实首店待验 |

[六页和四款抽查](../output/platform-six-20261228/six-accepted.log) · [三角色走查](../output/platform-six-20261228/all-final.log) · [默认门禁下的 Q7 双次签发、撤权和客服并发](../output/platform-six-20261228/legacy-final.log)。平台入口为独立具名账号，不能代厂家签发。现场证据和生产部署边界见[操作说明](platform-operations.md)。

### 历史记录 · 2026-12-28 L10 第三轮逐场景复核

| 范围 | 本轮结果与证据 |
|---|---|
| L02–L06 | [安装与结果](../output/platform-l3-20261228/h07-use.log)、[未试和已试分流](../output/platform-l3-20261228/h06-fault.log)、[缩放、原热点与停发](../output/platform-l3-20261228/extra02.log)。专业安装准备、异常选项、保养分区仍有差距 |
| L07–L08 | [资料收件与选款](../output/platform-l3-20261228/m07-files.log)、[阅读灯适用性及私有试问](../output/platform-l3-20261228/m07-trial.log)、[两次签发](../output/platform-l3-20261228/signoff03.log)。单项编辑布局仍需对齐。运营仅有[合成抽查记录](../output/platform-l3-20261228/quality.json) |
| L09 及 Q 回归 | [客服换单](../output/platform-l3-20261228/cs04-answer.log)、[站内接待](../output/platform-l3-20261228/cs04-gap.log)、[并发核销与更正](../output/platform-l3-20261228/finance03.log)。跨班跟进和平台后续页面不计作首批实装 |
| L10 | [完整报告](../output/platform-l3-20261228/README.md)与[90 组同宽对照](../output/platform-l3-20261228/compare.html)。本轮 54 项通过、5 项部分符合、6 项暂无独立业务页。两轮共 91 个不同原型有真实截图。后端 101/101，双端类型和构建通过。默认门禁仍关闭，D10 实拍、D20 盲测及真实模型尚待验证，V/S 未启动 |

### 2026-12-28 L10 补测

| 任务 | 结果与后续 |
| --- | --- |
| L02–L04 | [两个会话交付与使用前提一致](../output/platform-l2-20261228/live-panels06.log)，[多项交付独立选择](../output/platform-l2-20261228/live-multiple.log)，[横图换竖图、重标与返回](../output/platform-l2-20261228/live-panels05.log) |
| L05、L06 | [问法与风险](../output/platform-l2-20261228/confirm-edges.log)、[另 12 题](../output/platform-l2-20261228/confirm-holdout.log)、[四款手动和辅助计时](../output/platform-l2-20261228/confirm-timing.log)。真实独立盲测、实拍和外部模型未验 |
| L07、L08 | [切店及迟到回包](../output/platform-l2-20261228/resumed-races.log)，[新图签发及旧地址失效](../output/platform-l2-20261228/live-panels04.log)，[12 次签发和 111 项试走](../output/platform-l2-20261228/live-audit.log)，[默认拒绝冻结](../output/platform-l2-20261228/default-check.log) |
| L09 | [乱序换单](../output/platform-l2-20261228/resumed-reorder.log)、[款式更正及站内限制](../output/platform-l2-20261228/live-correct.log)、[旧答复选择前重验](../output/platform-l2-20261228/confirm-withdraw.log) |
| L10 | [100 项后端回归](../output/platform-l2-20261228/releasecheck-suite.log)、双端类型及构建通过。[144 组同宽对照](../output/platform-l2-20261228/compare-73277548ec.html)对应 32 个不同原型场景。[另 65 个场景](../output/platform-l2-20261228/coverage.md)本轮只复核原型，待业务逐一配对。完成独立复验和用户检查前不启用默认协议，不转入 V/S |

### 2026-12-28 首轮本地联调记录（补测前）

| 任务 | 结果与后续 |
| --- | --- |
| L01、L07a、L07b | [改前基线](../output/platform-l-20261228/before.log)与[原件及用途检查](../output/platform-l-20261228/edge05.log)。五个建档接口已注册。正逆序收件、完整型号、缺页、失权、选行和私稿修订已测。补测切店与网络迟到组合 |
| L02、L03、L04 | [四类入口和原步返回](../output/platform-l-20261228/walk10.log)、[未找到和试过仍失败](../output/platform-l-20261228/negative01.log)、[撤权与停发](../output/platform-l-20261228/edge06.log)。专业交付串接、跨设备及换图重标仍需补齐 |
| L05、L06 | [本机图片核对](../output/platform-l-20261228/photo02.log)、[同义问法与风险](../output/platform-l-20261228/edge05.log)、[留出问题](../output/platform-l-20261228/holdout.log)。仅本地规则和人工手选，待独立盲测 |
| L07c、L08 | [合成画板带图建档与签发](../output/platform-l-20261228/merchant10.log)、[10 次签发与 76 项试走复核](../output/platform-l-20261228/audit-final.log)。限隔离协议验收进程。[默认配置](../output/platform-l-20261228/default-final.log)仍拒绝冻结新版候选 |
| L09 | [四款买家与客服回读](../output/platform-l-20261228/contact04.log)、[两家同名机型](../output/platform-l-20261228/tenants01.log)。旧核销与经营权限纳入后端回归 |
| L10 | [后端 98 项](../output/platform-l-20261228/final-suite.log)、双端类型及构建通过。[六宽度对照册](../output/platform-l-20261228/compare-3f7fa25f24.html)共 100 组。原型全部场景、独立复验与上述待验项尚未完成，V、S 继续排队 |

## 交付纪律

- 前置栏使用任务编号，工作范围列说明本卡主要改动区域，全部由 Codex 负责。沿用已实现能力，先复现，再决定修改或补证据。只读复核和无冲突的测试准备可并行。同一文件、同一测试库不要由多个窗口并发写入。
- 每完成一张，在对应行追加状态、证据目录、实测结果和遗留项。每轮实测后更新 [progress-log.md](progress-log.md)，变更架构或阶段时同步 [AGENTS.md](../AGENTS.md)。交付时明确区分自测、独立复验、真机和商业验证。
- 先跑通一条真实链路再扩展。G03 后按依赖安装、复验失败数和业务改动评估剩余工作量。下列分批只安排本轮增量，不重新定义 E 阶段。

## L　首批 MVP 核心交付 · 四大指南与小灵

**Q10 已放行，L10 五项已本地复验，按用户指示接续至 S05。** 保留 G、Q 的已有成果与 C01–C12 回归。L 是产品交付任务编号，不新增 E 阶段、业务表或外部授权。

[逐页交互与接口、异常、验收](platform-ling-delivery.md) · [按任务找界面](prototypes/ling/README.md) · [原型演练证据](prototypes/ling/walkthrough.md)

| 任务 | 前置 | 工作与现有落点 | 提交验收的证据 |
| --- | --- | --- | --- |
| L01　冻结基线与样例 | Q10 检查放行 | 在现工作区复核 [Q 验收](../output/platform-q-20261228-0149/README.md)。对照 [正式读取](../backend/app/services/official_state_svc.py)、[共享模型](../shared/task-runner/taskRunnerModel.ts) 和 [商家总览](../admin/src/components/guide/ProductDesk.vue)，先定通用产品、证据、目录、核准和发布契约。准备两家同名机型以及净水机、台灯、随行杯的独立合成材料 | 记录改前截图、实际请求响应、权限表、缺口和可复跑的隔离数据准备。L01 前后端起手项见交付单 |
| L07a　交资料，免填表起步 | L01 | [产品工作台](../admin/src/components/guide/ProductDesk.vue)、[收件箱](../admin/src/components/guide/SourceInboxDrawer.vue)、[收件服务](../backend/app/services/source_inbox_svc.py) 支持未建产品先收件。逐份回执，重复不重读，选择用途、未读补救、暂存续办 | D14、D21。[空白起步](prototypes/ling/index.html#start/600) 先交资料。关闭 AI 可手动整理，未同意不送读 |
| L07b　识别产品，生成整款初稿 | L07a | [建档辅导](../admin/src/components/guide/ExtractionCoachDrawer.vue)、[提取服务](../backend/app/services/extraction_svc.py)、[工作稿](../backend/app/services/knowledge_studio_svc.py) 用同一资料轮次认款、定位冲突、匹配本店或原位建新，按栏目出成品和来源。一次只问影响结论的一项 | D14、D15、D21。[型号差异](prototypes/ling/index.html#split/600) 和 [整款初稿](prototypes/ling/index.html#product/900)。换一套材料可生成不同产品，无需改业务分支 |
| L02　正式目录与移动首页 | L01 | [H5](../backend/app/api/h5_routes.py) 输出可读目录与来源指针，[App](../frontend/src/App.vue)、[正式页](../frontend/src/views/PublishedTaskView.vue)、[共享体验](../shared/task-runner/SharedTaskExperience.vue) 实现四主入口、机型图、小灵、续看与四 Tab | D01、D02。三个窄屏宽度，四栏先于问答。无内容有真实出口，仍保留 Q 的两次点击查型号 |
| L05　小灵共用判断 | L01、L02 | [H5 问答](../backend/app/api/h5_routes.py)、[助手服务](../backend/app/services/ai_assist_svc.py)、[正式适配](../backend/app/services/lookup_release_svc.py) 与 [客服](../backend/app/api/support_routes.py) 复用范围、风险、缺失项和依据校验。先去掉无命中取第一项 | D08–D11。允许的本地实现至少通过同义、否定、矛盾、未知、暂停、跨企业与风险混合文本。记录推理来源 |
| L03　安装和使用 | L02 | 共享任务模型和正式页支持主机点检、专业交付、配件单步正误对照、取水及保养。复用 [交接](../shared/task-runner/GuideContact.vue)，核对后端事件资格 | D03–D05。安装末尾与使用入口共用前提和动作。配件、主机和只读任务不混记 |
| L04　说明书与排障 | L02、L03 | 在共享体验、[图片读取](../shared/task-runner/usePanelPictures.ts) 和 [热点编辑](../admin/src/components/guide/StepHotspotEditor.vue) 做图文双向定位、原位返回、排障返回原现象及停止 | D06、D07。换图重验，已试过不循环，失效步骤不能跳首项 |
| L06　任务内问小灵 | L03、L04、L05 | [AI 页](../frontend/src/views/AiView.vue)、[请求层](../frontend/src/utils/api.ts)、[共享查询](../shared/task-runner/GuideLookup.vue) 与交接页接入当前步骤、图片候选、只问一项、依据、回到原处和手动退路 | D08–D13。四类任务都有就地问答。两种包装说法同结论，改选撤销，禁用模型仍可操作 |
| L07c　核准并确定首发范围 | L07b、L02 | [知识档案](../admin/src/components/guide/KnowledgeArchiveDrawer.vue)、[适配编辑](../admin/src/components/guide/LookupEditor.vue)、[核准服务](../backend/app/api/v1/merchant_routes.py) 组织按证据和责任的核对清单，保留逐项决定与修订，冲突可暂缓。用同一发布中心接首发与更新 | D15、D16、D22。确认函先展开，登记与签发分开。旧回答不受待核内容影响 |
| L08　公开试问与私有试走 | L05、L06、L07c | [发布服务](../backend/app/services/release_svc.py)、[候选试走](../admin/src/components/guide/CandidateTrialRunner.vue)、[适配试走](../admin/src/components/guide/LookupTrial.vue) 分开正式问答与私有版本。运营首轮用脱敏测试记录 | D16。新增指南目标必须核对终点，不能借旧四条通过。负责人签发后再回读。平台无签发权 |
| L09　客服本单辅助 | L05、L06、L08 | [接待台](../admin/src/components/SupportDesk.vue)、[客服只读服务](../backend/app/api/support_routes.py)、[核销台](../admin/src/views/VoucherVerifyView.vue) 增加本单描述、纠正、建议、复核和匿名缺口手动转交 | D17、D18。与买家同依据，同名企业不串，纯站内零外链。切单、改词、撤权清空旧建议，保留原口令流程 |
| L10　首批联合验收 | L01–L09 | 跑完整后端回归、双端类型检查和构建，隔离浏览器走商家 → 买家 → 客服 → 商家 → 复问。跨三个品类复核共用路径，证明增录普通产品无需修改核心逻辑 | C01–C12、D01–D24 分项留证，附 6 种宽度截图、偏差及未测项。交用户检查后再接 V<br>**[本地复验](../output/platform-lvs-20261228/L10.md)**　04、08、09、37、47 五项本地复验通过。另六个独立原型页仍按原范围评审，D10 实拍和 D20 盲测待验 |

**实施顺序**　L01 → L07a → L07b → L02 → L05 → L03 → L04 → L06 → L07c → L08 → L09 → L10。L07a–c 是 L07 的三个子任务。第一件可演示成果是从资料得到可核对的整款初稿。随后用同一套结构驱动前台、试走、正式读取和客服。业务改动由同一个实施窗口落地。

**与原排期的关系**　V03 的风险优先、一次澄清、无命中保护前移至 L05–L06。S01 的单机型授权、建稿和冲突核对前移至 L07。V02 的已试失败和原位返回前移至 L03–L06。V、S 保留换版、跨入口、长资料恢复与首店回归，不重复立项。图中平台抽查、跨班跟进等超出首批的路径见各自任务。

## G　开工前复核（历史记录）

| 编号 | 工作范围 | 前置 | 任务与交付 | 完成判据 |
| --- | --- | --- | --- | --- |
| G01 | 界面 | 无 | [现有入口与页面](platform-first-delivery.md)逐屏对照交互稿。先准备合成样本、浏览器步骤和截图位置，环境就绪后采集改前画面 | H5、商家试走、客服各有一条正例和一个反例。记录已有能力、真实缺口、原型独有行为<br>**改前截图及正反例已留档**　[证据](../output/platform-q-20261228-0149/baseline.md)。原型演练与业务入口分开 |
| G02 | 服务 | 无 | 隔离依赖、测试库、媒体目录和外部服务，记录后端收集、整套回归及双端类型检查和构建 | 留完整退出码与用例数。中断单列，不能把 78 项部分结果写成通过<br>**基线 79/79，双端检查与构建通过**　[证据](../output/platform-q-20261228-0149/baseline2-suite.log)。首次沙箱中断单列 |
| G03 | 端到端 | G01、G02 | 用新的机型、入口和账户复查第三轮 R1–R7 与 P1 05–11。冻结本轮基线和待修项 | [分项复核表](platform-first-delivery.md)有结论、证据和影响范围。高风险反例未关闭时，先修该路径，其他不相关准备可继续<br>**已复核 R1–R7 与 P1 05–11，补测共同任务与回执丢失**　[证据](../output/platform-q-20261228-0149/baseline.md)。部分历史路径仅有 API 证据，真实服务商未测 |

## Q　首批已交自测的基础能力 · 正式答案与纠错

**首个可操作检查点**为 Q01–Q06。可以用约定样例先做界面，Q06 只有通过 Q05 的试走校验、接通隔离环境正式入口才算完成。商家可独立发布、客服可回读在 Q10 验收。

| 编号 | 工作范围 | 前置 | 任务与落点 | 完成判据 |
| --- | --- | --- | --- | --- |
| Q01 | 端到端 | G03 | 定下只读目录、适用范围、授权图片、交接和试走终点。准备两家同名机型、两版与缺证据样例 | [首批契约及样例](platform-first-delivery.md)经过前后端对照。未认款响应没有具体标记，旧任务仍可读<br>**通过。两企业同名、三次正式发布及混合目录**　[证据](../output/platform-q-20261228-0149/ledger.log)。仅合成样例 |
| Q02 | 端到端 | Q01 | [商家接口](../backend/app/api/merchant_routes.py)先收紧经营与导出权限，拆客服可见字段。新核销改为已核销待核，同批保护[现有统计](../backend/app/services/merchant_svc.py)、看板、周报、导出与续费判定 | cs 直接请求也不能取成本或导出。仅核销不算拦退，未知净额不可写成零。旧行区分不了依据时暂停展示相应收益，不自动改判<br>**通过。客服越权 403，5 笔待核，0 拦退**　[证据](../output/platform-q-20261228-0149/c11-c12/README.md)。旧记录不改写 |
| Q03 | 服务 | Q01 | 在 [工作稿](../backend/app/services/knowledge_studio_svc.py)、[冻结发布](../backend/app/services/release_svc.py)、[正式状态](../backend/app/services/official_state_svc.py)区分可独立查询的知识与操作任务 | 按目标取当前范围的有效答案。私稿不外泄，只有技术依据时不推出服务结论。新只读入口没有对应试走时拒绝发布<br>**通过。只读目录独立，通用及限定任务可共存**　[证据](../output/platform-q-20261228-0149/mixed.log)。适配表首批按中文文本行核对 |
| Q04 | 界面 | Q01 | [App](../frontend/src/App.vue)、[路由](../frontend/src/router.ts)、[正式任务页](../frontend/src/views/PublishedTaskView.vue)合并重复顶栏。单一产品图、按来意选任务、四个一级 Tab，保留入口上下文 | 320 / 390 / 430 px 可用。查型号无需输入，通用安装服务不被强制认款。旧款保留兼容，V1 不回读旧批次<br>**通过。三档手机宽度、单顶栏与旧路由**　[证据](../output/platform-q-20261228-0149/bundle.log)。未真机实扫 |
| Q05 | 服务 | Q03 | [试走服务](../backend/app/services/release_svc.py)按冻结目标、发布范围和精确修订核对指定答案与未知款交接。保留现有任务与失效检查 | 服务端拒绝空清单漏测、错范围、错答案和撤权后的结果。试走无正式统计、真实申请或对外副作用<br>**通过。四路径，空清单、错项、旧检查及撤权被拒**　[证据](../output/platform-q-20261228-0149/acceptance-suite.log)。私有试走无正式副作用 |
| Q06 | 端到端 | Q04、Q05 | [共享界面](../shared/task-runner/SharedTaskExperience.vue)和[共享状态](../shared/task-runner/taskRunnerModel.ts)接正式目录、认款、型号答案、包装核对、改选、返回和求助 | 用隔离发布数据跑通 C01–C05。放大返回仍在原位置，改选清除旧结论，查看或核对不计成功事件<br>**通过。C01–C05，返回、改选、放大、交接和断网已复测**　[证据](../output/platform-q-20261228-0149/c01-c05/README.md)。短视口模拟，未测真机输入法 |
| Q07 | 界面 | Q06 | [产品指南](../admin/src/views/GuideBuilderForm.vue)、[知识档案](../admin/src/components/guide/KnowledgeArchiveDrawer.vue)落四栏、线上与私稿对照、单行证据、暂存与分开登记 | 600 px 能切四栏，先看回执再登记。选错原表不能保存，冲突不丢输入，未核准内容不外发<br>**通过。四栏、错行、暂缓、冲突与厂家回执**　[证据](../output/platform-q-20261228-0149/c06-c09/README.md)。未保存选择只在本次编辑会话保留 |
| Q08 | 端到端 | Q05、Q07 | [发布中心](../admin/src/components/guide/ReleaseCenterDrawer.vue)与[试走器](../admin/src/components/guide/CandidateTrialRunner.vue)增加只读终点、范围差异和明确签发，接回正式阅读 | 商家用界面独立建成并发布。先发适配，再补服务，两次均能从原入口回读，覆盖 C06–C09<br>**通过。两次真实界面签发，均完成四条试走并原码回读**　[证据](../output/platform-q-20261228-0149/c06-c09/all.log)。样贴另属 V04 |
| Q09 | 端到端 | Q02、Q06 | [客服台](../admin/src/views/VoucherVerifyView.vue)把答复和查口令分开。接同一正式读取，明确未识别、已尝试、仅站内与服务异常。先处理输入变化、旧详情和迟到请求 | C10–C12。只在允许时发入口。按 Enter 不核销，改口令马上撤销上一单操作，查错回焦。普通跟进先在原渠道登记<br>**通过。C10–C12，渠道、延迟、查错、核销及经营保护**　[证据](../output/platform-q-20261228-0149/README.md)。跟进保留原渠道登记 |
| Q10 | 端到端 | Q08、Q09 | 交叉使用两个独立浏览器上下文走完整的商家、买家、客服路径，保留改前改后对照与负例 | C01–C12 逐条留证。任何错款答案、绕过签发、泄露私稿、错误记账、失效后继续，均须修复再交用户检查<br>**本地自测通过。C01–C12、92/92、双端检查与构建、48 组同宽对照**　[证据](../output/platform-q-20261228-0149/README.md)。待用户检查与外部环境复验 |

**以上为 Q 的历史交付记录。** 后续按 L 处理，C01–C12 继续回归。

## V　第二批，换版、走不通和安全停止

| 编号 | 工作范围 | 前置 | 任务与落点 | 完成判据 |
| --- | --- | --- | --- | --- |
| V01 | 服务 | L10 检查 | 扩展[正式状态](../backend/app/services/official_state_svc.py)、[发布服务](../backend/app/services/release_svc.py)的当前在用影响分析、精确撤下与恢复核对 | 同一入口换版只读有效修订，撤回新图不污染旧款。恢复不夹带未选私稿，不复活旧许可<br>**[本地复验](../output/platform-lvs-20261228/v01.log)**　7 项通过。按事件与修订反查正式在用影响，暂停后移除。多进程待验 |
| V02 | 界面 | L10 检查 | 复核 L03–L06 并补齐跨版本的观察、纠错、已试失败、可编辑摘要、断网、换版和续看状态 | 放大、返回、改款和切任务只保留有关事实。明确失败不再循环，误选可纠正，断网不能跳步或假记账<br>**[本地复验](../output/platform-lvs-20261228/acceptance.log)**　原入口失败重访、误选纠正、离线阻断、图解返回和旧书签通过。真机弱网待验 |
| V03 | 端到端 | V01、V02 | [H5 分流](../backend/app/api/h5_routes.py)和[前端请求](../frontend/src/utils/api.ts)复验 L05–L06，对换版、多入口、不同语言和离线恢复补齐覆盖 | 「还亮」「没查过」「查过仍亮」分别处理。高危与普通词同时出现时停止。旧链接、刷新、退回均不能绕开服务端限制，无模型仍可用<br>**[本地复验](../output/platform-lvs-20261228/v034.log)**　与 V04 合计 5 项通过。否定、风险优先、渠道语言、旧上下文已复核。未调用真实模型 |
| V04 | 端到端 | V01 | [贴纸部署](../admin/src/views/StickerAndBackupView.vue)、[商家接口](../backend/app/api/v1/merchant_routes.py)及[内部台](../backend/app/admin_console.py)对照本版样贴，补只读巡检 | 未实扫、失败、暂停、换版都不能批印。平台只能提示复核，厂家自行签发，运营不读私稿或买家原文<br>**[本地复验](../output/platform-lvs-20261228/acceptance.log)**　私稿禁验，未通过批印 409，退回、回环入口回执核对后 200。仅只读巡检，真机、实物与厂家签认待验 |
| V05 | 端到端 | V03、V04 | 验旧码、新款、专业服务、图片撤权、纯站内、多语言降级及第二家同名机型 | 企业、入口、媒体、语言、渠道和旧书签无串用。三端回退及错误恢复留证后交用户检查<br>**[本地复验](../output/platform-lvs-20261228/V.md)**　四类商品共用入口，台灯二次改款，买家和客服换版通过。真实商户待验 |

## S　第三批，首店维护与可信结果

| 编号 | 工作范围 | 前置 | 任务与落点 | 完成判据 |
| --- | --- | --- | --- | --- |
| S01 | 端到端 | V05 | [收件箱](../admin/src/components/guide/SourceInboxDrawer.vue)与[建档辅导](../admin/src/components/guide/ExtractionCoachDrawer.vue)复验 L07，追加长资料、暂停续跑、换机型与跨轮次冲突验证 | 一份原件可追溯，切机型不带旧候选。资料未读完明确提示，关闭模型仍能手工发布；真实模型验证单列<br>**[本地复验](../output/platform-lvs-20261228/coach-recheck.log)**　长文与续跑 4 项测试通过，浏览器 T8 切 L2 不串候选。未归属原件需主动选择。未验真实模型 |
| S02 | 服务 | V05 | 在 Q02 基础上补[结果登记和更正](../backend/app/api/merchant_routes.py)与[跨期统计](../backend/app/services/merchant_svc.py)。复核并发、七天窗口、核销期和结果期 | 确认仍退货后不算拦退，纠正结果不清空原核销。未获授权不改历史数据<br>**[本地复验](../output/platform-lvs-20261228/s02.log)**　9 项通过。核销与结果分期，更正保留成本和原核销，旧修订 409。真实经营数据未接入 |
| S03 | 界面 | S02 | [核销台](../admin/src/views/VoucherVerifyView.vue)与[经营看板](../admin/src/views/DashboardSavingsView.vue)接入结果确认、只读下钻、周报和导出 | 核销、寄出、成本、结果各有依据。看板、明细、周报、导出同口径，负数保留，未知不硬算<br>**[本地复验](../output/platform-lvs-20261228/confirm-final.log)**　负责人半屏实填凭据，负数入账与下钻通过，周报及 CSV 由接口回归验证。未真实发送 |
| S04 | 端到端 | S02 | [补件资格](../backend/app/services/claim_eligibility_svc.py)与[补件页](../frontend/src/views/PartsView.vue)核对无政策、已有申请、授权变化和误提交 | 无资格仅核实，不承诺免费。新申请复验资格、同意和权限，超时状态不明回原渠道核实，未解决去重前不提供自动重试<br>**[本地复验](../output/platform-lvs-20261228/acceptance.log)**　两条申请路径、同意、回执、响应丢失通过。接口另验同单去重与审图中撤权。未验证跨设备恢复 |
| S05 | 端到端 | S01、S03、S04 | 汇总 A01–A22、线上前置条件和[首店观察](customer-needs-pilot.md)，复演第二次改款 | 分开报告本地、外部环境、真机和真实商户证据。用户验收前不宣称上线或商业验证完成<br>**[本地复验](../output/platform-lvs-20261228/README.md)**　106 项后端与双端检查通过，二次改款复验，已列 A01–A22 证据和限制。待独立检查、现场与首店观察 |

## 本轮明确不做

1. 沿用两个 Vue 应用、一个 FastAPI 服务及 18 张业务表。设计稿中的角色切换仅用于演练，真实界面按身份和企业隔离。
2. 当前跟进、试点及运营留痕仅使用单机私有台账。分布式共享、平台完整工单审计、补件跨设备恢复与长期留存另做数据评审。不把聊天、跟进或试点记录塞进 T04、T05、配置或备注。
3. 不新增买家登录、ERP、派单、通用工作流或独立 AI 审批。暂不开展生产部署、真实数据迁移、外部付费调用和对外发布。

## 新窗口开工提示词

从最近一次本地联验接续。历史轮次保留原始证据和当时的验收范围。

```text
你是 D:\java_demo\akkk 一物一灵的全栈开发负责人。按 AGENTS.md 顺序读项目文档，再看本任务表、docs/commercial-readiness.md、docs/platform-operations.md 和 output/commercial-20261228/README.md。R01–R06 已做本地验收，先查现场与环境未验项。保留已有源码、合成验收和 G/Q/L/V/S 证据，先核对当前源码指纹。59、61–65 已实装，避免重复开发。按用户当前目标推进，修改后独立复验并更新日志。继续保持双端、共享任务组件、单一 FastAPI 和 18 表。仅使用合成资料，实际试走、授权与发布分开。未获明确授权不得启用正式发布协议、连接业务库、外调付费模型、上线、外发、提交或推送。真机、首店与现场验证按证据记录，不把实验回执计为现场通过。
```
