# 从空店到第三版 · 整改前验收

2026-12-29　|　代码 `22f7ee4`　|　合成店铺与合成原件　|　仅本机

[开发方案与实施顺序](../../docs/merchant-zero-to-release-plan-20261229.md)　·　[功能矩阵及 A01–A22 / M01–M12](functional-matrix.md)　·　[312 张可筛选截图](gallery.html)　·　[119 条路由与测试索引](coverage.md)　·　[版本账本与文件核对](facts.json)

**判断**　对准备过的资料、接受人工辅导的商家，可以从空店走到买家和客服回读。当前还不能按普通商家自助上线验收。六件混传后最终发布的是另交的定位说明，商家最想让买家核对的耗材代号没有随原稿发布。独立适配查询可做分款核准，两条流程没有自然衔接。以下记录冻结在整改前，后续修复以开发方案链接的新证据为准。

## 先看这六处

| 商家动作 | 实际结果 | 可复查现场 |
|---|---|---|
| 上传已有说明书 | 普通排版 PDF 和 TXT 各读到 7 行，零型号、零目标。标注版产生 4 项，遇到耗材代号时整批保存失败 | [混传](screens/05-mixed-600.png) · [自然文档](screens/21-normal-900.png) · [阻断](screens/08-code-rejected-900.png) |
| 在步骤中上传图片 | 提示已选用，原文位置消失，存回时报另一个错误 | [编辑](screens/27-inline-600.png) · [保存](screens/28-inline-save-600.png) |
| 上线后只改服务说明 | 无有效免费政策，直接写入“一律免费补发”，同版买家和助手立即复述。随后已恢复中性，未创建申领或发货 | [写入](screens/53-write-900.png) · [服务](screens/53-contact-390.png) · [助手](screens/53-answer-390.png) |
| 上传同名修订稿 | `409` 要求从旧目标编辑，但操作与结果只读。只改常见问法能发第二版 | [同名](screens/55-same-title-900.png) · [只读](screens/56-editor-900.png) · [第二版](screens/57-receipt-900.png) |
| 暂停整款 | 新开原码被拦，已打开的目录仍能展开两步操作，点进或继续才被拦 | [目录](screens/75-category-390.png) · [进入](screens/75-open-390.png) · [继续](screens/75-next-390.png) |
| 导出离线包 | JSON 和 HTML 均嵌入第二版四个标题，解压后从磁盘打开，贴纸两张可见，四项标题显示 0 项 | [实开](screens/78-offline-local-900.png) · [清单](facts.json) |

## 三家签发与一家压力测试

运营页从零开通 4 个同名合成企业。3 家店建成同铭牌 `CQ-07A`，各有独立原码。第四家仅测收件、冲突和故障，不发布。每次从负责人实际登录界面进入；本次“核准、签名、实扫”均由脚本在独立合成环境演练，没有现实效力。

| 店铺 | 动作 | 事件 | 实际关联的人工试走 |
|---|---|---|---:|
| 直销 | 替换资料后四项首发 | `pub_a5883d94fe094b1e` | 13 |
| 手动 | 关整理，手指原文，只有买家阅读 | `pub_5c91696f37f64b29` | 3 |
| 直销 | 一项常见问题改为第 2 稿，另三项沿用 | `pub_f0944b87846a4185` | 13 |
| 站内 | 亚马逊，只回原订单 | `pub_965b9464a77845a8` | 4 |
| 手动 | 暂停，历史复制成仅内部第 2 稿，再选用途为第 3 稿，重核重走。签发回包丢失后查询同一回执 | `pub_b3bf5c6741c1414f` | 3 |
| 直销 | 暂停，沿用仍有效的核准稿，重新试走和签发 | `pub_6af725be294c41a2` | 13 |

另有两条暂停记录。共 49 条人工结果与发布事件逐条核对了企业、快照、摘要与通过状态。T17 同时保存试走会话、系统检查、验样和未签发的试走，不能用表总行数替代。T09 为 0，主向导走本地规则；补充场景另验建档辅导。无头浏览器扫码接口返回 `201` 且标为 `bot_ua`，主库 T04 为 0。主库无合资格补件，T05 为 0，另库验工单。[页面观察](observations.jsonl)与[请求](requests.jsonl)保留重试和调试片段，按最终回执认定，不能累计成商家完成率或耗时。

## 复验与约束

1. 用新目录复制本目录脚本，依赖为既有本地验收 Python、Node、Chrome、项目依赖和合成图片。`prepare.ps1 prepare` 只向空目录复制白名单，在双端创建本地依赖联接。校对 [216 份文件](source.sha256)。`prepare.ps1 suite`、`prepare.ps1 web` 全部通过。[后端](suite.log) · [商家类型](admin-types.log) / [构建](admin-build.log) · [买家类型](frontend-types.log) / [构建](frontend-build.log)。首轮子进程解析到系统 Python 占位程序，修正解释器目录后全量复跑。`python routes.py` 另建副本旁听 128 项，结果不重复相加。[执行](routes.log) · [明细](test-routes.jsonl)。
2. `fixtures.py` 生成合成文本、PDF、Word、表格。`prepare.ps1 serve` 只启用 18629 / 15629 / 15630 回环，`LOAD_DEMO_DATA=false`、`LLM_PROVIDER=disabled`。`node browser.cjs bootstrap`、`draft` 先在默认禁写下观察。仅本轮临时 `lab/mode` 切至 `local` 后执行 `publish`、`intake intake`、`manual manual`、`buyer`、`staff`、`revise`、`amazon amazon`、`buyer`、`delivery`、`compare`、`pause manual`、`resume manual`、`stale`、`more intake`。补测 `python extras.py`、`python edges.py`，需主店和客服账号、站内店及合成短片。`python facts.py` 只读核对，解压副本；将临时模式改回 `disabled` 后 `node browser.cjs return` 确认仍可读且不可试签。写入本轮 `lab/stop` 结束服务。部分脚本特意复现整改前缺陷，仅用于基线。
3. [独立浏览器断言](browser-results.log)用 `broader.ps1 stage -Independent`、`broader.ps1 main -Independent`，复用前轮脚本，重定向临时目录、端口和 Vite 缓存。首次共用缓存造成 6 个超时，分离缓存后从新库重跑 31 个场景全部通过。`broader.ps1 extra` 另用默认禁写副本验证财务及分款撤权。补充库预置测试角色、订单与合成材料，不冒充从空店获取的成果。[脱敏记录](supplement.jsonl)。
4. `pg.py prepare start verify`、`events race media traffic`、`archive recovery`、`stop`。用本机已安装媒体镜像挂载本次后端、双前端独立构建、本机自签 TLS、Nginx、PostgreSQL 双进程。Q 分款允许签发，新指南冻结被拒。24 路同版读、60 次扫码、开通和签发各 6 个竞争写、40 个并发上传、短片转码、旧 5 表升级两次、18 表异库摘要一致、异卷 71 文件、会话失效及切回原库。[入口与门禁](pg-prepare.log) · [并发](pg-events.log) · [恢复](pg-archive.log) · [停栈](pg-stop.log)。未重建原始生产镜像。
5. 运行 `supplement.py`、`coverage.py`、`gallery.py` 生成导航。312 张最终截图、161 个场景标识，320 / 390 / 430 / 600 / 900 / 1440 px，测量页面和指定容器无横向溢出。600 px 仍可见双栏拥挤，不能据此认定符合单栏或易用性要求。临时库、凭据和浏览器状态只在忽略的 `lab/`，不能对外分发。未使用真实客户、第三方付费模型、实机、真实群机器人、生产网络或生产库。
