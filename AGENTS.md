# AGENTS.md · AKKK 项目 AI 协作与开发门禁（V5.2 永久记忆）

任何 AI / 协作者接手本仓库 `D:\akkk`，必须首先按顺序阅读：

1. [docs/development-plan-v5.2.md](docs/development-plan-v5.2.md) —— **V5.2 创业实战总纲与开发计划（全环境变量终审 · 商业/人性/施工场景全闭环版）**。
2. [docs/engineering-spec-v5.2.md](docs/engineering-spec-v5.2.md) —— **V5.2 工程落地规范（L1–L3 全量子级代码 / 7表2视图 DDL / JSONB v1.2 / 8大周围设施）**。

---

## 一、项目最高定位与工程底线（永久锁定，严禁跑偏）

### 1. 双重定位（功能载体 vs 商业定位）
- **功能载体**：面向中小机电、水饮、家电制造厂的 **「AI 交互式安装、操作与排障助手」** ——通过极简分步安装向导、关键节点正误对照、日常操作/换芯复位指引及 AI 语义分诊，解决买家“不会装、不会用、误判故障”的核心痛点。
- **商业定位**：面向工厂老板的 **「硬件售后确定性止损与 AI 中间件」** ——把上述安装与操作辅助转化为可量化的退货拦截率、10 秒看图补件核销闭环与省钱看板数据，以此收取 **¥2,980 试跑费**并转化 **¥5,980+/年**续费（严禁做成廉价静态说明书或重型售后 ERP）。

### 2. 项目权重与仓库隔离约束
- **2 人极简团队，第一权重全集中**：当前全部研发精力聚焦第一权重 **AKKK 商业闭环**；第二权重“召唤机甲”处于冻结期。
- **独立仓库隔离**：本仓库 `D:\akkk` 与 `d:\main`（召唤机甲）完全独立，严禁混入任何无关模块或业务。

### 3. UI 与工程底线
- **极简工业风不可动摇**：保持 `#F5F6F8` 底色、`#FFFFFF` + `1px solid #EAECF0` 卡片、`#111827` 主黑按钮、`#2563EB` 单一点缀蓝；严禁退回花哨封面或堆砌大段宣传文案。
- **多端首屏约束**：PC 商家工作台兼容 `600px–900px` 半屏无横向溢出；H5 端保持 4-Tab（`指南` / `AI助手` / `补件` / `服务`）首屏清爽。
- **P2 黑名单红线**：严禁添加买家短信/微信登录、ERP 对接、外包师傅拍照结工钱/派单抽佣（Project B / `cn_technician` / `TECH_SETTLEMENT`）等重型功能；严禁录入锂电池拆解/强电维修步骤；严守 `AMAZON_PURE_SUPPORT` 亚马逊零外链隔离。

### 4. 三大核心 AI 引擎护城河
1. **引擎 1 · 交付侧 AI（30 秒建档）**：接收原始说明书文本 + 电商高频差评，一键提炼符合 `product_models.config_json` 规范的 3–4 步安装指令、日常保养复位卡、Top 5 假故障树与易损配件清单（中英双语，支持预览后覆盖/合并，仍须经过 `content_confirmed_at` 官方授权锁）。
2. **引擎 2 · C 端语义与操作分诊 AI（零幻觉路由）**：以机型完整安装步骤、保养复位卡、故障树与配件表为上下文，听懂买家口语问题（如“哪个口接进水”“换完滤芯红灯怎么消”“嗡嗡响不出水”），输出确定性 `matched_card` 直达跳转卡；0ms 本地高危词硬熔断，无法匹配时引导拍照申请免费补件，严禁自由编造危险维修动作。
3. **引擎 3 · 补件拍照视觉预审 AI（拦废图 + 客服初审结论）**：提交补件时自动拦截全黑/过曝/严重模糊/无关废图，并为合格实拍图生成客观 1 行初审结论存入 `claim_tickets.ai_audit_note`，辅助客服 1 秒看图确认（最终核销仍由客服点击确认）。

---

## 二、当前开发状态与最高纪律

