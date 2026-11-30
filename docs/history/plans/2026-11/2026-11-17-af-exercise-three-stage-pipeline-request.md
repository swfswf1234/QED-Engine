# （请求：Axiom-Flow）习题集三阶段链路・配套 80% 门与审核三态（af-exercise-three-stage-pipeline-request）
<!-- HIST-SUMMARY
任务ID：REQ-178
主题：（请求：Axiom-Flow）习题集三阶段链路・配套 80% 门与审核三态（af-exercise-three-stage-pipeline-request）
结论：Achieved
关闭日期：2026-11-22
承接文档：api-contracts.md
-->


状态：Completed
关闭结果：Achieved（2026-11-22 用户令「REQ-170 和 REQ-178 这两个任务应该是做完了，确认一下然后收尾」
并裁 b11 不重跑：S1~S4 逐条达成——R1~R4 有 AF 回执与代码核验、全局红灯由根会话代实施补齐；
S5 的 b07 半边达成（895 题全带 verify 读数：done 877／failed 2／空 16），b11 半边经用户明裁
「b11 不用重跑」不作为本行关闭前置，b11 梳理归后续独立发令）
任务类型：B
最后更新：2026-11-22
关联 ADR：[ADR 0007](../../adr/v0.1/0007-qed-engine-backend-gateway.md)（根侧只连 8900）、
[ADR 0016](../../adr/v1.1/0016-todo-registration-one-task-one-plan.md)（一任务一行一壳）、
[ADR 0023](../../../adr/0023-todo-row-carries-scope-and-criteria.md)（成功标准正本在台账行）
关联设计：[api-contracts.md](../../../architecture/api-contracts.md)（8900 只透传）、
[frontend/kp-review-ui.md](../../../design/frontend/kp-review-ui.md)（屏面消费口径）、
Axiom-Flow `docs/design/knowledge-analysis.md`（`KA-*` 判据正本）与
`docs/architecture/api-contracts.md`（习题读面形状）
关联 Tracker：docs/trackers/todo.md（REQ-178 行登记在练习与探索段细则）
归档判定：Retain（R1~R5 是 AF 匹配腿与审核腿的口径来源，实施后由其计划承接）

## 目标与成功标准

**目标**：请 Axiom-Flow 把习题书处理固定为三阶段并回执——预处理先判配套型（书名同族或章覆盖
≥80%，单候选不得自动命中），不成立再判独立型，两者皆无＝红灯、零目录；审核腿扩为
确认／存疑／否认三态，判切分、对应、正确性、完整性，英文先译后判，独立模式在答案回填后补跑。
目标＝b07／b11 不被误配到 b05，审核结论可经读面到屏。

条目化验收判据的正本在台账行（ADR 0023，REQ-178 行 S1~S5），本壳只承接需求拆解与验收。

**边界**：根侧实施行＝REQ-177；AF 承接计划由其仓库另建（建议在 PLAN-036 追加工作项），
本壳不写其代码、不执行其 git 操作。

## 范围与非目标

**范围内（R1~R6，均为 AF 侧改动）**：

- **R1 配套判定**：候选面内先按「书名同族或章覆盖 ≥80%」判配套；书名同族＝习题书名包含教材书名
  （规范后教材书名 ≥4 字）或去掉「习题集／题解／答案／解答／辅导」后缀后归一相等；章覆盖＝有章号
  的本书章中至少 80% 能在同号教材章上对出同名或包含关系；**单候选教材不再自动命中**，必须过门；
  覆盖在 20%~80% 之间或名称无法归一才调模型；0% 覆盖＋明确章名＋无书名同族＝独立型否决
  （保护 b07／b11），不判红。
- **R2 红灯**：无解答证据＝红灯、零目录行、`match.state='red'`（或等价读面），不得回退教材目录腿；
  证据＝本书中文详解行首、英文 `Solution/Proof/Alternate solution`、书末答案段、同套题解本存在。
  原「零证据新书不判红、可跑一轮取样」由本条取代。
- **R3 审核三态**：`EXERCISE_VERIFY_VERDICTS` 增 `reject`；prompt 判四件事（切分是否正确、
  题面与解答是否同一题、数学结论是否正确、解答是否完整需补全）；英文题面／解答先译成中文再判，
  note 用中文；未知结论钳制为 `suspect` 不变。
- **R4 独立模式补审核**：`extract_exercise_book_items` 在 `_fill_textbook_answers` 之后跑
  `_exercise_verify_fragments`，把 `verify_state/verdict/note` 写回行 meta（需新增 repository
  方法或等价通路），已确认行不碰。
- **R5 分书重跑与回归**：b07／b11 分开重跑，b07 按本书 8 章收录、b11 按本书 8 章收录，
  b17 仍按书名同族配 b05；教材 b05／b12／b13／b18 目录行集合逐行不变。
