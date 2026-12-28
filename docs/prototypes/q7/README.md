# 一物一灵 · Q7 前后台 UI 与交互原型

**旧版存档**　本目录保留 Q10 的 UI 对照基线。当前开发请打开[四大指南与小灵](../ling/index.html)、[商家发布新产品](../ling/index.html#start/900)和[新截图索引](../ling/README.md)。

[打开离线交互原型](index.html) · [查看原始 HTML 片段](source/q7.fragment.html) · [开发任务表](../../platform-development-queue.md) · [首批交付与 C01–C12](../../platform-first-delivery.md) · [四端交互说明](../../platform-interaction-revision.md)

2026-12-28 归档。四个角色共 32 个场景，58 张同宽参考图。Q7、回执、口令和经营数据均为演练样例。画面中的「第 3 版」「第 4 版」指样例产品的发布版本。

## 怎么打开和对照

1. 在项目里用桌面浏览器直接打开 `docs/prototypes/q7/index.html`，不需要安装依赖、启动服务、联网或登录。若编辑器只显示 HTML 源码，用浏览器打开该文件。
2. 连续演练时，在**同一标签页内切换角色**。例如商家发布后切到消费者和客服台，检查两边是否读到同一结果。调整「画面宽度」保留当前操作。
3. 定位单个页面时，在下表点场景名，或用「从指定场景重开」。该操作会从头重演这一场景。刷新也会重新演练，之前的手工改动不会保存。「回到初始版」回到只公开圆环款的第 3 版。
4. 还原 UI 时选择目标宽度，点「隐藏角色栏」。原型外层工具栏、角色切换、演练提示和周围留白不进入业务页面。截图采用 Chrome 浅色模式、100% 缩放、设备像素比 1。对照时优先看层级、换行、滚动、按钮位置及反馈。窗口容纳不下时先放宽浏览器。
5. 下表场景名链接到默认宽度，数字链接到对应 PNG。可把 `#场景标识/宽度` 追加在文件地址后，在新标签打开，例如 `index.html#trial/600`。自动化截取区域是 `iframe#codex-visualization` 内的 `#cc-q7 .screen`。

## 先走三条路径

- **买家查型号**　回到初始版 → 查滤芯型号 → 圆环 → Q7-A → 核对未拆封外盒 → 标记不同 → 编辑给客服的话。再返回改选面板，确认不沿用刚才的答案。
- **商家改款**　切商家后台 → 核对原表 → 选横条对应行 → 保存私稿 → 核对并登记 J-041 → 只发适配查询 → 冻结 → 试走圆环、横条、不能辨认、已试失败 → 确认授权并签发。切消费者查看横条，再由商家登记 S-012、重新试走签发。对比[仅发适配](screens/fit-only-390.png)和[再发服务](screens/with-service-390.png)。
- **客服查单**　到客服台粘贴 `A309 B725` → 选择口令 → 查看单据 → 单独确认核销。样例中仅 A309 命中。改查 B725 后不能继续操作 A309。选中回复文字不会发出消息。

## 按任务找场景

首批按 G01–G03、Q01–Q10 执行。V、S 和标为「后续评审」的内容用于理解后续体验，本轮交付范围以任务表为准。表中的 C 编号指真实系统还需验证的用例。截图只记录这一刻的画面。

### 消费者

| 交互场景 | 截图宽度 | 对应任务 | 还原时核对 |
| --- | --- | --- | --- |
| [产品指南](index.html#home/390) | [320 px](screens/home-320.png) · [390 px](screens/home-390.png) · [430 px](screens/home-430.png) | Q04 · C01 | 单一产品图和四个 Tab。选「查滤芯型号」即可继续。 |
| [选面板](index.html#panel/390) | [320 px](screens/panel-320.png) · [390 px](screens/panel-390.png) · [430 px](screens/panel-430.png) | Q06 · C02 | 对照面板，保留看不清、型号不符和放大返回的出口。 |
| [圆环适配答案](index.html#answer/390) | [320 px](screens/answer-320.png) · [390 px](screens/answer-390.png) · [430 px](screens/answer-430.png) | Q06 · C01 | 先给完整标记 Q7-A，查到答案即可结束。 |
| [未拆封核对](index.html#box/390) | [320 px](screens/box-320.png) · [390 px](screens/box-390.png) · [430 px](screens/box-430.png) | Q06 · C03 | 未拆封也能核对。改选面板时清除原标记。 |
| [标记不同，交给客服](index.html#help/390) | [320 px](screens/help-320.png) · [390 px](screens/help-390.png) · [430 px](screens/help-430.png) | Q06 · C04–C05 | 摘要可编辑和清空。转交不等于完成或申请补件。 |
| [换过仍亮](index.html#fault/390) | [390 px](screens/fault-390.png) | Q06 / V02 · C04 | 区分没查过和已试过仍亮，避免让人重复做。 |
| [AI 助手](index.html#ai/390) | [390 px](screens/ai-390.png) | V03 | 按问题指向已核准内容，含糊时澄清。 |
| [风险停止](index.html#risk/390) | [320 px](screens/risk-320.png) · [390 px](screens/risk-390.png) · [430 px](screens/risk-430.png) | V03 | 危险信息优先，停止常规操作路径。 |
| [随箱物品](index.html#parts/390) | [390 px](screens/parts-390.png) | S04 | 先核对物品，无有效政策时不承诺免费。 |
| [店铺服务](index.html#service/390) | [390 px](screens/service-390.png) | Q06 · C04 | 保留已确认事实，引导回原购买渠道。 |
| [仅发布适配后的横条款](index.html#fit-only/390) | [390 px](screens/fit-only-390.png) | Q08 · C07 | 横条可查 Q7-B，更换方式仍需向店铺核实。 |
| [补发服务后的横条款](index.html#with-service/390) | [390 px](screens/with-service-390.png) | Q08 · C07 | 售后单独核准并再发布，才显示专业更换提示。 |

### 商家后台

| 交互场景 | 截图宽度 | 对应任务 | 还原时核对 |
| --- | --- | --- | --- |
| [改款与成品对照](index.html#merchant/900) | [600 px](screens/merchant-600.png) · [900 px](screens/merchant-900.png) · [1440 px](screens/merchant-1440.png) | Q07 · C06 | 左侧先看买家成品，右侧处理本次改款。 |
| [产品总览与四栏](index.html#overview/900) | [900 px](screens/overview-900.png) | Q07 | 产品说明书、安装指南、日常操作与保养、故障排查均可达。 |
| [选错证据](index.html#proof/900) | [900 px](screens/proof-900.png) | Q07 · C06 | 错行给出原因，不能保存为横条依据。 |
| [匹配原表并存稿](index.html#draft/900) | [600 px](screens/draft-600.png) · [900 px](screens/draft-900.png) · [1440 px](screens/draft-1440.png) | Q07 · C06 | 一次改一个对象。存为私稿，线上仍读原版。 |
| [技术核准回执](index.html#receipt/900) | [600 px](screens/receipt-600.png) · [900 px](screens/receipt-900.png) · [1440 px](screens/receipt-1440.png) | Q07 · C06 | 核对回执与适用范围，分开登记技术、售后。 |
| [发布范围选择](index.html#scope/900) | [900 px](screens/scope-900.png) | Q08 · C07–C08 | 区分新增、沿用和暂不发，先确认此次签发范围。 |
| [横条款私有试走](index.html#trial/900) | [600 px](screens/trial-600.png) · [900 px](screens/trial-900.png) · [1440 px](screens/trial-1440.png) | Q05 / Q08 · C09 | 四条路径各有终点，试走无正式事件。 |
| [版本与停发](index.html#history/900) | [900 px](screens/history-900.png) | Q08 / V01 | 可检查在用版本、停发影响和恢复范围。 |
| [样贴重验](index.html#sticker/900) | [900 px](screens/sticker-900.png) | V04 | 样贴退回后需重新核对，不自动放行批印。 |
| [经营记录](index.html#money/900) | [900 px](screens/money-900.png) | Q02 / S03 · C12 | 仅核销不计拦退，未知净额不写成零。 |

### 客服台

| 交互场景 | 截图宽度 | 对应任务 | 还原时核对 |
| --- | --- | --- | --- |
| [接待答复](index.html#support/900) | [600 px](screens/support-600.png) · [900 px](screens/support-900.png) · [1440 px](screens/support-1440.png) | Q09 · C10 | 答复与查口令分开，引用与买家一致的正式答案。 |
| [仅站内支持](index.html#restricted/900) | [900 px](screens/restricted-900.png) | Q09 · C10 | 全程站内文字，不能通过切页带出外链。 |
| [粘贴多个口令](index.html#codes/900) | [900 px](screens/codes-900.png) | Q09 · C11 | 粘贴 A309 B725 先选单，换码清空上一单操作。 |
| [核销前确认](index.html#verify/900) | [900 px](screens/verify-900.png) | Q09 · C11 | Enter 只查询。单独确认核销，回复由客服决定。 |
| [后续结果确认](index.html#outcome/900) | [900 px](screens/outcome-900.png) | S02 / S03 · C12 | 后续结果和核销分开，更正后保留核销事实。 |
| [多会话跟进](index.html#follow/900) | [600 px](screens/follow-600.png) · [900 px](screens/follow-900.png) · [1440 px](screens/follow-1440.png) | Q09 · 后续评审 | 切会话避免串单。首批在原渠道跟进。 |

### 平台运营

| 交互场景 | 截图宽度 | 对应任务 | 还原时核对 |
| --- | --- | --- | --- |
| [交付队列](index.html#ops/900) | [600 px](screens/ops-600.png) · [900 px](screens/ops-900.png) · [1440 px](screens/ops-1440.png) | V04 · 后续评审 | 看交付异常与责任方，平台不替厂家签发。 |
| [同名企业开通](index.html#onboarding/900) | [900 px](screens/onboarding-900.png) | V05 · 后续评审 | 同名企业独立核实，账号冲突不泄露另一企业。 |
| [样贴退回复核](index.html#inspection/900) | [900 px](screens/inspection-900.png) | V04 · 后续评审 | 平台复核与商家样贴实扫分开。 |
| [试点复核](index.html#pilot/900) | [900 px](screens/pilot-900.png) | S05 · 后续评审 | 区分演练、实测与真实商户证据。 |

## 实现边界与源稿

- 在 [源稿](source/q7.fragment.html) 中搜索 `merchant()`、`publish()`、`consumer(trial)`、`cs()`、`ops()` 定位页面。由 `update()` 和 `root.addEventListener('click' …)` 连接操作。页面样式和示意图也在此文件内。
- `index.html` 内嵌独立副本及离线对照工具，可以单文件打开。源稿修改不会同步到离线副本。后续改稿时同步更新副本、受影响截图和索引，保留场景直达和离线限制。
- 在已有 Vue 双端和共享组件中还原。不要移植演练账号、角色切换、虚构产品信息、浏览器内审批或模拟账本。AI、核准、试走、样贴和核销在此仅模拟状态变化。真实权限、精确版本、撤权、并发和数据隔离须经服务端及独立浏览器上下文验收。
- 提交验收材料时，按任务编号列出原型场景、实装同宽截图、操作结果和仍有的差异。原型参考图与实装证据分开存放。
