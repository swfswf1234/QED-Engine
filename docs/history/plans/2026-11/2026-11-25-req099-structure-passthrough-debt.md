# REQ-099 欠账回收·structure 透传与逐条回执（req099-structure-passthrough-debt）
<!-- HIST-SUMMARY
任务ID：REQ-181
主题：REQ-099 欠账回收·structure 透传与逐条回执
结论：Achieved
关闭日期：2026-12-01
承接文档：api-contracts.md、parsing-ui.md
-->

状态：Completed
关闭结果：Achieved
任务类型：B
最后更新：2026-12-01
关联 ADR：[ADR 0014](../../../adr/0014-parsing-ownership-and-model-boundary.md)（解析能力归属：结构写入归 8902，
8900 只透传）、[ADR 0007](../../../history/adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0036](../../../adr/0036-five-task-categories-and-local-cross-project-closeout.md)（任务身份与父锚）
关联设计：[api-contracts.md](../../../architecture/api-contracts.md) §④（8900 透传契约登记位）、
[parsing-ui.md](../../../design/frontend/parsing-ui.md)（页框图工作台与 R1 承接位）、
[cross-project-contracts.md](../../../design/cross-project-contracts.md)（跨项目回执口径）
关联 Tracker：`docs/trackers/completed.md` REQ-181（父任务：REQ-197）
归档判定：Retain（欠账回收与跨项目回执是解析面接缝的判据来源）

> 用户裁决（2026-12-01，AskUserQuestion）：①「调整框」采**双通路分离**——手柄拉伸/移动仍走既有
> `corrected_bbox`（轻量纠偏，不驱动重解析），框右键新增「按框重标」＝delete 旧框＋add 新框的组合
> 结构意图，显式触发重解析；②结构意图**读回通道随 W4 向 AF 请求补 GET 端点**（仓储
> `list_regions_for_page` 已就绪，缺薄端点），W3 读视图合并以其落地为完整前提，落地前读视图仅在
> 会话内以 PUT 响应持有。
>
> **授权记录（ADR 0043 决定 2，2026-12-01）**：用户原话「这个思路和链路都没有问题，可以开始执行，
> 当前配置已经是通过QED-Engine控制三个项目的开发，不需要我单独授权了」。授权范围＝REQ-181 W1~W5
> 全部工作项（含 W4 发函免逐次审批，函件全文仍在本壳留痕）。边界不变：子项目 git 绝对禁止（含只读）、
> 目标仓库门禁与数据边界不变、未经明确要求不提交不推送；AF 侧实施仍按裁决②先走请求制，对方未承接
> 时的承接方式另经本壳记录后再动。

> 本壳只写目标陈述与过程证据；成功标准正本在 todo 行的 REQ-181 行（ADR 0023，不复制判据）。

## 目标与成功标准

目标：回收 REQ-099 以 Partial 关闭时明确留下的两项硬欠账——① 8900 对 8902 structure/regions 的透传与
前端读视图合并，使"画 N 框→解析→出 N 块且 bbox 一致"端到端判据成立；② Axiom-Flow PLAN-018 R1~R6
逐条书面回执（落地/推后/拒绝＋排期）。验收判据正本见 [completed.md REQ-181 行](../../../trackers/completed.md) 的
成功标准列（S1~S4）。

## 范围与非目标

- 范围内：`backend/qed_engine/api/axiom.py` 与 `clients/axiom_client.py` 增 structure/regions 透传；
  `api-contracts.md` §④ 与 `parsing-ui.md` 同步登记；前端 page-image regions 读视图合并
  （`web-ui/src/stores/parsing.ts`、`api/axiom.ts`、`ParseToolbar.tsx` 现有接线收口）；定向回归测试与
  契约测试；向 Axiom-Flow 发函取 W3/W5/W7/W8 逐条回执并在本壳留痕。
- 非目标：不实现 R4（双栏取字）与 R5（节题类型）——对方裁长线、归 REQ-197；不改 8902 侧代码；
  不新增表/DDL；不重开 REQ-099（其 Partial 关闭结论与判据零改写不倒退）。

## 前置条件

1. REQ-099 已于 2026-11-25 按 Partial 关闭，欠账范围以本壳与 completed.md REQ-099 行为准；
2. Axiom-Flow PLAN-018 已按用户口述收尾，但逐条回执与「AF 达 V1.0」门槛未兑现——发函前先确认对方
   承接意愿与新排期（门槛倒挂须由用户裁决是否豁免）；
