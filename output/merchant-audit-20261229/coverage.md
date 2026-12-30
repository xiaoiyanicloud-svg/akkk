# 商家从零发布 · 119 条路由实测索引

基线为 22f7ee4。以 7 个业务路由模块实际注册的 HTTP 方法和路径模板为分母，含健康检查、短链、运营页面与脚本。不含 SQLAdmin 挂载、OpenAPI、静态挂载、代理规则和浏览器路由。测试名称中的历史表数表示当时的检查阶段。

完整套件触达 111 条，110 条得到过 2xx 或 3xx。合并补测后 119 条均有成功响应，其中 69 条有浏览器成功响应记录，55 条来自从零建店主线及其变体，88 条也出现过 4xx。状态码集合仅用于定位。HTTP 200 仍可能是拒答、空数据或错误业务结果。HTTP 4xx 既包括预期拦截，也包括商家遇到的阻碍。详见[功能矩阵](functional-matrix.md)。

「界面」为从空店起步的脚本名，「补充」为独立合成数据浏览器用例的脚本名，「核对」为单独测试。测试号对应末尾索引。界面、核对和测试号只列产生过成功响应的来源。每条只保留最多 3 个测试号和 4 个界面脚本名，全部状态及测试名可在 [TestClient 明细](test-routes.jsonl)、[浏览器明细](requests.jsonl)、[补充浏览器](supplement.jsonl)、[核对明细](probes.jsonl) 查阅。源码行号为整改前位置。

| 模块 | 路由 | 成功响应 | 浏览器 | 也见到 4xx |
|---|---:|---:|---:|---:|
| app/api/guide_routes.py | 5 | 5 | 5 | 5 |
| app/api/h5_routes.py | 15 | 15 | 11 | 9 |
| app/api/lookup_routes.py | 4 | 4 | 1 | 4 |
| app/api/merchant_routes.py | 12 | 12 | 8 | 10 |
| app/api/ops_routes.py | 9 | 9 | 7 | 7 |
| app/api/support_routes.py | 7 | 7 | 7 | 6 |
| app/api/v1/merchant_routes.py | 67 | 67 | 30 | 47 |

## app/api/guide_routes.py

