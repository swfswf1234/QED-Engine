# 设计类小修与 bug 修复台账（design-bugfix-log）

状态：Current（长期滚动台账）
最后更新：2026-11-27
关联任务：REQ-069（见 [todo.md](../trackers/todo.md)）

> **定位声明**：本文档是**长期滚动台账**，不是一次性计划——**不随任务完成归档**
> （plans/ 归档规则的例外，本声明即依据，豁免清单见
> `tests/contract/test_plan_governance.py::STANDING_DOCS`）。承载 `design/` 文档的小修改
> 与 bug（行为与设计不符、错漏修正）：登记 → 修复 → 同步设计文档 → 关闭（ADR 0012）。
> 大修改不走本表，按根 `AGENTS.md`「变更分级与边界」建 todo + plans/ 计划。

## 记录格式

每条记录一个条目（`### BUGFIX-NNN：<一句话标题>`），字段：

| 字段 | 说明 |
| --- | --- |
| 发现日期 | 首次发现的日期（相对日期一律转绝对日期） |
| 设计文档 | 受影响的 `design/`（或 architecture/）文档路径 |
| 问题与根因 | 现象、与设计/预期的偏差、根因定位（文件：行号） |
| 修复与验证 | 修复方式、门禁证据（测试数字/构建结果） |
| 状态 | 待修复 / 已修复（附完成日期） |

条目关闭时同步检查对应设计文档是否需要补充措辞；设计文档本体随后更新，不在本表复制
设计正文。

## 台账

### BUGFIX-001：课程侧边栏误用 note 字段展示课程描述

- **发现日期**：2026-09-09
- **设计文档**：`../design/downloads-flow.md`（课程侧边栏展示）
- **问题与根因**：文档下载管理右侧栏课程条目展示 `course.note`（课程简介），而设计预期
  展示 `course.description`（课程描述），`CourseRecord` 两字段并存导致误用
  （`web-ui/src/pages/Downloads.tsx`）。
- **修复与验证**：右侧栏改用 `course.description`（`Downloads.tsx:267`、`Downloads.tsx:1092`）；
  vitest + tsc + build 通过（2026-09-09 会话）。
- **状态**：已修复（2026-09-09）

### BUGFIX-002：control.py 本地模型端点注释块沿用 v1 双单元语义

- **发现日期**：2026-09-16
- **设计文档**：`../design/local-model-management.md`、`../design/llm-gateway.md`（/models 端点契约）
- **问题与根因**：`backend/qed_engine/api/control.py` 的「本地模型端点族」注释块（原 ~L148）
  沿用 v1 表述（旧名 qwen/mineru 模型名路由、前端轮询 `/monitor/qwen` 收敛），而
  PLAN-046 W1-W3 已将实现槽位化（/models/{slot} 路径、ensure_local_ready 单活仲裁、
  manifest.active 运行态、GET /models/{slot} 就绪收敛），注释与实现不符。
- **修复与验证**：W4 随端点槽位化改造同步重写注释块为 v2 描述（槽位名路径 + 旧名别名
  deprecated、api 模式 409 / 未知槽位 404、GET /models/{slot} 三卡数据源、select 写运行态、
  单活仲裁指引 model_manager.py）；`pytest tests -q` 464 passed + ruff clean（2026-09-16）。
- **状态**：已修复（2026-09-16）

### BUGFIX-003：registry.resolve 注入的 manifest_root 未贯穿 local 渠道解析

- **发现日期**：2026-09-16（W7 真实冒烟暴露）
- **设计文档**：`../design/llm-gateway.md`（注册表解析规则）、`../design/local-model-management.md`（运行态覆盖）
- **问题与根因**：`backend/qed_engine/services/llm/registry.py` 的 `_resolve_local` 调用
  `local_binding(settings, slot)` 时未传 `manifest_root`，后者内部按 `manifest.active`
  **重算**生效身份——回读真实仓库 `model/qwen/manifest.json`，覆盖外层已解析身份，
  测试注入的临时 manifest 根失效。潜伏缺陷：此前真实 manifest.active 恰为空，测试
  侥幸通过；W7 冒烟经 /models/text/select 写入 active=qwen3.8-27b 后，
  `test_resolve_local_text_env_identity_no_runtime_state` 即失败。
- **修复与验证**：`_resolve_local` 增加 `manifest_root` 参数并贯穿到 `local_binding`，
  `resolve()` 透传；新增回归测试 `test_resolve_local_manifest_root_threaded_through`
  （manifest.active 优先于 .env 身份 × 注入根生效）；`pytest tests -q` 470 passed +
  ruff clean（2026-09-16）。
- **状态**：已修复（2026-09-16）

### BUGFIX-004：模型相关测试未隔离运行态 manifest，依赖用户本机状态

- **发现日期**：2026-09-16（PLAN-046 v3 代码轮）
- **设计文档**：`../design/local-model-management.md`（运行态 manifest）、`../design/llm-gateway.md`（解析优先级）
- **问题与根因**：`ensure_local_ready` / `resolve` / `probe_slot` 经 `registry.MANIFEST_ROOT`
  回读真实仓库 `model/<槽位>/manifest.json`；测试未注入临时根，本机 manifest.active
  （如 `qwen3.5-9b`、`qwen-vl-plus`）覆盖解析结果，导致 8 个用例（test_llm_model_manager /
  test_llm_gateway / test_llm_endpoints）随用户运行态时红时绿。
- **修复与验证**：在相关测试模块加 autouse fixture，monkeypatch `registry.MANIFEST_ROOT`
  到 `tmp_path`；`pytest tests -q` 481 passed + ruff clean（2026-09-16）。
- **状态**：已修复（2026-09-16）

### BUGFIX-005：parsing-ui 设计契约 ParseJob 主键与 8902 v2 实况不符

- **发现日期**：2026-09-20（联调最小打通轮审核）
- **设计文档**：`../design/parsing-ui.md`（§5 数据契约）、`../architecture/api-contracts.md`（§④）
- **问题与根因**：parsing-ui.md §5 将 `ParseJob` 主键写为 `job_id`，而 8902 v2 实际 schema
  （Axiom-Flow `src/axiom_flow/schemas.py` ParseJob）主键为 `id`；同时 api-contracts.md §④
  仍按旧草案描述 `/review`、`strategy`、sync `relative_path`、`PageData.page_no` 等形状，
  与 8902 冻结实现（`/edit`+页级 `/edits`、`engine`、`file_path`、无 `page_no`）脱节。
- **修复与验证**：parsing-ui.md §5 主键改 `id` 并补 `/review` 门面过渡说明；api-contracts.md
  §④ 端点表按真实契约重写（sync BookSyncItem 形状、页数据 8900 补 `page_no` + image_url
  绝对地址重写、review→edit 门面、parse-jobs engine/`id`/progress 对象），规划契约表更新为
  「8902 已实现、8900 透传待实施」；8900 适配层与测试同步修改；
  `pytest tests -q` 487 passed + ruff clean + web-ui tsc/vitest 191 passed（2026-09-20）。
- **状态**：已修复（2026-09-20）

### BUGFIX-006：parsing-ui.md 正文落后于展示轮（ARCH-020-UI）已落地实况

- **发现日期**：2026-09-20（ARCH-020-C 收尾后两文档梳理轮）
- **设计文档**：`../design/parsing-ui.md`（§1/§2/§8/§10/§12）
- **问题与根因**：parsing-display-round（2026-09-20 用户四点裁决）W1~W5 已落地并经浏览器
  实测，但 parsing-ui.md 正文仍为其晋升时（2026-09-14）的形态：§2 写 `maxWidth 1600`、
  `Col lg=7/17`（实况 `Parsing.tsx:147/181/256` 为 2400、lg=5/19）；§8 态分流与 §10 降级矩阵
  写「未解析页显示解析入口」旧方向（实况已改为**原始文件优先**：`pageParsed` 才显示解析模块，
  未解析页隐藏解析模块、`ingest_status=ingested` 直构页图（`Parsing.tsx:293-298`）、未 ingest
  iframe 直显源 PDF（`Parsing.tsx:300-304`）、无 file_path 明确空态）；且全文无 A4 纸面
  （794×1123px @96dpi，`Parsing.tsx:13-14`）与横向滚动展示基准。
- **修复与验证**：裁决事实并入 parsing-ui.md——§1 演进补展示轮一行、§2 布局与 A4 展示基准
  更新、§8 态分流重写为「原始文件优先」三态、§10 矩阵两行修正、§12 差异表现状列刷新、
  实现状态 Not Started → In Progress（展示轮部分已落地，组件拆分/bbox/编辑闭环仍归
  ARCH-020-D）；`pytest tests/contract -q` 全绿。
- **状态**：已修复（2026-09-20）

### BUGFIX-007：parsing-ui.md 界面文案术语落后于 G 轮「全中文」裁决 + 刷新双按钮实现回归

- **发现日期**：2026-09-20（ARCH-020-G R4 用户复审）
- **设计文档**：`../design/parsing-ui.md`（§3 组件表、§5 openWorkbench、§8 态分流、§12 差异表、§13 验收项 7）
- **问题与根因**：①G 轮裁决「界面文案全中文」（「ingest」→「书页入库」）已并入 §7，但正文
  仍有 5 处以「ingest」指代**界面按钮/引导文案**（端点与 `ingest_status` 字段属契约命名，
  保留英文不算违规）；②复审同时发现**实现违反设计**：`Parsing.tsx` 顶部标题行并列
  「同步书目」+「刷新」两按钮，而设计 §1/§2/§5/§6/§13 五处均为「单一『刷新』（含同步书目）」
  ——R2 单屏重写时沿用旧双按钮形态，属实现缺口非设计缺漏。
- **修复与验证**：parsing-ui.md 5 处术语统一为「书页入库」；`Parsing.tsx` 删除「同步书目」
  按钮，仅留单一「刷新」（`fetchBooks(true)` 同步→重拉书目→`fetchTree()`，loading 合入
  `syncing`，tooltip 说明同步语义）；vitest 断言同步。tsc + vitest + build +
  `pytest tests/contract -q` 结果见当次门禁输出。
- **状态**：已修复（2026-09-20）

### BUGFIX-008：注册表 api 回退链丢弃 `.env` 已配置云模型（W7-4 冒烟发现）

- **发现日期**：2026-09-21（PLAN-046 W7/W10 冒烟轮）
- **设计文档**：`../design/llm-gateway.md`（身份目录表、解析规则第 2 条）
- **问题与根因**：本机 dashscope key 实际开通的云端文字模型为 `deepseek-v4-flash-0731`
  （`.env` `QED_MODEL` 已配置、`/config/models` default 一致），但注册表身份目录只收录
  `qwen-plus`；text 槽位运行态身份为本地身份（无 api 引用）时，api 回退链「身份 → 厂商默认
  qwen-plus」**跳过了 `.env` 配置**，导致 text=api 冒烟实际调用 qwen-plus 返回 HTTP 403
  （key 无该模型权限）。机制全部正常（解析/透传/落日志），缺的是身份条目与回退链一段。
- **修复与验证**：2026-09-21 用户裁决「就是要用 deepseek 模型」。TDD 先行（3 红→实现→绿）：
  `registry.py` 身份表补 `deepseek-v4-flash-0731`（api=qwen@dashscope）；`_resolve_api` 回退链
  改为「身份 api 引用 > `.env` 已注册 api 身份 > 厂商默认」；llm-gateway.md 同步两处。
  冒烟复测：text select api → notes「回退 .env 配置 deepseek-v4-flash-0731」→ `POST /llm/text`
  真实返回（call_id 43）；vision 保持 local 在跑（混合场景成立）。门禁 500 passed + 契约 63 + ruff。
- **状态**：已修复（2026-09-21）

### BUGFIX-009：解析管理左树/顶栏书目名不带卷标识，同名多卷无法区分

- **发现日期**：2026-09-21（实测准备窗口用户反馈）
- **设计文档**：`../design/parsing-ui.md`（§5 书节点展示名、§6 顶栏书名）
- **问题与根因**：`af_books.part` 有卷信息（Vol.1/2/3、上册/下册，b12-16 两组同名）且
  8900 `/parsing/tree` 原样透传（实测），但前端两处消费点（BookTree 节点名、ParseToolbar
  标题）都写 `display_title || title`，而 `display_title` 因上游 qt_books 无此列恒为空串
  → 恒落到裸 title，同名多卷不可区分；api/axiom.ts 注释声明「展示名 = title + part」从未落地。
- **修复与验证**：前端最小改（零后端/契约改动）：BookTree.tsx 新增 `parsingBookLabel`
  （display_title 非空直用，否则 title+part 空格连接，口径同 Downloads bookDisplayName），
  BookTree/ParseToolbar 两点接入；axiom.ts 类型补 `part?: string`；Parsing.test.tsx 新增多卷
  用例（微积分学教程 Vol.1/Vol.2 区分）。vitest 9 passed + tsc 干净 + 浏览器实测见当次记录。
- **状态**：已修复（2026-09-21）

### BUGFIX-010：模型启停同步阻塞击穿前端超时（启停/开书/书页入库三连超时同源根因）