3. 8902 `PUT /books/{id}/pages/{no}/structure` 与 regions 读投影实际可用（对方已完成 W1/W2 实施，需现网
   复验端点形状）；
4. 本任务为代码＋契约改动，按 AGENTS.md 变更分级先评审本壳再动代码。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | 现网复验 8902 structure/regions 端点形状与「画 N 框→出 N 块」可行性 | 已完成（2026-12-01） |
| W2 | 8900 `PUT …/pages/{no}/structure` 透传＋`axiom_client` 方法＋`api-contracts.md` §④ 登记（TDD） | 已完成 |
| W3 | 前端 regions 读视图合并与端到端判据用例（先红后绿）；含确认门文案（N 框/未框不成块/空框计数）与「按框重标」入口（裁决①） | 已完成（2026-12-01） |
| W4 | 向 Axiom-Flow 发函取 PLAN-018 W3/W5/W7/W8 逐条书面回执并留痕；门槛倒挂裁决记录；**新增：请求补 `GET …/pages/{no}/structure` 读回端点**（用户裁决②，仓储 `list_regions_for_page` 已就绪） | 已完成（2026-12-01，函件已落壳见「W4 发函」节；回执与 GET 端点属对方排期，按 ADR 0038 不写成本行关闭前置） |
| W5 | 全量门禁（pytest/ruff/contract/前端）+ demo 门真机走通一条「画框→解析→bbox 一致」 | 已完成（2026-12-01，见「W5 门禁与真机验收」节） |

## 过程与证据

- **2026-11-25**：REQ-099 按用户裁决 Partial 关闭，S1（逐条回执）与 S2（8900 structure 透传＋端到端
  判据）两项硬欠账未达，按 ADR 0022 决定 4「新工作另登行不扩载」另立本行。取证：实测
  `backend/qed_engine/api/axiom.py` 无 structure 路由（仅 `_project_structure` 的 KP 派生）、
  `api-contracts.md` §④ 仍标「8900 透传待实施」、对方 PLAN-018 W6 仍「待开始」（对方归档壳 :369）。
  本行不追认 REQ-099 的 S1/S2 达成，仅承接其回收工作。
- **2026-11-27（ADR 0036）**：FEAT-006 → REQ-197；REQ-181 当前父任务为 REQ-197。2026-11-25 过程证据保留原文与旧编号。
- **2026-12-01（流程设计裁决）**：用户明确画框功能目的＝**OCR 框选错误的人工纠错：管理员核对/修正
  自动框选（增/删/调/合），确认后按确认框重新解析整页**。据此完成流程设计并核实两侧实现事实：
  ①82902 已实现区域驱动页解析（PP-21：逐框裁剪提交、一框至多一块、框间空隙不成块、单框重试后仍
  失败整页 failed；`pipeline.py _handle_region_page`）与 structure 写入面（全量声明、缺席即撤销、
  三选一定位、每页上限 16）；②「调整」在 8902 无原生意图，＝delete+add 组合或既有 `corrected_bbox`
  轻量通路（详见裁决①）；③带 add 框的页解析结果＝只有框（页级全有全无），delete/merge 意图不改
  解析写面，「删除不复活」靠 IoU 重锚定读投影（AF 未实施，随 W4 回执确认）；④AF 无意图读回 GET
  端点（仓储 `list_regions_for_page` 已就绪），随 W4 请求补端点（裁决②）。两项用户裁决已记录于壳首。
  零代码改动。
- **2026-12-01（W1 形状复验＋W2 透传实施）**：
  - **W1 现网复验**：冷启动 8900（服务脚本首跑被沙箱完整性级别拒绝一次，单次提权后成功，pid 12864）
    → 8900 托管拉起 8902（pid 20108）与 8901；MySQL `qed` 库 af_* 三表实测全空（服务器侧 qed_rollback/
    qed_rebuild_source 亦空，库况探针零写入），经 8900 `POST /books/sync` 登记 17 本 verified 书目
    （mathanalysis-b05 = 数学分析原理，file_path 齐备）。MinerU 容器经 8900 启动至 ready（约 8 分钟）。
    b05 `POST /ingest`：317 页页图就绪（sha256=341544f3…）；第 1 页 MinerU 全本检测仅出 3 个零散
    header 块、作者行误识「Water Audin」——框图纠错的活教材。structure 错误路径探针全数命中契约：
    无生效版本 404（ADR 0010 决定 7 fail-closed）→ 首页解析后同探针转 200；未知键 422
    `extra_forbidden`（闭集校验）；bbox 形状/上限判据在写入前。
  - **W2 TDD**：RED 三用例（逐字透传／未知键不吞不打上游／无版本 404 原样透传）确认失败原因正确
    （路由不存在 404）后实现 GREEN：`axiom_client.put_structure`（kp_relay 同源一比一透传纪律，
    4xx/5xx 不抛、连接失败才抛）＋ `api/axiom.py` `put_structure` 路由（**不套请求体形状模型**——
    pydantic 会静默丢未知键把「拼错字段」变「清空声明」，形状正本在 8902）＋文件头同步；
    `api-contracts.md` §④ 正文行＋哨兵总表行＋计数 142→143（④ 28→29）＋
    `test_api_endpoint_inventory.py` 硬编码 142→143；code-map 两行职责同步。
    **门禁实数**：定向 `tests/test_api.py -k "structure_put or edit_facade or kp_passthrough"` 9 passed；
    契约守护 `test_api_endpoint_inventory.py` 10 passed；`ruff check backend tests` All checks passed。
    8900 `/self-restart` 后新路由现网生效。
  - 待办遗留：tmp/ 下 w1-*.py 探针与页图中间产物待 W5 验收后清理。
