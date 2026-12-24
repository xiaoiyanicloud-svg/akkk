# 一物一灵 · 数据架构与表级契约 0.4

[基线](README.md) · [逐字段目录](product-field-storage-v04.md) · [事务、迁移与验收](product-lifecycle-v04.md)

**拟议目标，未建表。** 这里约定持久化边界、业务键、约束和索引，不提供可执行 DDL。计数只含业务表，排除迁移工具元数据、视图、文件目录和临时缓存。

## 1　五张表能支撑到哪里

现有[运行模型](../backend/app/models/db_models.py)、[部署结构](../deploy/postgres_schema.sql)有 5 张业务表。机型持有一份 config_json，已发布正文和部分草稿在同一个聚合中，原件独立存盘。单人维护一版线性指南时可以继续做演示和短期止损。真正制约下一阶段的是有些事实需要早于机型存在，有些要独立更新，有些在发布后必须永久固定其当时含义。

| 方案 | 先交资料 | 并发改两件事 | 复现过去的核准 | 查一份图被哪几版用过 | 取舍 |
| --- | --- | --- | --- | --- | --- |
| 5 表加配置和目录 | 需单独维护待归档目录及归属 | 整机冲突或写入覆盖 | 依赖另存文件并保持原子一致 | 遍历配置与历史文件 | 仅修现有风险。把索引与事务移到文件系统，成本仍在 |
| 5 表加少量整稿快照表 | 可先建收件记录 | 整稿比较和重试 | 能复现一版全文 | 缺少可反查的字段依据和依赖 | 适用于单人整稿审核。不能可靠复用本轮要求的逐项责任和局部核准 |
| **5 张保留，13 张扩展** | 原件按企业先入库 | 对象分别比较版本，整组原子提交 | 原件、值、证据、核准、发布都固定版本 | 按关联索引反查 | 本轮选择。单服务、单关系数据库和受控文件存储 |
| 每类业务独立拆表或每个值一行 | 能实现 | 可细分 | 能实现 | 可细分 | 对两人团队初期对象变化频繁的成本过高，不把 145 个属性变成 145 张表或一堆无类型键值 |

新增表按四种责任分组。入口 1 张，资料 3 张，私有知识与核准 5 张，发布与回执 4 张。**真正要守的是这些责任和事务，18 不是理论最少表数。** 例如取消持久化 AI 自动整理可以延后 T09，但无法宣称支持断点解析。合并 T15 与 T18 会让未获授权的试用稿和线上记录共用同一状态入口。删除 T16 则要在每次撤权时扫描所有历史版本。

### 关系总览

```mermaid
flowchart LR
  A["T07 原件版本"] --> B["T08 归属与许可"]
  B --> C["T09 分段结果"]
  C -->|人工采纳| D["T10 对象与当前草稿指针"]
  D --> E["T11 不可变修订"]
  E --> F["T12 版本之间的引用"]
  E --> G["T13 针对具体值的依据"]
  B --> G
  G --> H["T14 业务核准记录"]
  E --> I["T16 本次选用的各项版本"]
  H --> I
  I --> J["T15 冻结的候选快照"]
  J --> K["T17 检查与试用"]
  K --> L["T18 正式发布或暂停"]
  M["T06 永久入口"] --> N["T03 机型当前生效指针"]
  N --> L
  L -->|已授权且有效| O["买家视图与对应问答"]
```

图中箭头表示业务取用顺序。外键方向、跨企业限制和删除规则以下文为准。任何公开读取都从当前机型指针进入，不能从某个草稿对象反查“最新内容”直接对客。

## 2　共同约定