| 方法和模板 | 已见状态 | 界面 | 补充 | 测试 | 核对 |
|---|---|---|---|---|---|
| [`POST /api/v1/merchant/guide-intake/inspect`](../../backend/app/api/guide_routes.py#L110) | 200/401/403/404/422 | amazon、bootstrap、draft、intake 等 | l4、merchant | T030、T034、T036 等 | — |
| [`POST /api/v1/merchant/guide-intake/adopt`](../../backend/app/api/guide_routes.py#L115) | 200/403/409/422 | amazon、draft、manual | l4、merchant | T030、T034、T036 等 | — |
| [`GET /api/v1/merchant/products/{product_id}/guide-draft`](../../backend/app/api/guide_routes.py#L120) | 200/403/404 | compare、draft、pause、publish 等 | business、coach、inspection、l4 等 | T034 | — |
| [`POST /api/v1/merchant/products/{product_id}/guide-edit`](../../backend/app/api/guide_routes.py#L125) | 200/409/422 | resume、revise | l4、merchant | T034、T036 | — |
| [`POST /api/v1/merchant/products/{product_id}/guide-review`](../../backend/app/api/guide_routes.py#L130) | 200/403/409 | amazon、draft、manual、publish 等 | merchant | T034、T039 | — |

## app/api/h5_routes.py

| 方法和模板 | 已见状态 | 界面 | 补充 | 测试 | 核对 |
|---|---|---|---|---|---|
| [`GET /healthz`](../../backend/app/api/h5_routes.py#L351) | 200 | — | — | T045 | — |
| [`GET /g/{model_id}`](../../backend/app/api/h5_routes.py#L371) | 302 | amazon、buyer、check、compare 等 | business、consumer、desk、edges 等 | T050、T068、T082 等 | — |
| [`GET /api/h5/models`](../../backend/app/api/h5_routes.py#L408) | 200 | — | — | T082、T084、T105 等 | — |
| [`GET /api/h5/models/{model_id}`](../../backend/app/api/h5_routes.py#L464) | 200/403/410/423 | amazon、buyer、check、compare 等 | business、commerce、consumer、desk 等 | T004、T008、T017 等 | — |
| [`GET /api/h5/models/{model_id}/published`](../../backend/app/api/h5_routes.py#L569) | 200/403/404/409/423 | amazon、buyer、check、compare 等 | business、consumer、desk、edges 等 | T013、T028、T034 等 | — |
| [`POST /api/h5/models/{model_id}/verify-action`](../../backend/app/api/h5_routes.py#L599) | 200/409/423 | buyer、check、stale | consumer、edges、l4、version | T073、T095 | — |
| [`GET /api/h5/models/{model_id}/media/{item_id}`](../../backend/app/api/h5_routes.py#L733) | 200/403 | buyer、check、compare、delivery 等 | business、consumer、desk、edges 等 | T042、T051、T074 等 | — |
| [`GET /api/h5/models/{model_id}/claim-eligibility`](../../backend/app/api/h5_routes.py#L768) | 200 | — | commerce、official | T019、T021、T084 | — |
| [`GET /api/h5/models/{model_id}/sticker.svg`](../../backend/app/api/h5_routes.py#L812) | 200 | — | — | — | 本款样贴 |
| [`POST /api/h5/events`](../../backend/app/api/h5_routes.py#L839) | 201/403/409/422/423 | amazon、buyer、check、compare 等 | business、commerce、consumer、desk 等 | T021、T078、T082 等 | — |
| [`POST /api/h5/upload`](../../backend/app/api/h5_routes.py#L976) | 200/400/413 | — | commerce、official | T019、T021、T022 等 | — |
| [`POST /api/h5/claims`](../../backend/app/api/h5_routes.py#L1033) | 201/400/409/422 | — | commerce、official | T019、T021、T106 等 | — |
| [`GET /api/h5/claims/{code}`](../../backend/app/api/h5_routes.py#L1184) | 200 | — | commerce、official | T022、T084、T106 等 | — |
| [`POST /api/h5/ai-assist`](../../backend/app/api/h5_routes.py#L1217) | 200/403/404/409/423 | amazon、buyer、compare、revise | consumer | T042、T083、T107 等 | — |
| [`POST /api/h5/step-inspect`](../../backend/app/api/h5_routes.py#L1357) | 200/400 | — | — | T124 | — |

## app/api/lookup_routes.py

| 方法和模板 | 已见状态 | 界面 | 补充 | 测试 | 核对 |
|---|---|---|---|---|---|
| [`GET /api/v1/merchant/products/{product_id}/lookups`](../../backend/app/api/lookup_routes.py#L52) | 200/403/404 | compare、draft、pause、publish 等 | business、coach、inspection、l4 等 | T054、T055、T057 | — |
| [`POST /api/v1/merchant/products/{product_id}/lookups`](../../backend/app/api/lookup_routes.py#L57) | 200/403/404/409/422 | — | — | T028、T042、T049 等 | — |
| [`POST /api/v1/merchant/products/{product_id}/lookups/{item_id}/review`](../../backend/app/api/lookup_routes.py#L62) | 200/409/422 | — | — | T028、T042、T049 等 | — |
| [`POST /api/v1/merchant/products/{product_id}/lookups/{item_id}/scope`](../../backend/app/api/lookup_routes.py#L67) | 200/409/422 | — | — | T057 | — |

## app/api/merchant_routes.py

| 方法和模板 | 已见状态 | 界面 | 补充 | 测试 | 核对 |
|---|---|---|---|---|---|
| [`POST /api/merchant/login`](../../backend/app/api/merchant_routes.py#L243) | 200/403 | amazon、bootstrap、intake、manual 等 | — | T004、T005、T006 等 | — |
| [`POST /api/merchant/me/password`](../../backend/app/api/merchant_routes.py#L284) | 200/400/401 | — | — | T126、T127 | — |
| [`GET /api/merchant/claims/models`](../../backend/app/api/merchant_routes.py#L308) | 200 | delivery | commerce、confirm | T099 | — |
| [`GET /api/merchant/claims`](../../backend/app/api/merchant_routes.py#L323) | 200/401 | — | commerce、confirm | T022、T099、T101 等 | — |
| [`GET /api/merchant/claims/summary`](../../backend/app/api/merchant_routes.py#L385) | 200/401 | — | — | T103、T122、T127 | — |
| [`GET /api/merchant/claims/lookup`](../../backend/app/api/merchant_routes.py#L426) | 200/404 | — | commerce、confirm | T020、T021、T099 等 | — |
| [`POST /api/merchant/claims/{code}/verify`](../../backend/app/api/merchant_routes.py#L458) | 200/404/409 | — | commerce、confirm | T099、T103、T108 等 | — |
| [`PATCH /api/merchant/claims/{code}/outcome`](../../backend/app/api/merchant_routes.py#L535) | 200/400/403/409/422 | — | commerce、confirm | T099、T100、T103 等 | — |
| [`PATCH /api/merchant/claims/{code}/remark`](../../backend/app/api/merchant_routes.py#L625) | 200 | — | — | T099、T108 | — |
| [`GET /api/merchant/dashboard`](../../backend/app/api/merchant_routes.py#L660) | 200/403 | delivery | commerce、confirm | T020、T101、T102 等 | — |
| [`PATCH /api/merchant/settings`](../../backend/app/api/merchant_routes.py#L859) | 200/403 | — | — | T108 | — |
| [`GET /api/merchant/claims/export`](../../backend/app/api/merchant_routes.py#L898) | 200/403 | delivery | — | T101、T102、T103 等 | — |

## app/api/ops_routes.py

| 方法和模板 | 已见状态 | 界面 | 补充 | 测试 | 核对 |
|---|---|---|---|---|---|
| [`GET /internal/`](../../backend/app/api/ops_routes.py#L32) | 200/404 | — | — | — | 运营静态页面或脚本 |
| [`GET /internal/assets/{asset}`](../../backend/app/api/ops_routes.py#L38) | 200 | — | — | — | 运营静态页面或脚本 |
| [`POST /internal/api/login`](../../backend/app/api/ops_routes.py#L101) | 200/403 | bootstrap | inspection、ops、quality、version | T063、T064、T065 等 | — |
| [`GET /internal/api/session`](../../backend/app/api/ops_routes.py#L124) | 200/401 | — | ops | T067 | — |
| [`POST /internal/api/logout`](../../backend/app/api/ops_routes.py#L129) | 200 | — | ops | T063、T067 | — |
| [`GET /internal/api/queue`](../../backend/app/api/ops_routes.py#L136) | 200/401 | bootstrap | inspection、ops、quality、version | T063、T064、T065 等 | — |
| [`GET /internal/api/{area}/{pid}`](../../backend/app/api/ops_routes.py#L141) | 200/401/409 | — | inspection、ops、quality、version | T065、T068 | — |
| [`POST /internal/api/{area}/{pid}`](../../backend/app/api/ops_routes.py#L154) | 200/403/409/422 | — | inspection、ops、quality | T065、T068 | — |
| [`POST /internal/api/onboarding`](../../backend/app/api/ops_routes.py#L154) | 200/403/409/422 | bootstrap | ops | T063、T066 | — |

## app/api/support_routes.py

| 方法和模板 | 已见状态 | 界面 | 补充 | 测试 | 核对 |
|---|---|---|---|---|---|
| [`GET /api/merchant/support/follow-ups`](../../backend/app/api/support_routes.py#L161) | 200/401 | staff | commerce、confirm、desk、follow | T028 | — |
| [`POST /api/merchant/support/follow-ups`](../../backend/app/api/support_routes.py#L167) | 200/404/409/422 | staff | follow | T028 | — |
| [`POST /api/merchant/support/follow-ups/{uid}/review`](../../backend/app/api/support_routes.py#L221) | 200/404/409 | staff | follow | T028 | — |
| [`POST /api/merchant/support/follow-ups/{uid}/close`](../../backend/app/api/support_routes.py#L227) | 200/404/409 | staff | follow | T028 | — |
| [`GET /api/merchant/support/products`](../../backend/app/api/support_routes.py#L240) | 200 | staff | commerce、confirm、desk、follow | — | 本店客服可选正式产品 |
| [`GET /api/merchant/support/products/{product_id}`](../../backend/app/api/support_routes.py#L250) | 200/404/409/423 | staff | desk、follow | T049、T050 | — |
| [`POST /api/merchant/support/products/{product_id}/assist`](../../backend/app/api/support_routes.py#L293) | 200/404/409/422/423 | staff | desk、follow | T042 | — |

## app/api/v1/merchant_routes.py

| 方法和模板 | 已见状态 | 界面 | 补充 | 测试 | 核对 |
|---|---|---|---|---|---|
| [`GET /api/v1/sticker/{short_code}.svg`](../../backend/app/api/v1/merchant_routes.py#L88) | 200 | delivery、stale | business、inspection | T095、T113、T127 | — |
| [`POST /api/v1/merchant/products/{product_id}/stickers/status`](../../backend/app/api/v1/merchant_routes.py#L177) | 200 | delivery、stale | business、inspection | T068、T095 | — |
| [`POST /api/v1/merchant/products/{product_id}/stickers/sample-check`](../../backend/app/api/v1/merchant_routes.py#L193) | 200/409 | delivery | business、inspection | T068、T095 | — |
| [`POST /api/v1/merchant/products/{product_id}/stickers/bulk`](../../backend/app/api/v1/merchant_routes.py#L229) | 200/409 | delivery | business、inspection | T068、T095 | — |
| [`POST /api/v1/merchant/login`](../../backend/app/api/v1/merchant_routes.py#L261) | 200 | — | — | T058、T059、T060 等 | — |
| [`GET /api/v1/merchant/products/{product_id}/guides/{guide_id}/preview`](../../backend/app/api/v1/merchant_routes.py#L269) | 200/401/403/404 | — | — | T113、T128 | — |
| [`GET /api/v1/merchant/workspace`](../../backend/app/api/v1/merchant_routes.py#L322) | 200/403 | amazon、bootstrap、compare、delivery 等 | business、coach、inspection、l4 等 | T082、T094、T110 等 | — |
| [`POST /api/v1/merchant/products`](../../backend/app/api/v1/merchant_routes.py#L331) | 200/403/409 | — | — | T004、T028、T042 等 | — |
| [`PATCH /api/v1/merchant/products/{product_id}/support-contact`](../../backend/app/api/v1/merchant_routes.py#L349) | 200/403/404/422 | revise | — | T046 | — |
| [`PUT /api/v1/merchant/products/{product_id}`](../../backend/app/api/v1/merchant_routes.py#L409) | 200 | — | — | T113、T117、T122 等 | — |
| [`DELETE /api/v1/merchant/products/{product_id}`](../../backend/app/api/v1/merchant_routes.py#L420) | 200/409 | — | — | T111 | — |
| [`POST /api/v1/merchant/guides`](../../backend/app/api/v1/merchant_routes.py#L430) | 200 | — | — | T111、T125、T128 | — |
| [`PUT /api/v1/merchant/guides/{guide_id}`](../../backend/app/api/v1/merchant_routes.py#L440) | 200 | — | — | T113、T127 | — |
| [`POST /api/v1/merchant/guides/{guide_id}/authorize`](../../backend/app/api/v1/merchant_routes.py#L451) | 200/409 | — | — | T004、T113、T117 等 | — |
| [`PATCH /api/v1/merchant/guides/{guide_id}/status`](../../backend/app/api/v1/merchant_routes.py#L466) | 200/400 | — | — | T125 | — |
| [`DELETE /api/v1/merchant/guides/{guide_id}`](../../backend/app/api/v1/merchant_routes.py#L477) | 200/400 | — | — | T111、T125 | — |
| [`PUT /api/v1/merchant/channels/{channel_id}`](../../backend/app/api/v1/merchant_routes.py#L487) | 200/400 | — | — | T113、T117 | — |
| [`GET /api/v1/merchant/products/{product_id}/guides/{guide_id}/materials`](../../backend/app/api/v1/merchant_routes.py#L525) | 200/404 | compare、draft、pause、publish 等 | business、coach、inspection、l4 等 | T110、T111 | — |
| [`POST /api/v1/merchant/products/{product_id}/guides/{guide_id}/materials/{category}`](../../backend/app/api/v1/merchant_routes.py#L530) | 200/400/403/404/413/422 | — | — | T094、T110、T111 | — |
| [`GET /api/v1/merchant/products/{product_id}/guides/{guide_id}/materials/{category}/{material_id}`](../../backend/app/api/v1/merchant_routes.py#L547) | 200/404 | — | — | T110 | — |
| [`POST /api/v1/merchant/products/{product_id}/guides/{guide_id}/materials/{category}/{material_id}/import`](../../backend/app/api/v1/merchant_routes.py#L562) | 200 | — | — | T094 | — |
| [`DELETE /api/v1/merchant/products/{product_id}/guides/{guide_id}/materials/{category}/{material_id}`](../../backend/app/api/v1/merchant_routes.py#L582) | 200/403 | — | — | T110 | — |
| [`POST /api/v1/merchant/sources`](../../backend/app/api/v1/merchant_routes.py#L618) | 200/400/409/413/415 | amazon、bootstrap、draft、intake 等 | l4、merchant | T005、T006、T008 等 | — |
| [`GET /api/v1/merchant/sources`](../../backend/app/api/v1/merchant_routes.py#L665) | 200/401/403 | amazon、bootstrap、compare、draft 等 | business、coach、inspection、l4 等 | T005、T094 | — |
| [`GET /api/v1/merchant/sources/receipts/{receipt_key}`](../../backend/app/api/v1/merchant_routes.py#L684) | 200/404 | — | — | T006 | — |
| [`POST /api/v1/merchant/sources/{source_id}/bindings`](../../backend/app/api/v1/merchant_routes.py#L694) | 200/404/409/422 | draft、intake | — | T006、T008、T012 等 | — |
| [`GET /api/v1/merchant/sources/{source_version_id}/download`](../../backend/app/api/v1/merchant_routes.py#L728) | 200/403/404/409 | compare、draft、intake、publish 等 | business、coach、inspection、l4 等 | T006、T042 | — |
| [`GET /api/v1/merchant/entries`](../../backend/app/api/v1/merchant_routes.py#L758) | 200/403 | amazon、compare、manual、publish 等 | — | T004、T097 | — |
| [`POST /api/v1/merchant/products/{product_id}/entries`](../../backend/app/api/v1/merchant_routes.py#L769) | 200/403 | — | — | T050、T063、T064 等 | — |
| [`GET /api/v1/merchant/products/{product_id}/work`](../../backend/app/api/v1/merchant_routes.py#L803) | 200/401/404 | pause | — | T009、T010、T017 等 | — |
| [`POST /api/v1/merchant/products/{product_id}/changes`](../../backend/app/api/v1/merchant_routes.py#L823) | 200/409/422 | — | — | T008、T009、T010 等 | — |
| [`GET /api/v1/merchant/products/{product_id}/impact`](../../backend/app/api/v1/merchant_routes.py#L842) | 200/404 | — | — | T009、T013 | — |
| [`POST /api/v1/merchant/products/{product_id}/decisions`](../../backend/app/api/v1/merchant_routes.py#L864) | 200/422 | — | — | T010、T012、T013 等 | — |
| [`GET /api/v1/merchant/products/{product_id}/tasks/{task_id}/preview`](../../backend/app/api/v1/merchant_routes.py#L882) | 200/401 | — | — | T008 | — |
| [`GET /api/v1/merchant/products/{product_id}/candidates`](../../backend/app/api/v1/merchant_routes.py#L959) | 200/403/404 | pause | — | — | 候选历史 |
| [`POST /api/v1/merchant/products/{product_id}/candidates`](../../backend/app/api/v1/merchant_routes.py#L970) | 200/422 | amazon、manual、publish、resume 等 | merchant | T013、T021、T026 等 | — |
| [`GET /api/v1/merchant/products/{product_id}/candidates/{snapshot_id}/preview`](../../backend/app/api/v1/merchant_routes.py#L992) | 200/401/403/404 | amazon、manual、publish、resume 等 | merchant | T013、T034、T039 | — |
| [`GET /api/v1/merchant/products/{product_id}/candidates/{snapshot_id}/media/{item_id}`](../../backend/app/api/v1/merchant_routes.py#L1007) | 200/403/404/409 | — | — | — | 当前候选整机图 |
| [`POST /api/v1/merchant/products/{product_id}/candidates/{snapshot_id}/trial-sessions`](../../backend/app/api/v1/merchant_routes.py#L1036) | 200 | amazon、manual、publish、resume 等 | merchant | T013、T021、T028 等 | — |
| [`POST /api/v1/merchant/products/{product_id}/candidates/{snapshot_id}/trial-sessions/{session_id}/events`](../../backend/app/api/v1/merchant_routes.py#L1058) | 200/403/404/409/422 | amazon、manual、publish、resume 等 | merchant | T013、T021、T028 等 | — |
| [`POST /api/v1/merchant/products/{product_id}/candidates/{snapshot_id}/checks`](../../backend/app/api/v1/merchant_routes.py#L1080) | 200/409/422 | amazon、manual、publish、resume 等 | merchant | T013、T021、T026 等 | — |
| [`GET /api/v1/merchant/products/{product_id}/publications`](../../backend/app/api/v1/merchant_routes.py#L1106) | 200 | amazon、manual、pause、publish 等 | merchant | T034、T090 | — |
| [`POST /api/v1/merchant/products/{product_id}/publications`](../../backend/app/api/v1/merchant_routes.py#L1116) | 200/403/409/422 | amazon、manual、publish、revise 等 | merchant | T013、T021、T028 等 | — |
| [`GET /api/v1/merchant/products/{product_id}/publications/receipts/{request_key}`](../../backend/app/api/v1/merchant_routes.py#L1140) | 200/403/404 | resume | — | — | 签发请求键找回原回执 |
| [`POST /api/v1/merchant/products/{product_id}/suspensions`](../../backend/app/api/v1/merchant_routes.py#L1153) | 200 | pause、stale | — | T013、T039、T042 等 | — |
| [`POST /api/v1/merchant/products/{product_id}/restorations`](../../backend/app/api/v1/merchant_routes.py#L1172) | 200 | pause | — | T013 | — |
| [`GET /api/v1/merchant/extractions`](../../backend/app/api/v1/merchant_routes.py#L1219) | 200 | — | coach | — | 提取轮次列表 |
| [`POST /api/v1/merchant/extractions`](../../backend/app/api/v1/merchant_routes.py#L1232) | 200/409/422/503 | — | coach | T015、T016、T017 等 | — |
| [`GET /api/v1/merchant/extractions/{run_id}`](../../backend/app/api/v1/merchant_routes.py#L1255) | 200/404 | — | — | T017、T094 | — |
| [`POST /api/v1/merchant/extractions/{run_id}/continue`](../../backend/app/api/v1/merchant_routes.py#L1269) | 200 | — | — | T017、T093 | — |
| [`POST /api/v1/merchant/extractions/{run_id}/answers`](../../backend/app/api/v1/merchant_routes.py#L1294) | 200 | — | — | T094 | — |
| [`POST /api/v1/merchant/extractions/{run_id}/adopt`](../../backend/app/api/v1/merchant_routes.py#L1306) | 200/409/422 | — | — | T017 | — |
| [`POST /api/v1/merchant/media/upload`](../../backend/app/api/v1/merchant_routes.py#L1327) | 200 | — | — | — | 合成图片上传 |
| [`POST /api/v1/merchant/media/video`](../../backend/app/api/v1/merchant_routes.py#L1337) | 200/400/403 | — | — | T125 | — |
| [`GET /api/v1/merchant/backup/status`](../../backend/app/api/v1/merchant_routes.py#L1353) | 200 | delivery | — | T113 | — |
| [`GET /api/v1/merchant/users`](../../backend/app/api/v1/merchant_routes.py#L1372) | 200/401/403 | staff | — | T026、T089、T126 | — |
| [`POST /api/v1/merchant/users`](../../backend/app/api/v1/merchant_routes.py#L1381) | 200/409/422 | staff | — | T005、T126、T127 | — |
| [`PATCH /api/v1/merchant/users/{user_id}`](../../backend/app/api/v1/merchant_routes.py#L1396) | 200/400 | — | — | T026、T089、T126 等 | — |
| [`POST /api/v1/merchant/report/push-weekly`](../../backend/app/api/v1/merchant_routes.py#L1414) | 200/403 | — | — | T126、T127 | — |
| [`GET /api/v1/merchant/backup/offline.zip`](../../backend/app/api/v1/merchant_routes.py#L1423) | 200 | delivery | — | T085、T113、T127 | — |
| [`PUT /api/v1/merchant/compliance`](../../backend/app/api/v1/merchant_routes.py#L1441) | 200 | — | — | T113 | — |
| [`PUT /api/v1/merchant/settings`](../../backend/app/api/v1/merchant_routes.py#L1451) | 200 | — | — | T113、T126 | — |
| [`POST /api/v1/merchant/ai/parse-manual`](../../backend/app/api/v1/merchant_routes.py#L1478) | 200/400/401/403 | — | — | T058、T062、T116 等 | — |
| [`POST /api/v1/merchant/ai/polish-content`](../../backend/app/api/v1/merchant_routes.py#L1503) | 200/401/403 | — | — | T059、T062 | — |
| [`POST /api/v1/merchant/ai/generate-fault`](../../backend/app/api/v1/merchant_routes.py#L1521) | 200/401/403 | — | — | T060、T062 | — |
| [`POST /api/v1/merchant/ai/recommend-parts`](../../backend/app/api/v1/merchant_routes.py#L1539) | 200/401/403 | — | — | T061、T062 | — |
| [`POST /api/v1/merchant/webhook/test`](../../backend/app/api/v1/merchant_routes.py#L1554) | 200 | — | — | T113 | — |

## 128 项测试定位

编号按 [原始收集顺序](collect.log) 固定。测试通过情况见 [suite.log](suite.log)，旁听轮见 [routes.log](routes.log)，同一测试不叠加计算。

- T001 · [`test_shared_limit_processes_and_failure`](../../backend/tests/test_commercial.py)
- T002 · [`test_private_restore_excludes_sessions_and_detects_loss`](../../backend/tests/test_commercial.py)
- T003 · [`test_e1_schema_has_exact_8_tables`](../../backend/tests/test_e1_source_inbox_and_entries.py)
- T004 · [`test_e1_t06_permanent_entries_lifecycle_and_retired_410`](../../backend/tests/test_e1_source_inbox_and_entries.py)
- T005 · [`test_e1_source_inbox_permissions_limits_receipts_and_cross_tenant_isolation`](../../backend/tests/test_e1_source_inbox_and_entries.py)
- T006 · [`test_e1_bindings_redaction_gate_revoke_and_auto_quarantine`](../../backend/tests/test_e1_source_inbox_and_entries.py)
- T007 · [`test_e2_schema_has_exact_13_tables`](../../backend/tests/test_e2_knowledge_studio.py)
- T008 · [`test_e2_manual_task_flow_isolation_and_permissions`](../../backend/tests/test_e2_knowledge_studio.py)
- T009 · [`test_e2_concurrency_noop_cycle_rejection_and_impact_analysis`](../../backend/tests/test_e2_knowledge_studio.py)
- T010 · [`test_e2_decisions_source_role_gate_withdraw_and_invalid_locator`](../../backend/tests/test_e2_knowledge_studio.py)
- T011 · [`test_e3_schema_has_exact_17_tables`](../../backend/tests/test_e3_release_and_publish.py)
- T012 · [`test_e3_blocks_conflicting_shared_revisions_in_same_slice`](../../backend/tests/test_e3_release_and_publish.py)
- T013 · [`test_e3_full_publish_concurrency_suspend_revoke_and_restore`](../../backend/tests/test_e3_release_and_publish.py)
- T014 · [`test_e5_schema_has_exact_18_tables`](../../backend/tests/test_e5_extraction_and_coach.py)
- T015 · [`test_e5_a11_20k_chunk_overlap_partial_retry_and_tail_exception`](../../backend/tests/test_e5_extraction_and_coach.py)
- T016 · [`test_e5_m03_m04_m07_m09_injection_and_cs_quote_rules`](../../backend/tests/test_e5_extraction_and_coach.py)
- T017 · [`test_e5_revoke_budget_late_attempt_live_llm_off_and_adopt`](../../backend/tests/test_e5_extraction_and_coach.py)
- T018 · [`test_e6_keeps_exact_18_business_tables`](../../backend/tests/test_e6_service_claims_and_accounting.py)
- T019 · [`test_e6_a08_duplicate_sku_and_a10_unknown_sku_and_multilang_amazon`](../../backend/tests/test_e6_service_claims_and_accounting.py)
- T020 · [`test_e6_a13_unified_accounting_cross_week_and_negative_net`](../../backend/tests/test_e6_service_claims_and_accounting.py)
- T021 · [`test_e6_a15_multi_duty_claim_rule_withdraw_and_event_dedup`](../../backend/tests/test_e6_service_claims_and_accounting.py)
- T022 · [`test_s04_consent_duplicate_and_during_review_revocation`](../../backend/tests/test_e6_service_claims_and_accounting.py)
- T023 · [`test_e7_postgres_ddl_exact_parity_with_sqlalchemy_models`](../../backend/tests/test_e7_acceptance_matrix.py)
- T024 · [`test_e7_legacy_5_table_sqlite_upgrade_idempotent_and_preserves_rows`](../../backend/tests/test_e7_acceptance_matrix.py)
- T025 · [`test_e7_cleanup_preserves_v1_revisions_and_snapshots_and_backup_excludes_private`](../../backend/tests/test_e7_acceptance_matrix.py)
- T026 · [`test_e7_sqlite_backup_restore_deactivated_user_401_and_soft_limiter`](../../backend/tests/test_e7_acceptance_matrix.py)
- T027 · [`test_v04_internal_inspection_only`](../../backend/tests/test_e7_acceptance_matrix.py)
- T028 · [`test_follow_work_recheck_tenant_and_two_cases`](../../backend/tests/test_follow_work.py)
- T029 · [`test_condition_rows_reject_incomplete_misplaced_or_unsafe_values`](../../backend/tests/test_guide_conditions.py)
- T030 · [`test_conditions_are_scoped_to_authorized_evidence`](../../backend/tests/test_guide_conditions.py)
- T031 · [`test_section_requires_explicit_title_after_page_change`](../../backend/tests/test_guide_workflow.py)
- T032 · [`test_heading_and_step_extraction`](../../backend/tests/test_guide_workflow.py)
- T033 · [`test_category_declarations_require_exact_authorized_scope`](../../backend/tests/test_guide_workflow.py)
- T034 · [`test_authorization_conflict_and_review`](../../backend/tests/test_guide_workflow.py)
- T035 · [`test_links_require_whole_product_and_forward_direction`](../../backend/tests/test_guide_workflow.py)
- T036 · [`test_linked_private_drafts_pin_the_reviewed_destination`](../../backend/tests/test_guide_workflow.py)
- T037 · [`test_release_mode_fails_closed`](../../backend/tests/test_guide_workflow.py)
- T038 · [`test_bare_headings_colon_headings_and_standalone_checklist`](../../backend/tests/test_guide_workflow.py)
- T039 · [`test_device_image_manual_tag_and_live_support_contact`](../../backend/tests/test_guide_workflow.py)
- T040 · [`test_full_title_question_order_and_negation`](../../backend/tests/test_ling_assist.py)
- T041 · [`test_local_assistance_scoped_target_context_and_faults`](../../backend/tests/test_ling_assist.py)
- T042 · [`test_assist_public_confirmation_isolation_and_copy_checks`](../../backend/tests/test_ling_assist.py)
- T043 · [`test_colloquial_local_recall_for_fault_and_guide_items`](../../backend/tests/test_ling_llm_architecture.py)
- T044 · [`test_ling_llm_pipeline_and_rm_guardrails`](../../backend/tests/test_ling_llm_architecture.py)
- T045 · [`test_healthz_exposes_sanitized_ai_runtime`](../../backend/tests/test_ling_llm_architecture.py)
- T046 · [`test_support_contact_patch_permissions_and_amazon_isolation`](../../backend/tests/test_ling_llm_architecture.py)
- T047 · [`test_stage2_multi_channel_router_and_content_search`](../../backend/tests/test_ling_llm_architecture.py)
- T048 · [`test_llm_recommended_actions_rm_and_history_sanitization`](../../backend/tests/test_ling_llm_architecture.py)
- T049 · [`test_lookup_catalog_trials_service_and_stale_copy`](../../backend/tests/test_lookup_release.py)
- T050 · [`test_lookup_permissions_and_two_stores`](../../backend/tests/test_lookup_release.py)
- T051 · [`test_lookup_revoke_during_trial_and_after_publication`](../../backend/tests/test_lookup_release.py)
- T052 · [`test_lookup_publish_requires_intact_checklist_and_session`](../../backend/tests/test_lookup_release.py)
- T053 · [`test_lookup_common_and_scoped_guidance_coexist`](../../backend/tests/test_lookup_release.py)
- T054 · [`test_lookup_row_selection_revision_and_tenant`](../../backend/tests/test_lookup_studio.py)
- T055 · [`test_lookup_receipts_are_pinned_to_variant_and_duty`](../../backend/tests/test_lookup_studio.py)
- T056 · [`test_lookup_wrong_image_rights_or_other_product_rejected`](../../backend/tests/test_lookup_studio.py)
- T057 · [`test_scope_keeps_registered_service_private_until_explicitly_selected`](../../backend/tests/test_lookup_studio.py)
- T058 · [`test_ai_studio_parse_manual_multimodal_and_full_config_alignment`](../../backend/tests/test_merchant_ai_studio.py)
- T059 · [`test_ai_studio_polish_content_simplify_and_translate_en`](../../backend/tests/test_merchant_ai_studio.py)
- T060 · [`test_ai_studio_generate_fault_grounding_and_zero_hallucination`](../../backend/tests/test_merchant_ai_studio.py)
- T061 · [`test_ai_studio_recommend_parts_dedup_and_free_claim_policy`](../../backend/tests/test_merchant_ai_studio.py)
- T062 · [`test_ai_studio_auth_and_tenant_isolation_across_all_4_endpoints`](../../backend/tests/test_merchant_ai_studio.py)
- T063 · [`test_ops_isolation_and_opening`](../../backend/tests/test_ops_delivery.py)
- T064 · [`test_queue_uses_published_entry_channel`](../../backend/tests/test_ops_delivery.py)
- T065 · [`test_ops_pilot_version_and_uncertainty`](../../backend/tests/test_ops_delivery.py)
- T066 · [`test_reserved_tenant_requires_separate_identity`](../../backend/tests/test_ops_delivery.py)
- T067 · [`test_ops_shared_login_logout_rotation_and_tls`](../../backend/tests/test_ops_delivery.py)
- T068 · [`test_ops_sticker_inspection`](../../backend/tests/test_ops_inspection.py)
- T069 · [`test_ops_inspection_empty_scope`](../../backend/tests/test_ops_inspection.py)
- T070 · [`test_ops_quality_scoped_cases_redaction_republication`](../../backend/tests/test_ops_quality.py)
- T071 · [`test_ops_quality_unexpected_decision_is_not_passed`](../../backend/tests/test_ops_quality.py)
- T072 · [`test_r2_keeps_exact_18_business_tables`](../../backend/tests/test_p0_r2_remediation.py)
- T073 · [`test_p0_r1_verify_action_blocks_paused_and_withdrawn_steps_and_version_change`](../../backend/tests/test_p0_r2_remediation.py)
- T074 · [`test_p0_r2_controlled_media_enforces_channel_and_variant_scope`](../../backend/tests/test_p0_r2_remediation.py)
- T075 · [`test_p0_r3_no_auto_resurrection_across_withdraw_revoke_narrow_expiry`](../../backend/tests/test_p0_r2_remediation.py)
- T076 · [`test_p0_r4_no_guessing_on_multi_pack_and_identical_pack_returns_direct`](../../backend/tests/test_p0_r2_remediation.py)
- T077 · [`test_p0_r5_synthetic_trial_rejected_and_cross_account_blocked`](../../backend/tests/test_p0_r2_remediation.py)
- T078 · [`test_p0_r6_amazon_entry_event_persisted_wrong_channel_rejected_and_deduped`](../../backend/tests/test_p0_r2_remediation.py)
- T079 · [`test_p0_r7_retained_task_with_newer_draft_does_not_block_independent_task_publish`](../../backend/tests/test_p0_r2_remediation.py)
- T080 · [`test_r3_same_object_two_revisions_remain_scoped_through_reads_and_events`](../../backend/tests/test_p0_r2_remediation.py)
- T081 · [`test_r3_permission_start_gap_and_trial_withdrawal_are_rechecked`](../../backend/tests/test_p0_r2_remediation.py)
- T082 · [`test_r01_new_v1_only_product_full_scan_and_event`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T083 · [`test_r02_legacy_model_continues_working`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T084 · [`test_r03_suspend_stops_all_entries_and_preserves_old_claims`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T085 · [`test_r04_channel_isolation_whitelist_and_backup_export`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T086 · [`test_r05_unknown_variant_and_unknown_channel`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T087 · [`test_r06_r07_trial_gating_and_zero_side_effects`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T088 · [`test_r08_key_drift_blocks_but_unrelated_draft_does_not`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T089 · [`test_r09_concurrent_publish_and_auth_guards`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T090 · [`test_r10_withdraw_immediate_isolation_and_carried_chain`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T091 · [`test_r11_source_media_expiry_and_ai_revoke_distinction`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T092 · [`test_r12_publish_withdraw_race_and_legacy_read_mode_migration`](../../backend/tests/test_p0_remediation_r01_r12.py)
- T093 · [`test_p1_live_provider_runs_for_text_pdf_and_image_with_honest_coverage`](../../backend/tests/test_p1_first_merchant.py)
- T094 · [`test_p1_legacy_migration_internal_and_model_choice_survives_reload`](../../backend/tests/test_p1_first_merchant.py)
- T095 · [`test_p1_fit_gate_and_batch_requires_current_matching_sample`](../../backend/tests/test_p1_first_merchant.py)
- T096 · [`test_p1_provider_failure_has_no_rule_fallback`](../../backend/tests/test_p1_first_merchant.py)
- T097 · [`test_p1_public_model_names_can_repeat_but_entries_stay_owned`](../../backend/tests/test_p1_first_merchant.py)
- T098 · [`test_extraction_unpriced_attempt_never_hidden`](../../backend/tests/test_p1_first_merchant.py)
- T099 · [`test_q02_cs_has_no_financial_access_or_reusable_device_id`](../../backend/tests/test_q_finance.py)
- T100 · [`test_q09_two_agents_verify_once_and_results_stay_separate`](../../backend/tests/test_q_finance.py)
- T101 · [`test_q02_legacy_unproven_outcomes_do_not_count_or_rewrite`](../../backend/tests/test_q_finance.py)
- T102 · [`test_q02_explicit_evidence_is_counted_once_without_clamping`](../../backend/tests/test_q_finance.py)
- T103 · [`test_s02_owner_evidence_stale_result_and_cross_period`](../../backend/tests/test_q_finance.py)
- T104 · [`test_strict_5_table_schema_and_sqladmin_mount`](../../backend/tests/test_v1_closed_loop.py)
- T105 · [`test_h5_models_cross_border_isolation_and_events`](../../backend/tests/test_v1_closed_loop.py)
- T106 · [`test_h5_upload_validation_and_claim_lifecycle`](../../backend/tests/test_v1_closed_loop.py)
- T107 · [`test_h5_ai_assist_rule_fallback_and_hazard_abort`](../../backend/tests/test_v1_closed_loop.py)
- T108 · [`test_merchant_tenant_isolation_verify_409_dashboard_settings_and_csv_bom`](../../backend/tests/test_v1_closed_loop.py)
- T109 · [`test_cli_scripts_seed_and_gen_qr`](../../backend/tests/test_v1_closed_loop.py)
- T110 · [`test_owner_guide_materials_are_private_per_batch_and_category`](../../backend/tests/test_v1_closed_loop.py)
- T111 · [`test_guide_material_limits_and_cleanup_on_batch_and_product_delete`](../../backend/tests/test_v1_closed_loop.py)
- T112 · [`test_ai_import_six_images_and_unbound_merchant_media_cleanup`](../../backend/tests/test_v1_closed_loop.py)
- T113 · [`test_restored_v1_authoring_compliance_sticker_webhook_and_backup`](../../backend/tests/test_v1_closed_loop.py)
- T114 · [`test_soft_limiter_ai_budget_lock_and_72h_photo_cleanup`](../../backend/tests/test_v1_closed_loop.py)
- T115 · [`test_build_boss_demo_cli_creates_authorized_model_and_kit`](../../backend/tests/test_v1_closed_loop.py)
- T116 · [`test_ai_engine_1_manual_parse_and_cli_integration`](../../backend/tests/test_v1_closed_loop.py)
- T117 · [`test_service_tab_full_closed_loop_persistence_and_h5_sync`](../../backend/tests/test_v1_closed_loop.py)
- T118 · [`test_ai_engine_2_colloquial_triage_cards_and_zero_hallucination`](../../backend/tests/test_v1_closed_loop.py)
- T119 · [`test_ai_engine_3_photo_preaudit_blocks_junk_and_saves_note`](../../backend/tests/test_v1_closed_loop.py)
- T120 · [`test_sticker_302_entry_domain_isolation_and_query_passthrough`](../../backend/tests/test_v1_closed_loop.py)
- T121 · [`test_idempotent_db_migration_preserves_existing_data`](../../backend/tests/test_v1_closed_loop.py)
- T122 · [`test_honest_ledger_multi_model_cost_deduction_and_7day_clawback`](../../backend/tests/test_v1_closed_loop.py)
- T123 · [`test_dup_claim_alert_search_pagination_uv_bot_filter_and_range`](../../backend/tests/test_v1_closed_loop.py)
- T124 · [`test_h5_step_inspect_quality_gate_vlm_guardrail_and_safe_fallback`](../../backend/tests/test_v1_closed_loop.py)
- T125 · [`test_merchant_video_upload_and_safe_delete_protection`](../../backend/tests/test_v1_closed_loop.py)
- T126 · [`test_team_management_password_and_weekly_report_idempotency`](../../backend/tests/test_v1_closed_loop.py)
- T127 · [`test_security_accounting_and_audit_regressions`](../../backend/tests/test_v1_closed_loop.py)
- T128 · [`test_e0_security_isolation_and_honesty_regressions`](../../backend/tests/test_v1_closed_loop.py)
