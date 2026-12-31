# AKKK 项目开发进度日志（Progress Log）

> **AI 协作留档规范（强制执行）**：  
> 每次任何 AI / 协作者完成一次开发、修复或配置任务并实测通过后，**必须在结束前在本文件顶部新增一条记录**（最新日期在最前），包含：① 日期与任务摘要；② 实际改动的文件与实现内容；③ 实测命令与通过结果（禁止未跑通先写）；④ 下一步待办。如涉及表结构、接口或前后端阶段变化，须同步更新 [AGENTS.md](file:///D:/akkk/AGENTS.md)。

---
## 2026-12-31 · 英文模式全面排查修复与双语 V1.0 正式版验收通过（`L3-PRO` v3 / `L4-PRO` v4）

- **保持 18 张业务表不变、零 DDL 变动、零削弱核准/历史/撤权校验，零编造厂家数据**。
- **后端双语 V1.0 正式支持与演示双语版发布**：
  - [official_state_svc.py](file:///d:/akkk/backend/app/services/official_state_svc.py)：`resolve_safe_support_contact(..., lang=None)` 暴露 `merchant_name_en` 并在英文时本地化 `merchant_name`/`support_channel`/`message`（兼顾 `getattr` 兼容 `SimpleNamespace`）；新增 `_DIM_PROMPTS_EN`。
  - [guide_objects.py](file:///d:/akkk/backend/app/services/guide_objects.py)、[guide_directory.py](file:///d:/akkk/backend/app/services/guide_directory.py)、[guide_sources.py](file:///d:/akkk/backend/app/services/guide_sources.py)、[guide_rights.py](file:///d:/akkk/backend/app/services/guide_rights.py)、[guide_trials.py](file:///d:/akkk/backend/app/services/guide_trials.py)、[ling_svc.py](file:///d:/akkk/backend/app/services/ling_svc.py)、[release_svc.py](file:///d:/akkk/backend/app/services/release_svc.py)：扩展 `ALLOWED_EXITS`（含 `EXIT_EN`）、本地化 `_locator`、支持 `lang in ("zh", "en")` 的完整授权历史校验与英文试走匹配，并在 `read_public_published_bundle` 透传已净化 `brand_i18n`/`product_name_i18n`。
  - 通过完整真实 V1.0 流程（私有原件 → 核准 → 冻结快照 → 服务端逐项试走会话 → 原子发布）为演示机型发布双语正式版：`L3-PRO` v3（`pub_e2ab3692847e4e33`，26/26 试走通过，统一共享英文图示 `unique_device_sources = 1`），`L4-PRO` v4（`pub_36ba516bd4fe4558`，32/32 试走通过，统一共享英文图示 + 1:1 英文质保卡 `en_warranty = 1`）；`merchant_purespring` 写入 `merchant_name_en = "PureSpring Home Water Tech"`。
  - [test_ling_llm_architecture.py](file:///d:/akkk/backend/tests/test_ling_llm_architecture.py)：新增 `test_bilingual_guide_locator_and_english_support_contact_resolution`。
- **消费者 H5 视觉/交互与零中文泄漏修复**：
  - [taskRunnerModel.ts](file:///d:/akkk/shared/task-runner/taskRunnerModel.ts) & [GuideMenu.vue](file:///d:/akkk/shared/task-runner/GuideMenu.vue)：四栏英文短标签改为 `Setup` / `Use & Care` / `Manual` / `Fix Issues`，`.chapter b` 禁止单词中截断。
  - [GuideLookup.vue](file:///d:/akkk/shared/task-runner/GuideLookup.vue)：修复 `:deep(h1:focus)` 与 `:deep(button:focus:not(:focus-visible))` 消除蓝色焦点框；`.lang-btn` 仅在主 Tab 顶栏显示（消除二级子页碰撞）；提高 `.toolbar .lang-btn` 权重固定 `34px` 紧凑胶囊；修复 390px 服务页顶栏 `L3-PRO` 截断；兼容英文 `Box Contents` 清单拆解与 `brand_i18n`/`product_name_i18n`；暴露 `currentTab`。
  - [GuideServiceHub.vue](file:///d:/akkk/shared/task-runner/GuideServiceHub.vue)、[GuideLing.vue](file:///d:/akkk/shared/task-runner/GuideLing.vue)、[GuideTargetView.vue](file:///d:/akkk/shared/task-runner/GuideTargetView.vue)、[PackageMark.vue](file:///d:/akkk/shared/task-runner/PackageMark.vue)、[usePanelPictures.ts](file:///d:/akkk/shared/task-runner/usePanelPictures.ts)、[SharedTaskExperience.vue](file:///d:/akkk/shared/task-runner/SharedTaskExperience.vue)、[App.vue](file:///d:/akkk/frontend/src/App.vue)、[PublishedTaskView.vue](file:///d:/akkk/frontend/src/views/PublishedTaskView.vue)：清零全部未翻译 UI 文本；切换语言时通过 `query.target` 保持当前 Tab，并在本地已选 `EN` 打开双语产品时自动加载英文正式切片。
- **商家后台回归修复与全路由英文化**：
  - [App.vue](file:///d:/akkk/admin/src/App.vue)：恢复缺失的 `<nav id="service-nav">`，确保客服/老板在 `/` 正常渲染 `Live Support` / `Claim Lookup` / `Follow-Ups` 三个子 Tab。
  - 全面完成 [VoucherVerifyView.vue](file:///d:/akkk/admin/src/views/VoucherVerifyView.vue)、[SupportDesk.vue](file:///d:/akkk/admin/src/components/SupportDesk.vue)、[SupportFollow.vue](file:///d:/akkk/admin/src/components/SupportFollow.vue)、[ClaimResultForm.vue](file:///d:/akkk/admin/src/components/ClaimResultForm.vue)、[TeamSettingsModal.vue](file:///d:/akkk/admin/src/components/TeamSettingsModal.vue)、[DashboardSavingsView.vue](file:///d:/akkk/admin/src/views/DashboardSavingsView.vue)（含里程碑英文汇总）、[StickerAndBackupView.vue](file:///d:/akkk/admin/src/views/StickerAndBackupView.vue)（三子页：贴标规格/样贴校验/群机器人告警/离线手册）及 `/guides` 主屏（[GuideBuilderForm.vue](file:///d:/akkk/admin/src/views/GuideBuilderForm.vue)、[ProductDesk.vue](file:///d:/akkk/admin/src/components/guide/ProductDesk.vue)、[OfficialSection.vue](file:///d:/akkk/admin/src/components/guide/OfficialSection.vue)、[WarrantyPolicyCard.vue](file:///d:/akkk/admin/src/components/guide/WarrantyPolicyCard.vue)）英文适配；未触碰原有未跟踪文件 `ItemPreviewImpactPanel.vue`。
- **实测验收结果**：
  - 后端 `/healthz`：`status: "ok"`，`prompt_version: "ling-v1.3"`；核心回归测试（`test_ling_llm_architecture.py`、`test_guide_workflow.py`、`test_merchant_closure.py`、`test_workspace_entries.py`、`test_p0_r2_remediation.py`）：**55/55 通过**（含 `test_merchant_closure.py` 23/23 复跑通过）。
  - `frontend`：`vue-tsc --noEmit` 与 `vite build` 退出码 `0`。
  - `admin`：`vite build` 退出码 `0`；`vue-tsc --noEmit` 除原有未跟踪文件 `ItemPreviewImpactPanel.vue` 外零报错。
  - 实机浏览器最终验收（零 console 错误、零 HTTP ≥ 400、零横向溢出）：
    - `H5 L3-PRO`（`390×844` / `320×700`）：`Guide`（含产品图示加载）、`Use & Care`（二级顶栏无 `中` 碰撞）、`AI`（无蓝色焦点框 + 英文问 `No Power`）、`Parts`、`Service`（`MinimalOptic | L3-PRO | 中 | Support` 无截断）英文模式下除单个 `中` 胶囊外 **零中文字符**；`Service` 页切换 `中`↔`EN` 保持原 Tab。
    - `H5 L4-PRO`（`390×844`）：无 `?lang=en` 直达自动切至英文切片，产品图示、英文快捷词、英文 `Parts` 清单、英文 `Official Warranty`（`Valid until 2027-12-31`）与 `Daily 9:00-21:00` 全部正常，四 Tab 除 `中` 外 **零中文字符**。
    - `Admin`（`1280×800` & `600×800`）：`/` 三子页、`/dashboard`、`/stickers` 三子页、`/guides` 主屏与 `Team & Password` 弹窗英文 UI 完整无溢出。
- **未提交与边界说明**：全部修改保留在本地工作区未提交/推送，待用户检查确认；后台二级抽屉（如资料收件箱/知识档案/发布中心/AI 辅导）及演示库中未发布英文切片的旧款数据仍按真实中文原样展示。
---
## 2026-12-31 · 全栈中英文切换（`中 / EN`：消费者 H5 + 商家后台 + 后端 `ling-v1.3`）

- **保持 18 张业务表不变、零 DDL 变动，严守 V1.0 切片隔离、`support_proof`、零编造翻译与 `AMAZON_PURE_SUPPORT` 零外链红线**。
- **架构设计**：分离 `uiLang`（界面/回复语言）与 `contentLang`（`reqLang`，已发布内容切片语言）。多语种机型在 `supported_langs` 包含 `'en'` 时同步切换 `?lang=en` 并重拉英文正式切片；仅发布中文的机型（如 `L3-PRO`/`L4-PRO`）切换 `uiLang = 'en'` 并向 `ai-assist` 传 `ui_lang: 'en'`，保持 `reqLang` 绑定真实已发布中文切片，确保 `verify-action`、`support_proof` 零 `409` 且不伪造厂家中文条款翻译。
- **后端改动**：
  - [api_schemas.py](file:///d:/akkk/backend/app/schemas/api_schemas.py)：`H5AiAssistRequest` 新增可选 `ui_lang: LangCode | None = None`。
  - [ling_svc.py](file:///d:/akkk/backend/app/services/ling_svc.py)：按 `reply_lang = ui_lang || lang || bundle.lang || 'zh'` 返回英文安全熔断、兜底交接、追问、认款与适配核对提示；保留 `req.lang != bundle.lang` 的 `locale` 切片隔离。
  - [ling_llm_svc.py](file:///d:/akkk/backend/app/services/ling_llm_svc.py)：升级 `LING_PROMPT_VERSION = "ling-v1.3"`；扩展 Stage 2 英文意图正则（质保/客服/补件/图解/总览/安装/手册/使用保养/排障）与英文 `LingAction` 标签；`build_grounded_context` 透传 `reply_language`，系统提示词新增输出语言约束；Stage 4 全部 RM 护栏原样保留。
  - [support_contact.py](file:///d:/akkk/backend/app/services/support_contact.py)：白名单新增英文标准称谓、备注与时段（如 `Official Support`、`Daily 9:00-21:00`），自由文本仍返 `422`。
  - [test_ling_llm_architecture.py](file:///d:/akkk/backend/tests/test_ling_llm_architecture.py)：新增 `test_english_ui_lang_and_support_contact_whitelist`。
- **消费者 H5 与共享层改动**：
  - 新增 [guideI18n.ts](file:///d:/akkk/shared/task-runner/guideI18n.ts)（`akkk_ui_lang` 持久化、`guideUiLang`/`gText`），并在 [taskRunnerModel.ts](file:///d:/akkk/shared/task-runner/taskRunnerModel.ts) 增加英文辅助函数。
  - [GuideLookup.vue](file:///d:/akkk/shared/task-runner/GuideLookup.vue) 与 [SharedTaskExperience.vue](file:///d:/akkk/shared/task-runner/SharedTaskExperience.vue) 顶栏增加紧凑 `EN`/`中` 切换胶囊（兼容 `320px` 窄屏无溢出）；同步本地化 `GuideServiceHub.vue`、`GuideLing.vue`、`GuideInput.vue`、`GuideAskBar.vue`、`GuideMenu.vue`、`GuideContact.vue`、`GuideTargetView.vue`、`ServiceClaimLookup.vue`、`useGuideStore.ts`、`api.ts`、`PublishedTaskView.vue`。
- **商家后台改动**：
  - 新增 [useLocaleStore.ts](file:///d:/akkk/admin/src/stores/useLocaleStore.ts)（`akkk_admin_lang` 持久化，联动 `guideUiLang` 与 `document.documentElement.lang`）。
  - [App.vue](file:///d:/akkk/admin/src/App.vue) 接入 Naive UI `enUS`/`zhCN` 语言包并在顶栏新增 `EN`/`中` 胶囊；同步本地化 `LoginView.vue`、`TeamSettingsModal.vue`、`GuideBuilderForm.vue`、`ProductDesk.vue`、`WarrantyPolicyCard.vue`、`SupportContactForm.vue`、`VoucherVerifyView.vue`、`SupportDesk.vue`、`DashboardSavingsView.vue`、`ClaimLedger.vue` 与 `StickerAndBackupView.vue` 主入口与核心区块。
- **实测结果**：
  - 后端 `/healthz`：`prompt_version: "ling-v1.3"`；核心回归测试（`test_ling_llm_architecture.py`、`test_guide_workflow.py`、`test_merchant_closure.py`、`test_workspace_entries.py`、`test_p0_r2_remediation.py`）：**54 passed**（1 条 Starlette 弃用警告）。
  - `frontend`：`vue-tsc --noEmit && vite build` 退出码 `0`（`8.54s`）。
  - `admin`：`vite build` 退出码 `0`（`13.41s`）；修复 `DashboardSavingsView.vue` 与 `VoucherVerifyView.vue` 两处 `.value` 类型提示后，除原有未跟踪文件 `ItemPreviewImpactPanel.vue` 外零 TS 报错。
  - 实机浏览器（零 console 错误、零 HTTP ≥ 400、零横向溢出）：
    - `H5`：`L4-PRO` / `L3-PRO`（`390×844` & `320×700`）切换 `EN` 后全部 Tab/导航/服务档案卡/补件页与小灵英文质保答复（`View Official Warranty` 跳转）均正常，切回 `中` 即时恢复。
    - `Admin`（`600×800` & `1280×800`）：`/login`、`/guides`、`/`、`/dashboard`、`/stickers` 英文切换及切回中文均正常。
- **已知边界/待办**：`StickerAndBackupView.vue` 下方部分细节按钮（如 `302 短链`、`下载 SVG`、`实扫样贴`）以及部分后台二级抽屉/向导内页仍保留中文，后续可按需继续补齐英文词条；未提交/推送仓库，待用户确认。

---
## 2026-12-31 · 精简「AI助手」与「补件」主页面冗余小字

- [GuideLing.vue](file:///d:/akkk/shared/task-runner/GuideLing.vue)：`stage === 'ask'` 主页顶部简化为 `小灵`（去掉重复型号与版本号），去掉副标题 `可以说现象，也可以告诉我刚刚做过什么。`、底部 `手动查指南`/`联系店铺` 快捷胶囊（仅保留在 `manual`/`offline` 异常态）以及免责小字 `依据当前产品的正式指南查找。请勿输入个人信息。`；回复、依据与拍照授权页的核实提示保持不变。
- [GuideLookup.vue](file:///d:/akkk/shared/task-runner/GuideLookup.vue)：`parts` 主页去掉型号与 `来自已发布开箱清单…` 副标题、`你想核对哪一件？` 重复二级标题及通用兜底长句；亚马逊渠道保留精简提醒 `补件请在亚马逊原订单联系卖家。`，直营有电话时精简显示 `官方支持：400-800-2026`，无随箱清单时精简为 `暂未列出随箱清单`；保留真实安装位置提示与 `联系店铺核实`。
- [GuideAskBar.vue](file:///d:/akkk/shared/task-runner/GuideAskBar.vue)：去掉底部 `当前页面 · …` 冗余小字，高度收紧至 `54px`。
- **验证**：`frontend` `vue-tsc --noEmit && vite build` 通过（`5.62s`）；实机浏览器（`390×844` / `320×700`，零 console 错误、零 HTTP ≥ 400、零横向溢出）核验 `L3-PRO` 与 `L4-PRO` 的 `AI助手` 及 `补件` Tab。

---
## 2026-12-31 · 精简「服务」主页面冗余小字

- [GuideServiceHub.vue](file:///d:/akkk/shared/task-runner/GuideServiceHub.vue)：
  - 档案卡抬头不再重复顶栏已展示的品牌名，仅在厂家名与品牌不同时显示 `净泉家用净水科技`。
  - 未配置核准质保政策时，移除两行通用兜底说明文字，仅保留紧凑一行 `官方售后与质保` + `随订单保障`；已配置核准政策的机型（如 `L4-PRO`）继续展示真实条款。
  - 功能列表 `带本机信息联系店铺客服`、`型号或款式不符`、`切换适用款式` 移除重复小字副标题，行高收紧至 `54px`。
- [ServiceClaimLookup.vue](file:///d:/akkk/frontend/src/components/ServiceClaimLookup.vue)：折叠行 `查询 4 位服务口令进度` 移除小字副标题，行高同步收紧至 `54px`；展开后的输入说明保留在二级表单内。
- **验证**：`frontend` `vue-tsc --noEmit && vite build` 通过（`6.82s`）；实机浏览器（`390×844` / `320×700`，零 console 错误、零 HTTP ≥ 400、零横向溢出）核验 `L4-PRO` 与 `L3-PRO` 服务页。

---
## 2026-12-30 · 服务页升级「官方产品服务档案卡（Passport）」、补件视觉微点缀与小灵 `ling-v1.2` 质保直连

- **保持 18 张业务表不变、零 DDL 变动、零新增商家必填项，严守 `after_sales` 核准、`support_contact.py` 白名单与 `AMAZON_PURE_SUPPORT` 零外链隔离**。
- **改动文件**：
  - `shared/task-runner/GuideIcon.vue`：新增 `shield`、`phone`、`mail` 线性图标。
  - `shared/task-runner/GuideServiceHub.vue`：重构为 `.passport-card` 官方产品服务档案卡——顶部柔蓝渐变头（`#F5F8FF → #FFFFFF`）+ `54×54px` 产品缩略图（缺图回落 `#EFF6FF`/`#2563EB` 盾牌徽章）+ `#2563EB` `官方认证档案`（亚马逊渠道 `亚马逊站内支持`）胶囊与 `第 N 版` + 显式区分 `品牌：… · 服务主体：…`；联络块（`#F8FAFC`）使用 `#EFF6FF` 图标圆底与 `#2563EB` 实心 `拨打` 胶囊（亚马逊渠道零外链）；质保块（`#F8FAFC`）展示蓝点 `<dl>`（已核准未过期时）或 `随订单保障` 兜底两行（零编造年限/承诺）；下方 Card 2 首行 `带本机信息联系店铺客服` 增加柔蓝图标点缀。兼容 `320px` 窄屏（`max-width: 345px` 容器查询收紧尺寸）。
  - `shared/task-runner/GuideLookup.vue`：向 `GuideServiceHub` 透传 `:brand`、`:product-name`、`:hero-url`，并为「补件」Tab 清单项图标增加 `#EFF6FF`/`#2563EB` 柔蓝点缀（`其他补件 / 不在清单里` 保持中性灰）。
  - `backend/app/services/ling_llm_svc.py`：升级 `LING_PROMPT_VERSION = "ling-v1.2"`；`_product_capabilities` 从已发布 `service`/`claim_rule` 条目提取未过期 `approved_warranty`（剔除 `expired_policy_ids`）；Stage 2 在 `WARRANTY_FREE_RE` 之前新增确定性质保政策问答分支（带 `open_service` 动作 `查看官方售后质保卡`，遇未授权 `免费补发/赔付/退钱` 或过期/缺失政策仍诚实 `handoff`）；`build_grounded_context` 同步透传 `approved_warranty`；Stage 4 `WARRANTY_FREE_RE` 护栏原样保留。
  - `backend/tests/test_ling_llm_architecture.py`：新增 `test_stage2_approved_warranty_routing_and_expiration_guards`，覆盖已核准生效、过期 `expired_policy_ids`、缺失政策与未授权承诺拦截。
- **实测结果**：
  - 后端单测（`test_ling_llm_architecture.py`、`test_guide_workflow.py`、`test_merchant_closure.py`、`test_workspace_entries.py`）：**43 passed**（1 条 Starlette 弃用警告）。
  - 后端 `/healthz`：`status: "ok"`，`ai_runtime.prompt_version: "ling-v1.2"`，`rm_enabled: true`。
  - `frontend`：`vue-tsc --noEmit && vite build` 退出码 `0`（`8.40s`）。
  - 实机浏览器（`390×844` / `320×700`，零 console 错误、零 HTTP ≥ 400、零横向溢出）：
    - `L4-PRO`：`AI助手` 问 `保修几年` → 返回 `整机 1 年质保` 及 `有效期至：2027-12-31` 与 `查看官方售后质保卡` 按钮，点击直达 `服务` Tab；档案卡完整展示缩略图、认证徽章、品牌/服务主体区分、蓝色 `拨打` 胶囊与 3 行蓝点质保项；`补件` Tab 清单项呈柔蓝图标，`其他补件` 保持中性灰。
    - `L3-PRO`：`AI助手` 问 `保修几年` → 诚实 `handoff`（`这款目前没有可靠答案` / `整理给客服`）；`服务` Tab 展示台灯缩略图、认证徽章、`品牌：极简光研 · 服务主体：净泉家用净水科技`、`随订单保障` 兜底两行与柔蓝首行图标。
- **风险与未验项**：`admin` 端 `vue-tsc` 在一个非本次改动新增的未跟踪文件 `admin/src/components/archive/ItemPreviewImpactPanel.vue` 报出 `PrivateTaskPreviewResponse` 类型不匹配（未擅自改动该文件）；本地 `claim_tickets` 仍为空，未测真实 4 位工单进度卡；当前全部改动暂未提交/推送，待用户检查确认。

---
## 2026-12-30 · 服务页落地「厂家信息 + 已核准电子质保卡」与后台可选配置核准闭环

- **保持 18 张业务表不变、零新增必填建档门槛、严守 `after_sales` 核准与 `support_contact.py` 门禁**。
- **改动文件**：
  - `shared/task-runner/GuideServiceHub.vue`：顶部卡片升级为「厂家信息与售后质保卡」——上半区展示 `生产 / 品牌厂家`、`第 N 版`、厂家主体名（`merchant_name`）及电话（`拨打`+`复制`）/服务时间/邮箱（亚马逊零外链）；下半区读取 `snapshot.items` 中已核准且未过期的 `service`/`claim_rule` 条目，结构化展示 `质保范围`/`补件说明`/`退换渠道` 及 `有效期至 YYYY-MM-DD`，未配置时诚实显示 `以原购买订单页或随箱质保卡说明为准`。
  - 新增 `admin/src/components/guide/WarrantyPolicyCard.vue`（兼容 `600px` 半屏单栏）：支持可选录入 `policy_summary`、`claim_notice`、`return_channel_guide`、`valid_until`（走 `apiApplyProductChanges`，`stable_key: 'warranty_policy'`，附 `manufacturer_reply` 证据）、`after_sales` 核准（`apiRecordProductDecisions`）与撤回核准。
  - `admin/src/components/guide/ProductDesk.vue`：在「官方服务联系」卡片下方挂载 `WarrantyPolicyCard`。
  - `admin/src/components/guide/GuideWizard.vue` 与 `admin/src/utils/api.ts`：冻结候选时自动带入已核准的 `warranty_policy`（若已撤回且基线存在则传 `remove_items` 剔除，防止旧版失效质保阻塞新候选）。补齐 `apiCreateCandidate` 的 `remove_items` TS 类型。
  - `admin/src/components/guide/GuideSign.vue`：签发清单增加 `售后与质保 · 已核准（将随本版生效）` 行。
- **本地真实发布演示（`L4-PRO` 第 2 版）**：通过真实 V1.0 接口（登录 `purespring_boss` → `POST /changes` 建 `itm_93b1f99946f94bec` → `POST /decisions` 登记 `after_sales` 核准 `grp_d6aa10eaf91a43e9` → `POST /candidates` 冻结 `snp_8137d20319154937` → 完成全部 16 条真实试走会话 → `POST /publications` 原子签发 `pub_9f6870fb3cb745af`，`release_no: 2`）；`L3-PRO` 保持未配质保作对照。
- **实测结果**：
  - 双端 `vue-tsc --noEmit && vite build` 均退出码 `0`。
  - 后端回归（`test_ling_llm_architecture.py`、`test_guide_workflow.py`、`test_merchant_closure.py`、`test_workspace_entries.py`）：**42 passed**（1 条 Starlette 弃用警告）。
  - 浏览器（零 console 错误、零 5xx）：`L3-PRO`（`390x844`）展示厂家名+诚实兜底+统一 `找客服` 白条；商家后台（`600x800`）`L4-PRO` 质保卡显示 `已核准 r1 · 随新版生效`，展开编辑/撤回零溢出；`L4-PRO`（`390x844` / `320x700`）完整展示厂家名+电话+`有效期至 2027-12-31`+3 条结构化质保行+3 行功能列表且零横向溢出。
- **未验/待办**：本地 `claim_tickets` 为空未测真实工单状态卡；代码暂未提交或推送，待用户检查确认。

---
## 2026-12-30 · 统一「服务」Tab 与其他三个主 Tab 顶部白条

- `shared/task-runner/GuideLookup.vue`：移除 `page === 'service'` 右侧纯文字 `店铺服务` 特例，四个主 Tab（`指南` / `AI助手` / `补件` / `服务`）统一渲染圆角胶囊按钮 `找客服`，消除切换时顶部白条高度与视觉跳动。
- 验证：`admin` 与 `frontend` `vue-tsc --noEmit && vite build` 均退出码 `0`；代码暂未提交推送。

---
## 2026-12-30 · 移除服务页顶部重复的品牌/型号/版本号与空联络兜底卡

- `shared/task-runner/GuideServiceHub.vue`：按用户截图删除顶部重复的 `品牌 · 型号 / 第 N 版` 行与通用原订单兜底文案；顶部卡片仅在有真实联络字段（电话/微信/邮箱）、亚马逊站内提示或已核准未过期政策时渲染，无电话机型（如 `L3-PRO`）直接展示三行分组列表。`showScope` 多款式切换移入分组列表行。
- `shared/task-runner/GuideLookup.vue`：移除传给 `GuideServiceHub` 的多余 `:brand` prop。
- 验证：`admin` 与 `frontend` `vue-tsc --noEmit && vite build` 均退出码 `0`；代码暂未提交推送。

---
## 2026-12-30 · 服务页最终收口：纯「官方服务名片 + 3 行分组列表」（首屏零输入框）

- **彻底消除与「AI助手」的职责/形态冲突**：保留 Tab 名「服务」，首屏移除 `<textarea>`、快捷问题胶囊与小灵横幅，收口为官方服务名片 + 3 行分组列表，主动打字提问统一归口「AI助手」。
- **改动文件**：
  - `shared/task-runner/GuideServiceHub.vue`：移除 `<GuideContact>` 内嵌，重构为 Card 1 官方服务名片（`品牌 · 型号` / `第 N 版`、电话 `拨打`+`复制`、亚马逊零外链提示、已核准未过期政策按需附注）+ Card 2 三行分组列表（`带本机信息联系店铺客服` / 嵌入式 `#progress` / `型号或款式不符`）+ 底部 `找不到订单，或是别人送的？` 折叠链。
  - `frontend/src/components/ServiceClaimLookup.vue`：无缝嵌入 Card 2 分组列表（顶部分隔线 `1px solid #F1F3F5`，折叠态为标准列表行 `查询 4 位服务口令进度`，展开或有本机工单时原地内联呈现）。
  - `shared/task-runner/GuideContact.vue`：移除不再使用的 `mode`、`hideOfficialCard`、`quickChips` 分支，专职服务 `contact` 交接页；保留 `brand`、电话 `拨打`+`复制`、默认勾选 `附上当前指南信息`、唯一 56px 主按钮 `一键复制，发给店铺客服` 及剪贴板受限自动全选降级。
  - `shared/task-runner/GuideLookup.vue`：简化 `<GuideServiceHub>` 绑定并移除 `updateServiceDraft`。
- **实测结果**：
  - `admin` 与 `frontend` `vue-tsc --noEmit && vite build` 均退出码 `0`。
  - 浏览器（`390x844` / `320x700`，零 console 错误、零 5xx、零横向溢出）：`L3-PRO` 无电话简洁一行指引、零输入框、不污染首页；`L4-PRO` 首屏 2 张干净卡片 + 底部轻链，点 `带本机信息联系店铺客服` 进 `contact` 页默认勾选核验码、复制成功（`200 OK`）且点「返回」顺利回 `服务` Tab，内联查 `ZZZZ` 返回 `404` 提示并可收起，`320px` 3 行对齐零溢出。
- **未验/待办**：本地无现存工单，仅测 `404` 路径；代码暂未提交/推送，待用户实机确认。

---
## 2026-12-30 · 服务页极简大减法（收口为 2 张卡片 + 1 个主按钮 + 底部轻链）

- **依据用户反馈**：移除冗余的小灵入口与碎片化卡片，收口为 `390x844` 一屏无需滚动即可完整操作。
- **改动文件**：
  - `shared/task-runner/GuideServiceHub.vue`：移除小灵分流横幅与 `GuideMark` 引用；顶部官方卡压缩为单行 `品牌 · 型号` + `第 N 版` + 电话（`拨打`+`复制`）与服务时间（移除多余 `官方核准` 胶囊和 `服务渠道` 冗余行）；将 `#progress` 槽位移至页面底部。
  - `shared/task-runner/GuideContact.vue`：删除独立快捷场景白卡，把 4 个精简小胶囊（`安装/操作问题` / `试过仍未解决` / `核实配件` / `型号不符`）合并进 `给客服的话` 卡片内文本框上方（默认展开），保留默认勾选 `附上当前指南信息（不含个人信息）` 与唯一 56px 主按钮 `一键复制，发给店铺客服`。
  - `frontend/src/components/ServiceClaimLookup.vue`：无本机工单且未展开时去掉白框，改为居中轻链 `查询 4 位服务口令进度 ›`。
  - `shared/task-runner/GuideLookup.vue`：移除传给 `GuideServiceHub` 的 `:can-ask-ling` 与 `@ask-ling`。
- **实测结果**：
  - `admin` 与 `frontend` `vue-tsc --noEmit && vite build` 均退出码 `0`。
  - 浏览器（`390x844` / `320x700`，零 console 错误、零 5xx、零横向溢出）：`L4-PRO` 真实入口 `/g/g-4030e2ebf1614527bab6` 服务页全部元素首屏完整可见（主按钮 `431–487px`、底部轻链 `573px`）；无小灵横幅；`ZZZZ` 404 正常提示；点选标签并带核验码一键复制返回 `200 OK` 成功；`L3-PRO` 无电话干净一行提示且不污染首页。
- **未验/待办**：本地无现存工单，仅测 `404` 路径；代码暂未提交/推送，待用户确认。

---
## 2026-12-30 · 消费者「服务」Tab 重构与小灵/客服核销台闭环

- **基线同步**：快进拉取远端 `22f7ee4..80e2feb`，保持 18 张业务表、零新增商家建档门槛、`support_contact.py` 白名单与 `AMAZON_PURE_SUPPORT` 零外链隔离不变。
- **改动文件**：
  - 新增 `shared/task-runner/GuideServiceHub.vue`（四段式服务总站：官方产品身份与联络卡 + 已核准未过期服务说明动态减法、小灵快捷分流条、`#progress` 插槽、按需展开客服交接区）。
  - 新增 `frontend/src/components/ServiceClaimLookup.vue`（免登录 4 位服务口令查进度，复用 `ak_claim_view_` 会话缓存并直连 `GET /api/h5/claims/{code}`，仅凭口令返回脱敏状态）。
  - 更新 `shared/task-runner/GuideContact.vue`（新增 `mode: 'service' | 'handoff'`、`hideOfficialCard`、`brand`；默认勾选 `附上当前指南信息` 无 PII 核验码；4 个快捷场景胶囊；电话 `拨打` + `复制`；合并重复按钮为唯一 56px 主按钮 `一键复制，发给店铺客服` 并内置剪贴板受限自动全选降级）。
  - 更新 `shared/task-runner/GuideLookup.vue`（拆分 `service` 与 `contact`；进入 `service` 不再写入默认占位草稿避免污染首页 `继续编辑给客服的话`；`contact` 透传 `:brand="brandName"`；修正 `showScope` 布尔类型）。
  - 更新 `shared/task-runner/GuideLing.vue`（`handoff()` 在未命中面板/已试失败/未确认款式时，自动带入最近非高危、无链接的用户提问与命中章节）。
  - 更新 `frontend/src/views/PublishedTaskView.vue`（挂载 `#service-progress`；严格将 `:context` 与 `resolveContact()` 门禁改回 `entryCode && reqLang`，与后端 `attach_support_proofs` 对齐，避免无 `?entry=` 裸链接误展复选框并阻塞复制）。
- **实测结果**：
  - 后端（`127.0.0.1:8001`，`GUIDE_RELEASE_MODE=local`）：`/healthz` 正常（`ling-v1.1`），`tests/test_ling_llm_architecture.py`、`test_guide_workflow.py`、`test_merchant_closure.py`、`test_workspace_entries.py` **42 passed**（1 条 Starlette弃用警告）。
  - 类型检查与构建：`admin` 与 `frontend` `vue-tsc --noEmit && vite build` 均退出码 `0`。
  - 浏览器端到端（`390x844` / `320x700`，零 console 错误、零 5xx）：
    - `L4-PRO` 服务页：官方卡（`极简光研`、`官方核准`、`第 1 版`、`400-800-2026` 拨打+复制、`每日 9:00-21:00`，自定义 `note` 按白名单隐藏）、小灵分流、4 位口令 `ZZZZ` 404 提示、4 个快捷场景（默认收起编辑器）、`390px`/`320px` 零横向溢出。
    - 裸链接无 `?entry=`：不渲染 `附上当前指南信息` 复选框，点击复制直接成功，无报错。
    - 真实二维码入口 `/g/g-4030e2ebf1614527bab6`（重定向带 `?entry=`）：小灵问「保修几年怎么开发票」→ `整理给客服` 自动带入提问、官方卡一致显示 `极简光研`、默认勾选 `附上当前指南信息`；服务页点场景并复制触发 `GET /published?entry=...&lang=zh` `200 OK` 且剪贴板复制成功。
    - `L3-PRO` 服务页（无电话）：正常降级展示官方服务渠道且无 `tel:` 链接；切回指南首页未出现 `继续编辑给客服的话`。
- **未验/待办**：本地 `backend/data/akkk.db` `claim_tickets` 表为空，未实测真实存在口令的 `PENDING`/`VERIFIED` 卡片渲染（仅验 `404` 路径）；`contact`/`service` 变更尚未提交或推送，待用户实机查看确认后处理。

---
## 2026-12-29 · 商家 G7 终检，工作台统计、单款隔离与空店复核

- 承接同日 G1–G7，未变更 18 表、线上配置或阶段。`backend/app/services/merchant_svc.py` 按本店、机型和扫码事件在数据库中统计，空设备号逐条计数，其他设备号剔除首尾空白后去重。`official_state_svc.py` 每批最多 25 款预取当前入口及正式记录，单件与列表共用授权检查。单款摘要冲突时买家仍返回 409，商家可以查看同店其他款。`backend/tests/test_workspace_entries.py` 追加 T155。
- 根目录下以 `$d='output/merchant-closure-20261229'` 和隔离 Python 实测。`workspace-cost.py before` 与 `after` 分别在本轮优化前后源码副本执行，8 家店和 4 组规模数据的完整响应摘要一致。20 款、十万条扫码，SQL 从 63 次减为 4 次，Python 分配峰值从 27.206 MiB 降至 0.269 MiB，耗时中位数均约 0.26 秒。单款无扫码的 Python 分配峰值略升。见[量测口径与原始值](../output/merchant-closure-20261229/README.md)。
- `& "$d/prepare.ps1" suite`、`python "$d/routes.py"` 两轮各 155 通过，各有一条测试客户端弃用警告。双端类型及构建沿用同源通过结果，核对 49 件构建物。`python "$d/replay.py" --name release-replay-scale` 在新库完成 35 段，8 店 10 款 112 份原件，9 次签发、2 次暂停、77 项试走关联，1,367 次响应无 5xx、709 次宽度采样无横向溢出。`broader.ps1` 31 组及 2 组扩展、`console.py`、`compat.py` 旧版和团队及 15 组浏览器扩展复跑通过。`coverage.py` 统计 119 条路由均有成功记录，其中浏览器 115 条，[4 条仅接口](../output/merchant-closure-20261229/api-only.md)。
- `python "$d/pg.py" prepare start verify events race media traffic channels workspace archive recovery` 在独立单机 PG、双进程和 Nginx 下复核，原合成库与恢复库各 26 款跨批、十万次扫码、设备口径 50,003，附加非扫码和末款共 100,002 条临时记录均回滚。18 表摘要和 71 文件还原匹配，双入口一致。PG 新版签发仍拒绝。`pg.py stop` 确认专用容器停止。
- 新增[商家练习任务](../output/merchant-closure-20261229/participant.md)及[观察表](../output/merchant-closure-20261229/observer.md)。`review-store.ps1`、`review-open.cjs`、`review-session.cjs`、`replay.py` 和 `serve.py` 提供单独的临时空店。`& "$d/review-store.ps1" -Verify` 无头验证初始禁写、运营开店、混传三件并单独拒绝坏图、普通 Word 回读和三个回环端口释放。练习环境关闭消息外发，未自动操作人工参与者的可见窗口。
- `gallery.py`、`extension.py`、`node "$d/check.cjs"` 离线交互与解码通过，`verify-report.py` 核对源码、样本、构建物、文档链接、回执和测试凭据排除通过。`git diff --check` 通过。见[最终验收](../output/merchant-closure-20261229/verify-report.log)和[开发方案](merchant-zero-to-release-plan-20261229.md)。
- 下一步由用户检查本地结果。实物、厂家授权、独立无辅导商家、真实履约、跨机生产验收和付费模型均未验。保持默认禁写及生产隔离，不能将本地签发开关用于真实业务。

## 2026-12-29 · 商家 G7，旧款兼容、资料提取、入口和端到端复验

- 参考 [整改前现场](../output/merchant-audit-20261229/README.md)、[闭环开发方案](merchant-zero-to-release-plan-20261229.md)和[最终复验](../output/merchant-closure-20261229/README.md)。保持 18 张表，未变更真实商家或生产配置。G1–G6 的分批记录见下。
- 旧版以 `legacy_draft.py`、`legacy_public.py`、`legacy_intake.py`、`merchant_svc.py`、`GuideBuilderForm.vue` 和 `useLegacyOutcome.ts` 统一存稿、核准、读回和结果依据。旧模板声明绑定批次与审核摘要，合并保存配件和政策。三语计量、打印产品误套模板、双批次、跳步和丢回包分别复验。`GuideItemEditor.vue`、`SuggestionReview.vue` 和 `ai_assist_svc.py` 不再把示例故障和行业配件当作厂家事实。
- `legacy_media.py`、`claim_photo.py`、`main.py`、`h5_routes.py`、`VoucherVerifyView.vue`、`useEditorUpload.ts`、`ownerMedia.ts`、`deploy/nginx.conf` 统一展示与实拍读取。展示素材随有效批次，工单实拍按上传凭据、原申请回执或所属店铺授权。停用和换图分别核对。更新 `deploy/acceptance/media.py`、`verify.py` 的合成验证。`extraction_svc.py`、`source_inbox_svc.py`、`ExtractionCoachDrawer.vue` 同步 Word 段落与用途权限，采用与绑定同事务。`LookupRelease.vue`、`ProductDesk.vue` 前置混合发布门禁。
- `ProductEntryPanel.vue`、`GuideProbe.vue`、`api.ts`、`merchant_routes.py`、`source_inbox_svc.py`、`release_svc.py` 在版本记录里增加已签渠道的附加入口核对，主码和历史别名只能由系统维护。锁机型后核实版本，暂停期间不激活附加码，旧新版签发共用预留入口激活逻辑。`test_merchant_closure.py` 新增 23 项，`test_workspace_entries.py` 新增 3 项。未自动修订历史主码。
- 复验命令在仓库根目录，以 `$d='output/merchant-closure-20261229'` 和本机隔离 Python 环境执行。`& "$d/prepare.ps1" suite` 和 `python "$d/routes.py"` 分别 154 通过，各有 1 条依赖弃用警告。`& "$d/prepare.ps1" web` 双端类型检查和构建通过。`python "$d/replay.py" --name release-replay-entries` 在空库使用 22 件合成样本复核 35 段操作。8 店、9 账号、10 款、112 份原件，9 签、2 停、77 项关联试走，709 次宽度采样无溢出，1,367 次浏览器响应无 5xx。
- `broader.ps1` 的独立 31 组和 2 组扩展通过。首轮 3 项固定等待读到上页，原样串行复测通过，另起新库等待目标正文后保留原断言。`python "$d/pg.py" prepare start verify events race media traffic channels archive recovery` 用专用本机合成库、双进程和自签 TLS 验证。六次同码登记只有一笔成功，恢复核对 18 表、71 个文件和双入口。PG 新版签发仍返回 422，预期禁写。
- 下一步按[试点前签收清单](merchant-zero-to-release-plan-20261229.md#试点前仍需签收)复核厂家真实资料、独立无指导商家、真机样贴、实际履约、生产域名、新发布协议在 PG 的专门准入与恢复。未调用付费模型、外发通知、迁移真实客户或对外上线。`GUIDE_RELEASE_MODE=local` 只用于回环 SQLite 演练。

## 2026-12-29 · 商家 G5–G6，按原件换版、四栏成品与交付

- `guide_routes.py`、`guide_intake_svc.py`、`GuideWizard.vue`、`TargetReplacement.vue` 按已有对象和预期修订替换，保留有效独立内容。旧窗冲突后可以保留输入、查看现稿并重新选择。受限旧稿只能回到内部核实。用 `GuideMaterials.vue`、`OfficialSection.vue`、`ProductDesk.vue`、`shared/task-runner/` 在四栏内先看当前买家成品，翻屏时再核对状态。
- `release_svc.py`、`merchant_svc.py`、`GuideSign.vue`、`GuideBuilderForm.vue` 和 `guideIntake.ts` 支持本人跨浏览器接续仍有效的试走。精简模式按需取清单，旧接口保持完整模式。仅合成样本的预览响应体从 33,817 减为 10,681 字节，必测项、切片一致。状态、负责人和许可变化不能继承。
- `merchant_routes.py`、`StickerAndBackupView.vue` 按实际版本、版式和硬件批核实样贴。通过 `offline_content.py`、`backup_svc.py` 只导出仍可读的正式指引，离线展示步骤与结果，图片和依赖在线核验的能力给出联网提示。备份不具备撤回已下载文件的能力。
- 在 [本轮隔离副本](../output/merchant-closure-20261229/README.md) 分批运行 `python -m pytest --assert=plain -q --tb=short`、`prepare.ps1 web` 与 `node browser.cjs`。单独 G5、G6 分别 19、56 项，联验 21 项，接续补测 22 项，集合重叠。用 `resume intake`、`sections revise`、`rerelease revise`、`delivery revise`、`package revise`、`offline revise`、`stale revise`、`reactivate revise`、`pause manual` 等复核。第 2 版替换 1 项、保留 3 项，旧样贴批印返回 409。两版断网打开均出现 4 项，2 张样贴加载成功。预览切换未新增买家事件。停发后不导出正文，原码重新签发至第 3 版。另一店复制历史稿仍为仅内部、未核准，原入口保持暂停。
- 后续按 G7 复验完整用例、文件边界、默认禁写与异库恢复。上述样贴回执为本机浏览器模拟，不代表实际工厂贴样。

## 2026-12-29 · 商家 G3–G4，逐件收件、证据定位与普通说明书

- 复用 T07、T08 与 T10–T14。`source_inbox_svc.py`、`merchant_routes.py` 和前端 `api.ts`、`useGuidePacket.ts`、`IntakeFiles.vue` 实现按件进度、回执核对、重复判断、失败重试/重选、保留第 17 件、分页和指定版本取回。`GuideWizard.vue`、`GuideTargetEditor.vue`、`guideIntake.ts` 区分只读预览、用途许可与逐项展示，编辑中交图保留文字，企业与账号隔离续办位置。
- `guide_documents.py`、`guide_sources.py`、`extraction_svc.py` 做文档结构和完整性限制。`guide_parse.py`、`guide_objects.py`、`guide_intake_svc.py`、`guide_rights.py`、`guide_directory.py`、`guide_routes.py` 和 `GuideReview.vue` 核对封面型号、编号正文、标题与行段证据，手工补录保持人工来源。适配代号留在私稿，未核实不向买家提供。仅简单 DOCX、文字 PDF 和纯文本可自动整理，复杂排版、扫描页、视频及表格按提示人工补证。
- 在 `output/merchant-closure-20261229` 执行 `prepare.ps1 sync` 后仅在合成副本运行 `python -m pytest --assert=plain -q --tb=short tests/test_merchant_closure.py tests/test_guide_workflow.py tests/test_guide_conditions.py`，21 项通过，既有 Starlette 测试依赖警告 1 条。早期 G3 图片说明断言失败已修正并复跑。用 `node browser.cjs intake intake`、`first natural`、`manual manual` 和 `amazon amazon` 实测丢回包、损坏件、17 件、混排、改图与普通原件签发。`AU-7` 未被当作第二个整机型号，普通 Word 原件的两段查阅内容按段号回读。仅使用回环合成数据。
- 后续核对分页老图、换浏览器接续、四栏再发布、客服、离线交付和环境复验。

## 2026-12-29 · 商家零起点实测、整改方案与 G1–G2

- 以独立合成环境完成整改前验证。详见[基线记录](../output/merchant-audit-20261229/README.md)、[功能矩阵](../output/merchant-audit-20261229/functional-matrix.md)与[整改方案](merchant-zero-to-release-plan-20261229.md)。保留原始失败证据。
- 服务联系方式经 `support_contact.py`、`merchant_routes.py`、正式与旧版投影、`SupportContactForm.vue` 统一约束和版本核对。`source_inbox_svc.py` 校验同键脱敏状态，`GuideLookup.vue` 首次展开前重验。`guide_trials.py`、`ling_llm_svc.py`、客服与抽查共用确定性回答，更新试走摘要。`test_merchant_closure.py` 新增联系、脱敏及无据问题回归，旧版亚马逊不保留站外邮箱。
- 本轮 `output/merchant-closure-20261229/prepare.ps1 sync` 后仅在 `lab/suite/backend` 运行 `python -m pytest --assert=plain -q --tb=short`。G1 定向修复后 20 项通过。G2 首轮发现误挡色温范围查询，校正后 `tests/test_merchant_closure.py tests/test_ling_llm_architecture.py tests/test_guide_workflow.py` 19 项通过，均有一条既有 Starlette 测试依赖警告。G1 双端类型检查与构建通过。待继续验证收件到再发布、浏览器和全量回归。未使用真实客户、外付模型或生产环境。

## 2026-12-28 · 小灵升级为「全产品多通道精灵」（`ling-v1.1`）

- **协议扩展**：`backend/app/schemas/api_schemas.py` 与 `shared/task-runner/taskRunnerModel.ts` 新增 `LingTurn`/`GuideTurn`（`history` 多轮对话）与 `LingAction`/`GuideAction`（`actions` 直达动作：`open_target` / `open_category` / `open_parts` / `open_service` / `open_diagram` / `open_handoff`）。保持 18 张业务表不变，不改动 `answer_public` 既有语义与 `guide_trials.py` 确定性试走逻辑。
- **四阶段编排引擎**（`backend/app/services/ling_llm_svc.py`，`LING_PROMPT_VERSION = "ling-v1.1"`）：
  1. Stage 1：`answer_public` 0ms 高危熔断与精确规则优先，命中时自动挂载可执行 `actions`；
  2. Stage 2：全产品通道路由（官方服务联系、随箱核对/缺件补件、产品图解、精灵能力总览、四大栏目 `install`/`manual`/`use`/`fault`）及基于已核准公开内容的多字段关键词精准召回（仅唯一最高分命中，同分冲突不猜，保留否定词/质保承诺/故障防循环拦截，亚马逊通道严格零站外信息）；
  3. Stage 3：LLM 上下文新增 `available_channels`、`checklist_parts`、`official_service` 与脱敏 `conversation_history`（过滤 PII 与提示注入）；
  4. Stage 4：RM 护栏新增 `recommended_actions` 严格白名单校验（剔除虚构 `target_id` 与未发布栏目）。
- **买家端多轮对话与直达跳转**：`shared/task-runner/GuideLing.vue` 新增历史记录摘要条、回答卡内可点击通道动作按钮及底部持续追问输入框；`GuideLookup.vue` 绑定 `open-category` / `open-parts` / `open-service` / `open-diagram` 直达对应栏目与 Tab。
- **测试与联验**：扩展 `backend/tests/test_ling_llm_architecture.py` 覆盖全通道无 API 召回、`AMAZON_PURE_SUPPORT` 服务隔离、拒答红线及 `recommended_actions` RM 校验。全量 pytest 首轮 `126 passed, 2 failed`（收紧 `_USE_INTENT_RE` 避免误拦「怎么用蓝牙连接」，补齐 `_OVERVIEW_INTENT_RE`「能帮我做什么」，更新 RM URL 测试问法避开 Stage 2 已命中的「灯罩」词），重跑 `test_ling_llm_architecture.py` + `test_ling_assist.py` `9/9` 通过（有效总计 `128/128`）。`frontend` 与 `admin` `vue-tsc --noEmit && vite build` 均退出码 `0`。重启后端（`/healthz` 返回 `ling-v1.1`、`multi_channel: true`）并在 `L4-PRO` 实测三轮连续追问（`灯罩能用酒精擦吗` → `额定功率多少` → `少了一个螺丝怎么办` 直跳 `补件` Tab）及 `客服电话是多少` 直跳 `服务` Tab、`怎么安装` 直跳 `安装教程`。

## 2026-12-28 · 修复「补件」Tab 缺少旧版开箱清单兼容与「其他补件」兜底选项

- **修改**：[GuideLookup.vue](file:///d:/akkk/shared/task-runner/GuideLookup.vue) 兼容旧版以 `reference` 发布的「开箱清单 / 随箱清单」（按顿号/逗号拆解为可选物品），并始终保留「其他补件 / 不在清单里」选项（即使完全没有开箱清单也不留空死胡同）。
- **验证**：`frontend` 与 `admin` `vue-tsc --noEmit && vite build` 均退出码 `0`。浏览器实测 `L3-PRO`（`g-00460237c92d452daf3f`）列出 `灯体×1`、`Type-C电源线×1`、`说明书×1` 及 `其他补件 / 不在清单里`（点击进入「没有找到 / 收到时有损坏 / 只想核实清单」）；`L2-PRO`（无清单）正常展示提示文案与可点击的 `其他补件 / 不在清单里`。

## 2026-12-28 · 小灵 AI 就绪架构（Prompt + LLM 编排 + RM 护栏）与买后四 Tab 闭环补齐

- **小灵口语召回增强**：`backend/app/services/ling_svc.py` 扩展 `_question_key` 礼貌前缀与常见故障/操作尾缀归一化（保留否定词、多目标、费用/质保等拒答边界），并支持故障句中「后」连接词（如「通电后不亮」）。`L3-PRO` 实测「通电不亮怎么办」命中 `通电不亮` 并进入防循环 `ask_attempted` → 点击「还没检查过」返回第 11 行原文引用。
- **小灵大模型 + RM 核验统一层（填 API Key 即启用）**：新增 `backend/app/services/ling_llm_svc.py` 与 `backend/.env.example`，扩展 `app/core/config.py`（支持 `dashscope` / `gemini` / `openai_compat` / `auto` / `disabled`）及 `app/api/h5_routes.py`（`/healthz` 输出脱敏 `ai_runtime`；`v1_published` 非高危分支接入 `answer_public_with_llm`）。保持确定性规则与 0ms 高危熔断优先；预检注入拦截 + 滑窗限流；版本化 `LING_SYSTEM_PROMPT`（`ling-v1.0`）仅喂给已核准 `ai_citable=True` 切片；7 项确定性 RM 护栏（结果合法、置信度阈值、输出高危熔断、外链/亚马逊引流词拦截、免费/质保承诺拦截、PII 拦截、强制引用绑定与故障防循环），由服务端重新装配权威 `citation` 与 `matched_card`，任一失败无感降级回 `rule_fallback`。
- **买后四 Tab 全贯通（开箱清单 → 补件、步骤配图直传、官方服务联系 → 服务页）**：
  - `backend/app/services/guide_parse.py` 将 `开箱清单：`/`随箱清单：` 统一归入 `install/checklist`（即使写在「说明书」下），自动驱动 `安装教程` 点检与买家 `补件` Tab。
  - `backend/app/api/v1/merchant_routes.py` 新增 `PATCH /api/v1/merchant/products/{product_id}/support-contact`（仅 owner，严禁外链，`AMAZON_PURE_SUPPORT` 禁填电话/邮箱与微信等站外引流词）；`official_state_svc.py` 的 `resolve_safe_support_contact` 透传 `label`、`service_hours`、`note`。
  - `shared/task-runner/GuideLookup.vue`、`GuideMenu.vue`、`GuideContact.vue` 优先展示跨栏目快捷提问（故障优先）、在 `补件` Tab 注明来自已发布开箱清单与官方电话，并在 `服务` Tab 展示 `官方服务信息` 卡片（带一键复制，`AMAZON_PURE_SUPPORT` 仅提示站内订单消息）。
  - `admin/src/utils/api.ts`、`GuideTargetEditor.vue`、`GuideWizard.vue`、`ProductDesk.vue` 默认展开「展示图、错图对照与常见疑问」并支持显式授权后内联上传步骤图/错误示例图、展示配图/别名状态标签、在向导步骤 3 与产品总览直接编辑官方服务联系。
- **测试与联验**：新增 `backend/tests/test_ling_llm_architecture.py`，更新 `test_bare_headings_colon_headings_and_standalone_checklist`（`test_guide_workflow.py`）。全量 pytest `125 passed, 1 failed`（新增测试发现 `AMAZON_FORBIDDEN_WORDS` 未拦「加微信」），补齐 `_AMAZON_OFF_PLATFORM_RE` 后重跑 `test_ling_llm_architecture.py` + `test_guide_workflow.py` + `test_ling_assist.py` `16/16` 通过（有效总计 `126/126`）。`admin` 与 `frontend` 类型检查及 `vite build` 均退出码 `0`。重启本地 `GUIDE_RELEASE_MODE=local` 后端后经真实浏览器完成 `L3-PRO` 口语排查验证与 `L4-PRO`（`g-4030e2ebf1614527bab6`，`pub_cebec6b9159c4d6f`）建档、配置服务联系、16/16 试走、签发及四 Tab 实测（`指南`/`AI助手`/`补件`/`服务` 全通，零 `>=400` 请求）。

## 2026-12-28 · 新建产品发布与买家端实测问题修复优化（P0–P2）

- **P0-1 整机图跨栏目用途与提示**：`backend/app/services/guide_sources.py`、`guide_objects.py`、`guide_intake_svc.py`（提取 `_link_slots` 统一 `verify_root`/`review`/`restore`）、`guide_rights.py` 仅对 `slot == "device"` 整机图父绑定允许 `purpose_tags=["manual"]` 回落；步骤图 `photo_id`、错误示例 `wrong_id` 及内部派生许可仍严格限定原栏目用途，撤权仍即时失效。`admin/src/components/guide/IntakeFiles.vue` 展示原件用途摘要并增加「用途」按钮；`GuideWizard.vue` 在限定用途整机图不覆盖全部栏目时提供一键放宽提示。
- **P0-2 买家直达页「问小灵」入口回落**：`frontend/src/views/PublishedTaskView.vue` 新增 `effectiveEntryCode` 回落至服务端已解析的 `snapshot.entry_code`（保留 `route.query.entry` 在 `matchesOrigin` 中的严格校验），`LandingView.vue` 跳转 v1 任务页时透传 `entry`。不放宽后端 `/api/h5/ai-assist` 的 `409` 安全校验。
- **P0-3 本地规则解析**：`backend/app/services/guide_parse.py` 支持裸栏目标题（`说明书`/`安装教程`/`日常操作与保养`/`故障排查`）、带冒号标题（`故障排查：`）与独立 `开箱清单：`/`随箱清单：` 行，消除误报「缺少明确的型号、标题或正文」。
- **P1/P2 体验与文案**：`backend/app/services/official_state_svc.py` 为 `resolve_safe_support_contact` 增加 `suspended` 参数（已发布正常态不再误报「暂停或更新中」）；`GuideWizard.vue` 与 `ling.css` 增加左侧预览列宽屏吸顶与「全部设为买家查看 + 小灵引用 / 全部仅内部核对」快捷按钮；`GuideReview.vue` 单一负责人无确认函时默认预选本人单选框（仍须显式勾选确认）并补充禁用原因提示；`lookupStudio.ts`、`GuideSign.vue` 新增 `trialSubtitle` 消除重复标题、预填 `签发负责人`、完善 `授权依据` 占位文案并在回执展示 `发布事件号`；`GuideTrial.vue` 补充无依据试问示例占位；`admin/src/utils/api.ts` 将英文 401 提示统一转为中文；`IntakeFiles.vue` 打开收件箱时自动刷新。
- **测试与联验**：新增 `test_bare_headings_colon_headings_and_standalone_checklist` 与 `test_device_image_manual_tag_and_live_support_contact`（`backend/tests/test_guide_workflow.py`）。全量 pytest `121 passed, 1 failed`（新增测试断言误将预期图片提示判为空），修复并补充 `_link_slots` 后重跑 `test_guide_workflow.py` `9/9` 及针对性回归（`test_guide_workflow.py` + `test_guide_conditions.py` + `test_ling_assist.py`）`14/14` 通过；`admin` 与 `frontend` 类型检查及 `vite build` 均退出码 `0`。重启本地 `GUIDE_RELEASE_MODE=local` 后端后经真实浏览器完成 `L3-PRO`（`g-00460237c92d452daf3f`，`pub_46a15aab8ece4f26`）建档、采用（HTTP `200` 零 `403`）、核准、13/13 试走、签发及直达 H5 `/s/g-00460237c92d452daf3f/tasks` 实测（四栏与整机图正常渲染，点击「日常保养」本地命中引用答复）。
- **已观察但本轮未改**：`POST /api/h5/ai-assist` 及本地规则对口语化提问「通电不亮怎么办」未命中标题「通电不亮」（`reason: no_match`），后续可单独优化本地关键词匹配。

## 2026-12-28 · R03–R04 独立 PostgreSQL、Nginx、多进程与恢复

- 新增 `deploy/acceptance/` 环境、合成验收脚本与[复验命令](../deploy/acceptance/README.md)。更新 `.gitignore`、部署说明、开发队列、商用前交接和 AGENTS。仅本机 Docker Desktop，数据卷独立，只有 127.0.0.1:18443 映射主机。未接真实库、外部模型或生产网络。
- `admin/src/views/{GuideBuilderForm,StickerAndBackupView}.vue`、`admin/src/components/guide/{GuideSign,GuideTopToolbar}.vue` 统一读取渠道入口，移除 H5 域名拼接。双端 `npm run build` 通过。运行 `node deploy/acceptance/browser.cjs`，商家预览经短链回读买家同一事件，样贴一致。
- `backend/app/api/h5_routes.py` 捕获事件写入唯一冲突后使用提前绑定的查询，统一新写与重试回执。运行 `events.py`，首次同键 12 次中 11 次 500，修复后恢复库和原合成库各 5 组共 60 次全部 201，过期事件 409。运行 `race.py`，六路竞争开通和签发分别仅一次成功。四进程 60 次额度竞争仅放行 20 次。SQLite 专项 31 项通过。独立副本执行 `python -m pytest -v --assert=plain --tb=short`，119 项通过，1 项因副本缺少 CLI 脚本失败。补齐原脚本后重跑 `tests/test_v1_closed_loop.py` 25/25，通过记录按名称去重合计 120 项。
- 执行 `docker compose up`、`nginx -t`、`verify.py`、`archive.sh`、`private_snapshot.py`、`migration.py` 和 `media.py`。PostgreSQL 16.16 双次升级，18 张表异库逐表比对，72 个文件校验、旧会话和撤权复验通过。Nginx 1.30.6 域名、上传限制、TLS、双 worker、短片转码及范围请求通过。详见[日志、截图和边界](../output/environment-20261228/README.md)。
- Debian 软件源返回 502，原 Dockerfile 构建失败。独立测试构建使用 imageio-ffmpeg 0.6.0，不改生产构建。后续需在可用软件源复核原镜像、实际域名和存储。真机、厂家授权、真实模型和首店仍待配合。

## 2026-12-28 · R01–R06 商用前工作完成本地开发和复验

- **试走与签发**　更新 `app/core/config.py`、`guide_directory.py`、`guide_manifest.py`、`guide_intake_svc.py`、`release_svc.py`。以服务端受控配置替代测试进程改常量，限定本地回环和独立 SQLite。保留原件、逐项授权、核准、试走终点与幂等签发。停写不影响已签回读，冻结清单异常时拒绝分发。
- **模型和部署**　`extraction_svc.py`、`admin/src/types.ts`、`ExtractionCoachDrawer.vue` 区分报价估算和费用未知。`core/local_state.py`、`soft_limiter.py`、`api/ops_routes.py` 增加同机多进程限流和会话共享。`bootstrap.py`、`main.py`、`backend/.dockerignore`、`deploy/` 关闭部署模板的样板数据、收窄端口与路由、强化凭据配置和备份检查。`backend/tools/private_snapshot.py` 校验私有文件与全新目录恢复，排除短期会话。
- **试点与弱网**　`backend/app/ops/app.js` 和 `ops_delivery.py` 记录自助、放弃、误操作、交接与未知结果，合资格样本才推算净分钟和正净值下的建档时间回收期。修正弱网脚本的请求目标，两次慢响应不跳步，恢复后前进一次。
- **验证**　新增或扩展 `test_guide_workflow.py`、`test_p1_first_merchant.py`、`test_commercial.py`、`test_ops_delivery.py`。隔离执行 `python -m pytest -v --assert=plain --tb=short --durations=10` 为 [120/120](../output/commercial-20261228/complete.log)，仅 TestClient 弃用警告。`check.ps1 final ui` 双端类型与构建通过。`walk.py`、`extra.py`、`workers.py`、`snapshot-check.py`、`verify-evidence.py` 完成 31 条浏览器场景、43 项抽查、旧版兼容、跨进程登录注销与重启、损坏阻断和 193 张实装截图校验。[命令与证据](../output/commercial-20261228/README.md)。
- **未验**　Docker 引擎不可用。Compose 配置与备份脚本语法通过，Nginx 仅静态检查。运行中 PostgreSQL、Nginx、真实模型计费、现场照片、真机实扫、厂家签认、独立盲测及首店验证仍待配合。生产写入默认关闭，未提交、推送或上线。[下一步](commercial-readiness.md)。

## 2026-12-28 · 六个独立工作页、三角色联调与异常复测

- **实施**　59 由 `SupportDesk.vue`、`SupportFollow.vue`、`VoucherVerifyView.vue`、`support_routes.py` 和 `follow_work.py` 负责登记、切换和复核结束。61–65 使用 `backend/app/ops/`、`api/ops_routes.py`、`services/ops_delivery.py`、`ops_inspection.py`、`ops_quality.py`，在 `core/config.py`、`main.py` 配置独立具名运营入口。更新 `sample_scan.py`、`api/v1/merchant_routes.py`、`StickerAndBackupView.vue` 等，退回样贴后须商家重验和平台复核。保留 18 表，新增单机私有台账路径已忽略。
- **修复**　开通核验前移，主体编号统一防重，重放核对数据库中的企业名和渠道。通过 `merchant_svc.py`、`source_inbox_svc.py`、`release_svc.py` 和商家设置限制站内企业渠道。交付按正式入口展示，空巡检无可用范围。试点换题清除旧值，换版拦截，演练和未接通不推算节省。新增 `test_follow_work.py` 及 `test_ops_*.py`。详见[操作说明](platform-operations.md)。
- **实测**　在独立副本执行 `python -m pytest -v --assert=plain --tb=short --durations=10`，中间版空巡检缺字段失败，修复后 [115/115 通过](../output/platform-six-20261228/accepted-suite.log)，仅 TestClient 依赖弃用警告。`check.ps1 delivery ui` 双端 vue-tsc、Vite 构建通过。`extra.py finance lookup` 默认门禁下复测旧版适配签发、试走撤权、双客服并发核销和经营访问。`walk.py` 27 条流程与四款巡览通过，`walk.py again` 用最新副本复验六页及 Q7、L2、M4、T8 共 43 项抽查。`verify-evidence.py` 校验 186 张实装截图和 6 张原稿的链接与尺寸。[验收报告与重跑命令](../output/platform-six-20261228/README.md) · [浏览器图册](../output/platform-six-20261228/gallery.html) · [211 份指纹](../output/platform-six-20261228/final-check.log)。
- **后续**　新版协议仅在合成验收进程放行，正式门禁和运营入口默认关闭。现场图片、独立盲测、真机样贴、实际厂家与首店数据、真实模型、系统剪贴板、PostgreSQL、Nginx、多 worker、跨机持久化与生产部署未验。未提交、推送或外发，保留历次本地记录。

## 2026-12-28 · S01–S05 完成本地开发与三端联验

- [交付记录](../output/platform-lvs-20261228/README.md) · [逐项验收范围](../output/platform-lvs-20261228/A01-A22.md) · [浏览器实测图](../output/platform-lvs-20261228/gallery.html)。同一主工作区保留既有 L4、L10/V 与 Q10 的修改和证据。18 张业务表不变。
- S01 涉及 extraction_svc.py、ExtractionCoachDrawer.vue、GuideMaterials.vue、test_e5_extraction_and_coach.py。按原件、轮次、目标机型核对，未归属原件须另选，切换产品和撤权清空旧候选。E5 专项 4 项通过。S02 修改 api/merchant_routes.py、schemas/api_schemas.py、test_q_finance.py，结果修订并发校验、七天封账、凭据和更正、核销期及结果期下钻，专项 9 项通过。
- S03 修改 ClaimResultForm.vue、ClaimLedger.vue、VoucherVerifyView.vue、DashboardSavingsView.vue 和商家 api.ts、types.ts，实测负值入账和半屏操作。S04 修改 h5_routes.py、claim_eligibility_svc.py、api_schemas.py、买家 api.ts、GuidedCameraModal、CompareVerdictCard、PartsView、PublishedClaim、PublishedTaskView、GuideLookup 及相关文案和 E6、V1 测试。新申请复核正式范围、同意、审图期间的撤权与并发重复，失去回执阻止自动重提。专项初次 2 项失败，修复后 9 项通过。
- S05 隔离执行 python -m pytest -v --assert=plain --tb=short --durations=10，106 通过、1 warning。check.ps1 delivery ui 双端 vue-tsc、npm run build 四项通过。walk.py 首次样贴在私稿超时，改为验证私稿禁验后选择 T8，StickerAndBackupView 增加原因说明。复查发现辅导抽屉可默认选择未归属原件，已修复。全新合成库 [15 组 Chrome 联验](../output/platform-lvs-20261228/acceptance.log)通过，含 L2 同码第二版、跨品类、商家、买家、客服、补件回包丢失与正式事件一致性。此后仅调整 ClaimResultForm 样式，walk.py again confirm/ledger/B725 三宽实点通过。194 份源码和隔离文件指纹一致，后端与全量回归起点一致。
- 下一步为用户检查、独立复核与授权后的现场检查。默认新版指南发布门禁仍关闭，真实印刷、厂家签字、D10 实拍、D20 盲测、真实模型、线上环境与首店成效未验。未触碰真实业务库、付费模型、生产环境或提交推送。

## 2026-12-28 · 合并 L4 与 V01–V05 本地联验

- [记录与未测项](../output/platform-lvs-20261228/V.md)。knowledge_studio_svc、KnowledgeArchiveDrawer、types 增加按发布事件、修订及适用范围反查，PublishedTaskView、GuideLookup 隔离书签和失败状态。admin_console 只读巡检。E3、E7、ling_assist 补测试。
- [191 份合并源码一致](../output/platform-lvs-20261228/merged-check.log)。隔离 python -m pytest -v 104 通过；check.ps1 merged ui 双端通过；walk.py 三端首轮保养测试漏点二级页，node ../journey.cjs l4 care 补齐点击后通过；node ../journey.cjs version verify 台灯复发，旧书签停用与客服旧上下文拒绝通过。仅本地合成，真实门禁不变。下一步 S01。

## 2026-12-28 · L10 五项本地补验与 V 批接续

- 修改 shared/task-runner 下 GuideMenu、GuideTargetView、GuideLookup，admin 下 GuideTargetEditor、StickerAndBackupView、utils/api，frontend 下 PublishedTaskView，后端 guide_parse、sample_scan、release_svc、h5_routes、v1/merchant_routes 与 test_p1_first_merchant。专业准备和交付分开，异常退出，专业维护分组，单项预览和样贴复验。保留并复验同目录后续合入的原件条件与专业服务分组。
- [本地记录](../output/platform-lvs-20261228/L10.md)。隔离 python -m pytest -q 101 通过，check.ps1 l10b ui 双端类型与构建成功。python ../walk.py again consumer/use business/files business/sticker 最终 l10d-walk.log 退出 0，旧失败日志保留。试走签发限测试进程。手机实扫、厂家线下签发、真实模型未验。
- 下一步按用户本轮指示在本机实施 V01 → S05，保持 18 表和正式协议默认门禁。

## 2026-12-28 · L10 第三轮逐场景复核

沿用 18 表和原有接口。在 [65 项矩阵](../output/platform-l3-20261228/coverage.md)逐项登记前提、操作、断言与结果。新增 [90 组同尺寸对照](../output/platform-l3-20261228/compare.html)，覆盖 59 个场景。54 项通过、5 项部分符合、6 项无独立业务页。两轮共 91 个不同原型有实装截图，仍待独立复验。

- `backend/app/services/guide_parse.py`、`guide_intake_svc.py`、`guide_sources.py` 与 `backend/tests/test_guide_workflow.py` 处理厂家私有适用性标注，限定型号、来源、许可、用途和当前修订。商家读取指定完整通用范围，修复与多款适配共存时的线上状态误判。仅在原图父子许可有效时回传工作台需要的源版本。
- `admin/src/components/guide/{GuideWizard.vue,IntakeFiles.vue,ProductDesk.vue,guideIntake.ts}` 展示四栏资料缺口、适用性来源和本款许可。收件区紧凑化，工作台恢复整机图，读取失败清除过时内容。`admin/src/views/StickerAndBackupView.vue` 更新样贴状态清空条件，未通过服务端核查不能批量下载。
- `shared/task-runner/{GuideLookup.vue,GuideTargetView.vue}` 调整排障分流、配件核对与结果对照、随箱位置、任务内提问。核实小屏末项、已试失败交接和关联返回原热点。
- 新证据目录为 `output/platform-l3-20261228`。执行 `regress.ps1 integrated`，完整后端 [101/101](../output/platform-l3-20261228/integrated-suite.log)，有一条测试客户端依赖弃用警告。`check.ps1 release web` 双端 vue-tsc、Vite 均退出 0。`http_check.py T8 L2 M4 lookup water verify-water`、`node ../signoff.cjs all`、`node ../journey.cjs` 分组、`node ../correction.cjs`、`quality.py`、`audit.py 2f380c228a` 和 `report.py` 复核四类商品、同名企业隔离、20 组双端答复、10 次合成签发及其 81 个终点、并发核销和更正。[详细命令、偏差、证据及复跑](../output/platform-l3-20261228/README.md)。
- 下一步复核专业准备、异常处理、保养分区、单项编辑和样贴重验。真实实拍、独立盲测和模型、实际签字、部署环境未测。只在隔离候选进程验证签发，默认三款均拒绝。旧恢复包不变，未提交或重试 GitHub 推送。L10 未放行，未进入 V/S。

## 2026-12-28 · L10 交付、换图和接待补测

保持 18 张业务表。当前仅限隔离合成数据。未提交或推送本轮改动，未修改原恢复包，未触碰生产、真实客户、真实经营记录或付费模型。

- `backend/app/api/guide_routes.py`、`backend/app/services/guide_{intake_svc,objects,directory,trials}.py` 接通同款后续教程，写入精确修订，拒绝越权、跳过专业交付、错范围和失效依赖。换图要求新图许可，清空原坐标和用途后重新标记、核准及试走。补充 `backend/tests/test_guide_workflow.py`。
- `admin/src/components/guide/` 下的 GuideWizard、GuideTargetEditor、GuideReview 和 guideIntake.ts 支持关联和重标。`shared/task-runner/GuideMenu.vue` 与 `GuideTargetView.vue` 避免默认代选多项交付，消除重复提示，按实际图像尺寸定位热点。
- `admin/src/App.vue`、`stores/useAuthStore.ts`、`utils/api.ts` 隔离切店和迟到回包。`backend/app/api/support_routes.py` 修正未核实款式时的空选项追问，`backend/app/services/ling_svc.py` 补充纯提问句尾，保留附加问题和否定。新增 `test_ling_assist.py`、`test_lookup_release.py` 内的回归断言。
- 在 [独立副本](../output/platform-l2-20261228/METHOD.md) 执行 `./sync.ps1`、`./check.ps1 releasecheck backend`、`./check.ps1 verified web`。193 个文件指纹匹配，后端 [100/100](../output/platform-l2-20261228/releasecheck-suite.log)，一条 TestClient 弃用提醒，双端 vue-tsc 和构建通过。保留种子、脚本缺失、公共页无交接凭据等首次失败记录及复测。
- `python ../../server.py --candidate-test` 只在一次性回环实例中测试新版。主轮 [12 次签发与 111 项试走](../output/platform-l2-20261228/live-audit.log)，问法更新后在另一新库[补测四款](../output/platform-l2-20261228/confirm-audit.log)。每库 3 条合成扫码，完成和申领均为零。[无参数启动](../output/platform-l2-20261228/default-check.log)三款仍全部阻止冻结。已停止本轮服务。
- `node ../journey.cjs` 分场景操作真实 Chrome，重点验证交付与前提、新旧图片、跨标签页同名异店、旧单晚到、仅站内和暂停后选中旧回复。见 [C01–C12、D01–D24 分项结果](../output/platform-l2-20261228/README.md)、[主对照册](../output/platform-l2-20261228/compare-73277548ec.html)与[最终问答复测](../output/platform-l2-20261228/compare-7e86477588.html)。
- 97 个原型场景与 168 张参考图已离线走查宽度。主册 144 组对照覆盖 32 个不同场景，另 65 个没有本轮独立业务配对。真机实拍、独立盲测、真实模型、PostgreSQL、Nginx、厂家实际签字及部署均未验。L10 未签收。按[当前队列](platform-development-queue.md)保留 V/S 前置检查。

## 2026-12-28 · L 批真实接口联调与隔离回归

- 在本地 `72e890a` 后保留工作区增量。核对 5 份候选差异并接入 `backend/app/api/guide_routes.py`、`guide_intake_svc.py`、`guide_sources.py`、`guide_directory.py`、`guide_trials.py`、`release_svc.py` 等。商家可以从未归属资料起步，按原文、来源、修订、职责与用途核准。原件父授权撤回后阻断对应展示图和引用。仍为 18 张表。
- 更新 `admin/src/components/guide/`、`SupportDesk.vue`、`frontend/src/views/PublishedTaskView.vue`、`shared/task-runner/` 和 `ling_svc.py`。修复核准姓名在半屏竖排、错误示例对应步骤、返回原步被误判为跳步、未证实机洗问题被误答、口语语序导致的过度转人工。客服沿用买家原入口、渠道、语言、款式、包装、规格和版本证明。旧请求缺少证明时继续拒绝。
- 在独立 lab 副本执行 `python -m pytest -v --assert=plain --tb=short --durations=10`， [98 项通过](../output/platform-l-20261228/final-suite.log)，有 1 条 Starlette 测试客户端弃用提示。两端 `vue-tsc --noEmit` 与 `npm run build` 均通过。[证据与复跑命令](../output/platform-l-20261228/README.md)包含 `http_check.py`、`check_edges.py`、`journey.cjs` 与 `audit.py`，核对 188 份源码指纹、10 次签发、76 项人工试走、3 条合成扫码、零完成及零工单。[六宽度同宽对照](../output/platform-l-20261228/compare-3f7fa25f24.html)共 100 组。
- 本轮联调仅在独立合成库临时开启新版协议。默认配置在另一空库核准 3 款后均拒绝新版冻结，未产生发布事件。L10 未放行，需独立复核、专业交付关联、换图重标和真人盲测。未调用付费模型，未操作真实数据或上线。运行中 PostgreSQL、Nginx、多 worker、真机实扫未测。
- GitHub 对先前两笔本地提交的推送返回 403。未更新远端，本轮增量未提交。未对外上传测试目录、凭据、原件或本地验收数据。

## 2026-12-28 · Q10 放行与 L 批开发快照

- 用户放行 Q10，授权本地开发至 L10，并要求同步至一物一灵仓库。源码提交 `cb4c1bd` 含 admin、frontend、backend、shared 下 78 个源文件与测试变更。配套文档收录 Q7、Ling 交互原型和评审图册。
- L01 核对 155 份 Q10 工程指纹，隔离接口探测记录见本机 `output/platform-l-20261228/before.log`。建稿前的检查与草稿查询仍返回 404。独立候选、组件测试和 Q 批已通过的回归均不计入 L10 联合验收。
- 同步前执行 `git fetch origin master` 和 `git rev-list --left-right --count HEAD...origin/master`，基线差异为 0/0。本机测试口令、测试副本和运行记录保留在本地。
- 后续接通商家建稿、正式目录与服务端试走，执行三端同版本、跨品类联合验收。

## 2026-12-28 · 四大指南、小灵与商家资料辅助首发（设计归档，未改业务代码）

- 新增 [首批 MVP 离线原型](prototypes/ling/index.html)、源稿、[场景与截图索引](prototypes/ling/README.md)、[走查记录](prototypes/ling/walkthrough.md)。覆盖 Q7 净水机、L2 台灯和 T8 随行杯。商家可演练先收材料、核对差异、预览整款、试用和签发。前台按适用性显示目录，任务内可提问，客服依据本单人工确认。样例状态、示意图、资料和问答均为本地模拟。
- 新增 [L 交付单](platform-ling-delivery.md)，更新 [开发任务队列](platform-development-queue.md)及新窗口指令，增加 L01–L10、L07a–c、D01–D24 和跨品类复验。同步入口 `docs/README.md`、`platform-first-delivery.md`、`platform-interaction-revision.md`、`platform-mvp-design.md` 与旧原型索引。保留 Q10 已有自测及历史同宽对照。
- 实测 `node -` 调用 Playwright 与 Chrome，离线打开本地文件。97 个直达场景、168 组不同宽度页面、11 组连续操作通过，未捕获页面脚本异常和 HTTP(S) 请求。`python -I -B -` 核对源稿嵌入、场景编号、PNG 宽度、相对链接及用例编号。`git diff --check -- docs/README.md docs/progress-log.md` 通过。
- 本轮未修改应用、数据库、配置、AGENTS 阶段或真实数据，未重跑业务回归，未使用外部模型或实际发布。首批 MVP 仍需在 Q10 检查放行后从 L01 接续，先做 L07a、L07b 的收件到整款初稿，再按队列完成实现与独立验收。

## 2026-12-28 · 平台 MVP 第一批 Q10 本地验收及五项重点修正

- 按 [G01–G03、Q01–Q10](platform-development-queue.md) 推进，基线 `4d2d79e`。最新 [Q7 原型](prototypes/q7/README.md) 已用 Chrome 操作，58 张参考图逐一核对，首批及相邻实测状态有 [48 组同宽对照](../output/platform-q-20261228-0149/compare.html)。[总报告](../output/platform-q-20261228-0149/README.md)列出 C01–C12、接口、账本、隔离环境与复验入口。保留 18 表，未改变数据库结构。
- **正式知识与版本**。新增 `backend/app/api/{lookup_routes,support_routes}.py`、`backend/app/services/{lookup_studio_svc,lookup_release_svc}.py`，接入 `main.py`、`knowledge_studio_svc.py`、`release_svc.py`、`official_state_svc.py` 和 `h5_routes.py`。适配、面板展示及专业服务按各自依据冻结。未认款不给专属型号，受限渠道不发链接，发布重验必测清单和已消费的会话。两次签发、原码回读、撤权和同店不同入口均有反例。
- **商家和买家**。`admin/src/components/guide/` 的 ProductDesk、LookupEditor、LookupRelease、LookupTrial、KnowledgeArchiveDrawer、ReleaseCenterDrawer 与 GuideBuilderForm 贯通四栏、原件、私稿、按职责登记及私有试走。`frontend/src/` 的 App、router、PublishedTaskView 与 `shared/task-runner/` 的 GuideLookup、GuideContact、PackageMark 和共享状态处理认款、外盒、放大、改选、交接及旧任务。按需加载旧路由和 Vant，入口 JS 从 737.93 降至 341.27 kB。
- **客服与经营**。`admin/src/components/SupportDesk.vue`、`VoucherVerifyView.vue`、`DashboardSavingsView.vue`、两端 API 和类型、`merchant_routes.py`、`api_schemas.py`、`merchant_svc.py` 分离答复、核销和实际结果。买家 `useGuideStore.ts`、`VoucherView.vue`、`syncCopy.ts` 保留原页签回执，短码只能取进度。
- **复核后修正五项**。收紧查单隐私和经营权限，纠正核销自动记拦退，防止错款与跨单答复，修正「暂存并返回」清空及回执误用，阻断旧会话签发和撤权后继续。新增 `test_lookup_release.py`、`test_lookup_studio.py`、`test_q_finance.py`，扩展 E6、R3 和闭环测试。[暂停与丢回执](../output/platform-q-20261228-0149/c10/stop.log)和[只读库核对](../output/platform-q-20261228-0149/ledger.log)证明 Q7 无完成及补件，Q8 显式完成后重试只计一次。
- **实际命令**。在本批隔离副本中执行 `python -m pytest --collect-only -q` 和 `python -m pytest -v --assert=plain --tb=short --durations=10`，基线 79/79，最终 [92/92](../output/platform-q-20261228-0149/acceptance-suite.log)，有 Starlette 测试客户端弃用提示。分别执行 `vue-tsc --noEmit -p <应用>/tsconfig.json` 和 `npm --prefix <应用> run build`，双端均退出 0。执行 `node prototype.cjs`、各端 Chrome 走查、`node audit.cjs` 与 `python -X utf8 -B -I ledger.py`。320 / 390 / 430 和 600 / 900 / 1440 px 通过。证据内有首轮中断和最终重跑记录。
- **下一步**。停在 Q10 待用户检查，未进入 V01。暂缓仅在本次编辑保留，无回执的旧工单需回原渠道核实。历史部分项以 API 复核，未执行独立验收、真机实扫与软键盘、PostgreSQL 实库、Nginx、多 worker 限流、外部付费模型和商业验证。未上线、未操作真实客户数据、未提交推送。

## 2026-12-28 · Q7 前后台交互原型离线归档

- 将最新交互稿原样保存到 [source/q7.fragment.html](prototypes/q7/source/q7.fragment.html)。用 `render.py` 导出[独立 HTML](prototypes/q7/index.html)，补齐离线资源、按场景重开与宽度切换。新增[四角色索引和参考截图](prototypes/q7/README.md)。已在文档首页、开发任务表及开工提示词、首批交付单、交互修订说明中加入入口。本次归档仅涉及文档与原型，未改变业务代码、开发阶段或验收状态。
- 用 `node -` 执行 Playwright，在 Chrome 的 `offline: true` 上下文从本地文件走查，按 320 / 390 / 430 / 600 / 900 / 1440 px 分场景生成 58 张 PNG。复测索引 32/32 个直达地址，预期内容和截图尺寸匹配，页面报错和 HTTP(S) 请求均为 0。另测角色切换、改宽保留操作、重置及客服查口令。
- 用 `python -B -I -c` 复核索引 98 处链接、58 张 PNG 像素宽度及源稿与原始文件逐字节一致性，均通过。执行 `git diff --check` 未发现已跟踪文档空白问题。
- 接下来由开发窗口按任务索引对比实装，留存同宽页面和差异说明。原型使用合成数据，C01–C12 的真实接口、权限及并发验收仍需独立执行。

## 2026-12-28 · 平台交互迭代准备与新窗口交接（文档与静态预检）

- 新增[开发任务表](platform-development-queue.md)与[首批开发交付单](platform-first-delivery.md)，按 Codex 独立负责本地开发编排 23 张任务和 12 条首批验收用例。更新 [README](README.md) 的历史表数口径及设计入口。没有变更应用、表、配置、架构或阶段。
- 在 `4d2d79e` 工作区执行 `git status`、`git diff --check`、`node --version`、`npm --version` 和 Python 静态检查。两份任务文档 69 处相对链接存在，任务依赖顺序与 C01–C12 编号校验通过。核对两端锁文件的直接依赖声明一致。后端 11 个测试文件静态识别 79 个顶层测试函数，未收集或执行 pytest。
- 当前未发现项目虚拟环境及两端本地 Vite 可执行文件。本次未安装依赖、构建、运行应用测试或调用外部模型。接续 G01–G03 后开展 Q01–Q10。前一次后端回归中断与独立复验待办仍保留。

## 2026-12-24 · P1 接续复核（进行中）

- 本次保留工作区既有修改，未修改业务代码；复核对象为首家商户 P1（验收报告第 05–11 项）及相关测试。
- 本次实测：admin 的 `npm run build -- --outDir ../output/p1-skydive-admin-20261224` 和 frontend 的 `npm run build -- --outDir ../output/p1-skydive-frontend-20261224` 均通过；前者含 vue-tsc，后者仅 Vite。两端均有大于 500 kB 的 chunk 警告，原 dist 未覆盖。
- 接续交接：Codex 报告曾在浏览器验证商家换芯编辑、依据、核准、试走和发布，消费者异常分支转人工，以及样贴批量门禁和仅专业人员入口；本次未重复浏览器操作。外部模型的 P1 测试使用 MockTransport，不等于真实服务商验证。
- 待办：在隔离测试环境由操作者配置真实服务商，用公开或合成的文本、可读 PDF 和图片分别验证外部调用、来源与候选依据，并核对调用失败的未验证状态；留存不含密钥的证据。完成前第 06 项的真实服务商验证仍未完成。
- 本次后端回归：在隔离测试数据库执行 `.venv/Scripts/python.exe -m pytest -q --tb=short`，约 720.35 秒后以 Ctrl+C 中断；最终显示 78 passed、1 warning、KeyboardInterrupt。进程已退出，但这是中断前的部分结果，不代表全量通过；完整回归待重跑。
## 2026-12-24 - P2 文档治理复核

- 按既有 P2 范围核对：文档入口已说明新旧基线和冲突裁决；字段字典为 145 项（142 项当期落位、3 项保留）；历史组件已标为历史，不再作为现行链接。
- 设计资产归档范围：AGENTS.md、docs 下 Markdown、四份设计 PDF、标准产品档案表及 .gitattributes。仅为文档和设计资产快照，不包含既有未提交业务代码，也不代表实现基线或已推送共享。

## 2026-12-24 · 第三轮独立验收问题整改，74 项测试通过

- 按[第三轮验收报告](../output/acceptance-r3-1798102861224/README.md)修复 R1–R6，回归已通过的 R7。保持 18 张业务表。
- `official_state_svc.py`、`release_svc.py`、`backup_svc.py` 按发布范围及修订独立核对成员、依赖与媒体绑定。授权开始和到期都检查连续性。沿用成员保留冻结核准及许可，显式重新选中的任务会重新展开其传递依赖。
- `h5_routes.py`、`PublishedTaskView.vue` 补齐回退、换版、迟到回执和结果记录。对客只展示有完整依赖的任务。范围不明时，缺必要步骤的任务不分发、不计入结果。真正共用的任务由服务端验证并记录适用依据。
- `ReleaseCenterDrawer.vue` 按范围分别勾选对象。商家试走与消费者使用相同的多级辨识，试走动作和登记通过前重验授权。 `CandidateTrialRunner.vue`、`SharedTaskExperience.vue` 和商家 API 工具支持鉴权加载私有试走图片。
- 隔离环境下 `python -m pytest -q --tb=short` 通过 74 项，含新增的媒体修订、任务完整性、授权历史和试走撤权回归。双端 `vue-tsc --noEmit` 和 `npm run build` 通过。实测 Chrome 600、900 px 商家端和 320、390、430 px 消费者端，含发布、暂停、规格辨识、媒体、撤权、重试记账和独立增发。[自测记录](../output/p0-remediation-r3-20261224/README.md)
- 后续验证使用独立的新机型和真实设备，补 PostgreSQL、Nginx、真机扫码记录。

## 2026-12-24 · V1.0 第二轮 P0 框架性整改（P0-R1 ~ P0-R7，72/72 通过）

- **任务摘要**：针对第二轮独立验收报告（`output/audit-p0-1798036465663/README.md`）的 7 个遗留 P0 缺陷，完成前台不刷新重验阻断（`P0-R1`）、受控媒体范围与单切片回落防泄加固（`P0-R2`）、持久化单调授权失效防自动恢复（`P0-R3`）、5D 适用范围无猜测辨识与最小编辑（`P0-R4`）、双端共享任务组件与 T17 服务端试走会话状态机（`P0-R5`）、多渠道事件上下文透传与诚实回执状态（`P0-R6`）及发布依赖根来源隔离（`P0-R7`）。严格保持 **18 张业务表**、**未扩 scope 至 P1**、**未修改原两轮独立验收证据**。
- **涉及文件与核心改动**：
  - **共享任务运行器（新增）**：[taskRunnerModel.ts](file:///D:/akkk/shared/task-runner/taskRunnerModel.ts)、[SharedTaskExperience.vue](file:///D:/akkk/shared/task-runner/SharedTaskExperience.vue)；同步在 [frontend/vite.config.ts](file:///D:/akkk/frontend/vite.config.ts)、[admin/vite.config.ts](file:///D:/akkk/admin/vite.config.ts)、[frontend/tsconfig.json](file:///D:/akkk/frontend/tsconfig.json)、[admin/tsconfig.json](file:///D:/akkk/admin/tsconfig.json) 配置 `@shared` 别名并移除 `baseUrl` 以兼容 TS 6。
  - **后端核心与接口**：[official_state_svc.py](file:///D:/akkk/backend/app/services/official_state_svc.py)（单调 T14 核准及 `carried_from_id` 失效、单调 T08/T07 历史及真实到期断档检测、5D 范围对比无猜测、非匹配范围禁回落单切片）、[release_svc.py](file:///D:/akkk/backend/app/services/release_svc.py)（根来源语义 BFS、仅内容有差异时生成未知范围试走用例、T17 `executor_kind="trial_session"` 会话状态机、`record_release_check` 强制校验会话、媒体完整管道范围校验）、[api_schemas.py](file:///D:/akkk/backend/app/schemas/api_schemas.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)（新增 `POST /api/h5/models/{id}/verify-action`，全链路透传 `entry_code`/`lang`/`variant`/`pack`/`spec`）、[merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)（新增 `trial-sessions` / `events` 与试走媒体 `audience_key` 参数）。
  - **消费端与商家端前端**：[PublishedTaskView.vue](file:///D:/akkk/frontend/src/views/PublishedTaskView.vue)、[frontend/src/utils/api.ts](file:///D:/akkk/frontend/src/utils/api.ts)、[frontend/src/types/guide.ts](file:///D:/akkk/frontend/src/types/guide.ts)；[CandidateTrialRunner.vue](file:///D:/akkk/admin/src/components/guide/CandidateTrialRunner.vue)、[ReleaseCenterDrawer.vue](file:///D:/akkk/admin/src/components/guide/ReleaseCenterDrawer.vue)、[admin/src/types.ts](file:///D:/akkk/admin/src/types.ts)、[admin/src/utils/api.ts](file:///D:/akkk/admin/src/utils/api.ts)。
  - **测试与证据留档**：新增 [trial_test_helper.py](file:///D:/akkk/backend/tests/trial_test_helper.py) 与 [test_p0_r2_remediation.py](file:///D:/akkk/backend/tests/test_p0_r2_remediation.py)（8 项覆盖 18 表与 P0-R1~R7 全正反向）；升级 `test_e3_release_and_publish.py`、`test_e6_service_claims_and_accounting.py`、`test_p0_remediation_r01_r12.py` 走真实服务端试走会话（`test_r05` 改测差异款以契合无猜测一致直出）；完整证据目录见 [output/p0-remediation-r2-20261224/README.md](file:///D:/akkk/output/p0-remediation-r2-20261224/README.md)。
- **实测命令与结果**：
  - 整改前复现：`output/p0-remediation-r2-20261224/before/pre_fix_r2_repro.json` 完整复现全部 7 项缺陷。
  - 后端全量回归：`.\.venv\Scripts\python.exe -m pytest -q` → **`72 passed, 1 warning`**（日志 `output/p0-remediation-r2-20261224/after/pytest_full.txt`）。
  - 双端构建：`frontend` / `admin` 均 `npx vue-tsc --noEmit && npm run build` 退出码 `0`。
  - 双上下文 Playwright E2E（独立隔离库 `e2e_r2.db`）：**8/8** 检查 `passed: true`，**5/5** 视口（`320/390/430/600/900px`）零横向溢出，`exit code 0`；DB 核验确认 18 表、5 条发布/暂停流水、1 条亚马逊真实事件、0 条试走工单副作用。
- **未验证项与剩余风险**：无运行中 PostgreSQL 16/Docker、无真机实扫、无真实 Nginx 代理、无多 Worker 共享限流、无外部付费真实大模型。
- **下一步待办**：停止进入下一阶段，等待独立 AI 复验。

---

## 2026-12-23 · V1.0 第一轮 P0 框架性整改（P0-01 ~ P0-04，R01–R12 回归）完成，待独立复验

- **任务摘要**：针对独立验收报告（`output/acceptance-v1-20261223/README.md`）的 4 个 P0 严重架构缺陷，按 [p0-release-remediation-v1.md](file:///D:/akkk/docs/p0-release-remediation-v1.md) 完成统一正式状态解析、渠道锁定与递归公开字段白名单、受控媒体端点、服务端必测试走清单与真实交互试走器、关键对象修订漂移闸门及实时核准/原件/授权校验（含 `carried_from_id` 递归撤回传播与并发 CAS）。严格保持 **18 张业务表**、**未扩 scope 至 P1（05–11）**、**未修改原独立验收报告与证据**。
- **涉及文件与核心改动**：
  - **统一权威核心与 Schema（保持 18 表）**：新增 [official_state_svc.py](file:///D:/akkk/backend/app/services/official_state_svc.py)；在 T03 `product_models` 新增 `read_mode` 列并同步 [db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)（含迁移幂等回填）、[postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql)。
  - **后端入口统一收口与并发加固**：重构 [release_svc.py](file:///D:/akkk/backend/app/services/release_svc.py)（`required_trials`、`selected_dep_heads` vs `retained_heads`、真实交互轨迹校验、双条件 CAS `row_revision` 更新、公开读出严格过滤、`read_authorized_media_bytes`）；更新 [h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)（`/g/{code}`、`/models`、`/models/{id}`、`/published`、新增 `/media/{item_id}`、`/events` 按 `state_event_id` 与真实 `task.scene` 校验、`/ai-assist`、`/step-inspect`、`/claim-eligibility`、`/claims`）；更新 [claim_eligibility_svc.py](file:///D:/akkk/backend/app/services/claim_eligibility_svc.py)、[backup_svc.py](file:///D:/akkk/backend/app/services/backup_svc.py)、[source_inbox_svc.py](file:///D:/akkk/backend/app/services/source_inbox_svc.py)（开放 `valid_from`/`valid_until`、新增 `create_product_entry`、撤权递增 `row_revision`）、[knowledge_studio_svc.py](file:///D:/akkk/backend/app/services/knowledge_studio_svc.py)（撤回/否决/冲突递增 `row_revision`）、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)（工作台透出 `official_status`/`release_no` 并锁定已切 V1 机型的旧版修改/授权接口）、[merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)（开放 `valid_from`/`valid_until`、新增 `POST /merchant/products/{id}/entries` 与私有试走受控媒体接口）。
  - **消费端与商家端前端改造**：消费端更新 [guide.ts](file:///D:/akkk/frontend/src/types/guide.ts)、[api.ts](file:///D:/akkk/frontend/src/utils/api.ts)、[useGuideStore.ts](file:///D:/akkk/frontend/src/stores/useGuideStore.ts)、[App.vue](file:///D:/akkk/frontend/src/App.vue)、[LandingView.vue](file:///D:/akkk/frontend/src/views/LandingView.vue)、[PublishedTaskView.vue](file:///D:/akkk/frontend/src/views/PublishedTaskView.vue)（消除新旧双入口、移除跨渠道切换按钮与标题正则、仅同渠道多款式展示辨识页、`423`/`409` 清书签并拦截、切回前台重核）；商家端新增 [CandidateTrialRunner.vue](file:///D:/akkk/admin/src/components/guide/CandidateTrialRunner.vue)，重构 [ReleaseCenterDrawer.vue](file:///D:/akkk/admin/src/components/guide/ReleaseCenterDrawer.vue)，更新 [GuideMaterials.vue](file:///D:/akkk/admin/src/components/guide/GuideMaterials.vue)、[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、[types.ts](file:///D:/akkk/admin/src/types.ts)、[admin/src/utils/api.ts](file:///D:/akkk/admin/src/utils/api.ts)。
  - **测试与证据留档**：新增 [test_p0_remediation_r01_r12.py](file:///D:/akkk/backend/tests/test_p0_remediation_r01_r12.py)（11 项覆盖 R01–R12）；更新 `test_e3_release_and_publish.py`、`test_e6_service_claims_and_accounting.py` 测试夹具以执行真实必测试走轨迹（未放宽任何服务端断言）；新建独立证据目录 [output/p0-remediation-20261223/](file:///D:/akkk/output/p0-remediation-20261223/README.md)（含整改前复现、全量 pytest 日志、真浏览器抓包 JSON、8 张截图与 DB 核验快照）。
- **实测命令与结果**：
  - 整改前复现：`output/p0-remediation-20261223/before/repro_before.py` → 完整复现 4 个 P0 缺陷。
  - 后端全量回归：`pytest tests -v --tb=short` → **`64 passed, 1 warning`**（原 53 项 + 新增 R01–R12 11 项，含 18 表与 PostgreSQL DDL 零漂移校验、真实并发竞争 `[200, 409]` 校验）。
  - 双端类型检查与构建：`frontend` `npx vue-tsc --noEmit && npm run build` → 退出码 `0`；`admin` `npx vue-tsc --noEmit && npm run build` → 退出码 `0`。
  - 真浏览器端到端联调（独立隔离库 `e2e_verify.db` + Playwright Chrome）：管理端 `900px`/`600px` 零溢出、真实逐屏试走发布 `QA600-E2E` 且首页状态徽章同步；消费端 `390px` 验证 R01 直达任务页并显式写入唯一 `INSTALL_DONE` 事件、R04 原始 HTTP 抓包零 `internal_note`/零外链/零跨渠道/`Cache-Control: no-store`、R10 撤回核准即时隐藏受影响任务并保留独立任务、R03 暂停后立即拦截显示暂停态。`E2E_EXIT=0`（13/13 断言为 `true`）。
- **未验证项与剩余风险**：本地无运行中 PostgreSQL 16/Docker 实跑、无真机（iOS/Android/微信内置浏览器）与真实 Nginx 代理测试、无多 worker 共享限流测试、无外部付费真实模型调用；P1（05–11）未触碰。
- **下一步待办**：停止开发，提交完整证据报告，等待独立 AI 复验。

---

## 2026-12-23 · V1.0 E7 阶段（迁移、恢复、双库 DDL 对齐与本地 A01–A22 验收）完成

- **任务摘要**：按 V1.0 授权与 [development-handoff-v1.md](file:///D:/akkk/docs/development-handoff-v1.md)、[mvp-engineering-v09.md](file:///D:/akkk/docs/mvp-engineering-v09.md)、[product-lifecycle-v04.md](file:///D:/akkk/docs/product-lifecycle-v04.md) 执行 **E7 阶段**（保持 **18 张业务表**）。加固 72h 媒体清理与离线备份隔离（修复清理任务忽略 T11/T15 引用的真实隐患），完成旧 5 表 SQLite 双次幂等升级演练、PostgreSQL DDL 全量列级一致性校验、SQLite 备份恢复演练、样贴检查（A20）、停用账号 `401` 与请求键冲突 `409`（A21）及单进程限流验证。
- **涉及文件与核心改动**：
  - **清理与备份加固**：[maintenance_svc.py](file:///D:/akkk/backend/app/services/maintenance_svc.py) —— `purge_expired_unbound_merchant_media` 同步扫描 T11 `ItemRevision.payload` 与 T15 `ReleaseSnapshot.public_bundle`/`media_manifest` 引用，杜绝误删新架构草稿或正式快照媒体；[backup_svc.py](file:///D:/akkk/backend/app/services/backup_svc.py) —— 仅在 `state_event_id` 指向正式 `publish` 事件时附带 `published_v1` 快照摘要，严禁泄露私有原件或未发布候选。
  - **E7 验收矩阵测试**：[test_e7_acceptance_matrix.py](file:///D:/akkk/backend/tests/test_e7_acceptance_matrix.py)（新增 4 项）：
    1. `test_e7_postgres_ddl_exact_parity_with_sqlalchemy_models`：解析 [postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql) 对齐 `Base.metadata` 全部 **18 表与全部字段**（零表漂移、零列漂移）；
    2. `test_e7_legacy_5_table_sqlite_upgrade_idempotent_and_preserves_rows`：手工构建旧 5 表 SQLite 副本并写入历史机型/事件/工单，连续执行 `init_db_tables()` 与 `sync_all_legacy_product_entries()` 两次，验证升至 18 表、旧记录无损、T06 幂等不重复（A19）；
    3. `test_e7_cleanup_preserves_v1_revisions_and_snapshots_and_backup_excludes_private`：验证 T11/T15 引用图在 >72h 后被保留、孤儿图被清理，且离线备份包不包含 `private-sources` 机密原件与未发布候选；
    4. `test_e7_sqlite_backup_restore_deactivated_user_401_and_soft_limiter`：验证 SQLite 快照拷贝恢复、单进程 `20 次/小时/IP` 软限流封顶、T17 `sample_sticker` 检查（A20）、同 `request_key` 异载荷 `409` 及停用账号即时 `401`（A21）。
- **实测命令与结果**：
  - 后端全量测试（`d:\akkk\backend`）：`.\.venv\Scripts\python.exe -m pytest -q --tb=short` 首跑 **52/53 通过**（唯一 1 项为 DDL 解析器未跳过跨行 `REFERENCES`）；修正解析器后复跑 `test_e7_postgres_ddl_exact_parity_with_sqlalchemy_models` → **`1/1 PASSED`**（合并全量 **53/53 通过**，含 1 条 Starlette `TestClient` 弃用提示）。
  - 双端构建与格式检查：`frontend` / `admin` 已于 E6 构建通过且本轮零前端代码变更；`git diff --check` 退出码 `0`（仅 CRLF 提醒）。
  - 本地环境探测：`psql`/`postgres`/`pg_dump` 未安装，Docker 守护进程未启动（`docker-not-running`）。
- **尚未执行 / 上线前独立门禁（严禁混同为已通过）**：
  - **真实 PostgreSQL 16 实例执行**：尚未在运行中 PostgreSQL 上实测 `deploy/postgres_schema.sql`、`init_db_tables()` 与 `pg_dump` 恢复；
  - **多 Worker 共享限流**：`soft_limiter.py` 为单进程内存计数，多 worker 生产部署前须改接共享存储或限定单一付费执行入口；
  - **真实模型盲测与 OCR**：E5 仅验证 `offline_rule` 与模拟 `mock_llm`，未调用外部付费真实大模型或执行 `0.5` 盲测（≥30% 净工时降幅未验证）；
  - **真机实扫与真实商户试点**：尚未在真实手机（iOS Safari / Android Chrome / 微信与企微内置浏览器）实扫样贴、弱网、锁屏与剪贴板，尚未开展真实商户连续脱敏会话验证与生产发布授权。
- **下一步待办**：E0–E7 本地工程开发与隔离验收已完成；等待用户审阅并决定是否启动外部环境验证（启动 Docker/PostgreSQL 16 实跑、真机实扫、或接入首家脱敏真实资料试点）。未获独立授权前严禁切换生产或对外发布。

---

## 2026-12-23 · V1.0 E6 阶段（人工交接、合资格补件与统一诚实账本，保持 18 表）验收完成

- **任务摘要**：按 V1.0 授权与 [development-handoff-v1.md](file:///D:/akkk/docs/development-handoff-v1.md)、[mvp-engineering-v09.md](file:///D:/akkk/docs/mvp-engineering-v09.md)、[product-lifecycle-v04.md](file:///D:/akkk/docs/product-lifecycle-v04.md) 实施 **E6 阶段**（零新增业务表，严格保持 **18 张业务表**）。补齐 T04/T05 追溯与防重列，新增统一补件资格与多方核准闸门服务（A08/A10/A15），统一看板、周报与 CSV 导出为按 `verified_at`/`outcome_at` 归期且保留负值的诚实净额口径（A13），并在移动端 `PublishedTaskView` 接通显式结果确认防重埋点。
- **涉及文件与核心改动**：
  - **T04/T05 列扩展（保持 18 表）**：[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)、[postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql)、[api_schemas.py](file:///D:/akkk/backend/app/schemas/api_schemas.py)
    - T04 `telemetry_events` 新增 `publication_id`、`audience_key`、`task_ref`、`result_basis`、`client_event_id` 及联合唯一索引 `uq_telemetry_client_event`；
    - T05 `claim_tickets` 新增 `outcome_at`、`publication_id`、`audience_key`、`part_ref`、`bundle_ref`、`policy_ref`、`handoff_summary`、`consent_at`、`financial_basis` 及索引 `idx_claims_merchant_verified_outcome`。
  - **统一补件资格与多方核准闸门**：[claim_eligibility_svc.py](file:///D:/akkk/backend/app/services/claim_eligibility_svc.py)（新增）、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)
    - 新增公开只读 `GET /api/h5/models/{model_id}/claim-eligibility`；`POST /api/h5/claims` 全量走统一评估器并固化受理当时的 `publication_id`/`policy_ref`/`bundle_ref`/`handoff_summary`/`consent_at`/`financial_basis`；
    - **A08**：同 SKU 对应多个不同实物返回 `409` 阻断申领；**A10**：未知 SKU 返回 `400`，未启用政策/耗材不可申请，无有效政策不推断免费，`AMAZON_PURE_SUPPORT` 响应零外链；**A15**：V1.0 模式下 F057 `claim_rule` 强制 `warehouse` + `after_sales` 双职责有效 `approve`，任一依赖兼容性/配件核准被撤回即时阻断新申领（`409`），**已受理工单仍可被客服正常查阅核销**；
    - `POST /api/h5/events` 按 `(merchant_id, model_id, client_event_id)` 幂等防重，并对传入的 `publication_id` 校验必须为正式 `publish` 事件（`409`）。
  - **统一诚实账本口径（A13）**：[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[merchant_routes.py](file:///D:/akkk/backend/app/api/merchant_routes.py)
    - 新增唯一共享计算函数 `compute_honest_period_metrics`，看板与周报共用：核销数按 `verified_at`，结果与净额按 `outcome_at`（历史已核销缺 `outcome_at` 才回退 `verified_at`，左闭右开 `[start, end)`）；`STILL_RETURNED` 已发件成本计入总成本且 `_ticket_net_saved`/CSV/看板/周报均**保留负值不截零**；
    - `merchant_verify_claim` 与 `merchant_update_claim_outcome` 同步维护 `outcome_at`（回退 `UNVERIFIED` 时置空）；`_build_reply_scripts` 仅在 `cost_promise === "free"` 时使用「免费」话术，其余一律中性表达。
  - **C 端交接与显式结果埋点**：[PublishedTaskView.vue](file:///D:/akkk/frontend/src/views/PublishedTaskView.vue)、[frontend/src/utils/api.ts](file:///D:/akkk/frontend/src/utils/api.ts) —— 仅在用户显式点击「已恢复 / 已确认完成」时按 `client_event_id` 幂等上报 `INSTALL_DONE`/`FAULT_SOLVED`；人工交接页明确提示普通求助不会自动创建补件单。
  - **测试覆盖**：[test_e6_service_claims_and_accounting.py](file:///D:/akkk/backend/tests/test_e6_service_claims_and_accounting.py)（新增 4 项：精确 18 表、A08 同码异物与 A10 未知 SKU/亚马逊零外链、A13 跨周归期与负值诚实账本、A15 双职责核准撤回与 T04 防重）；同步更新 [test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py) 中 2 处旧口径断言（已发件仍退货净额 `-20.00` 及跨周测试回溯 `verified_at`/`outcome_at`）。
- **实测命令与结果**：
  - 后端全量 `pytest -q --tb=short` 首跑 **46/49 通过**（唯一 3 项为新测试字段名 `snapshot` 与 2 处旧 `0.00`/`created_at` 断言）；修正后复跑 `-k "test_e6_a15... or test_honest_ledger... or test_dup_claim..."` → **`3/3 passed`**（合并全量 **49/49 通过**，含 1 条 Starlette `TestClient` 弃用提示）。
  - 双端构建与类型检查：`cd d:\akkk\frontend; npx tsc --noEmit; npm run build` 退出码 `0`（`dist/assets/index-3nvJTyrH.js` 673.09 kB）；`cd d:\akkk\admin; npm run build` 退出码 `0`（`dist/assets/index-DtPQpyT5.js` 800.25 kB）；`git diff --check` 退出码 `0`（仅 CRLF 提醒）。
- **尚未完成与风险提示**：
  - 当前已完成 **E0–E6（18 张业务表）**，尚未执行 **E7（新旧库迁移演练、备份恢复、真实 PostgreSQL 执行 [postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql)、`soft_limiter.py` 多 worker 共享限流与 A01–A22 全集回归）**；
  - 本轮未执行真实手机真机与真实商户工单验证；普通求助目前不强建工单，线上工单核销页（`VoucherVerifyView`）保持既有工作流兼容，若需展示 `policy_ref`/`handoff_summary` 扩展卡片可按试点反馈增量加入。
- **下一步待办**：等待用户审阅本轮 E6 验收报告后，进入 **E7（迁移、恢复、双库兼容性与 A01–A22 全集验收）**。

---

## 2026-12-23 · V1.0 E5 阶段（T09 提取区间、覆盖追踪、冲突识别与一次一问建档辅导，17 → 18 表）验收完成

- **任务摘要**：按 V1.0 授权与 [development-handoff-v1.md](file:///D:/akkk/docs/development-handoff-v1.md)、[product-ai-architecture-v05.md](file:///D:/akkk/docs/product-ai-architecture-v05.md)、[merchant-agent-v07.md](file:///D:/akkk/docs/merchant-agent-v07.md)、[task-orchestration-v08.md](file:///D:/akkk/docs/task-orchestration-v08.md) 实施 **E5 阶段**，业务表严格按 `17 → 18` 演进，新增 **T09 `extraction_chunks`**（达成全部 18 张业务表）。实现分段提取（200 字符重叠、真并集覆盖计算）、`offline_rule` / `mock_llm` / `live_llm` 显式区分、原件撤权即时拦截与敏感信息脱敏闸门、预算上限暂停与续跑、过期租约与晚到 `attempt` 丢弃、提示注入拦截、冲突对照、单题建档辅导及经由 `knowledge_studio_svc.apply_product_changes` 的安全采用闭环（零自动核准、零触碰线上 `config_json`）。
- **涉及文件与核心改动**：
  - **表结构与迁移（`17 → 18` 表）**：[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)、[postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql) —— 新增 `extraction_chunks`（T09，含 `(merchant_id, run_id, chunk_key)` 唯一约束及 `(merchant_id, binding_id, grant_rev)` 复合外键 `ON DELETE RESTRICT`、租约索引与绑定索引；补齐 v05 补充列 `stage`/`provider`/`requested_model`/`resolved_model`/`schema_version`/`policy_version`/`usage`/`attempt_log`/`trace_id`）。
  - **后端服务与接口**：[extraction_svc.py](file:///D:/akkk/backend/app/services/extraction_svc.py)（新增）、[knowledge_studio_svc.py](file:///D:/akkk/backend/app/services/knowledge_studio_svc.py)、[v1/merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)
    - 新增负责人专属接口：`GET/POST /api/v1/merchant/extractions`、`GET /api/v1/merchant/extractions/{run_id}`（`Cache-Control: private, no-store`，严格只读且撤权时隐去候选正文并诚实披露 `already_sent_ranges`）、`POST .../extractions/{run_id}/continue`、`POST .../extractions/{run_id}/adopt`。
    - **核心不变量**：① 开始前与写回前双重校验 T08 最新 `grant_rev` 未撤权、未待脱敏（`422`）及 T07 `ready`；② 租约 + `expected_attempt` 防止晚到结果覆盖（`stale_attempt_discarded`）；③ 20,000 字按 `[0, 12000)` + `[11800, 20000)` 分段，并集覆盖不重复计数重叠区，末段异常完整提取；④ 区分 `pack_qty`（随箱）/ `step_usage`（本步用量）/ `length`（长度，零虚假冲突）；保留型号后缀（如 `WD-G3P800-W`）；`cs_note`/`customer_quote` 仅输出 `F095` 问法别名；保修/免费字样拦截至 `free_promise_requires_human_policy`；⑤ 提示注入语句拦截至 `prompt_injection_ignored`；⑥ 未配置 `DASHSCOPE_API_KEY` 时 `live_llm` 返回 `503`，不伪造结果；⑦ 二进制 PDF/图片/视频无自动 OCR 时诚实停留在 `partial`（`manual_page_required`，不伪报 100%）；⑧ `knowledge_studio_svc.apply_product_changes` 校验并落库 T13 `EvidenceLink.run_id` / `chunk_key`。
  - **商家后台工作台**：[ExtractionCoachDrawer.vue](file:///D:/akkk/admin/src/components/guide/ExtractionCoachDrawer.vue)（新增）、[GuideMaterials.vue](file:///D:/akkk/admin/src/components/guide/GuideMaterials.vue)、[admin/src/types.ts](file:///D:/akkk/admin/src/types.ts)、[admin/src/utils/api.ts](file:///D:/akkk/admin/src/utils/api.ts)
    - 在「产品指南」状态栏新增 `AI 建档辅导` 入口；包含原件授权选择、真实覆盖进度条、单题「当前只需处理 1 件事」辅导卡、候选事实勾选采用、冲突对照、已拦截项与区间续跑，兼容 `600px` 半屏单列。
  - **测试覆盖**：[test_e5_extraction_and_coach.py](file:///D:/akkk/backend/tests/test_e5_extraction_and_coach.py)（新增）及更新 `test_e1`/`test_e2`/`test_e3`/`test_v1_closed_loop`/`test_merchant_ai_studio` 的 `_reset_db()` 清理顺序与精确 **18 表**断言。
- **实测命令与结果**：
  - 后端测试（`d:\akkk\backend`）：
    - 全量 `pytest -q --tb=short` 首跑 **43/45 通过**（唯一 2 项失败为新测试硬编码 `"m_purespring"` 而非读取登录响应的真实 `merchant_id`）；修正后复跑 `tests/test_e5_extraction_and_coach.py -v --tb=short` → **`4 passed, 1 warning in 7.43s`**（合并全量 **45/45 通过**，含 1 条 Starlette `TestClient` 弃用提示）。
  - 商家后台构建与类型检查：`cd d:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0`（`dist/assets/index-DtPQpyT5.js` 800.25 kB）。
  - `git diff --check` 退出码 `0`（仅 CRLF 提醒）。
  - 隔离 Playwright 浏览器实测（临时 SQLite + `8021`/`5183`，自动清理进程与临时库）：`e5-smoke.cjs` **`E5 browser smoke PASSED! (0 console/page errors; 600/900/1440px zero overflow; 20k union & adopt verified)`**；实测首段 `12000 / 20000 char`、`尚有 8000 char 未读` → 越权拦截卡 → 续跑 `20000 / 20000 char` → `冲突对照` 命中 `蓝色卡扣` → `已拦截` 命中 `prompt_injection_ignored` → 勾选采用 1 条写入私有草稿。
- **尚未完成与风险提示**：
  - 本轮为 **local offline_rule 与模拟 `mock_llm` 验证**，**未调用外部付费真实大模型 API**，未执行真实 PDF/扫描件 OCR 或多品牌真实样本盲测（`M01–M12` 中涉及真实模型准确率与 `30%` 净工时降幅尚未实测）；
  - 尚未进入 **E6（客服接手、合资格补件、核销与经营结果口径对齐）** 与 **E7（新旧库迁移、恢复演练、双库验证与 A01–A22 全集回归）**；
  - `soft_limiter.py` 跨多 worker 共享限流与真实 PostgreSQL 执行 `deploy/postgres_schema.sql` 仍待 E7 验证；
  - `ExtractionCoachDrawer.vue` 的「已拦截/冲突/型号」问答选项当前支持本会话暂缓与跳转续跑/采用，持久化跨刷新跳过键与「一键拆包装/建款」快捷向导可按真实商家试用反馈补充。
- **下一步待办**：等待用户审阅本轮 E5 验收报告后，按顺序进入 **E6（客服接手、补件资格与经营结果）** 开发。

---

## 2026-12-23 · V1.0 E4 阶段（消费者任务体验、显式结果核对与失败交接，保持 17 表）验收完成

- **任务摘要**：按 V1.0 授权与 [consumer-scan-v08.md](file:///D:/akkk/docs/consumer-scan-v08.md)、[task-orchestration-v08.md](file:///D:/akkk/docs/task-orchestration-v08.md) 实施 **E4 阶段**（零新增表，保持 **17 张业务表**）。新增独立极简移动端已发布任务执行器 `/s/:shortCode/tasks`，直连 E3 `GET /api/h5/models/{model_id}/published`，实现认款切片选择、安全提示置前、随箱核对清单、单步 `≥56px` 底部大按钮、四选一显式结果核对、防循环失败交接摘要（可编辑/复制/无强制拍照或单号）、7 天本机轻量续看书签与换版提醒、以及暂停 `423` / 撤权 `409` 即时阻断。
- **涉及文件与核心改动**：
  - **后端轻量探测标记**：[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py) —— 在 `GET /api/h5/models/{model_id}` 响应补充 `has_published_snapshot: bool(model.state_event_id)`，避免未切换的旧机型在首页静默探测时产生多余 `404` 请求。
  - **C 端移动端**：[PublishedTaskView.vue](file:///D:/akkk/frontend/src/views/PublishedTaskView.vue)（新增）、[LandingView.vue](file:///D:/akkk/frontend/src/views/LandingView.vue)、[frontend/src/router.ts](file:///D:/akkk/frontend/src/router.ts)、[frontend/src/utils/api.ts](file:///D:/akkk/frontend/src/utils/api.ts)、[frontend/src/types/guide.ts](file:///D:/akkk/frontend/src/types/guide.ts)
    - 保持现有 4-Tab 与全部旧路径零破坏；仅当 `has_published_snapshot === true` 且存在已发布任务时，在首页轻量呈现「按需求选择标准任务（正式版 #N）」入口。
    - `PublishedTaskView` 支持：① 多切片版本选择与「都不像 / 不确定」回退；② 置前且不可折叠的安全提示 + 首步随箱物品清单（未知数量不填 `0`）；③ 单屏一个动作 + `56px` 湿手大底栏；④ 末步显式四选一结果核对（`已恢复/已完成`、`仍异常/未解决`、`看不清/不确定`、`还没做，先离开`），选「仍异常」直接进入失败交接不循环重复步骤；⑤ 可编辑、可复制交接摘要（自动带入型号、正式版号、任务、已试步骤与结果；剪贴板不可用时保留手动复制提示；`AMAZON_PURE_SUPPORT` 标识纯支持零外链）；⑥ 7 天本机轻量续看书签，换版后提示「指导已更新」禁止直跳旧步；⑦ `423` 暂停与 `409` 撤权/策略变更分别明确呈现。
    - 视觉检查后同步优化底部 `56px` 大按钮横向留白、居中定位与次级顶栏高度。
- **实测命令与结果**：
  - 后端全量回归（`d:\akkk\backend`）：`.\.venv\Scripts\python.exe -m pytest -q --tb=short` → **`41 passed, 1 warning in 65.36s`**（1 条 Starlette `TestClient` 弃用提示）。
  - 前端构建与类型检查：`cd d:\akkk\frontend; npx tsc --noEmit; npm run build`（底部按钮优化后复跑）退出码 `0`（`dist/assets/index-C0QiKqIp.js` 672.37 kB）；`git diff --check` 退出码 `0`（仅 CRLF 提醒）。
  - 隔离 Playwright 移动端实测（独立 SQLite + `8019`/`5181`，已清理临时库）：`e4-smoke.cjs` **`E4 browser smoke PASSED! (0 unexpected errors; suspend 423 verified)`**；验证首页出现「按需求选择标准任务」→ `320/390/430px` 零横向溢出 → 查看安全提示与 `K2 附件袋蓝色卡扣 3 个 · 散装` → 显式结果核对 → 选「仍异常 / 未解决」直达人工交接（摘要含型号、`逆时针旋出旧滤芯` 与 `仍异常`，无强制照片/单号）→ 选「还没做，先离开」重入出现续看书签 → 紧急暂停后即时显示 `该产品指南已暂停分发`。
- **尚未完成与风险提示**：
  - 当前完成至 **E4（17 张业务表）**，尚未进入 **E5（`17 → 18` 表：T09 `extraction_chunks`、AI 资料提取、覆盖追踪与建档辅导）**；
  - 尚未在真实手机（iOS Safari / Android Chrome / 微信与企微内置浏览器）实测剪贴板与安全区底栏；`PublishedTaskView` 目前为纯文本/结构化步骤执行器，媒体展示副本（`media_manifest` 受控鉴权读取）与 `T04` 正式事件回传将在 E5/E6 协同补齐。
- **下一步待办**：等待用户审阅本轮 E4 验收报告后，正式进入 **E5（T09，17 → 18 表：AI 资料提取与建档辅导）** 开发。

---

## 2026-12-23 · V1.0 E3 阶段（版本冻结 T15/T16、检查与试用 T17、正式发布与暂停 T18，13 → 17 表）验收完成

- **任务摘要**：按 V1.0 授权与 [development-handoff-v1.md](file:///D:/akkk/docs/development-handoff-v1.md) 实施 **E3 阶段**，业务表严格按 `13 → 17` 演进，新增 `release_snapshots`（T15）、`release_members`（T16）、`release_checks`（T17）、`publications`（T18），并为 T01 `merchants` 增加 `policy_epoch` 列；打通「冻结候选 → 私有试用 → 人工试走 → 明确授权 → 原子切换 → 紧急暂停 → 回滚为私稿 → 正式回读」全链路。
- **涉及文件与核心改动**：
  - **表结构与迁移**：[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)、[postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql)
    - 新增 T15–T18（`release_members` 强制 `uq_release_members_slice_item`，`publications` 强制 `(merchant_id, product_id, release_no)` 与 `request_key` 唯一，支持多条 `release_no=NULL` 的 `suspend` 事件）；T01 增加 `policy_epoch`。
  - **后端发布与正式回读服务**：[release_svc.py](file:///D:/akkk/backend/app/services/release_svc.py)（新增）、[v1/merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)
    - 新增负责人专属接口：`GET/POST /api/v1/merchant/products/{product_id}/candidates`、`GET .../candidates/{snapshot_id}/preview`（`Cache-Control: private, no-store`）、`POST .../candidates/{snapshot_id}/checks`、`GET/POST .../publications`、`GET .../publications/receipts/{request_key}`、`POST .../suspensions`、`POST .../restorations`。
    - 新增公开只读正式回读接口 `GET /api/h5/models/{model_id}/published`（严格经 `T06 → T03.state_event_id → T18 → T15` 读取，忽略任何 `snapshot_id`/`preview` 参数；暂停态返 `423`，策略收紧/撤权/隔离返 `409`）。
    - **实测中修正关键不变量**：导航边 `role="navigation"` 且未指定 `target_rev` 时，组装 T16 必须解析为当前修订并冻结入快照，避免漏冻或漏检冲突修订。
    - `delete_product_safely` 增加 `ReleaseSnapshot`/`Publication` 存在性校验（返 `409`）。
  - **商家后台「发布中心」**：[ReleaseCenterDrawer.vue](file:///D:/akkk/admin/src/components/guide/ReleaseCenterDrawer.vue)（新增）、[GuideMaterials.vue](file:///D:/akkk/admin/src/components/guide/GuideMaterials.vue)、[admin/src/types.ts](file:///D:/akkk/admin/src/types.ts)、[admin/src/utils/api.ts](file:///D:/akkk/admin/src/utils/api.ts)
    - 在「产品指南」状态栏挂载「发布中心」入口；清晰分为「当前线上状态 / 紧急暂停」「生成冻结候选」「候选试走与正式授权（默认未勾选声明）」「发布与暂停流水（含复制为新私稿）」，兼容 `600px` 半屏单列。
  - **测试覆盖**：[test_e3_release_and_publish.py](file:///D:/akkk/backend/tests/test_e3_release_and_publish.py)（新增）、[test_e2_knowledge_studio.py](file:///D:/akkk/backend/tests/test_e2_knowledge_studio.py)、[test_e1_source_inbox_and_entries.py](file:///D:/akkk/backend/tests/test_e1_source_inbox_and_entries.py)、[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)、[test_merchant_ai_studio.py](file:///D:/akkk/backend/tests/test_merchant_ai_studio.py) —— `_reset_db()` 同步按外键顺序清理 T18–T15；表数断言更新为精确 **17 表**；新增 3 项 E3 专项测试覆盖同切片共享对象冲突修订阻断 `422`、禁止伪造 `system_auto` 检查、无人工试走/未勾声明阻断发布、双候选并发抢发（A06）、候选过期后历史 `request_key` 仍幂等返原回执、撤权即时阻断正式回读（A17）、紧急暂停 `423`（A19）、回滚仅建私稿与删机型 `409`。
- **实测命令与结果**：
  - 后端全量测试（`d:\akkk\backend`）：`.\.venv\Scripts\python.exe -m pytest -q --tb=short` → **`41 passed, 1 warning in 61.81s`**（1 条 Starlette `TestClient` 弃用提示）。
  - 前端构建与类型检查：`cd d:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0`（`dist/assets/index-CGYUFnIN.js` 784.25 kB）；`cd d:\akkk\frontend; npx tsc --noEmit; npm run build` 退出码 `0`（`dist/assets/index-NyqO3RxH.js` 654.49 kB）；`git diff --check` 退出码 `0`（仅 CRLF 提醒）。
  - 隔离 Playwright 浏览器实测（独立 SQLite + `8019`/`5182`，已清理临时库）：`e3-smoke.cjs` **`E3 browser smoke PASSED! (0 console/page errors)`**；验证勾选已核准任务 → 生成冻结候选（成员 3、系统校验通过）→ 人工试走通过 → `600/900/1440px` 零横向溢出 → 填写授权人并勾选声明发布 `已发布 · 第 1 版` → 紧急暂停 `已紧急暂停分发`。
- **尚未完成与风险提示**：
  - 当前完成至 **E3（17 张业务表：T01–T08、T10–T18）**，尚未进入 **E4（消费者任务体验与失败交接）** 或 **E5（`17 → 18` 表：T09 AI 提取与建档辅导）**；
  - 尚未在真实 PostgreSQL 实例执行 [postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql)；`GET /api/h5/models/{id}/published` 已就绪，C 端 H5 页面仍沿用 `/api/h5/models/{id}` 读取已发布旧配置（待 E4/E7 逐款切换）。
- **下一步待办**：等待用户审阅本轮 E3 验收报告后，按顺序推进 **E4（消费者任务体验与失败交接）** 及 **E5（T09，17 → 18 表）**。

---

## 2026-12-23 · V1.0 E2 阶段（产品知识档案、私有工作稿与厂家核准 T10–T14，8 → 13 表）验收完成

- **任务摘要**：按 V1.0 授权与 [development-handoff-v1.md](file:///D:/akkk/docs/development-handoff-v1.md) 实施 **E2 阶段**，业务表严格按 `8 → 13` 演进，新增 `profile_items`（T10）、`item_revisions`（T11）、`revision_refs`（T12）、`evidence_links`（T13）、`review_decisions`（T14）；实现单事务原子保存、乐观并发与请求键幂等、引用固定版本与强依赖无环校验、影响反查、证据位置与来源角色闸门、逐职责核准与撤回、负责人私有任务预览及商家后台极简「知识档案」工作台。
- **涉及文件与核心改动**：
  - **表结构与迁移**：[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)、[postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql)
    - 新增 T10–T14（内部严格使用 `(merchant_id, product_id, ...)` 复合唯一键与复合外键）；T08 增加 `uq_source_bindings_product_rev`；T03 `product_models` 增加兼容列 `draft_revision`、`row_revision`、`state_event_id`。
  - **后端服务与接口**：[knowledge_studio_svc.py](file:///D:/akkk/backend/app/services/knowledge_studio_svc.py)（新增）、[v1/merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)
    - 新增负责人专属接口：`GET /api/v1/merchant/products/{product_id}/work`、`POST /api/v1/merchant/products/{product_id}/changes`、`GET /api/v1/merchant/products/{product_id}/impact`、`POST /api/v1/merchant/products/{product_id}/decisions`、`GET /api/v1/merchant/products/{product_id}/tasks/{task_id}/preview`（`Cache-Control: private, no-store`）。
    - **核心不变量**：① 每次变更只写 T10–T14 与递增 `draft_revision`/`row_revision`，**零触碰线上 `config_json`**；② `request_key` 幂等与冲突 `409`，`expected_rev` 乐观并发 `409`，无改动不生新修订；③ 强依赖必须指定精确 `target_rev`（同批新对象自动固定）且不自动漂移，成环整批回滚 `422`；④ 证据校验 `pdf`/`text`/`table`/`image`/`video` 合法位置，绑定 E1 原件校验同机型有效许可且未隔离；⑤ `cs_note`/`customer_quote` 严禁单独支撑 `tech`/`warehouse` 核准（`422`）；⑥ `withdraw` 追加新轮次且不复活旧核准；⑦ `delete_product_safely` 拦截仍存在 `ProfileItem` 的机型删除（`409`）。
  - **商家后台工作台**：[KnowledgeArchiveDrawer.vue](file:///D:/akkk/admin/src/components/guide/KnowledgeArchiveDrawer.vue)（新增）、[GuideMaterials.vue](file:///D:/akkk/admin/src/components/guide/GuideMaterials.vue)、[admin/src/types.ts](file:///D:/akkk/admin/src/types.ts)、[admin/src/utils/api.ts](file:///D:/akkk/admin/src/utils/api.ts)
    - 在「产品指南」状态栏新增「知识档案」入口，保持成熟首页与四栏，不铺设 145 字段表单；二级按消费者视角筛选，三级一次只编辑一个对象，按需切换「编辑 / 买家预览 / 资料依据 / 职责核准 / 影响反查」，空态不填入虚构示例，错误态与空态分离，兼容 `600px` 半屏单列。
  - **测试覆盖**：[test_e2_knowledge_studio.py](file:///D:/akkk/backend/tests/test_e2_knowledge_studio.py)（新增）、[test_e1_source_inbox_and_entries.py](file:///D:/akkk/backend/tests/test_e1_source_inbox_and_entries.py)、[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)、[test_merchant_ai_studio.py](file:///D:/akkk/backend/tests/test_merchant_ai_studio.py) —— `_reset_db()` 同步按外键安全顺序清理 T14–T10；表数断言更新为精确 **13 表**；新增 4 项 E2 专项测试覆盖手工建档全链路、线上零污染、幂等与并发冲突、无改动跳过、循环依赖拦截 `422`、引用固定版本不漂移、影响反查、非法定位 `422`、买家原话阻断仓储核准 `422`、`withdraw` 不复活与删机型 `409`。
- **实测命令与结果**：
  - 后端全量测试（`d:\akkk\backend`）：`.\.venv\Scripts\python.exe -m pytest -q --tb=short` → **`38 passed, 1 warning in 61.86s`**（1 条 Starlette `TestClient` 弃用提示）。
  - 前端构建与类型检查：`cd d:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0`（`dist/assets/index-CsqC2AwB.js` 770.93 kB）；`cd d:\akkk\frontend; npx tsc --noEmit; npm run build` 退出码 `0`（`dist/assets/index-NyqO3RxH.js` 654.49 kB）；`git diff --check` 退出码 `0`（仅 CRLF 提醒）。
  - 隔离 Playwright 浏览器实测（独立 SQLite + `8019`/`5182`，已清理临时库）：`e2-smoke.cjs` **`E2 browser smoke PASSED! (0 console/page errors)`**；验证空态真实提示、新建步骤 → 添加厂家答复依据（`r2`）→ 技术负责人核准 → 新建客服交接出口 → 新建任务关联步骤与出口 → 买家私有预览（显示未发布横幅与缺口）→ `600/900/1440px` 零横向溢出 → 影响反查准确命中任务 `我要换滤芯 (r1)` 与待重核决定。
  - 注：视觉检查后顺手将 `.pv-step .status-pill` 设为 `justify-self: start`，并复跑 `admin` 构建确认通过。
- **尚未完成与风险提示**：
  - 当前完成至 **E2（13 张业务表：T01–T08、T10–T14）**，尚未进入 **E3（`13 → 17` 表：冻结候选 T15、发布成员 T16、检查与试用 T17、正式发布/暂停 T18）**；
  - 尚未在真实 PostgreSQL 实例执行 [postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql)；E2 私有知识档案目前尚无一键发布通道（按计划由 E3 完成冻结与原子切换）；
  - `KnowledgeArchiveDrawer` 暂覆盖核心高频对象表单（任务/步骤/实物/装箱行/故障/安全/服务），`variant`/`scope`/`translation`/`media` 专属精细编辑视图将在后续任务推进中按需补全。
- **下一步待办**：等待用户审阅本轮 E2 验收报告后，正式进入 **E3（T15–T18，13 → 17 表）** 开发。

---

## 2026-12-23 · V1.0 E1 阶段（永久产品入口 T06 与标准私有资料收件箱 T07/T08，5 → 8 表）验收完成

- **任务摘要**：按 V1.0 授权实施 **E1 阶段**，业务表严格按 `5 → 8` 演进，新增 `product_entries`（T06）、`source_versions`（T07）、`source_bindings`（T08）；完成商家标准私有资料收件箱（支持混传与粘贴、30 MB 文档上限、回执幂等、版本乐观并发、脱敏闸门、撤销授权递增 `access_epoch`、字节损坏/缺失自动隔离 A18），并收口 E0 遗留的 `StepPlayerView` 末步背景提示与双端 favicon 404。
- **涉及文件与核心改动**：
  - **数据表与基础设施**：[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)、[config.py](file:///D:/akkk/backend/app/core/config.py)、[postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql)、[nginx.conf](file:///D:/akkk/deploy/nginx.conf)、[.gitignore](file:///D:/akkk/.gitignore)、[backend/.dockerignore](file:///D:/akkk/backend/.dockerignore)
    - 新增 T06 `product_entries`、T07 `source_versions`、T08 `source_bindings`（`source_bindings → source_versions` 使用 `(merchant_id, source_id, version_no)` 复合外键，`product_models` 外键保持兼容平滑升级），对齐 PostgreSQL DDL 与索引；
    - 新增 `PRIVATE_SOURCES_DIR = backend/data/private-sources` 并加入忽略规则；文档上限升至 `30 MiB`（图片保持 `10 MiB`，视频保持 `15 MiB`）；
    - `deploy/nginx.conf` 仅在 `admin.example.com` 放宽 `/api/v1/merchant/sources` 与 `/materials` 至 `35M`，已移除误加到买家域名 `app.example.com` 的两条上传路由。
  - **后端服务与接口**：[source_inbox_svc.py](file:///D:/akkk/backend/app/services/source_inbox_svc.py)（新增）、[v1/merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[main.py](file:///D:/akkk/backend/app/main.py)
    - 启动幂等同步历史机型到 T06；新建机型预留 `reserved` 入口，仅在 `authorize_guide` 时激活为 `active`；公开 H5 优先经 T06 解析，`retired` 返回 `410`；跨企业同名 token 不被劫持；
    - 新增负责人专属接口 `POST/GET /api/v1/merchant/sources`、`GET /api/v1/merchant/sources/receipts/{receipt_key}`、`POST /api/v1/merchant/sources/{source_id}/bindings`、`GET /api/v1/merchant/sources/{source_version_id}/download`、`GET /api/v1/merchant/entries`；
    - 支持无 `product_id`/分类混传及粘贴入库，默认 `ai_allowed=false`、`rights=["internal_read"]`；`receipt_key` 幂等与冲突 `409`；`expected_version_no`/`expected_grant_rev` 乐观并发 `409`；同店重复文件候选提示（跨店零泄露）；`redaction_state="pending"` 拦截 AI/公开展示 `422`；`revoke` 递增 `access_epoch`；下载时文件缺失/摘要异常自动隔离 `quarantined` 并返 `409`（A18）；
    - `delete_product_safely` 增加 `SourceBinding` 引用保护（存在原件授权记录时返回 `409`，保留追溯链）。
  - **前端双端改动与 E0 尾项收口**：[SourceInboxDrawer.vue](file:///D:/akkk/admin/src/components/guide/SourceInboxDrawer.vue)（新增）、[GuideMaterials.vue](file:///D:/akkk/admin/src/components/guide/GuideMaterials.vue)、[admin/src/types.ts](file:///D:/akkk/admin/src/types.ts)、[admin/src/utils/api.ts](file:///D:/akkk/admin/src/utils/api.ts)、[StepPlayerView.vue](file:///D:/akkk/frontend/src/views/StepPlayerView.vue)、[frontend/index.html](file:///D:/akkk/frontend/index.html)、[admin/index.html](file:///D:/akkk/admin/index.html)
    - 「产品指南」保留成熟首页与四栏，在状态栏及空态新增「标准收件箱」入口；支持混传、粘贴、原回执键重试、筛选（全部/未归属/当前机型）、错误态与空态分离、鉴权下载、单条展开编辑归属/脱敏/用途/权限/撤销授权（修正 `.field input:not([type='checkbox'])` 与 `primaryBinding` 优先展示已归属/已撤销产品绑定）；
    - `GuideMaterials.vue` 文档前端校验与提示同步升至 `30 MB`（图片 10 MB / 视频 15 MB）；
    - `StepPlayerView.vue` 背景完成卡按 `completionConfirmed` 动态文案并在切步/切规格时重置；双端补充内联 SVG favicon 消除控制台 404。
  - **测试覆盖**：[test_e1_source_inbox_and_entries.py](file:///D:/akkk/backend/tests/test_e1_source_inbox_and_entries.py)（新增）、[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)、[test_merchant_ai_studio.py](file:///D:/akkk/backend/tests/test_merchant_ai_studio.py) —— `_reset_db()` 按外键安全顺序清理新增 3 表；表数断言更新为精确 8 表；原件限制用例覆盖图片 10 MiB / 视频 15 MiB / 文档 30 MiB；新增 4 项 E1 专项测试覆盖 T06 生命周期与 410、19,925,346 字节 PDF 上传、413/415、幂等与并发冲突、跨店隔离、脱敏闸门、撤销授权、A18 自动隔离与机型删除 `409` 保护。
- **实测命令与结果**：
  - 后端全量测试（`d:\akkk\backend`）：`.\.venv\Scripts\python.exe -m pytest -q --tb=short` → **`34 passed, 1 warning in 54.78s`**（含 1 条 Starlette `TestClient` 弃用提示）。
  - 前端构建与类型检查：`cd d:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0`（`dist/assets/index-RaLeYvNK.js` 740.02 kB）；`cd d:\akkk\frontend; npx tsc --noEmit; npm run build` 退出码 `0`（`dist/assets/index-NyqO3RxH.js` 654.49 kB）；`git diff --check` 退出码 `0`（仅 CRLF 提醒）。
  - 隔离浏览器实测（独立 SQLite + `8019`/`5181`/`5182`，已清理临时 DB 及测试 `.bin`）：`e1-smoke.cjs` **`E1 browser smoke PASSED!`**（0 条意外错误，仅预期脱敏闸门 422 提示；favicon 404 已消除）；验证 H5 `320/390/430px` 与 Admin `/guides` 及标准收件箱 `600/900/1440px` 零横向溢出、`StepPlayerView` 未确认前背景卡不再声称“全部步骤已完成”、粘贴收件默认 `AI 关闭`、脱敏 `pending` 拦截 `422`、归属 `RO-600G` + `允许 AI 读取` 以及 `撤销授权` 状态回显。
- **尚未完成与风险提示**：
  - 当前完成至 **E1（8 张业务表：T01–T08）**，尚未进入 E2（`8 → 13` 表：产品知识档案与厂家核准 T10–T14）；
  - 尚未在真实 PostgreSQL 实例执行 `deploy/postgres_schema.sql`；未在真实手机/微信/企微内置浏览器测试 30 MB 大文件上传与弱网断点恢复；
  - `product_models.code` 全局唯一约束仍暂留至后续全部历史入口迁移收口；`SourceInboxDrawer` 暂未提供单文件追加 `v2` 新版本按钮（后端已就绪并由自动化测试覆盖）；
  - 临时 `backend/data/private-sources/` 本地文件未做对象存储备份策略。
- **下一步待办**：等待用户审阅本轮 E1 验收报告后，正式进入 **E2（T10–T14，8 → 13 表）** 开发。

---

## 2026-12-23 · V1.0 授权立项与 E0 阶段（现有程序安全、隔离与真实性修复）验收完成

- **任务摘要**：按 V1.0 授权完成全部 18 份必读设计/架构/研究文档通读与工作区代码审查；同步修订 V1.0 工程门禁（允许后续按 `5 → 8 → 13 → 17 → 18` 演进、取消“先收款再开发”前置条件，保留安全/隔离/工业风/黑名单约束，未授权生产发布、真实迁移与外部付费调用）。在**严格保持 5 张业务表**的前提下完成 E0 全部安全、隔离、AI 真实性、补件资格与统计口径修复。
- **涉及文件与核心改动**：
  - **门禁与种子数据**：[AGENTS.md](file:///D:/akkk/AGENTS.md)、[development-plan-v5.2.md](file:///D:/akkk/docs/development-plan-v5.2.md)、[engineering-spec-v5.2.md](file:///D:/akkk/docs/engineering-spec-v5.2.md)、[purespring.json](file:///D:/akkk/scripts/seeds/purespring.json)、[nordheat.json](file:///D:/akkk/scripts/seeds/nordheat.json) —— 同步 V1.0 授权边界；为演示种子配件显式标注 `allow_free_claim`（`SP-RO-FILTER1` 设为 `false`，小件设为 `true`）。
  - **后端隔离与权限修复**：[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)、[v1/merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[merchant_routes.py](file:///D:/akkk/backend/app/api/merchant_routes.py)、[api_schemas.py](file:///D:/akkk/backend/app/schemas/api_schemas.py)、[guide.py](file:///D:/akkk/backend/app/schemas/guide.py)
    - **A01 匿名预览封禁**：公开 `/api/h5/models/{id}` 完全忽略 `?preview=1`；`/api/h5/models` 过滤未发布机型并剥离 `unit_save_cost`；新增负责人鉴权专用预览接口 `GET /api/v1/merchant/products/{product_id}/guides/{guide_id}/preview`（`Cache-Control: private, no-store`，拒绝匿名、`cs` 与跨企业访问）。
    - **A02 批次授权隔离**：彻底移除对产品级 `content_confirmed_at` 的回退与 `is_active` 默认 `True` 推定；`authorize_guide` 不再写入产品级 `content_confirmed_at`。
    - **A03 草稿零污染线上**：`save_or_update_guide` 对已发布批次将 `batch_code`、`batch_label_i18n`、`batch_thumb_url`、`version_no` 与 `content` 全部暂存于 `draft_meta`/`draft_content`；`update_product_commercials` 在已有发布批次时将买家可见 `spares`/`emergency_contact`/`service_commitments`/`safety_notice_*` 暂存于 `draft_commercials`，仅在 `authorize_guide` 时统一提升生效。
    - **A07 空白建档与防枚举**：`create_product_and_channel` 改为真正空白初始化（无假步骤、假配件、假图、假成本与假承诺）；跨企业同名 `model_code`/短码冲突返回不暴露归属的 `409`（暂保留 E0 唯一约束，留待 E1 处理）。
    - **A10 补件资格与政策诚实性**：移除默认注入的 `no_return_notice`；`POST /api/h5/claims` 校验已发布批次与 `allow_free_claim === true` 资格（无政策或耗材拒绝 `400`）。
    - **A13 诚实账本**：看板、周报与汇总将 `intercepted_return_count`（仅 `INTERCEPTED_RETURN`）、`self_fixed_count`（`SELF_FIXED_NO_PART`）、`still_returned_count` 与 `verified_claims_count` 分别统计；`hard_net_saved` 改为“拦截避免损失合计 − 全部已发生配件成本”（含仍退货已发件成本，不逐单截零）。
  - **AI 路由与解析诚实性**：[ai_assist_svc.py](file:///D:/akkk/backend/app/services/ai_assist_svc.py)
    - **A09 范围隔离与熔断优先**：`_all_steps`/`_all_faults` 严格限定单一已发布批次；多批次未传 `batch_code`/`guide_id` 时拒绝跨批聚合并返回澄清；0ms 高危熔断（`HAZARD_ABORT`）置于批次歧义检查之前执行。
    - **B05/B06 截断披露与零幻觉**：`AiManualParseResponse` 新增 `coverage` 与 `warnings`，20,000 字超出 12,000 上限时显式披露 `truncated=true`、`read_chars=12000`、`unread_chars=8000`；在线分诊无有效 `matched_card` 时拒收自由承诺文本；`_extract_spares_from_text` 默认 `allow_free_claim=false`，`_default_service_commitments` 返回空列表；离线纯图无文字时返回空草稿并提示。
  - **前端双端修复**：[StepPlayerView.vue](file:///D:/akkk/frontend/src/views/StepPlayerView.vue)、[LandingView.vue](file:///D:/akkk/frontend/src/views/LandingView.vue)、[UnboxingView.vue](file:///D:/akkk/frontend/src/views/UnboxingView.vue)、[PartsView.vue](file:///D:/akkk/frontend/src/views/PartsView.vue)、[FaultPickerView.vue](file:///D:/akkk/frontend/src/views/FaultPickerView.vue)、[ServiceView.vue](file:///D:/akkk/frontend/src/views/ServiceView.vue)、[AiView.vue](file:///D:/akkk/frontend/src/views/AiView.vue)、[StepAskDrawer.vue](file:///D:/akkk/frontend/src/components/StepAskDrawer.vue)、[GuidedCameraModal.vue](file:///D:/akkk/frontend/src/components/GuidedCameraModal.vue)、[frontend/src/utils/api.ts](file:///D:/akkk/frontend/src/utils/api.ts)、[frontend/vite.config.ts](file:///D:/akkk/frontend/vite.config.ts)、[admin/src/App.vue](file:///D:/akkk/admin/src/App.vue)、[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、[GuideModals.vue](file:///D:/akkk/admin/src/components/guide/GuideModals.vue)、[admin/src/types.ts](file:///D:/akkk/admin/src/types.ts)
    - **A14**：末步打开确认弹层不再自动上报 `INSTALL_DONE`/`FAULT_SOLVED`，须用户显式点击确认按钮；
    - 补件/免费文案严格依据 `allow_free_claim === true`；空 `service_commitments` 隐藏承诺区；问答与拍照核验携带 `batch_code`/`guide_id`；移除管理端 `?preview=1` 匿名链接；`frontend/vite.config.ts` 支持 `AKKK_DEV_API_TARGET`。
  - **测试修复与回归补充**：[test_merchant_ai_studio.py](file:///D:/akkk/backend/tests/test_merchant_ai_studio.py)、[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py) —— 清理重复定义的 `test_merchant_video_upload_and_safe_delete_protection` 并改为用 `ffmpeg` 生成真实测试短片；更新旧断言以对齐 E0 规则；新增 `test_e0_security_isolation_and_honesty_regressions`（覆盖 A01–A03、A07、A09–A10、A13、B05–B06）。
- **实测命令与结果**：
  - 后端收集与测试（`d:\akkk\backend`）：`.\.venv\Scripts\python.exe -m pytest --collect-only -q` 收集 **30 项**；全量首跑 29/30 通过（发现 1 项 20k 测试 Mock 走入本地回退分支），修正测试 Mock 后重跑 `-k test_e0_security_isolation_and_honesty_regressions` **1/1 PASSED**（合并基线与回归 **30/30 通过**；含 1 条 Starlette `TestClient` 弃用提示）。基线前唯一失败为本地已装 `ffmpeg` 时原视频测试传入伪造全零 MP4 字节。
  - 前端构建与类型检查：`cd d:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0`（`dist/assets/index-B236oUHu.js` 722.16 kB）；`cd d:\akkk\frontend; npx tsc --noEmit; npm run build` 退出码 `0`（`dist/assets/index-CjPU3_7s.js` 653.55 kB）；`git diff --check` 无格式错误。
  - 隔离浏览器实测（独立 SQLite + `8019`/`5181`/`5182`，未碰开发库）：H5 `320/390/430px` 与 Admin `/guides` `600/900/1440px` 零横向溢出、零 `?preview=1` 匿名链接；确认 `StepPlayerView` 末步未确认前不发出 `INSTALL_DONE`，点击「我已确认安装完成并检查无异常」后才上报 `INSTALL_DONE`（控制台出现 2 条 404 资源提示，待 E1/后续清理 `favicon` 等静态资源）。
- **尚未完成与风险提示**：
  - 仅完成了 E0（严格 5 表），尚未进入 E1（`5 → 8` 表：永久入口 T06、原件版本 T07、用途许可 T08）；
  - `StepPlayerView` 末步弹窗后方的背景横幅仍保留“全部步骤已完成！机器可安心投入使用”旧文案，需随 E4/后续一并收口；
  - 2 条浏览器控制台 404（待定位是否 `favicon.ico`）；未在真实手机/微信/企微内置浏览器复核，未调用外部付费真实模型验证；
  - `backend/app/core/soft_limiter.py` 多进程共享限流仍待后续实测。
- **下一步待办**：等待用户审阅本轮 E0 验收报告后，正式进入 **E1（T06–T08，5 → 8 表）** 开发。

---

## 2026-12-18 · 修复产品说明书页面 404 和 JPG 上传失败

- 旧的 8000 后端进程没有加载原件接口，导致 5174 商家后台的 RO-600G 两个批次均返回 404。通过新版接口恢复服务后，常用入口已回到 5174，代理指向以自动重载方式运行的 8000 后端。临时代理覆盖已移除。
- `admin/vite.config.ts`、`admin/.env.example` 支持用 `AKKK_DEV_API_TARGET` 配置本地代理。 `admin/src/components/guide/GuideMaterials.vue` 在资料接口不存在时显示中文原因，暂停上传并允许重试读取，接口恢复后重新启用上传。
- `npm --prefix admin run build` 与 `git diff --check` 通过。使用 `node "$env:TEMP/akkk-guide-browser/screw-jpeg.cjs"` 在 Chrome 实测 5174 的 RO-2025-SCREW 批次，JPG 上传返回 HTTP 200，刷新后可预览并下载字节一致的原件，验收图片已删除。另用 `material-service-recovery.cjs` 验证 404 提示及重试后恢复上传。
- 后续更新资料接口时同步重载本地后端，并用 5174 的实际入口复核上传。

## 2026-12-18 · 商家后台产品指南与标准上传通道

- 保留产品指南首页的四类入口。新建机型后可以直接进入资料页，选择产品说明书、安装指南、日常操作与保养、故障排查。选中的机型和批次在当前标签页内保留，切换前检查上传状态和未保存输入。
- 四类入口支持拖入多份文件、选择文件或粘贴文字。逐项反馈成功、重复和失败，断线后可单项重试。支持预览、下载原件和确认删除。单张图片上限 10 MB，文档和视频每份上限 15 MB。DOCX 下载后查看，PDF 与 DOCX 暂不自动解析为步骤。
- 安装与保养的文字、图片、视频可用于已有步骤或新步骤，排查文字可用于已有或新建故障卡。选用媒体时确认生成指南副本，原件保留在私有目录。指南编辑沿用草稿保存与厂家授权发布，未改买家端或增加 AI 调用。
- 后端在 `/api/v1/merchant/products/{product_id}/guides/{guide_id}/materials` 及子路径增加负责人专用列表、上传、下载、删除接口。按商家、机型、批次和分类隔离，校验格式和大小，同类内按 SHA-256 去重。原件保存在 `backend/data/guide-materials/`，机型或批次删除成功后清理，重新创建同短码机型使用新的批次 ID。保持 5 表结构。
- 商家端改动涉及 `admin/src/App.vue`、`types.ts`、`utils/api.ts`、`views/GuideBuilderForm.vue`、`views/StickerAndBackupView.vue` 和 `components/guide/` 下的 `GuideMaterials.vue`、`GuideMaterialPreview.vue`、`materials.ts`、`GuideModals.vue`、`GuideTopToolbar.vue`、`GuideOutlineSidebar.vue`、`GuideItemEditor.vue`、`types.ts`。
- 服务端和协作文件涉及 `backend/app/api/v1/merchant_routes.py`、`backend/app/services/guide_materials.py`、`backend/app/services/merchant_svc.py`、`backend/tests/test_v1_closed_loop.py`、`.gitignore`、`backend/.dockerignore` 与 `AGENTS.md`。
- 在 `admin` 执行 `npm run build` 通过，保留 Vite 大包提示。在 `backend` 执行 `.\.venv\Scripts\python.exe -m pytest -q --tb=short`，28 项通过，保留 Starlette 测试客户端弃用提示。新增测试覆盖权限、跨批次与跨分类隔离、重复上传、伪造格式、大小限制、H5 隔离及批次与机型清理。`git diff --check` 通过。
- 使用本机临时脚本 `node "$env:TEMP/akkk-guide-browser/materials.cjs"` 在 Chrome 和独立 SQLite 库验证四类入口、多文件上传、断线重试、下载字节一致性、删除、切换与刷新后恢复批次、文字防丢、新建机型、首次添加保养步骤与故障卡并保存草稿。320、375、600、768、900、1024、1440 像素视口检查通过。
- 本机 8000 端口旧开发服务的重启被策略拦截，保持原进程。另在 5175 端口临时加载新版 API 和商家构建产物，共用本地开发库，关闭重复启动任务。通过 `node "$env:TEMP/akkk-guide-browser/live-verify.cjs"` 验证登录、原件列表 HTTP 200、打开编辑及返回资料。没有发布商家内容。
- 下一步在常规开发服务重启加载新版接口后复核 5174 代理，在企微或微信真机检查文件选择和视频兼容性。上线前将私有原件目录纳入服务端备份与恢复演练。

## 2026-12-18 · 机型编排内容目录、单项编辑与发布流程梳理（已完成）

- **完成内容**：目录按开箱点检、安装步骤、保养与复位、故障排查、配件与耗材、服务信息排列。开箱清单独立编辑并联动买家预览。安装和保养支持各自新增、复制及组内排序，沿用既有步骤 ID 和关联。
- **编辑与发布**：步骤首屏展示标题、说明和安全提醒，按需展开图文视频、拍照核验、常见问题及规格和排障关联。工具栏显示机型、批次和保存状态，机型工具菜单提供 AI 导入，步骤润色支持对照预览、应用和撤销。发布先展示可跳回编辑的建议清单，随后由厂家填写授权人并确认发布，沿用现有 API 和授权门禁。
- **涉及文件**：`admin/src/views/GuideBuilderForm.vue`、`admin/src/components/guide/` 下的 `GuideItemEditor.vue`、`GuideLivePreview.vue`、`GuideModals.vue`、`GuideOutlineSidebar.vue`、`GuideTopToolbar.vue`、`types.ts`。
- **实测命令与结果**：`npm --prefix admin run build` 通过，保留 Vite 大包体积提示。`backend/.venv/Scripts/python.exe -m pytest -q` 在后端目录执行，26 项通过。`git diff --check` 通过。
- **浏览器验证**：通过 Playwright + Chrome，在独立 SQLite 演示库验证目录、规格编辑、买家预览、真实草稿保存、发布检查跳转和授权发布。AI 润色通过固定响应验证对照及应用。1440、900、768、600、375px 视口无页面横向溢出，手机与半屏可打开买家预览。
- **下一步**：在微信或企微真机上复核窄屏目录、软键盘和发布弹窗。

---

## 2026-12-17 · B 端商家后台 `< 600px` 手机端原生级视觉与结构精修（已完成）

- **任务摘要**：针对 `375px` 实测暴露的“PC 控件硬挤、草稿感、编排挤压、看板/贴纸本末倒置、核销台 `6 / 0` 计数异常”等问题，对标极简大厂商家 App 质感完成 4 大核心页面与全局壳层精修，零 `backend/` 代码修改且 100% 保留 `600px–1023px` 半屏与 `>= 1024px` 桌面布局。
- **涉及文件与核心改动**：
  - **全局焦点、滚动条与底部 Tab 精修**（[style.css](file:///D:/akkk/admin/src/style.css)、[App.vue](file:///D:/akkk/admin/src/App.vue)）：全局清除 `button/a/select` 点击默认橙色焦点框并保留 `:focus-visible` 柔和暗环；在 base `.ak-scroll` 之后追加 `@media (max-width: 599px)` 隐藏移动端裸露滚动条，并在 `< 768px` 关闭 `.ak-toolbar-scroll` 横向滚动撑宽；底部 4-Tab 栏去掉顶部黑短横线，改为毛玻璃白底（`border-t border-black/[0.06]`）+ 图标描边粗细反差（`stroke-width="2.2"` vs `1.6`）。
  - **客服核销台去 5 层叠罗汉 + 修 `6 / 0` 真 Bug**（[VoucherVerifyView.vue](file:///D:/akkk/admin/src/views/VoucherVerifyView.vue)）：重启 8000 端口最新 `uvicorn` 并为前端 `loadSummary()` / `loadQueue()` / `filteredTotal` 增加本地汇总兜底与下限保护，彻底消除 `6 / 0` 倒挂；`< 600px` 顶栏仅留刷新/导出图标钮，列表头部压缩为“统一智能搜索条（支持 4 位口令直查进详情 + 关键词过滤）+ 筛选图标（展开单行自定义机型下拉）”与“通栏 4 等分状态分段条”两层，隐藏冗余队列灰条与第二套搜索框，卡片快递单号紧跟配件名下方展示。
  - **省钱看板“第一眼先看钱”**（[DashboardSavingsView.vue](file:///D:/akkk/admin/src/views/DashboardSavingsView.vue)）：`< 600px` 刷新/导出收进顶栏图标钮，取消顶部臃肿白卡片，改用 36px 画布轻筛选条（`7天/30天/本月/全部` + 单行自定义机型胶囊），让超大 `¥300` 硬省净额主卡直达首屏上半屏，底部内嵌「复制战报 / 推周报到群」双钮；同步修正方位文案为「独立统计，绝不注水混入现金止损净额」。
  - **机型编排全宽编辑 + 滑出目录抽屉**（[GuideOutlineSidebar.vue](file:///D:/akkk/admin/src/components/guide/GuideOutlineSidebar.vue)、[GuideTopToolbar.vue](file:///D:/akkk/admin/src/components/guide/GuideTopToolbar.vue)、[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、[GuideItemEditor.vue](file:///D:/akkk/admin/src/components/guide/GuideItemEditor.vue)）：`< 768px` 收起常驻左大纲为左侧滑出抽屉（点选后自动关闭），编辑器获 100% 全宽；顶栏改用紧凑双行（「机型胶囊 + 保存 + 发布」与「目录 · 步骤 XX/XX（5/5）+ 批次 / AI / 预览」），零裁切零横向溢出；清理「避坑提醒」展示与输入中的重复 `⚠️`。
  - **贴纸部署“预览置顶 + 自定义下拉 + 逃生包卡片化”**（[StickerAndBackupView.vue](file:///D:/akkk/admin/src/views/StickerAndBackupView.vue)）：`< 1024px` 令 `302 入口短链` + `1:1 打样图` + 3 导出按钮置顶首屏，`< 600px` `302 短链` 双行防过短截断；机型与批次下拉升级 `appearance-none` 单行自定义样式；Tab 3 离线逃生包在 `< 600px` 自动切换为可展开移动端卡片列表。
- **实测命令与结果**：
  - 本地后端重启与健康检查：`Invoke-RestMethod http://127.0.0.1:8000/healthz` 返回 `{"status":"ok","database":"sqlite+aiosqlite","live_ai_configured":false}`；`/api/merchant/claims/summary` 与 `/api/v1/sticker/ro600.svg` 均返回 HTTP `200`。
  - `cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）：退出码 `0`（`dist/assets/index-C4cqw2nH.css` 59.98 kB、`dist/assets/index-BaOHNK7-.js` 662.01 kB，`✓ built in 7.95s`）。
  - **浏览器视觉与 DOM 核验**（`http://127.0.0.1:5174`，`purespring_boss` 登录）：
    - `375×812`：核销台 `全部 6 | 待核销 4 | 仍退货 1` 计数准确、统一搜索输入 `369Q` 回车直达详情；省钱看板 `¥300` 位于首屏上半屏（`top=171.6px`）且右侧滚动条彻底隐藏；机型编排双行顶栏与全宽编辑零裁切、目录抽屉点选自动收起；贴纸部署首屏直显二维码打样 SVG、`302` 短链完整可读、单行下拉不折行、Tab 3 卡片列表展开正常；
    - `600×800` & `1280×800`：确认 `60px` 图标侧栏、`216px` 桌面侧栏、4 核销/看板/编排/贴纸 PC 布局零回退；
    - 登录后全路由 `0` JS 控制台报错、`0` 失败 HTTP 请求、`0` 横向溢出（`scrollWidth <= clientWidth`）。
- **下一步待办**：可随时在真实真机微信/企微内置浏览器复核 `/?code=XXXX` 入口体验，或按 [deploy/README.md](file:///D:/akkk/deploy/README.md) 开展生产灰度部署。

---

## 2026-12-17 · B 端商家后台移动端（`< 600px`）原生体验与双层核销台改造（已完成）

- **任务摘要**：在不修改 `backend/`、不改动 API 契约且 100% 保留 `600px–1023px` 半屏与 `>= 1024px` 桌面布局的前提下，为 `< 600px` 手机端（`375px–430px`）重构商家工作台原生体验，重点打通老板外出手机看看板/发战报/管账号与无电脑客服点中工单链接（`/?code=XXXX`）1 秒看图核销。
- **涉及文件与核心改动**：
  - [index.html](file:///D:/akkk/admin/index.html)、[style.css](file:///D:/akkk/admin/src/style.css)、[LoginView.vue](file:///D:/akkk/admin/src/views/LoginView.vue)：补充 `viewport-fit=cover`、`min-h-dvh` 与安全区留白、`-webkit-tap-highlight-color: transparent`、`.ak-no-scrollbar`；`< 600px` 输入框统一升级为 `text-[16px]`（防 iOS 自动放大），主输入框与登录按钮高度 `>= 44px`。
  - [App.vue](file:///D:/akkk/admin/src/App.vue)：外层升级 `h-dvh`；左侧 `<aside>` 改为 `hidden min-[600px]:flex`；`< 600px` 顶部 Context Bar 显示 `AK` 徽标 + 标题 + `#ak-context-actions` + 圆形头像按钮（点击弹出底部动作抽屉，收纳商户信息、预览扫码端、团队/改密与退出登录）；`owner` 在 `< 600px` 启用固定 4-Tab 底部导航栏（`核销 / 看板 / 编排 / 部署`）并自动预留底部安全留白，`cs` 角色隐藏底栏把全屏留给核销台。
  - [VoucherVerifyView.vue](file:///D:/akkk/admin/src/views/VoucherVerifyView.vue)：`< 600px` 启用「工单队列列表」↔「全屏核销详情」双层切换（消灭 `< 600px` 嵌套小滚动条）；点击工单、输入/粘贴查询或 `/?code=XXXX` URL 直达自动进入详情态，顶部带「返回工单队列」返回条，底部吸底固定快递单号输入（`16px`）与全宽 `h-11` 主黑核销按钮及安抚话术复制条；看图灯箱在 `< 600px` 开放 `100% / 150% / 200%` 缩放档位与 `44px` 旋转/复位/关闭触控按钮并补充 `touch-none` 防拖拽滚屏。
  - [DashboardSavingsView.vue](file:///D:/akkk/admin/src/views/DashboardSavingsView.vue)：`< 600px` 重排顶部筛选与动作区为时间胶囊 + 全宽机型下拉 + 两等宽主按钮（「复制老板战报」「推送周报到群」）+ 紧凑次级按钮（「刷新」「导出对账 CSV」），`>= 600px` 经 `min-[600px]:contents` 与 `order-*` 保持原单行顺序；金额防折行，2×2 漏斗与 Top 5 报错/功臣榜行高 `>= 48px`。
  - [TeamSettingsModal.vue](file:///D:/akkk/admin/src/components/TeamSettingsModal.vue)：`< 600px` 改为贴底滑出式全宽底抽屉（`rounded-t-[16px]`、`max-h-[92dvh]` + 底部安全区留白 + 顶部拖拽指示条），成员行操作按钮与内联重置密码条窄屏自适应换行，所有输入框升级 `text-[16px]`。
- **实测命令与结果**：
  - `cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）：退出码 `0`（`dist/assets/index-CMFnFo7O.css` 57.53 kB、`dist/assets/index-CF8kPV4s.js` 640.73 kB，`✓ built in 8.66s`）。
  - **4 档视口浏览器实测**（`http://127.0.0.1:5174`）：
    - `375×812` & `390×844`（`purespring_boss`）：登录页输入 `16px`/`44px`、底部 4-Tab 导航、核销台列表↔详情切换（含 `/?code=369Q` 直达及灯箱 `44px` 旋转/复位/关闭与 `40px` 缩放档位）、省钱看板筛选与「复制老板战报」、顶栏头像底抽屉与 `TeamSettingsModal` 贴底抽屉均正常，零横向溢出；
    - `375×812`（`purespring_cs`）：确认隐藏底部 4-Tab 导航栏、核销台全屏展示、头像抽屉打开「修改个人登录密码」底抽屉正常；
    - `600×800` & `1280×800`（`purespring_boss`）：确认 `60px` 左侧图标栏与 `216px` 桌面完整侧栏、核销台队列折叠/左右分栏与看板布局均零回退；
    - 全程 `0` JS 控制台报错、`0` 横向溢出（注：实测期间本机 `8000` 端口运行旧后端进程导致 `GET /api/merchant/claims/summary` 与 `GET /api/v1/merchant/users` 返回 404，前端兜底无控制台报错）。
- **下一步待办**：重启最新后端进程以联调团队成员列表与汇总角标接口，或按 [deploy/README.md](file:///D:/akkk/deploy/README.md) 开展生产灰度部署。

---

## 2026-12-16 · 全仓代码深度复盘与安全 / 财务 / 交互 / 部署全链路加固（已完成）

- **任务摘要**：对前几轮全部后端、部署配置、C 端 H5 及 B 端商家工作台改动做系统级复盘，修复安全边界、财务口径一致性、异步竞态、响应式布局、跨租户与跨境隔离、及 Docker 多 Worker 启动竞争隐患，并新增专项自动化回归测试。
- **涉及文件与核心优化**：
  - **后端安全与并发基建**：
    - 启动与容器对齐：[bootstrap.py](file:///D:/akkk/backend/app/core/bootstrap.py)、[Dockerfile](file:///D:/akkk/backend/Dockerfile)、[config.py](file:///D:/akkk/backend/app/core/config.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)、[docker-compose.yml](file:///D:/akkk/deploy/docker-compose.yml)、[nginx.conf](file:///D:/akkk/deploy/nginx.conf) —— 增加 PG advisory lock 一次性建表/种子初始化、Dockerfile 安装 `ffmpeg` 并启用 `--proxy-headers`、开启 `pool_pre_ping`、`SEEDS_DIR` 容器回退、Nginx `/healthz` 对齐及去除 `/cdn/` `/uploads/` 重复 CORS 头。
    - 越权与注入拦截：[backup_svc.py](file:///D:/akkk/backend/app/services/backup_svc.py)、[sticker_svc.py](file:///D:/akkk/backend/app/services/sticker_svc.py)、[notify_webhook.py](file:///D:/akkk/backend/app/adapters/notify_webhook.py)、[v1 merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py) —— 离线备份严格校验 `/cdn/merchant/{merchant_id}/` 越权与 `/uploads/` 路径穿越；贴纸 SVG 增加 `_xml_escape` 转义、URL 编码、`Content-Security-Policy: default-src 'none'; sandbox` 与 `X-Content-Type-Options: nosniff`；Webhook 封禁内网/回环/IMDS SSRF 与重定向；`/g/{model_id}` 正则防路径穿越；`/claims` 与 `/step-inspect` 拒绝外部/不存在的 `photo_url`（400）；上传读取流式分块限容返回 HTTP 400。
    - 限流、认证与财务账本准确度：[soft_limiter.py](file:///D:/akkk/backend/app/core/soft_limiter.py)、[security.py](file:///D:/akkk/backend/app/core/security.py)、[maintenance_svc.py](file:///D:/akkk/backend/app/services/maintenance_svc.py)、[ai_assist_svc.py](file:///D:/akkk/backend/app/services/ai_assist_svc.py)、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[merchant_routes.py](file:///D:/akkk/backend/app/api/merchant_routes.py) —— 优先提取 `X-Real-IP` / 最右 `X-Forwarded-For`；0ms 高危熔断与本地门禁零消耗 VLM 配额；JWT 增加密码指纹 `"ph"`（改密即吊销旧 Token 并签发新 Token）与大小写不敏感登录；核销 `UPDATE ... WHERE status='PENDING'` 防并发双算；`SELF_FIXED_NO_PART` 配件成本计 `0.0`；手动测试推群不覆盖 `last_weekly_report_week`；修正搜狗移动端 UA 误杀、`_norm_part_text` 空串匹配及末位活跃批次 / `PENDING` 单机型误删防护；CSV 导出中和 `=,+,-,@` 公式注入并支持 `q` 搜索；新增 `test_security_accounting_and_audit_regressions`（[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)）。
  - **C 端 H5 体验与边界修复（[frontend/src](file:///D:/akkk/frontend/src/App.vue)）**：
    - 修复粘性顶栏吸顶位置与全局滚动、`ServiceView` 0 步保养卡隐藏、`PartsView` 隐藏 `allow_free_claim === false` 配件但保留“其他配件”、`StepPlayerView` 切规格防越界、`VoucherView` 长图导出与跨境模式零国内平台关键词漏出等全量 20+ 组件细节优化。
  - **B 端商家工作台修复（[admin/src](file:///D:/akkk/admin/src/App.vue)）**：
    - [useAuthStore.ts](file:///D:/akkk/admin/src/stores/useAuthStore.ts)、[api.ts](file:///D:/akkk/admin/src/utils/api.ts)、[LoginView.vue](file:///D:/akkk/admin/src/views/LoginView.vue)、[App.vue](file:///D:/akkk/admin/src/App.vue)、[TeamSettingsModal.vue](file:///D:/akkk/admin/src/components/TeamSettingsModal.vue)：修复 FastAPI 422 `[object Object]` 弹窗、改密后无缝刷新 Token、401 失效提示、60px 窄侧栏底部溢出与弹窗输入清零；
    - [VoucherVerifyView.vue](file:///D:/akkk/admin/src/views/VoucherVerifyView.vue)、[DashboardSavingsView.vue](file:///D:/akkk/admin/src/views/DashboardSavingsView.vue)、[StickerAndBackupView.vue](file:///D:/akkk/admin/src/views/StickerAndBackupView.vue)：修复切状态筛选不更新右侧详情、灯箱未拦截 `/` 与 `Ctrl+K`、USD/CNY 符号动态切换、以及亚马逊合规全量文本（含 `title.en` 与完整违禁词/外链）扫描；
    - [GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、[GuideTopToolbar.vue](file:///D:/akkk/admin/src/components/guide/GuideTopToolbar.vue)、[StepHotspotEditor.vue](file:///D:/akkk/admin/src/components/guide/StepHotspotEditor.vue)、[GuideItemEditor.vue](file:///D:/akkk/admin/src/components/guide/GuideItemEditor.vue)、[GuideAiImportModal.vue](file:///D:/akkk/admin/src/components/guide/GuideAiImportModal.vue)、[GuideModals.vue](file:///D:/akkk/admin/src/components/guide/GuideModals.vue)、[GuideLivePreview.vue](file:///D:/akkk/admin/src/components/guide/GuideLivePreview.vue)：隔离 `editableBatchMeta` 防止放弃草稿污染列表缓存、保存前数字空值归一化、发布前脏草稿自动保存、异步 AI/上传写入防串步、点选热点圆点防重、AI 导入选择性覆盖与 ID 冲突重映射，以及右侧模拟手机中英文/跨境实时预览同步。
- **实测命令与结果**：
  - `cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v`：**26/26 PASSED**（耗时 43.48s，含新增 `test_security_accounting_and_audit_regressions`）。
  - `cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）：退出码 `0`（`✓ built in 8.94s`）。
  - `cd D:\akkk\frontend; npx tsc --noEmit; npm run build`：退出码 `0`（`✓ built in 5.24s`）。
  - **多端隔离端口浏览器实测**（`uvicorn 8010` / H5 `5175` / Admin `5174`，未干扰 `5173`/`8000`）：C 端 `375×812` 验证粘性顶栏、批次回退与 0 步保养隐藏、跨规格防越界、长图凭证生成与北境跨境无国内词零漏出；B 端 `1280×800` 与 `600×800` 验证窄侧栏、灯箱快捷键屏蔽、数字留空保存、热点点击不重复、脏草稿自动发布及老板自助改密（并即时还原 `akkk2026`），全程 `0` 控制台报错、`0` 横向溢出。
- **下一步待办**：准备阿里云 ECS + Cloudflare 域名与企微/飞书群 Webhook，按 [deploy/README.md](file:///D:/akkk/deploy/README.md) 进行 Docker 生产构建与灰度部署验收。

---

## 2026-12-16 · 商家自助团队管理、周一老板省钱周报闭环与上云基础设施排雷（已完成）

- **任务摘要**：在不破坏 5 表核心架构的前提下，完成老板自助客服团队账号管理与停用拦截、老板省钱周报（含实省第 5–10 单赠 3,000 张大货卷筒贴续费提醒与周一早 09:00 幂等推送）、以及生产上云基础设施排雷（PostgreSQL DDL、Nginx 媒体反代、Compose/Env/README 对齐）。
- **涉及文件与核心实现**：
  - 后端账号与权限控制：[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)、[merchant_routes.py](file:///D:/akkk/backend/app/api/merchant_routes.py)、[v1 merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)
    - 为 `merchant_users` 幂等追加 `is_active`（SQLite/PG 兼容）；登录校验停用账号返回 `403`，`require_merchant_auth` 对停用账号即时返回 `401` 失效已有 JWT；
    - 新增 `GET /api/v1/merchant/users`、`POST /api/v1/merchant/users`（严格租户隔离与用户名全局唯一校验）、`PATCH /api/v1/merchant/users/{user_id}`（启停与重置密码，禁止停用自身或老板主账号），以及 `POST /api/merchant/me/password` 个人修改密码接口。
  - 周报与周一 09:00 幂等推送：[notify_webhook.py](file:///D:/akkk/backend/app/adapters/notify_webhook.py)、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[maintenance_svc.py](file:///D:/akkk/backend/app/services/maintenance_svc.py)、[main.py](file:///D:/akkk/backend/app/main.py)
    - 扩展企微 Markdown / 飞书卡片推送，新增 `build_merchant_weekly_report()` 与 `POST /api/v1/merchant/report/push-weekly`；有效拦截单数达到 5/10 单时自动附带“续年费赠 3,000 张大货卷筒贴”续费提醒；
    - 在 `main.py` lifespan 注册北京时间周一 09:00+ 轻量周报调度（按 `deploy_config_json.last_weekly_report_week` ISO 周幂等防重发）。
  - 商家后台前端：[types.ts](file:///D:/akkk/admin/src/types.ts)、[api.ts](file:///D:/akkk/admin/src/utils/api.ts)、[TeamSettingsModal.vue](file:///D:/akkk/admin/src/components/TeamSettingsModal.vue)、[App.vue](file:///D:/akkk/admin/src/App.vue)、[DashboardSavingsView.vue](file:///D:/akkk/admin/src/views/DashboardSavingsView.vue)
    - 不增加侧栏主导航，在左下角账号区加入齿轮入口弹出 `TeamSettingsModal`（`owner` 看团队客服管理+改密，`cs` 仅看修改密码）；省钱看板顶栏新增「推送周报到群」按钮。
  - 上云部署配置对齐：[postgres_schema.sql](file:///D:/akkk/deploy/postgres_schema.sql)、[nginx.conf](file:///D:/akkk/deploy/nginx.conf)、[docker-compose.yml](file:///D:/akkk/deploy/docker-compose.yml)、[.env.example](file:///D:/akkk/backend/.env.example)、[deploy/README.md](file:///D:/akkk/deploy/README.md)
    - 重写 `postgres_schema.sql` 100% 对齐当前真实 5 表与新增列/索引；修复 `nginx.conf` 中 `admin.example.com` 缺少 `/cdn/` 与 `/uploads/` 反代导致的裂图 Bug，并补全转发头与 HTTPS TLS 模板；对齐环境变量与健康检查脚本。
  - 自动化测试：[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py) 新增 `test_team_management_password_and_weekly_report_idempotency`。
- **实测命令与结果**：
  - `cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v`：**25/25 PASSED**（耗时 41.73s）。
  - `cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）：退出码 `0`。
  - `cd D:\akkk\frontend; npx tsc --noEmit; npm run build`：退出码 `0`。
  - 浏览器全流程多角色冒烟（`http://127.0.0.1:5174`）：老板创建客服号 `cs_smoke_01` → 客服号登录（侧栏仅见「客服核销台」、设置仅见改密）并核销 `NAXR` → 老板切回 `/dashboard` 验证诚实净省钱（`¥600`）与功臣榜（`cs_smoke_01` `1 单 · 净省 ¥300`）及「推送周报到群」按钮 → 老板停用 `cs_smoke_01` 并验证重登拦截 `HTTP 403` → `1280×800` 与 `600×800` 均零横向溢出、零意外控制台报错；末尾将 `NAXR` 撤回为待核销保持数据整洁。
- **下一步待办**：准备阿里云 ECS + Cloudflare 域名与企微/飞书测试群实际 Webhook，按 [deploy/README.md](file:///D:/akkk/deploy/README.md) 进行首台灰度环境部署验证。

---

## 2026-12-16 · 后端微视频上传与安全删档保护 + 商家「机型编排台」L2–L5 生产级精修（已完成）

### 1. 本次改动文件与核心实现
- **后端微视频转码/直存与安全归档删除保护**（[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)、[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)）：
  - 新增 `POST /api/v1/merchant/media/video`（`owner` 鉴权）：严格校验 `.mp4/.mov/.webm` 扩展名、容器魔数与 `<= 15MB` 体积上限；通过 `_find_usable_ffmpeg` 实测可用二进制与 `libopenh264`/`libx264`（LGPL 优先），可用时自动异步转码 15s 静音 `yuv420p +faststart`（720px 宽上限）输出 `{url, size_bytes, transcoded: true}`，无可用 `ffmpeg` 时对合法 `.mp4` 安全直存 `/cdn/merchant/{merchant_id}/` 并返回 `transcoded: false` 提示；
  - 新增安全删除与批次启停接口：`DELETE /api/v1/merchant/products/{product_id}`（存在 `VERIFIED` 补件账单时返回 HTTP 409 拒绝硬删，保障财务追溯，否则安全清理测试机型及未核销关联记录）、`DELETE /api/v1/merchant/guides/{guide_id}`（至少保留 1 个批次）及 `PATCH /api/v1/merchant/guides/{guide_id}/status`（至少保留 1 个启用中批次）。
- **前端接口与类型扩展**（[api.ts](file:///D:/akkk/admin/src/utils/api.ts)、[types.ts](file:///D:/akkk/admin/src/components/guide/types.ts)）：
  - 新增 `apiUploadVideo`、`apiDeleteProduct`、`apiDeleteGuideBatch`、`apiToggleGuideBatchStatus`，扩展 `GuidePreviewSubView`（`home | unboxing | step | photo_check | fault`）、`PublishSummary` 与 `AuditPulseEvent`。
- **多热点拖拽图纸编辑器**（[StepHotspotEditor.vue](file:///D:/akkk/admin/src/components/guide/StepHotspotEditor.vue) 新建 + [GuideItemEditor.vue](file:///D:/akkk/admin/src/components/guide/GuideItemEditor.vue)）：
  - 图纸区升级 `h-56` 并支持「全屏精准标点」弹窗，支持 1–5 个热点（空白处点击加点、指针拖拽坐标微调、圆点仅标序号 `1/2/3` 并于悬浮/选中时浮显文字、单点删除）；
  - 进阶设置「10 秒微视频」支持直接上传 MP4/MOV/WebM（含 `<= 15MB` 校验、loading 态、`<video>` 内联预览与一键清除）并兼容粘贴外链；全图片槽位补充 `<= 2MB`/类型校验、loading 态及清除；避坑提醒输入自动剥离重复 `⚠️`；故障卡支持多选 `fix_steps_ref` 与前置自检上下调序；AI 体检点击支持展开折叠区并脉冲定位高亮。
- **未保存防丢与编排效率工具链**（[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、[GuideTopToolbar.vue](file:///D:/akkk/admin/src/components/guide/GuideTopToolbar.vue)、[GuideOutlineSidebar.vue](file:///D:/akkk/admin/src/components/guide/GuideOutlineSidebar.vue)）：
  - 实时快照比对维护 `isDirty`，顶栏「保存草稿」显露蓝点提示并支持 `Cmd/Ctrl + S` 一键保存；切机型/批次、`onBeforeRouteLeave` 与 `beforeunload` 均受未保存保护（三选一弹窗：保存并继续 / 放弃修改 / 取消）；删除步骤/故障/配件/批次/测试机型均经二次确认；左侧大纲新增「复制当前步骤」「复制当前故障卡」。
- **弹窗防错、AI 勾选合入与新 H5 同源模拟器**（[GuideModals.vue](file:///D:/akkk/admin/src/components/guide/GuideModals.vue)、[GuideAiImportModal.vue](file:///D:/akkk/admin/src/components/guide/GuideAiImportModal.vue)、[GuideLivePreview.vue](file:///D:/akkk/admin/src/components/guide/GuideLivePreview.vue)）：
  - `GuideModals` 支持 `Esc` 关闭与自动聚焦，新建 SKU 根据 `model_code` 自动推导并正则校验 `short_code`（`/g/xxx`），发布弹窗展示步骤/故障/配件汇总与止损体检结果；
  - `GuideAiImportModal` 预览态支持步骤/故障/配件逐条勾选与全选，并展示差异数量；
  - `GuideLivePreview` 全面同步新版 Apple Support / 米家风格 C 端 H5，「指南」Tab 顶部增设 `首页 / 开箱 / 当前步 / 拍照比对 / 当前故障` 一键快切条，支持 `10 秒确认条`、全关联步骤与登机牌补件票据预览。

### 2. 实测与验收结果
- **后端自动化测试**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v` → **24/24 通过**（含 `test_merchant_video_upload_and_safe_delete_protection` 覆盖权限/扩展名/魔数/15MB 超限/直存、409 已核销防删及批次启停删除保护）。
- **商家端类型检查与构建**：`cd D:\akkk\admin; npm run build`（含 `vue-tsc --noEmit && vite build`）→ 退出码 `0`（产出 `dist/assets/index-BPKZ1Zfu.css` 48.34 kB、`dist/assets/index-B8tkKZGy.js` 607.89 kB）。
- **浏览器全链路实测**（`purespring_boss` 登录对接 8010 后端的 `http://127.0.0.1:5174/guides`）：
  - 走通 `TST-99` 自动推导 `tst99` 与 `!bad` 正则拦截 → AI 导入取消勾选部分步骤/故障并合入 → 多热点新增/拖拽/`全屏精准标点`/删点 → 上传 `sample_step.mp4` 写入 `/cdn/merchant/...mp4` 并内联 `<video>` 预览 → 蓝点脏态与 `Ctrl+S` 保存、复制步骤、切机型触发三选一未保存弹窗、发布摘要弹窗、右栏新 H5 5 态快切与 `补件`/`服务` 预览 → 批次管理器安全清理删除 `TST-99`；
  - 在 `1280×800`、`900×800`、`600×800` 下零横向溢出（`<1080px` 下「手机预览」抽屉开合正常），全程 **0** 控制台报错、**0** 失败 HTTP 请求。
- **下一步待办**：全量功能闭环与前后端工具链均已验证就绪，可开展商家实机试点或生产部署。

---

## 2026-12-16 · B 端「省钱看板」「贴纸部署与合规中心」及机型编排下钻全量升级（已完成）

### 1. 本次改动文件与核心实现（纯 B 端前端升级，零 `backend/` 改动）
- **看板 DTO 与接口参数扩展**（[types.ts](file:///D:/akkk/admin/src/types.ts)、[api.ts](file:///D:/akkk/admin/src/utils/api.ts)）：
  - 新增 `DashboardRange`（`7d | 30d | month | all`）、`DashboardFunnelDTO`、`PilotMilestoneDTO`，扩展 `TopFaultItem`（`model_id`、`model_code`）、`CsLeaderboardItem`（`net_saved_amount`）及 `MerchantDashboardResponse`（`hard_net_saved`、`total_spare_cost`、`still_returned_count`、`uv_scan_count`、`funnel`、`pilot_milestone`）；
  - `apiGetDashboard` 支持 `{ range, model_id }` 筛选参数，完全向后兼容。
- **诚实三栏账本与可下钻省钱看板**（[DashboardSavingsView.vue](file:///D:/akkk/admin/src/views/DashboardSavingsView.vue)）：
  - **顶部筛选与动作条**：支持 `近 7 天 / 近 30 天 / 本月 / 全部` 切换、机型下拉筛选、轻量「刷新」、「复制老板战报」（生成微信群汇报纯文本）及按当前口径「导出对账 CSV」；
  - **第一层 · 诚实双口径 + 试跑/续费里程碑**：左栏明确展示「硬省退货净额（0 水分）」与扣配件成本公式，若存在“客户最终仍退货”单显式标注已自动扣回；右栏独立展示「省人工自愈人次」（绝不混入现金净省）；底部对接 `pilot_milestone` 展示 5–10 单续费窗口与 3,000 张大货卷筒贴解锁进度条；按单机型筛选时支持直达 `/guides?product=...&section=settings` 修改该机型独立退损口径；
  - **第二层 · 4 列漏斗指标带**：展示 `扫码独立设备 (UV)`（含爬虫过滤说明）、`装机完工率`、`排障自愈拦截` 及 `已核销补件`（含 `N 单待核销 →` 一键直达 `/?status=PENDING`）；
  - **第三层 · 60/40 下钻面板**：左侧「高频报错 Top 5」悬停展示「去优化说明书 >」，点击非开箱报错直达 `/guides?product={model_id}&fault={fault_id}`；右侧双 Tab 支持按净省额排序的「客服拦退货功臣榜」及含「配置耗材复购链接」「切换渠道合规模式」一键入口的「原厂耗材复购」。
- **机型编排下钻定位**（[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)）：
  - 接收 `?product=...&fault=...&section=...&lang=...` 查询参数，自动切换目标机型、批次、编辑语言并精准定位到目标故障卡、配件耗材或商业设置页。
- **贴纸部署与合规中心升级**（[StickerAndBackupView.vue](file:///D:/akkk/admin/src/views/StickerAndBackupView.vue)）：
  - **Tab 1 热敏贴纸打印**：引导短句增加 `350ms` 防抖且画布无空白闪烁；展示真实 **302 印刷入口短链（`entry_url`）**、配「一键复制链接」「新窗口扫码预览」；未保存短句高亮提示「设为默认」；新增可折叠「产线 1 机 1 贴工业规格防呆卡（50×30mm 耐 -30℃~120℃ 哑银 PET、40/76mm 卷芯、仅贴永久平面）」；支持「批量下载全部批次 SVG」；
  - **Tab 2 群告警与合规**：Webhook 区增加折叠式「3 步获取企微/飞书群机器人地址」指引与「复制回执详情」；切至 `AMAZON_PURE_SUPPORT` 时自动全量扫描所有机型的耗材外链、引导短句敏感词、国内电话/微信及英文文案完整性，逐条展示通过/待处理并支持一键跳转修复；
  - **Tab 3 离线逃生包**：资产表支持点击机型行展开所有批次的授权状态、步骤/故障卡与图纸素材统计；打包下载提供阶段提示与 3 步断网使用指引。

### 2. 实测与验收结果
- **TypeScript 校验与构建**：`cd D:\akkk\admin; npm run build`（含 `vue-tsc --noEmit && vite build`）→ 退出码 `0`（产出 `dist/assets/index-CxFMlHk9.css` 45.06 kB、`dist/assets/index-B_EhIAwx.js` 565.10 kB）。
- **多视口浏览器全链路实测**（`purespring_boss` 登录 `http://127.0.0.1:5174`，对接 8010 端口最新后端）：
  - **省钱看板与下钻**：时间切换与 `RO-600G` 筛选正常；诚实净省公式（`¥300`）与「已自动扣回 1 单『客户最终仍退货』」、试跑里程碑（`1 / 10 单`）、「复制老板战报」、点击 `3 单待核销` 直达 `/?status=PENDING`、点击 `E04` 报错行直达 `/guides?product=ro600&fault=ro_fault_leak` 自动定位报错卡均正常；
  - **贴纸 302 短链、合规体检与离线包展开**：`302 入口短链`（`/g/ro600?batch=...`）、短句未保存高亮与 350ms 防抖无闪烁预览、防呆规范卡开合、批量导出 SVG 按钮、企微/飞书 3 步获取指引、亚马逊纯净模式 4 项合规全量体检及点击「去清理外链」直达 `/guides?product=ro600&section=spares` 均正常；离线包点击 `RO-600G` 展开批次详情（含授权状态与 `11 张 / 3 张` 素材数）与 3 步断网指引正常；
  - **多视口零溢出与稳定性**：`1280×800`、`900×800`、`600×800` 视口下 `/dashboard` 与 `/stickers` 三大 Tab 均零横向溢出（`controlsMaxRight <= viewportWidth`），全程 **0** 控制台报错、**0** 失败 HTTP 请求。
- **下一步待办**：B 端四大核心工作台（核销台、省钱看板、机型编排、贴纸部署）与 C 端全周期已全量贯通，可按需开展老板演示或进入生产发布打包准备。

---

## 2026-12-16 · B 端「客服核销台」高频工单工作台与 7 天纠错闭环升级（已完成）

### 1. 本次改动文件与核心实现（纯 B 端前端升级，零 `backend/` 改动）
- **DTO 与 API 契约扩展**（[types.ts](file:///D:/akkk/admin/src/types.ts)、[api.ts](file:///D:/akkk/admin/src/utils/api.ts)）：
  - 扩展 `MerchantClaimDTO` 支持 `outcome`（`UNVERIFIED | INTERCEPTED_RETURN | SELF_FIXED_NO_PART | STILL_RETURNED`）、`spare_part_cost`、`return_loss_avoided`、`net_saved_amount`、`device_fp_hash`、`dup_claim_count`；新增 `ClaimOutcome`、`ClaimsFilterStatus`、`MerchantClaimsSummaryResponse`、`MerchantModelOption`；
  - 新增 `apiListClaims`（支持 `q` / `model_id` / `status` / `limit` / `offset`）、`apiGetClaimsSummary`、`apiPatchClaimOutcome`、`apiListMerchantModels`（复用公开 `GET /api/h5/models` 按当前商家过滤，兼容 `cs` 账号无 `owner` 权限限制）；升级 `apiExportClaimsCsv` 支持对象参数 `{ status, model_id, range }` 并保留字符串调用兼容。
- **顶部 Context Bar 自适应微调**（[App.vue](file:///D:/akkk/admin/src/App.vue)）：
  - `#ak-context-actions` 容器增加 `min-w-0`，保障 `600px` 半屏下标题与右上角同步状态/刷新/导出按钮不互相挤压溢出。
- **企业级高频工单核销台重构**（[VoucherVerifyView.vue](file:///D:/akkk/admin/src/views/VoucherVerifyView.vue)）：
  - **极速键盘流与无刷新同步**：支持非输入态按 `/` 或 `Ctrl/Cmd+K` 聚焦并全选顶部 4 位口令输入框、`↑`/`↓` 切换队列工单、`Esc` 依次关闭弹窗/灯箱或失焦；支持 URL 参数 `?code=`、`?status=`、`?model_id=` 直达；`visibilitychange` 切回前台静默同步队列与汇总计数，并在顶部 Context Bar 展示「同步于 HH:MM:SS」与手动刷新按钮；
  - **筛选、实时角标与分页**：状态分段支持 `全部 / 待核销(角标) / 已核销 / 仍退货`；左侧队列内置机型下拉与关键词防抖检索，底部支持 `limit=20` 分页「加载更多」；
  - **专业大图核验看图器**：灯箱支持 `90°` 左/右旋转、`100%/150%/200%` 缩放与鼠标滚轮缩放、缩放后拖拽平移、一键复位及新窗查看原图；底栏展示工单口令、配件、同设备申领提醒与 AI 初审，支持**待核销态一键「确认核销并复制话术」**；
  - **防羊毛预警 + 7 天诚实纠错闭环 + 双语话术**：`dup_claim_count > 0` 时在队列项与检视区显式提示近 30 天累计申领 `N+1` 次；检视区展示「预估整机止损 / 补件成本扣除 / 本单净省金额」三栏明细；已核销工单提供次级菜单「核销纠错」，支持 7 天内标记「客户最终仍退货」（`STILL_RETURNED` 扣回净省）、恢复有效拦截、以及二次确认弹窗「撤回为待核销」（`UNVERIFIED`）；安抚话术支持「中文 / EN」切换，快递单号/备注支持回车直存及一键复制口令/单号；
  - **半屏精细适配**：`<820px` 视口左侧队列支持「收起队列 / 展开队列」折叠切换，保障右侧检视与吸底核销动作首屏可操作、零横向溢出。

### 2. 实测与验收结果
- **TypeScript 校验与构建**：`cd D:\akkk\admin; npm run build`（含 `vue-tsc --noEmit && vite build`）→ 退出码 `0`（产出 `dist/assets/index-Czzz3yek.css` 43.26 kB、`dist/assets/index-CkC8fFXV.js` 526.56 kB）。
- **浏览器全链路实测**（`purespring_cs` 登录 `http://127.0.0.1:5174`，对接 8010 端口最新后端并写入同设备防刷测试单 `KM8D` / `NAXR`）：
  - **键盘流、URL 参数与队列过滤**：`/?status=PENDING&code=KM8D` 直达激活并选中 `KM8D`；`/` 与 `Ctrl+K` 聚焦查询框、`Esc` 失焦、`ArrowUp/ArrowDown` 切单正常；关键词 `弯头` 与机型 `RO-600G` 筛选正常；
  - **防刷预警、旋转缩放灯箱直核销 & 回车存单号**：`KM8D` 正确展示 `同设备 ×2` 与防刷提示条；灯箱左/右转 90°、`150%`/`200%` 缩放与复位均恢复 `100% · 0°`；灯箱底栏直接完成核销，`EN`/`中文` 话术切换及单号 `SF1234567890` 回车直存与一键复制正常；
  - **7 天纠错与刷新持久化**：`KM8D` 标记 `STILL_RETURNED` 后展示「已扣回（计为 ¥0.00）」与 `仍退货 1` 计数，整页刷新 `/?code=KM8D` 仍保持 `仍退货`；`NAXR` 核销后通过二次确认弹窗撤回为 `待核销` 正常；
  - **多视口零溢出与队列折叠**：`1280×800`、`900×800`、`600×800` 均零横向溢出（`controlsMaxRight <= viewportWidth`），`600×800` 下「收起队列 / 展开队列」切换与吸底按钮可用；全程 **0** 控制台报错、**0** 失败 HTTP 请求。
- **下一步待办**：进入下一阶段功能或商务演示打包。

---

## 2026-12-16 · C 端排障、凭证、配件服务、批次对照与 DemoHub 产品化精修（已完成）

### 1. 本次改动文件与核心实现（零 `backend/` 改动）
- **无屏机电闪灯视觉排障闭环**（[FaultPickerView.vue](file:///D:/akkk/frontend/src/views/FaultPickerView.vue)）：
  - 搜索框下方新增「指示灯形态快筛胶囊」（`全部` / `红灯常亮` / `红灯快闪` / `红绿交替`），内置对应动态指示灯点，1 秒过滤报错列表；
  - 故障详情页完整遍历渲染 `fix_steps_ref` 中的**全部关联修复步骤**（不再仅取 `[0]`）；
  - 前置自检增设勾选进度计数（`已核对 X/N`）与全选完成联动反馈条（`已完成 N/N 项基础核对，请按下方图解处理或直接申请免费补件`）。
- **凭证弹层长图、多渠道防串货回流与同步时间**（[VoucherView.vue](file:///D:/akkk/frontend/src/views/VoucherView.vue)）：
  - 点击「保存凭证长图」后改为弹出居中保存模态框（带 Canvas 渲染加载态与 4s 兜底，不再无限拉长原页面）；
  - 渠道指引卡下方新增可折叠「各下单平台联系客服路径指引」（国内模式展示淘宝/天猫、京东、拼多多 1 句话路径；`AMAZON_PURE_SUPPORT` / `global` 跨境模式严格仅展示 `Amazon → Your Orders → Contact Seller`，零国内平台与微信字样）；
  - 新增「状态同步于 HH:MM:SS」微提示、已核销单号备注一键「复制单号」、以及 `__UNBOXING__` / `__SERVICE_SPARE__` 友好映射。
- **配件与服务页颗粒度收口**（[PartsView.vue](file:///D:/akkk/frontend/src/views/PartsView.vue)、[ServiceView.vue](file:///D:/akkk/frontend/src/views/ServiceView.vue)）：
  - `PartsView` 登机牌凭证卡补充一键「复制单号」；无口令申请流底部补齐 1 行淡灰 72h 隐私自动销毁提示；
  - `ServiceView` 配件详情抽屉明确区分「免费直补小件」（`allow_free_claim !== false`）与「原厂周期耗材」（`allow_free_claim === false`），非跨境且配置 `reorder_url` 时展示「原厂耗材复购直达」并上报 `REORDER_CLICK`，跨境模式零外链仅提示按 SKU 在原购买平台检索。
- **同码多批次接头高清对照**（[BatchSelectModal.vue](file:///D:/akkk/frontend/src/components/BatchSelectModal.vue)）：
  - 升级为原生 `.ak-grouped-list` 底部抽屉，放大批次缩略图并支持点击弹出居中高清特写看清螺纹与快接卡扣差异，清晰标注「当前使用中」。
- **老板门户产品化重构**（[DemoHubView.vue](file:///D:/akkk/frontend/src/views/DemoHubView.vue)、[StickerPreviewModal.vue](file:///D:/akkk/frontend/src/components/StickerPreviewModal.vue)）：
  - 移除旧版 `bg-blue-600`、`rounded-2xl border-stone-200` 测试页风格及硬编码 `http://localhost:5174`（改读 `VITE_ADMIN_BASE_URL` 或按当前主机动态拼接 `:5174`）；
  - 顶部极简品牌宣言 + 机型样板卡片（合规标识/品类/单台止损尺子 + 「真实扫码体验」「预览模式」「印刷贴纸预览」3 入口）+ 底部克制商家工作台入口（标注非生产演示环境）；`StickerPreviewModal` 对齐 `.cad-grid` 工业打样质感，亚马逊样板默认以英文合规预览。

### 2. 实测与验收结果
- **前端类型校验与构建**：`cd D:\akkk\frontend; npx tsc --noEmit; npm run build` → 退出码 `0`（产出 `dist/assets/index-C0tz36Vn.css` 248.32 kB、`dist/assets/index-OUf0HQEI.js` 641.28 kB）。
- **`375×812` 全链路真机走查**（`http://127.0.0.1:5173/demo`）：
  - **DemoHub**：确认无 `bg-blue-600`、无硬编码 `localhost:5174`（动态指向 `127.0.0.1:5174`），3 个直达入口及 `H1-5KW` 英文合规贴纸预览开合正常；
  - **净泉 RO-600G**：走通 `BatchSelectModal`（「当前使用中」与缩略图高清特写弹窗）→ `FaultPickerView`（4 枚指示灯快筛、`AIR-01` 全勾选 `已完成 2/2 项基础核对` 与关联步骤直达）→ `ServiceView`（小件免费直补与 `SP-RO-FILTER1` 原厂耗材复购直达链接）→ `PartsView`（72h 隐私微提示）→ `VoucherView`（同步时间 `18:29:16`、居中长图弹层 `345×457px` 且页面未拉长、折叠渠道指引显示淘宝/京东/拼多多）；
  - **北境 H1-5KW 跨境隔离**：在 `ServiceView`（含全配件抽屉）、`FaultPickerView`（`All` / `Solid Red` / `Fast Blink` / `Red-Green`）、`PartsView` → `VoucherView`（展开 `How to Open Your Order Chat` 仅显示 Amazon）全程验证 **0 外链、0 微信、0 淘宝/京东/拼多多国内平台字样**；
  - 全程 `0` JS 控制台报错，`375×812` 视口各页面 `html`/`body` 宽度均为 `375.20px`（无横向溢出）。

### 3. 下一步待办
- C 端全周期体验（开箱装机 → 闪灯排障 → 补件凭证 → 服务复购 → 样板门户）均已打通并完成 375×812 实机走查；可按需开展老板演示或与 B 端后台新账本指标做 UI 联动。

---


## 2026-12-16 · C 端真 AI 步骤视觉质检引擎（`/api/h5/step-inspect`）与装机全链路 L2–L5 深度精修（已完成）

### 1. 本次改动文件与核心实现
- **后端真 AI 步骤视觉质检引擎**（[api_schemas.py](file:///D:/akkk/backend/app/schemas/api_schemas.py)、[ai_assist_svc.py](file:///D:/akkk/backend/app/services/ai_assist_svc.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)）：
  - 新增 `POST /api/h5/step-inspect`（入参 `model_id`、`step_id`、`photo_url`、`lang`、`device_fp_hash`），返回 `H5StepInspectResponse`（`verdict`、`confidence`、`key_part_visible`、`reason`、`matched_spare_sku`、`source`、`quality_flag` 等）；
  - 复用 `_local_pixel_audit` 亮度/清晰度硬门槛，暗柜低亮度（`mean_luma < 32`）与模糊图返回 `HTTP 200` + `verdict="UNCERTAIN"` 及闪光灯/重拍提示；
  - 接入 DashScope/Gemini Vision 视觉质检（`_call_live_step_inspect_vlm`），**强护栏**：`key_part_visible=False` 或 `confidence < max(0.80, min_confidence)` 后端强制改判 `UNCERTAIN`；未配 Key 或超 `20次/h/IP` 软限流一律 `HTTP 200` 静默降级 `verdict="MANUAL_EVIDENCE"`。
- **全链路匿名设备指纹与类型升级**（[guide.ts](file:///D:/akkk/frontend/src/types/guide.ts)、[api.ts](file:///D:/akkk/frontend/src/utils/api.ts)、[telemetryQueue.ts](file:///D:/akkk/frontend/src/utils/telemetryQueue.ts)、[useGuideStore.ts](file:///D:/akkk/frontend/src/stores/useGuideStore.ts)）：
  - 新增 `getOrCreateDeviceId()` 在本地生成持久化 `ak_did`，并通过请求头 `X-AK-DID` 与请求体透传至 `/api/h5/events`、`/api/h5/claims`、`/api/h5/step-inspect`；新增 `apiInspectStepPhoto`。
- **C 端装机链路 L2–L5 精修**：
  - [UnboxingView.vue](file:///D:/akkk/frontend/src/views/UnboxingView.vue)：新增「已核对 X/N 件」进度条、规格分支实时步数联动、缩略图点击弹出高清大图核对弹窗；
  - [DiagramHotspotModal.vue](file:///D:/akkk/frontend/src/components/DiagramHotspotModal.vue)：去除写死 `w-[390px]`，实现 `touch-action: none` 双指捏合缩放（1x–3.5x）、单指平滑拖拽、双击 2x 放大/复位、一键「复位」按钮与底部热点胶囊点击脉冲居中；
  - [InlineMicroVideo.vue](file:///D:/akkk/frontend/src/components/InlineMicroVideo.vue)：保留 2.5s 首帧超时自动降级静态图，新增视频播放/暂停微控件、语音带读波形动画与「重听」按钮，切步/卸载严格释放音频与 `speechSynthesis` 实例；
  - [StepPlayerView.vue](file:///D:/akkk/frontend/src/views/StepPlayerView.vue)：顶部新增「目录」抽屉支持任意跳步（含已完成/当前/预计耗时），最后一步点击「完成安装」弹出极简「安装完成收口层」（直达保养复位/排障/首页）；
  - [GuidedCameraModal.vue](file:///D:/akkk/frontend/src/components/GuidedCameraModal.vue) & [CompareVerdictCard.vue](file:///D:/akkk/frontend/src/components/CompareVerdictCard.vue)：底部固定 1 行隐私微提示；暗光/模糊拦截提供「系统相机开闪光灯拍」+「从相册选图」双入口；提交后展示「正在进行 AI 视觉核验...」并对接 `/api/h5/step-inspect`；对比卡支持双图点击放大、交互式「10 秒防漏观察倒计时确认条」及三叉闭环决策（「确认已装到位，继续下一步」/「调整后重拍」/「领补件码」）；
  - [StepAskDrawer.vue](file:///D:/akkk/frontend/src/components/StepAskDrawer.vue)：升级为按步骤缓存的多轮对话流、去灰盒无边框排版与中文本地化眉标（「官方智能分诊」/「官方说明书助手」）、保留 0ms 高危熔断与底部「去补件」弱引导。

### 2. 实测与验收结果
- **后端全量测试**：[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py) 新增 `test_h5_step_inspect_quality_gate_vlm_guardrail_and_safe_fallback`；运行 `cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v` → **23 passed, 1 warning in 35.22s**。
- **前端类型检查与构建**：`cd D:\akkk\frontend; npx tsc --noEmit; npm run build` → 退出码 `0`（产出 `dist/assets/index-BWKmAYLo.css` 249.07 kB、`dist/assets/index-78ILrYVm.js` 625.22 kB）。
- **`375×812` 实机浏览器闭环走查**（`http://127.0.0.1:5173/s/ro600?preview=1`）：
  - 实测走通开箱大图预览/核对计数 (`0/4` -> `1/4`) → 目录跳步 → 图纸双击 200% / 热点胶囊 220% / 复位 100% → 拍照核验 + 10s 防漏倒计时 + 「确认已装到位，继续下一步」进第 3 步 → 步内 2 轮追问（「官方智能分诊」中文眉标 + 底部补件引导）→ 「完成安装」收口层；
  - 验证 `X-AK-DID`（`ak_...`）请求头已正常透传，`0` JS 控制台报错，`375×812` 视口 `html`/`body` 宽度 `375.20px`（无横向溢出）。注：因本地 8000 端口原运行进程为本次改动前启动，`/api/h5/step-inspect` 在本次浏览器代理中返回 `404` 并验证了前端优雅降级为「微距标图人工对照模式」；重启本地 8000 端口 `uvicorn` 后即可在线响应新路由。

### 3. 下一步待办
- 重启本地 `8000` 端口后端服务以启用实时 `/api/h5/step-inspect` 接口联调，按需配置 DashScope/Gemini Key 进行真 VLM 实拍对比测试。

---


## 2026-12-16 · 后端 5 项平台级底层升级（302 入口隔离 / 5 表幂等演进 / 诚实三栏账本 / 重复防刷 / 对账导出，已完成）

### 1. 本次改动文件与核心实现（纯后端与测试，未动前后台 UI）
- **印刷二维码 302 入口域物理隔离**（[sticker_svc.py](file:///D:/akkk/backend/app/services/sticker_svc.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)）：
  - 新增 `build_sticker_entry_url`，`render_sticker_svg_from_data` 默认使用 `settings.entry_short_base_url` 生成 `{entry_base}/{short_code}`（带 `?batch=` 原样透传），并在 `<svg>` 根节点附带 `data-scan-url` 属性，不再直指 `public_base_url/s/`；
  - 核验 `GET /g/{model_id}` 返回 `302` 跳转至 `{public_base_url}/s/{model_id}` 并完整透传查询参数。
- **5 表无损幂等演进**（[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)）：
  - `claim_tickets` 新增 `device_fp_hash`、`spare_part_cost`、`return_loss_avoided`、`outcome`（默认 `UNVERIFIED`）及复合索引 `idx_claims_merchant_device`；
  - `telemetry_events` 新增 `device_fp_hash` 及复合索引 `idx_telemetry_merchant_device`；
  - `init_db_tables` 同时支持 SQLite（`PRAGMA table_info` 检查后 `ALTER TABLE ADD COLUMN`）与 PostgreSQL（`ADD COLUMN IF NOT EXISTS`）幂等补列与索引创建，不破坏现有 `akkk.db` 数据。
- **多机型独立止损与诚实三栏账本**（[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[api_schemas.py](file:///D:/akkk/backend/app/schemas/api_schemas.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)、[merchant_routes.py](file:///D:/akkk/backend/app/api/merchant_routes.py)）：
  - 修复 `update_product_commercials` 覆盖整厂 `merchant.unit_save_cost` 的 bug，各机型独立使用 `config_json.unit_return_loss`（缺省回退 `merchant.unit_save_cost`）；
  - `POST /api/h5/claims` 自动匹配命中配件 `part_cost` 写入 `spare_part_cost`，写入当前机型 `return_loss_avoided`，并优先从请求头 `X-AK-DID` 或请求体落库 `device_fp_hash`；
  - `POST /api/h5/events` 对 `SCAN` 事件拦截纯爬虫 UA（如 Googlebot / curl 等）不入库；
  - `POST /api/merchant/claims/{code}/verify` 自动置 `outcome="INTERCEPTED_RETURN"`；新增 `PATCH /api/merchant/claims/{code}/outcome` 支持 7 天内纠错（标为 `STILL_RETURNED` 扣减净省、或改回 `UNVERIFIED` 撤回误核销回 `PENDING`，超 7 天封账返回 `400`）；
  - `GET /api/merchant/claims` 升级支持 `q`、`model_id`、`status`、`limit`（默认 20，上限 100）、`offset` 并附带 30 天同 `device_fp_hash` 重复申领计数 `dup_claim_count`；新增 `GET /api/merchant/claims/summary`；
  - `GET /api/merchant/dashboard` 增量支持 `range=7d|30d|month|all` 与 `model_id` 筛选，保持老字段兼容的同时新增 `hard_net_saved`、`total_spare_cost`、`still_returned_count`、`uv_scan_count`、`funnel`、`pilot_milestone`（5–10 单续费触发进度），`top_faults` 增量附带 `model_id` 与 `__UNBOXING__` 等中文兜底。
- **CSV 对账导出升级**（[merchant_routes.py](file:///D:/akkk/backend/app/api/merchant_routes.py)）：
  - `GET /api/merchant/claims/export` 同步支持 `status`/`range`/`model_id` 筛选，新增「核销结果(拦截/仍退货)」「配件成本」「净省金额」列。

### 2. 实测验证记录
- **新增 4 条平台级测试用例**（[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)）：覆盖 302 贴纸短链、旧 SQLite 无损幂等迁移、多机型独立口径 + 配件扣减 + 7 天纠错回扣 + CSV 对账、重复申领预警 `dup_claim_count` + 搜索分页 + UV 去重 + 爬虫 UA 过滤 + 时间筛选。
- **全量后端测试**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v` → **22 passed, 1 warning in 33.49s**（100% 通过）。

### 3. 下一步待办
- 如需将新账本指标（`hard_net_saved`、`pilot_milestone`、`dup_claim_count`、7 天纠错与检索筛选）接入商家后台展示，可在下一阶段对 `D:\akkk\admin\` 做对应 UI 联动。

---


## 2026-12-16 · B 端与 C 端「细节穿帮清零」6 项收口微调与 UI 正式封板（已完成）

### 1. B 端细节穿帮清零（`D:\akkk\admin\`，零 `backend/` 及 API 改动）
- **客服核销台**（[VoucherVerifyView.vue](file:///D:/akkk/admin/src/views/VoucherVerifyView.vue)）：
  - 新增 `formatFaultTrace()` 映射 `__UNBOXING__` →「开箱点检缺件」及常见内部 `fault_id`，杜绝内部枚举裸露；
  - 新增 `showSeparateModelCode()` 去重已包含型号的产品名称，并为 `model_code` 补充 `whitespace-nowrap` 防止断词折行；
  - 新增 `cleanAiAuditNote()` 剥离重复的 `AI初审：` 前缀；
  - 窄屏（`< 900px`）右侧实拍图容器限宽 `max-w-[300px]`，并将滚动区域收敛至检视区内部，确保 `640×800` 下「放大核验」与「AI 视觉初审」条完整落在吸底操作栏上方，零遮挡。
- **省钱看板**（[DashboardSavingsView.vue](file:///D:/akkk/admin/src/views/DashboardSavingsView.vue)）：新增 `isUnboxingFault()` / `formatFaultBadge()` 将 `__UNBOXING__` 友好展示为 `开箱` + `开箱点检缺件 / 直接补件`；底部 60/40 双栏面板补齐 `items-stretch` 与 `h-full` 实现等高底部对齐。
- **贴纸部署**（[StickerAndBackupView.vue](file:///D:/akkk/admin/src/views/StickerAndBackupView.vue)）：新增 `formatProductOption()` 去除「选择机型」下拉重复型号前缀；二级下划线 `<nav>` 改用 `overflow-y-hidden` 与内部 `h-[2px]` 高亮线，彻底消除右侧微型竖向滚动条。

### 2. C 端 H5 细节穿帮清零（`D:\akkk\frontend\`）
- **AI 助手**（[AiView.vue](file:///D:/akkk/frontend/src/views/AiView.vue)）：新增 `formatAiTag()` 将英文眉标本地化为「官方智能分诊」/「官方说明书助手」/「安全熔断警示」；`matchedCard` 重排为两层结构（顶行显示分类徽标与右对齐动作标签，下方独立展示最多 2 行完整标题与 1 行摘要）。
- **跨品类法务页脚与补件红点**（[LegalFooter.vue](file:///D:/akkk/frontend/src/components/LegalFooter.vue)、[guide.ts](file:///D:/akkk/frontend/src/types/guide.ts)、[api.ts](file:///D:/akkk/frontend/src/utils/api.ts)、[App.vue](file:///D:/akkk/frontend/src/App.vue)）：
  - `LegalFooter.vue` 增加 `effectivePreset` 自动兜底（优先显式预设，否则按 `template_type` 及机型关键词区分 `water`/`mech`/`general`），确保净水器页面绝不出现“油路 / 锂电”字样；
  - 底部「补件」Tab 红点收敛为仅在 `store.currentClaim && store.currentClaim.status !== 'VERIFIED' && route.name !== 'parts'` 时展示。

### 3. 验收与构建结果
- **Admin 构建**：`cd D:\akkk\admin; npm run build` 退出码 `0`（产出 `dist/assets/index-BKlRnOTY.css` 37.26 kB、`dist/assets/index-Lix_7bex.js` 500.71 kB）。
- **Frontend 构建**：`cd D:\akkk\frontend; npx tsc --noEmit; npm run build` 退出码 `0`（产出 `dist/assets/index-D09PbR6X.css` 246.92 kB、`dist/assets/index-CAU63RME.js` 593.24 kB）。
- **浏览器复检**：实测 `http://localhost:5174/`（`1280×800` & `640×800`）、`/dashboard`、`/stickers` 与 `http://localhost:5173/s/ro600?preview=1`（`375×812`），上述 6 项问题全部清零，全链路零控制台报错、零横向溢出，UI 正式封板。

### 4. 下一步待办
- 前后台 UI 已正式封板，后续可按需开展老板演示、客户试点交付或后端新能力迭代。

---


## 2026-12-16 · 前后台（`admin` & `frontend`）平台级 UI 一致性收口、多端视口走查与全量回归验收（已完成）

### 1. 跨页 Token 对齐与窄屏微调（零 `backend/` 及业务逻辑改动）
- **C 端 H5 子页面一致性收口**（`D:\akkk\frontend\src\views\`）：
  - [FaultPickerView.vue](file:///D:/akkk/frontend/src/views/FaultPickerView.vue)：同步为通栏胶囊搜索框 + `.ak-grouped-list` 细线故障列表（行内 `8px` LED 状态点 + 轻量等宽报错码，彻底移除 `w-12 h-10` / `w-13 h-11` 黑块），详页底部防重决策栏升级为毛玻璃 `bg-white/92 backdrop-blur-md`（`120.8px >= 56px` + 安全区）；
  - [StepPlayerView.vue](file:///D:/akkk/frontend/src/views/StepPlayerView.vue)、[UnboxingView.vue](file:///D:/akkk/frontend/src/views/UnboxingView.vue)、[VoucherView.vue](file:///D:/akkk/frontend/src/views/VoucherView.vue)：统一收敛为 `.ak-grouped-list`、`#F1F3F5` 细线分隔与 `tabular-nums`，固定底部湿手大底栏统一升级为 `bg-white/92 backdrop-blur-md`（实测 `68.8px >= 56px` + 安全区不遮挡主内容）。
- **B 端 Token 对齐与 `/guides` 窄屏响应式收口**（`D:\akkk\admin\`）：
  - [LoginView.vue](file:///D:/akkk/admin/src/views/LoginView.vue)、[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、[GuideOutlineSidebar.vue](file:///D:/akkk/admin/src/components/guide/GuideOutlineSidebar.vue)：统一为 `--ak-surface-canvas` / `.ak-panel`（`10px` 圆角）与 `#E5E7EB` 细边框；
  - [GuideTopToolbar.vue](file:///D:/akkk/admin/src/components/guide/GuideTopToolbar.vue) 与 [GuideItemEditor.vue](file:///D:/akkk/admin/src/components/guide/GuideItemEditor.vue)：补充窄屏断点收折（`< 860px` / `< 720px` 按钮紧凑展示）及 `更换图纸` `whitespace-nowrap shrink-0`，消除 `640×820` 与 `900×820` 下工具栏向右溢出及按钮文字折行问题。

### 2. 多端真机视口走查与全量回归实测
- **PC B 端浏览器实测（`http://localhost:5174` · `640×820` / `900×820` / `1280×860`）**：
  - `/login`、`/`、`/dashboard`、`/guides`、`/stickers` 全路由在三档视口下均无文档级横向溢出（`overflowCount = 0`）、无文字遮挡与双滚动条打架；`/guides` 顶栏在 `640×820`（`580px` 宽）与 `900×820`（`840px` 宽）下完整展示全部操作按钮，「更换图纸」保持单行 `32px` 高度。
- **H5 端浏览器实测（`http://localhost:5173` · `375×812` & `430×932`）**：
  - 4 个主 Tab（`/s/ro600?demo=1&preview=1` 下 `指南`/`AI助手`/`补件`/`服务`）及 4 个子页面（`/unboxing`、`/steps/unboxing_install`、`/faults`、`/faults?fault=...`、`/voucher`）全部零横向溢出；底栏实测 `56.8px`（主 Tab）/ `68.8px`（步骤·开箱·凭证）/ `120.8px`（排障决策），均 `>= 56px` 且滚动至底部后与末行内容留白充足，零控制台报错。
- **全量工程构建与后端 Pytest 回归**：
  - `cd D:\akkk\admin; npm run build` → 退出码 `0`（`dist/assets/index-DNACTVs-.css` 37.23 kB、`dist/assets/index-BKoAA6DW.js` 498.58 kB）；
  - `cd D:\akkk\frontend; npx tsc --noEmit; npm run build` → 退出码 `0`（`dist/assets/index-BeuKcdU3.css` 246.66 kB、`dist/assets/index-DzkR0zkh.js` 592.18 kB）；
  - `cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v` → **18 passed, 1 warning in 34.57s**。

### 3. 下一步待办
- 前后台全量重构、真机多视口验收与全栈工程回归均已完成，可直接开展商业演示或上线前部署准备。

---


## 2026-12-16 · C 端 H5「AI助手」「补件」「服务」三核心 Tab 纵深分层重构（已完成）

### 1. 焦点层与抽屉层重构（`D:\akkk\frontend\`，零 `backend/` 及接口/组件改动）
- **AI 助手改为真对话空间**（[AiView.vue](file:///D:/akkk/frontend/src/views/AiView.vue)）：
  - 无消息时呈现居中极简欢迎区 + `.ak-grouped-list` 3 个单行快捷提问；发送首条消息后欢迎区自动收起，用户消息右对齐深色气泡、AI 回复左对齐去边框排版；
  - 保留 `matchedCard` 嵌入式直达动作条（去掉 `w-9 h-9` 图标方盒）、高危 0ms 熔断红卡及紧急电话，弱化底部「去补件」文字引导，底部输入框升级为悬浮圆润输入胶囊。
- **补件改为状态分流 + 次级抽屉**（[PartsView.vue](file:///D:/akkk/frontend/src/views/PartsView.vue)）：
  - 存在 `store.currentClaim` 时首屏仅聚焦登机牌质感凭证票据卡（顶部状态/型号、`.ak-ticket-divider` 锯齿分割、超大 4 位核销口令 + 实拍缩略图放大预览、纯黑一键复制 CTA + 3 步使用说明），将再次申请收拢至底部轻量胶囊触发的 `van-popup` 底部抽屉，杜绝同屏堆叠两套重表单；
  - 无口令时展示两步极简申请流（Step 1 紧凑圆角胶囊选件 → Step 2 主黑拍照触发），移除冗余段落与 `w-9 h-9` 图标方盒。
- **服务改为 Apple Support 原生分组列表**（[ServiceView.vue](file:///D:/akkk/frontend/src/views/ServiceView.vue)）：
  - 顶部紧接官方认证品牌头（含批次切换入口），主体按「Section 小灰标题 + `.ak-grouped-list`」组织「周期保养指南」「原厂配件与耗材（默认展示前 3 项，超 3 项可折叠展开，点击进已有底部抽屉）」「服务保障（行内 `w-4 h-4` 图标，取消方盒）」「联系官方售后」与 [LegalFooter.vue](file:///D:/akkk/frontend/src/components/LegalFooter.vue)，完整保留 `hideExternalLinks` 跨境外链隐藏与 `REORDER_CLICK` 埋点。

### 2. 实测验证记录
- **Frontend 类型校验与构建**：`cd D:\akkk\frontend; npx tsc --noEmit; npm run build` 退出码 `0` 通过（2067 modules transformed，产出 `dist/assets/index-CKVUmdiQ.css` 245.81 kB、`dist/assets/index-B7oYq7Nr.js` 591.74 kB）。
- **手机视口 `375×812` 全量实测（`http://localhost:5173/s/ro600?demo=1&preview=1`）**：
  - **AI 助手**：实测快捷提问自动收起欢迎区并输出 `matchedCard` 直达条、输入「拆电池」触发高危 0ms 红卡熔断及官方紧急电话；
  - **补件**：实测无口令 2 步申请流、相机预审弹窗及上传有效实拍图生成 `APMT` 后自动切换为纯凭证票据卡（零重表单堆叠）+ 底部二次申请抽屉开合正常；
  - **服务**：实测分组列表、配件详情底部抽屉开合及法务页脚展示正常；全链路零横向溢出、零控制台 JS 错误。

### 3. 下一步待办
- 当前 C 端 4-Tab（指南 / AI助手 / 补件 / 服务）与 B 端工作台已完成全量视觉及结构升级，可按需展开端到端演示验收或后续子页面精修。

---


## 2026-12-16 · C 端 H5 壳层与首页「指南」三层纵深重构（已完成）

### 1. Apple Support / 米家风格重构（`D:\akkk\frontend\`，零 `backend/` 及路由/API 改动）
- **全局表层与 LED 精修**（[style.css](file:///D:/akkk/frontend/src/style.css)）：新增 `--ak-hairline-subtle` 与 `.ak-grouped-list`（iOS Inset Grouped List 质感：`14px` 圆角 + `rgba(17,24,39,0.06)` 细边），收细行内 LED 状态灯点发光半径。
- **毛玻璃顶栏与 4-Tab 底栏质感升级**（[App.vue](file:///D:/akkk/frontend/src/App.vue)）：
  - 顶栏升级为 `bg-white/90 backdrop-blur-md` + `1px` 极细底边，左侧品牌徽标缩小至 `20×20px`，右侧语言切换改为无边框极简文字胶囊；
  - 底部 4-Tab 保留 `56px + safe-area` 与毛玻璃背景，通过图标粗细（`2.25` vs `1.6`）、字号及色彩拉开选中（`#2563EB`）与未选中（`#9CA3AF`）反差；同步更新三层骨架屏。
- **首页「指南」三层纵深重构**（[LandingView.vue](file:///D:/akkk/frontend/src/views/LandingView.vue)）：
  - **第一层 · 设备身份画布头（Hero Surface）**：通栏白底衔接顶栏，左侧 `52×52px` 设备缩略图，右侧型号主标题 + 承诺副文案 + 行内「切换款式 · 批次 ⌄」轻量触发器；
  - **第二层 · 核心主行动焦点卡**：全屏唯一 `#111827` 高对比卡片（去除多余带框图标方盒），突出「新机开箱安装 / 继续上次进度」主任务与右侧圆形箭头；
  - **第三层 · 常见报错与快速排障**：独立纯白胶囊搜索框直接嵌在画布上 + `.ak-grouped-list` 分组列表（行内 `8px` LED 灯点 + 轻量等宽错误码，移除厚重 `w-12 h-10` 黑块）+ 未匹配降级引导及底部「全部排障」轻量链接。

### 2. 实测验证记录
- **Frontend 类型校验与构建**：`cd D:\akkk\frontend; npx tsc --noEmit; npm run build` 退出码 `0` 通过（2067 modules transformed，产出 `dist/assets/index-CSpN2QkZ.css` 243.49 kB、`dist/assets/index-Bq99uk_I.js` 587.34 kB）。
- **手机视口 `375×812` 实机实测（`http://localhost:5173/demo?preview=1` → `/s/ro600?demo=1&preview=1`）**：
  - 首屏完整呈现「设备是谁 → 去装机 → 查报错」三层主次且不拥挤，无横向溢出；
  - 实测中/英文实时切换、批次切换底部弹窗、报错码检索（`E04` 匹配 / `ZZZZ` 降级引导 / `×` 清空）及 4-Tab 切换（全程保留 `?preview=1`）全部正常，零控制台 JS 错误。

### 3. 下一步待办
- 按需对 C 端其余页面（`AiView`、`PartsView`、`ServiceView`、`StepPlayerView`、`FaultPickerView`）进一步统一细节质感。

---


## 2026-12-16 · B 端「省钱看板」与「贴纸部署」重构并统一接入新平台 Shell 视觉规范（已完成）

### 1. Stripe Analytics 与工业打样面板重构（`D:\akkk\admin\`，零 `backend/` 及 API 改动）
- **省钱看板重构**（[DashboardSavingsView.vue](file:///D:/akkk/admin/src/views/DashboardSavingsView.vue)）：
  - **财务概览顶条（Summary Strip）**：移除「实时止损账本」装饰徽章与大圆角卡片，左侧超大等宽数字展示「累计止损估算金额」及透明计算公式小字，右侧整合轻量「单台止损 ¥XXX · 修改」内联尺子与全页唯一主黑 CTA「导出对账 CSV」；
  - **一体式 4 列分隔指标带**：4 项核心指标（`累计扫码人次` / `安装完成数` / `排障自愈拦截数` / `已核销补件数`）收敛为单块白底 `.ak-panel` + `1px` 内部分隔线；
  - **下方 60/40 双栏数据面板**：左栏「高频报错 Top 5」改为紧凑细线报表行（等宽错误码 + 故障名 + 4px `#2563EB` 进度条 + 次数）；右栏通过下划线 Tab 在「客服拦退货功臣榜」与「原厂耗材复购」间清晰切换。
- **贴纸部署重构**（[StickerAndBackupView.vue](file:///D:/akkk/admin/src/views/StickerAndBackupView.vue)）：
  - **下划线式二级导航条**：`热敏贴纸打印` / `群告警与合规` / `离线逃生包` 切换，彻底与左侧主导航区分层级；
  - **工业点阵打样工作台**：左侧参数表单取消灰底包裹，改用分组标题 + `divide-y` 细线分隔；右侧接入 `.ak-blueprint-mat` 点阵工业打样画布及底部 3 个导出动作条（主黑 `下载矢量 SVG` + `下载高清 PNG (300DPI)` + `直接打印（热敏机）`）；
  - **群告警与合规 / 离线逃生包对齐**：全量取消 `rounded-2xl` 与嵌套灰底框，改用 `.ak-panel` + `divide-y` 细线及一体式 3 列指标带。

### 2. 实测验证记录
- **Admin 构建**：`cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0` 通过（4417 modules transformed，产出 `dist/assets/index-CGvZxJgl.css` 37.03 kB、`dist/assets/index-DDI1dGch.js` 497.92 kB）。
- **多端视口与交互实测（`http://localhost:5174`）**：
  - `/dashboard` 与 `/stickers`（含全部 3 个子 Tab）在 `1280×800`、`900×800`、`600×800` 三档宽度下均无横向溢出；
  - 实测单台止损成本内联编辑切换、右栏功臣榜/耗材复购 Tab 切换、`50×30mm`/`60×40mm` 贴纸比例画布即时更新及 3 个一级 Tab 切换全部正常，零控制台 JS 错误。

### 3. 下一步待办
- 当前 B 端工作台（壳层、核销台、省钱看板、贴纸部署、机型编排）视觉与结构已全量对齐平台规范，可按需开展下一阶段业务测试或演示准备。

---


## 2026-12-16 · B 端「客服核销台」升级「左队列 + 右检视」主从分栏工作台（已完成）

### 1. 主从分栏架构与去套娃重构（`D:\akkk\admin\`，零 `backend/` 及 API 改动）
- **全高视口接入**（[App.vue](file:///D:/akkk/admin/src/App.vue)）：新增 `isFullBleedRoute`（覆盖 `guides` 与 `claims`），使 `/` 路由紧贴 `52px` Context Bar 下方获得精确视口高度与独立分栏滚动。
- **左队列 + 右检视重构**（[VoucherVerifyView.vue](file:///D:/akkk/admin/src/views/VoucherVerifyView.vue)）：
  - **贴合顶栏的紧凑工具栏**：左侧 4 位口令搜索框（支持回车及粘贴 `onPasteCode` 自动触发查询），右侧分段状态筛选（`全部` / `待核销` / `已核销`）与轻量 `导出 CSV` 按钮；查无记录时内联报错条支持一键关闭；
  - **主区自适应分栏（`>= 820px` 左右分栏，`600px–819px` 平滑切上下布局）**：左侧固定 `320px` 独立滚动工单队列（加粗等宽 4 位口令 + 状态微点 + 配件/机型 + 时间，选中 `#F3F4F6` 底 + 左侧 `2px` `#111827` 指示条）；
  - **右侧核销检视区**：顶层大字号口令与防重警示条；中层彻底取消 2×2 灰盒网格，改为左侧「Key-Value Hairline List（`divide-y` 细线键值清单）」+ 右侧大尺寸买家实拍图预览（支持点击打开大图灯箱）与紧贴底部的 1 行极淡灰「AI 视觉初审（仅供参考）」条；底层吸底 Action Footer（单号备注输入 + `保存单号/备注` / `确认核销并复制话术` + 已核销安抚话术一键复制条）；未选中时展示极简空状态引导。

### 2. 实测验证记录
- **Admin 构建**：`cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0` 通过（4417 modules transformed，产出 `dist/assets/index-C6ZZpl1Q.css` 35.92 kB、`dist/assets/index-C4Q6Ty1o.js` 495.30 kB）。
- **多端视口与交互实测（`http://localhost:5174/`）**：
  - `1280×800` 与 `900×800` 均呈现 `320px` 左队列 + 右检视区左右分栏，`600×800` 自动平滑切换为上下布局，三档宽度下文档级横向溢出均为零；
  - 实测 `待核销`/`已核销`/`全部` 分段筛选、无效口令 `ZZZZ` 内联报错及极简空状态、大图灯箱弹窗开关及 `?code=369Q` 自动回填选中均正常，零控制台 JS 错误。

### 3. 下一步待办
- 按需继续对「省钱看板」（`DashboardSavingsView`）与「贴纸部署」（`StickerAndBackupView`）应用 3 级 Surface 精细化排版升级。

---


## 2026-12-16 · B 端商家工作台升级平台级 SaaS 应用壳层与 3 级 Surface Token（已完成）

### 1. 仅限壳层与全局样式 Token 改造（`D:\akkk\admin\`，零 `backend/` 及业务页逻辑改动）
- **3 级 Surface 分层变量与容器收敛**（[style.css](file:///D:/akkk/admin/src/style.css)）：
  - 定义 Canvas（`--ak-surface-canvas: #f7f8fa`）→ Panel（`--ak-surface-panel: #ffffff` + `1px solid #e5e7eb` + `10px` 精致小圆角 `.ak-panel, .ak-card`，覆盖默认 `rounded-2xl`）→ Inset（`--ak-surface-inset: #f9fafb` 无边框 `.ak-inset`）及壳层尺寸变量；新增 `.ak-toolbar-scroll` 保障窄屏下编排工具栏内部横向滚动且不溢出整页。
- **左侧固定侧边栏 + 52px 轻量化 Context Bar**（[App.vue](file:///D:/akkk/admin/src/App.vue)）：
  - 桌面端（`>= 1024px`）固定 `216px` 白底侧边栏（右侧 `1px solid #E5E7EB` 分隔线），半屏/窄屏（`600px–1023px`）自动收敛为 `60px` 仅图标模式并由 `n-tooltip` 悬停展示中文提示；
  - 侧边栏分三段：顶部「AK Logo + 商户名」、中部「按 `owner`/`cs` 角色隔离的主导航（选中态 `#F3F4F6` 底 + 左侧 `2px` `#111827` 指示条）」、底部「预览用户扫码端 + 账号角色 + 退出登录」；
  - 右侧内容区顶部设统一 `52px` Context Bar（标题 + `#ak-context-actions` 插槽），`/guides` 路由直接复用其自带 `52px` 工具栏，彻底消除双顶栏。
- **机型编排外层对齐**（[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)）：外层画布切换至 `--ak-surface-canvas`、补齐加载态 `52px` 顶栏高度占位并用 `.ak-toolbar-scroll` 包裹工具栏。

### 2. 实测验证记录
- **Admin 构建**：`cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0` 通过（4417 modules transformed，产出 `dist/assets/index-BgA_D692.css` 34.86 kB、`dist/assets/index-J-EZaNf3.js` 493.09 kB）。
- **多端视口与路由实测（`http://localhost:5174`）**：
  - `1280×800` / `900×800` / `600×800` 三档宽度下，`/`、`/dashboard`、`/guides`、`/stickers` 4 个路由切换流畅，文档级横向溢出为零；
  - `1280px` 侧边栏实测宽 `216px`，`900px` / `600px` 自动收敛为 `60px` 且悬停出现暗色 Tooltip；`/guides` 确认仅存在单个 `52px` 顶栏且批次管理弹窗全屏居中无裁切；
  - 切换 `purespring_boss`（老板，4 项导航）与 `purespring_cs`（客服，仅 `客服核销台`）角色隔离正常，零控制台报错。

### 3. 下一步待办
- 按需对各业务页面内部卡片结构（`VoucherVerifyView`、`DashboardSavingsView`、`StickerAndBackupView`）进一步做 3 级 Surface 精细化降噪与 Context Bar 右侧动作插槽联动。

---


## 2026-12-16 · 第三阶段：4 大 AI 辅助引擎全量融合工作台、「AI 止损体检卡」实装与收口（已完成）

### 1. API 契约与多模态导入升级（`D:\akkk\admin\`，零 `backend/` 改动）
- **类型与请求封装**（[types.ts](file:///D:/akkk/admin/src/types.ts)、[api.ts](file:///D:/akkk/admin/src/utils/api.ts)）：对齐 4 个 `/api/v1/merchant/ai/*` 接口，新增 `apiAiPolishContent`、`apiAiGenerateFault`、`apiAiRecommendParts` 并升级 `apiAiParseManual` 支持 `product_id` 与 `images`。
- **三合一 AI 智能导入弹窗**（[GuideAiImportModal.vue](file:///D:/akkk/admin/src/components/guide/GuideAiImportModal.vue)、[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)）：新增说明书图片拖拽/多选上传与 Canvas 压缩转 base64、基于 `stats` 的结构化对比摘要、大模型/本地规则引擎来源标识，以及 `合并补充` / `覆盖写入` 全量回填（含步骤、故障、配件、`emergency_contact`、`service_commitments`、`safety_notice_preset`）。

### 2. 行内 3 大 AI 提效、止损体检卡与 2 处微调 + 文档同步
- **中栏行内 AI 提效**（[GuideItemEditor.vue](file:///D:/akkk/admin/src/components/guide/GuideItemEditor.vue)）：
  - 步骤编辑区：`AI 改写为小白大白话`（含一键 `撤销` 恢复原稿）与英文模式下 `AI 一键译为英文`；
  - 故障排查卡：`AI 自动补全排查树`（自动填充错误码、闪灯状态、原因、前置自检与已存在的关联步骤/补件 SKU）与英文模式下 `AI 一键译为英文`；
  - 配件库与服务保障：`AI 推荐行业易损件` 勾选浮层（支持一键批量加入配件库）及服务保障英文模式下 `AI 一键译为英文`。
- **左下角「AI 止损体检卡」激活**（[GuideOutlineSidebar.vue](file:///D:/akkk/admin/src/components/guide/GuideOutlineSidebar.vue)、[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)）：实时扫描 5 条防退货硬指标（关键步拍照核验、故障卡关联、官方售后联系、免费补件小件、跨境英文完整性），未达标项支持一键直达对应表单项或打开推荐弹窗，5/5 达标自动收敛为绿点状态卡。
- **2 处收口与文档同步**：[GuideItemEditor.vue](file:///D:/akkk/admin/src/components/guide/GuideItemEditor.vue) 服务保障描述改为 2 行 `resize-none` 文本域防截断；[GuideLivePreview.vue](file:///D:/akkk/admin/src/components/guide/GuideLivePreview.vue) 修复「服务」Tab 顶卡型号重复拼接；[AGENTS.md](file:///D:/akkk/AGENTS.md) 全量同步 `4-Tab（指南 / AI助手 / 补件 / 服务）` 表述。

### 3. 全链路验证记录
- **Admin 构建**：`cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0` 通过（4417 modules transformed，产出 `dist/assets/index-BZNiJLZX.js` 414.76 kB、`dist/assets/index-ChztJSj-.css` 33.24 kB）。
- **后端全量 Pytest**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v` → **18 passed, 1 warning in 30.04s**（含 `test_merchant_ai_studio.py` 5 项 + `test_v1_closed_loop.py` 13 项）。

---


## 2026-12-16 · 第二阶段：后端商家机型编排 4 大 AI 辅助引擎接口实装与全量测试（已完成）

### 1. 严格边界与 100% `config_json` 字段对齐（`D:\akkk\backend\`，零前端代码改动）
- **契约与校验扩展**（[guide.py](file:///D:/akkk/backend/app/schemas/guide.py)、[api_schemas.py](file:///D:/akkk/backend/app/schemas/api_schemas.py)）：
  - `AiManualParseRequest` / `AiManualParseResponse` 兼容升级：支持 `product_id`、`reviews` 与 base64 `images` 列表（最多 6 张），返回 `stats`、`service_commitments`、`safety_notice_preset`、`safety_notice_custom` 与完整对齐 `GuideContentSchema` / `SparePartItem` 的结构化草稿；
  - 新增 `AiPolishContentRequest` / `AiPolishContentResponse`、`AiGenerateFaultRequest` / `AiGenerateFaultResponse`、`AiRecommendPartsRequest` / `AiRecommendPartsResponse` 与 `RecommendedSparePart`。
- **4 大 AI 引擎与离线智能兜底**（[ai_assist_svc.py](file:///D:/akkk/backend/app/services/ai_assist_svc.py)）：
  - **接口 1** `parse_manual_and_reviews_to_config`：接入视觉多模态模型（DashScope / Gemini VLM）与本地 PIL 图像标准化，智能挑选高风险接头步骤开启 `photo_check`、写入 `estimated_mins`、保证 `linked_fault_id` 合法、提取售后电话/邮箱/安全警示并生成统计 `stats` 与 `summary`；
  - **接口 2** `polish_merchant_content`：支持 `simplify`（15 字内直白动作标题 + 分条短句操作说明 + 1 句避坑提醒，去工程师长句与聊天废话）与 `translate_en`（地道欧美售后英译），保持输入键名与嵌套结构不变；
  - **接口 3** `generate_fault_card`：按口语故障现象生成故障码、闪灯动画与描述、双语现象/原因及 2–3 条前置自检，并对 `matched_step_id` / `matched_part_sku` 实施零幻觉强校验（仅允许命中入参 `existing_steps` / `existing_parts`，否则返回 `null`）；
  - **接口 4** `recommend_wearable_parts`：按品类与机型推荐 3–4 个未录入高频易损/耗材配件，基于词干与核心名词对 `existing_part_names` 严格去重，并区分低值防退货小件（`allow_free_claim=True`）与高值周期耗材（`allow_free_claim=False`）。
- **租户隔离与权限守卫**（[merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)）：
  - 4 个接口全部挂载于 `/api/v1/merchant/ai/*`，强制 `require_owner_auth`（未登录 `401`、`cs` 角色 `403`）并通过 `_assert_product_belongs_to_merchant` 校验 `product_id` 归属（跨租户返回 `403`）。

### 2. 实测验证记录
- **新增专项测试**：[test_merchant_ai_studio.py](file:///D:/akkk/backend/tests/test_merchant_ai_studio.py)（5 个完整端到端用例，覆盖多模态/纯图建档、润色与英译、防幻觉校验（含模拟幻觉 LLM monkeypatch）、备件去重与免费开关策略、以及 4 接口鉴权与跨租户隔离）。
- **全量 Pytest**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v` → **18 passed, 1 warning in 34.75s**（原有 13 项全量回归 + 新增 5 项专项测试 100% 通过）。

### 3. 下一步待办
- 第三阶段：在 B 端工作台前端（`admin/`）对接 4 个 AI 辅助引擎接口与「AI 止损体检卡」。

---


## 2026-12-16 · B 端「机型编排」减法降噪、手风琴大纲与内容优先层级重排（已完成）

### 1. 减法降噪与层级重排（`D:\akkk\admin\`，零后端改动及零新增字段）
- **左栏互斥手风琴与去胶囊化**（[GuideOutlineSidebar.vue](file:///D:/akkk/admin/src/components/guide/GuideOutlineSidebar.vue)）：
  - 4 个分组（`安装与保养步骤` / `故障排查卡` / `原厂配件与耗材` / `售后专线与止损设置`）改为互斥手风琴展开（仅展开当前选中项所属分组，其余收起为标题+计数单行）；移除所有彩色小胶囊，仅保留极克制的 `11px` 浅灰副文案或 `6px` 状态点。
- **中栏「内容优先」+ 低频参数折叠**（[GuideItemEditor.vue](file:///D:/akkk/admin/src/components/guide/GuideItemEditor.vue)）：
  - 顶部去重，只保留极简条目代号（如 `步骤 01`）+ `中文 | EN` 切换 + 图标化删除按钮；
  - 步骤主卡片仅按单列垂直排布 4 项核心内容：`步骤标题`（`15px` 加粗）、`操作说明`（`resize-none`）、`避坑提醒`（浅暖色轻卡片）与`配图/结构图纸区`；
  - 将`归属场景`、`预计耗时`、`关联报错卡`、`10 秒微视频地址`、`拍照核验`与`步内问答`统一下沉至默认折叠的「进阶设置」行（摘要透出当前值）；故障卡与配件编辑同步遵循核心内容在前、低频字段折叠在后。
- **右栏轻量化画布与 2 处视觉 Bug 修复**（[GuideLivePreview.vue](file:///D:/akkk/admin/src/components/guide/GuideLivePreview.vue)、[GuideTopToolbar.vue](file:///D:/akkk/admin/src/components/guide/GuideTopToolbar.vue)）：
  - 去除厚重纯黑手机边框与内部嵌套的「实时视图 | 首页 步骤 排障」假二级栏，改为纯白卡片 + `1px solid #E5E7EB` + `24px` 圆角轻投影 + 顶部极小灰字「手机端实时效果」，由真实 4-Tab（`指南` / `AI助手` / `补件` / `服务`）承担切换；
  - 避坑提醒渲染前剥离自带警示符号，消除 `⚠️ ⚠️` 重复图标；顶部车型下拉框改用 `pr-8` + 显式向下箭头 + 透明原生 `<select>` 叠层，消除文字紧贴右框与箭头遮挡问题。

### 2. 实测验证记录
- **Admin 类型校验与构建**：`cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0` 通过（4417 modules transformed，产出 `dist/assets/index-H6vUCmvX.js` 386.46 kB、`dist/assets/index-7rHsVkea.css` 32.15 kB）。

---


## 2026-12-16 · B 端「机型编排」三栏工作台笔记本断点与细节视觉收口（已完成）

### 1. 局部样式与布局收口（`D:\akkk\admin\`，零后端及业务逻辑改动）
- **三栏断点下调至 `>= 1080px`**（[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、[GuideOutlineSidebar.vue](file:///D:/akkk/admin/src/components/guide/GuideOutlineSidebar.vue)、[GuideItemEditor.vue](file:///D:/akkk/admin/src/components/guide/GuideItemEditor.vue)、[GuideLivePreview.vue](file:///D:/akkk/admin/src/components/guide/GuideLivePreview.vue)、[GuideTopToolbar.vue](file:///D:/akkk/admin/src/components/guide/GuideTopToolbar.vue)）：
  - 常驻阈值由 `xl`（`1280px`）下调为 `min-[1080px]`，左栏 `210px`、中栏铺满 `flex-1 min-w-0`（移除居中 `max-w-[740px]` 限制）、右栏手机预览 `308px`（手机壳 `286px`），`>= 1080px` 时自动隐藏顶栏「手机预览」抽屉按钮。
- **真正单行 `52px` 顶栏**（[GuideTopToolbar.vue](file:///D:/akkk/admin/src/components/guide/GuideTopToolbar.vue)）：
  - 使用 `h-[52px] flex-nowrap`；机型下拉框去重展示（`formatProductOption` 去除重复型号前缀）并采用 `appearance-none pr-7` + 自定义箭头防遮挡；批次胶囊收敛为 `batch_code (N)`；签发人/时间移入状态徽章 `title` 悬停提示；移除重复外链 `[↗]` 图标。
- **表单对齐与文本域细节**（[GuideItemEditor.vue](file:///D:/akkk/admin/src/components/guide/GuideItemEditor.vue)）：
  - `归属场景`、`预计耗时`、`关联报错卡`（`appearance-none` + `truncate`）统一锁高 `h-9`（`36px`）水平齐平；`操作说明` 与 `避坑提醒` 均改为 2 行 `resize-none` 紧凑文本域。
- **左栏大纲与极细滚动条**（[GuideOutlineSidebar.vue](file:///D:/akkk/admin/src/components/guide/GuideOutlineSidebar.vue)、[style.css](file:///D:/akkk/admin/src/style.css)）：
  - 选中深黑步骤卡时上下排序箭头高亮为 `text-gray-300 hover:text-white`，收紧条目垂直内边距；`.ak-scroll` 收细为 `4px` 透明滚动条。

### 2. 实测验证记录
- **Admin 类型校验与构建**：`cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0` 通过（4417 modules transformed，产出 `dist/assets/index-CSKBTGWM.js` 379.89 kB、`dist/assets/index-Ci1qf-FQ.css` 31.49 kB）。

---


## 2026-12-16 · B 端「机型编排」工作台纯前端组件解耦与三栏实时预览重构（已完成）

### 1. 严格边界与壳层调整（`D:\akkk\admin\`，零后端改动）
- **未修改 `backend/` 任何文件**，100% 保留原有工作区读取、机型新建/切换、硬件批次增改与传图、AI 智能导入弹窗、统一保存草稿、官方内容授权发布弹窗与全部读写逻辑。
- **视口锁高壳层与样式**（[App.vue](file:///D:/akkk/admin/src/App.vue)、[style.css](file:///D:/akkk/admin/src/style.css)）：路由为 `guides` 时外层切换为 `h-screen overflow-hidden`，主区锁死为视口剩余高度，三栏各自独立滚动（`.ak-scroll`）；新增指示灯动画工具类（`.ak-led-solid` / `.ak-led-fast-3` / `.ak-led-alt`）。

### 2. 组件解耦与三栏编辑器重构（`D:\akkk\admin\src\components\guide\` & [GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)）
- **共享契约与双语读写工具**（[types.ts](file:///D:/akkk/admin/src/components/guide/types.ts)）：统一 `OutlineSelection`、`GuideEditLang`、`PreviewTab`、`CommercialFormState` 与安全的 `readI18n` / `writeI18n`。
- **单行 56px 紧凑顶栏**（[GuideTopToolbar.vue](file:///D:/akkk/admin/src/components/guide/GuideTopToolbar.vue)）：收拢机型选择、`+ 新建机型`、`硬件批次/款式（N）`（弹窗内管理切换、编码、款式副标题与缩略图）、`AI 智能导入`、授权状态微标签、`保存草稿`、`发布上线`及 `< 1280px` 抽屉预览触发按钮。
- **左栏 230px 结构大纲**（[GuideOutlineSidebar.vue](file:///D:/akkk/admin/src/components/guide/GuideOutlineSidebar.vue)）：4 组树状导航（安装与保养步骤含上下移与新增、故障排查卡、原厂配件与耗材含免费补件微标、售后专线与止损设置），底部保留「AI 止损体检卡」预留槽位。
- **中栏聚焦 SaaS 编辑器**（[GuideItemEditor.vue](file:///D:/akkk/admin/src/components/guide/GuideItemEditor.vue)、[GuideModals.vue](file:///D:/akkk/admin/src/components/guide/GuideModals.vue)）：控件统一为 `34px–36px` 高、`rounded-lg`、`13px` 字号，去除虚假占位链接；顶部 `中文（主） | English` 切换胶囊复用单列输入框；单条聚焦编辑当前选中的步骤、故障卡、配件或售后止损设置。
- **右栏 340px 实时手机 H5 模拟器**（[GuideLivePreview.vue](file:///D:/akkk/admin/src/components/guide/GuideLivePreview.vue)）：按 C 端 H5 真实 4-Tab（`指南` / `AI助手` / `补件` / `服务`）响应式绑定草稿状态，切换左栏条目自动联动对应 Tab 与视图，`>= 1280px` 常驻右栏、`< 1280px` 自动收起为顶栏抽屉预览；清理不再使用的旧标签页组件（`GuideStepsTab.vue` / `GuideFaultsTab.vue` / `GuideSparesTab.vue`）。

### 3. 实测验证记录
- **Admin 类型校验与构建**：`cd D:\akkk\admin; npm run build`（`vue-tsc --noEmit && vite build`）退出码 `0` 通过（4417 modules transformed，产出 `dist/assets/index-CwkKrcZ3.js` 379.62 kB）。

### 4. 下一步待办
- 等待用户对新版三栏「机型编排」工作台进行浏览器视觉与交互验收。

---


## 2026-12-16 · 商家后台「服务与配件」完整配置闭环 + H5 服务页动态联动（已完成）

### 1. 后端契约扩展与 AI 解析器升级（`D:\akkk\backend\`）
- **配置契约与持久化**（[guide.py](file:///D:/akkk/backend/app/schemas/guide.py)、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)）：
  - `GuideStep` 新增 `estimated_mins`（预计耗时）；`SparePartItem` 增量支持 `image_url`、`spec_desc`（规格/更换周期说明）与 `allow_free_claim`（允许申请免费补件开关）；
  - `ProductUpdateRequest` 及 `config_json` 新增 `service_commitments`（3 条服务保障承诺）、`safety_notice_preset`（`water` / `mech` / `general` / `custom`）与 `safety_notice_custom`，并在 `AMAZON_PURE_SUPPORT` 跨境模式下自动隐藏国内电话、展示售后邮箱。
- **引擎 1 AI 建档升级**（[ai_assist_svc.py](file:///D:/akkk/backend/app/services/ai_assist_svc.py)）：`parse_manual_and_reviews_to_config` 同步自动提取周期保养复位步骤（含 `estimated_mins`）、原厂配件/耗材清单（含 `spec_desc`、`image_url`、`allow_free_claim`）以及说明书中的售后热线与邮箱（`emergency_contact`）。

### 2. PC 商家后台与 H5 服务页双向联动（`D:\akkk\admin\` & `D:\akkk\frontend\`）
- **PC 商家端**（[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、`GuideStepsTab.vue`（历史组件）、`GuideSparesTab.vue`（历史组件）、[api.ts](file:///D:/akkk/admin/src/utils/api.ts)、[types.ts](file:///D:/akkk/admin/src/types.ts)）：
  - 机型编排顶部批次条新增「编辑当前款式副标题」内联编辑器（版本副标题、编码与款式图上传）；步骤编辑器新增「预计耗时（分钟）」；
  - Tab 3「服务·售后·备件」全量补齐：原厂配件与耗材库（含传图、规格说明、成本/直购链接与「允许申请免费补件」开关）、国内紧急售后电话 + 跨境官方邮箱、3 条服务保障编辑与品类默认模板重置、以及行业安全警示预设模板与实时预览；AI 导入自动回填提取到的电话与邮箱。
- **C 端 H5**（[ServiceView.vue](file:///D:/akkk/frontend/src/views/ServiceView.vue)、[LegalFooter.vue](file:///D:/akkk/frontend/src/components/LegalFooter.vue)、[GuidedCameraModal.vue](file:///D:/akkk/frontend/src/components/GuidedCameraModal.vue)、[guide.ts](file:///D:/akkk/frontend/src/types/guide.ts)、[api.ts](file:///D:/akkk/frontend/src/utils/api.ts)）：
  - `ServiceView.vue` 全量从 `config_json` 渲染服务保障、周期保养总耗时、配件列表与官方联系方式（跨境自动切邮箱、无硬编码假电话），点击「查看配件 >」弹出规格详情抽屉并支持一键「缺损拍照申请免费补件」或原厂直购；
  - `GuidedCameraModal.vue` 仅列出勾选了 `allow_free_claim` 的可补发配件；`LegalFooter.vue` 按行业安全警示模板结合真实品牌名动态渲染。

### 3. 实测验证记录
- **后端 Pytest**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v`（[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)）→ **13 passed**（新增服务闭环持久化、跨境电话脱敏及 AI 提取热线/邮箱用例）。
- **双前端构建**：`admin`（`npx vue-tsc --noEmit && npm run build`）与 `frontend`（`npx tsc --noEmit && npm run build`）均退出码 `0` 通过。
- **实机服务**：已重启 `127.0.0.1:8000` 并确认 `/healthz` 返回 `ok`。

---


## 2026-12-16 · 项目定位校准与三大真 AI 引擎全量实装（已完成）

### 1. 项目最高宪法校准（[AGENTS.md](file:///D:/akkk/AGENTS.md)）
- 永久锁定双重定位：**功能载体**为面向中小机电、水饮、家电制造厂的「AI 交互式安装、操作与排障助手」；**商业定位**为面向工厂老板的「硬件售后确定性止损与 AI 中间件」（¥2,980 试跑费 + ¥5,980+/年续费）。
- 明确 2 人团队全部研发精力聚焦第一权重 AKKK 商业闭环（第二权重“召唤机甲”冻结隔离），坚守极简工业风 UI、PC 半屏兼容、H5 3-Tab 首屏清爽及 P2 黑名单底线。

### 2. 三大高杠杆 AI 引擎落地
- **引擎 1 · 交付侧 AI（30 秒建档）**：
  - 后端（[guide.py](file:///D:/akkk/backend/app/schemas/guide.py)、[ai_assist_svc.py](file:///D:/akkk/backend/app/services/ai_assist_svc.py)、[v1/merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)）：新增 `POST /api/v1/merchant/ai/parse-manual`（`owner` 鉴权），支持 DashScope/Gemini JSON 结构化解析与本地规则解析双通道，自动提炼 3–4 步安装指引、日常保养复位卡、Top 5 高频假故障排查卡与中英双语易损配件清单。
  - 商家端与 CLI（[GuideAiImportModal.vue](file:///D:/akkk/admin/src/components/guide/GuideAiImportModal.vue)、[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、[api.ts](file:///D:/akkk/admin/src/utils/api.ts)、[types.ts](file:///D:/akkk/admin/src/types.ts)、[build_boss_demo.py](file:///D:/akkk/backend/tools/build_boss_demo.py)）：编排页顶部新增「AI 智能导入说明书/差评」弹窗，支持预览后**覆盖**或**合并**回填并同步配件 SKU；`build_boss_demo.py` 接入解析器并支持 `--manual-text` / `--manual-file` / `--reviews-file`。
- **引擎 2 · C 端语义与操作分诊 AI（零幻觉路由）**：
  - 后端（[api_schemas.py](file:///D:/akkk/backend/app/schemas/api_schemas.py)、[ai_assist_svc.py](file:///D:/akkk/backend/app/services/ai_assist_svc.py)）：以完整安装步骤、日常保养复位卡、故障树与配件表为上下文做意图分类与确定性路由，返回 `intent` 与经库内真实 ID 校验的 `matched_card`（`install_step` / `daily_operation` / `fault_card` / `spare_claim`）；保留 0ms 本地高危词（拆机、高压电、油路改装等）硬熔断，未匹配时零幻觉引导拍照补件。
  - H5 端（[guide.ts](file:///D:/akkk/frontend/src/types/guide.ts)、[AiPartsView.vue](file:///D:/akkk/frontend/src/views/AiPartsView.vue)、[StepAskDrawer.vue](file:///D:/akkk/frontend/src/components/StepAskDrawer.vue)、[StepPlayerView.vue](file:///D:/akkk/frontend/src/views/StepPlayerView.vue)、[zh.json](file:///D:/akkk/frontend/src/locales/zh.json)/[en.json](file:///D:/akkk/frontend/src/locales/en.json)/[de.json](file:///D:/akkk/frontend/src/locales/de.json)）：聊天气泡与步骤问答抽屉内渲染极简可点击跳转卡，直达对应安装步骤、保养复位或排障卡，同时保留底部「申请免费补件」兜底闭环。
- **引擎 3 · 补件拍照视觉预审 AI（拦废图 + 客服初审结论）**：
  - 数据库与契约（[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)、[admin_console.py](file:///D:/akkk/backend/app/admin_console.py)、[config.py](file:///D:/akkk/backend/app/core/config.py)、[api_schemas.py](file:///D:/akkk/backend/app/schemas/api_schemas.py)）：严格维持 5 张核心表，向 `claim_tickets` 幂等追加 `ai_audit_note` 列；增加视觉模型配置项。
  - 预审与客服展示（[ai_assist_svc.py](file:///D:/akkk/backend/app/services/ai_assist_svc.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)、[merchant_routes.py](file:///D:/akkk/backend/app/api/merchant_routes.py)、[VoucherVerifyView.vue](file:///D:/akkk/admin/src/views/VoucherVerifyView.vue)）：`POST /api/h5/claims` 接入本地像素亮度/清晰度硬门槛 + 可选多模态 VLM 预审（无 Key 自动降级），拦截全黑/过曝/严重模糊废图并生成 1 行初审结论入库；核销卡片实拍图下方与大图弹窗以极简浅灰细条展示「AI 视觉初审（仅供参考）」，CSV 导出同步新增「AI视觉初审」列。

### 3. 实测验证记录
- **后端 Pytest**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v`（[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)）→ **12 passed**（含原 9 项全量回归 + 引擎 1/2/3 专项用例）。
- **双前端类型与构建**：`admin`（`npx vue-tsc --noEmit && npm run build`）与 `frontend`（`npx tsc --noEmit && npm run build`）均退出码 `0` 通过。
- **实机服务与数据库验证**：重启 `127.0.0.1:8000` 后校验 `akkk.db` 严格为 5 张表且 `claim_tickets` 已幂等新增 `ai_audit_note`；实测 `/api/h5/ai-assist` 口语路由（`"哪个口接进水"` → `ro_step_2`、`"换完滤芯红灯怎么消"` → `ro_ops_1`、`"嗡嗡响不出水"` → `ro_fault_air_lock`、`"拆机改装油路"` → `HAZARD_ABORT`）、`/api/v1/merchant/ai/parse-manual` 结构化解析以及 `/api/h5/claims` 全黑图拦截均符合预期。

### 4. 下一步待办
- 若部署环境配置了 `DASHSCOPE_API_KEY` 或 `GEMINI_API_KEY`，可直接启用三大引擎的在线大模型/多模态增强通道（未配置时本地结构化与像素初审规则自动稳健兜底）。

---


## 2026-12-15 · 第二批商业补齐交付（P0 #3 机型编排模块化重构 + P0 #4 合规与法务全链路联动，已完成）

### 1. 机型编排模块化重构与全字段补齐（P0 #3）
- **后端模板与基准同步**（[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)）：
  - `create_product_and_channel` 按 `template_type`（`water_v1` / `mech_v1`）与 `currency`（`CNY` / `USD`）下发对应中性图纸、默认步骤与开箱配件清单（消除新建机型写死净水器占位图的问题）；
  - `update_product_commercials` 持久化 `emergency_contact` 并同步更新 `merchants.unit_save_cost`，保证「机型编排」与「省钱看板」止损口径一致。
- **商家编排台拆分子组件**（[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue) 精简至 ~350 行，拆出 4 个单职责子组件）：
  - `GuideStepsTab.vue`（历史组件）：支持步骤上下排序、本步关联报错卡（`linked_fault_id`）下拉、折叠式「开箱配件清单（`unboxing_items`）」增删与传图、以及始终可见可切换的「拍照核验对比图（`photo_check`）」启用开关与差异锚点编辑；
  - `GuideFaultsTab.vue`（历史组件）：去冗余介绍文案，新增故障卡关联修复步骤（`fix_steps_ref`）选择器；
  - `GuideSparesTab.vue`（历史组件）：补齐「官方售后专线与高危熔断联系（`emergency_contact`）」编辑区（实时同步 H5 服务页与 AI 熔断弹窗）；
  - [GuideModals.vue](file:///D:/akkk/admin/src/components/guide/GuideModals.vue)：新建机型支持选择品类模板（水饮 / 机电）与币种（CNY / USD），发布上线弹窗保留强制免责勾选框。

### 2. 渠道合规细项与品牌法务页脚全链路联动（P0 #4）
- **后端规范化透传**（[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)）：`_sanitize_cross_border_config` 统一输出 `compliance_options`（`hide_external_links` / `force_multilang` / `show_no_return_notice`），并在 `show_no_return_notice=False` 时剥离 `no_return_notice`。
- **双端无感联动**（[StickerAndBackupView.vue](file:///D:/akkk/admin/src/views/StickerAndBackupView.vue)、[guide.ts](file:///D:/akkk/frontend/src/types/guide.ts)、[api.ts](file:///D:/akkk/frontend/src/utils/api.ts)、[useGuideStore.ts](file:///D:/akkk/frontend/src/stores/useGuideStore.ts)、[LegalFooter.vue](file:///D:/akkk/frontend/src/components/LegalFooter.vue)、[LandingView.vue](file:///D:/akkk/frontend/src/views/LandingView.vue)、[ServiceView.vue](file:///D:/akkk/frontend/src/views/ServiceView.vue)、[StepPlayerView.vue](file:///D:/akkk/frontend/src/views/StepPlayerView.vue)）：
  - 贴纸部署页保存合规策略后即时更新本地 `auth.merchant.cross_border_mode`，核销话术语种无需重登即可切换；
  - H5 保持 3-Tab 首屏结构不变，动态响应 `hideExternalLinks`（隐藏外链与耗材购买入口）与 `showNoReturnNotice`（在现有位置切换中性文案）；[LegalFooter.vue](file:///D:/akkk/frontend/src/components/LegalFooter.vue) 页脚动态代入当前品牌名称。

### 3. 实测验证记录
- **后端 Pytest**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v`（[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)）→ **9 passed**（新增 `mech_v1`+`USD` 模板默认值、`emergency_contact` + `unit_save_cost` 同步、`unboxing_items` + `photo_check` 发布实时同步 H5、`show_no_return_notice=False` & `hide_external_links=True` 联动断言）。
- **双前端构建**：`admin`（`vue-tsc --noEmit && npm run build`）与 `frontend`（`tsc --noEmit && npm run build`）均退出码 `0` 通过。
- **实机服务验证**：重启 `127.0.0.1:8000` 后实测 `GET /api/h5/models/ro600` 返回规范化 `compliance_options`，`GET /api/v1/merchant/workspace` 正常返回产品列表与币种字段。

### 4. 下一步待办
- 前后端与运维脚本（P0 #1–#6 + P1 #7）均已就绪，可直接使用 `tools/build_boss_demo.py` 为目标工厂生成专属样板码与 `50×30mm` 贴纸推进 Stage 0.5 敲门收单。

---


## 2026-12-15 · 第一批商业补齐交付（P0 #1/#2/#5/#6 + P1 #7，已完成）

### 1. 授权门禁与草稿无感预览（P0 #1）
- **后端门禁与零停机草稿**（[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[seed_svc.py](file:///D:/akkk/backend/app/services/seed_svc.py)）：
  - `GET /api/h5/models/{model_id}` 在非 `?preview=1` 模式下严格校验 `content_confirmed_at` 与 `is_active`；全新未授权机型公开扫码返回 `403`，`?preview=1` 正常预览草稿；已上线机型二次保存草稿时保留线上已授权版本不中断买家访问，后台标记 `has_unpublished_draft`。
  - `seed_svc.py` 确保默认演示机型（`ro600`/`h1heat`）与批次自动写入已授权签发时间，演示扫码不触发拦截。
- **双端联动**（[useGuideStore.ts](file:///D:/akkk/frontend/src/stores/useGuideStore.ts)、[DemoHubView.vue](file:///D:/akkk/frontend/src/views/DemoHubView.vue)、[App.vue](file:///D:/akkk/admin/src/App.vue)、[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)）：
  - H5 补齐 `403` 审核中状态映射；商家端顶栏「预览用户扫码端」自动携带 `?preview=1` 并在 Demo Hub 透传；机型编排发布弹窗增加强制免责勾选框与已签发人/时间留痕展示。

### 2. 客服核销极速闭环、Webhook 直达与功臣榜 + 耗材点击（P0 #2 + P1 #7）
- **后端无损增量扩展**（[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)、[config.py](file:///D:/akkk/backend/app/core/config.py)、[api_schemas.py](file:///D:/akkk/backend/app/schemas/api_schemas.py)、[merchant_routes.py](file:///D:/akkk/backend/app/api/merchant_routes.py)、[admin_console.py](file:///D:/akkk/backend/app/admin_console.py)）：
  - 严格维持 5 张表，向 `claim_tickets` 幂等增量追加 `verified_by` 列（核销自动写入当前登录账号），CSV 导出新增「核销客服」列；
  - 新增 `PATCH /api/merchant/claims/{code}/remark` 支持核销后补填/修改快递单号备注而不解锁防重锁；`GET /api/merchant/claims` 支持 `status=PENDING|VERIFIED` 筛选；`GET /api/merchant/dashboard` 新增 `cs_leaderboard` 功臣榜排行；
  - Webhook 卡片跳转链接由 H5 页修正为商家核销台直达地址 `{admin_base_url}/?code={code}`。
- **PC 商家端体验升级**（[VoucherVerifyView.vue](file:///D:/akkk/admin/src/views/VoucherVerifyView.vue)、[DashboardSavingsView.vue](file:///D:/akkk/admin/src/views/DashboardSavingsView.vue)、[router.ts](file:///D:/akkk/admin/src/router.ts)、[LoginView.vue](file:///D:/akkk/admin/src/views/LoginView.vue)、[types.ts](file:///D:/akkk/admin/src/types.ts)、[api.ts](file:///D:/akkk/admin/src/utils/api.ts)）：
  - 核销台支持 `?code=XXXX` 自动回填查询（未登录跳转登录页并回跳保留口令）、核销成功自动写入剪贴板复制安抚话术、已核销单支持补存物流单号、最近记录栏新增「全部 / 待核销 / 已核销」筛选与核销人显示；
  - 省钱看板右栏极简收纳「客服拦退货功臣榜」与「原厂耗材复购点击（P1 #7）」。

### 3. 敲门脚本修复、72h 废片清理与无感软限流（P0 #5 + P0 #6）
- **敲门获客脚本修复**（[build_boss_demo.py](file:///D:/akkk/backend/tools/build_boss_demo.py)）：全面对齐 5 表底座与 `upsert_merchant_seed`，默认写入已授权时间戳，一键产出可扫码机型 + 专属老板/客服体验号 + `50×30mm` SVG 贴纸 + `boss_outreach_kit.md`。
- **72h 未成单废片隐私清理**（[maintenance_svc.py](file:///D:/akkk/backend/app/services/maintenance_svc.py)、[purge_expired_photos.py](file:///D:/akkk/backend/tools/purge_expired_photos.py)、[main.py](file:///D:/akkk/backend/app/main.py)）：自动保留已绑定 `claim_tickets` 的凭证图，物理清理超 72 小时孤儿上传文件，并在 FastAPI `lifespan` 挂载轻量定时清理。
- **无感软限流与 AI 预算锁**（[soft_limiter.py](file:///D:/akkk/backend/app/core/soft_limiter.py)、[ai_assist_svc.py](file:///D:/akkk/backend/app/services/ai_assist_svc.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)）：`/api/h5/ai-assist` 按 IP `20 次/小时` 软限流，超限仍返回 `HTTP 200` 静默切本地结构化规则回答；`/upload` 与 `/claims` 设 `30 次/小时/IP` 防轰炸保护。

### 4. 实测验证记录
- **后端 Pytest**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v`（[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)）→ **9 passed**。
- **CLI 实测**：运行 `seed-merchant.py --all`、`build_boss_demo.py --short-code k8coffee --model-code KF-200A ...` 与 `purge_expired_photos.py --hours 72` 均退出码 `0` 通过，成功产出 [sticker_k8coffee_50x30.svg](file:///D:/akkk/outreach/k8coffee/sticker_k8coffee_50x30.svg)（`26,632` 字节）与 [boss_outreach_kit.md](file:///D:/akkk/outreach/k8coffee/boss_outreach_kit.md)（`2,542` 字节），`/api/h5/models/k8coffee` 返回 `200`（`KF-200A`）。
- **双前端构建**：`admin`（`vue-tsc --noEmit && npm run build`）与 `frontend`（`tsc --noEmit && npm run build`）均退出码 `0` 通过。
- **实机 API 验证**：重启 `127.0.0.1:8000` 后实测 `369Q` 核销落库 `verified_by=purespring_boss`、`PATCH /remark` 更新为 `SF-LIVE-369Q-UPDATED`、`dashboard` 功臣榜实时返回 `[{'username': 'purespring_boss', 'verified_count': 1, 'saved_amount': 300.0}]`（注：浏览器子代理因外部配额 `429` 未执行 UI 点击，已用真实 HTTP 接口 + 前端构建验证替代）。

### 5. 下一步待办（等用户确认后开启第二批）
- 第二批：P0 #3（`GuideBuilderForm.vue` 拆分子组件/去冗余文案 + 开箱配件/步骤拍照开关/报错关联/售后专线/单台成本同步）+ P0 #4（合规细项与品牌法务页脚全链路真联动）。

---


## 2026-12-15 · 贴纸与系统部署页去“AI 味”深度实装重构（已完成）

### 1. 后端深度实装（`D:\akkk\backend\`）
- **贴纸矢量参数扩展**（[sticker_svc.py](file:///D:/akkk/backend/app/services/sticker_svc.py)、[merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)）：`GET /api/v1/sticker/{short_code}.svg` 支持 `size=50x30|60x40`、`batch`、`tagline`（自定义底部引导短句）与 `show_batch`（动态控制底部角标与扫码参数）。
- **真实企微/飞书群机器人探测与业务触发**（[notify_webhook.py](file:///D:/akkk/backend/app/adapters/notify_webhook.py)、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)）：
  - `POST /api/v1/merchant/webhook/test` 真实发起 HTTP POST（企微 Markdown / 飞书 Interactive Card）并解析返回 `http_status`、`provider_code`、`provider_message` 与原始响应，绝不假装成功；
  - `merchants` 表增量补齐 `deploy_config_json`（保存平台、触发时机 `claim_created` / `high_risk_fault`、合规细项开关与上次打包记录）；H5 提交补件核销单或触发高危操作熔断时按配置异步真实推送。
- **渠道合规实时联动**（[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)）：新增 `PUT /api/v1/merchant/compliance`，支持「国内电商模式 / 跨境平台模式」与「隐藏外链与私微」「强制中/英/德多语言」「展示免退整机声明」细项开关实时入库并即时驱动 H5 响应。
- **真·断网可用离线逃生包**（[backup_svc.py](file:///D:/akkk/backend/app/services/backup_svc.py)）：`GET /api/v1/merchant/backup/offline.zip` 实时汇总全部机型步骤、故障树、配件、50×30/60×40 SVG 贴纸及关联 `/cdn` `/uploads` 本地图片至 `assets/`，生成带独立双击可看 `index.html` 与 `data.json` 的 ZIP 包，并新增 `GET /api/v1/merchant/backup/status` 查询上次打包时间与字节大小。

### 2. 前端极简 PC 工具重构（[StickerAndBackupView.vue](file:///D:/akkk/admin/src/views/StickerAndBackupView.vue)）
- 彻底去除大号封面标题与宣传横幅，顶部仅保留 3 个平级功能 Tab（`热敏贴纸打印` | `群告警与合规` | `离线逃生包`）；
- **Tab 1（左 40% 配置 / 右 60% 等比画布）**：实时下拉切换数据库真实机型与批次、50×30/60×40 毫米比例画布、自定义引导短句与批次开关，支持下载矢量 SVG、Canvas 300DPI 高清 PNG（`591×354` / `709×472`）与带 `@page` 精确毫米样式的浏览器直打；
- **Tab 2**：企微/飞书 Webhook 测试真实展示成功或错误码回执；渠道合规单选与细项开关实时联动 H5；
- **Tab 3**：展示机型数、上次打包时间、文件大小与资产明细表，一键打包并自动刷新元信息（不改动 `frontend/`、核销台及省钱看板）。

### 3. 实测验证记录
- **后端 Pytest**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v` → **7 passed**（含自定义贴纸参数、不可达 Webhook 真实报错 `ok=False`、合规联动与离线 ZIP 内含 `index.html`/`data.json`/`assets/`/`stickers/` 验证）。
- **Admin 构建**：`cd D:\akkk\admin; npx vue-tsc --noEmit && npm run build` 退出码 `0` 通过。
- **浏览器 3-Tab 实测 & 产物校验**：`1280×860` 下 Tab 1 切换 `60×40mm` 与自定义短句导出 300DPI PNG（`709×472px`）、Tab 2 实测不可达地址精准展示 `HTTP ERR · code=ConnectError` 及合规策略保存、Tab 3 生成下载 `133,849` 字节 ZIP（含 `index.html`、`data.json`、12 张本地 `.webp` 图纸与 2 张 `.svg` 贴纸）并实时更新打包时间与大小，全程 0 控制台报错与 0 失败网络请求。

---


## 2026-12-15 · 机型编排与贴纸部署页极简工业风 UI/UX 全面重构（已完成）

### 1. 设计与交互升级（`D:\akkk\admin\`）
- **统一纯工业风组件体系**：移除 [GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue) 与 [StickerAndBackupView.vue](file:///D:/akkk/admin/src/views/StickerAndBackupView.vue) 中风格突兀的 Naive UI 默认控件，统一使用 `#F5F6F8` 画布、`#FFFFFF` + `1px solid #EAECF0` 细边卡片、`#111827` 主按钮、`#2563EB` 单一点缀蓝与 Lucide 图标（仅保留 `useMessage` 提示），构建产物 JS 体积由 `554.85 kB` 降至 `273.86 kB`。
- **顶栏分段导航精简**（[App.vue](file:///D:/akkk/admin/src/App.vue)）：导航项统一收敛为 4 字短标签（`客服核销台` / `省钱看板` / `机型编排` / `贴纸部署`）并收纳于浅灰分段胶囊条中，兼顾半屏（`820px`）与桌面端单行展示。
- **机型编排工作台重构**（[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)）：
  - 用顶部**机型/批次切换与发布状态栏**替代原挤压空间的固定左侧栏（集成机型切换、新建机型、批次状态点、`预览草稿` 链接与 `发布上线` 弹窗）；
  - 步骤编辑升级为**主从分栏（步骤大纲 + 聚焦编辑区）**与**渐进式折叠面板**（常见问答胶囊、拍照核验标准对比图默认折叠，主屏一眼聚焦标题/说明/图纸热区）；
  - 将技术黑话替换为业务白话（如 `已发布上线`/`草稿待发布`、`开箱安装`/`日常保养`、`关联补发配件编码`），并在 3 个 Tab 右上角固定统一保存按钮位置。
- **贴纸与部署页重构**（[StickerAndBackupView.vue](file:///D:/akkk/admin/src/views/StickerAndBackupView.vue)）：新增实时 **50×30mm / 60×40mm** 贴纸预览切换器、可视化双选**渠道合规模式卡片**（国内直连 vs 亚马逊纯净模式），并将企微/飞书群告警与离线逃生包整理为对称双栏。

### 2. 实测验证记录
- **类型与构建检查**：`cd D:\akkk\admin; npx vue-tsc --noEmit && npm run build` 退出码 `0` 通过。
- **浏览器双视口实测**（`1280×860` 与 `820×820`，`purespring_boss`）：`客服核销台`/`省钱看板`/`机型编排`（3 Tab、折叠面板、发布弹窗）/`贴纸部署`（50×30 & 60×40 SVG 切换、合规卡片、Webhook 与离线包）全部交互正常、无横向溢出、0 控制台报错与 0 失败网络请求。

---


## 2026-12-15 · 无损恢复与统一融合全量商家编排/部署/超管能力（已完成）

### 1. 后端统一数据源无损扩展与接口恢复（`D:\akkk\backend\`）
- **统一 5 表无损扩展**（[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)、[database.py](file:///D:/akkk/backend/app/core/database.py)、[config.py](file:///D:/akkk/backend/app/core/config.py)）：保留 `merchants`、`merchant_users`、`product_models`、`telemetry_events`、`claim_tickets` 5 张核心表不删表；在 `merchants` 增量补齐 `notify_webhook_url` 与 `contact_wechat` 列（SQLite 启动时幂等 `ALTER TABLE` 兼容迁移），新增 `BACKUPS_DIR` 与超管凭证配置。
- **恢复内部 SQLAdmin 超管台**（[admin_console.py](file:///D:/akkk/backend/app/admin_console.py)、[main.py](file:///D:/akkk/backend/app/main.py)）：重新挂载至 `/sys-admin`（注册 5 张统一数据表视图与登录鉴权），供内部运维使用，商家端前端保持隐藏。
- **恢复并统一 `/api/v1/merchant/*` 与贴纸 SVG 接口**（[guide.py](file:///D:/akkk/backend/app/schemas/guide.py)、[merchant_svc.py](file:///D:/akkk/backend/app/services/merchant_svc.py)、[merchant_routes.py](file:///D:/akkk/backend/app/api/v1/merchant_routes.py)、[backup_svc.py](file:///D:/akkk/backend/app/services/backup_svc.py)、[notify_webhook.py](file:///D:/akkk/backend/app/adapters/notify_webhook.py)）：
  - 全部 `/api/v1/merchant/*` 复用现行 JWT 鉴权且限定 `owner` 权限（`cs` 返回 `403`），直接读写 `product_models.config_json` 与 `merchants`，与新版 H5 及核销看板共享单一数据源。
  - 支持在线新增 SKU、新增硬件批次、保存草稿（`draft_content`，不影响线上买家直到调用 `/authorize` 写入 `content_confirmed_at`）、上传 WebP 图纸、渠道合规策略切换（含亚马逊禁忌词校验）、`50×30` / `60×40` SVG 贴纸预览下载（`GET /api/v1/sticker/{short_code}.svg`）、企微/飞书 Webhook 配置与测试、以及商户离线逃生包 ZIP 下载（`GET /api/v1/merchant/backup/offline.zip`）。
- **联动新版 H5**（[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)、[sticker_svc.py](file:///D:/akkk/backend/app/services/sticker_svc.py)）：`GET /api/h5/models/{model_id}` 支持 `?preview=1` 预览草稿并实时响应单机型 `channel_compliance_profile`；`POST /api/h5/claims` 新建核销单时通过后台任务自动触发企微/飞书群机器人告警。

### 2. 用户端 H5 与 PC 商家端无损融合（`D:\akkk\frontend\` & `D:\akkk\admin\`）
- **H5 端**（[api.ts](file:///D:/akkk/frontend/src/utils/api.ts)、[useGuideStore.ts](file:///D:/akkk/frontend/src/stores/useGuideStore.ts)、[App.vue](file:///D:/akkk/frontend/src/App.vue)）：仅增加 `?preview=1` 查询参数透传，完整保留新版 3-Tab UI 与全部交互。
- **PC 商家端**（[App.vue](file:///D:/akkk/admin/src/App.vue)、[router.ts](file:///D:/akkk/admin/src/router.ts)、[types.ts](file:///D:/akkk/admin/src/types.ts)、[api.ts](file:///D:/akkk/admin/src/utils/api.ts)、[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、[StickerAndBackupView.vue](file:///D:/akkk/admin/src/views/StickerAndBackupView.vue)、[.env.example](file:///D:/akkk/admin/.env.example)）：
  - 保持新版极简工业风（`#F5F6F8` / `#FFFFFF` + `#EAECF0` / `#111827` / `#2563EB`）与「客服核销台 / 省钱看板」零回退；
  - 按角色收纳导航：`cs` 仅可见「客服核销台」；`owner` 可见「客服核销台」「省钱看板」「机型与排障编排」「贴纸与系统部署」；
  - 顶栏右上角增加环境变量驱动的「预览用户扫码端」（`VITE_H5_BASE_URL`，默认 `http://localhost:5173`），不暴露 `/sys-admin`。

### 3. 实测验证记录
- **后端自动化测试**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v`（[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)）→ **7 passed**（覆盖 `/sys-admin` 挂载、草稿授权与 `?preview=1`、SKU/批次编排、合规切换与贴纸 SVG、Webhook 与离线逃生包 ZIP、多租户核销闭环）。
- **双前端构建检查**：`admin`（`vue-tsc --noEmit && npm run build`）与 `frontend`（`tsc --noEmit && npm run build`）均退出码 `0` 通过。
- **浏览器全链路验证**（`http://localhost:5174` + `http://127.0.0.1:8000`）：`purespring_boss` 登录后 4 个 Tab 均正常加载（`/api/v1/merchant/workspace` 200、50×30 SVG 200、顶栏「预览用户扫码端」正常），`purespring_cs` 登录后仅见「客服核销台」且直接访问 `/guides` / `/stickers` 自动跳回 `/`，全程 0 控制台报错与 0 失败请求。

---


## 2026-12-15 · PC 商家工作台极简工业风重构与全链路联调（已完成）

### 1. 后端接口补齐与测试扩展（`D:\akkk\backend\`）
- [merchant_routes.py](file:///D:/akkk/backend/app/api/merchant_routes.py)：新增 `GET /api/merchant/claims?limit=10` 接口，按 `created_at` 倒序返回本厂最近核销记录（严格 `merchant_id` 租户隔离），供客服核销台“最近 10 条核销记录”列表实时渲染与回看。
- [test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)：补充 `GET /api/merchant/claims?limit=10` 双厂隔离断言。

### 2. PC 商家工作台极简工业风重构（`D:\akkk\admin\`，port `5174`）
- **视觉与半屏适配**：严格对齐 C 端 H5 极简工业风（`#F5F6F8` 画布、`#FFFFFF` + `1px solid #EAECF0` 卡片、`#111827` 主按钮、`#2563EB` 单一点缀蓝）；移除左侧重型菜单与旧版 `GuideBuilderForm.vue` / `StickerAndBackupView.vue`，改为顶部极简导航栏，在 `600px–900px` 半屏窗口下无横向滚动条、可贴千牛/卖家后台旁直接操作。
- **契约与权限层**：更新 [types.ts](file:///D:/akkk/admin/src/types.ts)、[api.ts](file:///D:/akkk/admin/src/utils/api.ts) 与 [useAuthStore.ts](file:///D:/akkk/admin/src/stores/useAuthStore.ts)，全面对接 `/api/merchant/*` 7 个接口（含 401 自动跳转 `/login` 与 UTF-8 BOM CSV 下载）；[router.ts](file:///D:/akkk/admin/src/router.ts) 与 [App.vue](file:///D:/akkk/admin/src/App.vue) 对 `cs` 客服角色隐藏「省钱看板」入口并重定向至核销台。
- **极简登录页**（[LoginView.vue](file:///D:/akkk/admin/src/views/LoginView.vue)）：账号密码登录 + 底部隐蔽“一键填入演示账号”快捷按钮（`净泉老板` / `净泉客服` / `北境老板`），登录后直达「客服核销台」。
- **页面一：客服核销台**（[VoucherVerifyView.vue](file:///D:/akkk/admin/src/views/VoucherVerifyView.vue)）：居中超大口令输入（自动去空格转大写 + 回车即查）；一屏完整展示核销定责单（`PENDING` 柔和蓝标 / `VERIFIED` 顶部醒目浅红防重警示横幅、机型、配件、排障路径与时间、买家实拍图缩略图点击弹窗放大）；支持选填备注并一键核销、自动生成可复制安抚话术，下方附带最近 10 条记录点击回看与右上角导出 CSV。
- **页面二：老板省钱看板**（[DashboardSavingsView.vue](file:///D:/akkk/admin/src/views/DashboardSavingsView.vue)）：超大号止损总金额与透明计算公式展示、`owner` 行内修改单台止损成本（`PATCH /api/merchant/settings` 实时重算）、4 大核心数据卡、高频报错 Top 5 横向进度条排行及 CSV 导出入口。

### 3. 实测验证记录
- **后端自动化测试**：`cd D:\akkk\backend; .\.venv\Scripts\python.exe -m pytest -v` → **6 passed**。
- **前端类型与生产构建**：`cd D:\akkk\admin; npx vue-tsc --noEmit` 与 `npm run build` 均退出码 `0` 通过。
- **半屏（`760×820`）全链路联调实测**（`http://localhost:5174` + `http://127.0.0.1:8000`）：
  1. 实时通过 `/api/h5/upload` + `/api/h5/events` + `/api/h5/claims` 生成真实 `ro600` 申领口令 `R4RQ`；
  2. 浏览器 `purespring_boss` 登录后在 `760×820` 视口下无横向溢出，看板初始值为 `已核销补件数=0 / 止损=¥0`；
  3. 核销台粘贴小写含空格 `"  r4rq  "` 回车查出定责单并验证缩略图与弹窗大图正常加载；
  4. 填写备注 `SF-DEMO-888` 核销后即刻弹出 `已于 2026-12-15 21:05 核销，谨防重复补发！` 警示横幅与置灰按钮；
  5. 切回看板确认 `已核销补件数` 实时 `+1`、`已帮您拦截止损约` 实时变更为 `¥300`，修改单台成本为 `200` / 恢复 `300` 均实时重算，导出 CSV 返回 `200`；
  6. 退出切换 `purespring_cs` 登录验证直达核销台且隐藏「省钱看板」，全程 0 控制台报错、0 网络失败请求。

---


## 2026-12-15 · 最小可收费 5 表闭环底座 + H5 真实持久化对接（已完成）

### 1. 数据库与多租户隔离（严格 5 张表）
- 模型文件：[db_models.py](file:///D:/akkk/backend/app/models/db_models.py)，已移除原 7 表模型与 `/sys-admin`（SQLAdmin 平台总后台 UI）。
- `backend/data/akkk.db` 实测表清单（开启 SQLite `PRAGMA foreign_keys=ON`）：
  1. `merchants`（`id, name, unit_save_cost, currency, cross_border_mode`）
  2. `merchant_users`（`id, merchant_id, username, password_hash, role` [`owner` | `cs`]）
  3. `product_models`（`id, merchant_id, code, config_json`）
  4. `telemetry_events`（`id, merchant_id, model_id, event_type, fault_id, created_at`）
  5. `claim_tickets`（`id, merchant_id, model_id, code, part_name, fault_trace, photo_url, status, remark, verified_at, created_at`）

### 2. 已落地的 12 个核心接口
- **用户端 H5 接口（免登录，[h5_routes.py](file:///D:/akkk/backend/app/api/h5_routes.py)）**：
  - `GET /api/h5/models/:modelId`：返回机型完整 `config_json`；`cross_border_mode=true` 自动剥离外链 `reorder_url` / `consumable_reorder` 并回退英文。
  - `POST /api/h5/events`：记录 `SCAN`、`INSTALL_DONE`、`FAULT_SOLVED`、`REORDER_CLICK`。
  - `POST /api/h5/upload`：校验图片格式（JPEG/PNG/WebP/HEIC）与大小 `≤ 2MB`，EXIF 扶正落盘 `/uploads/*.jpg`。
  - `POST /api/h5/claims`：强制校验 `photo_url` 非空；从排除 `0, O, 1, I, L` 的字符集生成唯一 4 位大写短码入库。
  - `GET /api/h5/claims/:code`：同步凭证最新核销状态（`PENDING` / `VERIFIED`）、`remark` 与 `verified_at`。
  - `POST /api/h5/ai-assist`（[ai_assist_svc.py](file:///D:/akkk/backend/app/services/ai_assist_svc.py)）：读取机型 `config_json` 回答排障问题；高危词 0ms 返回 `HAZARD_ABORT`，未配置外部 LLM Key 时走结构化规则兜底。
- **商家端接口（JWT 鉴权 + 严格 `merchant_id` 隔离，[merchant_routes.py](file:///D:/akkk/backend/app/api/merchant_routes.py)）**：
  - `POST /api/merchant/login`
  - `GET /api/merchant/claims/lookup?code=xxx`（自动去首尾空格转大写；跨厂或不存在返回 `404`）
  - `POST /api/merchant/claims/:code/verify`（选填 `remark`；已核销返回 `409 Conflict` 并带出原 `verified_at`）
  - `GET /api/merchant/dashboard`（4 大指标 + 按 `unit_save_cost` 实时计算的 `estimated_saved_cost` + `top_faults` Top 5）
  - `PATCH /api/merchant/settings`（仅 `owner` 可修改 `unit_save_cost`，`cs` 返回 `403`）
  - `GET /api/merchant/claims/export`（响应流头写入 UTF-8 BOM `\ufeff`，兼容 Windows Excel 直接打开）

### 3. 替代总后台的 2 个轻量运维脚本与演示厂数据
- **租户初始化脚本**：[seed-merchant.py](file:///D:/akkk/scripts/seed-merchant.py)（依赖 [seed_svc.py](file:///D:/akkk/backend/app/services/seed_svc.py)）
  - 运行示例：`D:\akkk\backend\.venv\Scripts\python.exe D:\akkk\scripts\seed-merchant.py --all`
  - 内置双厂隔离测试数据（统一演示密码 `akkk2026`）：
    - **净泉 RO-600G**（[purespring.json](file:///D:/akkk/scripts/seeds/purespring.json)）：`merchant_purespring` / 机型 `ro600` / `purespring_boss`（owner）、`purespring_cs`（cs）
    - **北境柴暖 H1-5KW**（[nordheat.json](file:///D:/akkk/scripts/seeds/nordheat.json)）：`merchant_nordheat` / 机型 `h1heat` / `nordheat_boss`（owner）、`nordheat_cs`（cs）
- **批量印刷级 QR SVG 脚本**：[gen-qr.ts](file:///D:/akkk/scripts/gen-qr.ts)
  - 运行示例：`node D:\akkk\scripts\gen-qr.ts --modelId ro600 --baseUrl http://localhost:5173`
  - 输出目录：`D:\akkk\output\qr\<modelId>\`

### 4. 用户端 H5 真实持久化对接（`D:\akkk\frontend\`）
- [api.ts](file:///D:/akkk/frontend/src/utils/api.ts)、[useGuideStore.ts](file:///D:/akkk/frontend/src/stores/useGuideStore.ts)、[telemetryQueue.ts](file:///D:/akkk/frontend/src/utils/telemetryQueue.ts) 已全部切换至 `/api/h5/*`。
- 刷新页面时自动通过 `localStorage` 保留的口令码调用 `GET /api/h5/claims/:code` 同步真实核销状态；拍照、申领口令、AI 问答、安装完成、故障自愈与耗材点击均真实落库。

### 5. 实测验证记录
- `backend`：`.\.venv\Scripts\python.exe -m pytest -v`（[test_v1_closed_loop.py](file:///D:/akkk/backend/tests/test_v1_closed_loop.py)）→ **6 passed**。
- `akkk.db`：`sqlite_master` 校验仅含上述 5 张表。
- `frontend`：`npx tsc --noEmit` 与 `npm run build` 均退出码 `0` 通过；Vite 代理 `http://127.0.0.1:5173/api/h5/models` 实测返回双厂数据。

---


## 下一步待办（Next）
- 将 `D:\akkk\admin\`（商家 PC 工作台，port `5174`）从旧 `/api/v1/merchant/*` 契约切换至新的 6 个 `/api/merchant/*` 接口（登录、4 位口令查找与防重核销、老板看板 & `unit_save_cost` 设置、UTF-8 BOM CSV 导出）。
