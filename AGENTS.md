# AGENTS.md · AKKK / 一物一灵项目 AI 协作与开发门禁（V1.0 授权实施版）

任何 AI / 协作者接手本仓库 `D:\akkk`，必须首先按顺序阅读：

1. [docs/development-plan-v5.2.md](docs/development-plan-v5.2.md) —— V5.2 历史总纲与商业/施工背景参考。
2. [docs/engineering-spec-v5.2.md](docs/engineering-spec-v5.2.md) —— V5.2 历史工程规范参考（部分条目已由 V1.0 覆盖）。
3. [docs/development-handoff-v1.md](docs/development-handoff-v1.md) —— **V1.0 开发执行任务书（E0–E7 实施顺序与每轮验收门禁）**。
4. [docs/product-blueprint-v1.md](docs/product-blueprint-v1.md) —— **V1.0 业务设计与项目框架（最终产品与业务架构依据）**。
5. 涉及数据、发布、界面、AI 与首店假设时，按 [docs/README.md](docs/README.md) 索引续读对应 v04–v09 专项文档。

---

## 一、项目最高定位与工程底线（V1.0 裁决，永久锁定）

### 1. 最高定位（官方产品使用知识底座）
- **核心定位**：一物一灵是实体产品在 AI 和机器人时代的 **「官方使用知识底座」**——核心资产是厂家持续维护、经过核准、具有明确适用范围、能够指导实际操作的标准产品知识。
- **当前 MVP 双端体验**：消费者扫码或经允许的客服入口直达，无需思考如何提问即可选择需求、按清晰步骤操作并核对结果，失败时顺畅交给客服；商家直接上传已有资料，由 AI 辅导完成建档、整理、差异确认、编辑、试用与发布。
- **145 字段纪律**：`F001–F145` 是底层数据标准字典，严禁直接铺成 145 个商家表单。

### 2. 项目权重与仓库隔离约束
- **2 人极简团队，第一权重全集中**：当前全部研发精力聚焦第一权重 **AKKK / 一物一灵**；第二权重“召唤机甲”处于冻结期。
- **独立仓库隔离**：本仓库 `D:\akkk` 与 `d:\main`（召唤机甲）完全独立，严禁混入任何无关模块或业务。

### 3. UI 与工程底线
- **极简工业风不可动摇**：保持 `#F5F6F8` 底色、`#FFFFFF` + `1px solid #EAECF0` 卡片、`#111827` 主黑按钮、`#2563EB` 单一点缀蓝；严禁退回花哨封面或堆砌大段宣传文案。
- **多端首屏与半屏约束**：PC 商家工作台兼容 `600px–900px` 半屏无横向溢出，保留产品指南首页与四栏（产品说明书 / 安装指南 / 日常操作与保养 / 故障排查），二级先呈现买家成品，三级一次只编辑一个明确对象；H5 端保持 4-Tab（`指南` / `AI助手` / `补件` / `服务`）首屏清爽。
- **安全、隔离与黑名单红线**：严禁添加买家短信/微信登录、ERP 对接、外包师傅拍照结工钱/派单抽佣（Project B / `cn_technician` / `TECH_SETTLEMENT`）等重型功能；严禁录入锂电池拆解/强电维修步骤；严守 `AMAZON_PURE_SUPPORT` 亚马逊全入口零外链隔离；严禁引入微服务、重型队列、向量库、通用流程画布或多 Agent 自主审批。
- **权限与真实性红线**：原件、AI 候选、工作草稿、厂家核准、正式发布版本严格隔离；AI 无权自行核准、发布、承诺免费或编造产品事实；无有效政策不承诺免费补件；禁止虚构产品数据填充真实商家页面。

### 4. V1.0 正式授权边界（2026-12-23 用户明确授权）
- **本地开发分阶段演进授权**：允许按 [docs/product-data-architecture-v04.md](docs/product-data-architecture-v04.md) 将原有 5 表限制分阶段演进至 18 张业务表，严格遵循 **`5 → 8 → 13 → 17 → 18`** 顺序（E0 保持 5 表，E1 增至 8 表，E2 增至 13 表，E3 增至 17 表，E5 增至 18 表）。
- **取消旧商业前置条件**：“先收款再开发”的 V5.2 商业里程碑不再作为本次本地开发的前置条件。
- **未授权动作**：本次授权**不包含**生产环境上线、真实客户数据迁移、外部付费 AI 调用及对外发布。
- **阶段闸门**：严格按 E0 → E7 执行，每个阶段完成后完成验收并留档，经用户检查后再进入下一阶段。

