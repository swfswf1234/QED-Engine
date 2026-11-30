# 习题梳理与课后练习全链・根表同步与重梳理粒度（exercise-curation-and-practice-chain）
<!-- HIST-SUMMARY
任务ID：REQ-168
主题：习题梳理与课后练习全链・根表同步与重梳理粒度
结论：Achieved
关闭日期：2026-11-22
承接文档：learning-practice-ui.md
-->


状态：Completed
关闭结果：Achieved（2026-11-22 用户令「确认收尾」：S1~S5 逐条达成；S3 经用户同日裁决按新口径
「领域／课程／知识点、不显示章节」重述为达成，改判记录在本壳收尾条。同步腿三枚端点齐备并真机投影
b07 521 题全入库、四数读数与幂等验证通过，AF confirm 后自动回调同步已落地）
任务类型：B
最后更新：2026-11-22
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（前端只连 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）、
[ADR 0024](../../adr/v1.1/0024-preschema-rebuild-tiers-and-demo-gate.md)（B 类壳首工作项＝demo 门）、
[ADR 0026](../../../adr/0026-v1-root-table-family-freeze.md)（正文不落库、`narrative_ref` 存数据根相对路径）、
[ADR 0028](../../adr/v1.1/0028-exercise-out-of-kp-sequence.md)（习题不入知识点序列）
关联设计：[learning-practice-ui.md](../../../design/frontend/learning-practice-ui.md)（练习面形态正本）、
[database-design.md](../../../architecture/database-design.md)（`qe_question`／`qe_attempt` 字段与不变量）、
[api-contracts.md](../../../architecture/api-contracts.md)（学习域端点）、
[kp-review-ui.md](../../../design/frontend/kp-review-ui.md)（梳理屏习题面・三值类型与单钮重梳理）
关联 Tracker：docs/trackers/todo.md（REQ-168 行登记在练习与探索段细则）
归档判定：Retain（六段链路的断点判定、同步腿幂等键与重梳理上送口径，是后续 v1.1 点级映射的判据来源）

## 目标与成功标准

**目标**：把「习题集梳理 → 数据根题包 → 根题库同步 → 课后练习训练」接成一条可重跑的链：

1. **数据根即事实源**：梳理侧把每道题写成三段题包（`## 题目`／`## 解答`／`## 来源`）落数据根
   `parsed/<course>/<book>/kp/<node_id>.md`，根侧只读不写题包；
2. **根表可练习**：8900 新增同步腿，把题包投影成 `qe_question` 行（flashcard：题目→`stem`、
   解答→`answer_back`），按 `source_ref.node_id` 幂等，重梳理后只更新对应行；
3. **粒度可控**：单题／多题／整章／整本四种重梳理都可由人发令，未选中题行零变动；
4. **练习面消费**：`#/practice` 按书／章组织已梳习题，作答后自评看题解，到期队列与错题本沿用。

条目化验收判据的正本在台账行（ADR 0023，REQ-168 行 S1~S5），本壳只承接拆解、取证与验收。

## 范围与非目标

**范围内**：

- `backend/qed_engine/api/learn.py`：习题同步腿（读 AF 工作区 + 数据根题包 → upsert `qe_question`）、
  题包三段解析纯函数、按书过滤与计数；
- `backend/qed_engine/services/learn/practice.py`：同步用的批量 upsert（按 `source_ref.node_id`
  命中改列／未命中插入，单批同事务）；
- `web-ui`：梳理屏习题面增「整章重解析」「整本重解析」（未确认题集合上送 `retry_node_ids`）；
  `#/practice` 增「已梳习题」分区（按书／章筛选、flashcard 自评、题解回显），现有手动抽取区保留；
- 契约与设计正本随步（`api-contracts.md` §⑥、`learning-practice-ui.md`、`database-design.md`
  如需澄清同步键），测试与真机取证。

**非目标**：

- **不做点级映射**：归属粒度沿用 2026-11-06 令＝章节级，`kp_id` 留空记未归档；点级映射归 v1.1
  另立行（REQ-146 的「编号唯一对上节行」half 不在本轮兑现）；
