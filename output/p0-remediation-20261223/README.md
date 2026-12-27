# 一物一灵 V1.0 第一轮 P0 框架性整改验收报告

- **整改日期**：2026-12-23
- **整改范围**：仅限独立验收报告（`output/acceptance-v1-20261223/README.md`）中的 **P0-01 ~ P0-04** 四项严重架构缺陷；**未扩展至 P1（05–11）**。
- **表结构变更**：严格保持 **18 张业务表（T01–T18）**，仅在 T03 `product_models` 新增 `read_mode VARCHAR(16) NOT NULL DEFAULT 'legacy'` 列（已同步 `db_models.py`、`database.py` 迁移与幂等回填、`deploy/postgres_schema.sql`）。
- **原始报告保护**：`output/acceptance-v1-20261223/` 未做任何修改。

---

## 一、整改前后真实对比证据

证据文件：
- 整改前复现：[before/pre_fix_repro.json](./before/pre_fix_repro.json)
- 整改后全量自动化回归：[after/pytest_full.txt](./after/pytest_full.txt)（**64 passed, 0 failed**）
- 整改后真浏览器抓包与断言：[after/browser_e2e_results.json](./after/browser_e2e_results.json)
- 整改后数据库实际写入快照：[after/db_verification.json](./after/db_verification.json)

| 缺陷项 | 整改前复现结果 | 整改后结果 |
| --- | --- | --- |
| **P0-01a**（新机型仅发新版） | `/published` 200，`/api/h5/models/{id}` **403** | `/g/{code}` 302 → `/s/{id}/tasks`，`/api/h5/models/{id}` **200** (`read_mode="v1"`)，工作台首页显示「已发布 · 第 1 版 · v1」 |
| **P0-01b**（暂停后旧入口绕过） | `/published` 423，但 `/api/h5/models/ro600` **200**、`/ai-assist` **200**、旧 `publication_id` 写 `/events` **201** | 暂停后 `/api/h5/models/{id}`、`/published`、`/ai-assist`、`/events`、`/claims`、`/media/{id}` 全部 **423**；旧工单 `GET /api/h5/claims/{code}` 仍可查 |
| **P0-02**（渠道与字段泄露） | 一次返回多渠道、`internal_note` 泄露、暴露 `routing_bundle`/`media_manifest`、无 `Cache-Control` | 服务端依 T06 `channel_limit` 锁定单一渠道；跨渠道参数 **403**；按 `item_kind` 递归公开字段白名单过滤；响应头 `Cache-Control: no-store`；亚马逊入口零外链 |
| **P0-03**（虚假试走与过期候选） | 空 `observed`/错 `audience_key` 记 pass **200**；一过一败且关键步骤 `r1→r2` 仍发布 **200** | 服务端生成必测清单，强制真实交互轨迹（否则 **422**）；`selected_dep_heads` 漂移阻断发布 **409**（无关私稿不阻断）；商家端新增 390px 交互试走器 `CandidateTrialRunner.vue` |
| **P0-04**（撤回核准仍公开） | 撤回步骤 `tech` 核准（200）后，`/published` 仍 **200** 且含已撤回步骤 | 每次读取实时校验 T14（含 `carried_from_id` 递归链）、T08（含 `valid_from`/`valid_until`、渠道/语种与用途区分）、T07（完整性）；依赖任务即时剔除，独立任务保留，不可隔离时保守 **409** |

---

## 二、R01–R12 逐项验收结果

