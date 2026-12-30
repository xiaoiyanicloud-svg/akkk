# 一物一灵 · R01–R06 本地验收

2026-12-28 · [操作与需配合事项](../../docs/commercial-readiness.md) · [开发队列](../../docs/platform-development-queue.md) · [193 张实装截图与 6 张原稿](gallery.html)

## 结果

| 工作 | 验收证据 | 实际边界 |
|---|---|---|
| R01 新版试走与人工签发 | [7 项](R01.log) · [损坏与恢复](guard.log) · [浏览器](accepted-browser.log) | 服务端读取本地配置，测试不改协议常量。未完成必测、越权、跳步、摘要不符、停写均被拒绝。原请求返回原回执。恢复禁写后 T8 仍可读。用另一个合成库副本破坏协议版本、必测清单和目录，均 409，恢复后 200 |
| R02 资料提取 | [10 项](R02.log) | 文本、PDF、图片、无效摘录、失败、上限、模拟计费。31 个输入和 7 个输出 token，合成报价每百万分别为 100 和 300 分，估算 0.0052 分。无报价或回执不全不报零。没有请求外部模型 |
| R03 数据与环境 | [7 项](R03.log) · [部署解析](infra.log) · [目录及配置指纹](infra.sha256) | 三进程合计 20 次放行，18 表结构、SQLite 升级恢复、私有目录恢复和损坏拒绝已验。Docker Desktop Linux 引擎不可用，本机未找到 PostgreSQL 与 Nginx 可执行程序。Compose 仅 config，Nginx 仅静态，pg_dump 脚本仅 bash -n |
| R04 运营 | [10 项](R04.log) · [双进程与重启](workers-verified.log) | 独立 Uvicorn 工作进程共享本地 SQLite 与私有卷。A 登录 B 读取，B 开通 A 读取，B 注销 A 返回 401，重启后同一回执，改名被拒绝。未验证真实 TLS 或多主机 |
| R05 交付和弱网 | [合成产品建档与原码](R05.log) · [修复后联验](accepted-browser.log) · [延迟](http-ui-f48465b6d5/slow-recheck-320.png) · [恢复](http-ui-f48465b6d5/restored-step-390.png) | 基于真实回环请求，延迟 520 和 1700 毫秒，两次慢响应保留第一步。重试后进入第二步，只记录扫码。四款原码、四品类 43 题、6 页 3 宽、移动 320/390/430。未代替实物实扫和独立盲测 |
| R06 试点与账本 | [结果区](http-ui-f48465b6d5/pilot-results-600.png) · [全套测试](complete.log) · [默认门禁旧版与核销](default-legacy.log) | 对照样本公式验证净 8 分钟、24 分钟建档折合 3 周，以及负 7 分钟不推算回收期。演练不记真实收益。双客服核销只有一笔成功，负净值明细保留。均为合成记录 |

## 复验方法

- [214 份文件一致](baseline.log) · [清单](suite.sha256)。在隔离副本使用现成依赖，禁用外部模型凭据。不要在真实业务目录运行测试。`sync.ps1` 同步代码白名单，`isolate.ps1` 切换隔离目录并清理外部凭据。沿用前轮合成图和独立验收工具。运行前需具备本机测试解释器、依赖目录和 Chrome，`lab/` 下的临时数据不纳入项目版本。
- 独立副本 `lab/suite/backend` 执行 `python -m pytest -v --assert=plain --tb=short --durations=10`，120 项通过，347.39 秒。唯一警告是 Starlette TestClient 的 httpx 弃用提醒。各专项均包含在完整回归中，不重复计数。
- `check.ps1 final ui` 完成 [商家类型](final-admin-types.log)、[商家构建](final-admin-build.log)、[买家类型](final-frontend-types.log)、[买家构建](final-frontend-build.log)。检查 [截图尺寸及关键断言](verified.log) 使用 `verify-evidence.py`。
- [原始弱网失败记录](R05.log) 中首次脚本对目录 GET 延迟，没有命中步骤 POST。修正为真实 verify-action 后在同一合成资料库重跑并增加 31 条场景检查。首轮 [重启端口占用](workers.log) 改为新回环端口复验。核销两人先后顺序不固定，本轮为 409 和 200，图册核验按排序后恰好一个成功、一个冲突检查。
- 以下为本地浏览器命令。主程序只使用现有合成账号与临时密钥，试走和核准均经过 API。默认关闭新版协议的旧版验证使用另一套副本。所有临时服务结束后均退出。

```text
python -u ../walk.py consumer/weak+consumer/revisit explore
python -u ../walk.py again consumer/weak+quality/Q7 l4/editor+consumer/fault business/sticker+consumer/ask inspection/walk+consumer/manual ops/create+consumer/lamp ops/pilot+follow/walk quality/check+l4/prepare merchant+consumer/use desk/answer+l4/result desk/gap+l4/care consumer/revisit+commerce/ledger edges/walk+commerce/claim commerce/lost+version/verify coach/switch+official/publish confirm/ledger/B725 quality/M4+quality/L2
python -u ../extra.py finance lookup
```

首店样本、实际厂家授权、独立盲测、真机和系统剪贴板、外部模型与账单、运行中 PostgreSQL/Nginx、生产安全配置及正式签发开放均未验。未执行对外发送、上线、提交或推送。
