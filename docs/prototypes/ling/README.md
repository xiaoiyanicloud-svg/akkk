# 一物一灵 · 四大指南与小灵

[打开离线原型](index.html)　[界面与验收规格](../../platform-ling-delivery.md)　[任务表](../../platform-development-queue.md)　[离线走查记录](walkthrough.md)　[源稿](source/ling.fragment.html)　[旧版 Q10 基线](../q7/README.md)

**2026-12-28 · 首批 MVP 新设计**。97 个场景，168 张参考图。覆盖澄川 Q7 净水机、木白 L2 台灯、澄川 T8 随行杯。资料、实物图、许可、回执与口令均为合成样例。所有识别、建档和发布均为本地模拟，未读取真实客户资料。

## 先看商家从零发布一个产品

[直接开始交资料](index.html#start/900) → [只核一次型号差异](index.html#split/900) → [预览整款初稿](index.html#product/900) → [看资料依据](index.html#trace/900) → [核对确认函](index.html#approve/900) → [买家试用](index.html#new-trial/900) → [签发](index.html#authorize/900) → [买家看到的 T8](index.html#cup/390) · [客服看到的 T8](index.html#cup-desk/600)

连续体验时从第一屏点「放入一套示例资料」，许可后生成初稿。对照表里同时有 T8 与 T8-S，选择只做 T8。检查两个动作、部件图和未开放的栏目，展开确认函。核准后分别试问开盖、合盖、能否机洗，最后由负责人确认公开范围。以上直达链接会重建独立样例。

[切到台灯](index.html#lamp/390) 看仅有两栏的产品。切商家选用增补页并核准，买家试用前先切回验证亮度问题不能答。完成演练签发后再问同一问题。T8 与 L2 复用轻量阅读和客服演练组件，Q7 保留完整深度。

## 四大指南与现有产品维护

用浏览器打开同目录 `index.html`，无需服务和账号。选择「从指定场景重开」会重置并重演前置操作。**想看不同角色的同一件事，请在当前页面切换角色**。角色旁可换 Q7、L2 演练样例，T8 首次签发后才可切入。调整宽度保留进度。点击「隐藏角色栏」只看业务画面。刷新或切换指定场景会清除临时输入。

1. [看首页](index.html#home/390)。四张卡分别进入安装、使用、说明书、排障。点图看图解，点相机体验清晰或模糊样片，底部保留四个 Tab。查滤芯仍可直接进入。
2. [试装接水盘](index.html#assembly/390)。看翘边示例 → 返回 → 问小灵 → 点“一侧翘起来了，怎么办？” → 回原步骤。师傅安装的主机另走[开箱与交付](index.html#unpack/390)。
3. [只补缺的一个信息](index.html#clarify/390)。输入「右边是圆环」，确认后查看差异与公开依据。也可直接在首页输入「我的是圆环，盒子写的是 Q7-B，能用吗？」。试试改选、清空交接摘要和撤销。
4. [整理商家资料](index.html#inbox/900)。选择资料，明确允许本轮读取，核对四栏。取消第一份资料再演练，未读取的章节不应有候选。选「日常操作与保养」试着精简标题，保存后切买家检查公开内容。
5. [看横条差异](index.html#conflict/900)。核对原表第 4 行 → 保存私稿 → 登记 J-041 → 只发适配 → 冻结 → 四条试走 → 授权签发。切买家进查型号，再切客服分析横条咨询。比较[仅有技术依据](screens/fit-only-390.png)和[补发服务](screens/with-service-390.png)。
6. [从客服原话起草](index.html#desk/600)。改选「不确定」再生成，不能保留旧型号。切换「已试仍亮」或「没查过」看下一问。查看[受限接待](index.html#missing-scope/600)，记录匿名缺口后切商家产品总览，核对是否收到提示。

## 对照方式

下表左侧链接可在新浏览器标签页打开单个场景，宽度链接打开 PNG。例如 `index.html#water/390`。手机参考 320、390、430 px，桌面参考 600、900、1440 px。按可用窗口宽度选看，全部场景均有 390 或 900 px 参考。

截图使用 Chrome 浅色、100% 缩放、DPR 1，范围是 `iframe#codex-visualization` 内的 `#cc-q7 .screen`。外层演练栏、角色切换、模拟停用开关、示例提问与演练提示不进入正式应用。核对真机时另测软键盘、安全区、放大返回、焦点与弱网。真实数据的内容长度和留白允许变化，关键决策、层级和出口保持一致。

### 消费者

| 点击演练 | 同宽截图 | 任务 | 重点核对 |
| --- | --- | --- | --- |
| [四大指南与小灵](index.html#home/390) | [320 px](screens/home-320.png) · [390 px](screens/home-390.png) · [430 px](screens/home-430.png) | L02 | 四大指南并列首屏，支持点选、输入和看图，无强制聊天。 |
| [选择安装对象](index.html#installation/390) | [320 px](screens/installation-320.png) · [390 px](screens/installation-390.png) · [430 px](screens/installation-430.png) | L03 | 明确主机和选配件的适用范围。 |
| [核对可自装配件](index.html#tray/390) | [390 px](screens/tray-390.png) | L03 | 可选配件单独核对，不算标准装缺件。 |
| [图解组装](index.html#assembly/390) | [320 px](screens/assembly-320.png) · [390 px](screens/assembly-390.png) · [430 px](screens/assembly-430.png) | L03 | 单步动作和正误查看互不干扰。 |
| [错误示意](index.html#tilt/390) | [390 px](screens/tilt-390.png) | L03 | 识别翘角，禁止强行按压，可返回原步。 |
| [正确示意](index.html#level/390) | [390 px](screens/level-390.png) | L03 | 同角度对比，不替用户确认。 |
| [组装中解释](index.html#assembly-help/390) | [390 px](screens/assembly-help-390.png) | L06 | 当前卡点只解释当前配件。 |
| [装后结果核对](index.html#assembly-check/390) | [390 px](screens/assembly-check-390.png) | L03 | 确认、未做、失败、不确定分开。 |
| [开箱点检](index.html#unpack/390) | [320 px](screens/unpack-320.png) · [390 px](screens/unpack-390.png) · [430 px](screens/unpack-430.png) | L03 | 逐项确认，未核齐不能通过。 |
| [找不到定位卡](index.html#locate/390) | [390 px](screens/locate-390.png) | L03 | 看图后返回原行，仍未找到可直接求助。 |
| [专业安装准备](index.html#arrange/390) | [390 px](screens/arrange-390.png) | L03 | 准备、服务、交付各自确认。 |
| [师傅交付](index.html#handover/390) | [390 px](screens/handover-390.png) | L03 | 未交付不试机，已交付与使用目录共用教程。 |
| [使用与保养目录](index.html#usage/390) | [390 px](screens/usage-390.png) | L03 | 取水、清洁、耗材均可直达。 |
| [首次使用](index.html#first/390) | [390 px](screens/first-390.png) | L03 | 不重走开箱，先核实条件和龙头。 |
| [使用教程分步操作](index.html#water/390) | [320 px](screens/water-320.png) · [390 px](screens/water-390.png) · [430 px](screens/water-430.png) | L03 | 步骤图与当前动作一致，底部可直接问。 |
| [步骤内追问](index.html#step-ai/390) | [390 px](screens/step-ai-390.png) | L06 | 带入当前步骤，可一键问也可自由输入。 |
| [解释并回原步骤](index.html#step-answer/390) | [320 px](screens/step-answer-320.png) · [390 px](screens/step-answer-390.png) · [430 px](screens/step-answer-430.png) | L06 | 有依据、有图、可原位返回，不自动判做过。 |
| [核对取水结果](index.html#result/390) | [390 px](screens/result-390.png) | L03 | 失败、未做、异常分开，翻页无成功事件。 |
| [日常保养](index.html#care/390) | [390 px](screens/care-390.png) | L03 | 区分可自行查看和需核实的内容。 |
| [说明书目录](index.html#library/390) | [320 px](screens/library-320.png) · [390 px](screens/library-390.png) · [430 px](screens/library-430.png) | L04 | 目录定位部件、图解和关联教程。 |
| [部件热点与反查](index.html#partmap/390) | [320 px](screens/partmap-320.png) · [390 px](screens/partmap-390.png) · [430 px](screens/partmap-430.png) | L04 | 点图和点列表双向联动。 |
| [按键说明](index.html#tap/390) | [390 px](screens/tap-390.png) | L04 | 查说明不启动动作，返回仍是原部件。 |
| [按现象排障](index.html#trouble/390) | [320 px](screens/trouble-320.png) · [390 px](screens/trouble-390.png) · [430 px](screens/trouble-430.png) | L04 | 亮灯、无出水、危险和描述不清分流。 |
| [提示灯排查](index.html#lights/390) | [390 px](screens/lights-390.png) | L04 | 一次澄清，没查和已试失败处理不同。 |
| [无出水排查](index.html#dry/390) | [390 px](screens/dry-390.png) | L04 | 已试过不重试，未试可看取水教程。 |
| [Q7 专属 AI](index.html#ai/390) | [320 px](screens/ai-320.png) · [390 px](screens/ai-390.png) · [430 px](screens/ai-430.png) | L05 / L06 | 同一产品内输入日常用语，有任务或人工出口。 |
| [只补缺失的面板特征](index.html#clarify/390) | [390 px](screens/clarify-390.png) | L06 | 只提供包装时可说出面板特征，前一条包装信息保留。 |
| [小灵核对已知信息](index.html#readback/390) | [390 px](screens/readback-390.png) | L06 | 提取款式、外盒，先核对再查正式内容。 |
| [标记不同的答复](index.html#comparison/390) | [320 px](screens/comparison-320.png) · [390 px](screens/comparison-390.png) · [430 px](screens/comparison-430.png) | L06 | 区分用户说的标记和厂家结论。 |
| [查看公开依据](index.html#citation/390) | [390 px](screens/citation-390.png) | L06 | 不透出私有原表和回执。 |
| [可删改交接摘要](index.html#transfer/390) | [320 px](screens/transfer-320.png) · [390 px](screens/transfer-390.png) · [430 px](screens/transfer-430.png) | L06 | 只带确认事实，不自动外发。 |
| [图片辅助入口](index.html#photo/390) | [390 px](screens/photo-390.png) | L06 | 仅用样片，保留手动选择。 |
| [清晰图候选](index.html#photo-check/390) | [390 px](screens/photo-check-390.png) | L06 | 图片只给候选，先由本人确认。 |
| [看不清不猜测](index.html#blur/390) | [390 px](screens/blur-390.png) | L06 | 可重选、手动认款或求助。 |
| [助手不可用](index.html#fallback/390) | [390 px](screens/fallback-390.png) | L05 | 保留已选款，手动核对。 |
| [选面板](index.html#panel/390) | [390 px](screens/panel-390.png) | L06 | 对照面板，保留看不清、型号不符和放大返回的出口。 |
| [圆环适配答案](index.html#answer/390) | [390 px](screens/answer-390.png) | L06 | 先给完整标记 Q7-A，查到答案即可结束。 |
| [未拆封核对](index.html#box/390) | [390 px](screens/box-390.png) | L06 | 未拆封也能核对。改选面板时清除原标记。 |
| [标记不同，交给客服](index.html#help/390) | [390 px](screens/help-390.png) | L06 | 摘要可编辑和清空。转交不等于完成或申请补件。 |
| [换过仍亮](index.html#fault/390) | [390 px](screens/fault-390.png) | L04 / L06 | 区分没查过和已试过仍亮，避免让人重复做。 |
| [风险停止](index.html#risk/390) | [320 px](screens/risk-320.png) · [390 px](screens/risk-390.png) · [430 px](screens/risk-430.png) | L05 | 危险信息优先，停止常规操作路径。 |
| [随箱物品](index.html#parts/390) | [390 px](screens/parts-390.png) | L03 / S04 | 先核对物品，无有效政策时不承诺免费。 |
| [店铺服务](index.html#service/390) | [390 px](screens/service-390.png) | L06 | 保留已确认事实，引导回原购买渠道。 |
| [仅发布适配后的横条款](index.html#fit-only/390) | [390 px](screens/fit-only-390.png) | L08 | 横条可查 Q7-B，更换方式仍需向店铺核实。 |
| [补发服务后的横条款](index.html#with-service/390) | [390 px](screens/with-service-390.png) | L08 | 售后单独核准并再发布，才显示专业更换提示。 |
| [台灯 · 可用目录](index.html#lamp/390) | [320 px](screens/lamp-320.png) · [390 px](screens/lamp-390.png) · [430 px](screens/lamp-430.png) | L02 | 只列使用教程、说明书，不强制安装和排障。 |
| [台灯 · 原文与图示](index.html#lamp-manual/390) | [390 px](screens/lamp-manual-390.png) | L04 | 点按开关图解，只读不计完成。 |
| [台灯 · 任务内问答](index.html#lamp-use/390) | [390 px](screens/lamp-use-390.png) | L06 | 同一任务返回，不问面板和滤芯。 |
| [台灯 · 尚未核准](index.html#lamp-gap/390) | [390 px](screens/lamp-gap-390.png) | L05 | 未核准的亮度内容不能对客，保留求助。 |
| [台灯 · 增补发布后](index.html#lamp-live/390) | [390 px](screens/lamp-live-390.png) | L08 | 新内容正式发布后才可读取，旧开关教程保留。 |
| [新产品的买家首页](index.html#cup/390) | [390 px](screens/cup-390.png) | L08 | 只公开本款获准内容，与已发布范围一致。 |

### 商家后台

| 点击演练 | 同宽截图 | 任务 | 重点核对 |
| --- | --- | --- | --- |
| [产品总览与四栏](index.html#overview/900) | [600 px](screens/overview-600.png) · [900 px](screens/overview-900.png) · [1440 px](screens/overview-1440.png) | L07 | 可直接发布新产品，或对已有产品用小灵整理资料、试问。 |
| [从资料发布新产品](index.html#start/900) | [600 px](screens/start-600.png) · [900 px](screens/start-900.png) · [1440 px](screens/start-1440.png) | L07a | 从空白开始，不填技术表，先私有收件。 |
| [整套资料与读取权限](index.html#files/900) | [600 px](screens/files-600.png) · [900 px](screens/files-900.png) · [1440 px](screens/files-1440.png) | L07a | 收件与同意读取分开，重复资料不重复处理。 |
| [资料缺失的补救](index.html#missing-file/900) | [600 px](screens/missing-file-600.png) · [900 px](screens/missing-file-900.png) | L07a | 单份收件可暂存，未读不补造。 |
| [只问有影响的差异](index.html#split/900) | [600 px](screens/split-600.png) · [900 px](screens/split-900.png) · [1440 px](screens/split-1440.png) | L07b | 保留型号后缀和差异，不能直接合并。 |
| [AI 整款初稿](index.html#product/900) | [600 px](screens/product-600.png) · [900 px](screens/product-900.png) · [1440 px](screens/product-1440.png) | L07b | 优先展示买家能用的成品，列明留空项。 |
| [整理结果与来源追溯](index.html#trace/900) | [600 px](screens/trace-600.png) · [900 px](screens/trace-900.png) · [1440 px](screens/trace-1440.png) | L07b | 查看逐份读取范围与原文，旧款和私有信息不混入。 |
| [就地对照原文](index.html#source-edit/900) | [600 px](screens/source-edit-600.png) · [900 px](screens/source-edit-900.png) | L07b | 只改一个对象，保存当前私稿，技术内容另核。 |
| [核对厂家确认函](index.html#approve/900) | [600 px](screens/approve-600.png) · [900 px](screens/approve-900.png) | L07c | 勾选前核对原文和范围，必须由有权人员登记。 |
| [新产品首发试用](index.html#new-trial/900) | [600 px](screens/new-trial-600.png) · [900 px](screens/new-trial-900.png) · [1440 px](screens/new-trial-1440.png) | L08 | 两个正例与一个未收录问题分别试用。 |
| [确认公开范围](index.html#authorize/900) | [600 px](screens/authorize-600.png) · [900 px](screens/authorize-900.png) · [1440 px](screens/authorize-1440.png) | L08 | 签发与厂家核准分开，排除未核准栏目。 |
| [发布回执与回读](index.html#published/900) | [600 px](screens/published-600.png) · [900 px](screens/published-900.png) | L08 | 回买家入口、客服台核实，其他产品不变。 |
| [商家资料选择与授权](index.html#inbox/900) | [900 px](screens/inbox-900.png) | L07 | 私有收件与允许 AI 读取分开。 |
| [四栏候选与缺口](index.html#coach/900) | [600 px](screens/coach-600.png) · [900 px](screens/coach-900.png) · [1440 px](screens/coach-1440.png) | L07 | 只处理已选择的原件，缺资料时不生成。 |
| [单项对照与编辑](index.html#single/900) | [600 px](screens/single-600.png) · [900 px](screens/single-900.png) · [1440 px](screens/single-1440.png) | L07 | 并排看原文与成品，每次只采纳一项。 |
| [私稿已暂存](index.html#saved/900) | [900 px](screens/saved-900.png) | L07 | 公开内容不随草稿变化。 |
| [两款原文差异](index.html#conflict/900) | [600 px](screens/conflict-600.png) · [900 px](screens/conflict-900.png) · [1440 px](screens/conflict-1440.png) | L07 | 新旧两条证据分开，进入原核准链。 |
| [正式指南试问](index.html#probe/900) | [900 px](screens/probe-900.png) | L08 | 只测正式版，不代替私有试走或签发。 |
| [改款与成品对照](index.html#merchant/900) | [600 px](screens/merchant-600.png) · [900 px](screens/merchant-900.png) · [1440 px](screens/merchant-1440.png) | L07 | 左侧先看买家成品，右侧处理本次改款。 |
| [选错证据](index.html#proof/900) | [900 px](screens/proof-900.png) | L07 | 错行给出原因，不能保存为横条依据。 |
| [匹配原表并存稿](index.html#draft/900) | [900 px](screens/draft-900.png) | L07 | 一次改一个对象。存为私稿，线上仍读原版。 |
| [技术核准回执](index.html#receipt/900) | [900 px](screens/receipt-900.png) | L08 | 核对回执与适用范围，分开登记技术、售后。 |
| [发布范围选择](index.html#scope/900) | [900 px](screens/scope-900.png) | L08 | 区分新增、沿用和暂不发，先确认此次签发范围。 |
| [横条款私有试走](index.html#trial/900) | [600 px](screens/trial-600.png) · [900 px](screens/trial-900.png) · [1440 px](screens/trial-1440.png) | L08 | 四条路径各有终点，试走无正式事件。 |
| [版本与停发](index.html#history/900) | [900 px](screens/history-900.png) | L08 / V01 | 可检查在用版本、停发影响和恢复范围。 |
| [样贴重验](index.html#sticker/900) | [900 px](screens/sticker-900.png) | V04 | 样贴退回后需重新核对，不自动放行批印。 |
| [经营记录](index.html#money/900) | [900 px](screens/money-900.png) | Q02 / S03 · C12 | 仅核销不计拦退，未知净额不写成零。 |
| [台灯 · 适用性与资料](index.html#lamp-owner/900) | [600 px](screens/lamp-owner-600.png) · [900 px](screens/lamp-owner-900.png) · [1440 px](screens/lamp-owner-1440.png) | L07 | 不适用与缺资料分别表示，单独许可。 |
| [台灯 · 私有试问](index.html#lamp-trial/900) | [600 px](screens/lamp-trial-600.png) · [900 px](screens/lamp-trial-900.png) | L08 | 同一核准与试走顺序，不能以公开问答替代。 |

### 客服台

| 点击演练 | 同宽截图 | 任务 | 重点核对 |
| --- | --- | --- | --- |
| [接待答复](index.html#support/900) | [600 px](screens/support-600.png) · [900 px](screens/support-900.png) · [1440 px](screens/support-1440.png) | L09 | 答复与查口令分开，引用与买家一致的正式答案。 |
| [客服按原话分析](index.html#desk/900) | [900 px](screens/desk-900.png) | L09 | 按本单提取，客服可更正。 |
| [客服核实后起草](index.html#draft-reply/900) | [600 px](screens/draft-reply-600.png) · [900 px](screens/draft-reply-900.png) · [1440 px](screens/draft-reply-1440.png) | L09 | 引用当前正式答案，选中文字不等于发出。 |
| [已试失败接手](index.html#escalate/900) | [900 px](screens/escalate-900.png) | L09 | 不再派同一步，保留待跟进。 |
| [未公开款式反馈](index.html#missing-scope/900) | [600 px](screens/missing-scope-600.png) · [900 px](screens/missing-scope-900.png) · [1440 px](screens/missing-scope-1440.png) | L09 | 纯站内无链接，只传问题类型给负责人。 |
| [仅站内支持](index.html#restricted/900) | [900 px](screens/restricted-900.png) | L09 | 全程站内文字，不能通过切页带出外链。 |
| [粘贴多个口令](index.html#codes/900) | [900 px](screens/codes-900.png) | Q09 · C11 | 粘贴 A309 B725 先选单，换码清空上一单操作。 |
| [核销前确认](index.html#verify/900) | [900 px](screens/verify-900.png) | Q09 · C11 | Enter 只查询。单独确认核销，回复由客服决定。 |
| [后续结果确认](index.html#outcome/900) | [900 px](screens/outcome-900.png) | S02 / S03 · C12 | 后续结果和核销分开，更正后保留核销事实。 |
| [多会话跟进](index.html#follow/900) | [900 px](screens/follow-900.png) | Q09 · 后续评审 | 切会话避免串单。首批在原渠道跟进。 |
| [台灯 · 发布后的客服建议](index.html#lamp-support/900) | [600 px](screens/lamp-support-600.png) · [900 px](screens/lamp-support-900.png) | L09 | 引用本产品的当前发布依据，旧答和手工输入不串用。 |
| [新产品的客服答复](index.html#cup-desk/900) | [600 px](screens/cup-desk-600.png) · [900 px](screens/cup-desk-900.png) | L09 | 同正式版、同适用条件，点击选中不会发送。 |

### 平台运营

| 点击演练 | 同宽截图 | 任务 | 重点核对 |
| --- | --- | --- | --- |
| [交付队列](index.html#ops/900) | [600 px](screens/ops-600.png) · [900 px](screens/ops-900.png) · [1440 px](screens/ops-1440.png) | V04 · 后续评审 | 看交付异常与责任方，平台不替厂家签发。 |
| [平台抽查答复边界](index.html#quality/900) | [900 px](screens/quality-900.png) | L08 | 只展示合成问题和预期，不展示私稿或买家原文。 |
| [同名企业开通](index.html#onboarding/900) | [900 px](screens/onboarding-900.png) | V05 · 后续评审 | 同名企业独立核实，账号冲突不泄露另一企业。 |
| [样贴退回复核](index.html#inspection/900) | [900 px](screens/inspection-900.png) | V04 · 后续评审 | 平台复核与商家样贴实扫分开。 |
| [试点复核](index.html#pilot/900) | [900 px](screens/pilot-900.png) | S05 · 后续评审 | 区分演练、实测与真实商户证据。 |

## 使用边界

本版首批目标为 L01–L10 及 Q10 回归。图中的 V、S 项是延续上一版的后续路径。真实联系、跨班跟进、来源审核、报表、运营抽查分别以权限与现行任务范围为准。

源稿与独立页面各保存一份界面。修改时一并更新离线页、场景回放和对应截图。项目中已有的 Q7 独立文件和原型证据保持原样。请勿把示例规则、角色选择、临时内存、公开素材以外的原文或演练数据复制到业务代码。