- **不改 Axiom-Flow 代码**：题行派生、题包落盘、`retry_node_ids` 受理面均已具备；本轮只消费；
- **不新增表、不改列形**：零 DDL；同步键落 `source_ref` JSON，批次落 `gen_batch`／`model_ref`；
- **机器不写 `retired`**：上游删题只计数披露，坏题软删仍是人工位；
- **不出题**：v1 只消费现成习题与解答，不引模型生成题面或解答。

## 前置条件

1. 习题集与教材已在 AF 侧跑过 `stage='exercise'`（题行 + 题包），题包文件可读；
2. 课程在 8901 有 `qt_books.roles`（`exercises`／`textbook`／`solutions`），8900 能读题源书目；
3. `.env` 指向 `qed_test`；真机只读，不在真库落笔；长批判梳理机时逐段人工发令；
4. 8900 不热重载（改码后重启）；8903 托管 `web-ui/dist`（改前端须 `npm run build` 并比对哈希）。

## 链路段与承载

| 段 | 内容 | 现状与承载 |
| --- | --- | --- |
| ① 教材侧结构 | 章末习题段按确定性规则成 `node_type=exercise` 行 | 已有（REQ-146 S1，AF） |
| ② 习题集匹配 | 配套模式按（章＋题号）并入目标教材、独立模式在本书成行，题包落盘 | 已有（REQ-161 W4／W5，AF） |
| ③ 数据根题包 | `## 题目`／`## 解答`／`## 来源` 三段 + `narrative_ref` 回写 | 已有（AF `KA-53`） |
| ④ 根表同步 | 题包 → `qe_question` 幂等投影 | **缺，本壳 W2** |
| ⑤ 重梳理粒度 | 单题／多题已有；整章／整本一键缺 | **已完成（W3 起三档，W6 收束为单钮三路）** |
| ⑥ 课后练习消费 | 已梳习题按书／章进练习面并自评看题解 | **缺，本壳 W4** |

主断点＝②→④：题包已在数据根，但根侧题表几乎为空（2026-11-13 `qe_question` 仅 2 行），
课后练习只能靠人工页区间抽取。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **demo 门（首条，ADR 0024）**＝b07 一章（配套 b05）完成梳理 → 8900 同步出题 → `#/practice` 选题自评看题解且刷新仍在；到门暂停待人工验收（长批须用户发令） | 已完成（2026-11-22 真机走通）：b07 已 8 章＋895 题、521 行人工确认，`POST …/exercises/sync/pending` 一次投影 521 题全入库（零跳过），8903 练习面可取到已同步题 |
| W2 | **根表同步腿**：`POST /courses/{course_id}/exercises/sync?book=` 读 AF 工作区与数据根题包，按 `source_ref.node_id` 幂等 upsert；题包缺解答跳过并计数；三形态只以 `source_kind`／`answer_source` 区分；单批同事务 | 已完成（代码＋单测＋真机零写入跑通） |
| W3 | **重梳理粒度**：梳理屏习题面「整章重解析」「整本重解析」＝把该范围全部未确认题 `node_id` 上送 `retry_node_ids`；已确认行与未选中行零变动（AF 既有语义）；单题／多题勾选保留 | 已完成（2026-11-13 收束为 W6 的单钮三路，上送口径不变） |
| W4 | **课后练习面消费**：`#/practice` 增「已梳习题」分区（书→章筛选、flashcard 自评、题解回显），到期队列／错题本／手动抽取区沿用 | 已完成 |
| W5 | **文档与门禁**：`api-contracts.md` §⑥、`learning-practice-ui.md`、`database-design.md` 同步键随步；ruff／pytest／contract／vitest／tsc／build 全绿，8903 哈希一致 | 已完成 |
| W6 | **习题面收束（2026-11-13 用户令）**：左栏纯目录、匹配目录成功即换目录；中栏只出题号与题面；右栏三值类型（课本背后习题／独立习题集／缺乏题目）＋两枚操作（手动选择目录、重新梳理题目）；单钮三路（缺乏题目拒绝零出网／按选中章或全册未确认题／目录零行先目录批收口自动接习题批）；界面零指南零提示 | 已完成（代码＋用例＋真机三档只读自检；梳理长批仍待人发令） |
| W7 | **供给门闭合（2026-11-20 用户令三步链）**：③ 确认之后的题才进课后练习——同步腿只投影 `confirmed` 非零且题包齐备的行，未确认记 `skipped_unconfirmed` 只计数；缺键按未确认；已确认缺解仍走 `skipped_no_solution`。后台梳理屏不受影响（展示全部题行） | 已完成（代码＋9 用例绿；见 S1 的「确认 ∧ 有解」交集） |