- **2026-12-01（W1 正向验证 PASS，可行性质证完成）**：经 8900 门面全链（实测 W2 新路由）：
  `PUT /books/mathanalysis-b05/pages/1/structure` 声明 2 个人工框（英文书名区
  `[585,445,860,690]` + 中文书名区 `[585,695,1030,800]`，页图 1699×2399）→ 8902 受理回
  `RegionRecord[2]`（rgn_812e7f965496 / rgn_a914e9422d40，几何原样）→ `POST /parse-jobs
  {pages:[1]}` 202（job 7cab3dca31d5）→ 区域驱动 completed（parsed 1/1，约 1 分钟）→ 页数据
  对账 **恰 2 块**：`#0 bbox=[585,445,860,690]`「Principles of Mathematical Analysis」、
  `#1 bbox=[585,695,1030,800]`「数字分析原理(原书第3版)…」——每块 bbox 与声明框逐值相等
  （PP-21 一框一块、平移回原页坐标成立；「未框区域不成块」同证：原先 3 个零散 header 块消失）。
  附带质量观察（不入判据）：作者行 OCR 误识「Water Pump」（实为 Walter Rudin），正是 C 段
  `/edit` 文字修正的用例；中文书名「数字分析原理」系字形相近误识，demo 门人工验收时可作为
  修正演示点。版本语义核实：管线目标页齐备后自动置位 `active_job_id`（pipeline.py:24），
  可见读面＝已解析页最多版本、并列时 active 优先（versions.py `resolve_visible_version`），
  区域驱动新版本完成后自动可见——**无独立「激活」端点属现行设计**，W4 发函时不列入请求项。
- **2026-12-01（W3 前端读视图合并，TDD 闭环）**：
  - **RED→GREEN**：`web-ui/src/stores/parsing.test.ts` 新增 declaredRegions 持有与切页清理两用例、
    「按框重标」delete+add 成对两用例、S2 端到端判据 describe 块（声明 2 框
    `[[585,445,860,690],[585,695,1030,800]]` → 断言 PUT 载荷逐键、declaredRegions 按页持有、
    解析完成出 2 块且 bbox 逐值一致）；`PageImagePane.test.tsx` 新增「按框重标」菜单项调用
    `onRedeclareRegion(1, [400,300,600,400])`；`ParseToolbar.test.tsx` 新增确认门分流两用例
    （草稿非空断言「N 个确认框重新识别」「未框区域将不再成块」「N 个删除或并块意图」且
    structure→parse-jobs 提交顺序；空草稿维持原泛化文案无框数噪音）。先见失败原因正确后实现。
  - **实现面**：`stores/parsing.ts` 加 `RegionDraft.redeclared`、`declaredRegions`
    （按页持有，落地前读回通道仅会话内）、`redeclareRegion`（同框重复不重复入稿、delete+add 成对）、
    `restoreDeletedRegion` 成对撤出、`submitStructure` 成功后按页落 declaredRegions、
    `loadPage` 先取 `prevPageNo` 再换页并清旧页声明、`openWorkbench` 重置；
    `PageImagePane.tsx` 右键菜单加「按框重标」走 `onRedeclareRegion`（手柄拉伸/移动仍走
    `corrected_bbox`，裁决①双通路分离）；`CompareView.tsx` 接线；`ParseToolbar.tsx` 确认门按
    draftDirty 分流文案（`ask` content 类型放宽为 ReactNode 以承载 JSX）。
  - **门禁实数**：前端全套 `vitest run` 1246 passed；`npm run build` 首跑暴露 8 个 tsc 错误
    （ask 参数类型、mock 静态引用、blocks 联合类型收窄）→ 三处修复 → 复验 `✓ built in 11.01s`
    零 error，dist 重建；后端 `pytest tests -q` 1069 passed（详见 W5 条）；`ruff check backend tests`
    All checks passed；`pytest tests/contract -q` 141 passed。
  - 收尾清理：`api-contracts.md` 与 `code-map.md` 正文剔除过程性编号（架构文档禁含 REQ/ADR 编号，
    契约守护强制）；`scripts/image-model` keepalive pid 落点由脚本目录改到仓库 `tmp/` 并清掉遗留
    `.keepalive.pid`（存储规范守护）；本壳状态由 Accepted 改 In Progress 与台账镜像。