- **发现日期**：2026-09-21（实测准备窗口用户反馈：图像模型启动超时、解析管理开书超时、书页入库「请求超时（8000ms）」但服务端最终成功）
- **设计文档**：`../design/local-model-management.md`（端点契约）、`../architecture/api-contracts.md`（/models/{name}/*、/books/{id}/ingest）、`../design/parsing-ui.md`（接口表）
- **问题与根因**：三处超时同一分层缺陷——① `POST /models/{slot}/start` 契约本意「派发即返回
  starting，收敛由前端轮询 ready 判定」（api-contracts.md 早已如此规定），但实现同步调
  `operate_model`，lmstudio 加载等待循环（`_run_lms` timeout=600 + 轮询 sleep）把 HTTP 请求
  挂起分钟级 → 前端 8s 请求超时 + 15s 收敛窗口双重击穿；② 前端 `POLL_TIMEOUT_MS=15s` 由
  /services 与模型槽位共用，模型加载天然远超；③ 书页入库 8903（默认 8s）＜ 8900→8902
  （httpx 30s）＜ 8902 实际渲染（分钟级）三层错配，前端先报超时、服务端后台其实成功。
  「打开书目超时」为启停阻塞占用后端线程窗口期的连带症状（空载实测 9–75ms，非独立缺陷）。
- **修复与验证**：2026-09-21 用户批准 F1–F4。TDD 先行（Task 5 六用例改异步语义 + 新增
  派发即返回/同槽位 409/后台异常清 in-flight 三用例，7 红 → 实现 → 绿）：control.py
  `_dispatch_model_op` 槽位校验与 in-flight 登记同步完成（未知 404 语义保持），操作本体进
  守护线程，异常仅记日志；同槽位进行中 → 409。前端 runtime.ts 新增 `MODEL_POLL_TIMEOUT_MS`
  =300s 仅用于 operateModel 收敛（/services 保持 15s）；ingest 超时分层 8903=300s
  （axiom.ts `INGEST_TIMEOUT_MS`）/ 8900→8902 单请求 300s（axiom_client，客户端默认 30s 不变）。
  实测（8900 经 /self-restart 加载新码）：`POST /models/text/start` 4ms 返回 starting、
  进行中再发 restart → 409「操作进行中」、~18s 收敛 ready、收敛后 stop 200（in-flight 释放）；
  控制台 UI 图像模型「启动」点击 → 轮询收敛「可用」，网络全 200 全走 8900。书页入库 300s
  窗口未做分钟级实跑（仅分层放宽，判据低风险）。
- **状态**：已修复（2026-09-21）

### BUGFIX-011：老代公式产物定界符击穿 KaTeX 渲染（前端防御剥离）

- **发现日期**：2026-09-22（用户浏览器审核 b05 解析效果时发现公式呈原始文本 `$$ d (p, p ^ {\prime}) \leqslant … $$`）
- **设计文档**：`../design/parsing-ui.md`（§8 BlockList 块级渲染契约）
- **问题与根因**：**解析产物侧的历史缺陷在渲染面的显形**，非渲染引擎问题——MinerU 3.4.4 的
  `equation` 条目 `latex` 自带 `$$…$$` 定界符，Axiom-Flow 归一层（ARCH-018 修复前）原样入库；
  前端把整串含定界符文本直交 KaTeX，`$` 为数学模式非法字符，`throwOnError:false` 下整块回退
  原文显示。数据面归属对方（其 `2e803bf` 已修新解析、b05 生效版 `185a37d55985` 中 09-21 老代
  基线 292 页仍带定界符、随 PLAN-007 W6 全本复测自然自愈）；渲染面根侧做防御剥离止血。
- **修复与验证**：`blocks.ts` 新增 `unwrapMathDelimiters`（剥成对 `$$…$$`/`\[…\]`/`$…$`；
  剥后内部仍含同种定界符保留原文不误剥），`BlockList` formula 分支渲染前剥离、降级回退也用剥离后
  正文。TDD：`blocks.test.ts` 7 用例 + Parsing.test.tsx 块 4（老代形态 fixture）断言
  `.katex` 在位且正文零 `$`（先红后绿）。门禁：tsc 零错 · vitest 200 passed · build exit=0；
  浏览器实测 b05 p50（经 8900 门面确认线上仍是老代带界形态）：71 处 KaTeX、裸 `$$` 零残留、
  目标块渲染为「n⩾N′有d(pₙ,p′)<ε…」，无新增控制台报错（viewport 隐藏未做截图级验证，以
  DOM 结构断言 + 文本抽取代替）。
- **状态**：已修复（2026-09-22；数据侧根治随 Axiom-Flow PLAN-007 全本复测收口）

### BUGFIX-012：downloads 两文档职责交叉且流程抽象块缺图（可读性与边界梳理）

- **发现日期**：2026-09-23（用户发起 design/ 文档重新梳理轮）
- **设计文档**：`../design/downloads-flow.md`（§5、§6、§1 链路总图）、`../design/downloads-ui.md`（全篇）
- **问题与根因**：①职责交叉——downloads-flow §5「异常与降级（前端表现）」描述的是用户
  可见行为，而 downloads-ui 作为 UI 展示层唯一事实源却没有对应章节，两文档定位声明与
  内容边界不一致；②可读性——downloads-flow 仅 3 幅 Mermaid，链路时序、五阶段业务流程两块
  抽象过程纯文字承载，downloads-ui 131 行纯表格无图，不适合人类快速阅读。
  （引用普查：活跃文档对 flow §4.2/§4.4、§2/§2.3 与 ui §2.1/§2.2/§2.3 的交叉引用冻结对应
  编号，可安全重排的仅 flow §5/§6 与 ui §4/§5。）
- **修复与验证**：①flow §5 表格整体移入 downloads-ui 新 §4「异常与降级表现」（后端降级
  规则仍留 flow §4.4，`explore_pending.kind` 值域作为写点契约留在 flow §4.4 后），flow 原
  §6→§5、ui 原 §4/§5→§5/§6，跨文档 §N 引用同步（ui 两处 §6→§5、两文档定位声明互指）；
  ②链路总图重构为前端/8900/数据三分组布局，领域/课程状态机加终态与失败态着色，新增
  探索会话时序图（§4 引入处，不占 4.x 编号）与五阶段业务流程图（§5 段首）——图源均为正文
  Mermaid（遵守 doc-governance「不提交派生 PNG/SVG」），`tmp/` 渲染 PNG 仅供预览不入库
  （2026-09-23 用户裁决）。门禁：`test_design_documents` + `test_markdown_links` +
  `test_document_structure` 10 passed；`tests/contract` 整体 59 passed / 4 failed，
  4 个失败均归因工作区并行任务的未提交改动（`supervisor.py`/`test_llm_supervisor.py`
  未入 code-map 与根测试清单、`2026-09-23-local-model-stability-round.md` 缺章节且与
  todo 标题不一致），零涉及本轮四个文档，见当次会话归因记录。
- **状态**：已修复（2026-09-23）

### BUGFIX-013：project-configuration 统一数据库小节存量库陈述过时且库名误记（ARCH-020-F 执行时同步）

- **发现日期**：2026-09-23（ARCH-020-F 最后验证轮执行时）
- **设计文档**：`../design/project-configuration.md`（统一数据库小节）
- **问题与根因**：条文「存量库（Axiom-Flow `xqfm11`）不迁移、不改名」①与实际环境不符——
  MySQL 实况库名为 `xqfm`（另有 `axiom`），从未存在 `xqfm11`（ADR 0003 原文即误记，历史 ADR
  不改）；②该前瞻陈述随 ARCH-020-F 于 2026-09-23 执行完毕而过时，design/ 应只写设计态。
- **修复与验证**：条文改写为设计态（`qed` 由各项目 Alembic 独立初始化；MySQL 现仅 `qed` 与
  `qed_test`，遗留库收敛清零、记录指针在 trackers）；`architecture/database-design.md` 存量遗留库
  条同步改执行态。验证：`SHOW DATABASES`＝qed/qed_test、8900 `/config/database` configured+reachable、
  根全量 499 passed（当时 5 条契约失败均归 ARCH-028 并行线在飞项）。
- **状态**：已修复（2026-09-23）

### BUGFIX-014：解析本页/全本不防重复点击，重开工作台还可对服务端在飞任务重复建任务

- **发现日期**：2026-09-23（用户人工解析验证期间指出：书页入库有防重，解析按钮没有）
- **设计文档**：`../design/parsing-ui.md`（§4 任务轮询、§6 端点表）、`../architecture/api-contracts.md`（④ 透传组）
- **问题与根因**：①`createParseJob` 无提交在途闸门——`activeJob` 要等 POST 返回才置位，
  连点窗口内每次都发 `POST /parse-jobs`（书页入库有 `ingestBusy` 同型防护，解析按钮漏了）；
  ②更深缺口：`openWorkbench` 无条件 `activeJob: null`（parsing.ts），重开/切书后再点即对
  服务端**已在飞**的任务重复建任务，8902 `create_parse_job` 侧同样无在飞守卫——两个任务并行
  压本地模型即显存爆表风险；且 8900 未代理 8902 的 `GET /parse-jobs` 列表端点，前端无从恢复。
- **修复与验证**：①store 加 `jobSubmitting` 闸门 + 非终态 `activeJob` 拒绝再提交，
  `ParseToolbar` 两按钮 `disabled` 并入该闸门（先红：连点复现双 POST）；②8900 新增
  `GET /parse-jobs` 列表透传（`api/axiom.py`，`status` 用 `Query` 声明重复参数——
  `list[str]` 裸注解会被 FastAPI 当 body 致过滤失效，先红后绿），web-ui `listParseJobs` +
  `client.ts` params 支持数组重复参数；③`openWorkbench` 查该书 queued/running 任务，
  `active` 优先回填 `activeJob` 并续轮询，端点不可用（旧码 404/离线）保守降级为不回填。
  附：并行会话提交 ab85227 遗留 `Dashboard.test.tsx` `NodeJS.Timeout` 类型错（tsc -b 阻塞），
  本会话做了唯一一处类型级单行修正（`ReturnType<typeof setInterval>`），特此归因披露。
  门禁：`tests/test_api.py` 98 passed（含新代理先红后绿）· vitest 211 passed（新增连点防重 +
  重开恢复两用例）· `tsc -b && vite build` exit=0（dist 已重建）。
- **状态**：已修复（2026-09-23；浏览器实测：新 bundle 下列表请求
  `GET /parse-jobs?book_id=…&status=queued&status=running` 在旧服务上按 405 静默降级（无错误横幅、
  按钮态正确）；8900 由用户重启后同请求实测 200，重开恢复全链路生效，正路径另由 vitest 覆盖）

### BUGFIX-015：解析页无显存/模型中断提醒，服务被打挂用户无感知（用户加需，非缺陷起因）

- **发现日期**：2026-09-23（b05 全本解析被显存挤压打断——250/317 后模型容器掉线，
  用户在解析页全程无提醒；同日用户加需弹窗告警）
- **设计文档**：`../design/parsing-ui.md`（§2 组件树、§4 端点表、§9 状态与降级矩阵）
- **问题与根因**：显存水位与模型槽健康仅在仪表盘被动可见；解析作业时用户停留在解析页，
  模型服务被打挂（health_state=down）与显存 ≥95% 均无任何提醒，任务失败后才从错误条得知。
- **修复与验证**：新增无界面组件 `web-ui/src/components/parsing/ResourceWatch.tsx`，挂载于
  Parsing 页面容器：10s 轮询 `/monitor/gpu` + `/models/vision`——显存 ≥95% 弹常驻警告
  （<90% 迟滞撤下复位）、`health_state=down` 按 `last_flip` 每事故弹一次错误弹窗，
  notification key 去重、轮询失败静默。TDD：`ResourceWatch.test.tsx` 5 用例先行（jsdom 不触发
  animationend，destroy 后弹窗永久停在 fade-leave DOM，可见性断言须排除 leave 态——判例记录）。
  门禁：vitest 216 passed · `tsc -b && vite build` exit=0（dist 已重建）· 根 contracts 全量
  见当次会话输出；浏览器实测：8900 重启（用户执行）后列表代理 200、ResourceWatch 10s 心跳
  在飞、模型 21:25 恢复 ready 后无误弹（负路径实盘验证；正路径单测覆盖）。
- **状态**：已修复（2026-09-23）

### BUGFIX-016：解析管理文档族残留过程性记录与过时陈述（确定性梳理轮，随 ARCH-020 节清理）

- **发现日期**：2026-09-23（用户在测试环境完成联调验证后下令完整收尾）
- **设计文档**：`../design/parsing-ui.md`、`../design/parsing-flow.md`、
  `../architecture/api-contracts.md` §④、`../architecture/database-design.md`、
  `../architecture/backend-architecture.md`、`../architecture/code-map.md`、
  `../design/cross-project-contracts.md`、`../design/dataset-conventions.md`、
  `../design/project-configuration.md`
- **问题与根因**：PLAN-047 去过程化裁决后，解析族文档仍残留轮次标签（ARCH-020-B/C/D/F、
  PLAN-044 晋升注记、工单号引用）、时间线叙述（迁移序号链、收口日期串）与过时陈述
  （backend-architecture「ARCH-020 规划」所列已实现项仍写「将扩展」、cross-project-contracts
  parsed 现状列仍写过渡形态、database-design af_* 列清单停在旧版两表 PK 口径）；parsing-ui
  模型离线降级行未区分提交期 503 不建任务与受理后 failed。
- **修复与验证**：全部改写为设计态正文，过程事实由 git log / completed.md / history/plans
  追溯；todo.md「第三轮主线·解析联调轮（ARCH-020）」整节移除（节内遗留观察项——根侧全本实测
  与老代 `$$$` 产物自愈核验——落户 ARCH-028 行），REQ-046/047 证据列去时间线；
  roadmap 第三轮行标已完成；project-status 过时「下一步」指针与收口态标签修正；
  parsing-ui 实现状态 Implemented（design/index 同步）。门禁：根 `pytest tests -q`
  527 passed · 6 failed 全部归因并行 ARCH-028 线在飞项（supervisor 注册/DesignRef/
  滚动壳节/mirror 标题/monitor trust_env），本层文档契约（test_design_documents、
  test_architecture_documents、链接门禁）全绿。
- **状态**：已完成（2026-09-23）

### BUGFIX-017：admin-console §3.3 资源监控「进程列表」表述与三片饼图实现双向漂移，且占用不标模型身份

- **发现日期**：2026-09-24（用户接任务①排查定案）
- **设计文档**：`../design/admin-console.md` §3.3
- **问题与根因**：§3.3 开头仍写「展示…进程列表」并保留逐进程/「其他任务」聚合描述
  （OTHER_AGG_THRESHOLD 语义），而 2026-09-06 REQ-038 重构后实现为三片聚合饼图
  （模型占用/其他/空闲）+ 颜色图例、进程清单不渲染（`GpuOverview.test.tsx` 专门断言
  「无模型进程清单」）；同时用户反馈「模型占用没写是哪个模型」——设计本身也未要求
  标注身份，属需求缺口而非纯实现偏差。
- **修复与验证**：设计正文（**已完成 2026-09-24**，随 REQ-033 收口）：§3.3 更正为三片饼图现状口径 + 新增「当前在跑」
  身份行规格（slots 派生，零新请求；全 api 显示 API 模式）与饼图 tooltip 带身份名；
  容器显存在 Windows PDH 口径不可见的措辞按驻留口径说明。实现与验收随 REQ-033
  承载壳（admin-display-optimization）W1/W4 完成，浏览器实测「当前在跑」行真机可见
  （本地槽未就绪+API 槽就绪 →「（API 模式）」），证据见
  [REQ-033 壳归档](../history/plans/2026-09/2026-09-24-req033-admin-display-optimization.md)。
- **状态**：已修复（2026-09-24 登记，随 REQ-033 收口关闭）

### BUGFIX-018：监督器恢复策略缺「期望状态」维度——人工停止的模型被退避重启复活，api 来源槽位冻结旧「就绪」

- **发现日期**：2026-09-24（用户实报「停止文字+图像模型后仪表盘仍显示就绪」与「控制台 api 切回本地后模型被自动启动」）
- **设计文档**：`../design/local-model-management.md` 健康监督与受控恢复节
- **问题与根因**：恢复决策只看观测态（down/degraded）与在飞门，不看「用户是否期望该槽位在跑」——人工
  stop 后观测一旦翻 down，监督器把用户明确停止的模型按故障退避重启（09-24 日志实录恢复尝试）；api 来源
  槽位「跳过不探测」实现为保留旧快照的冻结态，local→api 切换后仪表盘持续显示过期「就绪·显存·翻转时刻」，
  切回 local 时又凭残留状态参与恢复链路。前端侧缺口：状况卡对「server 存活但模型未加载」形态
  （health_state=ready 且 ready=false，T1 口径与 availability 口径分裂）无就绪性说明（用户裁决：只加说明
  文案，不标降级）。
- **修复与验证**：设计节补**期望状态（desired）**条款与 api 暂停清位语义（running/stopped/未声明；观测
  ready 采纳 running；start/restart 上报 running、stop 上报 stopped；自动恢复限 desired=running、人工停止
  每 Episode 仅告警一次），supervisor 与 model_manager 实现同步。TDD：test_llm_supervisor 新增 6 例（人工
  停止不复活、api 暂停清位、ready 采纳后真崩仍恢复等）＋ test_llm_model_manager 上报挂点 2 例＋
  LocalModelStatus vitest 2 例；定向 97 passed、契约线红三枚（supervisor 注册/DesignRef 遗留）同批修绿。
  登记于 ARCH-028 壳监督器设计 §8 与 W12 行。
- **状态**：已修复（2026-09-24；真机生效需 8900 重启）


### BUGFIX-019：仪表盘/控制台双口径状态契约未落设计文档，仪表盘卡角标未自解释防抖滞后（审核轮）

- **发现日期**：2026-09-24（用户要求审核「仪表盘状态为何与控制台不一致」）
- **设计文档**：`../design/local-model-management.md`（新增「仪表盘与控制台双口径契约」节）
- **问题与根因**：两界面同读 `GET /models/{slot}` 但消费两组不同语义字段（控制台＝实时单发探针
  `availability`，仪表盘＝监督器防抖定态 `health_state`，翻转滞后 3×30s），该契约只在 W1 实现时
  以代码注释说明，设计正文仅声明 health_state 供给状况卡；卡片角标「数据源监督器探针」未交代
  滞后，用户误以为未同源。偏差本身属设计口径（S1/S2），非实现 bug。
- **修复与验证**：设计文档落双口径契约节（字段分工/允许偏差/不混用守则/前端保鲜说明）；仪表盘
  卡角标改写为「监督器防抖定态（滞后 ≤2min）· 实时状态与控制台操作详见 控制台」（TDD：
  LocalModelStatus vitest 新增 1 例先行红后绿，该文件 12 例 + Dashboard 9 例全绿）。
- **状态**：已完成（2026-09-24）


### BUGFIX-020：仪表盘徽章「就绪」被误读为「模型可用」——未加载态二轮裁决改中性徽章「未加载（服务存活）」

- **发现日期**：2026-09-24（用户质疑「本地模型都未启动，文字模型为何显示就绪」）
- **设计文档**：`../design/local-model-management.md`（「仪表盘与控制台双口径契约」节补未加载态呈现守则）
- **问题与根因**：监督器 T1「服务存活」口径与用户直觉「模型可用」口径的语义落差现场演示——LM Studio
  server 常驻应答 5001（无模型加载，实况 netstat/tasklist 实锤），health_state=ready 判定正确，
  但绿色「就绪」徽章＋次要小字（BUGFIX-018 一裁形态）自解释力度不足仍被误读为误报。徽章措辞问题，
  非探针错误、非双口径契约缺口（契约本身已落）。
- **修复与验证**：用户二轮裁决——`health_state=ready` 且 `ready=false` 时徽章改中性色
  「未加载（服务存活）」，服务与模型双就绪才显绿色「就绪」，仍不标降级；后端与 health_state 语义
  零改动（纯前端显示派生）。TDD：LocalModelStatus vitest 2 例改先行红后绿（该文件 12 例 +
  Dashboard 9 例全绿、build 重建）；浏览器实测 reload 后文字卡真实渲染「未加载（服务存活）」、
  控制台无报错。
- **状态**：已完成（2026-09-24）


### BUGFIX-021：状况卡「当前在跑」筛选误含 server 常驻未加载槽位——三轮裁决改口径 ready∪degraded

- **发现日期**：2026-09-24（用户质疑「当前在跑：图像·mineru，为何状况卡还并列挂着未加载的文字卡」）
- **设计文档**：壳「界面设计」显隐规则表（状况卡呈现规则事实源；admin-dashboard.md 明示本档不复制组件内部结构）
- **问题与根因**：`pickOccupied` 用 `health_state∈{ready,degraded}`（T1 服务存活口径）筛在跑，
  而 LM Studio server 为进程常驻——即使模型未加载 health_state 恒 ready，被误判「在跑」与真在跑的
  图像槽位并列呈现；蓝图「单活互斥保证正常 ≤1 个在跑」的前提被 server 常驻形态证伪。同仪表盘/控制台
  侧「当前在跑」身份行（ready 口径，`deriveRunningModels`）口径也不一致。
- **修复与验证**：三轮裁决——在跑筛选口径改 `ready=true ∪ health_state=degraded`，都没在跑时回退
  「最近翻转 > 默认文字」不变。TDD：LocalModelStatus vitest 新增实况复现例（text health=ready 未加载
  + vision 真在跑 → 只呈现图像）先行红后绿，该文件 13 例、全量 236 例全绿、build 重建；浏览器实测
  reload 后状况卡仅「图像模型 · 就绪 · Docker · 翻转于 12:35:52」一行，文字卡不再误挂。
- **状态**：已完成（2026-09-24）


### BUGFIX-022：解析页资源告警重进页即「重播」旧模型中断事故——无任务无新事故也弹窗（方向 A 用户裁决）

- **发现日期**：2026-09-26（用户报「没有点击、不需要 mineru，却弹窗『mineru docker 容器未启动（发生 11:17:05）』」）
- **设计文档**：`../design/parsing-ui.md`（§12「模型服务中断」行与「资源告警」段、§4 组件表行）
- **问题与根因**：BUGFIX-015 的「每事故只弹一次」去重键为组件内 ref，解析页路由重进/刷新即重挂载
  重播旧事故；且发界不区分「新发中断」与「槽位常驻 down」——vision 槽常驻 local 而容器未起时
  `health_state` 恒 down，空闲打开解析页必弹一次，背离该告警「进行中的任务会逐页失败」的保护语义
  （8900 `/models/vision` 实况与 `monitor.py` 探针判定均正确，属前端发界缺陷）。
- **修复（方向 A 裁决：发界=新事故∨任务在飞，事故记忆升会话级）**：
  ① 去重记忆改模块级 + sessionStorage（键=`槽位+last_flip`，同标签页内跨挂载存活）；
  ② 发界：`last_flip` 不早于本次挂载时刻（新近事故）**或**有进行中解析任务
  （`activeJob ∈ queued/running`，含刷新恢复在飞）才弹；③ 两者皆否不弹且**不记为已弹**——用户
  发起任务时保留首发提醒；常驻 not-running 仅由仪表盘/控制台中性徽章表达（承 BUGFIX-020/021 口径）；
  ④ 显存路行为不变。
- **修复与验证**：TDD 红先例三用例（存量 down 无任务→不弹／同 last_flip remount→不重播／任务转
  在飞→首发）先行红后绿；`ResourceWatch.tsx` 落地发界 `新近事故（flip ≥ 挂载时刻）∨ activeJob ∈
  queued/running`，事故记忆 sessionStorage 键 `qed.parsing.model-down-notified`（`槽位+last_flip`，
  留最近 20 条）+ 组件内 poppedFlip 双保险（隐私模式退化），恢复撤下逻辑不变，文件头注释同步。
  门禁：vitest 全量 **327 passed**（本文件 8 例）+ `tsc -b` 零错 + build 重建；**浏览器实盘**：reload
  解析页驻留 ≥30s（vision 槽真实存量 down + 无任务）零弹窗、记忆键仍为 null（未误消耗首发权）、
  两路轮询均指 8900（gpu 200/vision 探针在途）、控制台零报错；正路径（新事故/任务在飞首发）由
  vitest 覆盖，实盘不复演（避免真实建失败任务）。
- **状态**：已修复（2026-09-26）


### BUGFIX-023：控制台「启动」确认框正文回落「重启」文案——三元链缺 `start` 分支

- **发现日期**：2026-09-29（用户报「启动 QED-Tracker / Axiom-Flow 时出现重启提示，但确认过服务并未
  启动」；先按端口探测取证排除「真有进程在跑」与探测误报两条假设后，定位到确认框正文文案分支）
- **设计文档**：`../design/admin-console.md`（§3.1 新增「破坏性操作确认框」段，把四支文案互不复用
  写成契约）
- **问题与根因**：`web-ui/src/pages/Console.tsx` 受控确认框正文三元链只对 `op === 'stop'` 与
  `name === 'config'` 特判，`op === 'start'` 落入末支兜底文案「重启会中断当前运行中的任务。」——
  标题「确认启动…？」（取 `OP_LABELS`）与正文语义自相矛盾，且向离线服务描述了一个不存在的中断
  风险，误导用户以为服务已在跑。请求本体仍正确发往 `POST /services/{name}/start`，属纯展示层缺陷。
- **修复与验证**：正文补 `start` 专属分支「启动该服务，将拉起对应端口进程，就绪后状态自动转为
  在线。」；回归用例两枚（启动分支必须给启动语义且不得出现重启文案 / 重启分支保持原案）先红后绿。
  门禁：vitest 全量 356 passed + `tsc -b` 零错 + build 重建；浏览器实测（8903 dist）以 mock
  `/services` 将 tracker 置离线后点「启动」，弹窗正文实读为启动语义文案、无「重启」措辞。
- **状态**：已修复（2026-09-29，随普通任务轮 ARCH-035 W1 收口）

### BUGFIX-024：领域表单默认值与字段消费口径失真——预填套话入库即被覆盖、「学科知识」全程无人消费

- **发现日期**：2026-09-30（用户报「添加领域的描述默认文案与学科知识默认值设计不合理」；只读排查四字段
  全链路消费点后确认缺陷面大于文案本身）
- **设计文档**：`../design/downloads-ui.md`（§3.1 新增「领域维护表单（字段口径与默认值）」段 + §2
  跨项目协作指针；消费现状以「未接通面」显式声明）
- **问题与根因**：① `web-ui/src/components/DownloadsTree.tsx:751` 预填「这是一个新的学科领域，等待探索完善。」
  入库后既作为领域卡正文展示（`DomainCard.tsx:171-175`），又被 8901 探索结果无条件覆盖
  （`QED-Tracker/src/qed_tracker/api/main.py:296`），且与 domain 提示词「不使用空泛套话」要求
  （`prompt_lab/templates.py:225`）直接对撞；② 五字段只有 `name` 进提示词（`api/main.py:277` 只传
  `domain.name`，`scope_hint` 取模板内置默认 `pipeline.py:150`），`scope` 全仓无任何提示词消费点、UI 也不
  展示，`stages` 恒被 `STAGES` 常量覆盖（`pipeline.py:181`）——表单「可选」给人的「填了会引导探索」
  预期不成立；③ `level` 在两个维护表单标「探索范围」（`DownloadsTree.tsx:763`）、`scope` 在确认弹窗
  也标「探索范围（scope）」（`DomainConfirmModal.tsx:258`），与 DDL 注释（level=探索范围/scope=学科知识）
  和提示词（level=默认学习层级）四套口径互斥；④ 描述必填口径分裂：添加表单标「可选」、确认弹窗
  `required`（`DomainConfirmModal.tsx:252`）；⑤ 存量缺陷：`explore_courses_only` 的
  `domain_info.get("level", _DEFAULT_SCOPE)` 键存在即不兜底，`level` 空串时把空范围提示送进课程梳理
  （`pipeline.py:212`）。
- **修复与验证**：根侧（2026-09-30「开始执行」后已实施）——措辞正本集中到
  `web-ui/src/components/domainFormDefaults.ts`（`DOMAIN_LABELS` 五标签 + 两条默认句 + `level`/`stages`
  默认值），三处表单按 `downloads-ui.md` §3.1 统一顺序（领域名→领域描述→学科知识→探索范围→学习阶段）
  与标签：`DownloadsTree.tsx`（添加领域 + 右键编辑领域知识）、`DomainConfirmModal.tsx`（领域信息确认，
  提交体补 `level`）；`description` 默认句随领域名插值且**用户手改后不再被覆盖**（`addDescTouchedRef`）、
  三处统一非必填，`DomainCard.tsx` 空描述显示「（暂无描述，可点『探索领域知识』生成）」；`scope` 默认句
  写明「中文表述 + 参照美国主流高校本科—硕士通行方案」的边界，`level` 默认 `本科-硕士`、`stages` 默认
  四档；2026-08-24「领域表单去阶段」裁决按本轮讨论**改判**（阶段字段保留、默认值即四档常量），回归用例
  `DownloadsTree.explore.test.tsx` 的旧标签断言随之改为本口径断言；新增用例
  `DownloadsTree.domainForm.test.tsx`（5）与 `DomainCard.test.tsx`（2）、`DomainConfirmModal.test.tsx`
  追加 3 条口径用例；帮助文案 `help/sections.ts` 领域探索节同步（含「当前仅领域名进探索」的如实说明）。
  验证：`npx vitest run` 全量 42 files / 417 passed、`tsc -b` 零错、`npm run build` 成功；8903 浏览器实测
  （添加领域弹窗五字段顺序与默认值逐项核对、领域名「复分析」插值成功、手改描述后改名不被覆盖、
  右键编辑领域知识弹窗回填与占位一致、请求全部指向 8900、重新加载后控制台仅剩 REQ-102 未实装端点
  `GET /papers/books` 的 404，归因对方在途 WIP）。对方侧未变——四字段真读取、
  「用户写过的 description 不被覆盖」与空串兜底三项登记为 QED-Tracker 滚动缺陷台账 BUG-004，代码归其会话。
- **状态**：根侧已修复（前端 + 设计正文 + 帮助文案）；跨项目侧待对方承接回执，接通前表单默认值只决定
  入库初值与展示，不影响探索输出（`downloads-ui.md` §3.1「消费现状（未接通面）」）

### BUGFIX-025：local-model-management.md 控制台需求节残留「三卡（含向量）」旧口径——ARCH-039 收口时漏随步

- **发现日期**：2026-10-03（ARCH-040 设计落笔时逐节核对 `admin-console.md` §3.3 与本文的槽位卡口径，
  发现两文档互斥）
- **设计文档**：`../design/local-model-management.md`（「控制台需求（UI 细节归 admin-console.md）」节）
- **问题与根因**：ARCH-039（2026-10-03 收口）裁定控制台资源监控区不再渲染向量槽位卡，随步只改了
  `admin-console.md` §3.3 槽位卡表与 §7 文件映射行、`help/sections.ts` 控制台节，漏改本文的
  「三卡（文字/图像/向量）五字段」与「向量卡无本地候选（来源固定 api，仅验证）」两行，
  按本文读会以为控制台仍有三卡。
- **修复与验证**：两处按 ARCH-039 口径改写（渲染文字/图像两卡；向量卡不出版面、验证入口留 store 动作层），
  并在同节补 ARCH-040 受限启动口径与「单活仲裁」节的指针；纯文档修正，无代码与测试改动。
- **状态**：已修复（2026-10-03，随普通任务轮 ARCH-040 设计落档）

### BUGFIX-026：学习书架把书目（8902 透传）与课程／星图同批取数——解析侧离线时整面报「书架数据不可达」

- **发现日期**：2026-10-09（ARCH-027-M1 学习面真机走查时 8902 尚未起，书架零卡片）
- **设计文档**：`../architecture/frontend-architecture.md`（学习中心书架面）、
  `../design/parsing-flow.md`（8900 透传 8902 的书目面）；根纲「独立性铁律」
- **问题与根因**：`LearnShelf.tsx` 的 `reload()` 把 `listLearnCourses()` / `getStarMap()` /
  `listBooks()` 放进同一个 `Promise.all` 并在同一 `catch` 里 `setError`。书目是 8900→8902
  的透传面，8902 离线时 8900 返 503，于是**只该影响「选素材」下拉**的失败被升级成整面错误、
  课程卡一张不出，违根纲「Axiom-Flow 未启动时前端展示必须正常」。
- **修复与验证**：书目改独立 `try/catch`（新增 `bookError` 态）——课程与星图照常列出，
  注册弹窗素材下拉降级为「书目服务不可达（解析侧离线），暂不能选素材」；回归用例
  `web-ui/src/pages/LearnShelf.test.tsx`（该档 8 passed）断言 8902 返 503 时课程卡与
  进度徽章仍渲染且无整面错误；8903 真机复验（8902 启动窗口期整面报错→新包两门课正常列出）。
- **状态**：已修复（2026-10-09，随 ARCH-027-M1 学习面交付轮）


### BUGFIX-027：论文链路缺「采纳不自动取书、`verified` 属人工验收档」口径——设计只写「复用书本五层态链」

- **发现日期**：2026-10-09（REQ-102 W5 真机端到端取证：显式 `books fetch` 后自动链只到 `downloaded`，
  `verified` 由 8903 书目详情「验证通过」按钮置位）
- **设计文档**：`../design/downloads-flow.md` §7.1（论文链路分段与责任分界）
- **问题与根因**：§7.1「书本化」行只写「下载/验收复用 §6 书本五层态链」，两件事未写入口径＝
  ① adopt 之后**不自动取书**（2026-09-30 用户裁决 #5 只落在对方壳与 UI 侧）；
  ② 五层态里 `verified` 属**人工验收档**、自动化只到 `downloaded`。后果＝论文展示行的「已验收」档
  在设计上无归属来源，端到端联调时容易被读成「链路没跑完」，也会诱导实现侧自作聪明地补自动验收。
- **修复与验证**：§7.1 补一条 bullet（显式 `POST /books/{book_id}/fetch`；自动链止于 `downloaded`＝行内
  「待验证」；`verified`＝「已验收」只由人工验收置位，展示行/透传面/弹窗均不代做验收）。验证＝真机
  `mathadvanced-b19` 由「待验证」经书目详情按钮转 `verified`、行徽同步为「已完成」；根侧全量 pytest
  735 passed、文档契约守护无新增红。
- **状态**：已修复（2026-10-09，随 REQ-102 收口）

### BUGFIX-028：归档壳元数据里的反引号内联相对路径不随 mv 改深度，链接门禁查不到（全仓存量）

- **发现日期**：2026-10-15（REQ-104／110／113／114 收口批复audit：四壳 mv 进 `docs/history/plans/2026-10/`
  后自写审计脚本全仓扫反引号内联路径，命中 51 处不可解析；修完本轮链上 1 处后为 50 处，同日并行窗口
  迁 `docs/design/frontend/` 又新增同类，复跑为 64 处）
- **设计文档**：涉及 `docs/history/plans/2026-08/`（4 件）、`docs/history/plans/2026-09/`（7 件）、
  `docs/history/plans/2026-10/`（多件）各壳元数据行「关联 ADR／关联设计／关联架构」，以及已确认标准
  `docs/standards/code-document-traceability.md`:9（仍指 `docs/plans/2026-08-30-traceability-refactor.md`，
  实际该壳已在 `docs/history/plans/2026-08/`）
- **问题与根因**：历次壳归档 mv 只重写 **Markdown 链接**（`]` 加括号形式），未重写**反引号内联代码路径**
  （以 `../` 开头指向 docs/ 上层的那两层相对写法），文件下沉两级后这些路径整体少两级；守护
  `tests/contract/test_markdown_links.py` 只解析链接语法，对内联路径是盲区，故门禁全绿也带着死指针。
  根因是「归档即重写引用」的动作定义只覆盖了一半，不是某次手误。
- **修复与验证**：本轮只修知识点探索链上 1 处（`docs/history/plans/2026-10/2026-10-14-learn-ui-course-star-graph.md`:8
  的设计稿 A 指针改同目录直引），验证＝审计脚本该文件命中 0、契约 82 passed。余量批量修法（待另立轮次）＝
  遍历 `docs/**/*.md`，取反引号包裹且以 `../` 开头的 md 路径，逐条按 `os.path.normpath` 断言存在，
  不存在则按该文件当前所在目录重算深度后原地替换；复跑审计至 0 后，再评估把该断言并入
  `test_markdown_links.py`（属守护变更，按 AGENTS「standards/ 实质规则变更先立 ADR」路径评估）。
- **状态**：待修复（本轮链上 1 处已修，其余存量待批量轮）

### BUGFIX-029：手册改四页册后两处设计正文成死口径——「五阶段说明入手册」与「知识点探索节为第二节」

- **发现日期**：2026-10-15（REQ-031 改判裁决轮：用户裁决手册只写学习中心四页，后台六节与「常见问题」删除）
- **设计文档**：`docs/design/frontend/downloads-ui.md` §7 末条、`docs/design/frontend/knowledge-point-exploration-ui.md` 页头表「页头右」行与「图例与读图口径归使用手册」条
- **问题与根因**：两处正文都写死了旧手册形态——downloads-ui.md 要求「使用手册需包含课程收集五阶段说明」，exploration-ui.md 声明「手册弹窗（知识点探索节为第二节）」并按旧节文本罗列读图口径（含大知识点／小知识点字样）。手册形态在 `web-ui/src/help/sections.ts` 单点变更，两份 `design/` 文档无联动守护，实现一改文档即成死指针。
- **修复与验证**：downloads-ui.md 该条改「后台管理面不出使用手册（裁决），五阶段业务流程事实源仍在 downloads-flow.md §6」；exploration-ui.md 页头右行改「四页册，本页直落知识点探索册」、读图口径条改章节／知识点术语并注明裁决来源。验证＝web-ui vitest 63 files / 762 passed（串行）+ `tsc -b` 零错 + `npm run build` 成功 + 契约与全量 pytest 见本轮收口输出；8903 真机四页与工作台各直落本面册、控制台零报错、请求全指 8900。
- **守护补位（2026-10-16 二批改判轮）**：根因「手册形态单点变更、文档无联动守护」已补——节名收归 `web-ui/src/help/sections.ts` 的 `HELP_BLOCK_TITLES` 常量（弹层不再自带措辞），`web-ui/src/help/helpPages.test.ts` 断言四册节序恒为 功能概览／使用说明／状态与限制、usage 节只出步骤、正文禁现服务与运维词；形态再变更时实现与文档口径不同批即红。
- **状态**：已修复（2026-10-16，守护同批落地）


### BUGFIX-030：REQ-105 收口后总设计 §5 课程学习指针指向已归档壳，且「按已编排链路推进」措辞与 R7 冲突

- **发现日期**：2026-10-16（REQ-105 收口批：用户 2026-10-15 裁决 v1 设计本体留改不晋升，壳随收口 Retain 归档）
- **设计文档**：`docs/design/frontend/frontend-overview.md` §5 模块一览「课程学习」行（详设指针列＋边界列）
- **问题与根因**：指针列写死 `plans/2026-10-11-learn-ui-course-study.md`，该壳收口后移入 `history/plans/2026-10/`，
  指针成死链；同格边界列写「按已编排链路推进章节单元；**与课后练习联动**」，与 REQ-105 R7「链路退为后台准备、
  界面不出现『链路』字样」和 REQ-106 已落地裁决「面间零跳转、入口唯一＝首页卡」相互冲突（属口径冲突，非措辞笔误）。
- **修复与验证**：本条只改**指针**（壳移出 `plans/` 后全部入站链接随动改道，共四处）——总设计 §5 课程学习详设指针改指
  [REQ-117 重设计轮壳](../history/plans/2026-10/2026-10-15-learn-course-study-redesign.md) 并加 v1 归档落点；[frontend-architecture.md](../architecture/frontend-architecture.md) 信息架构行、[learning-practice-ui.md](../design/frontend/learning-practice-ui.md) 归属表行、REQ-117 壳「关联设计」行的指向由 `plans/2026-10-11-*` 改指 `history/plans/2026-10/2026-10-11-*`；`test_markdown_links` 死链扫描通过。
  **边界列措辞冲突不改**：改他轮设计正文属范围改判，已由用户 2026-10-15 裁决归 REQ-117 W2「三方边界对表与逐条裁决」
  承接（REQ-104 稿／REQ-106 稿／REQ-116 稿／总设计 §5 四组冲突一次对表）。
- **另发现（不改，移交 REQ-117 W7 ④）**：`frontend-architecture.md` 的 `#/learn/c/:courseId` 行仍描述「阅读／链路双模式（Segmented 受控切换）」与 `POST …/compile/propose`＋`compile/start` 链路通路，与工作树实态（单屏、自动目录 `PUT …/outline`＋`PATCH …/units/{id}`）不符；属架构文档描述陈旧，回写时机归 REQ-117 W6 晋升批。
- **状态**：已修复（四处指针全部改道，门禁绿；边界措辞与架构行描述陈旧分别待 REQ-117 W2、W7 ④）