## 过程与证据

- **2026-11-22｜收尾（Achieved）**：用户令「确认收尾」＋「8900 编写两个新接口，一个返回对应课程／习题集的
  同步真实进度，一个是同步未同步成功的任务，然后在界面新加习题集侧知识点梳理的同步按钮、同步界面」。
  逐条对照 S1~S5 与真机读数：

  **① 三枚同步端点（零 DDL、零新表）**——`POST …/exercises/sync`（整本，既有）＋新增
  `GET …/exercises/sync/status`（四数＋`pending_node_ids`）与 `POST …/exercises/sync/pending`
  （只补缺口那批，`only_node_ids` 过滤、已入库行连计数都不进）。两条读/写腿与整本腿共用同一口径
  （`_exercise_sync_counts`）与同一归属闸（`_require_book_in_course`）。

  **② 界面（习题集专有）**——第三行「刷新」**之前**新增「同步状态」钮（教材面零渲染）；点开弹窗展示
  在册习题行／已确认且有题包／已同步进练习／待同步缺口四数，附「开始同步」「只补未同步」两枚发令钮
  （缺口为 0 时后者置灰）与本次报数回执。`/learn/*` 在梳理屏正式开白名单例外（只放这两枚 URL）。

  **③ AF 侧「确认即同步」**——`POST /api/v1/kp/nodes/{id}/confirm` 置位成功后回调 8900 同步腿
  （`practice_sync` 注入点，缺省 httpx `trust_env=False`、30s）。三条边界：只在置位时发（撤回不搬运）、
  **先 commit 再回调**（否则 8900 供给门读不到刚置位的行）、失败只记警告不改 200。

  **真机读数（b07，经 8900）**：`exercise_rows=895`／`confirmed_with_pack=521`／`synced=0→521`／
  `gap=521→0`；`POST …/sync/pending` 回 `pending=521, created=521`、各类跳过全 0；再跑整本同步回
  「新增 0／更新 0／未变 521」，幂等成立。8903 真机（新产物 `index-5mYVCREj.js`）第三行读数
  「同步状态刷新」、弹窗四数与接口逐字一致、缺口 0 时「只补未同步」置灰。

  **门禁**：根侧 `tests/contract` **94 passed**、前端 `vitest` **70 文件／1229 passed**、
  `tsc -p tsconfig.app.json --noEmit` exit 0、AF `pytest tests` **1720 passed／18 skipped**、AF `ruff` 净。
  `npm run build` 的 `tsc -b` 被并行会话在途的 `src/api/axiom.test.ts`（引用尚未导出的
  `putStructure`／`StructureRequest`）判红，与本轮改动无关；dist 以 `npx vite build` 产出并已在 8903 验证。

  **S 判据逐条**：S1 幂等 upsert＋无解答跳过＋不写 retired＝达成；S2 四粒度重梳理＝达成（W3／W6 单钮三路）；
  S3 练习面组织＝**经用户 2026-11-22 改判**（原「按书／章」→「按领域／课程／知识点」，不显示章节），
  新口径下达成，改判记录见本壳与 [learning-practice-ui.md](../../../design/frontend/learning-practice-ui.md) §7；
  S4 三形态只以 `source_kind`／`answer_source` 区分＝达成；S5 demo 门真机＝达成（同步→入库→练习面取到题，
  自评与刷新沿用 REQ-130 既有链路）。**台账行 S 判据零改写**（ADR 0023）。
  壳按 `Retain` 归档 `docs/history/plans/2026-11/`。

