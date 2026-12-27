# 一物一灵 V1.0 第二轮 P0 框架性整改验收证据（2026-12-24）

- **整改依据**：[output/audit-p0-1798036465663/README.md](../audit-p0-1798036465663/README.md)（7 个遗留 P0 缺陷 `P0-R1` ~ `P0-R7`）
- **数据库约束**：严格保持 **18 张核心业务表**（T01–T18），**未新增第 19 张业务表**
- **边界遵守**：未修改 [output/acceptance-v1-20261223/](../acceptance-v1-20261223/README.md) 与 [output/audit-p0-1798036465663/](../audit-p0-1798036465663/README.md)；未开展任何 P1 开发；未上线生产、未迁移真实客户数据、未调用外部付费真实大模型

---

## 一、整改前后核心对比

| 编号 | 整改前复现证据 (`before/pre_fix_r2_repro.json`) | 整改后实测结果 |
| --- | --- | --- |
| **P0-R1** 已打开页面暂停/撤回后仍能继续 | `POST /api/h5/models/{id}/verify-action` 返回 `404` | 新增轻量重验接口与前端操作前强校验；双上下文 E2E 验证不刷新前台点「下一步」时暂停（`423`）、撤回（`409`）与断网均拦截，第二步不展示 |
| **P0-R2** 受控媒体未执行范围隔离 | 直销专属图在直销 `200`、亚马逊 `200`，字节完全一致 | 媒体接口复用完整渠道+5D 范围流水线；且修复 `scope_matched=false` 单切片回落泄露；实测直销 `200`（`272` 字节）、亚马逊 `403`、错款 `403` |
| **P0-R3** 失效授权未经发布自动恢复 | 媒体撤权→重新放宽 `403→200`；技术核准撤回→重批 `409→200` | 实现持久化单调失效历史检查（覆盖 `withdraw/reject/conflict`、`carried_from_id` 祖先、T08 撤权/去权/待脱敏/累计收窄/真实到期断档）；不重发全部保持阻断，到期前连续续期与仅撤 `ai_extract` 仍正常 |
| **P0-R4** 同款多包装/规格自动猜测 | 未选包装自动返回 `STANDARD_DIRECT\|zh\|A\|large\|default` | 消除首项猜测，支持 5D 范围对比；内容一致直接展示，有实质差异仅问最小区分维度（`variant`→`pack`→`spec`），未知/丢失不泄露专属任务 |
| **P0-R5** 试走分裂与虚假摘要过关 | 未建会话直接提交摘要即成功发布 (`publish_status: 200`) | 抽取双端共用 `shared/task-runner/SharedTaskExperience.vue` 与 `taskRunnerModel.ts`；在 T17 以 `executor_kind="trial_session"` 持久化试走状态机；伪造摘要/跳步/未完成/跨账号全部拦截；后台真实渲染 `varA`/`varB` 选项 |
| **P0-R6** 多渠道结果上报失败与虚假成功 | 亚马逊入口提交事件返回 `403`，前端吞错仍显示已记录 | 全链路透传 `entry_code`/`lang`/`variant`/`pack`/`spec`；移除 `.catch(() => {})` 吞错并区分 6 种提交状态；E2E 验证 `201` 诚实入库 1 条与 `500` 时显示失败+重试按钮、绝不虚报「服务器已记录」 |
| **P0-R7** 沿用旧版误阻独立新任务发布 | `a_s2` 被误写入 `selected_dep_heads` 导致发布 B 返 `409` | BFS 依赖展开保留根来源语义（`from_selected` vs `from_retained`），仅沿用项固定旧正式修订；实测 A@r1 + 私稿 A2@r2 + 独立 B 仅发 B 成功（`200`），A 保持 r1，B 依赖漂移 `409`、同片冲突 `422` |

---

## 二、自动化测试与构建结果

- **后端全量测试**（[after/pytest_full.txt](after/pytest_full.txt)）：**`72 passed, 1 warning`**（原 64 项含 R01–R12 全量回归 + 新增 `test_p0_r2_remediation.py` 8 项；`test_e3`/`test_e6`/`test_p0_remediation_r01_r12` 试走夹具已升级走真实 `trial-sessions -> events -> checks`，未放宽任何断言）。
- **消费者前端构建**：`frontend` `npx vue-tsc --noEmit && npm run build` → 退出码 `0`。
- **商家后台构建**：`admin` `npx vue-tsc --noEmit && npm run build` → 退出码 `0`。

