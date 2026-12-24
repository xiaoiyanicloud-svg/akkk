# V5.2 工程落地规范：L1–L3 全量子级代码、底层数据模型、20 大全环境优解与周围设施

> **V1.0 授权裁决（2026-12-23）**：下文 7 表 2 视图及状态声明为早期规划记录。用户已正式授权按 [V1.0 开发执行任务书](development-handoff-v1.md) 与 [18 张业务表数据架构](product-data-architecture-v04.md) 按 `5 → 8 → 13 → 17 → 18` 分阶段推进本地开发（E0 保持 5 表）。本文保留安全、隔离、工业风、双域分离与开源白名单等有效规范，已被 V1.0 替代的限制不再作为新建档模块依据。

> **状态声明**：当前仅 `D:\akkk\akkk\` 为历史空白模板占位，**业务代码尚未启动编写**。本文档将商业模式、商家组织人性、多渠道分销边界、买家昏暗厨下/车库装机物理环境与底层代码 1:1 咬合，作为 1 名全栈研发落地的唯一施工图纸。

---

## 一、标准仓库目录结构（编码启动后目标结构）

```text
D:\akkk\
├── AGENTS.md                        # AI 协作门禁与唯一标准枚举
├── docs\                            # V5.2 商业总纲与工程规范
├── frontend\                        # [L1-1] C 端无摩擦高转化 Web + 客服手机 1 键核销页 (Vue 3 + Vite + Vant 4 + Tailwind)
│   ├── index.html
│   ├── vite.config.ts
│   └── src\
│       ├── locales\                 # zh.json / en.json / de.json (global 通道强制兜底 en)
│       ├── stores\                  # useGuideStore.ts (含 localStorage 7天断点续装与 401 无感换票)
│       ├── utils\                   # deviceFp.ts / useNextStepPreload.ts / imageHeicExifGuard.ts / syncCopy.ts / telemetryQueue.ts / complianceGuard.ts
│       ├── components\              # MicroVideoPlayer / DiagramHotspotModal / QuickFaqChips / GuidedCamera / ResumeBanner / LegalFooter ...
│       └── views\                   # LandingView / UnboxingView / StepPlayerView / FaultPickerView / VoucherView / MobileMagicConfirmView
├── admin\                           # [L1-3] B 端商家极简 PC 工作台与超管台 (Vue 3 + 轻量管理框架)
│   └── src\views\                   # DashboardSavings / VoucherVerify / GuideBuilderForm / StickerCenter / SuperAdmin
├── backend\                         # [L1-2] 后端核心业务与 AI 网关 (FastAPI + SQLAlchemy 2.0 + Alembic)
│   ├── alembic\                     # 数据库迁移记录
│   └── app\
│       ├── main.py                  # FastAPI 入口、Bot 过滤、软限流与 APScheduler 挂载
│       ├── core\                    # config.py / security.py (JWT, HMAC, MagicToken, SignedDID) / soft_limiter.py
│       ├── models\                  # SQLAlchemy ORM 7 张核心表定义
│       ├── schemas\                 # Pydantic v2 契约 (含 GuideContentSchema v1.2)
│       ├── adapters\                # storage_adapter.py (OSS/R2) / ai_gateway.py / notify_webhook.py
│       ├── services\                # resolve_svc / ask_svc / vision_svc / voucher_svc / sticker_svc / backup_svc
│       └── api\v1\                  # public_routes.py / magic_confirm_routes.py / merchant_routes.py / superadmin_routes.py
└── deploy\                          # [周围设施] 入口域302与渲染域Nginx配置、Docker Compose、pg_dump脚本、拨测脚本
```

---

## 二、一/二/三级（L1 → L2 → L3）全量子级代码功能拆解（内置 20 大全环境优解）

### L1-1：C 端无摩擦高转化扫码系统（`frontend/` · 顺应买家昏暗环境与双手湿油实操）

| 二级子系统 (L2) | 三级具体代码组件/工具函数 (L3) | 解决的真实物理/人性环境痛点与底层逻辑 |
| :--- | :--- | :--- |
| **1.1 秒开分流、保养复购与语种兜底** | `LandingView.vue` + `resolveLocale()` | `<300ms` 出三大场景主卡（①新机安装 ②**日常保养/换芯复位/换季收纳** ③异常与缺件排查，附“共5步·约3分钟”标签）。**语种防懵铁律**：`region_profile === 'global'` 未命中已配语种时 **100% 强制回退 `'en'`**，右上角常驻语言秒切胶囊；非亚马逊渠道在保养完成处展示原厂耗材购买卡并上报 `REORDER_CLICK`。 |
| | `ResumeProgressBanner.vue` + `useGuideStore.ts` | **防拧螺丝锁屏 10 分钟丢进度**：按 `short_code` 将 `{ guide_id, spec, step_id, checked_items, voucher_no, ts }` 写入 `localStorage`（7天有效），重扫顶部弹 **`【继续上次进度：第3步】`**；遇 `401` 拦截器静默重调 `resolve` 换新票无感重放。 |
| | `BatchSelectModal.vue` + `QuickFaultSearchBar.vue` | 同一短码下若 `active_guides.length > 1` 弹接头/面板特写对比图 1 秒锁定硬件批次（工厂中途改零件不废旧贴纸）；顶部快搜框毫秒过滤 `E08` 等报错码。 |
| **1.2 开箱点检与规格裁剪层** | `UnboxingChecklistCard.vue` | 配件实拍网格打勾；缺小件点 `【少这件？拍箱留证补寄】` 走 `MANUAL_EVIDENCE` 0-Token 直传进凭证生成，当场拦下“少颗螺丝退整机”。 |
| | `SpecBranchSelector.vue` + `filterStepsBySpec()` | 单选规格（如 `110V/220V`、`左出水/右出水`），前端按 `apply_specs` 动态剔除无关步骤。 |
| **1.3 弱网预加载、56px 湿手盲操与硬字幕播放器** | `StepPlayerView.vue` + `useNextStepPreload.ts` | **适应厨下铁柜/地下室 1 格弱网与满手油水**：① 用户看第 $N$ 步的 10 秒内，`useNextStepPreload` 空闲预取第 $N+1$ 步的关键帧大图与语音，点击下一步 **0.0 秒瞬切无转圈**；② 下半屏翻页按钮高度 **`≥ 56px`**，手湿手油用指关节也能盲按。 |
| | `InlineMicroVideo.vue` + `AudioNarratorBtn.vue` | 10–15s 循环短片（强制 `H.264 yuv420p + faststart`，注入 `autoplay muted loop playsinline webkit-playsinline x5-playsinline x5-video-player-type="h5-page"`）烧录**大字动作硬字幕 + 指示箭头**；右上角配 **`🔇 点此开启语音带读`**（点开 1 次后跨步自动连播）；**2.5s 首帧超时自动降级高清标注图**。 |
| | `DiagramHotspotModal.vue` | 结构图双指矩阵缩放（`touch-action: none`），按 `{ x_pct, y_pct, label }` 渲染脉冲呼吸红圈。 |
| **1.4 免打字胶囊与受限求助层** | `QuickFaqChips.vue` + `StepStuckButton.vue` | 每步底部预置 3 个高频问题胶囊，点击 0ms 展开本地图文解法（**0 Token 解决 80% 疑问**）；左下角 `【这步没搞定？】` 直跳关联排障卡。 |
| | `StepAskDrawer.vue` | 自由追问输入框（调用手机键盘自带语音或打字）；遇 `HAZARD_ABORT` 全屏红框熔断展示厂家紧急电话。 |
| **1.5 无屏机电视觉故障选择器** | `VisualFaultPickerView.vue` + `PrecheckSwitchCard.vue` | 同屏渲染 3–6 种 CSS 动画闪灯频率卡与症状图；进深度排障前先弹傻瓜前置开关确认（如“底部总开关是否已开？”），过滤 30% 乌龙报修。 |
| **1.6 暗柜补光引导、HEIC 转正与微距红绿圈对比** | `GuidedCameraModal.vue` + `imageHeicExifGuard.ts` | ① `getUserMedia` 叠放 `SVG 半透明框`，降级 `<input accept="image/*,.heic,.heif" capture="environment">`；② **厨下暗柜人性化引导**：当灰度均值 `< 38` 判定太暗时，直接提示 *“机柜内光线不足？请用手机自带相机开启闪光灯拍清后，点此从相册选图上传”*；③ 自动 EXIF 扶正、拉普拉斯清晰度 `< 65` 拦糊片、压至 `≤ 250KB`（旧机 `.heic` 交后端 `pillow-heif` 兜底）；④ 按钮下固定免弹窗隐私微提示（*“仅拍局部接口，勿拍人脸/面单，72h自动销毁”*）。 |
| | `CompareVerdictCard.vue` | **解决买家看不出两张整机图区别暗坑**：并排展示微距局部特写（带 `⭕绿圈 / ❌红叉` 硬标注），正中间高亮展示必填字段 **`difference_highlight`（1 句话直指唯一观察点）**；水油路步强制展示 `physical_verify_tip`（“请微开阀门观察 10 秒确认无渗滴”）。 |
| **1.7 多渠道不串货 4 位短口令、PC 极速核销与法务页脚** | `VoucherResultCard.vue` + `syncCopy.ts` | ① **0 必填单号** + 显眼 **4 位极简短码（如 `A309`，排除 `0/O/1/I/L` 易混字符）** + 中性文案 *“AI 初筛疑似异常，请交客服复核”*；② 智能引导买家粘回**原下单 App 聊天窗**（多渠道分销不串货）；③ `100%` 纯同步一键复制口令 + `img.crossOrigin = 'anonymous'` Canvas 保存长图。 |
| | `MobileMagicConfirmView.vue` (`/m/v/:token` · 备用) | 仅作无电脑坐班客服小厂的手机端备用入口（`GET` 只读防爬、动态签发 1h 读图链接、`POST` 核销并输出复制话术，支持 7 天纠错）；**主力电商客服统一使用电脑浏览器固定标签页 `VoucherVerifyView.vue` / 企微 PC 侧边栏，全程手不离鼠标完成核销粘贴。** |
| | `LegalFooter.vue` + `deviceFp.ts` + `telemetryQueue.ts` | 页脚固定展示 *“本指南技术标准由 [品牌名] 官方核准提供，操作前请断电/关阀”* 隔离硬件连带责任；服务端 HMAC 签名 `ak_did`（同源 `HttpOnly` Cookie + `X-AK-DID` 双通道）与 `sendBeacon` 批量埋点。 |

---

### L1-2：后端核心业务、软限流与运营锁客引擎（`backend/`）

| 二级子系统 (L2) | 三级具体接口/服务函数 (L3) | 输入输出、全环境防坑与底层读写逻辑 |
| :--- | :--- | :--- |
| **2.1 防误触解析与优雅到期引擎** | `GET /api/v1/resolve/{short_code}` (`resolve_svc.py`) | ① 过滤爬虫 UA 与 `HEAD`；② 仅下发已通过**商家技术内容授权确认（`content_confirmed_at IS NOT NULL`）**的正式批次（`?preview=1` 除外）；③ 按去重独立设备 `unique_device_count` 统计试跑用量（防同行狂按 F5 刷废试跑包）；④ 试跑到期未续费返回 `EXPIRED_BASIC_TEXT` 基础文字页（不断链不惹差评，停视频与 AI 促续费）；⑤ 按 `quota_ym` 跨月原子懒重置 AI 配额；⑥ `AMAZON_PURE_SUPPORT` 出口序列化层物理清空一切 `reorder_url` 外链。 |
| **2.2 双层无感软限流器** | `soft_limiter.py` | 验签服务端 `ak_did` 限单机每日 `5 次 AI 拍照 + 15 次追问`；免费 `/resolve` 设 `120 req/min/IP`，付费 `/ask` 与 `/inspect` 叠加 `20 次/小时/IP` 预算锁；任何超限一律返回 `HTTP 200` 静默切 `MANUAL_CS` 直传人工，0 验证码、0 报错页。 |
| **2.3 全量 JSON 问答与 0ms 危险熔断** | `POST /api/v1/step/ask` (`ask_svc.py`) | 中/英/德高危拆修词正则 0ms 硬熔断返回 `HAZARD_ABORT`；精简 `content_json`（4–8KB）全量注入上下文，8s 超时保护，按分累加 `ai_cost_fen_total`。 |
| **2.4 HEIC 转正、开箱直传与视觉质检** | `POST /api/v1/step/inspect` (`vision_svc.py`) | Magic Bytes + `Pillow + pillow-heif` `exif_transpose()` 扶正存 `temp/72h/`；`__UNBOXING__` 或降级态走 `MANUAL_EVIDENCE`（0 Token）；正常步校验 `key_part_visible` 与 `confidence >= 0.80`，不达标强制改判 `UNCERTAIN` 引导重拍。 |
| **2.5 静默防重 4 位短口令与企微推送引擎** | `POST /api/v1/voucher/issue` (`voucher_svc.py`) | 回查服务端 `inspect_log_id`，持久化 `proof_image_key`；生成当前租户内近 30 天唯一的 **4 位安全字母数字短码（如 `A309`）** + HMAC 签名（支持 PC 客服输入 4 位秒搜）；统计同 `ak_did` 30 天单数写 `dup_claim_count`（后台标黄）；按需推送企微卡片/保留单凭证 `magic_token`。 |
| **2.6 PC 端 4 位秒搜核销与话术生成** | `GET /api/v1/merchant/vouchers/by-code/{code}` + `POST /confirm` | PC 固定标签页 / 企微 PC 侧边栏输 4 位短码 0.2 秒调出实拍对比图，点确认记录客服花名 `confirmed_by` 并立即返回标准回复买家安抚话术文本，支持 7 天内纠错；同步保留手机免登备用接口 `/api/v1/magic/vouchers/{token}`（`GET` 严格只读防群聊爬虫误触发）。 |
| **2.7 1 机 1 贴平面卷筒贴纸、视频标准化与授权锁** | `sticker_svc.py` + `merchant_routes.py` | ① **死守“1 机仅贴 1 张、只贴永久平面”**：输出连续卷筒 `SINGLE_FLAT_LABEL` 印刷刀版（适配贴标器 1 秒贴于控制面板旁外壳/水箱正面等永久平面，严禁贴在一次性保护膜上，底部印反白型号防呆栏）；② 上传 10s 短片 2 秒转 `libopenh264 + yuv420p + faststart` 防安卓黑屏；③ 强制商家勾选确认内容准确无误并落库 `content_confirmed_by/at` 后方可正式对外生效。 |
| **2.8 “5设备+3网段”激活与第 5–10 单实省触发续费** | `POST /api/v1/events/batch` + `APScheduler` | Stage 1 上线后实现行锁写入 `pilot_seed_devices/subnets`（满 5 设备 + 3 `/24` 网段激活试跑）；**当 `v_merchant_savings_bill` 真实累计达第 5–10 单 `INTERCEPTED_RETURN` 时**，自动向老板推送带实省金额截图的“续年费立赠 3,000 张卷筒贴接大货”转化提醒（绝不在货还压在仓库未扫码时盲目推续费）。 |

---

### L1-3：B 端商家极简工作台（`admin/` · 顺应老板看账、客服省事、车间防呆）

1. **`DashboardSavingsView.vue`（三合一《老板省钱与耗材引流账单》页）**：
   - 显式展示老板亲手设定的退货亏损基准尺子；
   - **三栏核心战绩**：① **硬省退货净额**（客服确认补发小件拦下的实省净额，0 水分）；② **省人工自愈人数**（扫码看教程/胶囊自己搞定未找客服人数）；③ **原厂耗材复购点击数**（保养页引导购买原厂滤芯/耗材次数）；
   - 下方并列 **【客服拦退货功臣榜】**（按 `confirmed_by` 排行）与 **【步骤卡壳排行 Top 5】**。
2. **`VoucherVerifyView.vue`（PC 固定标签页 / 企微侧边栏 4 位码秒核销台）**：一线电商客服常驻浏览器标签页——输千牛/亚马逊消息里的 4 位口令（如 `A309`）0.2 秒出图，点 1 下 **`【确认已补发并复制回复话术】`** 直接切回千牛 `Ctrl+V`，手不离鼠标且自动记入花名功臣榜，高亮 `dup_claim_count > 0` 黄标。
3. **`GuideBuilderForm.vue`（微距红绿圈规范表单与授权发布锁）**：同产品多活跃批次配置、点击图片拾取热点坐标、必填 `difference_highlight` 差异观察锚点、勾选商家官方技术内容免责授权锁。
4. **`StickerAndBackupView.vue`（连续卷筒平面贴纸下载与离线兜底中心）**：下载 `1 机 1 贴` 连续卷筒平面标贴印刷级 SVG/PDF、一键下载纯静态离线备份包 ZIP。

---

## 三、底层数据支撑：PostgreSQL 16 核心 DDL 与 JSONB 标准契约

### 1. 核心 7 张表 + 2 个业务统计视图（直接可运行 DDL）

```sql
-- 1. 租户表（含企微推送钩子、跨月原子重置与AI成本分账护栏）
CREATE TABLE tenants (
    id                 UUID PRIMARY KEY,
    name               VARCHAR(128) NOT NULL,
    contact_wechat     VARCHAR(64),
    notify_webhook_url VARCHAR(512),                              -- 厂家售后企微/飞书群机器人 Webhook
    region_profile     VARCHAR(16) NOT NULL CHECK (region_profile IN ('cn', 'global')),
    plan_tier          VARCHAR(24) NOT NULL DEFAULT 'PILOT_2980', -- DEMO / PILOT_2980 / CN_5980 / GLOBAL_9800
    sku_limit          INT NOT NULL DEFAULT 2,
    quota_ym           CHAR(7) NOT NULL DEFAULT '2026-12',        -- 自然月标识，跨月 SQL 原子懒重置 used_ai_count=1
    monthly_ai_quota   INT NOT NULL DEFAULT 500,
    used_ai_count      INT NOT NULL DEFAULT 0,
    ai_cost_fen_total  INT NOT NULL DEFAULT 0,                    -- 累计 AI 真实成本（人民币分）
    pilot_valid_days   INT NOT NULL DEFAULT 60,
    pilot_uv_limit     INT NOT NULL DEFAULT 1000,                 -- 试跑独立去重设备软上限（防F5狂刷耗尽）
    first_scanned_at   TIMESTAMPTZ,                               -- 满“5台独立设备 + 3个不同/24网段”进步骤才原子写入
    expires_at         TIMESTAMPTZ,
    password_hash      VARCHAR(255) NOT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. 商品与老板自定退换损失基准表
CREATE TABLE products (
    id                 UUID PRIMARY KEY,
    tenant_id          UUID NOT NULL REFERENCES tenants(id),
    model_code         VARCHAR(64) NOT NULL,                      -- 强制印入贴纸底边反白防呆栏，防车间贴混
    name_i18n          JSONB NOT NULL,
    template_type      VARCHAR(32) NOT NULL DEFAULT 'mech_v1' CHECK (template_type IN ('mech_v1', 'water_v1')),
    currency           VARCHAR(8) NOT NULL DEFAULT 'CNY' CHECK (currency IN ('CNY', 'USD')),
    unit_return_loss   NUMERIC(10, 2) NOT NULL DEFAULT 300.00,    -- 老板亲口确认的单台退换实亏尺子
    loss_confirmed_by  VARCHAR(64),
    spares_json        JSONB NOT NULL DEFAULT '[]'::jsonb,        -- [{sku, name_i18n, part_cost, reorder_url}]
    emergency_contact  JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 3. 产品交互教程版本表（含同产品多活跃批次与“厂家技术内容授权免责锁”）
CREATE TABLE product_guides (
    id                   UUID PRIMARY KEY,
    tenant_id            UUID NOT NULL REFERENCES tenants(id),
    product_id           UUID NOT NULL REFERENCES products(id),
    version_no           INT NOT NULL DEFAULT 1,
    batch_code           VARCHAR(32) NOT NULL DEFAULT 'STD',
    batch_label_i18n     JSONB NOT NULL,                          -- {"zh":"2026白快接款", "en":"White Quick-Connect"}
    batch_thumb_url      VARCHAR(512),
    content_json         JSONB NOT NULL,                          -- 遵循 GuideContentSchema v1.2
    offline_zip_key      VARCHAR(512),
    content_confirmed_by VARCHAR(64),                             -- 厂家确认步骤与安全提示无误的授权人（法务免责锁）
    content_confirmed_at TIMESTAMPTZ,                             -- 未确认前仅允许 ?preview=1 内部预览
    is_active            BOOLEAN NOT NULL DEFAULT TRUE,
    published_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_guides_product_active ON product_guides(product_id, is_active);

-- 4. 机身平面贴纸短码通道表（1机1贴平面醒目处 + 3网段试跑种子池）
CREATE TABLE qr_channels (
    id                         UUID PRIMARY KEY,
    tenant_id                  UUID NOT NULL REFERENCES tenants(id),
    product_id                 UUID NOT NULL REFERENCES products(id),
    short_code                 VARCHAR(12) UNIQUE NOT NULL,
    channel_compliance_profile VARCHAR(32) NOT NULL DEFAULT 'STANDARD_DIRECT'
                               CHECK (channel_compliance_profile IN ('AMAZON_PURE_SUPPORT', 'STANDARD_DIRECT')),
    sticker_mount_type         VARCHAR(24) NOT NULL DEFAULT 'SINGLE_FLAT_LABEL'
                               CHECK (sticker_mount_type IN ('SINGLE_FLAT_LABEL')),
    printed_sticker_qty        INT NOT NULL DEFAULT 500,          -- 试跑500张批号记录（按第5–10单实省战绩触发续寄3000张）
    sticker_config_json        JSONB NOT NULL DEFAULT '{}'::jsonb,
    pilot_seed_devices         JSONB NOT NULL DEFAULT '[]'::jsonb,
    pilot_seed_subnets         JSONB NOT NULL DEFAULT '[]'::jsonb,
    unique_device_count        INT NOT NULL DEFAULT 0,
    real_scan_count            INT NOT NULL DEFAULT 0,
    first_scanned_at           TIMESTAMPTZ,
    created_at                 TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. 视觉拍照质检记录表（未成单废片 72h 自动物理删除）
CREATE TABLE inspect_logs (
    id                 UUID PRIMARY KEY,
    tenant_id          UUID NOT NULL REFERENCES tenants(id),
    guide_id           UUID NOT NULL REFERENCES product_guides(id),
    session_id         UUID NOT NULL,
    device_fp_hash     VARCHAR(64) NOT NULL,
    step_id            VARCHAR(64) NOT NULL,
    raw_image_key      VARCHAR(512) NOT NULL,
    verdict            VARCHAR(24) NOT NULL CHECK (verdict IN ('PASS', 'FAIL_RETRY', 'PART_DEFECT', 'UNCERTAIN', 'MANUAL_EVIDENCE')),
    confidence         NUMERIC(4, 2) NOT NULL DEFAULT 0.00,
    ai_reason          TEXT,
    matched_spare_sku  VARCHAR(64),
    cost_fen           INT NOT NULL DEFAULT 2,
    bound_to_voucher   BOOLEAN NOT NULL DEFAULT FALSE,
    raw_purged         BOOLEAN NOT NULL DEFAULT FALSE,
    purge_after        TIMESTAMPTZ NOT NULL,
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_inspect_purge ON inspect_logs(raw_purged, purge_after) WHERE bound_to_voucher = FALSE;
CREATE INDEX idx_inspect_device_day ON inspect_logs(device_fp_hash, created_at);

-- 6. 零填单号 4 位短口令、多渠道不串货回流、PC 客服记功与省钱核算表
CREATE TABLE vouchers (
    id                   UUID PRIMARY KEY,
    voucher_no           VARCHAR(16) NOT NULL,                    -- 4位极简短码如 "A309"（按 tenant_id+活跃窗唯一，方便PC客服秒输）
    tenant_id            UUID NOT NULL REFERENCES tenants(id),
    product_id           UUID NOT NULL REFERENCES products(id),
    guide_id             UUID NOT NULL REFERENCES product_guides(id),
    inspect_log_id       UUID REFERENCES inspect_logs(id),
    device_fp_hash       VARCHAR(64) NOT NULL,
    dup_claim_count      INT NOT NULL DEFAULT 0,
    voucher_type         VARCHAR(24) NOT NULL CHECK (voucher_type IN ('SPARE_DISPATCH', 'DIAGNOSTIC_REPORT')),
    merchant_order_memo  VARCHAR(64),
    matched_spare_sku    VARCHAR(64),
    proof_image_key      VARCHAR(512) NOT NULL,                   -- 持久化对象 Key，读取时动态现签 1h URL
    currency             VARCHAR(8) NOT NULL DEFAULT 'CNY',
    return_loss_avoided  NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    spare_part_cost      NUMERIC(10, 2) NOT NULL DEFAULT 0.00,
    net_saved_amount     NUMERIC(10, 2) GENERATED ALWAYS AS (
                             GREATEST(return_loss_avoided - spare_part_cost, 0.00)
                         ) STORED,
    outcome              VARCHAR(24) NOT NULL DEFAULT 'UNVERIFIED'
                         CHECK (outcome IN ('UNVERIFIED', 'INTERCEPTED_RETURN', 'SELF_FIXED_NO_PART', 'STILL_RETURNED')),
    hmac_sig             VARCHAR(64) NOT NULL,
    magic_token_hash     VARCHAR(64),
    magic_expires_at     TIMESTAMPTZ,
    confirmed_by         VARCHAR(64),                             -- 核销客服花名（生成周报“拦退货功臣榜”激励客服）
    confirmed_at         TIMESTAMPTZ,
    updated_at           TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    created_at           TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_vouchers_tenant_time ON vouchers(tenant_id, outcome, created_at);
CREATE INDEX idx_vouchers_tenant_code ON vouchers(tenant_id, voucher_no);
CREATE INDEX idx_vouchers_device_dup ON vouchers(tenant_id, device_fp_hash, created_at);

-- 7. 用户转化漏斗、步骤卡点与原厂耗材复购引流埋点表
CREATE TABLE telemetry_events (
    id                 BIGSERIAL PRIMARY KEY,
    tenant_id          UUID NOT NULL,
    product_id         UUID NOT NULL,
    guide_id           UUID NOT NULL,
    session_id         UUID NOT NULL,
    device_fp_hash     VARCHAR(64) NOT NULL,
    scene              VARCHAR(24) NOT NULL,                      -- unboxing_install / daily_operation / fault_diagnosis
    step_id            VARCHAR(64),
    event_type         VARCHAR(24) NOT NULL,                      -- QR_SCAN_VALID / SCENE_SELECT / STEP_COMPLETE / FAQ_CHIP_CLICK / VIDEO_REPLAY / STUCK_CLICK / PHOTO_CHECK_PASS / PHOTO_CHECK_RETRY / SELF_RESOLVED / REORDER_CLICK
    created_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX idx_events_funnel ON telemetry_events(tenant_id, product_id, event_type, created_at);
CREATE INDEX idx_events_bottleneck ON telemetry_events(guide_id, step_id, event_type);

-- 视图 A：硬省钱实账按月汇总（按北京时间自然月对齐，0水分）
CREATE VIEW v_merchant_savings_bill AS
SELECT
    tenant_id,
    currency,
    date_trunc('month', created_at AT TIME ZONE 'Asia/Shanghai') AS bill_month,
    COUNT(*) FILTER (WHERE outcome = 'INTERCEPTED_RETURN')                             AS confirmed_intercept_orders,
    COALESCE(SUM(net_saved_amount) FILTER (WHERE outcome = 'INTERCEPTED_RETURN'), 0.0) AS confirmed_net_saved,
    COUNT(*) FILTER (WHERE outcome = 'SELF_FIXED_NO_PART')                             AS confirmed_taught_orders,
    COUNT(*) FILTER (WHERE outcome = 'UNVERIFIED')                                     AS pending_orders
FROM vouchers
GROUP BY tenant_id, currency, date_trunc('month', created_at AT TIME ZONE 'Asia/Shanghai');

-- 视图 B：省人工自愈与原厂耗材复购引流统计
CREATE VIEW v_guide_conversion_funnel AS
SELECT
    tenant_id,
    product_id,
    date_trunc('month', created_at AT TIME ZONE 'Asia/Shanghai') AS stat_month,
    COUNT(DISTINCT device_fp_hash) FILTER (WHERE event_type = 'QR_SCAN_VALID') AS uv_scanned,
    COUNT(DISTINCT device_fp_hash) FILTER (WHERE event_type = 'SCENE_SELECT')  AS uv_entered_guide,
    COUNT(DISTINCT device_fp_hash) FILTER (WHERE event_type = 'SELF_RESOLVED') AS uv_self_taught_done,
    COUNT(*) FILTER (WHERE event_type = 'FAQ_CHIP_CLICK')                      AS zero_token_chip_hits,
    COUNT(*) FILTER (WHERE event_type = 'REORDER_CLICK')                       AS consumable_reorder_clicks
FROM telemetry_events
GROUP BY tenant_id, product_id, date_trunc('month', created_at AT TIME ZONE 'Asia/Shanghai');
```

### 2. `product_guides.content_json` 底层契约（`GuideContentSchema v1.2` · 含微距差异锚点与耗材保养步）

```json
{
  "schema_version": "1.2",
  "supported_langs": ["zh", "en"],
  "spec_options": [
    { "key": "12v", "label": { "zh": "12V 电瓶款", "en": "12V Battery" } },
    { "key": "220v", "label": { "zh": "220V 家用插座款", "en": "220V AC Adapter" } }
  ],
  "unboxing_items": [
    { "id": "p1", "name": { "zh": "主机×1", "en": "Main Unit ×1" }, "thumb_url": "/cdn/p1.webp", "spare_sku": null },
    { "id": "p2", "name": { "zh": "油管卡箍×2", "en": "Fuel Clamp ×2" }, "thumb_url": "/cdn/p2.webp", "spare_sku": "SP-CLAMP-02" }
  ],
  "steps": [
    {
      "step_id": "install_01",
      "scene": "unboxing_install",
      "apply_specs": ["12v", "220v"],
      "title": { "zh": "第1步：排空油管空气并锁紧卡箍", "en": "Step 1: Prime Fuel Line & Tighten Clamp" },
      "instruction": { "zh": "将白管推到底越过金属倒刺，用十字螺丝刀拧紧卡箍。", "en": "Push white tube past the barb and tighten clamp firmly." },
      "pitfall_tip": { "zh": "⚠️ 管内留有气泡会导致首次点火报 E08！", "en": "⚠️ Air bubbles in tube will trigger E08 on first start!" },
      "video_url": "/cdn/s1_hardsub_10s.mp4",
      "poster_url": "/cdn/s1_keyframe.webp",
      "voice_url": { "zh": "/cdn/s1_zh.mp3", "en": "/cdn/s1_en.mp3" },
      "hotspots": [
        { "x_pct": 64.5, "y_pct": 42.0, "label": { "zh": "推过此处倒刺", "en": "Push past this barb" } }
      ],
      "quick_faqs": [
        {
          "q": { "zh": "管子太硬插不进去？", "en": "Tube too stiff to push in?" },
          "a": { "zh": "用温水泡管口 10 秒软化后再推，严禁用明火烤。", "en": "Dip tube end in warm water for 10s. Never use open flame." }
        }
      ],
      "linked_fault_id": "fault_e08",
      "photo_check": {
        "enabled": true,
        "svg_mask_type": "tube_connector_horizontal",
        "pass_ref_img_url": "/cdn/s1_closeup_green_circle.webp",
        "fail_ref_img_url": "/cdn/s1_closeup_red_cross.webp",
        "difference_highlight": {
          "zh": "唯一观察点：正确=白管完全盖住黄铜倒刺；错误=露出一圈黄铜金属！",
          "en": "Key Check: PASS = white tube fully covers brass barb; FAIL = brass ring exposed!"
        },
        "min_confidence": 0.80,
        "physical_verify_tip": {
          "zh": "外观位置正确 ✅ 请在通油/通水后先观察接口 10 秒确认无渗滴再固定外壳。",
          "en": "Position looks good ✅ Observe joint for 10s after turning on flow to confirm zero leaks."
        },
        "check_prompt": "检查微距特写中透明管是否完全推过黄铜倒刺且卡箍已锁紧；若手指遮挡或反光看不清必须置 key_part_visible=false；若留缝判 FAIL_RETRY；若接头断裂判 PART_DEFECT 并匹配 SP-NOZZLE-01。"
      }
    }
  ],
  "fault_cards": [
    {
      "fault_id": "fault_e08",
      "error_code": "E08",
      "led_anim_type": "red_fast_blink_3",
      "symptom_title": { "zh": "红灯连闪3下 / 报 E08 熄火", "en": "Red LED Blinks 3x / Error E08" },
      "prechecks": [
        { "q": { "zh": "油箱柴油是否已高于最低刻度线？", "en": "Is diesel above MIN line?" } }
      ],
      "fix_steps_ref": ["install_01"],
      "fallback_spare_sku": "SP-PUMP-01"
    }
  ]
}
```

---

## 四、8 大代码周围设施与车间交付规范

1. **国内微信防灰页白名单与“印刷入口域 `302` 物理分离渲染域”设施**：
   - 印上物理贴纸的入口短链域严禁承载任何页面 JS 或买家上传图，仅做 `HTTP 302` 跳转至业务渲染域（未来若更换渲染域，10 秒改跳转即可救活已出厂的几万张旧贴纸）；双域名备案当天同步过腾讯网址安全中心与公众号业务域名白名单。
2. **双区同源云、存储 CORS 与视频 H.264 标准化设施**：
   - 国内阿里云 + 出海 Cloudflare Pages/R2（前后端同源 `/api/*` 反代兼容 Safari ITP，欧美 0 大陆回源）；OSS/R2 必开 CORS 头保障 Canvas 凭证存图；后台上传短片自动调 LGPL `ffmpeg` 2 秒转 `libopenh264 + yuv420p + faststart` 杜绝安卓黑屏。
3. **双层无感软限流、文件安全与云账号日消费硬封顶设施**：
   - 服务端 HMAC 签名 `ak_did` 控单机额度 + 付费 AI 接口 `20 次/小时/IP` 预算锁，超限一律 `HTTP 200` 静默切人工看图（0 验证码、0 报错页）；百炼与海外模型后台设 **¥80/天消费硬封顶**。
4. **PC 浏览器固定页/企微侧边栏极速核销 + 客服功臣激励设施**：
   - 贴合一线电商客服“PC 盯千牛/拼多多/亚马逊”的真实习惯，输 4 位短口令 0.2 秒出图、一键核销并写剪贴板（`Ctrl+V` 直接回复买家），零跨设备切换成本（手机免登仅留作备用）。
5. **`APScheduler` 内置清理、老板周报与“实省第 5–10 单触发续费”设施**：
   - 每日 `03:30` 删 >72h 未成单废片；每周一 `09:00` 推《省钱 + 耗材引流 + 客服功臣周报》；**当 `v_merchant_savings_bill` 真实跑出第 5–10 单拦截省钱时自动触发“续年费即送 3,000 张卷筒贴接大货”提醒**。
6. **结构化日志、Sentry 实时告警与 5 分钟外部拨测设施**。
7. **数据库每日凌晨 `pg_dump` 异地加密备份设施（保留 30 天）**。
8. **1 机 1 张连续卷筒平面贴纸 + 《15 分钟微信视频云取景 SOP》交付设施**：
   - 死守 **“1 台机器只贴 1 张、只贴永久平面”** 原则，统一交付 **连续卷筒耐 `-30℃~120℃` 强粘油胶哑银 PET 标贴**（适配贴标器 1 秒贴于控制面板旁固定外壳/水箱正面等永久平面，避开一次性撕膜，底边印反白型号防贴混）；
   - 首单客户缺正误特写图时，直接按标准 SOP 与工厂技术员打 **15 分钟微信视频电话**现场摆拍正确/装错微距截图，48 小时出码寄车间。

---

## 五、唯一标准枚举与上线硬门禁

- `LangCode` = `"zh" | "en" | "de"`（`global` 通道未匹配语种强制回退 `"en"`）
- `SceneMode` = `"unboxing_install" | "daily_operation" | "fault_diagnosis"`
- `ResolveMode` = `"FULL_AI" | "LITE_VIDEO_STATIC" | "EXPIRED_BASIC_TEXT"`
- `InspectVerdict` = `"PASS" | "FAIL_RETRY" | "PART_DEFECT" | "UNCERTAIN" | "MANUAL_EVIDENCE"`
- `VoucherType` = `"SPARE_DISPATCH" | "DIAGNOSTIC_REPORT"`
- `StickerMountType` = `"SINGLE_FLAT_LABEL"`
- `TemplateType` = `"mech_v1" | "water_v1"`
- `ChannelComplianceProfile` = `"AMAZON_PURE_SUPPORT" | "STANDARD_DIRECT"`
- `VoucherOutcome` = `"UNVERIFIED" | "INTERCEPTED_RETURN" | "SELF_FIXED_NO_PART" | "STILL_RETURNED"`
- **上线硬门禁**：① 四端真机微视频内联播放、下一步静默预加载弱网 0 秒翻页、`≥56px` 湿手底栏、锁屏断点续装、iPhone `HEIC`/横图扶正、微距红绿圈 `difference_highlight` 对比、Canvas 跨域存长图、iOS 同步复制口令 100% 通过；② 厂家未点击 `content_confirmed_at` 授权锁前外网不可正式访问（仅可预览）；③ 入口短链域 `302` 分离渲染域，Stage 1 上线后满“5 独立设备 + ≥3 个 `/24` 网段”才激活 60 天试跑；④ PC 客服固定标签页输 4 位短口令 1 秒核销并自动复制安抚话术且计入功臣榜；⑤ `AMAZON_PURE_SUPPORT` 抓包零外链，高危词 0ms 硬熔断，全仓零 `PyMuPDF / edge-tts / uni-app` 及任何外包师傅派单（Project B）代码。