### BUGFIX-031：跨项目契约「三个项目 → MySQL」现状列仍写「均用 `qed` 库」——本机三服务实已同钉 `qed_test`

- **发现日期**：2026-10-17（并库与 `qed` 库 ALTER 窗口收尾时核文档）
- **设计文档**：`docs/design/cross-project-contracts.md` §3 表「三个项目 → MySQL」行现状列
- **问题与根因**：现状列写「QED-Tracker 与 Axiom-Flow 均用 `qed` 库」，自 2026-09-11 双 `.env`
  分库起即失真（8900 一直连 `qed_test`），2026-10-17 并库后三服务统一钉 `qed_test`
  （根 `.env:30`、`QED-Tracker/.env:19`、`Axiom-Flow/.env:12`）。该失真会把「写入落 `qed`」
  的预期传给并行会话，而两库分裂正是本轮 8903 两页空数据的根因面。
- **修复与验证**：只改现状列为同库事实并指回承载壳证据；`冻结` 列（统一 MySQL 8 `qed` 库、
  `QED_DB_*` 唯一事实源、测试库隔离真实数据）不动——契约未变，变的是本机联调落点。
  `tests/contract/test_markdown_links.py` + `test_plan_governance.py` 8 passed。
  **2026-10-17 收尾随步扩两处同因失真**：[project-configuration.md](../design/project-configuration.md) 变量表现状段补「本机联调落点」一条（三库同钉 `qed_test` + 托管不注入 `QED_DB_*` 的缺口指向 DEFECT-015）；[database-design.md](../architecture/database-design.md) 共享表行与「REQ-118 定档结论」两处的「库内落地待放行／生产 `qed` 随发布批次」改为两库已落地零差。