| 组别 | 验收内容 | 自动化测试 / 浏览器证据 | 结论 |
| --- | --- | --- | --- |
| R01 | 新机型只发布新版即可正常扫码 | `test_r01_new_v1_only_product_full_scan_and_event` + `h5-390-r01-qa600-tasks.png` + `admin-900-guide-home-consistent.png` | **通过** |
| R02 | 合法旧机型和历史二维码继续正常运行 | `test_r02_legacy_model_continues_working` + `test_sticker_302_entry_domain_isolation_and_query_passthrough` | **通过** |
| R03 | 暂停后所有相关入口停止业务动作，保留旧工单 | `test_r03_suspend_stops_all_entries_and_preserves_old_claims` + `h5-390-r03-qa600-suspended.png` | **通过** |
| R04 | 不同渠道和内部字段彻底隔离（含导出 ZIP） | `test_r04_channel_isolation_whitelist_and_backup_export` + `browser_e2e_results.json`（真实抓包校验） + `h5-390-r04-qa700-amazon.png` | **通过** |
| R05 | 未知款式、未知渠道和旧缓存安全处理 | `test_r05_unknown_variant_and_unknown_channel` + `Cache-Control: no-store` | **通过** |
| R06 | 缺失、失败、错误试走不能发布 | `test_r06_r07_trial_gating_and_zero_side_effects` | **通过** |
| R07 | 真实私有试走（零副作用）与合格候选发布 | `test_r06_r07_trial_gating_and_zero_side_effects` + `admin-900-trial-runner.png` + `db_verification.json` | **通过** |
| R08 | 关键修改使旧候选失效，无关私稿不影响 | `test_r08_key_drift_blocks_but_unrelated_draft_does_not` | **通过** |
| R09 | 并发发布、请求重试和账号权限 | `test_r09_concurrent_publish_and_auth_guards`（真实双线程竞态 `[200, 409]`） | **通过** |
| R10 | 厂家核准撤回、细粒度隔离与 `carried_from_id` 传播 | `test_r10_withdraw_immediate_isolation_and_carried_chain` + `h5-390-r10-after-withdraw.png` | **通过** |
| R11 | 原件隔离、媒体撤权、绑定过期与仅撤 AI 不误伤 | `test_r11_source_media_expiry_and_ai_revoke_distinction` | **通过** |
| R12 | 发布-撤权并发安全、暂停恢复、旧库迁移幂等 | `test_r12_publish_withdraw_race_and_legacy_read_mode_migration` | **通过** |

---

## 三、浏览器截图索引

- [admin-900-release-before-trial.png](./screenshots/admin-900-release-before-trial.png)
- [admin-900-trial-runner.png](./screenshots/admin-900-trial-runner.png)
- [admin-900-guide-home-consistent.png](./screenshots/admin-900-guide-home-consistent.png)
- [admin-600-release-halfscreen.png](./screenshots/admin-600-release-halfscreen.png)
- [h5-390-r01-qa600-tasks.png](./screenshots/h5-390-r01-qa600-tasks.png)
- [h5-390-r04-qa700-amazon.png](./screenshots/h5-390-r04-qa700-amazon.png)
- [h5-390-r10-after-withdraw.png](./screenshots/h5-390-r10-after-withdraw.png)
- [h5-390-r03-qa600-suspended.png](./screenshots/h5-390-r03-qa600-suspended.png)

---

## 四、未验证项与剩余风险（如实披露）

1. **运行中 PostgreSQL 16 实例**：本地环境无 `psql`/`postgres`/`Docker`，仅验证了 SQLAlchemy 18 表模型与 `deploy/postgres_schema.sql` 静态零漂移，**未在真实 PostgreSQL 16 上实跑 DDL 与行级并发锁**。
2. **真机与真实反向代理**：仅在桌面 Chrome Playwright 模拟 `390px`/`600px`/`900px` 视口与 Vite 开发代理上验证，**未验证 iOS Safari / Android Chrome / 微信内置浏览器、真实 Nginx 缓存与 `/g/` 独立短链域**。
3. **多 Worker 共享限流与外部付费大模型**：未执行多 worker 共享限流测试，未调用外部付费真实大模型。
4. **P1 问题未动**：独立验收报告中的 P1（05–11）按本轮授权纪律完全未触碰，待独立复验确认 P0 通过后再决定是否排期。