---

## 三、双浏览器上下文端到端验收（[after/browser_e2e_r2_results.json](after/browser_e2e_r2_results.json)）

在隔离库 [after/e2e_r2.db](after/e2e_r2.db) 与独立临时端口（`8012` / `5185` / `5186`）上使用两个完全隔离的 Playwright 浏览器上下文（`merchantCtx` / `buyerCtx`）实测，退出码 `0`：

- `P0_R1_offline_guard`: `passed: true`（断网点下一步不显示第 2 步并提示重试）
- `P0_R1_foreground_pause`: `passed: true`（不刷新前台，暂停后立即阻断并展示暂停页与安全联系方式）
- `P0_R1_foreground_withdraw`: `passed: true`（不刷新前台，撤回第 2 步核准后立即阻断，第 2 步不展示）
- `P0_R2_media`: `passed: true`（直销 `200` / `272B`，亚马逊 `403`，错款 `403`）
- `P0_R4_pack`: `passed: true`（可读包装辨识提示，无原始切片键，选择 `small` 后仅显示小包装任务）
- `P0_R5_admin_real_trial`: `passed: true`（后台真实展示 `varA` / `varB` 选项，无固定占位文案）
- `P0_R6_amazon_event`: `passed: true`（`POST /api/h5/events` 返回 `201`，零外链，UI 显示「服务器已记录」）
- `P0_R6_failed_submit_honest`: `passed: true`（模拟 `500` 时绝不显示「服务器已记录」，显示失败与重试按钮）
- **视口零横向溢出**：`h5_320_pack=false`、`h5_390_pack=false`、`h5_430_pack=false`、`admin_600=false`、`admin_900=false`

关键数据库快照见 [after/db_verification_r2.json](after/db_verification_r2.json)（`table_count=18`、`publications=5`、`telemetry_events=1`、`claim_tickets_count=0`）。

---

## 四、截图证据清单

- [screenshots/h5-390-p0r1-before-suspend.png](screenshots/h5-390-p0r1-before-suspend.png)
- [screenshots/h5-390-p0r1-after-suspend-noreload.png](screenshots/h5-390-p0r1-after-suspend-noreload.png)
- [screenshots/h5-390-p0r1-after-withdraw-noreload.png](screenshots/h5-390-p0r1-after-withdraw-noreload.png)
- [screenshots/h5-390-p0r4-pack-picker.png](screenshots/h5-390-p0r4-pack-picker.png)
- [screenshots/h5-390-p0r6-amazon-recorded.png](screenshots/h5-390-p0r6-amazon-recorded.png)
- [screenshots/h5-390-p0r6-submit-failed-honest.png](screenshots/h5-390-p0r6-submit-failed-honest.png)
- [screenshots/admin-900-p0r5-real-trial-runner.png](screenshots/admin-900-p0r5-real-trial-runner.png)
- [screenshots/admin-900-r2-home.png](screenshots/admin-900-r2-home.png)
- [screenshots/admin-600-r2-halfscreen.png](screenshots/admin-600-r2-halfscreen.png)

---

## 五、未验证项与剩余风险

- 本地无运行中 **PostgreSQL 16 / Docker** 实例（仅通过 SQLite + DDL 对齐校验，未在真 PG 上实跑事务并发与迁移）。
- 未做 **真机实扫**（iOS Safari / Android Chrome / 微信与企微内置浏览器、物理二维码样贴与弱网切换）。
- 未做 **真实 Nginx 反向代理** 与 **多 Worker 共享限流** 验证。
- 未调用 **外部付费真实大模型**。
- `admin` 后台目前支持在「发布中心」通过 5D 范围芯片编辑多包装/规格候选，但未扩建为独立大规模范围管理系统（符合本轮仅最小编辑能力的边界）。
- `frontend/src/utils/telemetryQueue.ts` 仅保留旧版非阻断轻量埋点，正式 V1 任务结果确认已全部改为 `PublishedTaskView.vue` 直连诚实回执链路。