- **状态**：已修复（2026-10-17）

### BUGFIX-032：parsing-flow §9「8902 离线 → 数据域端点返回 503」对 `GET /parsing/tree` 不成立，且掩盖两种同形空态

- **发现日期**：2026-10-17（并库取证：排查 8903 文档解析管理页空数据时逐行核降级口径）
- **设计文档**：`docs/design/parsing-flow.md` §9 状态与降级矩阵
- **问题与根因**：矩阵只写「8902 离线 → 8900 数据域端点返回 503，前端降级显示」一行，但
  `GET /parsing/tree` 捕获上游错误后把书目置空、领域→课程照常聚合并返 **200**；另一侧共享表为空即返
  `[]`，与「共享表为空 ∧ 8902 离线」同形。该行因此掩盖两点：树端点的响应不能证明 8902 在位，前端也
  无法区分「数据未登记」与「服务离线」。本轮空数据归因正是先被该行带偏，最后靠读码 + 真机读数才定位到
  库名分叉（证据见 `docs/plans/2026-10-15-shared-tables-field-freeze.md` 过程与证据 2026-10-17 段）。
- **修复与验证**：只改文档——§9 该行补「唯一例外」子句，并新增「`GET /parsing/tree` 空态」一行，
  同形空态的可区分性改进指向台账 DEFECT-015 S3；`tests/contract/test_markdown_links.py` 与
  `test_plan_governance.py` 定向绿（全量门禁输出见本轮收尾汇报）。