- M 表示 merchant_id，P 表示 product_id，指向既有 product_models.id。旧业务表中的 model_id 继续指 P。新增业务 ID 用服务端生成的稳定不透明标识，兼容现有 64 字符上限。短码、印字、SKU、图上序号和数组位置都不能替代 ID。
- 下文 U 表示唯一约束，I 表示主要查询索引，FK 表示外键。新增表默认有 M、created_at 和责任账号或系统来源。含请求键的表同时保留 request_digest，单行操作的键在相应资源内唯一。旧数据的新增去重键可为空。产品级表默认有非空 P。所有同企业外键包含 M，同产品外键同时包含 M、P。父表为子表真实引用列建立对应的联合唯一键。一个全局 ID 唯一也不能省去归属校验。
- PostgreSQL 采用有时区时间，SQLite 用规范化 UTC 存储。有效期一律左闭右开。序号和计数为整数，修订从 1 开始，0 表示尚未生成。编码用文本，量值用定点十进制或规范十进制文本并保留书面原值，金额未来用币种及最小货币单位。不得对现有浮点历史账静默重算。
- 核心身份、约束、归属、索引、版本、时效、权限和可反查的引用用列或关联行。JSON 仅承载经 schema_version 与对象种类共同约束的局部内容、有限的规则或只读输出。拒绝未知写入键、任意脚本、自由拼接的跳转地址和循环组合。SQLite 与 PostgreSQL 使用同一套验证器与测试向量。
- 下面的“不可变”指业务内容只追加。原件隔离标记、解析进度、指针和运行计数有独立的可变列。历史记录不能通过后台普通编辑接口改写。归档用新修订或停用，默认 RESTRICT 被引用对象的物理删除。删除企业和机型前阻止现有级联误删历史，单独处理已到期的隐私材料。工单与事件引用正式发布时用 (merchant_id,model_id,publication_id) 关联 T18，只接受发布事件，历史无依据的引用留空。
- 一次可重试写入记录请求键和规范化请求摘要。键作用域为 M、操作、对应资源。一样的键和输入返回原结果，输入不同拒绝。单条写入在本表建唯一键。多对象提交由按 item_id 排序的首条修订记唯一批次键，其余行记同一 change_id，重试按 change_id 取整组。对外接口只接收预期基线，不接受调用方指定企业、核准时间或发布结果。

## 3　现有五张表

| 编号与表 | 保留及拟调整列 | 约束与边界 |
| --- | --- | --- |
| T01 merchants | 保留企业、结算币种、内部配置和通知。增加 policy_epoch 整数 | 企业级发布限制变化时递增。企业默认策略只能收紧已发布范围。放宽需新授权。禁止覆盖产品的正式文案 |
| T02 merchant_users | 保留账号、角色、启停状态。U(M,id) | owner / cs 两种角色照旧。登录人、业务事实责任人、厂家授权人分别记录。停用账号不清历史 |
| T03 product_models | 保留 id、merchant_id。增加 draft_revision、state_event_id 可空、last_release_no、identity_key、read_mode、internal_terms、row_revision、create_key、request_digest。U(M,id)，U(M,create_key) | I(M,identity_key) 用于同企业相似机型提示。身份重复由负责人判断，不靠品牌文本自动合并。state_event_id 同机型 FK T18。draft_revision 在私有稿内容变更后递增，row_revision 用于条件更新。正式发布号独立 |
| T04 telemetry_events | 原四类事件保留。增加 publication_id、audience_key、task_ref、result_basis、client_event_id 可空 | I(M,model_id,publication_id,created_at)。对新增有事件键的记录按企业、产品、事件键防重。旧记录无依据标为未知，试用不入表 |
| T05 claim_tickets | 保留工单。拟加 publication_id、audience_key、part_ref、bundle_ref、policy_ref、handoff_summary、consent_at、financial_basis、outcome_at | I(M,model_id,verified_at,outcome)。业务引用解析到当时 T16 的具体成员，分开记录买家反馈和授权工单。financial_basis 只存受限经营依据和成本快照。历史不明保持空 |