- 2026-11-20｜**W7 供给门（用户令三步链的③段）**：同步腿此前判据是「在册题行 ∧ 题包三段齐备」，
  **没有**人工确认位这一道，故会把人未过目的行也投影进 `qe_question`。按用户 2026-11-20 口径
  「课后练习才是只看整理并确认正确的部分」补门：确认位为唯一放行位（复用 `_kp_confirmed_upstream`，
  缺键按未确认），未确认记 `skipped_unconfirmed` 并入 `totals` 求和；**确认门与题解门不合并**——
  已确认但缺解答仍记 `skipped_no_solution`，两件事各说各事。契约同批补该键与供给门正文。
  用例（先红后绿，`tests/test_learn_exercise_sync.py`）：只投影确认行并计未确认／旧批次缺键按未确认／
  已确认缺解仍走题解门；夹具 `_nodes()` 补 `confirmed=1` 并注明语义变更。定向 **9 passed**。
  **本壳 S1 的「确认 ∧ 有解」交集是本轮实测的新基线**：b07 ＝ 8 章＋895 题全挂章、题包 895 份
  （883 有实质解答）、确认 191 行 ⇒ 供给门落地后一趟可投影规模由该交集决定。

- 2026-11-13｜用户令（原文要点）：进入习题集梳理与课后练习重构——习题集梳理＝匹配好对应章节的
  习题与习题解，课后练习面做解题训练；知识点梳理把标准习题＋习题解存数据根，同时同步到
  QED-Engine 表中；重梳理支持单题／多题／整章（手动和自动）；既有规划合并成完整链路。定级＝
  **大修改**（新同步腿＋两屏消费改造＋契约文档），登记 REQ-168 行与本壳。
- 2026-11-13｜用户四裁：①归属粒度＝章节级（沿用 2026-11-06 令，v1 不做点级）；②入库形态＝复用
  `qe_question`、题解作解析、先自评（flashcard）、零 DDL；③「自动重梳理」＝整章／整本一键、
  无需逐题勾选（仍由人发令）；④练习入口＝改造现有 `#/practice`（到期队列／错题本／判分链路沿用）。
- 2026-11-13｜现状取证（只读）：AF 题包三段与路径已定（`parsed/<course>/<book>/kp/<node_id>.md`，
  `exercise_pack_text` 恒定三段、缺解答写占位句）；AF 重解析受理与执行均排除已确认行，整章／整本
  可用「全部未确认 `node_id`」上送；8900 题库面只有 `POST/GET/PATCH /learn/questions` 与作答腿，
  无同步腿；b07／b11 尚无 `kp/` 目录（未梳理），`qe_question` 仅 2 行。
- 2026-11-13｜W2 落码：`services/learn/exercise.py`（题包三段解析／指针句识别／题行构造／改列比较）
  ＋`api/learn.py` 的 `POST /courses/{course_id}/exercises/sync`（`_sync_book_exercises` 逐本、按
  `source_ref.node_id` 幂等，`books[]`＋`totals` 报数），存储侧 `upsert_exercise_questions` 命中改列、
  未命中插入。单测 `tests/test_learn_exercise_sync.py`（题包解析、无解答跳过、幂等重跑、`book` 越界 404、
  上游非 200 逐本隔离、8902 不可达 503）全绿。
- 2026-11-13｜W2 真机（8900 重启后）：`openapi.json` 出现
  `/api/v1/learn/courses/{course_id}/exercises/sync`；对 `math_analysis` 全书跑一次（可选 `book=`）＝
  `b05` 题行 11／`b18` 题行 21、其余本 0，`skipped_no_pack` 与题行同数、`created/updated/unchanged` 全 0
  ——盘上尚无题包时**零写入**，逐本 `ok:true`。这就是「缺包只计数、机器不猜题」的活证据。