- **状态**：已修复（2026-10-17 文档面；同轮 DEFECT-015 S3 已把可区分性落到响应与界面——`GET /parsing/tree` 改信封 `{nodes, sources}`，8903 左树按 `sources` 分话术，本条掩盖的同形空态自此消解）

### BUGFIX-033：project-configuration.md「Axiom-Flow `AXIOM_MYSQL_*` 存量别名」在活源码零命中

- **发现日期**：2026-10-17（DEFECT-015 S1 取证：判定「注入 `QED_DB_*` 能否钉住子服务库名」需实读对方解析链）
- **设计文档**：`docs/design/project-configuration.md` §四 元数据库配置 的「映射」条
- **问题与根因**：该条写「映射：Axiom-Flow `AXIOM_MYSQL_*`（存量别名，默认库名随之改为 `qed`，改造后别名退役）」，
  实读 `Axiom-Flow/src/axiom_flow/config.py:128-132,167-169,202` 与 `Axiom-Flow/.env.example`，`AXIOM_MYSQL`
  在其**活源码与模板零命中**，只余 `Axiom-Flow/docs/history/v1-20260814/**` 冻结叙述与一枚过期 `.pyc`；
  QED-Tracker 同样直读 `QED_DB_*`（`src/qed_tracker/config.py:85-89,117-140`）。该失真把子服务配置链写成
  「经别名映射」，会让人误判注入 `QED_DB_*` 未必生效（正是 S1 的判据前提）。
- **修复与验证**：映射条改为「子项目直接读取本组 `QED_DB_*`，无 `AXIOM_MYSQL_*` 别名」并注明实核范围；
  与同文件「环境变量优先级」强制规则一致。验证＝`tests/test_api.py::test_start_via_script_injects_root_db_env[tracker|axiom]`
  （注入即钉库名的行为守护）+ `tests/contract/test_markdown_links.py`。
- **状态**：已修复（2026-10-17）

### BUGFIX-034：admin-console.md §3 三区结构行仍写「文字/图像/向量三槽位卡」，与同文 §3.3「向量不出卡」自相矛盾

- **发现日期**：2026-10-17（普通任务轮 ARCH-035 清理第③组：核 ARCH-039 S4「§3.3 槽位卡表随步」达成情况时实读全文）
- **设计文档**：`docs/design/frontend/admin-console.md` §3 三区结构 首行
- **问题与根因**：ARCH-039 落地时 §3.3 已写明「向量槽位（`embedding`）不出卡：界面只渲染文字/图像两卡」，
  但 §3 的三区顺序行仍保留迁移前叙述「资源监控（GPU 状态 + 文字/图像/向量三槽位卡）」，同一文档两处对
  控制台版面给出相反结论；按[文档治理规范](../standards/doc-governance.md)事实源唯一铁律，第二处正文即漂移。
  根因＝该轮改动只覆盖了槽位卡表，未同清扫 §3 概览行（判据锚点单一节名的后果）。
- **修复与验证**：§3 顺序行改为「资源监控（GPU 状态 + 文字/图像两槽位卡；向量槽位不出卡，口径见 §3.3）」，
  与 §3.3 单一口径一致；版面事实由 `web-ui/src/pages/Console.test.tsx`「向量卡不出」用例守护，
  链接与结构由 `tests/contract/test_markdown_links.py` 守护。
- **状态**：已修复（2026-10-17）
### BUGFIX-035：tech-stack.md 选型记录仍写「原生前端无构建／框架化评估延后」，与同文总览行「React 19 + Vite 已用」自相矛盾

- **发现日期**：2026-10-18（REQ-070-LEARN 收口批「遗留①」点名该两行；本轮按用户令把确定性内容写进稳定文档时实读全文复核）
- **设计文档**：`docs/design/tech-stack.md` 选型记录「原生前端无构建」条（与「技术栈总览」表前端行相对）
- **问题与根因**：总览行已写「React 19 + AntD 5 + zustand + Vite｜`web-ui/` 学习中心 + 管理后台（8903），构建产物 dist/ 由 serve_web.py 托管｜已用」，
  选型记录条却仍写「静态 SPA 零构建零依赖……框架化（Vue/React）评估延后到学习中心正式建设时」，同一文档对前端形态给出相反结论；实态由
  `web-ui/package.json`、`scripts/qed_web_service.py` 托管 `web-ui/dist/` 与 ADR 0008 坐实。根因＝该轮只改总览行未清选型记录，与 BUGFIX-034 同形
  （改动覆盖面止于一节，违反[文档治理规范](../standards/doc-governance.md)事实源唯一铁律）。
- **修复与验证**：选型记录条改写为设计态正文（React 19 + AntD 5 + zustand + Vite 构建、`web-ui/dist/` 由 `serve_web.py` 静态托管、页面只连 8900），
  并显式声明早期「零构建／评估延后」结论作废，指针指向 [前端总设计](../design/frontend/frontend-overview.md)；元数据「最后更新」随步。
  验证＝`tests/contract/test_design_documents.py`（design 元数据与清单）＋ `tests/contract/test_markdown_links.py`（新增指针可解析）。
- **状态**：已修复（2026-10-18）

### BUGFIX-036：前端总则缺载跨面页头动作组与 flex 左缘对齐规范，四面共同口径只写在单面详设

- **发现日期**：2026-10-18（REQ-117／DEFECT-016 收口后按用户令把裁决出的规范沉淀进稳定文档）
- **设计文档**：`docs/design/frontend/frontend-overview.md` §2 视觉总则
- **问题与根因**：① 页头三枚（使用手册／刷新／返回，返回末位）经用户 C22→C29 两轮改判后已是四面共同口径，但只落在
  [learning-course-ui.md](../design/frontend/learning-course-ui.md) 的页头表与 [frontend-architecture.md](../architecture/frontend-architecture.md)
  的 `#/learn` 行，跨面规则无正本，其余三面靠抄该表维持一致；② DEFECT-016 的通用根因（antd v5 `Button` 内容容器
  `display:inline-flex; justify-content:center` ⇒ 单写 `textAlign:'left'` 对 flex 主轴无效、左缘随文本长度漂移）与「左缘由常量函数单源给出」
  的防复发判据只写在单面详设 §V2.4，其它面的列表行同样会踩而无条文可依。
- **修复与验证**：§2 增两条总则＝跨面页头动作组（四面同位同顺序、返回末位、刷新不触发生产；面内出口留详设以免双写）与
  对齐实现规范（形态常量化 ＋ 对齐断言落 `justify-content` ＋ 版式类改动按 `qed-frontend-check` 三档 `innerWidth` 实测记左缘读数）。
  守护不动代码：`web-ui/src/pages/LearnWorkbench.test.tsx`（`justify-content: flex-start` 与同档左缘相等）、
  `web-ui/src/pages/learnPlaneCopy.test.tsx`（目录处理进度话术禁现）、`tests/test_web.py`（设计档互指）。
- **状态**：已修复（2026-10-18）

### BUGFIX-037：跨项目契约 §4 在途请求登记仍把 `af_*` 面四枚请求与 REQ-128 各自记为在册，与 2026-10-21 合并／取消裁决不符

- **发现日期**：2026-10-21（REQ-136 合并落地轮的文档面清扫中实读 §4 发现）
- **设计文档**：`docs/design/cross-project-contracts.md` §4 在途跨项目请求登记
- **问题与根因**：§4 仍逐条在册 `REQ-123`／`REQ-129`／`REQ-133`／`REQ-135` 四枚出站请求（其中 `REQ-133` 标「待用户评审放行移交」、
  `REQ-135` 标「待用户放行代登」）与 `REQ-128`（作业表保留期出站请求），而用户 2026-10-21 裁决已把前四枚合并为单枚综合请求
  `REQ-136`（挂 ARCH-025 轮线 2，一次谈定 `af_*` 专用表族重构）并**取消** `REQ-128`。根因＝该轮口径随步落在台账（todo／completed／
  `plans/index.md`）、两枚滚动壳与总纲 §7.9，出站请求登记这处 `design/` 正本未随步，与 BUGFIX-034／035 同形（改动止于一节，
  违反[文档治理规范](../standards/doc-governance.md)事实源唯一铁律）。
- **修复与验证**：§4 四枚合并为 `REQ-136` 单条，写清 R1~R5 与原逐条映射、承载壳与逐列形状正本（`REQ-134` 设计稿）指针、三枚原请求稿壳
  `Superseded` 归档去处（`REQ-129` 无独立壳，原承载普通任务轮壳 W5）、对方两枚入站承接行（其 `todo.md:33`／`:44`）待发函窗改指口径；
  `REQ-128` 改写为取消并写明**需求失效依据**两条＝根侧总纲 §7.9 裁剪边界与「四类行不可裁剪」已成文（出站发函无新增约束）、
  代码查证推翻原 S2 立论前提（`QED-Tracker/src/qed_tracker/db/selection_repository.py:183-190` 以全表 `payload.downloads` 派生论文
  去重集，按行裁剪即误删去重记忆）；同批的 `REQ-129` 显式声明不随取消、随 `REQ-136` R5 走。
  验证＝`tests/contract/test_markdown_links.py`（新增与改写指针可解析）＋ `tests/contract/test_design_documents.py`（design 元数据与骨架）。
- **同日第二批随步（2026-10-21，同节再改，归本条不另立 BUGFIX）**：本条修复后的 §4 在途登记仍含两处被同日事实超越的口径＝
  ① 「**待发函**、对方台账尚无承接行」——对方已自登 `REQ-136` 承接行（其 `todo.md:33`／`:45` 两枚入站行已改指），故改写为「登记口径复核」；
  ② 「逐列形状正本＝`REQ-134` 设计稿」——对方同日自立 PLAN-024 承载同一形状并定档，正本移交该稿、`REQ-134` 退为指针
  （根侧 `REQ-136` 壳关联设计行／目标段／过程与证据条，与 [项目状态快照](../trackers/project-status.md) 当前主线同批随步）。
  `REQ-136` 行 `成功标准` 列与 R1~R5 状态列一字未改（ADR 0023；改判归该行会话）。
- **状态**：已修复（2026-10-21）

### BUGFIX-038：`REQ-121` 出站请求登记把对方事实源文件写成不存在的 `docs/design/database-schema.md`，且「存量 17 行」读数已被 2026-10-23 现网超越

- **发现日期**：2026-10-23（REQ-121 发函前的逐条复核中实读对方仓库文件清单与 `qed_test` 现网发现）
- **设计文档**：`docs/design/cross-project-contracts.md` §4 跨项目请求登记（`REQ-121` 条）；同错在其承载壳 [REQ-121 请求稿](../history/plans/2026-10/2026-10-16-book-intro-audience-tracker-request.md) 的「关联设计」行与 R4 条
- **问题与根因**：① 请求稿 R4 与壳「关联设计」行把 `qt_books` 的结构事实源写作对方 `docs/design/database-schema.md`——**该文件在对方仓库不存在**（其实有 `docs/design/` 七份与 `docs/architecture/database-design.md`，`qt_books` 详细设计在后者 §5.2，对方 `system-overview.md:18` 亦如此指认），根侧按错路径发函会让对方承接位落空；根因＝立项时按「共享库表结构文档」的**概念名猜文件路径**，未 `ls` 对方 docs 实盘，属 ADR 0017 事实源指认未落到真实文件。② §4 与 R3 记「存量 17 行」＝2026-10-16 立项时 `af_books` 生效本数读数，2026-10-23 只读探针实读 `qed_test`＝`qt_books` **26 行**（17 本已进 `af_books`、9 本尚未进解析侧），回填口径的覆盖面因此被写小；根因＝请求稿写就后未随库内增长复验，存量行数是**易变读数**却被当成定档事实。
- **修复与验证**：§4 `REQ-121` 条改按实有路径指认对方事实源，并随 2026-10-23 发函一并写入行数更正、套级派生现网误陈述取证（`kt-mathanalysis-3` 4 本与 `kt-mathanalysis-4` 5 本共 9 本共用两句简介）与并函口径；壳侧同批改「关联设计」行、R3／R4 条、「前置条件」新增第 4 条复验取证。对方承接位同步更正（其 `QED-082` 行与其 v1-task-chain「承载根仓库 REQ-121」节 R4 行均指 `docs/architecture/database-design.md` §5.2）。验证＝`tests/contract/test_markdown_links.py`（§4 新增指针可解析）＋ `tests/contract/test_design_documents.py`（design 元数据与骨架）＋ 对方 `tests/test_documentation.py`（其入站链接可解析）。
- **状态**：已修复（2026-10-23）

### BUGFIX-039：downloads-ui §3.1 只定字段口径、未定领域级字段的读面来源，致「编辑领域知识」保存把库内 `scope` 正文覆写成空串（缺陷行 DEFECT-024）