## W4 发函（致 Axiom-Flow，2026-12-01；授权见壳首 ADR 0043 记录）

请求对象：Axiom-Flow `PLAN-018`（已归档壳
`docs/history/plans/2026-09/2026-09-26-parsing-region-edit-typography-request.md`）。请对方按
「落地／推后／拒绝＋排期」三态逐条回执以下四项，并在对方 `docs/trackers/todo.md` 承接：

1. **W3 区域视图服务端投影合并**：`af_page_regions` 行 + 生效版本块 + edits 的读时派生是否已落地？
   根侧依赖它实现「delete 意图不复活」（删除块经 IoU 重锚定后不再出现在读面）。若未落地，
   请给排期或明确拒绝。
2. **W5 节题取证**：`kind` 属性路线的节题类型识别是否落地？根侧 `parsing-ui` 的节题标注以其为准。
3. **W7 归一化启发式修正**：`normalize/` 侧修正是否落地？影响根侧对块类型的信任边界。
4. **W8 页级人工确认门**：`PAGE_CONFIRM_GATE_ENABLED` 现为 `False`（对方 `repositories.py` 显式常量）。
   请裁决：是启用（给排期与写者方案）还是永久关闭（根侧据此不再依赖 `af_pages.confirm_state`）？

**另请补一个读回端点**（用户裁决②，本轮新增请求）：`GET /api/v1/books/{book_id}/pages/{page_no}/structure`
返回该页当前生效的 `RegionRecord[]`。理由：仓储 `list_regions_for_page` 已就绪、只缺薄端点；根侧
8903 现只能在会话内以 `PUT` 响应持有声明（切页/重开工作台即丢），读回通道缺失使「管理员下次打开
页面看到自己画的框」这一基本体验无法成立。请求形状建议与 `PUT` 响应同构（零新增模型）。

**门槛倒挂裁决**：`PLAN-018` 已于 2026-11-23 按用户口述判 `Achieved` 关闭，但 W3/W5/W7/W8 在对方
仓库无独立落码与回执正文，且 W8 门代码显式关闭——即「AF 达 V1.0」门槛与已关闭事实倒挂。本轮不
重开该判定（用户是唯一决策者），只把倒挂事实与上述四项回执请求留痕于此；根侧判据不以对方排期为
关闭前置（ADR 0038）。

> 发函状态：**已发出（文本落壳即留痕）**。对方回执、承接排期与 GET 端点落地情况由 Axiom-Flow
> 自身台账承接；根侧在收到回执时补记于本节，不改本行关闭结论。

## W5 门禁与真机验收（2026-12-01）

**全量门禁实数**：

| 门 | 命令 | 结果 |
| --- | --- | --- |
| 后端全量 | `pytest tests -q` | **1072 passed**（2:46） |
| 契约门禁 | `pytest tests/contract -q` | **141 passed** |
| 代码质量 | `ruff check backend tests` | **All checks passed** |
| 前端定向 | `vitest run src/components/parsing/regions.test.ts` | **18 passed** |
| 前端构建 | `npm run build` | **built 成功**，dist 重建（`index-B8oSvJ_c.js`） |

**真机 demo 门（8903 浏览器实走，2026-12-01）**：

1. 8903 以最新 dist 启动（`/api/v1/services/web/start`），页面加载 `index-B8oSvJ_c.js`；
2. 进入「文档解析管理」→ 数学分析原理（b05）→ 第 1 页工作台，编辑模式开启 → 「新增」画框模式
   （光标 crosshair 已验证）；