---

## 二、当前开发状态与最高纪律

- **2026-12-29 · 商家从零建档到发布 G1–G7 已在本地合成环境实施和复核，待用户检查。** 18 表。按件收件、选款补证、换图换依据、正式内容与服务信息、试走接续、同码换版、合并适配、贴纸与离线、旧模板核准、工单实拍权限和附加客服入口均已复核。主码与历史别名由系统维护，附加渠道登记不能覆盖主码。工作台按机型聚合扫码并分批核对正式状态，合成 20 款十万扫码从 63 次查询降至 4 次。双端类型与构建通过，后端两轮各 155 项，119 条业务路由均有成功响应，115 条具备浏览器记录。空库 8 店 10 款、9 次签发、2 次暂停、77 项关联试走。PG 本地合成库双进程恢复 18 表与 71 个文件，新增客服入口与原码同版。新版指南签发仍限回环 SQLite 本地演练，默认与 PG 均禁写。未接客户库、未调用付费模型、未真实外发或上线。真机样贴、厂家本人核准和独立盲测待现场签收。[方案](docs/merchant-zero-to-release-plan-20261229.md) · [实测](output/merchant-closure-20261229/README.md) · [功能矩阵](output/merchant-closure-20261229/functional-matrix.md)

- **2026-12-28 · R03–R04 单机 Docker 环境已验证**。PostgreSQL 16.16、Nginx 1.30.6、本地自签 TLS 和双进程。合成库 18 表及 72 个文件异库异卷恢复，旧凭据和已撤权内容拒绝，修复分域预览和并发扫码回执。运行镜像采用本机专用媒体构建，原 Dockerfile 受 Debian 502 阻断。新版指南在 PostgreSQL 仍禁写签发。未接真实业务库，未上线。[实测证据](output/environment-20261228/README.md) · [复验方法](deploy/acceptance/README.md)。

- **2026-12-28 · R01–R06 已完成本地开发和验收**。18 表。新版试走与签发使用显式服务配置 `GUIDE_RELEASE_MODE=local`，只在回环配置与 SQLite 的本机演练环境验证，默认禁写。严禁在生产冒用本机模式。运营会话改为同一主机私有卷共享，备份排除 runtime。独立测试 120 项、双端类型和构建、浏览器 31 条、四款抽查 43 项、本地多进程与恢复通过。现场和生产环境仍未验。[商用前交接与配合事项](docs/commercial-readiness.md) · [队列](docs/platform-development-queue.md) · [本地验收](output/commercial-20261228/README.md)。以下为历史批次。

- **2026-12-28 · 59、61–65 六页已实装并完成本地联验**。客服多会话跟进与运营交付队列、答复抽查、企业开通、样贴退回复核、试点复核均有独立页面。后端 115 项、双端类型与构建、三角色联调和四品类 43 项抽查通过。维持 18 表。运营台默认关闭，单机私有目录 `backend/data/private-ops/` 禁止静态映射。新版指南发布门禁默认关闭，仅隔离合成进程演练。真机、厂家现场签认、独立盲测、真实模型、实际首店、跨机与生产验证未完成。[使用与边界](docs/platform-operations.md) · [验收报告](output/platform-six-20261228/README.md) · [截图](output/platform-six-20261228/gallery.html) · [任务表](docs/platform-development-queue.md)。

- **2026-12-28 · L10 五项与 V01–V05、S01–S05 已完成本地开发与复验，待检查**。保持 18 张业务表。新增按机型隔离的资料整理、结果凭据与跨期下钻、补件同意和资格复查及去重。106 项后端、双端类型和构建、15 组隔离 Chrome 联验及半屏确认操作通过。[本地交付与未验范围](output/platform-lvs-20261228/README.md) · [最新队列](docs/platform-development-queue.md)。新版指南签发仅在隔离试验进程验证，默认门禁仍关闭。真机实扫、厂家实际签认、独立盲测、真实模型、首店与生产环境未验。以下保留历次阶段记录。