- **发现日期**：2026-10-25（REQ-103 S5 取证轮的浏览器实测中定位；缺陷已在 ARCH-024 壳线 3 登记为 DEFECT-024，本条只承接设计文档侧的缺漏）
- **设计文档**：`docs/design/frontend/downloads-ui.md` §3.1 领域维护表单、§6 状态与降级矩阵
- **问题与根因**：§3.1 把五字段的标签、顺序、默认值与非必填口径写死，却没有一处规定**编辑/确认表单的初值从哪个端点取**。实现按「左树数据源即唯一源」把领域对象取自 `GET /courses`，而 8901 的 `/courses` 领域层**结构性不返回 `scope`**，弹窗 `scope` 初值因此落空串 → 提交体带 `scope: ''` → 8900 `backend/qed_engine/clients/tracker_client.py:310-324`「非 None 才入 body」对空串照放行 → 对方 `knowledge_repository.py:300` 以 `if scope is not None` 判定「用户改了」并写入 ⇒ 用户正文被覆写。取证＝只读探针 `tmp/d024_sync_check.py`：`qed_test.qed_domain` 中 `math-advanced` 的 `scope_len=185`（**库数据完好**），`GET /domains`（经 8900 与直连 8901）均带 `scope` 185，`GET /courses`（两处）均**无 `scope` 键**——属**读面不全**，不是数据丢失，同时否证了「反复刷新 `/courses` 即可同步」的直觉。次生缺漏＝两条腿形状漂移：8900 离线降级读共享表的 `shared_tables.list_domains_with_courses`（`backend/qed_engine/shared_tables.py:228-264`）**带 `scope`** 且注释自称与 8901 `/courses` 一致 ⇒ 8901 在线时弹窗空、离线降级时弹窗有值，缺陷表现随服务状态翻转，更难从界面反推。
- **修复与验证**：口径补进 §3.1 两条要点（**领域级字段的读面**＝`scope` 由 `GET /domains` 同步补齐、只填缺键行、已有值不覆盖、对方补齐 `/courses` 时补齐腿自动让位；**取不到不等于空值**＝`undefined` 不进提交体、空串照常发送），§6 补一行降级矩阵（`GET /domains` 失败＝初值留空且不发该键，不新增错误横幅）。代码侧同步落地四枚源文件：`web-ui/src/api/tracker.ts`（新增 `listDomains`）、`web-ui/src/stores/downloads.ts`（store 状态 `domainFields` ＋纯函数 `withDomainScopeFields`／`mergeDomainScopeFields`，`fetchAll` 增同步腿，5s 轮询只换树不清补齐值）、`DownloadsTree.tsx` 与 `DomainConfirmModal.tsx`（初值取 `domain.scope`、提交体按 `undefined` 省略 `scope` 键）。因库数据完好、`/domains` 已返回全字段，**修复收在根侧前端，不向 QED-Tracker 发函**；原倾向的乙案（请对方补 `/courses` 载荷）当日曾降级为可选上游改进，**同日用户复裁「乙案要做」⇒ 已于 2026-10-25 发函 QED-Tracker**（函落其 todo `QED-083` 行＋其 `docs/plans/2026-09-24-v1-task-chain.md`「承载根仓库 DEFECT-024」节，根侧只代登其文档面、零改其码，代登后其 `tests/test_documentation.py` 9 passed；取证补强＝`_domain_view` 的复用面含 `GET /domains/{domain_id}` 的数据库回退分支，同一端点两分支一有一无，故按「一处补齐覆盖三枚读面」表述；去处登记见 [cross-project-contracts.md §4](../design/cross-project-contracts.md)，登记全貌见 [普通任务轮壳 W31](2026-09-29-ordinary-tasks-round.md)）。验证＝新增 8 例定向用例（41 passed）＋变异验证两条守护各自判红后精确回退＋前端三门禁（`tsc -b` exit 0、vitest 串行 67 files／855 tests passed、`vite build` exit 0）＋真机浏览器取证（8903 服务 `assets/index-W77EQg5i.js`、请求主机仅 8903＋8900、`GET /api/v1/domains` 200、控制台零消息、无弹窗报错、「编辑领域知识」的「学科知识」回填 185 字正文——**初值非空已由真机证实**；写侧另于 2026-10-25 用户发令后真机保存一次并通过（提交体含 `scope` 全文 837 B、保存前后九字段指纹逐字段相同），见[普通任务轮壳](2026-09-29-ordinary-tasks-round.md)同批过程证据条；防御腿（`undefined` 不进提交体）由单测与变异验证覆盖，真机未走到该分支）。
- **状态**：已修复（2026-10-25）

### BUGFIX-040：知识点梳理屏三栏按视口高定高，底边溢出约 116px、详情页脚落到折叠线外

- **发现日期**：2026-11-06（用户令复核整页布局与设计）
- **设计文档**：`../design/frontend/kp-review-ui.md`（新增 §8「整页骨架与版式」）
- **问题与根因**：`web-ui/src/pages/KpReview.tsx:87` 的 `PANE_HEIGHT = 'calc(100dvh - 56px)'`
  沿用 `LearnWorkbench` 的「仅全局 56px 顶栏」假设；本页全局顶栏之下还有自有头部（标题行／
  选书行／操作行，实测 116px），三栏卡直接按视口高定高 → 三栏底边落到视口外约 116px，
  详情栏页脚（上一个／下一个）被折到折叠线以下，页面与栏内出现双层滚动。
- **修复与验证**：页根改 flex 纵向列并定高 `calc(100dvh - 56px)`（`border-box`），Splitter 以
  `flex: 1 1 0% / min-height: 0 / height: auto` 弹性吃满头部之后的高度，面板卡片高 100%
  （`PANE_HEIGHT` 改 `'100%'`）；版式口径写入设计文档 §8。验证＝`tsc -b` 零错、定向
  vitest 168 passed、`npm run build` 成功（`index-C8-uMPmW.js`）；8903 真机以 1600／1200／860
  三档实测：面板宽 340／420／360、296／366／314、193／238／204，三档下列卡底边均止于内容区
  底边、详情页脚在视口内、页面级零滚动；三态色仍金 `rgb(250, 173, 20)`＋1px 边框、禁词零命中、
  请求全指 8900、控制台零消息。0×0 隐藏视口未出截图，版式以 DOM 读数取证。
- **状态**：已修复（2026-11-06）

### BUGFIX-041：知识点梳理屏「上一个／下一个」只换详情栏，目录选中线与正文页区间不动

- **发现日期**：2026-11-06（用户令复核三栏联动）
- **设计文档**：`../design/frontend/kp-review-ui.md` §7 操作表
- **问题与根因**：`web-ui/src/stores/kpReview.ts` 的 `stepDetail` 只改 `detail`（右栏），
  未走三栏共用游标 `selectNode`；目录点击能三栏同动、「上一个／下一个」只动右栏，同一枚
  游标出现两条动作源。根因＝§7 操作表当时只写「按同级行页序」判定首末条，未规定按钮动作
  必须落在与目录点击相同的游标上。
- **修复与验证**：`stepDetail` 按 `detail.siblings` 的 `nodeId` 反查 `draft` 行键后调
  `selectNode(target.key)`（与目录点击同源），按钮位置不变、仍留详情页脚（2026-11-06 用户
  裁决）；§7 补该行口径、§10 补守护描述。先红 4 例后绿：`src/stores/kpReview.test.ts`
  加 `selectedKey`／`range`／正文读腿断言，`src/pages/KpReview.test.tsx` 加正文标题与目录
  选中线同步断言；定向 168 passed，全量串行 70 files／1101 passed，`tsc -b` 与 `tsc --noEmit`
  零错，`npm run build` 成功（`index-vm5TtxYX.js`），根侧 pytest 929 passed／contract 94 passed、
  ruff check 全绿。真机（8903 `?v=navfix#/admin/kp-review`）章级与点级两种页序实测：点「下一个」
  后详情名、正文标题、目录选中行同点移动，点「上一个」原路返回，两钮在有效页序内均可按；
  请求全指 8900、全 200，控制台零消息。
- **状态**：已修复（2026-11-06）

### BUGFIX-042：目录生成后左栏仍常驻「解析目录」，与第三行「重新解析目录」构成同一件事的双入口

- **发现日期**：2026-11-06（用户令：解析目录完成后不应再显示「解析目录」）
- **设计文档**：`../design/frontend/kp-review-ui.md` §7 操作表
- **问题与根因**：W17 把整本「解析目录」挪到左栏目录下方并写成「常驻」，目录生成后这枚与
  第三行的「重新解析目录」同时在场、都能触发 `stage='outline'`；两枚钮的可用条件又互不相关
  （前者只认选书、后者另认目录非空），用户无从判断该按哪枚。根因＝§7 只写了位置（左栏），
  没写生命周期（何时出现、何时撤下）。
- **修复与验证**：左栏「解析目录」改为**只在目录零行时**渲染（`outlineEmpty` 为真），目录
  生成后该钮撤下，重跑只走第三行「重新解析目录」；后者本就按目录非空点亮，故「点击解析目录
  前置灰、生成目录后亮起」自动成立，无需新增状态。§7 两行同批改口径。验证＝页面用例改写两例
  （零行→点「解析目录」→批次收口且工作区回读拿到行→左栏钮消失、第三行钮点亮；目录非空→
  左栏钮缺席、第三行钮亮），变异验证（把渲染条件改为恒真后该例判红）后定向 70 passed；
  `tsc -b` 与 `tsc --noEmit` 零错、`npm run build` 成功（`index-BCrtFMcp.js`）；真机 8903
  以 b05（目录 118 行）实测：左栏无「解析目录」、第三行「重新解析目录」`data-lit=true` 且可按，
  控制台零消息、请求全指 8900 且全 200。目录零行的真机态当前无可用教材（仅 b05／b07 解析完成、
  均已有目录），该分支以用例取证。
- **状态**：已修复（2026-11-06）

### BUGFIX-043：习题／其他行的详情页脚两钮被禁用，前言等非知识点部分无法按书序翻页

- **发现日期**：2026-11-06（用户令：前言等部分应可按上一页／下一页，虽不参与梳理但可按书序过）
- **设计文档**：`../design/frontend/kp-review-ui.md` §7 操作表、§10 守护清单
- **问题与根因**：`KpReview.tsx` 的详情页脚按 `!summaryEditable || saving` 置灰，把
  「不可梳理」误当成「不可翻页」——`stepDetail`／`selectNode` 本身对四类行同源可用，被一条
  UI 判据挡住。§7 当时只写「走同级行页序（章只与章、点只与同父点互跳）」，未说明
  习题／其他行在游标序列里的位置。
- **修复与验证**：页脚两钮改为只认 `saving`；习题／其他行仍不出总结框、导读、重生成与确认位
  （`summaryEditable` 只守梳理面）。§7 补「四类行都在游标序列里」、§10 补守护描述。用例改写
  一例：习题行点「上一个」落到同父上一节、其他行（参考书目）点「上一个」落到同级页序前一
  行（第1章），两处均断言梳理面缺席且 `writeCalls()` 为空；变异验证（还原旧置灰判据后该例判红）
  ；定向 70 passed，全量串行 70 files／1101 passed，`tsc -b` 零错，`npm run build` 成功
  （`index-DVqFY9zD.js`），根侧 pytest 929 passed／contract 94 passed、ruff 全绿。真机（8903
  `?v=kpnav043#/admin/kp-review`，实跑 `index-DVqFY9zD.js`）b05 实测：前言两钮可点、点
  「下一个」到重要符号表；习题（p311）点「上一个」到第 11 章；两处梳理面均不出现、零报错；
  请求全指 8900 且全 200、零写方法，控制台零消息。
- **状态**：已修复（2026-11-06）

### BUGFIX-044：书尾附件页被排到第 1 章之前（上游尾巴判据把目录自带的「参考书目／习题」条目算进正文末页），左栏又按库序展示

- **发现日期**：2026-11-06（用户令：修正第 1 章之前有两个「习题」，AF 侧授权优化，本次数据按书页顺序展示全文）
- **设计文档**：`../design/frontend/kp-review-ui.md` §8 目录行序、§10 守护清单；上游判据 `Axiom-Flow/docs/design/knowledge-analysis.md` `KA-39`（边界格补句）
- **问题与根因**：两层。
  ① 上游（AF）＝`build_outline` 以 `tail_from = max(knowledge_pages)` 把附件页分为正文前／后两组，
  而 `knowledge_pages` 取自**全部** `readings` 的页号——目录页里自带的「参考书目／习题」条目同样成行
  且指向书尾页，`max` 遂取到 313（参考书目）而不是正文末页 305，`page_no <= tail_from` 把书尾三枚
  附件行整批判成「正文前」，`order_hint` 1–5 依次给了前言／符号表／习题／习题／参考书目。b05 真机读数：
  `order_hint` 3–5 的页是 311／312／313，而第 1 章是 9。
  ② 根侧展示＝左栏直接按 `draft` 顺序渲染，即库序 `order_hint`，把「读到的行序」当成「书的顺序」；
  同一份数据在详情页脚的「上一个／下一个」走的是页序（`siblingRowsOf`），两个面互相打架。
- **修复与验证**：上游 `knowledge_pages` 只按 `role == TOC_ROLE_KNOWLEDGE` 的行定尾巴（b05 尾巴回落到
  305：前言／符号表留前，第 11 章习题页与参考书目归后），`KA-39` 边界格补「定尾巴只认 `toc_role=knowledge`」；
  AF 守护 `TestFrontMatterRows::test_a_toc_reference_entry_does_not_pull_back_matter_to_the_front` 先红后绿。
  根侧新增 `pageOrderedTree`（同父内按起点页升序、同页退回库序、无起点页排最后），左栏展示态用它，
  编辑态仍走库序（上移／下移换的是 `order_hint`，屏上不跟库序就看不出变化）；页面用例新增一例：
  习题行库序在前、页序在后时左栏按页序展示，切到编辑态回到库序；变异验证（左栏改回恒 `draft`）该例判红。
  门禁＝全量串行 vitest 70 files／1102 passed，`tsc -b` 零错，`npm run build` 成功（`index-CSWHpTNb.js`）；
  根侧 `pytest tests -q` 929 passed、`pytest tests/contract -q` 94 passed、`ruff` 全绿；AF `pytest tests -q`
  1317 passed／18 skipped、`ruff check src tests` 全绿（首轮 AF 契约红一处＝设计正文混入日期，已按体裁去除）。
  真机（8903 `?v=kporder044#/admin/kp-review`，实跑 `index-CSWHpTNb.js`）b05 实测：左栏顶序＝前言、重要符号表、
  第 1 章…第 11 章、习题、习题、参考书目…，118 行在每一父级下页号零倒挂；点「习题」详情出「习题」且
  页脚两钮可点、梳理面不出现；应用请求全指 8900 且全 200、控制台零消息（唯一 404 为本次取值探针的相对路径，
  非应用请求）。
