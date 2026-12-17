# AKKK 项目开发进度日志（Progress Log）

> **AI 协作留档规范（强制执行）**：  
> 每次任何 AI / 协作者完成一次开发、修复或配置任务并实测通过后，**必须在结束前在本文件顶部新增一条记录**（最新日期在最前），包含：① 日期与任务摘要；② 实际改动的文件与实现内容；③ 实测命令与通过结果（禁止未跑通先写）；④ 下一步待办。如涉及表结构、接口或前后端阶段变化，须同步更新 [AGENTS.md](file:///D:/akkk/AGENTS.md)。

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
- **PC 商家端**（[GuideBuilderForm.vue](file:///D:/akkk/admin/src/views/GuideBuilderForm.vue)、[GuideStepsTab.vue](file:///D:/akkk/admin/src/components/guide/GuideStepsTab.vue)、[GuideSparesTab.vue](file:///D:/akkk/admin/src/components/guide/GuideSparesTab.vue)、[api.ts](file:///D:/akkk/admin/src/utils/api.ts)、[types.ts](file:///D:/akkk/admin/src/types.ts)）：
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
  - [GuideStepsTab.vue](file:///D:/akkk/admin/src/components/guide/GuideStepsTab.vue)：支持步骤上下排序、本步关联报错卡（`linked_fault_id`）下拉、折叠式「开箱配件清单（`unboxing_items`）」增删与传图、以及始终可见可切换的「拍照核验对比图（`photo_check`）」启用开关与差异锚点编辑；
  - [GuideFaultsTab.vue](file:///D:/akkk/admin/src/components/guide/GuideFaultsTab.vue)：去冗余介绍文案，新增故障卡关联修复步骤（`fix_steps_ref`）选择器；
  - [GuideSparesTab.vue](file:///D:/akkk/admin/src/components/guide/GuideSparesTab.vue)：补齐「官方售后专线与高危熔断联系（`emergency_contact`）」编辑区（实时同步 H5 服务页与 AI 熔断弹窗）；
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