- **2026-12-28 · L10 五项本地复核，用户指示接续 V → S**。[五项证据](output/platform-lvs-20261228/L10.md)与[当前开发表](docs/platform-development-queue.md)。保持 18 表，实扫、厂家实际签字和生产验证未做。新协议仍仅限隔离试验。
- **历史阶段（2026-12-28 · Q10 已放行，L 批本地开发中，保持 18 张业务表）**
  - **L10 第三轮复核，暂未放行**。商家按完整通用范围核对线上修订，来源明确时区分不适用与待补资料，私稿标注不进入正式目录。补测 65 个原型，其中 54 项本地断言通过、5 项部分符合、6 项没有独立业务页。新增 90 组同尺寸对照，后端 101/101、双端类型和构建通过。候选试走只在合成库验证，默认拒绝。见[分项报告与未测范围](output/platform-l3-20261228/README.md)。
  - **L10 本地补测，待独立复核**。交付和使用任务按精确修订关联，换图清空热点并重新核准。切店、取消、客服乱序、未认款及暂停后选中旧回复已走真实本地接口。后端 100/100，双端类型及构建通过。默认新版协议仍关闭。见[本轮分项证据](output/platform-l2-20261228/README.md)和[原型覆盖明细](output/platform-l2-20261228/coverage.md)。未签收 L10，V/S 未启动。
  - **L 批本地联调**。已接通商家建档五个接口、四栏目录、逐目标证据与试走、受控图片、按原入口及版本核实的客服接待。默认新版协议关闭，合成验收进程内单独联调。后端 98 项、双端类型与构建通过。见[分项记录及未测范围](output/platform-l-20261228/README.md)和[同宽对照](output/platform-l-20261228/compare-3f7fa25f24.html)。L10 尚未放行，保留独立复核与专业交付串接等待验项。
  - **正式查询与三端协同**。复用知识对象、核准、快照、试走会话和发布事件。负责人按原件行分别核对适配与售后，私有试走后签发。买家从原码选择来意及款式，客服按本店、渠道和版本读取同一正式结果。工单核销先记结果待核，经营报表与导出仅负责人可查。匿名四位码只回进度，本单详情需原申请回执。
  - [任务表](docs/platform-development-queue.md) · [首批自测与五项修正](output/platform-q-20261228-0149/README.md) · [同宽截图](output/platform-q-20261228-0149/compare.html)。后端 92/92、双端类型和构建、Chrome C01–C12 通过。未做第三方独立复验、真机实扫、真实客户及生产环境验证。停在 Q10，用户检查前不进入 V01。