- 2026-11-13｜W3 落码：`stores/kpReview.ts` 导出 `keysUnderNode`（选中章连同全体后代），
  `submitExerciseRetry(scope)` 三档取值（`selected`／`chapter`／`book`），三档都只收
  `confirmed=0` 行、三句可见拒绝与按钮计数同源；`pages/KpReview.tsx` 习题面工具条加
  「整章重解析（N）」「整本重解析（N）」（整章钮只在选中章行时点亮）。用例：store 两例＋页面两例，
  断言上送集合逐枚相等、已确认行不收、配套模式随带 `target_book_id`。
- 2026-11-13｜W4 落码：新组件 `components/practice/CuratedPractice.tsx`（判据 `source_ref.node_id`
  非空；书／章两级筛选、按 `chapter_name` 分组、无章名垫末组、闪卡自评走既有
  `POST /learn/attempts`）；`PracticePane.tsx` 按判据把同步题从「本课题」剔除，两区互斥不双出。
  用例：分组与筛选、翻开背文看题解＋「记得」回显「已记住」、空态。
- 2026-11-13｜真机（headless Chrome + CDP，8903 新构建）：`#/practice?course=math_analysis` 出
  「已梳习题（0/0）」＋空态指引「还没有已梳习题…」、「本课题（2）」仍列两枚人工抽取题；
  1600／1200／860 三档 `scrollWidth` 均 743 ≤ 视口宽（无横向溢出）；控制台零 error、零未捕获异常。
  `#/admin/kp-review?domain=math-advanced&course=math_analysis&book=mathanalysis-b07` 出
  「整章重解析（0）」「整本重解析（0）」（零未确认题时灰）＋「还没有切出题目…」空态，零控制台错误。
- 2026-11-13｜W6 落码（用户令：梳理习题解全链路，专注功能，指南与提示只进文档）：`stores/kpReview.ts`
  以 `exerciseSolutionKindOf(exercise, 有效目标, 本会话零题收口)` 派生三值（`EXERCISE_SOLUTION_KIND_LABEL`：
  课本背后习题／独立习题集／缺乏题目；`missing` 需 `unmatched` 非空或本轮收口零题作证据），新增
  `exerciseTargetId` 哨兵（`null` 跟随 AF、`''` 人工独立）、`exerciseOwnOutlineEmpty`／
  `exerciseEmptyRun`／`exerciseChainPending` 与 `submitExerciseCuration` 单钮三路；删去
  `EXERCISE_STATUS_LABEL`、勾选集与三档重解析动作。`loadWorkspace` 在配套/人工目标存在时改读目标教材
  目录作左栏（失败或零行退回本书），目录批收口即重读、有行才自动接习题批；手动选目标即读。
  `pages/KpReview.tsx` 习题面：第三行只剩刷新；左栏去标题/空态/确认徽章/解析钮；中栏只出题号与题面
  （缺档只在该题出「题面未取到」）；右栏只出类型 Tag＋目录选择＋「重新梳理题目」（`missing` 时钮灰）。
- 2026-11-13｜W6 用例：store 15 例（三值派生含证据门槛、题包三段切分、种类分派、目标目录即换、手动选择
  目录、题包读腿、整本／按章未确认、零未确认拒绝、目录零行链式与零行不接、缺乏题目零出网、本轮零题
  收口、题包换代）；page 15 例（第三行只剩刷新、左栏纯目录、中栏只出题目、右栏三样与零指南、配套目录、
  手动选目录、整本批、链式两例、缺乏题目钮灰零出网后选目录点醒、按章筛题与未确认上送、按章筛题框、
  收口题包换代）。门禁：`npx tsc -b` 无输出；`npx vitest run`＝**70 文件／1174 用例 passed**；
  `npm run build` 产物 `assets/index-DqiOxY6t.js`（8903 实际返回同哈希）。