- **当前开发状态（2026-12-16 · 全栈代码复盘加固与多端回归全面通过）**：
  - **后端统一商业底座（`D:\akkk\backend\`）**：FastAPI + SQLAlchemy 2.0 Async（本地 SQLite `aiosqlite`，可凭 `DATABASE_URL` 切 PostgreSQL）。严格维持 **5 张核心表**（`merchants` [含 `notify_webhook_url`, `contact_wechat`, `deploy_config_json`]、`merchant_users` [含 `is_active` 停用控制]、`product_models`、`telemetry_events` [含 `device_fp_hash` 去重 UV 与爬虫过滤]、`claim_tickets` [含 `verified_by`, `ai_audit_note`, `device_fp_hash`, `spare_part_cost`, `return_loss_avoided`, `outcome`]），支持 SQLite/PG 幂等补列，内部运维台 SQLAdmin 挂载于 `/sys-admin`（商家前端不暴露入口）；已完成安全与财务审计加固：SVG `_xml_escape` 与 CSP 沙箱头、备份 ZIP `/cdn/` 租户越权及 `/uploads/` 遍历拦截、`notify_webhook` SSRF 内网/IMDS 封禁、`SoftLimiter` 右侧真实 IP 与 0ms 熔断零消耗配额、JWT 改密 `"ph"` 指纹吊销与大小写不敏感登录、`PATCH/POST` 核销原子并发锁、`SELF_FIXED_NO_PART` 配件成本归零与 `live_verified_claims_est` 双口径一致性、以及最终末位活跃批次/`PENDING` 单删档拦截；后端全量自动化测试 **`26/26` 通过**（`tests/test_merchant_ai_studio.py` + `tests/test_v1_closed_loop.py`）。
  - **轻量运维脚本与上云基建（`D:\akkk\scripts\`、`D:\akkk\backend\tools\`、`D:\akkk\deploy\`、`D:\akkk\backend\app\core\bootstrap.py`）**：`scripts/seed-merchant.py`（净泉 RO-600G 与北境柴暖 H1-5KW 初始化）、`scripts/gen-qr.ts`（批量印刷级 SVG）、`backend/tools/build_boss_demo.py`（接入引擎 1 一键生成专属老板敲门样板）；`Dockerfile` 集成 `ffmpeg` 与 `python -m app.core.bootstrap` 多 Worker 建库/种子 advisory 锁、`deploy/postgres_schema.sql` 对齐真实 5 表 DDL、`deploy/nginx.conf` 去重 CORS 头并对 `/healthz` 探活与 `/cdn/`、`/uploads/` 反代对齐。
  - **C 端实机界面（`D:\akkk\frontend\`，port `5173`）**：Vue 3 + Vite + Vant 4 + Tailwind CSS + Lucide，保持 4-Tab（`指南` / `AI助手` / `补件` / `服务`）极简工业风，全量对接 `/api/h5/*`（含开箱进度与看大图、手势双指捏合结构图、语音带读与微视频、目录跳步与跨规格防越界、拍照质检与 10 秒防漏倒计时、闪灯快筛排障、Canvas 长图存证弹层与 `AMAZON_PURE_SUPPORT` 严格零外链隔离、DemoHub 产品级展示页）。
  - **B 端商家工作台（`D:\akkk\admin\`，port `5174`）**：极简工业风，半屏适配（`600px–1280px` 零溢出）并融合「客服核销台（键盘流 + 模态优先防抢焦点灯箱 + `dup_claim_count` 防刷预警 + 7 天纠错）」「省钱看板（诚实净省公式 + 试跑里程碑 + 周报一键推群 + 功臣榜下钻）」「机型编排（未保存防丢含独立 `editableBatchMeta`、空数值归一化、`isDirty` 发布前自动存稿、多热点点选防重、微视频扩展名校验、AI 选择性覆盖与冲突 ID 重映射 + 同源多语/跨境预览）」「贴纸部署（302 短链 + 批量 SVG + 亚马逊合规全量扫描）」，侧栏底部账号区内置 `TeamSettingsModal`（`owner` 团队增改停用 + 改密同步更新 `access_token`，`cs` 仅改密，不膨胀主导航）；历史空白占位 `D:\akkk\akkk\` 原样保留。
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