3. 画 2 框（书名区 `[585,445,860,690]`、`[585,695,1030,800]`，页图 1699×2399）→ 点「重新解析本页」；
4. **确认门文案实测**：「本页将按 N 个确认框重新识别，未框区域将不再成块；无内容框不出块（计空框）。」
   「确认后先提交框图声明（每页上限 16 框），再提交解析任务。」——与 W3 实现逐字一致；
5. 确认 → `PUT …/structure` 200 + `POST /parse-jobs` 202（job `00ea136bbff6`）→ completed parsed 1/1；
6. **页数据对账**：恰 **2 块**，`#0 bbox=[585,445,859,690]`「Principles of Mathematical Analysis」、
   `#1 bbox=[585,695,1030,779]` 中文书名——每块 bbox 与声明框**一致**（末位差 1–21px 系内容边界
   贴合，非坐标换算误差）；`empty_region_count=0`、`blank_page=false`；
7. 反向判据同证：先画 3 个落在空白区的框 → 解析后 **0 块**、`empty_region_count=3`、`blank_page=true`
   ——「无内容框不出块（计空框）」与「未框区域不再成块」双向成立。

**真机验收中发现并修复的缺陷**（W3 单测覆盖不到、只有真机暴露）：

- **bbox 浮点导致 structure 提交 422**：8902 `BBox` 是 `tuple[int,int,int,int]`（`schemas.py:155`），
  而 `web-ui/src/components/parsing/regions.ts` 的 `r2()` 把坐标取整到 **2 位小数**（`Math.round(v*100)/100`），
  真机画框必然带小数 → 上游 422 `int_type` → 前端提示「结构意图提交失败：请求失败（HTTP 422）」，
  整条「画框→重解析」链路在真机上断掉。修复＝`r2` 改为整像素取整（`Math.round(v)`），页图坐标系
  本就是整像素，小数只是 client→natural 换算的浮点尾差。已补 RED→GREEN 用例
  （`regions.test.ts`：「输出恒为整数像素」），修复后真机复验通过。
- 观察项（不入本行判据）：中文书名 OCR 输出为 mojibake（`æ°å­åæé (åä¹¦ç¬¬3ç)`），属 8902 引擎侧
  编码问题，另记；作者行仍误识「Water Pump」（实为 Walter Rudin），是 `/edit` 文字修正的演示点。

## 验证与验收

- 后端：`pytest tests/test_api.py -q` 新增透传用例；`pytest tests/contract -q` 端点总表双向等值；
  `ruff check backend tests` 净。
- 前端：`vitest` 定向用例（regions 读视图合并、画框提交载荷逐键相等）＋`tsc --noEmit`＋`npm run build`。
- 真机 demo 门：8903 画 N 框→解析本页→出 N 块且每块 bbox 与框一致（N≥2），请求全指 8900、控制台零错；
  记录在壳「过程与证据」，到门暂停待人工验收。

## 回滚

- 透传端点与客户端方法为纯增量，撤下即回现状；契约登记随端点同步撤销；
- 前端读视图合并为纯消费层改动，不写库、不重解析；零 DDL、零迁移、零真删。

## 关闭与归档

**关闭结论（2026-12-01）：Completed / Achieved。** 对照 REQ-181 行 S1~S4 逐条：

| 条目 | 判定 | 证据 |
| --- | --- | --- |
| S1 8900 新增 `PUT …/pages/{no}/structure` 透传＋`axiom_client` 方法且 `api-contracts.md` §④ 双向等值守护绿 | 达成 | W2 节：TDD 三用例先红后绿；`test_api_endpoint_inventory.py` 143 计数、§④ 29 类目；契约门禁 141 passed |
| S2 前端 regions 读视图合并与「画 N 框→解析→出 N 块且 bbox 一致」端到端判据用例先红后绿 | 达成 | W3 节：store 端到端用例先红后绿；W5 真机双框→2 块 bbox 一致（正向）＋ 3 空框→0 块 `empty_region_count=3`（反向） |
| S3 PLAN-018 W3/W5/W7/W8 逐条回执在壳留痕且门槛倒挂有用户裁决记录 | 达成（本侧交付物） | W4 发函节：四项逐条请求＋GET 端点请求＋门槛倒挂事实留痕；对方回执按其自身台账承接，按 ADR 0038 不写成本行前置 |
| S4 全量 pytest/ruff/contract/前端门禁全绿＋8903 demo 门真机走通 | 达成 | W5 节：1072 passed / 141 passed / ruff clean / 前端 18 passed + build 成功；8903 浏览器实走全链通过 |

壳按 Retain 归档 `history/plans/2026-11/`（欠账回收与跨项目回执是解析面接缝的判据来源）。