- **历史阶段（2026-12-24 · 第三轮验收问题已整改并完成隔离自测，18 张业务表）**
  - **第三轮独立验收问题整改**。按发布范围和精确修订分别核对成员、媒体、依赖及授权历史。补齐共同任务完整性、无效范围修正、多级私有试走、试走撤权阻断、商家任务按范围归属、前台回退换版和结果登记。保留沿用旧版与独立发布，新增对依赖继续展开的验证。后端 74/74，双端类型检查及构建通过，Chrome 双端操作和数据库核验通过。证据见[第三轮整改自测](output/p0-remediation-r3-20261224/README.md)。待独立复验，以及 PostgreSQL、Nginx、真机实扫。
  - **V1.0 第二轮 P0 框架性整改（P0-R1 ~ P0-R7，已完成，保持 18 表）**：针对第二轮独立验收报告（`output/audit-p0-1798036465663/README.md`）的 7 个遗留 P0 缺陷，新增 `POST /api/h5/models/{id}/verify-action` 前台操作前重验与断网拦截（`P0-R1`）；受控媒体复用完整渠道+5D 范围流水线并封堵 `scope_matched=false` 单切片回落（`P0-R2`）；落地 T14（含 `carried_from_id`）/T08（含真实到期断档与累计收窄）/T07 持久化单调失效历史防未经发布自动恢复（`P0-R3`）；5D 范围对比无猜测辨识与后台最小多范围芯片编辑（`P0-R4`）；抽取双端共享 `shared/task-runner/SharedTaskExperience.vue` 并以 T17 `executor_kind="trial_session"` 落地服务端试走会话状态机（`P0-R5`）；全链路透传 `entry_code`/`lang`/`variant`/`pack`/`spec` 并消除静默吞错（`P0-R6`）；发布依赖 BFS 保留根来源语义以防沿用旧版误阻独立新任务（`P0-R7`）。后端全量 **`72/72`** 通过，双端 `vue-tsc` + `npm run build` 退出码 `0`，双浏览器上下文 Playwright（`320/390/430/600/900px`）8/8 通过且零溢出；完整证据见 [output/p0-remediation-r2-20261224/README.md](output/p0-remediation-r2-20261224/README.md)。未触碰 P1 与两轮原独立验收证据；**未验证项**：运行中 PostgreSQL 16/Docker、真机实扫、真实 Nginx 代理、多 worker 共享限流与外部付费大模型。
  - **V1.0 第一轮 P0 框架性整改（P0-01 ~ P0-04，已完成，保持 18 表）**：针对独立验收报告 4 个 P0 缺陷，新增唯一权威核心 `backend/app/services/official_state_svc.py` 并在 T03 `product_models` 增加 `read_mode` 列（同步 `db_models.py`/`database.py`/`deploy/postgres_schema.sql`），全面统一 `/g/{code}`、`/api/h5/*`、受控媒体 `/media/{item_id}`、事件校验（`state_event_id` + 真实 `task.scene`）、补件资格、离线备份导出、工作台状态与旧版写接口锁；落地服务端渠道锁定、按 `item_kind` 递归公开字段白名单与 `Cache-Control: no-store`；落地必测试走清单、`selected_dep_heads` 漂移阻断、真实交互式私有试走器 `CandidateTrialRunner.vue` 与并发 CAS；落地读取时实时 T14（含 `carried_from_id` 递归链）/T08（含有效期与用途区分）/T07 校验与细粒度隔离。后端全量 **`64/64`** 通过（原 53 + 新增 R01–R12 11 项），双端 `vue-tsc` + `npm run build` 退出码 `0`，隔离 Playwright（`600px`/`900px`/`390px`）13/13 通过；完整证据见 [output/p0-remediation-20261223/README.md](output/p0-remediation-20261223/README.md)。未触碰 P1（05–11）与原独立验收证据；**未验证项**：运行中 PostgreSQL 16/Docker、真机实扫、真实 Nginx 代理、多 worker 共享限流与外部付费大模型。
  - **V1.0 E7 迁移、恢复、双库 DDL 对齐与本地 A01–A22 验收（已完成，保持 18 表）**：加固 `maintenance_svc.purge_expired_unbound_merchant_media` 覆盖 T11 `ItemRevision.payload` 与 T15 `ReleaseSnapshot.public_bundle`/`media_manifest` 引用；加固 `backup_svc.build_offline_backup_zip` 仅在正式 `publish` 时包含 `published_v1` 并严禁泄露 `private-sources` 与未发布候选。新增 `test_e7_acceptance_matrix.py` 验证 [postgres_schema.sql](deploy/postgres_schema.sql) 与 18 张 SQLAlchemy 模型零表/列漂移、旧 5 表 SQLite 双次幂等升级并保留旧行/T06 幂等、SQLite 快照备份恢复、T17 样贴检查（A20）、停用账号 `401` 与请求键冲突 `409`（A21）及单进程 20/h 软限流。**未执行项**：本地无运行中 PostgreSQL/Docker、未测多 worker 共享限流、未调用外部付费真实大模型、未做真机实扫与生产上线。后端全量 **53/53** 通过。
  - **V1.0 E6 人工交接、合资格补件与统一诚实账本（已完成，保持 18 表）**：扩展 T04（`publication_id`/`audience_key`/`task_ref`/`result_basis`/`client_event_id` 联合唯一防重）与 T05（`outcome_at`/`publication_id`/`part_ref`/`bundle_ref`/`policy_ref`/`handoff_summary`/`consent_at`/`financial_basis`）；新增 `claim_eligibility_svc.py` 与只读 `GET /api/h5/models/{id}/claim-eligibility`，严格守住 A08（同码异物 `409`）、A10（未知 SKU `400`、亚马逊零外链、无政策不默认免费）、A15（F057 `warehouse` + `after_sales` 双职责核准及撤回即时阻断新申领但保留旧工单查阅）；新增 `compute_honest_period_metrics` 统一看板、周报与 CSV 导出（按 `verified_at`/`outcome_at` 归期、保留负值不截零、中性回复话术）。`PublishedTaskView` 仅在显式确认完成时上报防重事件；后端 **49/49** 通过，双端构建与类型检查通过。
  - **V1.0 E5 AI 资料提取、覆盖追踪与建档辅导（已完成，`17 → 18` 表）**：新增 T09 `extraction_chunks`（达成全部 18 张业务表），提供 `extraction_svc.py`、`/api/v1/merchant/extractions` 及子路径（建轮次/查详情/续跑/安全采用）与 `ExtractionCoachDrawer.vue`（`AI 建档辅导`）。支持 20,000 字重叠分段与真并集覆盖、撤权即时受限与 `already_sent_ranges` 披露、预算上限暂停与续跑、过期租约与晚到 `attempt` 丢弃、提示注入拦截、`pack_qty`/`step_usage`/`length` 区分、型号后缀保留、保修免费闸门、`cs_note` 仅产 `F095` 别名、单题辅导卡与经由 `knowledge_studio_svc.apply_product_changes` 的零自动核准采用。未调用外部付费真实模型；后端 **45/45** 通过，`admin` 构建通过，隔离 Playwright `600/900/1440px` 零溢出通过。
  - **V1.0 E4 消费者任务体验与失败交接（已完成，保持 17 表）**：新增独立移动端 `/s/:shortCode/tasks`（`frontend/src/views/PublishedTaskView.vue`），直连 `GET /api/h5/models/{model_id}/published`；`GET /api/h5/models/{model_id}` 补充 `has_published_snapshot` 标记避免旧款首页产生多余 `404`。支持多切片认款与「不确定」回退、安全提示置前、随箱清单、单步 `56px` 大底栏、四选一显式结果核对、防循环可编辑/复制人工交接摘要（无强制照片或单号，`AMAZON_PURE_SUPPORT` 纯支持零外链）、7 天轻量续看书签与换版提醒、暂停 `423` / 撤权 `409` 即时阻断。`frontend` 构建与类型检查通过，隔离 Playwright `320/390/430px` 零溢出通过。
  - **V1.0 E3 冻结候选、试用、原子发布与暂停（已完成，`13 → 17` 表）**：新增 T15 `release_snapshots`、T16 `release_members`、T17 `release_checks`、T18 `publications`（T01 增加 `policy_epoch`）；提供 `/api/v1/merchant/products/{product_id}/{candidates,publications,suspensions,restorations}`、`GET /api/h5/models/{model_id}/published` 与「发布中心」抽屉（`ReleaseCenterDrawer.vue`）。后端 **`41/41`** 测试通过（详见 [progress-log.md](docs/progress-log.md)）。
  - **V1.0 E2 产品知识档案、私有工作稿与厂家核准（已完成，`8 → 13` 表）**：新增 T10–T14；单事务原子保存、零触碰线上 `config_json`、`request_key` 幂等与 `expected_rev` 乐观并发、强依赖固定版本与无环校验、证据位置校验与来源角色闸门、`withdraw` 不复活旧决定、影响反查及 `KnowledgeArchiveDrawer.vue`。
  - **V1.0 E1 永久入口与标准私有收件箱（已完成，`5 → 8` 表）**：新增 T06 `product_entries`、T07 `source_versions`、T08 `source_bindings`；启动幂等注册历史入口，新机型预留 `reserved` 并在 `authorize_guide` 激活为 `active`，停用入口返 `410`；私有目录 `backend/data/private-sources/`（已忽略，禁静态映射）；文档上限 `30 MiB`（图片 `10 MiB` / 视频 `15 MiB`），`deploy/nginx.conf` 仅在 `admin.example.com` 放宽至 `35M`；支持混传/粘贴、回执幂等、版本乐观并发、脱敏 `pending` 拦截 `422`、撤销授权递增 `access_epoch`、下载损坏自动隔离（A18）及 `SourceBinding` 删机型 `409` 保护。
  - **V1.0 E0 安全与真实性保护（已完成）**：已封禁匿名 `?preview=1` 并新增负责人鉴权预览；移除产品级 `content_confirmed_at` 回退；已发布机型草稿隔离至 `draft_meta`/`draft_content`/`draft_commercials`；新建机型空白初始化且跨企业同名冲突不枚举；H5 AI 问答与拍照核验严格限定单批次且 0ms 高危熔断优先；`parse_manual` 披露 20,000 字截断与 `warnings`；补件强校验 `allow_free_claim === true`；看板/周报拆分统计且不逐单截零；`StepPlayerView` 末步需显式确认才上报 `INSTALL_DONE`/`FAULT_SOLVED`。
  - **产品指南原件**（`admin/src/components/guide/GuideMaterials.vue`、`backend/app/services/guide_materials.py`）按产品说明书、安装指南、日常操作与保养、故障排查四类收集。商家负责人通过 `/api/v1/merchant/products/{product_id}/guides/{guide_id}/materials` 及子路径列出、上传、下载和删除原件（文档上限已同步升至 30 MB）。目录 `backend/data/guide-materials/` 按商家、机型、批次隔离，须用持久化存储，禁止静态对外映射。原件不写入 H5 配置，选用的媒体生成指南副本，内容发布仍须厂家授权。
  - **后端统一商业底座（`D:\akkk\backend\`）**：FastAPI + SQLAlchemy 2.0 Async（本地 SQLite `aiosqlite`，可凭 `DATABASE_URL` 切 PostgreSQL）。当前共 **18 张核心业务表**（T01–T18 全部到位），支持 SQLite/PG 幂等补列，内部运维台 SQLAdmin 挂载于 `/sys-admin`（商家前端不暴露入口）；已完成安全与财务审计加固，全量后端自动化测试 **`53/53` 通过**（`tests/test_merchant_ai_studio.py` + `tests/test_v1_closed_loop.py` + `tests/test_e1_source_inbox_and_entries.py` + `tests/test_e2_knowledge_studio.py` + `tests/test_e3_release_and_publish.py` + `tests/test_e5_extraction_and_coach.py` + `tests/test_e6_service_claims_and_accounting.py` + `tests/test_e7_acceptance_matrix.py`）。
  - **轻量运维脚本与上云基建（`D:\akkk\scripts\`、`D:\akkk\backend\tools\`、`D:\akkk\deploy\`、`D:\akkk\backend\app\core\bootstrap.py`）**：`scripts/seed-merchant.py`（净泉 RO-600G 与北境柴暖 H1-5KW 初始化）、`scripts/gen-qr.ts`（批量印刷级 SVG）、`backend/tools/build_boss_demo.py`（接入引擎 1 一键生成专属老板敲门样板）；`Dockerfile` 集成 `ffmpeg` 与 `python -m app.core.bootstrap` 多 Worker 建库/种子 advisory 锁、`deploy/postgres_schema.sql` 对齐真实 5 表 DDL、`deploy/nginx.conf` 去重 CORS 头并对 `/healthz` 探活与 `/cdn/`、`/uploads/` 反代对齐。
  - **C 端实机界面（`D:\akkk\frontend\`，port `5173`）**：Vue 3 + Vite + Vant 4 + Tailwind CSS + Lucide，保持 4-Tab（`指南` / `AI助手` / `补件` / `服务`）极简工业风，全量对接 `/api/h5/*`（含开箱进度与看大图、手势双指捏合结构图、语音带读与微视频、目录跳步与跨规格防越界、拍照质检与 10 秒防漏倒计时、闪灯快筛排障、Canvas 长图存证弹层与 `AMAZON_PURE_SUPPORT` 严格零外链隔离、DemoHub 产品级展示页）。
  - **B 端商家工作台（`D:\akkk\admin\`，port `5174`）**：极简工业风，半屏适配（`600px–1280px` 零溢出）并融合「客服核销台（键盘流 + 模态优先防抢焦点灯箱 + `dup_claim_count` 防刷预警 + 7 天纠错）」「省钱看板（诚实净省公式 + 试跑里程碑 + 周报一键推群 + 功臣榜下钻）」「产品指南（四类资料上传、原件管理、指南编辑、未保存防丢含独立 `editableBatchMeta`、空数值归一化、`isDirty` 发布前自动存稿、多热点点选防重、微视频扩展名校验、AI 选择性覆盖与冲突 ID 重映射 + 同源多语/跨境预览）」「贴纸部署（302 短链 + 批量 SVG + 亚马逊合规全量扫描）」，侧栏底部账号区内置 `TeamSettingsModal`（`owner` 团队增改停用 + 改密同步更新 `access_token`，`cs` 仅改密，不膨胀主导航）；历史空白占位 `D:\akkk\akkk\` 原样保留。
- **进度留档铁律（每次任务必执行）**：任何 AI / 协作者每次完成开发、配置或修复任务并实测通过后，**必须在结束前同步更新 [docs/progress-log.md](docs/progress-log.md)**（记录日期、完成内容、涉及文件、实测命令与结果、下一步待办），并在架构或阶段变化时同步更新本文件「当前开发状态」。严禁只改代码不留进度记录。

---

## 三、不可动摇的产品主线与全环境优解铁律（Project A）

- **唯一主线（80% 全周期交互式安装/操作/排障本体 + 20% 省钱与耗材复购收口）**：
  - **产品本体（80%）**：贴在实体商品上的 **「AI 交互式产品安装、操作保养与排障教程系统」**（开箱配件点检 → 极简分步安装与关键节点正误对照 → `≥56px` 湿手大底栏 → 半年后换芯复位/除垢保养 → 结构图热点双指缩放 → AI 语义分诊直达确定性引导卡 → 闪灯视觉排障 → 拍照核验）；
  - **商业收口（20%）**：① 缺件/小件损坏**零必填单号**秒出 4 位短口令（如 `A309`），AI 视觉预审拦废图并写初审结论，智能引导回**原下单 App 订单聊天窗**；② **一线电商客服在电脑浏览器固定标签页 / 企微 PC 侧边栏输 4 位码 1 秒核销（自动生成安抚回复话术 `Ctrl+V` 回千牛 + 计入周报功臣榜）**；③ 保养页顺滑引流原厂耗材复购（`REORDER_CLICK`），形成“硬省退货 + 省人工 + 耗材增收”三合一老板账单。
- **全环境无摩擦与安全边界**：
  - **顺应车间与交付现实**：死守 **“1 台机器只贴 1 张、只贴永久平面”**，**续费触发严守在《省钱账单》真实跑出第 5–10 单有效拦截后送 3,000 张接大货**；缺对比图走《15 分钟微信视频云取景 SOP》；正式上线前强制商家点击 `content_confirmed_at` 官方内容准确免责授权锁；
  - **选客四准与敲门节奏**：只打**自有电商旗舰店（避开纯 OEM 代工厂）**、售价 ¥500–¥5,000（$100–$800）、**月出货 ≥ 500 台且爆款 ≤ 5 款、无自研 App**、14 天内可见数据的直发/海外仓品牌；
  - **零误杀防刷与保命架构**：印刷入口短链域（纯 `302`）与业务渲染域物理分离；付费 AI 接口 `20 次/小时/IP` 预算锁，超限一律 `HTTP 200` 静默切本地结构化逻辑（全链路 0 验证码、0 报错页）；
  - ❌ 严禁在 Stage 0–1 引入 `pgvector`、`Taskiq/Celery`、`PySceneDetect` 重型自动切视频队列、网页 `MediaRecorder` 录音及 `vite-plugin-pwa` Service Worker。

---

## 四、唯一标准枚举与防幻觉规则

- `LangCode` = `"zh" | "en" | "de"`（`global` 通道未匹配语种强制回退 `"en"`）
- `SceneMode` = `"unboxing_install" | "daily_operation" | "fault_diagnosis"`
- `ResolveMode` = `"FULL_AI" | "LITE_VIDEO_STATIC" | "EXPIRED_BASIC_TEXT"`
- `InspectVerdict` = `"PASS" | "FAIL_RETRY" | "PART_DEFECT" | "UNCERTAIN" | "MANUAL_EVIDENCE"`
- `VoucherType` = `"SPARE_DISPATCH" | "DIAGNOSTIC_REPORT"`
- `StickerMountType` = `"SINGLE_FLAT_LABEL"`
- `TemplateType` = `"mech_v1" | "water_v1"`
- `ChannelComplianceProfile` = `"AMAZON_PURE_SUPPORT" | "STANDARD_DIRECT"`
- `VoucherOutcome` = `"UNVERIFIED" | "INTERCEPTED_RETURN" | "SELF_FIXED_NO_PART" | "STILL_RETURNED"`
- **5 表极简闭环实时枚举（`backend/app/schemas/api_schemas.py`）**：
  - `EventType` = `"SCAN" | "INSTALL_DONE" | "FAULT_SOLVED" | "REORDER_CLICK"`
  - `ClaimStatus` = `"PENDING" | "VERIFIED"`
  - `UserRole` = `"owner" | "cs"`
  - `MatchedCardType` = `"install_step" | "daily_operation" | "fault_card" | "spare_claim"`
- **防幻觉纪律**：严格区分“规划设计”与“已运行代码”；在正式启动编码并实测通过前，严禁声称任何接口、表结构或前端页面已实现。