- **R6 读面与文档**：`exercise.items[]` 增 `pair_state/pair_reason/verify_state/verify_verdict/
  verify_note` 五键；`docs/design/knowledge-analysis.md` 增 KA-71（三阶段与 80% 门）并改 KA-70
  （三态／四判／英文翻译／独立模式）；`docs/architecture/api-contracts.md` 同步；补门禁用例。

**非目标**：

- 不做点级知识点归属（章级先通）；
- 不改教材目录腿与知识点梳理判据；
- 不自动确认、不自动补全写库；
- 不为 b07／b11 做逐章映射修复（范围不一致按本书章独立收录）。

## 前置条件

1. 用户 2026-11-17 两裁已落（先配套后独立；80%／书名同族）；
2. 对方会话评审 R1~R6 并建承接计划/台账行；
3. b07／b11 重跑属 LLM 机时，须根侧用户发令；本轮只发函与写文档。

## 工作项

| 条目 | 内容 | 状态 |
| --- | --- | --- |
| W1 | **发函与承接**：本壳＋REQ-178 行；请对方建计划并逐条回执 | 未开始 |
| W2 | R1 配套判定与单候选去自动命中 | 已完成（AF R1/R2 回执） |
| W3 | R2 红灯零目录与教材腿阻断 | 已完成（AF R1/R2 回执） |
| W4 | R3 审核三态＋四判＋英文先译 | 已完成（AF R3/R4 回执） |
| W5 | R4 独立模式补 verify 与行 meta 写回 | 已完成（AF R3/R4 回执） |
| W6 | R5/R6 分书重跑、回归与读面文档 | 已完成（b07 半边：895 题全带审核读数 verify_state=done 877／failed 2／空 16，教材 b05/b12/b13/b18 目录现网复核未变；读面文档 KA-70／KA-71 在册；**b11 重跑经用户 2026-11-22 明裁取消**——「b11 不用重跑（我未作此要求）」，b11 现网零目录零题行、梳理归后续独立发令） |
| W7 | **R7 审核配对机械修复**（用户追加令）：题号折键两侧再比、坏轮／零读数同轮重试一次、提示词裸题号样例、一次性 verify-only 补跑脚本 | 已完成（补跑已发车后按用户令暂停；ok 110 行已置确认；全量待发令） |

## 过程与证据

- 2026-11-17｜根侧发函立项：用户两裁（先配套后独立；80%／书名同族）落根侧设计后，据此拆 R1~R6。
  只读取证：`match_exercise_outline` 现单候选自动命中（b07／b11 被 b05 章名改写的根因）；
  `ExerciseOutlineMatch` 现四态无 red；`EXERCISE_VERIFY_VERDICTS=("ok","suspect")`；
  `extract_exercise_book_items` 独立模式无 verify 调用；`exercise_item_ref` 已带五键、根侧 UI
  只是尚未显示。b17 书名同族命中、b07／b11 独立型、三本解答证据均在本轮只读探针中核实。
- 2026-11-17｜立项当轮对 AF 工作区零代码改动、零 git 操作（事后经用户授权再动码，见下两条）；
  R1~R6 待对方评审回执。
- 2026-11-17｜AF 侧 R1/R2 已落码（`match_exercise_outline` 去单候选自动命中；书名同族／章覆盖
  ≥80%／0% 确定独立／模型门四段顺序；独立型无解答证据＝`match.state='red'`、零目录行、不回退
  教材目录腿；行 meta 持久化 `kind=red`）。定向取证：`TestExerciseOutlineMatch` 12 枚全绿；
  `pytest tests/unit/test_knowledge_pipeline.py tests/unit/test_engine_kp_gateway.py
  tests/unit/test_db.py -q`＝674 passed；`ruff check src tests` 全过。
- 2026-11-17｜AF 侧 R3/R4 已落码：`EXERCISE_VERIFY_VERDICTS` 与网关 `_VERIFY_VERDICTS` 增
  `reject`（域外仍钳 `suspect`），校验提示词改四判（切分／同一题／数学结论／完整性）＋英文先译
  中文再判、note 用中文；独立模式在答案回填之后按顶层章分组跑校验，新增
  `KpRepository.set_exercise_verify`（三键并 `meta`、`confirmed=0` 守卫、`rev` 不递增）写回行
  meta，同章撞号只问首枚、空对不交问。新增六枚用例全绿（网关三态与提示词、仓库守卫、独立模式
  回填后交问、失败只记 `failed`、撞号只问一枚）。AF 全量 `pytest tests -q`＝1706 passed /
  2 failed，两条均为 AF 文档在途稿的治理红（`knowledge-analysis.md` KA-70／KA-71 行内过程叙事
  日期、PLAN-036 台账行内日期），与本轮代码无关，归 AF 侧 R6 文档同步处置。