- 2026-11-13｜W6 真机（headless Chrome + CDP，8903 新包，只读不发批次）：`b07`（61 行目录・零题行）
  第三行只有「刷新」，左栏 61 行净目录、零「已确认」/零空态/零解析钮，中栏零题目，右栏
  `独立习题集`＋「不匹配目录（独立梳理）」＋「重新梳理题目」恰三件；选中章零写、屏面不变。手动在
  下拉里改选「数学分析原理」＝左栏当场换成目标教材目录（114 行）、右栏翻「课本背后习题」，选回
  「不匹配目录」即回 61 行／独立；全程零写请求。`b11`（零目录行）整页重载后左栏零行、不出空态文案，
  右栏仍「独立习题集」且钮亮（未点击，长批待发令）。真实视口三档（`Emulation.setDeviceMetricsOverride`
  1600/1200/860）栏宽 416/514/440、294/364/312、191/237/202，三档 `scrollWidth == clientWidth`
  （无横向溢出）、三栏底边均在视口内；禁现词 16 枚零命中；40 条网络请求全部指向 8900，无 `/learn/`、
  无直连 8901/8902；控制台零 error、零未捕获异常。
- 2026-11-13｜W5 文档随步：`api-contracts.md` §⑥ 总表＋正文登记同步腿（并改 M2 题源为两条腿）、
  `learning-practice-ui.md` §3 分区表加「已梳习题」＋新 §4.1、`kp-review-ui.md` §7 加两行操作＋§8
  补三档范围、`database-design.md` `qe_question.source_ref` 与「两条入库腿与各自幂等键」、
  `code-map.md` 补 `services/learn/exercise.py` 与 `tests/test_learn_exercise_sync.py`
  两行（同时补齐守护所需的 `设计关联（DesignRef）` 头）。门禁：`ruff` clean；
  `pytest tests/ -q`＝**968 passed**；`vitest run`＝**70 文件／1173 用例 passed**；`tsc -b` 无输出；
  `npm run build` 产物 `assets/index-DiFHmVnE.js` 与 8903 返回同哈希。

## 验证与验收

- 单测：`tests/test_learn_exercise_sync.py`（题包三段解析、无解答跳过、`source_ref.node_id` 幂等、
  重梳理更新而非新增、端点参数与逐本计数）、`web-ui/src/stores/kpReview.test.ts`（整章／整本重解析
  载荷）、`web-ui/src/components/practice/PracticePane.test.tsx`（已梳习题分区与互斥）。
- 门禁：`ruff`、全量 `pytest`、`tests/contract`、`vitest`、`tsc -b`、`npm run build`。
- 真机：8900 重启后同步 b07 一章；8903 构建哈希比对；练习面作答刷新回显；AF 停机时练习面仍可读
  已同步题。

## 回滚

- 同步腿＝独立端点 + 新 store 方法，前端回退旧调用即恢复；`qe_question` 行可按 `gen_batch` 核销。
- 重解析按钮只改上送集合，撤按钮即回到单题／多题。
- 练习面新增分区独立，隐藏分区不影响手动抽取与到期队列。

## 关闭与归档

- 收尾按 `qed-closeout`：门禁全绿 → 逐条对照 S1~S5 → 台账行移入 `completed.md` → 壳按 Retain
  归档到 `docs/history/plans/2026-11/`。
- **收尾事实（2026-11-22）**＝`Achieved`：S1／S2／S4／S5 按原文达成；**S3 经用户同日裁决改判**——
  原「练习面按书／章组织已梳习题」重述为「按领域／课程／知识点组织、不显示章节」（裁决原文：
  「练习部分只需要知道属于哪个课程哪个知识点，不显示章节也不要知道，我的一个目的就是为了去章节
  做我的知识点梳理」）。改判记录落本壳收尾条，**台账行 S 列零改写**（ADR 0023）。
- b07 全量投影与验收已在 2026-11-22 完成（521 题入库、四数与幂等真机复核）；b11 按用户
  「优化腿给 AXIOM-FLOW」的口径留 REQ-179 在册跟踪。
