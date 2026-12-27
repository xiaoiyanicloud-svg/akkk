# 一物一灵 · 第三轮 P0 独立验收

2026-12-24 · **不签收。R7 通过，R6 部分通过，R1–R5 均有可复现反例。** 不能把这 7 项整体关闭。R4 的漏步同时触发 R6 的错误记账，两处表现来自同一条消费路径。

## 先看一条真实操作路径

在 FAN736 的两个包装下发布同一任务，第一步分别为不同修订，第二步相同。选定包装后[普通版](evidence/specific-default.png)和[旅行版](evidence/specific-travel.png)都显示 1/2，且第一步不同。直接扫码时，系统却把任务列为[各包装共同适用](evidence/common.png)。我点进去直接看见[第 2 步，进度 1/1](evidence/common-in.png)，再点核对结果、已完成，页面显示[服务器已记录](evidence/skip-record.png)。数据库确实新增 FAULT_SOLVED，任务 humid_task，适用范围为空。[操作请求](evidence/skipped.json) · [数据库 events 和 sameTasks](evidence/database.json)

这是同一产品第 2 版、第 3 版重复出现的现象。商家对两个包装分别试走，仍可能漏掉扫码未选包装时的第三条路径。

## 取证范围

- 依据[上轮验收](../audit-p0-1798036465663/README.md)、[整改方说明](../p0-remediation-r2-20261224/README.md)及[工程门禁](../../docs/p0-release-remediation-v1.md)。按当前含未提交改动的工作区验收，HEAD 为 c03eca3。隔离副本与工作区 97 份后端应用、双端 src 和 shared 下的 Python、Vue、TS、CSS 文件逐一比对，未发现差异。
- 新 SQLite 库、18 张业务表，使用本地演示商家身份。新建 FAN730–FAN742 共 13 个桌面风扇测试机型，22 次本地正式版切换、3 次暂停。未使用真实客户数据。通过真实 HTTP 建档、提交核准、构造多范围和异常条件。FAN730、FAN738 从 Chrome 商家端完成试走、签字和发布，其他批量准备通过 HTTP 逐步走服务端会话。FAN737、FAN739 刻意停在候选。浏览器端使用 Playwright 操作本机 Chrome，独立商家和消费者上下文。商家宽 600、900，消费者宽 320–430。断网、延迟、丢失回执、503 为隔离模拟。
- [数据库只读摘录](evidence/database.json)含各机型发布与暂停、试走、核准时间、授权、原件、草稿与正式版对照。时间为 UTC。另附[请求顺序与状态码](evidence/requests.txt)。证据包括 54 张页面截图、4 份媒体实际响应。媒体样本用本轮生成的两张不同截图，方便逐字节核验。
- 后端首次回归 71/72，二维码脚本子进程选错 Python，缺 qrcode。将项目已有虚拟环境置于 PATH 首位后重新完整运行 python -m pytest -q --tb=short，[72/72 通过](evidence/repeat.log)。两端 vue-tsc --noEmit、npm run build 均通过，[商家构建](evidence/admin.log) · [消费者构建](evidence/frontend.log)。未改业务代码、既有测试或前两轮证据。未测运行中的 PostgreSQL、Nginx、多进程、真机扫码、付费模型或生产环境。本轮独立复验聚焦 7 项，其余旧用例以自动回归为限。

## R1　已打开页面的暂停、撤回与换版　未通过

**有效的拦截**　FAN730 后台[紧急暂停](evidence/suspend.png)，未刷新时点[下一步](evidence/post0.png)、[提交结果](evidence/post2.png)均被挡住。FAN732 [书签续看](evidence/continue-before.png)在[暂停后受阻](evidence/continue-after.png)。FAN733 [断网无法前进](evidence/offline.png)。