- 2026-11-18｜**审核配对机械修复（用户判读＋授权动 AF 码）**：用户结论「不是解答判错，是题号
  配对机械失败」。b07 实况 662 笔 `verify_state='failed'` 拆因：472 笔模型把输入 `[N]` 原样抄回、
  98 笔抄成 `（N）`，两侧逐字比全部落空；92 笔坏 JSON／空回复且无重试。AF 三处落码：
  ① 校验读数题号先折键（NFKC 全半角、剥 `[]（）()【】` 包装、尾随 `、。：.`）再与书名一侧裸键比；
  ② 坏轮（调用抛错或回了但零域内读数）同轮重试一次，两次都坏才记 `failed`（只披露、不否决成行）；
  ③ 提示词输出样例改裸题号（输入 `[2.5]` → 输出 `"2.5"`）并明禁带外层括号。AF 回执：
  新增测试先红后绿（`TestExerciseItemKey` 折键三枚、提示词样例、`[1]`／`（2）` 命中、坏轮重试、
  零读数重试、连续坏轮恰两次），全量 `pytest tests -q`＝1715 passed／18 skipped、
  `ruff check src tests` 全过；上条所述两处 AF 文档治理红已按体裁修复（去日期字面量，不改语义）
  转绿；8902 经 8900 控制面重启（服务名 `axiom`，pid 29592，online，库 `qed_test`）。
  一次性 verify-only 补跑脚本 `tmp/verify_backfill.py` dry-run：662 笔 failed 材料齐全
  （entries=662、零跳过），库内 state=failed 662／done 217／无键 16，verdict ok 110／suspect 81／
  reject 26，与屏面读数逐项相等。读面形状零变化、零 DDL、根侧代码零改动。**未做**：b07 的 LLM
  补跑与 8903 徽章核对——机时，待用户单独发令。
- 2026-11-18｜**补跑发车→用户令暂停→已验部分置确认（先部分完成，全量待发令）**：补跑发车
  （批号 `verify-backfill-20261118135834`，662 笔材料齐），跑 17 轮模型调用（全部 success，
  含第 8 章截断坏轮同轮重试、1 笔非法转义宽松修复）后用户令暂停；AF 整批单次提交语义下这
  17 轮未落库（库内仍 failed 662）。按用户裁「把确认成功的部分变成审核成功状态」：AF 经确认腿
  逐行 `POST /kp/nodes/{id}/confirm`（`if_rev` 守卫），**110 枚 ok 行全部置 confirmed=1、
  零失败**（`tmp/confirm_ok_b07.py`）。核对：8902 与 8900 中转读面同口径（items=895、
  confirmed=1 共 191＝新 110＋既有 81；ok 110／suspect 81／reject 26／failed 662）；8903
  习题面徽章实测与读面逐项相等、控制台零错误（仅既有 KaTeX 数据噪声）；导出面 191 行全
  `confirmed=1`（练习消费门已通）。全量补跑（662 笔）与 suspect／reject 后续确认待用户再发令。

- 2026-11-22｜**收尾（Achieved，用户令「REQ-170 和 REQ-178 这两个任务应该是做完了，确认一下然后收尾」
  并裁 b11 不重跑）**：只读复核现网＝b07 895 题全带 `verify_state` 读数（done 877／failed 2／空 16；
  failed 两枚即 REQ-179 在册的占位解答与题面串位缺陷题）、四本教材目录未变、b17 独立样本 16 章
  194 题全 done（英文 Solution 证据）、b11 零目录零题行。S1~S4 逐条达成（AF 回执与代码核验在册；
  **全局解答证据门**由根会话经授权代实施补齐——配套命中同样过证据门，`KA-71` 随步，AF 全量
  1721 passed＋ruff 净）；S5 的 b07 半边达成、b11 半边经用户明裁「b11 不用重跑（我未作此要求）」
  取消，不作为关闭前置。台账行 S 列零改写（ADR 0023）。壳按 Retain 归档
  `docs/history/plans/2026-11/`；零 DDL、零 git。

## 验证与验收

- AF 侧：`pytest tests -q`＋`ruff check src tests` 全绿；新增匹配门、红灯、三态、独立 verify 的
  回归用例；b07／b11／b17 的只读判据用例。
- 根侧：收到回执后核 `openapi.json` 与 `exercise.items[]` 五键，8900 透传零解释，8903 真机三档。
- 逐条对照台账行 S1~S5，回执与门禁输出回填本节。

## 回滚

- R1 覆盖门可退回「书名同族 OR 模型」双路；R2 红灯可用开关退回旧行为（但不得删数据）；
  R3 未知结论仍钳 `suspect`，`reject` 不出现即回旧两态；R4 停调 verify 即回独立模式无审核。
- 读面新增键为增量，根侧不消费即无影响。

## 关闭与归档

- **收尾事实（2026-11-22）**＝`Achieved`：S1~S4 达成；S5 的 b07 半边达成、b11 半边经用户明裁取消。
  壳按 Retain 归档 `docs/history/plans/2026-11/`。
- 对方回执落地且根侧联调通过后，按 `qed-closeout` 对照 S1~S5；壳按 Retain 归档到
  `docs/history/plans/2026-11/`，实施细节以对方计划为正本。
