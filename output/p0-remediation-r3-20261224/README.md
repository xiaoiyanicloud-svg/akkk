# 一物一灵 · 第三轮 P0 整改自测

2026-12-24。按[第三轮独立验收](../acceptance-r3-1798102861224/README.md)修复后，在隔离 SQLite 和真实 Chrome 中复测。使用本地演示商家，以及 FAN730–FAN746 中单独生成的测试机型。保留 18 张业务表。截图宽度覆盖商家端 600、900 px 和消费者端 320、390、430 px。

| 项目 | 修复后的实测 | 证据 |
|---|---|---|
| R1 | 后台发布和暂停后，不刷新 H5 点击上一步即阻断。断网时未推进，换版后返回新任务列表，模拟暂停前生成的迟到 200 后再次请求并被阻断。 | [商家发布](evidence/fix_merchant_publish.png) · [暂停回退](evidence/fix_pause_prev.png) · [换版与迟到响应请求](evidence/fix-version.json) |
| R2 | FAN740 家用与办公包装、FAN741 直销与亚马逊渠道，均通过服务端生成的地址返回各自的图片修订，字节与对应原件相同。语言回退测试验证图片与正文均使用有效语言。FAN745 私有试走鉴权加载实际图片。 | [包装逐字节对照](evidence/dual-media.json) · [渠道逐字节对照](evidence/dual-channel.json) · [试走图片](evidence/fix_trial_media.png) |
| R3 | 新回归验证未来生效造成的授权间隔，即使期间无人访问也保持旧发布失效。撤回 r1 后旧包装不可读，另一包装独立核准的 r2 仍可读。继续通过原有撤回、自然到期、连续续期、重新核准及显式重发测试。 | [后端回归](evidence/pytest-delivery.log) |
| R4 | FAN736 未辨识包装时不再出现缺首步的任务，选旅行版后从 1/2 开始。FAN731 无效包装规格组合定位到规格。FAN742 同款中英文使用默认语言。FAN737 从发布中心分别为桌面和立式包装分配任务，试走清单不串包。 | [范围待确认](evidence/fix_scope_hidden.png) · [正确首步](evidence/fix_scope_travel.png) · [修正规格](evidence/fix_corrected_spec.png) · [商家分配](evidence/fix_admin_scope_cases.png) · [多语接口](evidence/languages.json) |
| R5 | FAN731 私有试走选择桌面包装后继续问宽窄规格，选择宽座进入正确任务。FAN743 商家试走时撤回第二步后，界面停止试走，数据库没有登记通过。 | [试走选规格](evidence/fix_trial_spec.png) · [试走撤回](evidence/fix_trial_withdrawn.png) · [数据库摘录](evidence/row-verification.json) |
| R6 | 回归验证未辨识范围且缺必要步骤时拒绝记账。浏览器测试直销、亚马逊、服务器成功入库但回执丢失后重试。两渠道各一笔。FAN746 验证所有必要依赖一致的共同任务可完成，并记录由服务端判定的共同适用依据。 | [回执实测](evidence/events.json) · [可执行共同任务](evidence/fix_true_common_receipt.png) · [数据库摘录](evidence/row-verification.json) |
| R7 | FAN738 在 600 px 商家后台试走并签发新任务。旧步骤草稿 r2、正式版继续 r1。回归保留依赖漂移拒绝、同范围修订冲突和并发发布控制。 | [独立发布](evidence/independent-live.png) · [消费者读到旧版](evidence/independent-old.png) · [数据库摘录](evidence/row-verification.json) |

## 验证环境

隔离副本运行 `python -m pytest -q --tb=short`，[全量记录](evidence/pytest-delivery.log)。两端分别运行 `vue-tsc --noEmit` 和 `npm run build)。前端使用项目现有的商家端 vue-tsc 检查消费者端 tsconfig。[商家构建](evidence/admin-build-delivery.log) · [消费者构建](evidence/frontend-build-delivery.log)

未在 PostgreSQL、真实 Nginx、实体贴纸或手机真机上验证。浏览器下一次受控操作会核验服务器状态，延迟的放行回执需要再核验。服务器无法收回已经显示或被保存的内容。