- **状态**：已修复（2026-11-06）

### BUGFIX-045：解析管理顶栏无「完成页数/总页数」与三色进度；partial/interrupted 终态不收口

- **发现日期**：2026-11-07（用户令：解析管理加入「完成页数/总页数＋绿/黄/灰进度条」；同批质疑「解析得差不多却看不到结果」）
- **设计文档**：`../design/frontend/parsing-ui.md` §5／§6／§8／§12
- **问题与根因**：两层。
  ① 顶栏进度只在 `activeJob ∈ queued/running` 时渲染蓝色 `Progress`，任务一到终态（含 `partial`）
  即整条消失；`openWorkbench` 又只回填在飞任务，重开后终态读数无处可见
  （`web-ui/src/components/parsing/ParseToolbar.tsx`、`web-ui/src/stores/parsing.ts`）。
  ② `pollJob` 终态只认 `completed/failed`，AF 的 `partial/interrupted`（ADR 0007 决定 1）被当作未结束，
  每 2s 无限轮询；`ParseJob.status` 联合类型缺这两值，`pages` 亦未接受 AF 全本回包的 `null`。
- **修复与验证**：store 增 `lastFullJob`（最近一次全本任务，终态也回填；`openWorkbench` 一次
  `GET /parse-jobs?book_id=` 同时回填在飞任务与全本读数），终态判定收为四值；顶栏以 140px 三色条
  （绿 `#52c41a` 已解析／黄 `#faad14` 失败／灰 `#f0f0f0` 未完成）＋「已完成 X / 总 Y 页 · 失败 N」
  取代蓝条，在飞随轮询实时刷新；单页任务不冒充「总页数」，无全本任务退回书级
  `pages_done / page_count`；`ParseJob.pages` 接受 `null`。
  变异验证：「页子集不冒充全本」例在 `barJob` 回退为 `activeJob` 首选项时判红；删去
  `partial/interrupted` 终态后两枚轮询用例判红。
  门禁＝全量串行 vitest **70 files／1136 passed**；`tsc -b` 零错；`npm run build` 成功
  （`index-oYXR4kTu.js`，8903 实发同哈希）；根侧 `pytest tests/contract -q` 93 passed／1 failed
  （唯一红＝既存保活产物 `scripts/image-model/.keepalive.pid`，非本轮引入）。
  真机（8903 `?v=parsebar045#/admin/parsing`，实跑 `index-oYXR4kTu.js`）：b11＝「已完成 150 / 总 406 页 ·
  失败 256」（绿 36.95%／黄 63.05%，title＝模型服务不可用原文）；b12＝「已完成 1 / 总 540 页」（仅单页任务，
  无黄段）；b05＝「已完成 317 / 总 317 页」全绿；三本条宽均 140px；应用请求全指 8900 且无 4xx
  （唯一 404＝b11 页 1 未激活读面，即症状本体；另一条 8903 `/api/v1/books` 为本轮手动探针）。
- **状态**：已修复（2026-11-07）

### BUGFIX-046：三色条取源误用「最近一次全本任务」，逐段补齐的书仍显示未完成（b07 误报 270/439＋169 失败）

- **发现日期**：2026-11-07（用户复核：只有「数学分析原理」显示解析完成，「数学分析习题集」实际已全解析）
- **设计文档**：`../design/frontend/parsing-ui.md` §8
- **问题与根因**：三色条把「最近一次全本任务」当作读数源（`ParseToolbar.tsx` 的 `barJob`）。
  b07（数学分析习题集）的全本任务因模型不可用停在 `partial` 270/439（169 失败），但此后四个页子集任务
  （100＋100＋100＋39）已把剩余页逐段补齐：书级 `pages_done`＝439/439，逐页抽验 1/200/270/271/400/439
  六点全 200。显示仍停在旧任务读数 → 已补齐的书被误报未完成（且「解析全部未完成页」按钮不渲染）。
- **修复与验证**：口径拆成两条——①在飞全本任务（`queued/running` 且 `pages` 缺省/null）按轮询实时读数；
  ②终态/无任务按**已解析覆盖**：绿＝`max(书级 pages_done, 最近全本 parsed)`，黄＝`min(最近全本 failed,
  总数−绿)`（只计当前仍缺的页），补齐后不出黄段与旧错误文本，`title` 仅在黄段 > 0 时出现。
  加两条用例：b07 型（旧全本 270/439·169 失败＋书级 439/439 → 全绿、无黄段、无 title）；终态刚完成而
  书级未回填（书级 12、任务 20/20 → 100%）；「页子集不冒充全本」用例绿段随之改为按书级覆盖（13/20）。
  门禁：`ParseToolbar.test.tsx` 20 passed；全量串行 vitest **70 files／1140 passed**、`tsc -b` 零错、
  `npm run build` 成功（`index-DzI56635.js`，8903 实发同哈希）；根侧 `pytest tests/test_api.py -k axiom`
  33 passed、`pytest tests/contract -q` 93 passed／1 failed（唯一红＝既存保活产物
  `scripts/image-model/.keepalive.pid`）。真机复核（8903 `?v=20261107b`，实跑 `index-DzI56635.js`）：
  b07＝439/439 全绿、无黄段、无 title、无「未完成页」按钮；b05＝317/317 全绿；b12＝540/540 全绿；
  应用请求全指 8900、全 200，控制台零消息。
- **状态**：已修复（2026-11-07）

### BUGFIX-047：「解析全部未完成页」禁用占位且语义为整本重来；应为「未解析完全时出现、只补缺页」

- **发现日期**：2026-11-07（用户令：只在解析完成页数不足总页数时显示、不置灰；改为提交未解析/解析失败的全部页）
- **设计文档**：`../design/frontend/parsing-ui.md` §6／§8／§12
- **问题与根因**：按钮沿 REQ-099 R6 未承接时的禁用占位（tooltip 指向 R6），且被当作「无缺页清单」；
  实际 8902 已有 `GET /books/{id}/pages`（`PageListOut` 一次给逐页状态），8900 未透传，前端无从枚举缺页。
- **修复与验证**：① 8900 增只读透传 `GET /books/{id}/pages`（`AxiomClient.list_page_states`，
  api-contracts 端点总表 126→127、④ 类 26→27）；② store 增 `fetchPendingPages`：取
  `!(status==='parsed' && has_artifact)` 的页，与最近全本 `failed_pages` 取交集（子集任务已补齐的
  失败页不重解析），接口不可用退回 `failed_pages`；③ 顶栏按钮组按三色条同一读数三态：`已完成=0` →
  「全本解析」、`0<已完成<总页数` → 「解析全部未完成页」＋「重新全部解析」、`已完成=总页数` →
  「重新全部解析」；按钮只在在飞/提交中/未入库/无源 PDF 时禁用，**不因「未完成」置灰**；点击先拉
  清单、确认弹窗写明「将解析 N 个未解析/失败页」；空清单提示「没有未解析或失败的页」。
  用例：部分完成按状态只提交 8..20（13 页）；`failed_pages=[17..20]` 与现状缺页 `[19,20]` 取交集 →
  提交 `[19,20]`；状态接口 503 退回 `failed_pages=[18,19,20]`；在飞全本任务期间按钮组整体禁用
  （原「重开工作台」用例断言随新按钮组更新）。
  门禁：全量串行 vitest **70 files／1140 passed**、`tsc -b` 零错、`npm run build` 成功
  （`index-DzI56635.js`）；`pytest tests/test_api.py -k axiom` 33 passed、`tests/contract` 93 passed／
  1 failed（同上既存保活产物）。真机（`?v=20261107b`）：b11「解析全部未完成页」可见且可点、
  条读「150 / 406 · 失败 256」；b05/b07/b12 均全绿且无该按钮；`GET /api/v1/books/mathanalysis-b11/pages`
  返 200（scope=legacy、406 页）。按约束未点击提交，未创建任何解析批次。
- **状态**：已修复（2026-11-07）

### BUGFIX-048：部分完成（partial）版本的已解析页全不可读、逐页清单也不体现（b11 150/406 全部 404）

- **发现日期**：2026-11-07（用户令：吉米多维奇数学分析习题集题解这类「有解析完成的部分应该展示出来」）
- **设计文档**：`../design/frontend/parsing-ui.md` §12（原「未激活部分版本（读面约束）」限制段，已随修复删除）
- **问题与根因**（只读排查 Axiom-Flow 源码）：AF 读面唯一入口 `_read_scope`
  （`Axiom-Flow/src/axiom_flow/api/main.py:510-528`）只在 `af_books.active_job_id` 非空时读
  `versions/<job>/`，为空回落书目录根（legacy）；`partial` 任务不激活版本
  （`orchestrator/pipeline.py:736-768` 仅在 requested pages 齐备时 `set_active_job`）。b11 现状
  `active_job_id=null`、150 页已解析、256 失败 → 逐页 GET 与 `GET /books/{id}/pages` 全落在 legacy
  空根：页 1／150／151 均 404、清单 406 全 pending。AF 无按版本读页/激活端点；新任务基线取「生效
  作用域」（`pipeline.py:518-528`），legacy 为空 → 只补 256 失败页会生成 256 页版本，150 已解析页
  不被继承，激活后旧 partial 版本目录因 `replaced=legacy` 不删（留残盘、不可达）。
- **修复与验证**（2026-11-07，Axiom-Flow 承接）：AF 新增 `orchestrator/versions.py:resolve_visible_version()`，
  读面 `_read_scope` 与解析基线共用「已解析页最多的可见版本」（非 in-flight、目录在位、有 parsed 行、
  创建时刻不早于 ingest；并列按 active 指针→创建序；无候选回落根视图；active 目录缺失仍 404）；
  补页任务继承最全版本，激活后删除被替换版与被继承基线两目录。AF 全量 `1419 passed／1 failed／
  18 skipped`（唯一失败为既存断链）、`ruff check src tests` 全绿；契约用例
  `TestPartialVersionReadFace` 三例覆盖 partial 可读／补页继承并激活／指针目录缺失 404。
  真机：b11 补 201-250（任务 `49a3950dc972`）→ 406/406、全页可读；b13 补 301-688（任务
  `521d13cb765d`）→ 688/688；8903 页 201／688 正文可见、控制台零报错、请求全指 8900。
- **状态**：已修复（2026-11-07）

### BUGFIX-049：`/books/sync` 漏发 `roles`，8902 `doc_kind` 恒空使梳理屏不列书

- **发现日期**：2026-11-07（验证 b13 进入知识点梳理阶段时，梳理屏显示「另有 5 本已解析的书未声明种类」）
- **设计文档**：`../architecture/api-contracts.md` ④ `/books/sync` 行
- **问题与根因**：8900 `_verified_books_from_tracker` 组装 8902 `BookSyncItem` 时未带 `roles`，而 8902
  自 ADR 0019 起只按 `roles` 派生 `doc_kind`（`derive_doc_kind`）；`roles` 缺省即空串，于是每次同步都
  把 `doc_kind` 写成空、`KA-51` 种类门拒接梳理，8903 书籍框也不列这些书。轨迹：8901 详情里
  b11=`['exercises']`、b13=`['textbook']` 齐全，断点在 8900 载荷。
- **修复与验证**：`backend/qed_engine/api/axiom.py` 载荷补 `roles`（原样转发字符串数组，8900 不改写
  种类）；`api-contracts.md` ④ 同步说明补该字段；`tests/test_api.py::test_axiom_sync_books_via_gateway`
  断言 `roles` 转发。重启 8900 后重新同步：b05／b12／b13=`textbook`、b07／b11=`exercise`；
  8903 梳理屏书籍框列出五本，b13（微积分学教程 第二卷）以「教材」可选、「解析目录」入口可用。
- **状态**：已修复（2026-11-07）

### BUGFIX-050：梳理屏书籍框与中栏标题缺卷册尾缀，同名多卷无法区分

- **发现日期**：2026-11-08（多本真机验证前，b12／b13 同书名「微积分学教程」在书籍框只显示书名）
- **设计文档**：`../design/frontend/kp-review-ui.md` §3（入选项显示名）、§9（中栏标题）
- **问题与根因**：`catalogOf` 直接用解析树节点 `title` 作书籍显示名，而 8900 组树时只取
  `display_title or title or book_id`、不拼 `part`（`backend/qed_engine/api/axiom.py` 树节点构造）；
  b12／b13 的 `display_title` 为空、`part` 分别为 `Vol.1`／`Vol.2`，屏上两本都成「微积分学教程」。
  中栏标题只出节点名，选中后看不出正文属于哪本书。
- **修复与验证**：`stores/kpReview.ts` 新增 `bookTitleOf`＝树节点标题＋`part`（已含尾缀不重复拼），
  `catalogOf` 的 `label` 改用它；`KpReview.tsx` 的中栏（教材面 `BodyPane`／习题集面 `ExercisePane`）
  标题改`书名（含卷册尾缀）・节点名`，未选中＝`书名・第 1 页（封面）`。差异化口径同步进
  `kp-review-ui.md` §3／§9。新增 store 用例（Vol.1／Vol.2／上册／display_title 自带／单卷本）与页面用例
  （书籍框选项带尾缀、封面与选中两态标题）；web-ui 全量 `70 files／1142 tests` 通过、`npm run build`
  与 `npx tsc --noEmit` 无错。8903 真机（b12／b13）：书籍框与标题分别为「微积分学教程 Vol.1」「…Vol.2」，
  控制台零报错、请求全指 8900；当前的库是清空态，`书名・知识点名` 的选中态待目录重跑后复验（单测已覆盖）。
- **状态**：已修复（2026-11-08）