1. FAN732 消费者停在[第 2 步](evidence/wd-start.png)。商家撤回第 1 步技术核准，公开接口已只剩无关任务 lamp_task。点[上一步仍回到已撤回的第 1 步](evidence/wd-prev.png)，再点[下一步才被挡住](evidence/wd-next.png)。FAN730 [暂停后回退](evidence/post1.png)也能重现。[核准和公开读取对照](evidence/approval.json)
2. FAN733 第 1 步停留期间增发独立任务。点下一步后版本号变成 #2，页面一直显示[核验中](evidence/new-version-2.png)，返回、人工交接和继续均禁用。[按钮状态和请求](evidence/version.json) · [手动刷新后恢复](evidence/new-reload.png)
3. 单独验证迟到回执。暂停前服务端已答 200，浏览器先扣住这份响应，等后台暂停提交后才交付。页面仍[展示第 2 步](evidence/late-reply.png)，[下次点击才拦下](evidence/late-after.png)。这是在途响应的时序窗口，未发现暂停后发起的新核验获得放行。[顺序](evidence/late.json)

**修复落点**　[PublishedTaskView.vue](../../frontend/src/views/PublishedTaskView.vue#L186) 的 handlePrevStep 仅本地递减。换版分支调用 loadPublished 改变 reqSeq，旧 finally 不再释放 busy，加载函数只释放 loading。回退同样要重验，换版时清空旧步骤和操作状态，回到可操作的新任务页。测试恢复前台、超时、乱序和迟到响应，明确正常在途响应的可接受窗口。

## R2　受控图片按发布范围取件　未通过

独立图片在错渠道、错包装、错规格及范围未明确时返回 403，正确包装可读取，200 响应带 no-store。[范围矩阵](evidence/range-media.json)

**决定性反例**　同一个媒体对象分两个修订。先发 r1，再沿用原范围，向第二范围发布 r2。两次都直接使用正式接口自己生成的 public_url，重复获取并比较数据库原件摘要与实际字节。

| 机型及范围 | 该范围发布成员 | 实际读取 |
|---|---|---|
| FAN740 家用 | r1，51,513 字节 | [r2，20,182 字节](evidence/fan740-home.png) |
| FAN740 办公 | r2，20,182 字节 | [r2，20,182 字节](evidence/fan740-office.png) |
| FAN741 直销中文 | r1，51,513 字节 | [r1，51,513 字节](evidence/fan741-home.png) |
| FAN741 亚马逊英文 | r2，20,182 字节 | [r1，51,513 字节](evidence/fan741-office.png) |

[原图 r1](evidence/label.png) · [原图 r2](evidence/independent-buyer.png) · [包装发布成员](evidence/dual-media.json) · [渠道发布成员](evidence/dual-channel.json) · [四份响应摘要](evidence/byte-check.json)。FAN741 两张图的原件许可均允许这两个渠道，错在取错已发布修订，不能据此断言私有原件被公开。

另有 FAN731 请求 en/de 后正文回退 zh，生成的媒体地址仍带 en/de，实际 403。[语言回退](evidence/media-lang.json)

**修复落点**　[有效性计算](../../backend/app/services/official_state_svc.py#L919)按 item_id 存单份媒体绑定，[读取](../../backend/app/services/release_svc.py#L2679)再次用同一 ID 取件。先确定当前发布、有效语言和适用范围，再严格按该成员的对象、修订及冻结许可取件。验收要比对返回字节与对应原件，不能仅检查 200。

## R3　授权中断后的恢复和局部隔离　未通过

- FAN732、735 技术核准撤回后重批同一修订，旧正式版仍阻断，含中间无人访问的情况。FAN732 不相关任务正常，新候选重新试走、发布后恢复。[核准实验](evidence/approval.json)
- FAN731 去掉展示权再补回，期间不读取，同一发布仍 403，重发才 200。到期前连续续期为 200，实际过期后续签为 403，再次发布恢复 200。[续期实测](evidence/renewal.json) · [数据库 rights](evidence/database.json)。早期有一组请求省略 rights，服务端默认仅内部读取，已排除该组并使用明确完整的展示权重测。
- **仍会自动恢复。** 同一发布 pub_ad22d95f9ccc4dc6 下，许可 r12 在 09:07:23 写入，生效时间推迟到 09:07:27。中间图片已 403，等 5 秒再取恢复 200，没有新核准或新发布。r13 改为未来生效，r14 立即改回当前有效，中间未读取也恢复 200。与上面的自然到期不同，此处触发条件是有效起始时间变更。
- **不同修订相互影响。** FAN736 普通包装用 humid_s1@r1，旅行包装用 r2。只撤回 r1 后，两个包装都 409，旅行包装[无法继续](evidence/travel-after-wd.png)。[撤回前后请求](evidence/common.json) · [修订与依赖](evidence/cross.json)

**修复落点**　[许可检查](../../backend/app/services/official_state_svc.py#L815)扫描了历史结束时间，仅检查最新记录的开始时间。需要按各次许可实际接替区间检查连续性。若设计允许预约续权，应在新许可生效前保持仍有效的旧许可，已经中断的对客内容按门禁重新发布。[依赖反查](../../backend/app/services/official_state_svc.py#L972)须保留范围和修订，不能把另一包装的有效版本一并停掉。

## R4　多包装、多规格和共同任务　未通过

- FAN731 正常选 desk 后，消费者确实[再选 thin 或 wide](evidence/buyer-desk.png)。但组合 clip + wide 无效时，页面反复让用户选唯一的 rotor，点击后[仍是原题](evidence/mismatch2.png)。可点重选或人工退出。
- FAN742 同款、同包装，仅中英文内容不同。扫码未指定语言，页面让人[选择唯一硬件款式 A](evidence/nolang.png)，[点击又回到 A](evidence/nolang-repeat.png)。[显式英文可正常进入](evidence/lang-en.png) · [接口对照](evidence/languages.json)
- 最大风险见开头的 FAN736。任务标题和正文相同，依赖的第一步不同，尚未确认包装却能从第二步开始。
- FAN737 商家端实际勾桌面任务、加 desk，再勾立式任务、加 stand。[页面选择](evidence/chip-setup.png)提交的是一组任务和一组全局范围，两种包装各分到两项任务，产生 8 条试走项。[请求及清单](evidence/chips.json) · [数据库 multi](evidence/database.json)。商家在这次操作里无法分别设置归属。该候选未发布。

**修复落点**　[共同内容判断](../../backend/app/services/official_state_svc.py#L1275)只比单个对象的 payload。[步骤组装](../../shared/task-runner/taskRunnerModel.ts#L98)会过滤缺失引用。必须先验证完整任务的有序步骤、必读警示、必要图示、结果和失败出口都一致且可用。缺必要内容就停止执行，不能缩短任务。优先选定有效语言，无效组合要清除冲突的下级条件。[发布中心](../../admin/src/components/guide/ReleaseCenterDrawer.vue#L436)要能逐任务指定范围，冻结前显示每个包装实际会拿到什么。

## R5　私有试走与消费者实际路径　未通过

**已经有效**　未建会话直接交摘要、提前完成、缺步骤、缺试走直接发布均被拒绝。[负例](evidence/invalid-trial.json)　FAN730 在后台实走[三步完成](evidence/trialdone.png)、[人工交接](evidence/trialhandoff.png)、[签字](evidence/signed.png)、[正式发布](evidence/live.png)。[操作记录](evidence/owner.json)可核对服务端会话。未产生工单或试走经营事件。

1. FAN731 同一候选，商家试走选 [desk](evidence/trial-packs.png) 后直接进[窄座 thin](evidence/trial-desk.png)，实际买家还要[选择宽窄](evidence/buyer-desk.png)。[清单](evidence/trial_scope.json)只有包装辨识，没有后续规格辨识。这里无法在试走中覆盖真实多级分支。
2. FAN739 在[试走第 1 步](evidence/trial-wd-before.png)时撤回第 2 步核准。仍可[进入第 2 步](evidence/trial-wd-next.png)、点完成、登记通过。[页面同时提示核准失效、成功路径已通过](evidence/trial-wd-check.png)。数据库 09:09:40 撤回，09:09:42 登记 pass。最终发布按钮禁用，未发生无效发布。[请求与截图文字](evidence/trial-wd.json)

**修复落点**　[清单生成](../../backend/app/services/release_svc.py#L286)在首个差异维度就 break，[试走视图](../../backend/app/services/release_svc.py#L1309)预带了消费者尚未选择的其他条件，[商家端](../../admin/src/components/guide/CandidateTrialRunner.vue#L264)选一次就转 home。让两端从同一入口条件逐级求解。每次推进、登记结果前复核当前对象和授权，已失效的会话不得新增通过记录。

## R6　提交与经营结果　部分通过

- FAN731 [直销宽座](evidence/buyer-wide.png)、[亚马逊入口](evidence/buyer-world.png)均按正确范围上报。故意让服务器先提交成功，再丢掉响应。页面[显示失败可重试](evidence/lost-receipt.png)，[重试成功](evidence/retry-receipt.png)，同一事件 ID 只有一行。[请求与回执](evidence/events.json)　首次无回执时更准确的提示应为“还没收到确认”，因为可能已经落库。
- FAN732 首次[模拟 503](evidence/prior-retry.png)，商家暂停后[重试被拒](evidence/paused-retry.png)，没有记账。[操作记录](evidence/paused-retry.json)
- FAN736 未选包装、实际缺一步的任务仍返回 201，写入 FAULT_SOLVED。[数据库 events](evidence/database.json)里总共 3 行，前两行是 FAN731，第三行是该异常结果。这里的缺陷在记录资格，成功回执与数据库一致。

**修复落点**　[事件校验](../../backend/app/api/h5_routes.py#L906)须核对任务可完整执行。范围未定时只允许已经证明所有必要依赖均一致的共同任务，并标明其适用依据。不能只以 task_ref 存在、场景匹配认定可计入。回归测试应保留真实共同任务的正常完成路径。

## R7　旧任务私稿与独立新任务发布　按原问题通过

- FAN734 修改旧步骤到 r2，单独发布三步新任务。旧步骤线上 r1、私稿 r2，新任务成功上线。再冻结另一新任务，试走后修改选中依赖，发布返回 409，正式版本未变。[选中项、沿用项、草稿与线上对照](evidence/retain.json)
- FAN738 重复相同业务，用 600px 商家页面[生成候选](evidence/independent-candidate.png)、完成 4 条试走、[签字](evidence/independent-sign.png)、[发布 #2](evidence/independent-live.png)。消费者能看见[两项任务](evidence/independent-buyer.png)，旧任务仍是[已核准的内容](evidence/independent-old.png)。[数据库 retained](evidence/database.json)显示 baseA_s1 的 head_rev=2、rev=1、origin=retained。
- FAN736 同范围内冲突修订返回 422，跨包装保留 r1 并发布 r2 成功。[成员对照](evidence/cross.json)　FAN742 并发提交同一候选，一次 200、一次 409，只有一个正式事件。[并发结果](evidence/languages.json)

本项通过仅限冻结、沿用、漂移和发布。跨范围发布后按哪一版读取，仍须整改 R2、R3、R4。

## 建议下一轮签收顺序

1. 先统一发布成员的精确定位，使相同对象在不同包装、渠道、修订下能正确取图、撤权和反查。保留 R7 已通过的行为。
2. 对任务及其必需依赖做完整性校验，消费者、商家试走和完成事件共用同一套判断。以 FAN736 同名、首步不同为首个阻断用例，未确认前不得出现这条残缺任务，更不能落库。
3. 补全授权的历史连续性、前台回退和换版处理。按 FAN731、739、742 补测多级辨识、试走中撤回、同款多语言。复验时保留新产品，交换发布顺序，并核对实际图片字节、试走时间和结果记录。

附带观察，部分窄屏下底栏文字紧贴按钮边缘，英文入口仍有中文操作提示。未作为本次 7 项之外的新增签收要求。

