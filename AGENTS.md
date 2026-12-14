# AGENTS.md · AKKK 项目 AI 协作与开发门禁（V5.2 永久记忆）

任何 AI / 协作者接手本仓库 `D:\akkk`，必须首先按顺序阅读：

1. [docs/development-plan-v5.2.md](docs/development-plan-v5.2.md) —— **V5.2 创业实战总纲与开发计划（全环境变量终审 · 商业/人性/施工场景全闭环版）**。
2. [docs/engineering-spec-v5.2.md](docs/engineering-spec-v5.2.md) —— **V5.2 工程落地规范（L1–L3 全量子级代码 / 7表2视图 DDL / JSONB v1.2 / 8大周围设施）**。

---

## 一、当前阶段与最高纪律

- **当前开发状态**：**Stage 0 演示系统、Stage 0.5「30 分钟老板样板速配工具 + 拓客剧本」与 Stage 1 V5.2 全栈商业版均已就绪**：
  - **后端商业底座（`D:\akkk\backend\`）**：FastAPI + SQLAlchemy 2.0 Async + Alembic（本地 SQLite `aiosqlite`，可凭 `DATABASE_URL` 一键切 PostgreSQL 16，7 张 V5.2 表 + 2 张分析视图 DDL 已收口至 `deploy/postgres_schema.sql`）；挂载开源 **`SQLAdmin` 运维超管台**（`/sys-admin`）；提供商家登录、`DashboardSavings` 老板三本账、PC 4 位口令查找与 1 秒核销（含 7 天改判锁 & 中英文安抚话术）、手机免登录魔术链接核销（`/api/v1/magic/vouchers/{token}`）、Webhook 通知、图文热区编辑与 `content_confirmed_at` 授权锁、EXIF/WebP 图片处理、商户全量离线 HTML/SVG/JSON 逃生 ZIP 压缩包。
  - **C 端实机界面（`D:\akkk\frontend\`）**：Vue 3 + Vite + Vant 4 + Tailwind CSS + Lucide，剥离顶栏灰色演示条与 emoji 杂音，重塑为工业精密硬件质感；新增 `/demo` 样板总览站与 `/m/v/:token` 手机一键核销页。
  - **B 端商家工作台（`D:\akkk\admin\`，port `5174`）**：基于开源 **`Naive UI`（MIT）+ Vue 3 + Pinia** 落地：老板三本账与卡点看板、PC 客服 4 位口令核销台、可视化坐标热区编辑器与授权锁、印刷级热敏贴纸 & 离线逃生包导出；历史空白占位 `D:\akkk\akkk\` 原样保留。
- **独立仓库隔离**：本仓库 `D:\akkk` 与 `d:\main`（召唤机甲）完全独立，禁止混入 `d:\main` 的任何代码或业务。

---

## 二、不可动摇的产品主线与全环境优解铁律（Project A）

- **唯一主线（80% 全周期教程本体 + 20% 省钱与耗材复购收口）**：
  - **产品本体（80%）**：贴在实体商品上的 **「AI 交互式产品安装、操作保养与排障教程系统」**（开箱配件点检 → 10s 硬字幕微视频 + 静默预加载下一步弱网 0 秒翻页 + `≥56px` 湿手大底栏 → 半年后换芯复位/除垢保养 → 结构图热点双指缩放 → 免打字胶囊点问 → 闪灯视觉排障 → 带微距红绿圈 `difference_highlight` 的拍照核验）；
  - **商业收口（20%）**：① 缺件/小件损坏**零必填单号**秒出 4 位短口令（如 `A309`），智能引导回**原下单 App 订单聊天窗**（多渠道分销不串货、源头厂不替分销商背锅）；② **一线电商客服在电脑浏览器固定标签页 / 企微 PC 侧边栏输 4 位码 1 秒核销（自动生成安抚回复话术 `Ctrl+V` 回千牛 + 计入周报功臣榜）**；③ 保养页顺滑引流原厂耗材复购（`REORDER_CLICK`），形成“硬省退货 + 省人工 + 耗材增收”三合一老板账单。
- **全环境无摩擦与安全边界**：
  - **顺应车间与交付现实**：死守 **“1 台机器只贴 1 张、只贴永久平面”**（控制面板旁固定外壳/水箱正面等醒目永久平面，避开一次性保护膜，连续卷筒耐 120℃ 油胶哑银 PET 贴标器 1 秒贴完），**续费触发严守在《省钱账单》真实跑出第 5–10 单有效拦截后送 3,000 张接大货**；缺对比图走《15 分钟微信视频云取景 SOP》；正式上线前强制商家点击 `content_confirmed_at` 官方内容准确免责授权锁；
  - **选客四准与敲门节奏（绝不提前空转打磨）**：只打**自有电商旗舰店（避开纯 OEM 代工厂）**、售价 ¥500–¥5,000（$100–$800）、**月出货 ≥ 500 台且爆款 ≤ 5 款、无自研 App**、14 天内可见数据的直发/海外仓品牌；对外敲门主打**“专拦假故障的退货止损器”+ 扒爆款前 3 条差评做专属样板**，收到 ≥ 2–3 笔 `¥2,980` 试跑款后再编码实现 Stage 1 的 `5 设备 + 3 `/24` 网段`等防羊毛机制；
  - **零误杀防刷与保命架构**：印刷入口短链域（纯 `302`）与业务渲染域物理分离；服务端签名 `ak_did` 控单机额度 + 付费 AI 接口 `20 次/小时/IP` 预算锁，超限一律 `HTTP 200` 静默切人工看图（全链路 0 验证码、0 报错页）；试跑期须满“5 独立设备 + ≥3 个 `/24` 网段”进步骤才激活，到期切 `EXPIRED_BASIC_TEXT` 不断链；
  - ❌ 严禁在 Stage 0–1 引入 `pgvector`、`Taskiq/Celery`、`PySceneDetect` 重型自动切视频队列、网页 `MediaRecorder` 录音及 `vite-plugin-pwa` Service Worker；
  - ❌ 永久禁止引入 `cn_technician`、`TECH_SETTLEMENT`、“外包安装师傅拍照核销结工钱 / 派单抽佣”（Project B）；严禁录入锂电池拆解/强电维修步骤；严守 `AMAZON_PURE_SUPPORT` 亚马逊零外链隔离。

---

## 三、唯一标准枚举与防幻觉规则

- `LangCode` = `"zh" | "en" | "de"`（`global` 通道未匹配语种强制回退 `"en"`）
- `SceneMode` = `"unboxing_install" | "daily_operation" | "fault_diagnosis"`
- `ResolveMode` = `"FULL_AI" | "LITE_VIDEO_STATIC" | "EXPIRED_BASIC_TEXT"`
- `InspectVerdict` = `"PASS" | "FAIL_RETRY" | "PART_DEFECT" | "UNCERTAIN" | "MANUAL_EVIDENCE"`
- `VoucherType` = `"SPARE_DISPATCH" | "DIAGNOSTIC_REPORT"`
- `StickerMountType` = `"SINGLE_FLAT_LABEL"`
- `TemplateType` = `"mech_v1" | "water_v1"`
- `ChannelComplianceProfile` = `"AMAZON_PURE_SUPPORT" | "STANDARD_DIRECT"`
- `VoucherOutcome` = `"UNVERIFIED" | "INTERCEPTED_RETURN" | "SELF_FIXED_NO_PART" | "STILL_RETURNED"`
- **防幻觉纪律**：严格区分“规划设计”与“已运行代码”；在正式启动编码并实测通过前，严禁声称任何接口、表结构或前端页面已实现。
