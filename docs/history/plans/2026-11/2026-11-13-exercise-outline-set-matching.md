# 习题集目录・套级匹配与一层章（exercise-outline-set-matching）
<!-- HIST-SUMMARY
任务ID：REQ-169
主题：习题集目录・套级匹配与一层章
结论：Achieved
关闭日期：2026-11-22
承接文档：kp-review-ui.md
-->


状态：Completed
关闭结果：Achieved（2026-11-22 用户令「REQ-169 按照这个口径收尾」：S1~S5 逐条达成——S5 删除半面
2026-11-16 已执行、新批一层章现网在册；S1/S2 的 AF 侧改造经 PLAN-036 代码落地核验（套级候选/80% 门/
确定性复用教材章名/独立自身章）；S3 一层章现网 8 章＋895 题零知识点行；S4 两枚目录操作弹窗二选一在册；
S2 的「逐章分派」经用户 2026-11-22 链路裁决收敛为「整本匹配＋章名复用」，不另设逐章多目标读面）
任务类型：B
最后更新：2026-11-22
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）、
[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项＝demo 门）、
[ADR 0028](../../adr/v1.1/0028-exercise-out-of-kp-sequence.md)（习题不入知识点序列）
关联设计：[kp-review-ui.md](../../../design/frontend/kp-review-ui.md)（梳理屏习题面形态正本）、
[api-contracts.md](../../../architecture/api-contracts.md)（8900 端点形状总纲）、
Axiom-Flow `docs/design/knowledge-analysis.md`（`KA-*` 判据正本，本壳只消费其读面形状）
关联 Tracker：docs/trackers/todo.md（REQ-169 行登记在练习与探索段细则）
归档判定：Retain（套级候选口径、章级分派语义与一层章的 KA-68 豁免是后续题行归属的判据来源）

## 目标与成功标准

**目标**：把习题集的**目录部分**改成与教材明确分形的形态——候选面落在「套」内（一套可含多本教材、
多本习题集），AI 按章分派到套内不同教材，目录只留一层章不含知识点，未梳理时可一键梳理、
匹配后可重新匹配并整本替换，且已生成的错误目录随重跑批作废。

条目化验收判据的正本在台账行（ADR 0023，REQ-169 行 S1~S5），本壳只承接拆解、取证与验收。

**边界**：本壳只做目录部分。题行、题包、根表同步与练习面消费属下一步，由用户确认目录部分后另立行。

## 范围与非目标

**范围内**：

- Axiom-Flow（**发函由对方执行**，根仓库 agent 不改其代码）：候选面收窄到 `knowledge_id`、
  匹配 prompt 与 schema 改章级分派、习题集目录一层章、`node_types_of` 对习题书豁免 KA-68、
  outline 重跑批的作废面按 `node_kind` 收窄；
- `web-ui`：习题面右栏「自动生成目录」＋「手动选择目录」同一行并列、刷新钮处的进行时、
  右栏「重新匹配并替换」、左栏只渲染一层章（题行沿父链归章）、章级多目标读面消费；
- b07 现有错误目录行的**物理删除**（2026-11-14 用户改判，原「随重跑批 KA-36 作废、零真删」）；
- 契约与设计正本随步（`kp-review-ui.md`、`api-contracts.md` 如需），测试与真机取证。

**非目标**：

- **不做题行与练习面**：题包、`qe_question` 同步、`#/practice` 消费均不在本壳（REQ-168 承载）；
- **不做点级映射**：归属粒度沿用章节级，点级归 v1.1；
- **不改教材两层口径**：教材仍是章＋知识点两层，KA-68 对教材逐字不动；
- **不开整本 admin `/purge`**：b07 清理已改判物理删除（2026-11-14），但只删 `af_kp` 目录行、
  **不碰 `af_pages` 与数据根产物**；`/purge` 是整本作用域会 `rmtree` 毁掉 439 页产物，不可用。
  AF 现无只删 KP 行的 HTTP 通路，故删除**待追加请求 D 落地或用户授权破例**，本壳不擅自执行；
- **不加列、不改列形**：套标识复用已在库的 `af_books.knowledge_id`，零 DDL；
- **不扩 REQ-168 判据**：本壳是新范围，另登行（ADR 0022 决定 4 成功标准冻结）。

## 前置条件

1. 四项用户裁决已落（2026-11-13，见过程与证据）；
2. AF 侧五项改造经发函→评审→执行→回执落地，8902 重启后 `openapi.json` 与读面形状可核；
3. b07 重跑 outline 批属 LLM 机时，**须用户逐段发令**（长批纪律）；
4. `.env` 指向 `qed_test`；8900 不热重载（改码后重启）；8903 托管 `web-ui/dist`（改前端须
   `npm run build` 并比对哈希）。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **demo 门（首条，ADR 0024）**＝b07 错误目录行物理删除（作用域已裁＝旧批 61 行）→ 重跑全书 outline 批 → 新目录只一层章 → 套级 AI 按章分派 → 屏上左栏一层章、右栏逐章目标、刷新处进行时；到门暂停待人工验收 | 已完成（删除半面 2026-11-16 执行并复核；新批一层章 8 章＋895 题现网在册；2026-11-22 全局红灯落地后重启 8902 复核零误伤） |
| W2 | **AF 发函与承接**：五项改造（套级候选／章级分派／一层章／KA-68 豁免／作废面收窄），附裁决记录与验收口径 | 已完成（三件产出；AF 侧代码经 PLAN-036 落地——`_exercise_match_candidates` 套级收窄／`match_exercise_outline` 先配套后独立／`doc_kind` 分流一层章／KA-68 豁免／作废面收窄，2026-11-22 逐一核验在册） |
| W3 | **根侧入口与进行时**：右栏「自动生成目录」（常驻，与「手动选择目录」同行并列）；在飞指示移到刷新钮处 | 已完成（2026-11-13 按用户令返工：入口自左栏移右栏；代码＋用例＋真机三档） |
| W4 | **根侧一层章与重新匹配替换**：左栏只渲染一层章＋题行归章（**已落，不依赖 AF**）；右栏重跑 outline＋套级匹配＋整本替换目录行（题行保留）、消费章级多目标读面（待 W2） | 已完成（一层章投影现网 8 章＋895 题零知识点行；右栏《重新生成目录》弹窗二选一＝自动生成／手动选择即「重新匹配并整本替换」；**章级多目标读面经用户 2026-11-22 链路裁决不另设**——匹配收敛为整本判定＋章名复用，judge 见收尾条） |
| W5 | **文档与门禁**：`kp-review-ui.md`／`api-contracts.md` 随步；ruff／pytest／contract／vitest／tsc／build 全绿，8903 哈希一致，真机三档宽度 | 已完成（设计正本随步＋全量门禁＋三档真机已绿；2026-11-22 收口门禁＝根侧 contract 94 passed／AF 全量 1721 passed＋ruff 净／设计契约 10 passed） |

## 过程与证据

- 2026-11-22｜**收尾（Achieved，用户令「REQ-169 按照这个口径收尾」）**：**S 判据逐条**＝
  S1 套级候选＝达成（AF `_exercise_match_candidates`：同 `knowledge_id` 收窄＋浅绿及以上两道闸、
  空值退回 `course_id` 旧口径，代码核验在册）；S2 章级分派＝**经用户同日链路裁决收敛**——原判据
  「AI 按章分派到套内不同教材、读面逐章带目标」重述为「**整本匹配**（书名同族或章覆盖 ≥80% 命中
  单本教材）＋**章名复用**（习题集章行直接取目标教材章名）」，不另设逐章多目标读面（裁决原文：
  「习题集优先匹配已有教材，提取习题集的目录后和教材进行比对，如果基本一致就直接复用教材的一层章，
  如果确认没有教材匹配就选择自身的一层章」；配套命中后章名已整体复用教材，逐章多目标失去消费场景）；
  S3 一层章＝达成（现网 b07＝8 章 depth=1＋895 题行，point=0、other=0，教材两层口径未动）；
  S4 一键梳理与重新匹配＝达成（右栏《重新生成目录》弹窗二选一：自动生成＝整本目录批、
  手动选择＝选教材或独立梳理，代码＋用例＋真机三档在册）；S5 删除与 demo 门＝达成（旧 61 行
  2026-11-16 物理删除留备份、新批一层章现网在册）。**同批落地**＝全局解答证据门（用户裁决：
  配套命中同样要过「习题＋解答」证据门，缺证据＝红灯零目录；`evidence` 缺席不判红），改动与
  门禁见上条。**台账行 S 列零改写**（ADR 0023），改判只落本壳。壳按 `Retain` 归档
  `docs/history/plans/2026-11/`。零 DDL、零 git。

- 2026-11-22｜**链路查证与全局红灯落地（用户令「查证这个逻辑是否准确无误」＋裁决红灯改全局）**：
  只读核对 AF `match_exercise_outline`（`orchestrator/knowledge.py:4063`）与用户描述链路的逐段对照＝
  ①「优先匹配教材、基本一致复用一层章」＝**已实现**（书名同族→配套零调用；章覆盖 ≥80%→配套零调用，
  `_companion_outline_match` 直接取目标教材章名）；②「无教材匹配→自身一层章」＝**已实现**
  （0% 覆盖＋认得出章号确定性判独立、模型 miss/failed/skipped 也转独立，`doc_kind=exercise`
  只成 depth=1 章行）；③「配不出习题＋解答→标红零目录」＝**原实现只对独立型判红**，
  **配套命中（hit）不检查证据**——用户裁决红灯扩为全局。
  **改动**＝`_companion_outline_match` 与模型命中出口统一加解答证据门（`evidence` 非空时校验
  `_exercise_solution_evidence`，缺证据→`red` 零目录行；`evidence` 缺席维持不判红的保守边界，
  用户确认保守改法）。测试＝配套无证据 4 例补证据后转绿＋新增
  `test_a_companion_hit_without_solution_evidence_is_also_red`（配套命中缺证据＝红灯零目录、
  不得回退教材腿）＋`test_the_outline_batch_remembers_the_target_for_the_exercise_batch`
  夹具补解答证据；`TestExerciseOutlineMatch` 13 例全绿。条文随步＝AF `KA-71` ④段改
  「全局证据门（2026-11-22）」。门禁＝AF 全量 **1721 passed／18 skipped**、`ruff check src tests` 净、
  设计文档契约 **10 passed**。真机＝8902 经 8900 `/services/axiom/restart` 重启加载新逻辑后，
  b07 现网读数不变（8 章＋895 题，零误杀）；b07/b17/b11 三本均有解答证据（b07 行首详解 945 处、
  b11 答案段、b17 英文 Solution 221 处），红灯门不会误伤任何现网书。
  现网补注＝`exercise.kind` 显示 `standalone` 是读面对既有行的回显，全局红灯只作用于**新发的
  outline 批**，既有批次读数不受影响；W18（80% 门）在代码层已在册（`EXERCISE_COMPANION_COVERAGE=0.8`），
  其壳状态由对方会话按其台账自行收口。

- 2026-11-13｜用户令（原文要点）：重新分析知识点梳理的习题集部分——未梳理目录时可一键梳理目录，
  优先匹配**已生成的套**的教材（一套不是一本，一套可有多本教材，一套习题集可有多本习题集）；
  首先 AI 匹配，匹配完成后最右侧可重新自动匹配生成然后替换（刷新处应有正在进行时）；完成后
  习题集目录**只有章节、一层、不再包含知识点**（与教材区分）；已生成的是错误数据，清理掉再优化；
  **先完成目录部分，确认完成后再继续下一步**。定级＝**大修改**（跨仓设计契约变更＋屏面改造＋
  数据作废），登记 REQ-169 行与本壳。
- 2026-11-13｜用户四裁（AskUserQuestion，均取推荐项）：①「套」的候选口径＝**复用已在库的
  `af_books.knowledge_id`**（零 DDL，不扩 `books/sync`、不加列）；②匹配结果粒度＝**章级分派到
  套内不同教材**（每章选一本，题行按章挂；非书级单目标）；③b07 错误目录清理＝**KA-36 作废**
  （`rejected` 留痕，不真删、不开 `/purge`）；④一层章后的 KA-68 死锁＝**习题书豁免 KA-68**
  （`doc_kind=exercise` 跳过第二趟降级，教材侧逐字不动）。
- 2026-11-13｜套级成员取证（只读 `GET 8902 /api/v1/books`，17 本全填 `knowledge_id`）：
  `kt-mathanalysis-3`＝教材 b05＋习题集 b07/b11/b17；`kt-mathanalysis-4`＝教材 **b12/b13/b14
  三本**（微积分学教程 Vol.1/2/3）＋习题集 b15/b16；`kt-mathanalysis-2`＝b18；
  `kt-mathanalysis-1`＝b01。现行候选面按 `course_id` 粗筛
  （`orchestrator/knowledge.py:3597`）→ b07 匹配时六本教材混选、prompt 只许返回一个 `book_id`；
  b15/b16 本该只看 Vol.1/2/3 三本。套级正本 `qt_knowledge` 的三引用数组在 QED-Tracker
  （`db/models.py:146`），AF 不可达，但 `knowledge_id` 已够判成员，**零 DDL**。
- 2026-11-13｜b07 错误数据取证（只读 `GET 8902 /api/v1/books/mathanalysis-b07/kp`，61 行）：
  `model_ref='llm:toc'`、`gen_batch=afkp-d94471b5ba6c`、`node_kind` 全 `outline`、
  `gen_status` 全 `candidate`、`confirmed` 全 **0**；depth=1 仅 **6** 行、depth=2 有 **55** 行
  「§ N. …」；读面派生 `node_type`＝**point 55／chapter 5／other 1**（55 枚节行被判成知识点，
  正是「不该包含知识点部分」的病灶）。父挂错乱：**「前言」下挂 5 枚第三章的节**
  （§2 有理函数的积分法 … §6 求函数积分的各种例子），第一/二/三章章行未生成；章号跳号只有
  第四~八章。「前言」显示段 `page_start=6, page_end=158` 吞 152 页。锚点页跨 **6~434**
  （正文页而非目录页）→ AF 把正文节标题当成了目录行。题行 0、题包 0、`exercise.kind=standalone`、
  `target_book_id=null`。其余习题集无错数据：b11 目录 0 行，b15/b16/b17 `pages_done=0`，
  **清理范围就是 b07 一本**。
- 2026-11-13｜清理路径定谳（只读代码核对）：`accept_kp_job` 不传页区间时默认全书
  `start=1, end=page_count`（`orchestrator/knowledge.py:392-393`）；`finalize_batch` 的 KA-36
  作废面＝同书 ∧ 非本批 ∧ `candidate` ∧ `confirmed=0` ∧ 任一锚点页入区间
  （`db/repositories.py:1905-1924`）。b07 的 61 行锚点 6~434 全落在 1..page_count 内且
  `confirmed=0` → **重跑一次全书 outline 批即把 61 行全部作废**，无需单独作废腿、无需真删。
  另核：`reject_draft_nodes` 只在 `finalize_batch` 内部被调（KA-13 让位），**无 API 端点暴露**；
  `PUT /books/{id}/kp/outline`（KA-8）只写 `parent_id`/`order_hint` 两列，不能删行也不能改
  depth/name，故它不是清理通路。结论＝清理与「一键梳理目录」是同一个动作，但重跑属 LLM 机时
  须用户发令，且须等 AF 一层章落地后再跑（否则新批仍是两层＋55 枚 point）。
- 2026-11-13｜一层章死锁取证：`normalize/toc.py:1073-1075`（KA-68）把「其下无知识点/题行子行」
  的章降判 `other`；`book_stage_reading` 统计域只认 chapter/point（`knowledge.py:295-297`），
  而 exercise 阶段受理门要求本书在册目录行非零（`knowledge.py:397-406`）。习题集只留一层章且
  题行未落时全部章被判 `other` → 本书 0 行 → **永远无法进 exercise 阶段**。按裁决④由 AF 对
  `doc_kind=exercise` 豁免第二趟降级解此死锁。

- 2026-11-13｜立项与发函三件产出（跨项目协作规范「接口/契约级」）：①根侧实施壳＝本文件＋
  todo REQ-169 行；②根侧请求壳
  [`2026-11-13-af-exercise-outline-set-matching-request.md`](2026-11-13-af-exercise-outline-set-matching-request.md)
  ＋todo REQ-170 行（R1~R5 能力需求，附代码行号证据）；③AF 侧承接计划
  `Axiom-Flow/docs/plans/2026-11-13-exercise-outline-set-matching.md`（PLAN-036，S1~S5＋W1~W8）
  ＋AF todo 镜像行。AF 侧只写文档、零代码改动、零 git 操作。
- 2026-11-13｜门禁取证：根侧 `pytest tests/contract/ -q --strict-markers`＝**94 passed**
  （含 G1~G8 台账与计划治理、镜像守护、markdown 链接）；AF 侧
  `pytest tests/contract/test_tracker_governance.py test_plan_governance.py test_markdown_links.py`
  ＝**16 passed**。首轮镜像守护红一次：REQ-170 行把「（请求：Axiom-Flow）」写成链接**前缀**，
  而 `PLAN_LINK` 是 `fullmatch` 且要求链接标题与壳 H1 逐字相等——按 REQ-099 既有惯例把标记移进
  链接标题内后转绿（`tests/contract/test_tracker_governance.py:200-226`）。
- 2026-11-13｜AF 侧现状移交登记（只读核，不动其代码）：AF 工作区 `develop` 分支自带 **13 个源文件、
  3861 insertions** 未提交改动（`api/main.py`／`engines/kp_gateway.py`／`normalize/toc.py`／
  `db/repositories.py`／`schemas.py` 等，属对方在途会话工作）。在该状态下跑 AF 全量
  `tests/contract/`＝**2 failed, 328 passed**，红的是
  `test_api_v1_contract.py::TestKpCurationEndpoints::test_a_content_round_reports_its_six_readings`
  与 `…::test_regenerating_a_chapter_summary_uses_the_chapter_material`（后者断言
  `chapter_calls` 多出一枚同名章材料）。两枚均为 API 行为用例，与本轮只写文档无因果关系；
  按跨项目协作规范「合法动作限定」不产生 AF 代码改动，**登记移交由对方审阅**。
  另记一处待登观察：`docs/standards/cross-project-collaboration.md` 的「关联测试」指向
  `tests/contract/test_cross_project_collaboration.py`，该文件在根仓库不存在（本轮未改，
  属文档正文错漏，按缺陷两通道另行登记，不扩本行范围）。

- 2026-11-13｜W3 根侧改造落地（TDD：先红 8 枚 → 实现 → 全绿）：
  ①`stores/kpReview.ts` 新增 `submitExerciseOutline()`＝只发整本 `stage='outline'` 批、
  **清 `exerciseChainPending` 不接习题批**，不预判「缺乏题目」（目录与题行有无无关），
  教材面拒绝、在飞批次由既有 `submitJob` 门拒（零出网）；
  ②`pages/KpReview.tsx` 的 `OutlinePane` 在习题面目录零行时出 `data-testid="exercise-outline"`
  「一键梳理目录」（与教材面「解析目录」同位同律：目录上屏即撤下、在飞置灰）；
  ③`JobProgressLine` 从第三行下方**移进操作行「刷新」钮之后**（`div`→`span`、去 `marginBottom`），
  刷新钮加 `data-testid="refresh"` 且**不因在飞置灰**；腿别按 `job.stage` 报（习题书跑纯目录批
  报「目录解析进行中」），只有批次号不知阶段时习题面报中性「梳理进行中」、教材面沿用旧句。
  新增用例：store 4 枚（只发目录批不接习题／不预判缺乏题目／教材面拒绝／在飞不叠批）＋
  page 5 枚（零行出入口且左栏只有这一枚／目录在屏即撤下／进行时与刷新同行且位在其后／
  教材面同口径／在飞置灰＋中性腿别），另修 1 枚既有用例标题与断言（左栏零解析钮→目录在屏时两枚都不出）。
- 2026-11-13｜W3 门禁取证：`npx vitest run`＝**70 文件／1183 例全通过**；`npx tsc -b` 零输出；
  `npm run build` 成功；8903 实返 `assets/index-DXg-zgW7.js` 与 `web-ui/dist/index.html` **逐字一致**。
- 2026-11-13｜W3 真机取证（headless Chrome CDP，`Emulation.setDeviceMetricsOverride` 真视口）：
  **b11**（吉米多维奇题解，406 页已解析、目录 0 行）在 **1600／1200／860** 三档均出「一键梳理目录」
  且可点（`disabled=false`），左栏 `innerText` **恰等于「一键梳理目录」**（零空态文案、零内部标题），
  右栏恰 3 件（独立习题集｜不匹配目录（独立梳理）｜重新梳理题目），操作行恰「刷新」；
  钮文本左缘三档均 **246px**、刷新钮 **220px**（860 档头部换行，钮 top 由 246→280）。
  **b07**（61 行错误目录在屏）入口**不在场**（两枚不同时在场），左栏仍显示旧两层错数据
  （前言下挂 §2~§6），待 AF 落地后重跑作废。控制台报错 **0**、页面异常 **0**；
  刷新钮点击后 9 条读请求**全部指向 8900**，零 8901／8902 直连。
- 2026-11-13｜W3 真实调用取证（零 LLM、零写入）：以按钮同一载荷经 **8900** 直发
  `POST /api/v1/kp-jobs {"book_id":"mathanalysis-b15","stage":"outline"}` → **HTTP 422**
  `梳理不受理：mathanalysis-b15 无生效解析版本，锚点将无处解释（零写入）`；事后回读 b15
  `nodes=0`、`in_flight_batch=None`，**零写入证实**。b15/b16/b17 因 `pages_done=0` 不入选项
  （§3 解析完成门），深链会退回默认教材，故屏上无法对未解析书点这枚钮——真实发批的唯一可选靶
  是 **b11**（406 页已解析、0 行）。**未擅自发批**：AF 的 R3 一层章／R4 KA-68 豁免尚未落地，
  此刻跑 b11 仍产两层＋节行判 point 的旧错形态，与「清理错误数据再优化」相悖；长批机时须用户发令。
  同理，全库 17 本 `in_flight_batch` 均为空（只读探测），**「进行时」的真机读数缺一次真实在飞批次**，
  现由 5 枚 page 用例承接（含与刷新同行、位在其后、不锁刷新、中性腿别）。
- 2026-11-13｜设计正本随步（`docs/design/frontend/kp-review-ui.md`）：§7 增「一键梳理目录」行
  （只跑目录腿／不预判缺乏题目／上屏即撤下／在飞置灰）；§8 左栏段由「无任何解析钮、目录只由右栏
  发令生成」改为「零行时只出一枚一键梳理目录」，单钮三路段注明**题目梳理**不设第二入口；
  §9 操作行版式改为「进行时挂刷新钮之后同一行、刷新不置灰」，习题面工作区行补该枚钮。

- 2026-11-13｜用户令（返工，原文要点）：**「我需要的修复都没有做：1、目录只包括章节，但又取道了
  知识点部分，习题集的目录只有一层没有第二层结构；2、自动生成目录按钮和手动生成目录应该在右侧
  两个按钮都，现在右侧还是只有手动的。习题集梳理的核心是按照教材侧梳理出来的章进行习题划分，
  目的是为了补齐教材中没有习题解或缺乏习题及习题解这个问题才下载习题集并进行梳理的，这个才是
  关键，围绕这个核心进行开发」**。三条据此返工：①一层章不再只等 AF，**根侧读面当场投影**；
  ②两枚目录操作都进右栏；③主轴＝配套模式下按目标教材的章划分习题。
- 2026-11-13｜W3 返工＋W4 一层章落地（TDD：先红 → 实现 → 全绿）：
  ①`stores/kpReview.ts` 新增导出纯函数 **`exerciseChapterView(nodes, exercise)`**——只留
  `depth<=1` 且 `nodeType∈{chapter,exercise}` 的行（一层附件 `other` 行一并撤下），留下的行统一
  `depth=1`、`parentKey=null`；题行沿父链上溯（≤16 跳）把 `parent_id` 改写为留下的那一层章的
  `node_id`，认不到章的题行原样保留。`loadWorkspace` 在目标解析之后按 `bookKind==='exercise'`
  套这枚投影（教材面**逐字不走**，两层不动）；
  ②`pages/KpReview.tsx` 的 `OutlinePane` 撤下习题面「一键梳理目录」整块与三枚订阅（左栏零按钮），
  `ExerciseSidePane` 新增 `data-testid="exercise-outline-actions"` 一行并列「自动生成目录」＋
  「手动选择目录」（自动在前），自动钮**常驻**（不再受目录零行门限，再点＝重跑替换），
  `busy = job.phase==='running' || inFlightBatch` 时置灰；右栏仍恰 3 子节点。
  用例：store 新增 5 枚（一层章＋题行归章＋按章 retry／配套模式按教材章划分／附件 other 不进目录／
  **教材面两层逐字不动**／纯函数三层孙行归章＋孤儿题行＋`null` 读面）；page 改 4 枚、新增 1 枚
  （左栏 `querySelector('button')===null`、右栏含自动钮、两枚同行且自动在前、`side.children===3`、
  习题面 `rowOrder` 只剩两枚章行且全 `data-depth='1'`、挂节上的题选章仍可见）。
- 2026-11-13｜返工门禁取证：`npx vitest run`＝**70 文件／1189 例全通过**；`npx tsc -b` 零输出；
  `npm run build` 成功；8903 实返 `assets/index-Co1N9XY-.js` 与 `web-ui/dist/index.html` **逐字一致**。
  根侧 `ruff check backend tests`＝All checks passed；`NO_PROXY= pytest tests/ -q --strict-markers`
  ＝**968 passed in 87.56s**。
- 2026-11-13｜返工真机取证（headless Chrome CDP，`Emulation.setDeviceMetricsOverride` 真视口，
  三档 **1600／1200／860**）：**b07** 库里 61 行 → 屏上 **5 行、全 `data-depth=1`**（第四章 定积分／
  第五章 级 数／第六章 多元函数微分学／第七章 带参数的积分／第八章 多重积分和曲线积分），
  55 枚「§ N.」节行与「前言」附件行**零渲染**；**b11** 库里 104 行 → 屏上 **9 行全一层**
  （8 章＋习题答案）。左栏 `paneButtons=0`、`innerText` 只有章名；右栏 `sideN=3`
  （类型｜自动生成目录＋手动选择目录｜重新梳理题目），两枚**同一行**（top 三档 272／272／306，
  自动钮文本左缘 1179.7／908.3／677.6，自动在前）；操作行恰「刷新」且可点。
  控制台报错 **0**、页面异常 **0**、4xx/5xx **0**、直连 8901／8902 **0**。
- 2026-11-13｜核心腿真机取证（按教材章划分习题的读面链路）：点章 → 选中线
  `kp:afkp-29724348a3eb`；手动选「数学分析原理」→ 左栏**换成该教材 11 枚章、全一层**、
  类型当场翻「课本背后习题／`textbook_back`」，读腿只有
  `GET 8900 /books/mathanalysis-b07/kp` ＋ `…/mathanalysis-b05/kp`；选回「不匹配目录（独立梳理）」
  → 回本书 5 章、类型回「独立习题集」。选项族 6 枚（不匹配＋本课程 5 本教材）。
  antd `Select` 开合须打在 `.ant-select-selector` 上（打 input 不开，首支探针因此空取）。
- 2026-11-13｜真实调用取证（零 LLM、零写入，沿用 W3 口径）：右栏自动钮同一载荷经 **8900** 发
  `POST /api/v1/kp-jobs {"book_id":"mathanalysis-b15","stage":"outline"}` → **422**
  「梳理不受理：mathanalysis-b15 无生效解析版本，锚点将无处解释（零写入）」，事后 b15
  `nodes=0`、`in_flight=null`。**未点 b07／b11 的自动钮**——真发批属 LLM 机时须用户发令。
- 2026-11-13｜须如实告知的两处遗留：①**b07 库里第一至三章仍缺**——leading「§ N.」行被根侧既有
  投影挂在「前言」(`afkp-728c1aa9a547`) 下，本轮一层章投影把这些行撤下屏，屏上只剩第四~八章；
  真正补齐须重跑目录批（KA-36 作废旧 61 行），**须用户发 LLM 机时令**且宜等 AF R3/R4 落地。
  ②b07／b11 的 `exercise.items` 均为 **0**，故「按章筛题」的真机读数由单测承接（含配套模式按
  教材章划分与题行归章两枚），真机只证到目录与类型切换。
- 2026-11-13｜设计正本随步（返工后重写）：`kp-review-ui.md` §7 两行改标「习题集右栏，同一行并列」
  且自动钮改常驻；§8 增「核心＝按教材已梳理的章划分习题」与「目录只一层章节」两段
  （`exerciseChapterView` 判据＋题行归章＋教材面两层不动），左栏段改「零按钮」，右栏段改三样
  （类型＋目录操作行＋重新梳理题目）并补「自动生成目录」条目，单钮三路第 2 路改「题行已归章」；
  §9 习题集工作区行改「只一层章、零按钮、两枚目录操作在右栏同一行」；守护段补一层章与纯函数守护。

- 2026-11-13｜**DEFECT-025 根因定谳**（b07 缺第一~三章，只读取证；修复全在 AF，根侧零缺陷）：
  用户已自行跑过一轮新目录批 `afkp-2789693b9ce2`（62 行，旧 61 行经 KA-36 作废），**形态与旧批逐字同构**
  → 确定性缺陷而非模型抖动。三段根因：
  ①**首张目录页 p7 不进候选**：真目录页＝p7/8/9（p10 已是正文），一~三章**只印在 p7**
  （`dataset/parsed/math_analysis/mathanalysis-b07/versions/31c52a287f44/pages/p0007.md:1`＝「目录 MULU」、
  `:3`「第一章 分析引论 …… 1」、`:14`「第二章 一元函数微分学 …… 72」、`:31`「第三章 不定积分 …… 140」，
  本轮已逐行复核）。`Axiom-Flow/src/axiom_flow/normalize/toc.py:838` 的 `_TOC_MARKER` 只容
  「目录／Contents」整行＋**括号**后缀，并列拼音书眉「目录 MULU」不匹配（本轮复核正则原文）→
  `toc_marker_pages:847` 候选只出 `[8,9]`；`orchestrator/knowledge.py:1074-1097` 的 sequential 分支
  从首枚候选**只向后**判、遇非目录即停 → 实判 `[8,9,10]`、toc `[8,9]`。**采样腿其实已报对
  `toc_pages:[7,8,9]`**（8900 审计 id1402），但 `build_outline:1652-1664` sequential 优先、
  `pick` 只取 reference_pages，采样结果被丢弃。61 行＝p8 的 31＋p9 的 30。
  ②**前言可当父并吞页**：`_reference_readings:1340` 给 depth1/reference、`:1787` 排最前；
  `_OutlineAssembler.add:888/899` 不看 `toc_role` 就更新 `chapter_id` → 第三章 5 枚无章节挂「前言」；
  `display_spans_of:2119`「有子止于首子锚页−1」＝159−1＝158 → 前言 p5-158。章行 185-185 是同页首子
  规则（`:2122`），属设计内。
  ③**跨章同名顶替编号**：`_anchor_from_body:1548` 在判 located **之前**取 `readings[0].name`，
  名字腿不读窗口，近似腿（`toc.py:747`，阈值 0.85）把 p209「§5 面积的计算法」判成同形
  （ratio 0.8571、长 7≥6）→ p9 模型原文正确的「§2 面积的计算法／§3 体积的计算法」在库里成 §5/§7。
  另：新批 4 次模型调用、14:47:31→约 14:53:58（≈6.5 分钟）、区间 1-439（`accept_kp_job:392` 默认全书，
  非缺陷）；`duplicate_outline_rows=1`＝p5/p6 两枚前言按 KA-61 折一。
  **修复落点（AF）**：(a) 标记判据与候选面（容并列书眉、向左回溯，或 sequential 采信采样腿已报页集）；
  (b) reference 行不得当父，无章节应进未归档池（KA-7）；(c) 名字腿须限在该行已定锚页/窗口。
  **根侧**：无代码缺陷，8900/8903 只透传；宜把「采样报的目录页 vs 实判页」不一致做成可见告警。
  已登记 todo `DEFECT-025` 行（缺陷通道不建壳，证据落本壳）；发函与提速方案合并另立请求行。
  **未验证项**：p7 进候选后模型能否抄全三章、KA-59 调用数判据是否需改口径、编号顶替是否波及其他行。
- 2026-11-13｜**目录腿耗时与方法审计**（只读，`qed_test` 库 SELECT＋8900 调用账）：outline
  **全程不碰教材目录**（教材目录只在其后的 `exercise` 腿按题号匹配），现行是「逐页整页喂本地 9B
  做判定＋逐字抄录」。实测 b07＝4 次调用 **432.6s**、b11＝6 次 845.7s、b05＝5 次 694.5s、
  b12＝7 次 1367s、b13＝9 次 **1754s**、b18＝5 次 678s，耗时∝目录页数（每页 100–225s）、全串行、
  无 OCR／无全书扫描／无重试。前三位成本＝逐页抄录（b07 占 74%、b13 占 80%）、附件采样固定
  113–196s（sequential 下其目录页输出被丢弃）、坏行核对 0–201s。**全局 census：`toc_outline`／
  `toc_entries` 各 0 次**——`build_outline:1592-1593` 两枚探测都真，但 `:1652` 的 `if sequential:`
  先判，整段抄录（`_stream_entries:1302`，零模型抄录＋一次章名校订）落在 `else` 里成死路，
  两条历史优化通路从未跑过。根侧已逐行复核这四处代码与 p7 原文。
- 2026-11-13｜用户两裁（提速）：①方案＝**启用整段抄录通路**（不新增教材闭集对齐腿——b07/b11 是
  吉米多维奇自己的 8 章，与 b05 的 11 章划分不同，教材目录对这两本不是合法闭集）；②范围＝
  **先只习题集生效**，教材通路逐字不动。据此发函：请求壳
  [`2026-11-13-af-exercise-outline-leg-fix-and-stream-request.md`](2026-11-13-af-exercise-outline-leg-fix-and-stream-request.md)
  ＋todo `REQ-172` 行（R1 标记与候选面／R2 前言不当父／R3 名字腿限窗口／R4 习题集 stream 优先／
  R5 页集不一致披露），与 REQ-170 R3/R4 同批改最省机时。门禁：`tests/contract/` **94 passed**
  （新壳首轮缺 `## 前置条件` 红一次，补齐后绿）。

- 2026-11-14｜用户令（原文要点）：**「现在调整回我设定的方案，优先匹配教材目录，如果不行可以回填
  习题集本身目录，注意章节不能重复两个『第一章』这样的事故」**；随后澄清：**「并非是直接对比，
  而是提取出目录之后对应不同的目录进行分析，尤其是分析其范围是否一致，而非名称完全一致，因为
  核心应该是课程习题和习题集一致，如果章节名称不一致那么实际就是落入异常处理逻辑，而异常处理
  逻辑不要花费过多精力，返回错误重新找习题集都是一个合适的思路，当前的目标是把核心链路打通，
  异常链路可不深入」**。据此定档三条：①匹配判据＝**范围一致性**（覆盖范围语义），不是章名逐字
  相等；②不一致＝**异常链路浅处理**（返回错误＋提示重新找习题集），不做逐章映射修复；③本轮
  优先级＝打通核心链路（范围一致 → 按教材章划分习题 → 内容梳理出「习题＋习题解」→ 确认写入）。
- 2026-11-14｜用户两裁（AskUserQuestion）：①核心链路配对＝**b05 ↔ b17**（Rudin《数学分析原理》
  教材 ＋《数学分析原理（英文版）习题完整答案》，R. Phillips，107 页），选项描述含「需你发令解析
  b17」＝授权该路径；②教材整本绿前置＝用户自定义答案**「教材浅绿也是绿，应该放行」**（放宽 AF
  配套受理门，不要求 `endorsed == rows`）。
- 2026-11-14｜**章重复不会发生**（只读核）：`_outline_row_key(parent_id, norm_key, role, kind)`
  （`orchestrator/knowledge.py:828-839`）常规键＝同父同名，`_OutlineAssembler.add:868-930` 对同键
  第二枚计 `dropped_duplicates` 并丢弃，故同父两行「第一章」第二枚必被丢；六类书级附件另按全书
  唯一键 `("", norm_key)`。**无章号冲突专门检测**（不同父的同名章不互斥），本轮不新增该检测。
- 2026-11-14｜**b07／b11 可用性定谳（本条已于同日二次纠正，见下条）＝不配 b05，但两本都可用**：
  两本都是**吉米多维奇 8 章**（分析引论／一元函数微分学／不定积分／定积分／级数／多元函数微分学／
  带参数的积分／多重积分和曲线积分），b05 是 **Rudin 11 章**（实数系和复数系／基础拓扑／
  数列与级数／连续性／微分法／RIEMANN-STIELTJES 积分／函数序列与函数项级数／一些特殊函数／
  多元函数／微分形式的积分／LEBESGUE 理论）→ 计算技巧体系 vs 实分析理论体系，**范围不一致**。
  两本题号同源（b07【821】＝b11「821.」，全局连续 1~4462）故**可跨书联立**。
- 2026-11-14｜**事实纠正（推翻上一条原判定「b07 纯题目无解答、应判红报错换书」）**：
  全书探针（`tmp/b07_b11_probe.mjs` → `tmp/b07_b11_probe.json`，只读两本共 845 页产物）实测
  **b07 题解合一、完全可用**——1027 枚题号【N】全局连续 5~4457 零重复、**961 处解答起首
  （行首「证」／「解」）**、400/439 页含解答、**8 章齐全且目录页 p7-9 完整带页码**、164 节、
  276 处「提示」；样本 `p0010.md:53`【5】→ `p0011.md:3`「证 当 n=1 时…」。封面＝「吉米多维奇
  数学分析习题**经典解析**」（费定晖编演）。且 [REQ-146 壳:84](2026-11-01-practice-exercise-kp-association.md)
  早已正确记录「题解合一的书（b07）解答与题目同页」、:211 有 `answer_source='same_page'`
  ——**本轮旧判定覆盖了仓库既有正确取证，属事实错，已纠正三壳**（本壳／REQ-170／REQ-171）。
  b11＝8 章齐全、164 节与 b07 逐一对应、题号 `N.` 全局连续（`p0076.md:29` 起 821.）、
  答案段 p348-406 按章分组且题号对应（`p0353`「821. Δx=999」↔ `p0076.md:29`）；
  答案是结果/提示级答案键非详解，`p0348.md:6-43` 有 OCR 污染；**讲解条目也用 `N.`
  （`p0015.md:5`「1. 数学归纳法.」）与第一章题号撞号同形** → AF 单调序规则会切出假题。
  **处置改判（用户同日令）**：范围不一致只影响**归属**不影响**是否梳理**——b07/b11 按本书 8 章
  独立收录（REQ-146 S3／REQ-168 S4 三形态既有口径），**不判红**；判红只用于结构读不出或全无解答证据。
  b05 ↔ b17 仍是「配到教材」的核心链路样本，b07/b11 改作「独立收录」样本。
- 2026-11-14｜**核心链路 AF 侧已实现**（只读核，缺的只有范围门）：配套模式
  （`orchestrator/knowledge.py:4220-4235` docstring）＝题面取**目标教材**锚点页原文（同一把分题
  规则在该段页产物上重跑）、解答由本批模型从习题集读出、按（章＋题号）合并进教材题行、命中只补
  空位、`confirmed=1` 一枚不碰、未命中在对应章下新增一行、题包落**目标书**目录；
  `_match_chapter_aliases:4251` 提供章名别名兜底。**两处整本绿门是本轮唯一阻塞**：
  配套受理门 `:473-489`（`if not selected and not reading.done: raise KpGateError(422…)`）与
  匹配候选面 `_exercise_match_candidates:3584-3587`（docstring 明写「整本绿与配套受理门同源」）。
  `done` 公式在 `:310-324`＝`bool(counted) ∧ toc is not None ∧ endorsed == len(counted) ∧
  blank == 0 ∧ unlocated == 0`。**浅绿判据正本**在根侧 `web-ui/src/stores/kpReview.ts:274-293`
  ＝`stage.rows>0 ∧ blank_summaries===0 ∧ unlocated_rows===0 ∧ endorsed_rows<stage.rows`；
  b05 现读数 **97/0/0/0 正好是浅绿**，故去掉 `endorsed == rows` 后 b05 立即可作配套目标。
- 2026-11-14｜**改判影响清单（须用户确认，未确认前不动 S 列）**：按「成功标准冻结与不扩载」
  （`docs/standards/task-lifecycle.md:308-313`），改判据须用户确认＋壳内留裁决记录。本轮两裁
  波及三处已冻结判据：①**REQ-169 S1**「套级候选＝同 knowledge_id 内**整本绿**教材」→ 应放宽为
  浅绿及以上；②**REQ-170 R1**（候选面）同口径放宽；③**REQ-170 S2**「b07 重跑后…匹配落套内
  **b05**」与本轮范围一致性定谳**直接冲突**（b07 与 b05 范围不一致，正确结果是报错换书而非落
  b05），联调样本应改为 **b17 ↔ b05**。另：范围一致性判定＋不一致报错属**同一目标下的新增工作
  项**（可入本壳工作项表），不新立行；AF 侧无答案本配对能力（`af_books` 无 roles 列、
  `derive_doc_kind` 把 exercises 与 solutions 都归 exercise、`KpExerciseOut` 无
  answer_book_id/pairing），故 b11「答案」段在独立模式下会被切成**另一套**题行挂「答案」章下、
  不回配 §1 题目行（`:3986-4104`，「答案」行 role=knowledge 故不被跳过）。
- 2026-11-14｜**b17 数据前置推进**（写操作两笔，均经既有端点）：①`POST 8902
  /api/v1/books/mathanalysis-b17/ingest` → **200**，`page_count=107`、
  `sha256=034a5ef168471decc664bce6cce4cc18f26e946e5aeda4ff1ae59f7a61d23f8d`、
  `ingest_status=ingested`；②`POST 8902 /api/v1/parse-jobs {"book_id":"mathanalysis-b17"}`
  → **202**，job `b07131ed6289`、`engine=mineru`、`status=queued`、`progress.total=107`。
  发批前只读核 17 本 `curation_in_flight` **全 false**（`active_job_id` 只是已生效版本指针），
  确认切槽位不会打断在飞批次。
- 2026-11-14｜**模型槽位单活互斥取证（本轮自身操作副作用，已纠正）**：初判「两个模型服务都
  不可用」不准确。只读核 `logs/qed-engine-serve.log:70099-70113`＝我同时派发 text 与 vision 的
  start，资源守卫按**单活互斥**在 text 的 start 里执行 `stop vision（docker，单活互斥）`
  （`:70107-70108`），把刚派发的 vision 停掉；text 则 `lms server start` 后 `down->ready`
  （`:70109/70113`）。另两处读数口径纠正：①`GET /monitor/qwen` 回 **HTTP 401 不是掉线**
  （LM Studio HTTP 需 Bearer token，8900 网关自带令牌），`lms ps` 实证
  `qwen/qwen3.5-9b IDLE 10.45 GB CONTEXT=40960 PARALLEL=4`；②`/services` 报的
  `log_path=logs/config.log` **已过时**（该文件停在 2026-11-13 23:12），活日志是
  `logs/qed-engine-serve.log`。改为**单独**启动 vision 后容器 `mineru-api Up (healthy)`、
  `GET /monitor/mineru` → `reachable=true`。结论＝**text 与 vision 在资源守卫下不可同时在跑**，
  b17 链路须「vision 解析 → 切 text 跑 outline／exercise」两段串行，不属主机故障、无需移交。

- 2026-11-14｜**用户四裁中与本壳相关的两项**（原文＝「认可三门分离与 A 门四级规则；缺口回流
  下载管理另立 todo 行先不做，只挂红；b07 旧 61 行全删；前轮遗留应收尾尽收尾，知识点梳理段的
  教材以及知识探索和课程学习部分都告一段落，只剩下课后练习及其前置的习题集知识点梳理部分」）：
  ①**三门分离与 A 门四级获批**——A 结构门（A1 目录页／A2 章标题／A3 题号首位派生零 LLM／
  A4 红＋原因＋建议换书，A4 是唯一不生成目录的情况且必须给可读结果）／B 内容门／C 归属门，
  **C 失败不阻塞 A/B**＝先收录后归属；正本迁 `kp-review-ui.md` §8，判据来源在
  [REQ-171 壳](2026-11-13-exercise-content-curation-gate.md) 草案四。A3 正是
  [REQ-170 壳](2026-11-13-af-exercise-outline-set-matching-request.md) 追加请求 C 的 C1 建议通路。
  ③**b07 旧 61 行全删**＝把 2026-11-13 裁决③「KA-36 作废（`rejected` 留痕）」**改判为物理删除**；
  **S5 已同批改判**（「经 KA-36 作废」→「物理删除」），本壳「范围内／非目标／W1／回滚」四处随步。
  改判依据＝ADR 0022 决定 4（成功标准冻结，经用户确认可改判并留裁决记录）。**S1~S4 未动**；
  S1「整本绿」→浅绿的改判已于同日获用户确认（见下条），S2~S4 仍未动。
- 2026-11-14｜**真删通路阻塞（取证正本在 REQ-170 壳同日条，本壳只记结论不双写）**：AF 无只删
  `af_kp` 行的 HTTP 通路——唯一 DELETE 路由 `api/main.py:668` 不删 `af_kp`；`af_kp` 物理删除
  原语只被整本 `admin/purge` 调用，而它会先 `rmtree` **毁掉 b07 的 439 页解析产物**；
  直接 DB DELETE 违反 ADR 0025。三条候选路径（发函 AF 加行级删除端点／用户授权破例 DB 删须
  备份与 D 类复核／退回 KA-36 作废）**待用户裁决**，已作为**追加请求 D** 记入 REQ-170 壳。
  **本会话零删除、零 git 操作、零子项目工作区写入。**
- 2026-11-14｜**b07 现读面实测＝62 行新批，「旧 61 行」作用域有歧义（只读，探针
  `tmp/b07_kp_now.mjs` → `tmp/b07_kp_now_summary.json`）**：`GET 8902 /books/mathanalysis-b07/kp`
  回 **62 行**，`gen_batch` 全 `afkp-2789693b9ce2`（用户 2026-11-13 自行跑的新批）、全 `candidate`、
  `confirmed` 全 0、depth=1 **6**／depth=2 **56**、`node_kind` 全 `outline`；
  `stage{rows:61, endorsed:0, blank:61, unlocated:0}`、`exercise.items=[]`、`packs=0`。
  **旧 61 行（`afkp-d94471b5ba6c`）已不在读面**（KA-36 作废后 `rejected`，读面过滤）。
  → 用户「旧 61 行全删」有三种可能作用域，**屏上结果与机时代价各不同，待裁不擅自选定**：
  (a) 只删 61 枚 `rejected` 旧行（屏上无变化）；(b) 删 62 枚新批 `candidate` 行（屏上清空）；
  (c) 两批共 123 行全删（回零目录，重跑一次得正确一层章）。(b)/(c) 均落在追加请求 D 的通路阻塞上。
- 2026-11-14｜**三项改判获用户确认（判据改判正本记录，ADR 0023 决定 6／ADR 0022 决定 4）**。
  用户原话＝「REQ-169 S1 整本绿→浅绿、REQ-170 R1 同口径、REQ-170 S2『b07 匹配落 b05』以我说的
  为准，修改掉之前的措辞」。据此三处同批改定：
  ① **REQ-169 S1**：「同 knowledge_id 内**整本绿**教材」→「同 knowledge_id 内**浅绿及以上**教材
  （机器梳理完成即可作候选）」。理由＝用户 2026-11-14「教材浅绿也是绿，应该放行」；现网七本教材
  `endorsed_rows` 全 0，整本绿门下配套模式恒不可达，而 b05 现读数 97/0/0/0 正是浅绿。
  ② **REQ-170 R1**（任务描述）：补「教材门放宽到浅绿及以上」，与 ① 同口径；AF 侧两处落点
  （配套受理门 `orchestrator/knowledge.py:473-489`、匹配候选面 `_exercise_match_candidates:3584-3587`）
  由 REQ-170 追加请求 A 承载，本壳不双写。
  ③ **REQ-170 S2**：撤「匹配落套内 **b05**」，改为「归属按**范围一致性**判定（一致才配教材章，
  不一致按本书章独立收录不判红）」。理由＝用户 2026-11-14 范围一致性定谳（b07/b11 吉米多维奇
  8 章计算技巧 vs b05 Rudin 11 章实分析理论，范围不一致）＋三门分离「C 门失败不阻塞 A/B」；
  原措辞把「配到 b05」当联调判据与该定谳直接冲突。**b05 ↔ b17 仍是「配到教材」的核心链路样本**
  （用户同日裁），b07/b11 作「独立收录」样本。S1／S3／S4／S5 字面未动。
- 2026-11-14｜**b07 删除通路获授权（D 类数据操作）**：用户原话＝「b07 旧 61 行全删**可以直接删
  数据库表数据**」⇒ 追加请求 D 的三条候选路径中选定「用户授权破例 DB 删」，不再等 AF 加行级删除
  端点、也不开整本 `/purge`（会 `rmtree` 毁 439 页产物）。作用域按字面取**旧批 61 行**
  （`gen_batch='afkp-d94471b5ba6c'`，已 `rejected`、不在读面）；执行须备份＋完整差异复核＋回滚锚，
  读数与差异回填本壳。**如实披露：删旧批不改变屏上读面**（屏上仍是新批 `afkp-2789693b9ce2` 的 62 行）。
- 2026-11-16｜**b07 旧批 61 行 DB 直删已执行（S5 的删除半面兑现）**：作业前只读清点＝`af_kp` 中 b07
  仅两批（旧 `afkp-d94471b5ba6c` 61 行全 `rejected`；新 `afkp-2789693b9ce2` 62 行 `candidate`），
  目标状态 mix 恒 `(('rejected', 61),)`。备份＝`dataset/backups/2026-11-16-b07-kp-purge/`
  两份（`qed_test-af_kp-full.sql` 985165 B 全表结构＋数据；`qed_test-af_kp-b07-old-batch.sql`
  27980 B 定向 61 行）。删除＝单事务 `DELETE FROM af_kp WHERE book_id='mathanalysis-b07' AND
  gen_batch='afkp-d94471b5ba6c' AND gen_status='rejected'`，affected=61。前后校验＝`af_kp` 总行
  1126→1065（差＝61）、旧批 0、b07 `candidate` 62 不变、`af_pages` 9178／`af_books` 17 不变，
  全部相等后提交（任一不符即回滚，脚本路径 `tmp/purge_b07_kp.py`，日志 `tmp/_b07_delete.txt`）。
  读面复核＝8900 `GET /api/v1/books/mathanalysis-b07/kp` 200，`nodes` 仍 62（depth1 6＋depth2 56）、
  批次全部为新批、`in_flight_batch=null`、`stage.rows=61`——**屏上显示前后一致**。
  回滚锚＝上述两份 dump（`mysql qed_test < …-af_kp-full.sql` 前须先清空该表或用定向 dump 单条回插）。

## 验证与验收

- 单测：`web-ui/src/stores/kpReview.test.ts`（`exerciseChapterView` 一层章＋题行归章＋教材面不动、
  自动钮只发目录批、章级多目标读面、整本替换只收目录行）、`web-ui/src/pages/KpReview.test.tsx`
  （左栏只一层章零按钮、刷新处进行时、右栏两枚目录操作同行）；
  AF 侧由其自身门禁承接（`pytest tests -q`＋`ruff check src tests`，改类型派生须补读面用例）。
- 门禁：根侧 `ruff check backend tests`、`NO_PROXY= conda run -n QED_env pytest tests/ -q
  --strict-markers`、`tests/contract`；前端 `npx vitest run`、`npx tsc -b`、`npm run build`。
- 真机：8902／8900 重启后核 `openapi.json` 与读面形状；8903 构建哈希比对；headless Chrome CDP
  用 `Emulation.setDeviceMetricsOverride` 测 **1600／1200／860** 三档（`Object.defineProperty`
  改 `innerWidth` 不改 CSS 布局，不构成版式证据）；hash-only 导航不重跑 `enter()`，须 `Page.reload`。
- 逐条对照台账行 S1~S5，达成证据回填本节（带日期戳）。

## 回滚

- 套级候选与章级分派＝AF 侧匹配腿改动，退回 `course_id` 粗筛＋单值 target 即恢复旧行为；
  读面新增键为增量，前端不消费即回到旧形态。
- 一层章与 KA-68 豁免＝按 `doc_kind` 分流，撤分流即回两层；教材侧从未改动，无需回滚。
- 清理**已改判物理删除**（2026-11-14）：删前按 D 类做备份＋回滚锚＋完整差异复核，删的是
  `af_kp` 目录行；回滚＝从备份恢复被删行，须人工发令，不自动。**不开整本 `/purge`**
  （会 `rmtree` 毁掉 439 页解析产物）。
- 屏面新增入口与按钮独立，撤下即回 W6 形态（单钮三路）。

## 关闭与归档

- 收尾按 `qed-closeout`：门禁全绿 → 逐条对照 S1~S5 → 台账行移入 `completed.md` → 壳按 Retain
  归档到 `docs/history/plans/2026-11/`。
- **收尾事实（2026-11-22）**＝`Achieved`：S1~S5 逐条达成；S2 经用户同日链路裁决收敛为
  「整本匹配＋章名复用」（裁决原文见收尾条），台账行 S 列零改写（ADR 0023）。
- 目录部分完成后先请用户确认，再进入题行/练习下一步（题行与练习消费已由 REQ-168 承载并收尾）。