# 一物一灵｜平台 MVP 开发任务表

**最新开发入口**　[商家从资料发布新产品](prototypes/ling/index.html#start/900) ·　[四大指南与小灵](prototypes/ling/index.html) · [97 个场景与 168 张界面截图](prototypes/ling/README.md) · [L 批交付单](platform-ling-delivery.md)。首批 MVP 包含已放行的 Q 和开发中的 L。旧版 [Q7 对照稿](prototypes/q7/README.md) 仅用于复核 Q10。

2026-12-28 · 基线 `4d2d79e` · G01–G03 与 Q01–Q10 本地自测及五项复核修正完成，用户已放行至 L10。下列 output 下的自测记录与对照页保留在本机。

[首批验收与边界](../output/platform-q-20261228-0149/README.md) · [48 组同宽对照](../output/platform-q-20261228-0149/compare.html) · [92 项完整回归](../output/platform-q-20261228-0149/acceptance-suite.log)

**首批产品目标**　商家交已有资料，由小灵识别产品、整理结构、提出关键差异并生成可预览的整款初稿。商家只确认有影响的事实、试用并签发。买家首页以安装教程、使用教程、产品说明书和故障排查为四类主入口，按已核准和适用内容展示。每一类都可就地问小灵，客服按本次接待引用同一正式依据。Q7、L2、T8 是合成验收样例。

[开工检查、接口约定和验收用例](platform-first-delivery.md) · [交互修订](platform-interaction-revision.md) · [平台设计](platform-mvp-design.md) · [原始执行任务书](development-handoff-v1.md) · [最近工程进度](progress-log.md)

## 开工顺序

**Codex 全权负责本地开发**，由同一个主窗口完成需求核对、环境准备、前后端开发、联调、浏览器走查、修复、回归和交付。用户负责阶段检查和未授权事项的决定。无需用户在两个窗口之间拆任务或自己跑命令。

| 当前项 | 状态 | 接下来要做什么 |
| --- | --- | --- |
| 最新设计与离线原型 | 已整理 | [L 批交付单](platform-ling-delivery.md) 为新版范围，[Q 批交付单](platform-first-delivery.md) 保留原有契约与 C 用例 |
| G01–G03 | 本地复核完成 | [基线](../output/platform-q-20261228-0149/baseline.md)记录历史覆盖和未实测范围 |
| Q01–Q10 | 已放行 | [C01–C12](../output/platform-q-20261228-0149/README.md) 与 [界面对照](../output/platform-q-20261228-0149/compare.html) 可在本机复核 |
| L01–L10 | L01 已复核，L 批开发中 | 新版商家向导、买家指南与客服已形成阶段代码，仍需接通新版建稿、正式目录和服务端试走。L10 尚未联合验收 |
| V01–V05、S01–S05 | 排队 | L10 检查后按原顺序接续。原有 E0–E7 门禁继续有效 |

## 交付纪律

- 前置栏使用任务编号，工作范围列说明本卡主要改动区域，全部由 Codex 负责。沿用已实现能力，先复现，再决定修改或补证据。只读复核和无冲突的测试准备可并行。同一文件、同一测试库不要由多个窗口并发写入。
- 每完成一张，在对应行追加状态、证据目录、实测结果和遗留项。每轮实测后更新 [progress-log.md](progress-log.md)，变更架构或阶段时同步 [AGENTS.md](../AGENTS.md)。交付时明确区分自测、独立复验、真机和商业验证。
- 先跑通一条真实链路再扩展。G03 后按依赖安装、复验失败数和业务改动评估剩余工作量。下列分批只安排本轮增量，不重新定义 E 阶段。

## L　首批 MVP 核心交付 · 四大指南与小灵

**Q10 已放行，L 批正在本地开发。** 保留 G、Q 的已有成果与 C01–C12 回归。L10 交用户检查后再进入 V。L 是产品交付任务编号，不新增 E 阶段、业务表或外部授权。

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
| L10　首批联合验收 | L01–L09 | 跑完整后端回归、双端类型检查和构建，隔离浏览器走商家 → 买家 → 客服 → 商家 → 复问。跨三个品类复核共用路径，证明增录普通产品无需修改核心逻辑 | C01–C12、D01–D24 分项留证，附 6 种宽度截图、偏差及未测项。交用户检查后再接 V |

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
| V01 | 服务 | L10 检查 | 扩展[正式状态](../backend/app/services/official_state_svc.py)、[发布服务](../backend/app/services/release_svc.py)的当前在用影响分析、精确撤下与恢复核对 | 同一入口换版只读有效修订，撤回新图不污染旧款。恢复不夹带未选私稿，不复活旧许可 |
| V02 | 界面 | L10 检查 | 复核 L03–L06 并补齐跨版本的观察、纠错、已试失败、可编辑摘要、断网、换版和续看状态 | 放大、返回、改款和切任务只保留有关事实。明确失败不再循环，误选可纠正，断网不能跳步或假记账 |
| V03 | 端到端 | V01、V02 | [H5 分流](../backend/app/api/h5_routes.py)和[前端请求](../frontend/src/utils/api.ts)复验 L05–L06，对换版、多入口、不同语言和离线恢复补齐覆盖 | 「还亮」「没查过」「查过仍亮」分别处理。高危与普通词同时出现时停止。旧链接、刷新、退回均不能绕开服务端限制，无模型仍可用 |
| V04 | 端到端 | V01 | [贴纸部署](../admin/src/views/StickerAndBackupView.vue)、[商家接口](../backend/app/api/v1/merchant_routes.py)及[内部台](../backend/app/admin_console.py)对照本版样贴，补只读巡检 | 未实扫、失败、暂停、换版都不能批印。平台只能提示复核，厂家自行签发，运营不读私稿或买家原文 |
| V05 | 端到端 | V03、V04 | 验旧码、新款、专业服务、图片撤权、纯站内、多语言降级及第二家同名机型 | 企业、入口、媒体、语言、渠道和旧书签无串用。三端回退及错误恢复留证后交用户检查 |

## S　第三批，首店维护与可信结果

| 编号 | 工作范围 | 前置 | 任务与落点 | 完成判据 |
| --- | --- | --- | --- | --- |
| S01 | 端到端 | V05 | [收件箱](../admin/src/components/guide/SourceInboxDrawer.vue)与[建档辅导](../admin/src/components/guide/ExtractionCoachDrawer.vue)复验 L07，追加长资料、暂停续跑、换机型与跨轮次冲突验证 | 一份原件可追溯，切机型不带旧候选。资料未读完明确提示，关闭模型仍能手工发布；真实模型验证单列 |
| S02 | 服务 | V05 | 在 Q02 基础上补[结果登记和更正](../backend/app/api/merchant_routes.py)与[跨期统计](../backend/app/services/merchant_svc.py)。复核并发、七天窗口、核销期和结果期 | 确认仍退货后不算拦退，纠正结果不清空原核销。未获授权不改历史数据 |
| S03 | 界面 | S02 | [核销台](../admin/src/views/VoucherVerifyView.vue)与[经营看板](../admin/src/views/DashboardSavingsView.vue)接入结果确认、只读下钻、周报和导出 | 核销、寄出、成本、结果各有依据。看板、明细、周报、导出同口径，负数保留，未知不硬算 |
| S04 | 端到端 | S02 | [补件资格](../backend/app/services/claim_eligibility_svc.py)与[补件页](../frontend/src/views/PartsView.vue)核对无政策、已有申请、授权变化和误提交 | 无资格仅核实，不承诺免费。新申请复验资格、同意和权限，超时状态不明回原渠道核实，未解决去重前不提供自动重试 |
| S05 | 端到端 | S01、S03、S04 | 汇总 A01–A22、线上前置条件和[首店观察](customer-needs-pilot.md)，复演第二次改款 | 分开报告本地、外部环境、真机和真实商户证据。用户验收前不宣称上线或商业验证完成 |

## 本轮明确不做

1. 沿用两个 Vue 应用、一个 FastAPI 服务及 18 张业务表。设计稿中的角色切换仅用于演练，真实界面按身份和企业隔离。
2. 跨设备待跟进、平台工单审计、补件恢复凭据与完整更正轨迹另做数据评审。先用原渠道和受控人工台账，不把聊天、跟进或试点记录塞进 T04、T05、配置或备注。
3. 不新增买家登录、ERP、派单、通用工作流或独立 AI 审批。暂不开展生产部署、真实数据迁移、外部付费调用和对外发布。

## 新窗口开工提示词

仅在用户检查 Q10 并同意开始本轮开发后使用。

```text
你是 D:\java_demo\akkk 一物一灵的全栈开发负责人。按 AGENTS.md 顺序读项目文档，再看 docs/platform-development-queue.md、docs/platform-ling-delivery.md、docs/prototypes/ling/README.md 和 output/platform-q-20261228-0149/README.md。先核实本轮授权和现场进度，保留工作区全部既有改动和 G/Q 证据。按队列从 L01 或第一张未完成的 L 卡接续，完成到 L10，暂不进入 V/S。
直接用浏览器打开 docs/prototypes/ling/index.html，按索引走查四大指南、任务内问小灵、商家建稿与核准、客服接手。同宽还原新版 UI，累计回归 Q 的能力。旧版 docs/prototypes/q7 只用作 Q 基线。不得把模拟规则、角色切换、样例产品、回执或原型发布状态写进业务。
先实现从资料到首发的最短路径。不要把 145 字段铺成表单。L07a–c 必须走真实收件、结构化提取、证据核对和逐项决定。L02–L06 让四类任务可独立使用并就地问小灵。正式试用与签发、客服回读共用同一范围。沿用 Vue 双端、共享组件、FastAPI 和 18 表。产品差异来自原件、适用条件和可选模块，禁止按样例型号、品类或关键词写死业务答案。
独立完成实现、联调、故障修复、复测和留档。跑完整回归、双端检查与构建以及 C01–C12、D01–D24，附同宽截图、证据目录和偏差说明。严格区分规则、模拟、实装、真实模型与真机结果。同步任务表及进度日志。不得调用外部付费 AI、使用真实客户数据、上线、外发、提交或推送。L10 交用户检查。
```