### BUGFIX-051：b14 目录把 §3 报成章、附录落知识点侧（读面兜底先行）

- **发现日期**：2026-11-12（用户真机读数：二十章下「§3. 函数的三角展开式的唯一性」应为知识点、
  「附录 极限的一般观点」应为其他类型）
- **设计文档**：`../design/cross-project-contracts.md` §6（目录结构读面兜底）
- **问题与根因**：AF 目录腿模型整理行的 `level` 原样入库，`normalize_entry_levels` 只作用于确定性
  条目腿，`§3` 以 `depth=1` 成章并使其下 746~751 纯编号细目不满足折入前置；`_outline_identity`
  对 `llm:toc` 行一律给 `knowledge`，附件名不派生身份位。两例原始行与代码行号见 REQ-164 请求壳
  「过程与证据」。
- **修复与验证**：8900 `api/axiom.py` 新增 `_project_structure`／`_projected_payload`，在
  `GET /books/{id}/kp` 回包上读时投影（§N 一行挂回前一章并改判知识点、附件名行改判 `other`），
  只读幂等、AF 源侧修好后恒等；用例 `tests/test_api.py` 三条（b14 两例、真章下编号点保留、
  形状已正确时恒等）。2026-11-12 续修：投影同时把降节 `§` 行的纯编号子行与附件子树整棵从目录
  撤下，并剪掉 `review_flags` 中对应行（用户裁定 746~751、752~762 属知识点下／附录下的细目，
  不应出现在目录）。b14 真机载荷：`nodes` 58→41、§3＝知识点、附录＝`other` 且子行零枚。
  存量回归（8902 vs 8900 逐节点对拍）：b05 0／b13 0／b12 6（附录下空总结细目）／b18 1
  （附录下习题行），真章下编号点零误撤。
  内容切分核验无错：细目逐行页区间连续、父行总结已综合全段；父行页锚只落首页归源侧修正。
  源侧修复已发函 REQ-164（AF 承接 PLAN-035）。
- **状态**：已修复（读面兜底，2026-11-12；源侧修复待对方回执）

### BUGFIX-052：习题集配套门「目标教材整本绿」与用户「浅绿也是绿」裁决不符（口径改判随步）

- **发现日期**：2026-11-14
- **设计文档**：`docs/design/frontend/kp-review-ui.md` §7（配套模式前置）、
  `docs/architecture/api-contracts.md` §④ `POST /kp-jobs` 行 `target_book_id` 语义
- **问题与根因**：两处正本写「目标教材**整本绿**」，源自 AF 配套受理门
  （`orchestrator/knowledge.py:473-489`）与匹配候选面（`_exercise_match_candidates:3584-3587`）
  的 `done` 公式含 `endorsed == len(counted)`。现网七本已解析教材 `endorsed_rows` **全 0**，
  该门下配套模式恒不可达；而 b05 现读数 `stage{rows:97, blank:0, unlocated:0, endorsed:0}`
  按根侧浅绿正本（`web-ui/src/stores/kpReview.ts:274-293`）正是**浅绿**。
  用户 2026-11-14 裁「教材浅绿也是绿，应该放行」⇒ 设计正本口径落后于裁决。
- **修复与验证**：两处同批补注「2026-11-14 用户裁放宽到**浅绿及以上**，承载＝REQ-170 追加请求 A，
  **AF 落地后生效**」——不写成已生效，避免把目标形态当实现（AF 侧代码未改，根侧在子项目工作区
  只读）。判据改判同批落 `docs/trackers/todo.md` REQ-169 S1 与 REQ-170 任务描述 R1，
  裁决记录留 REQ-169／REQ-170 两壳「过程与证据」2026-11-14 条（ADR 0023 决定 6）。
  验证＝`pytest tests/contract -q` 全绿（文档链接与台账守护）。
- **状态**：已修复（设计正本随步，2026-11-14；AF 侧门槛放宽待其 PLAN-036 实施）

### BUGFIX-053：梳理屏设计正本仍写「书级三态」，实现与契约已是四态（浅绿中间态缺失）

- **发现日期**：2026-11-14
- **设计文档**：`docs/design/frontend/kp-review-ui.md` §4（其索引行在 `docs/design/index.md`）
- **问题与根因**：REQ-161 S1 已于 2026-11-10 交付书级四态（`none`／`curating`／`machine` 浅绿
  `#73d13d`／`done` 深绿 `#52c41a`，唯一出处 `web-ui/src/stores/kpReview.ts` 的 `stageOfBook`），
  `api-contracts.md` 的 `GET /learn/courses` 行与 `learning-course-ui.md` 同批已按四态成文；
  仅梳理屏设计正本 §4 色表仍写三态、正文另五处「三态」措辞未随步——设计与实现不符。
- **修复与验证**：§4 改四态表并补「浅绿只认回包 `stage` 四枚读数（`rows>0`、空总结零、未定位零、
  确认未满），缺项或旧回包无 `stage` 退回金色」一条；全文「书级三态／三态着色」五处改「四态」。
  行为零改动（纯文档对齐已交付行为），`pytest tests/contract -q` 全绿。
- **状态**：已修复（2026-11-14，随知识点梳理段收尾批）

### BUGFIX-054：习题面设计正本未记「AF 读面已按目标章改挂」（归属达成后屏侧零改动）

- **发现日期**：2026-11-17
- **设计文档**：`docs/design/frontend/kp-review-ui.md` §8（归属保证段）
- **问题与根因**：设计正本写「判定与题行产出归 Axiom-Flow……数据具备后不需要再改屏」，但未记
  AF 读面以何种形状把题行交上来；实现侧 2026-11-16 落的是本书章父行，根侧投影目标章后全册题行
  悬空（b17 实测 194／194 待梳理）。AF 2026-11-17 在 `exercise_workspace` 按章号改挂目标章后缺口
  闭合，本面无代码改动。
- **修复与验证**：§8 归属保证段补一条日期注记（读面父行＝目标教材同号章、库行不动、缺号退回
  本书章）；AF 侧判据见其 `KA-53` 与 PLAN-036 过程与证据。验证＝8903 真机 b17：待梳理消失，
  章 1~8 分别 20／30／25／14／29／19／26／31 个方框，章 9~11 无题（b17 未收录），控制台零报错、
  请求全 200；根侧 `pytest tests/contract -q` 全绿。
- **状态**：已修复（2026-11-17，随 AF 配套读面改挂收尾）

### BUGFIX-055：习题解公式被 KaTeX 报错块替代（题包开 `$$` 掉在上一节末尾）

- **发现日期**：2026-11-18
- **设计文档**：`docs/design/frontend/kp-review-ui.md` §8（正文·方框两段渲染）
- **问题与根因**：b07 题框正文出现裸 `$$`／红字 LaTeX 报错块（共 50 盒、约 81 处），习题解不是
  排版后公式。根因＝AF 题包 markdown 把开 `$$` 留在「题目」段尾、解答段首行是公式正文（缺开标记）：
  `exercisePackSections`（`web-ui/src/stores/kpReview.ts:144`）按 `## 解答` 切段后，题目段尾剩
  悬空 `$$`、解答段公式失配，`MarkdownView` 的跨行公式分支把悬空 `$$` 当公式内容交给 KaTeX
  （`web-ui/src/components/MarkdownView.tsx:55`）；另有两条块内再套 `\(…\)` 定界符的坏例。
- **修复与验证**：切段后对每节悬空（奇数枚）整行 `$$` 归入下一节；`MarkdownView` 排版前剥离公式
  首尾 `\(…\)`／`\[…\]` 定界符、未闭合开标记不再按公式处理（按文本降级）。先红后绿：store 悬空
  `$$` 用例与页面/组件渲染用例 3 红→绿，定向 3 文件 247 passed；`tsc -b`＋`npm run build` OK
  （`assets/index-CYLht_e6.js`）。8903 真机 b07：895 题框中裸 `$$` 盒 0、`.katex-display` 2958、
  KaTeX 报错块仅 1（源数据括号不配平，保留原样降级）、控制台零 error。
- **状态**：已修复（2026-11-18，随 REQ-177 W6 正文渲染轮）

### BUGFIX-056：共享知识点主表「8900 唯一写者」旧口径与 AF 课程级窄写例外并存

- **发现日期**：2026-11-27（REQ-050 W38 文档治理复核）
- **设计文档**：`../design/cross-project-contracts.md` §4
- **问题与根因**：§4 开头已按现行边界写明「AF 仅按显式 `chapter_kp_id` 窄写课程级 outline」，
  但随后两段历史加列说明仍写「8900 是唯一写者」「8901／8902 对它只读」，与 2026-11-27
  AF 已接受的窄写例外直接冲突；结构所有权、通用写权与受控窄写例外没有在同一段统一表达。
- **修复与验证**：将两段历史叙述收敛为当前设计态——根侧持结构所有权与通用读写权，Tracker 只读，
  AF 仅可更新既有课程级 outline 行的四个字段；追加式且消费方无需改码时通知即可，需对方改码或
  删改语义时仍走跨项目请求流程。验证＝本轮三份相关文档断链 0；W38 治理契约定向
  `60 passed in 0.77s`。
- **状态**：已修复（2026-11-27）

### BUGFIX-057：design 族退役口径、索引状态与元数据漂移集中批修（A 组）

- **发现日期**：2026-11-29（design/ADR 全量只读梳理轮）
- **设计文档**：`../design/dataset-conventions.md`、`../design/cross-project-contracts.md`、
  `../design/service-hosting.md`、`../design/index.md`、`../design/project-configuration.md`、
  `../design/downloads-flow.md`、`../design/parsing-flow.md`、
  `../design/frontend/learning-course-ui.md`、`../design/frontend/knowledge-point-exploration-ui.md`、
  `../design/frontend/admin-console.md`、`../design/frontend/admin-dashboard.md`、
  `../design/llm-gateway.md`、`../design/local-model-management.md`、`../design/tech-stack.md`
- **问题与根因**：六类同根漂移——① 已关闭/退役事项仍以现行口径留在正文（JSON 岛、REQ-163、8902 双进程、
  `api/service_manager.py` 错路径）；② `design/index.md` 摘要与正文冲突（练习面两类 vs 三类、parsing-ui
  Implemented vs 文档 In Progress）；③ 7+ 篇头部「最后更新」早于正文自引的最新事实日期；④ 一处路径重复
  `dataset/<QED_DATA_ROOT>`；⑤ tech-stack 缺 ADR 0033/0035 关联；⑥ 同一事实多处维护（llamacpp 渠道、
  槽位卡数量）——llamacpp 由用户 2026-11-29 裁决「暂标不可用/待上线」，以 `admin-console` 两卡口径为准。
  根因＝design 文档多处复制易变状态（正文、摘要、头部日期），`test_design_documents.py` 只校验字段合法性与全集，
  不校验 index↔正文一致性。
- **修复与验证**：① dataset-conventions 两处 JSON 岛改「已退役，读路径全切 DB」；cross-project-contracts
  REQ-163 标题改「已关闭（Not Applicable），目标形状存档」；service-hosting 路径改 `services/service_manager.py`
  （路由在 `api/control.py`）、删 8902 双进程验收项。② index 练习面改三类状态、parsing-ui 实现状态改
  `In Progress`。③ 刷新 9 篇头部「最后更新」至正文最新事实日期。④ downloads-flow 路径改 `<QED_DATA_ROOT>/raw/...`。
  ⑤ tech-stack 关联 ADR 补 0033/0035。⑥ llm-gateway 三槽位卡改两卡（与 admin-console/local-model-management 对齐）；
  llamacpp 统一标「待上线（注册表已登记引用但用户裁决暂不启用）」，llm-gateway §身份目录表相应标注。
  验证＝改动面 29 项定向契约（`test_design_documents` / `test_markdown_links` / `test_document_structure` /
  `test_plan_governance` / `test_standard_governance`）29 passed；全量 `tests/contract` 122 passed／6 failed，
  6 红均落在未改的 architecture/code-map 面，经 HEAD 基线同批复跑确认既存（基线同两文件 16 passed／7 failed），
  非本条引入。
- **状态**：已修复（2026-11-29）

### BUGFIX-058：ADR 历史锚点 `§7.8 Tnn` 悬空与幽灵端点 `GET /learn/search`（冲突 5/6 文档回读）

- **发现日期**：2026-11-29（design/ADR 全量梳理轮冲突 5/6）
- **设计文档**：`../adr/0025-database-design-master-doc-and-ddl-ownership.md`、
  `../adr/0026-v1-root-table-family-freeze.md`、`../adr/0027-kp-human-confirm-column.md`、
  `../adr/0030-kp-book-and-course-planes.md`
- **问题与根因**：`database-design.md` 的 §7.8「待确认事项追溯表」（T1~T16）已被 ADR 0042 去过程化时删除
  （章节从 §7.7 直跳 §7.9），其内容按性质沉淀到 §五字段/DDL、§7.2 追加式演进、§7.3 重建档位、§7.6 改名、
  §7.9 保留期等现行稳定章节；但四份当前有效 ADR 的正文仍以「§7.8 Tnn」作落点/追溯锚（共 13 处），指针悬空。
  另 ADR 0027 D3 以幽灵端点 `GET /learn/search` 举例读判据，本仓从无该端点，检索面实为 `GET /learn/knowledge-points`。
  根因＝architecture 按新规去过程化时未回读 ADR 正文的历史锚点（ADR 是历史决策记录，不随架构改版自动更新）。
- **修复与验证**：按用户「按新规改下即可」裁决——在各 ADR 加统一勘误说明「§7.8 追溯表已按 ADR 0042 删除，
  现行事实源指向稳定章节」，把决定/关联节的落点指针改指现行章节，历史注记保留但明确标「历史锚点」；
  ADR 0027 D3 幽灵端点改 `GET /learn/knowledge-points`。不改 ADR 状态、不改决定语义（属明确勘误，
  依 ADR 治理规范「审查与优化留痕」）。`database-design.md` 侧幽灵端点已在 BUGFIX-057（REQ-200 W3）修掉。
  验证＝`test_adr_governance` + `test_markdown_links` + `test_document_structure` 全绿，破除锚点后零死链。
- **状态**：已修复（2026-11-29）