**迁移期间的特殊列。** 目前 [product_models.code 全局唯一](../backend/app/models/db_models.py#L52)。旧 code 作为历史入口别名先注册 T06，旧 id 保持不变。迁移后 code 退为可空的已发布型号查询副本，撤销全局唯一与公开按型号兜底，I(M,code)。真实铭牌型号唯一写入点是 T11 身份修订。正式名称变化经发布才更新查询副本。未迁移机型仍使用旧约束，新商家同名创建仅在读路径切换及唯一约束调整完成后放行。config_json 先保留只读历史，迁移后仅可作为选定正式版的可再生兼容投影，不再收草稿、业务依据、成本或未获准信息。

### T06 product_entries · 印出来后不再改变归属

每个入口或历史别名单独一行。列有 entry_id、M、P、token_key、kind、channel_limit、legacy_batch_map、status、activated_at、retired_at。U(token_key)，I(M,P,status)。token_key 规范化大小写后全局唯一，统一预留短码、老 id 和历史按型号解析过的别名。主入口每产品至多一个，历史别名和独立渠道码可有多个。入口可提前保留，只有正式发布才激活，不回收给其他企业。

旧图册示例中同一短码存在[两个批次参数](../output/qr/ro600/manifest.json)。保留原字符串到稳定款式标识的映射，新增别名不能覆盖旧含义。旧批次提示仍须校验当前正式范围。失效、冲突、改名时给可识别的通用入口或人工，不静默改指新款。渠道由可信入口和企业配置确定，用户选择只能收窄。无法可靠区分渠道时只给相容的服务交集，严禁借客户端参数切入其他渠道待遇。

## 4　资料与 AI 整理

### T07 source_versions · 字节、来源与版本

- 一行对应一个不可变文件版本，粘贴文字、正式答复附件、脱敏衍生件、展示副本也按此保存。字段 source_id 为同一逻辑原件家族，version_no 为家族内递增版本。主键 (M,source_id,version_no)，可另用唯一 source_version_id 作传输句柄。可选 parent_source_id、parent_version_no 记录裁剪或脱敏来源。
- 其余列为 blob_ref、digest、bytes、mime、original_name、origin、uploaded_by、receipt_key、ingest_state、access_epoch、blocked_at、purge_after。U(M,receipt_key)，I(M,digest,bytes)，I(M,ingest_state,created_at)。新版本用 expected_source_version 比较，冲突不抢下一个版号。只分配版本不替换旧证据。
- 不要求 P，未归档文件可供企业本人继续处理。相同企业、摘要和大小只触发字节复用建议，不能继承用途或公开许可。即便物理复用，逻辑身份、权限和留存独立。展示副本使用和原件不同的受控对象地址。存储路径不能直接成为 H5 地址。
- 业务列不可改。ingest_state 区分暂存、就绪、隔离和已清除。撤权时禁止新读取并递增 access_epoch。清理前确认没有其他有效字节引用和必须保留的依据。确需清除敏感内容时保留必要的非敏感审计标记，依赖内容停用并重新取证。

### T08 source_bindings · 用在哪和允许做什么

- 主键 (M,binding_id,grant_rev)。FK T07 精确版本，P 可空。列包括 context_key、purpose_tags、redaction_state、ai_allowed、rights、allowed_channels、allowed_locales、valid_from、valid_until、grantor_account、decision、reason、request_key、permitted_ranges、allowed_run_id。建档 AI 只认本轮 run_id。首次启动时由服务端分配该值，明确同意后追加本轮许可。U(M,request_key)，创建绑定时即使由服务分配 binding_id 也能按键找回。I(M,source_id,version_no,P)，I(M,P,context_key,grant_rev)。
- 同一原件可有多条独立的产品绑定。一个绑定的企业、来源版本、归属产品和用途上下文固定，许可改变追加同绑定下一修订。每次使用取该上下文的最新有效决定并检查 T07 全局隔离。撤回、过期或未授权不能向前回找较宽许可。
- 未归档上下文只允许指定的私有整理。明确归属后新建有 P 的绑定，不把空 P 改成某产品。原整理候选允许同企业核对归属后采用，重新处理、对外展示、跨产品使用分别明确许可。T13 及 T11 媒体对象只能引用带相同 P 的绑定。为此加 U(M,P,binding_id,grant_rev)。
- redaction_state 为不涉及、已处理、待处理，审批不相互推导。允许建档 AI、允许提取片段、允许生成媒体副本、允许对外展示原料的特定衍生内容分开。对客 AI 指向核准指导另由 F128 限定。撤建档 AI 许可停止后续处理，不等于撤销一切独立合法取得的技术依据。

### T09 extraction_chunks · 一次整理的实际覆盖

> [AI 架构 0.5](product-ai-architecture-v05.md)第 6 节补充了 T08 的处理方与地域、T09 分阶段运行、来源索引、用量和重试审计。处于评审阶段，未改变本稿业务表总数。

- 每个输入版本的每个可重试区间一行，主键 (M,run_id,chunk_key)。列含 binding_id、grant_rev、origin_unit、planned_range、actual_ranges、source_extent、extractor_version、prompt_version、mode、base_heads、state、attempt、lease_until、error_code、result_ref、result_digest、created_by、expires_at、input_manifest、request_digest。后两项以首区间为准。FK 同企业 T08。I(M,state,lease_until)，I(M,binding_id,grant_rev,run_id)。
- 一次提交的 run_id 同时作为提交键，首个区间保存规范化输入清单和请求摘要。一次性建齐计划区间，未知总量先登记探测任务。按页、字符、图、行列或毫秒记录，半开区间单位不能相加。结果按覆盖并集计算，重复上下文不重复计数。未知总量不报 100%。
- 结果是有时限的私有候选，可存小型结构化片段或指向私有结果文件。已采用的出处和值分别进入 T13、T11，撤权或清理暂存结果不应让正式证据失踪。单次调用不跨越授权边界，失败只重做未成功部分，领取超时可重试，过时 attempt 不得回写。
- 首版可由当前请求分段推进及再次进入时恢复。没有后台执行保障时就显示「待继续」，不依赖新队列服务。禁止将全量原始客服对话、模型凭据或无限增长的响应放进机型记录。

## 5　私有草稿、证据、核准

### T10 profile_items · 业务对象与草稿头

一行代表一个能单独修改、复用或停用的对象。主键 (M,P,item_id)。列 item_kind、owner_item_id 可空、stable_key、head_rev、archived_at、created_by。U(M,P,item_kind,stable_key)，I(M,P,item_kind,archived_at)，I(M,P,owner_item_id)。owner_item_id 只表示稳定从属，例如步骤所属任务。跨任务复制新建步骤 ID。首个身份对象使用固定 stable_key，其他对象使用稳定的不透明键。名称、顺序和可改业务值不构成稳定键。

head_rev 指向本对象 T11 当前修订。新建在同一事务内先插入空指针对象、创建初版、再指向初版，未完成时整体回滚。归档保留历史，已发布内容不会因草稿归档被自动删掉。没有第二份可变 JSON 草稿。**一个机型的工作稿就是它所有有效对象的当前修订集合。**

### T11 item_revisions · 只能新增的内容

主键 (M,P,item_id,rev)。U(M,P,request_key) 只约束非空的批次首行。FK T10 与前一修订。列 prev_rev、schema_version、payload、field_state、changed_paths、source_locale、change_id、request_key、request_digest、edited_by、origin、reason、draft_revision、created_at。媒体对象另有 origin_binding、copy_binding 两组精确 T08 外键。I(M,P,draft_revision)，I(M,P,change_id)，I(M,P,origin_binding)，I(M,P,copy_binding)。保存动作只为变化的对象生成新修订，关联行和依据同时写入。

payload 由对象种类选择固定结构。下表为字段字典的存储分组，内部种类不改变现有对客场景枚举。没有通用的“任意字段名加字符串值”接口。field_state 只记缺失、明确未知、明确不适用以及来源类型，0、false 和空值不能互换。原文和译文分别管理，避免改一处德文使整机技术资料重审。

| 对象种类 | 一行代表什么 | 业务约束 |
| --- | --- | --- |
| identity | 当前机型的一版身份 | 仅一个根对象。品牌、铭牌型号、名称和模板只从这里修改 |
| variant、scope | 一种硬件差异、一组适用条件 | 款式与出厂批号多对多。包装、安装规格、渠道、语言各自限缩。组合条件同组全部成立、跨组任选一组，再减排除项。未核准的新款不自动适用 |
| part、pack_line | 一个实物、某范围下的一种出厂形态 | 同一有效范围、套餐、部件、形态、位置与单位形成一行。部分未知留待核实。同件预装和散装不能合计成一项。相交范围有矛盾阻止使用 |
| spare、claim_rule | 一种仓库发货包、一种缺失实物到发货包的政策映射 | SKU 在同商家、同仓库语义内不能指代不同包装。首期同产品内建立对象，跨产品不隐式合并。包内每项有实物、数量与单位，另查兼容、服务资格、时效与费用 |
| feature、spec | 可解释的功能、受条件约束的参数 | 机身印字与检索别名分开。数值、范围、单位和测试条件一起判定，单位转换不能丢原值 |
| task、step、block | 独立目标、单步、可复用图文块 | 保养属性置于对应 task。任务大纲是必经阶段，步骤顺序由 T12 中 task 到 step 的有序引用维护。每步只从属于一个任务。目录调序不改变操作次序 |
| fault、safety、service | 现象、限制、服务政策 | 故障码保留前导零、允许跨款重名。条件不得是可执行文本。现象最多一层追问，有未知与未恢复出口。有效政策按产品、范围、渠道和生效区间核对，模糊或冲突时禁止承诺 |
| manual、media | 章节目录、某一展示素材及其裁剪 | 原件和展示副本精确分开。每次换图或换片段新建修订，已失效坐标与核验必须重做 |
| presentation、translation | 特定范围的入口和许可、某一原文的目标语版本 | 入口关联真实可达任务。翻译记录源对象修订、字段和语种。首页排序、展示与检索授权独立，公开正文不自动赋予 AI 答复权 |

**包装和作用范围的物理约定。** 首版每套可独立选择的包装由一条专用 scope 对象承担身份，其 item_id 即 package_key。该对象保存厂家依据中的选项称呼、买家可见的包装特征及其可用阶段，作为 F047 的结构化细节。引用它的装箱行共享同一包装身份，包装对象本身不再引用自己。其余范围需要限制包装时用 T12 指向该对象。只知道有两种装箱单却没有可靠识别条件，不能给未知买家分配其中一套。批次号、包装、款式不能相互替代。

**最小引用规范。** 每个 step 由一个 task 拥有。task 需要一条指向风险结论的引用、一个范围和至少一个有位置的正文成员。pack_line 恰有一个实物和一套范围。技术参数必须能追到适用范围和对象。translation 强引用一个源修订、原字段与可选成员键，按源对象、字段、成员和语言校验唯一生效内容。presentation 的权限按目标和用途限定，不能由排序边反推授权。槽位声明来源种类、目标种类、最少与最多条数、是否排序、允许的附加属性与导航终止规则，统一供编辑验证和候选编译使用。

对这些业务条件的检验分两类。稳定键与同商家外键由数据库执行。多个对象间的范围交集、SKU 组成、目录循环等由服务在短事务内比较相关版本并校验，冲突可留私有稿，不能进入有矛盾的 T15 输出。高频唯一条件若后续提为系列独立业务，再评估拆表。

### T12 revision_refs · 哪一项依赖哪一版

主键 (M,P,from_id,from_rev,slot,edge_id)。列 target_id、target_rev、role、position、attrs、used_fields。来源 FK T11，目标身份 FK T10。强依赖再用目标复合 FK T11。I(M,P,target_id,target_rev,role) 用于反查，顺序槽位 U(M,P,from_id,from_rev,slot,position)。每个引用有不随排序改变的 edge_id，条件与数量等放在受限 attrs 中。不能在正文里放一串无法反查的对象 ID。

- **内容依赖**准确固定目标修订，例如任务步骤、实物、图、译文依据、警告、发货包组成。目标改变后先比较 used_fields 与决定过的适用范围，列出受影响对象。引用不会自行追随最新版本。工作稿要接受改动时，创建指向新目标的持有者修订。强依赖不能成环。
- **导航关系**允许只指稳定目标，例如故障去复位、失败后回到原问题。组装 T16 时必须在同一范围解析到唯一目标修订，并在冻结的路由内固定。只允许有结束条件的返回，不允许无需用户选择就循环跳转。更换去向后核准必须重新判断。
- 一个共享事实会被许多内容引用。正文使用稳定的占位引用，预览和发布时按候选解析。例如卡扣数量不能在清单、教程、问答手写三次。仅重排首页只产生 presentation 修订。F085 专指任务内步骤顺序。
- 业务对象之间的内容引用和导航只在这里写。证据、媒体许可和稳定从属关系另走专用外键。若为了阅读速度在快照内展开名称、图片或数量，它们是可重建结果，不能反向写回第二个来源。

### T13 evidence_links · 为什么相信这个值

主键 (M,P,evidence_id)。列 item_id、rev、field_code、member_key、binding_id、grant_rev、locator、excerpt、statement、source_role、originator、recorded_by、provided_at、run_id、chunk_key、stance、scope_note。FK 同产品 T11 和指定 T08，解析来源可选关联 T09。I(M,P,item_id,rev,field_code,member_key)，I(M,binding_id,grant_rev)，I(M,run_id,chunk_key)。

- 每行只支持或质疑一个具体字段或集合成员，成员使用稳定键，不能用数组下标。可以同时存在互相矛盾的依据。原文件场景必须带精确版本、授权上下文与原文位置。厂家书面回答可作新私有原件。没有文件的签认需存明确陈述、人员、职责、时间、适用范围和来源。
- 位置按类型校验。PDF 页码从 1 起，文字保留段落和范围，表格含表头及单元格，图片框使用原图相对坐标，视频用毫秒半开区间。无法读取不得捏造位置。客户原话只可支持表达和提问，不能证明产品事实。
- 用于签认的证据集固定。主动改换依据或增加实质反证，即使数值相同，亦生成新修订或追加争议决定，禁止悄悄修改旧证据。新上传的资料不会自动撤销厂家旧判断，危险或不再合法可用的内容须走立即暂停路径。

### T14 review_decisions · 谁做了哪项业务决定

主键 (M,P,decision_id)。列 item_id、rev、field_code、member_key、duty、round_no、action、basis_key、evidence_set、business_person、authority_ref、recorded_by、decision_at、recorded_at、reason、supersedes_id、request_key、group_id。U(M,P,item_id,rev,field_code,member_key,duty,round_no)。I(M,P,item_id,rev,field_code,member_key,duty,round_no)，I(M,P,supersedes_id)，I(M,P,group_id)。member_key 缺省用固定的根键。FK 目标修订、记录账号和被替代决定。复用另设 carried_from_id 指向被复用的原签认，I(M,P,carried_from_id)，不与同目标的 supersedes_id 混用。U(M,P,request_key) 仅限组首非空行。evidence_set 只含同一目标 T13 的精确 ID，由同事务校验，不能填文件路径。

单项确认可使用「待答复、核准、否决、冲突、撤回」等内部动作。每项按规定职责取最后一条有效决定，撤回不复活更早记录。F133 由要求、决定、版本、证据与依赖实时推导，不提供手改通过按钮。一个表单批量确认可以共享 group_id，但每个具体决定都要可追溯。

basis_key 表示规范化依据集合的确定性摘要，至少覆盖对象身份、字段及成员、规范值、单位、适用范围、被使用的依赖字段、材料版本和出处、判断规则版本。用于比较是否仍是同一判断，不替代人的签认。纯改字不涉及技术含义时允许为未变事实追加引用原签认的复用记录，保留原人原时间和此次系统复用时间。含义不能机械判等时重新核准。详见[核准与失效](product-lifecycle-v04.md)。

## 6　冻结候选与正式发布

**首版发布单元定为一款机型的一整份正式快照。** 负责人可以选择只更新某一款式的一项内容。服务器用上一个正式版本加本次明确变动，编成覆盖全部保留范围的一份新快照。每款机型只有一个生效指针。为减少两人团队的并发复杂度，同一机型的正式切换排队，其他机型互不影响。

### T15 release_snapshots · 冻结且尚不具备公开资格

主键 (M,P,snapshot_id)。列 base_event_id、base_release_id、built_at_revision、scope_plan、expected_heads、policy_epoch、rules_version、renderer_version、manifest_digest、public_bundle、routing_bundle、media_manifest、permit_manifest、created_by、created_at、expires_at、request_key。I(M,P,base_event_id,created_at)，U(M,P,request_key)。

- scope_plan 按各切片列新增、替换、保留、撤下和明确不公开项。expected_heads 只锁本次选择的新改动及必要依赖。保留项固定旧版本，不因另有私稿自动混入。旧版依赖与新选择冲突时拒绝构建。
- public_bundle 为已过滤的按片输出，routing_bundle 为服务端限定的已授权问法与目标，media_manifest 只列允许的展示副本。大件可存为不可变受控对象，表里保留受控位置与完整性摘要。另存 permit_manifest，列出所用许可版本、最早到期点及每个目标必需的权限。为核验撤权，读取时按清单批量检查，无需逐个加载原件。各项输出和 T16 成员、来源许可、核准凭据、规则版本一起冻结。候选本身不创建正式码，不含正式生效时间。
- 试用和正式分发共用同一份冻结结果，前者另有认证和无副作用约束。试用后不能重新从草稿生成正式数据。候选到期只影响尚未发布的试用与授权，已发布快照不能因试用过期消失。

### T16 release_members · 版本清单和影响反查

主键 (M,P,snapshot_id,audience_key,item_id)。列 rev、use_mask、origin、decision_ids、binding_refs、basis_digest、interaction_key。FK T15、T11。I(M,P,item_id,rev,snapshot_id)，I(M,P,snapshot_id,audience_key,interaction_key)。decision_ids 和 binding_refs 是冻结证据集合，写入时校验指向同产品记录。通过 T08 → T13 或 T11 媒体绑定 → T16 的索引反查当前和历史使用位置。核准撤回按 T14 目标修订及 carried_from_id 反查 T16，最后用 decision_ids 检验是否实际选用，不以搜索 JSON 代替。

audience_key 对应「入口渠道 + 语言 + 款式 + 包装 + 规格」规范化的已支持组合。仅枚举实际存在的有效组合和必要的未知分支，禁止盲做笛卡尔积。member 同切片每个对象只准一个版本。任务、步骤、承诺、图片、警告、检索词使用同一个切片。未知只可读明确核准的共同内容。内容多处展示时合并 use_mask，不重复创建事实。

### T17 release_checks · 自动检查与实际试用

主键 (M,P,check_id)。列 snapshot_id、manifest_digest、audience_key、case_key、executor_kind、actor_id、result、observed、checked_at、rules_version、request_key、reused_check_id 可空。沿用的检查须指向同产品原检查。样贴的入口、版面与位置记录在 observed。FK T15。I(M,P,snapshot_id,audience_key,case_key,checked_at)，U(M,P,snapshot_id,request_key)。自动规则、人工试走、正式样贴核对分别记录，不互相充数。试用记录只留最少结果，禁止写入买家工单和经营统计。追溯时用正式事件中冻结的检查 ID 集合。

### T18 publications · 授权、生效和暂停流水

主键 (M,P,event_id)。列 action、release_no、snapshot_id、previous_event_id、previous_release_id、operator_id、authorized_name、authorization_ref、statement_version、agreed、manifest_digest、check_ids、occurred_at、reason、request_key、request_digest。U(M,P,request_key)，U(M,P,release_no) 对非空号生效，I(M,P,snapshot_id)。FK T15、T02 和同产品的先前事件。T03.state_event_id 指向本表，初始为空。

- 正式发布事件要求 action 为发布、正整数 release_no、快照、明确授权人、本人或委托依据、声明版本、agreed 为真、检查集合与服务器时间。只有成功事务产生一次。F144 的正式版本 ID 采用发布事件 event_id，界面另显示 release_no。快照 ID、修订号和正式版本号禁止混用。
- 紧急暂停也是追加事件，包含操作原因、责任人和前一正式 ID，不分配新发布号，不伪造新的授权。T03 指向暂停事件时停止整款分发，只给预先核实的保守支持出口。无可信出口时不显示过期承诺。恢复需重新形成候选、试用与签认。
- 当前事件与最近一次已发布事件可不同。previous_event_id 维持完整流水，previous_release_id 只指上一条实际发布。失败请求不会产生假回执，超时按请求键查询。旧版本只读且不能借历史 ID 对外访问。

## 7　同一项事实如何贯穿各表

以下使用[装箱推演](product-lifecycle-v04.md)中的新增包装，假设后来厂家已核完其他必要事实。示例仅展开附件袋数量这条链，省略通用列与其他成员。M1 为企业，P9 为机型，K2 为包装范围的 item_id。@ 后面的数字表示对象修订。短横线和数字组成的 ID 均为便于阅读的代号。

| 时点 | 关联行示例 | 可核对的边界 |
| --- | --- | --- |
| 已收件 | T07 (M1,S,4) 就绪。T08 B0 第 1 次决定只允许私有保存，P 为空 | 此时无产品草稿，无对外用途 |
| 同意整理 | T08 B0 第 2 次决定仅允许本轮 R9。T09 R9 的第 2 页处理成功，定位表格第 3 行数量列 | 输出候选 3，未生成事实。页码与单元格在采用时保留 |
| 归入本机型 | T08 B9 第 1 次决定将 S 第 4 版与 P9 的装箱用途关联，限第 2 页，允许内部取证 | B9 不授予原图公开权。采用时核实 B0 与 B9 指同一来源版本和允许区间 |
| 保存草稿 | T10 L9 属 pack_line，指向修订 1。T11 L9@1 记 mode 为散装、quantity 为 3、unit 为个、where 为附件袋 | 预装件另行，未知值不补零。机型 draft_revision 加一次 |
| 固定引用 | T12 L9@1 的 scope 指 K2@1，part 指蓝色卡扣 PRT6@2。核对任务 Q2@3 的 body 引用 L9@1，明确使用 F048–F052 | 消费者文案读取同一个数值，F055 发货包组成没有被修改 |
| 固定证据 | T13 E9 的目标为 L9@1、F050、根成员，来源 B9 第 1 次决定，位置第 2 页表格第 3 行数量列，提取来自 R9 | 保留原文「3 个」，表头限定每台散装数量。不能据此确认预装量 |
| 仓储核准 | T14 W9 记录 L9@1 的 F050、仓储、第 1 轮、核准、E9、责任人、记录账号和两个时间 | 厂家确认只及这一事实。任务、费用和发布有各自责任 |
| 冻结并试用 | T15 C8 以发布事件 RLS7 为基线。T16 在直销、中文、V2、K2、已核规格的切片锁定 L9@1 与 W9，以及 Q2@3 等。T17 固定 C8 摘要和正常、未知两条试走结果 | 同一 C8 中 K1 仍指旧版装箱行。未认包装时不出现 K2 的数量 |
| 正式生效 | T18 RLS8 记 release_no 为 8、snapshot_id 为 C8、previous_release_id 为 RLS7 及本次授权记录。T03 P9 的 state_event_id 指 RLS8 | T06 老码仍解析到 P9。买家只读已过滤的「附件袋里有 3 个蓝色卡扣」和适用图示 |

**双向查询验收。** 从买家报告的 RLS8 和当次切片出发，经 T18、T16 找到 L9@1 与 W9，从 T14 的 E9 查到 T13、B9、S 第 4 版第 2 页。反向从 S 第 4 版查全部绑定与证据，沿 T11 媒体绑定、T13 事实和 T12 使用位置找 T16，最后与 T03 的当前发布事件相交。回答「现在谁在使用」时不把过期候选和已下线的第 7 版算进去。已提交工单仍按自身的 publication_id 查当时内容。

## 8　物理实现约束与成本

- **固定身份、追加历史、指针切换。** 同一版不会被后来的保存改变。T03 与 T18、T10 与 T11 的回指采用可空指针和同事务初始化。SQLite 建表阶段一次定义约束，PostgreSQL 可在新表创建后补回指外键。复合引用先定父表唯一键。禁止靠延时异步修复断链。
- **成本上界。** 一个老款改一句话仅追加相关对象修订、被改变的引用和判定。发布才生成完整可读快照。假设一个机型有 100 个可发布对象、4 个真实切片、12 次全量发布，每版至多 400 个成员，合计至多 4,800 个正式成员行，另计未发候选。文件字节不随成员复制。真实负载需另测。
- **清理。** 无正式引用的过期候选可先清临时输出。失败请求与暂存文件可按租户策略清理。保留期由业务与存储策略另定。公开许可撤销先拒绝取用，查清依赖后再清缓存与受控副本。历史核准记录和线上所需文件不能被定时临时清理任务误删。
- **拆分时机。** 如果跨产品发货包共享、同款多编辑分支、高频审批检索或大规模切片膨胀已实测成为瓶颈，再将对应对象拆为专表或将切片拆为独立版本。现在不建通用流程引擎、独立图数据库和额外的向量服务。
